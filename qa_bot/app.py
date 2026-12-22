"""QA bot app — a small local web app to run the bot, watch it live and browse reports. No Claude needed.

    qa-bot-app                 -> http://localhost:4567 (opens in your browser)
    PORT=5000 qa-bot-app
    qa-bot-app --no-open       (don't open the browser)

Listens on 127.0.0.1 only. Runs the bot as a child process; one run at a time.
The bot command is `<project>/.venv/bin/python -m qa_bot.cli` by default; set QA_BOT_CMD to use
another one, e.g. QA_BOT_CMD="node qa.mjs" (split like a shell would, run from the project folder).
"""

from __future__ import annotations

import json
import math
import os
import queue
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit, urlunsplit

import yaml

ROOT = Path(__file__).resolve().parent.parent
APP_HTML = ROOT / "app" / "index.html"
REPORTS = ROOT / "reports"
RESUMES = ROOT / "resumes"
RULES = ROOT / "rules"

TYPES = {
    ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css",
    ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml",
    ".pdf": "application/pdf", ".zip": "application/zip", ".yml": "text/yaml; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
}
RESUME_RE = re.compile(r"\.(pdf|docx?|rtf)$", re.I)
FIELD_ALLOW = ["digits", "letters", "name", "alphanumeric", "email", "url", "any"]


def bot_command() -> list[str]:
    cmd = os.environ.get("QA_BOT_CMD", "").strip()
    return shlex.split(cmd) if cmd else [str(ROOT / ".venv" / "bin" / "python"), "-m", "qa_bot.cli"]


# ---------- small helpers (JavaScript-like coercions, so the app behaves as the Node one did) ----------
def truthy(v) -> bool:
    if isinstance(v, float) and math.isnan(v):
        return False
    return v not in (None, False, 0, "")


def js_number(v) -> float | int:
    """Number(v): NaN comes back as nan."""
    if v is None or v is False:
        return 0
    if v is True:
        return 1
    if isinstance(v, (int, float)):
        n = v
    else:
        s = str(v).strip()
        if s == "":
            return 0
        try:
            n = int(s, 0) if re.fullmatch(r"0[xXoObB][0-9a-fA-F]+", s) else float(s)
        except ValueError:
            return math.nan
    if isinstance(n, float) and math.isfinite(n) and n == int(n):
        return int(n)
    return n


def js_str(v) -> str:
    if v is None:
        return "undefined"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(js_number(v))
    return str(v)


def to_json(v) -> bytes:
    return json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


# Only plain file names inside a known folder (no ../, no slashes).
def safe_name(n: str) -> bool:
    return bool(re.fullmatch(r"[^/\\\0]+", n)) and not n.startswith(".") and len(n) < 200


def inside(base: Path, p: str) -> Path | None:
    r = os.path.normpath(os.path.join(str(base), p))
    return Path(r) if r == str(base) or r.startswith(str(base) + "/") else None


def _remove_dot_segments(raw: str) -> str:
    """Resolve "." / ".." (also %2e) in a request path, as a browser / Node's URL parser does."""
    out: list[str] = []
    segs = raw.split("/")
    for i, seg in enumerate(segs):
        s = seg.lower().replace("%2e", ".")
        last = i == len(segs) - 1
        if s == ".":
            if last:
                out.append("")
        elif s == "..":
            if len(out) > 1:
                out.pop()
            if last:
                out.append("")
        else:
            out.append(seg)
    return "/".join(out) or "/"


def targets() -> dict:
    return json.loads((ROOT / "targets.json").read_text(encoding="utf-8"))["projects"]


def resumes() -> list[dict]:
    return [{"name": f, "size": (RESUMES / f).stat().st_size} for f in sorted(os.listdir(RESUMES)) if RESUME_RE.search(f)]


def report_list() -> list[dict]:
    out = []
    for d in os.listdir(REPORTS):
        rf = REPORTS / d / "results.json"
        if not rf.exists():
            continue
        try:
            r = json.loads(rf.read_text(encoding="utf-8"))
            steps = r.get("steps") if r.get("steps") is not None else (r.get("variants") if r.get("variants") is not None else [])

            def count(v, steps=steps):
                return sum(1 for s in steps if (js_str(s.get("verdict")) if isinstance(s, dict) else "").upper() == v)

            files = os.listdir(REPORTS / d)
            item = {"name": d}
            # JSON.stringify drops keys whose value is undefined; keep that.
            for k in ("title", "project", "createdAt"):
                if k in r:
                    item[k] = r[k]
            item.update({
                "envs": [(t.get("label") if t.get("label") is not None else t.get("id")) for t in (r.get("targets") or [])],
                "steps": len(steps), "pass": count("PASS"), "fail": count("FAIL"), "unclear": count("UNCLEAR"), "skipped": count("SKIPPED"),
                "api": len(r.get("api") or []),
                "pdf": next((f for f in files if f.endswith(".pdf")), None),
                "zip": next((f for f in files if f.endswith(".zip")), None),
            })
            out.append(item)
        except Exception:  # noqa: BLE001 — a broken report folder is just left out
            continue
    out.sort(key=lambda x: js_str(x.get("createdAt")), reverse=True)
    return out


def yaml_scalar(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v)
    plain = yaml.safe_dump(s, width=float("inf"), allow_unicode=True).split("\n")[0]
    if plain == s and yaml.safe_load(plain) == s:
        return s
    return json.dumps(s, ensure_ascii=False)


def field_rules_yaml(rows: list[dict]) -> str:
    """fieldRules: as the Node `yaml` package wrote it (indented list, double quotes only when needed)."""
    if not rows:
        return "fieldRules: []\n"
    lines = ["fieldRules:"]
    for row in rows:
        for i, (k, v) in enumerate(row.items()):
            lines.append(("  - " if i == 0 else "    ") + f"{k}: {yaml_scalar(v)}")
    return "\n".join(lines) + "\n"


def yaml_error(e: Exception) -> str:
    problem = getattr(e, "problem", None)
    mark = getattr(e, "problem_mark", None)
    if problem and mark is not None:
        return f"{problem} at line {mark.line + 1}, column {mark.column + 1}"
    return str(e).split("\n")[0]


# ---------- the one running test ----------
class Run:
    def __init__(self, args: list[str], child: subprocess.Popen):
        self.id = _base36(int(time.time() * 1000))
        self.args = args
        self.child: subprocess.Popen | None = child
        self.lines: list[str] = []
        self.started_at = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        self.done = False
        self.exit_code: int | None = None
        self.report_dir: str | None = None


def _base36(n: int) -> str:
    chars = "0123456789abcdefghijklmnopqrstuvwxyz"
    s = ""
    while n:
        n, r = divmod(n, 36)
        s = chars[r] + s
    return s or "0"


run: Run | None = None
lock = threading.RLock()
listeners: set[queue.Queue] = set()


def broadcast(event: str, data) -> None:
    msg = f"event: {event}\ndata: {to_json(data).decode('utf-8')}\n\n".encode("utf-8")
    with lock:
        for q in listeners:
            q.put(msg)


def run_state():
    with lock:
        if not run:
            return None
        return {"id": run.id, "args": run.args, "startedAt": run.started_at, "done": run.done,
                "exitCode": run.exit_code, "reportDir": run.report_dir, "lines": list(run.lines)}


def start_run(opts: dict) -> None:
    if not isinstance(opts, dict):
        raise ValueError("Bad request.")
    auth = opts.get("auth") if opts.get("auth") in ("out", "in", "both", "file") else "out"
    # "file": the conditions file's own Auth: line decides, so no --auth is passed
    auth_args = [] if auth == "file" and opts.get("conditions") else [f"--auth={'out' if auth == 'file' else auth}"]
    if opts.get("scope") == "url":
        raw = js_str(opts.get("url") or "").strip()
        u = urlsplit(raw)
        if not u.scheme or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9+.-]*", u.scheme):
            raise ValueError("Paste a full link, e.g. https://frontend-test.impacteerstest.com/apps/jobs")
        if u.scheme.lower() not in ("http", "https"):
            raise ValueError("Only http / https links.")
        try:
            host = u.hostname or ""
            u.port  # noqa: B018 — raises on a bad port, like new URL() does
        except ValueError:
            host = ""
        if not host or re.search(r"\s", host):
            raise ValueError("Paste a full link, e.g. https://frontend-test.impacteerstest.com/apps/jobs")
        if truthy(opts.get("allowWrites")) and re.search(r"(^|\.)impacteers\.com$", host, re.I):
            raise ValueError("Real uploads / saves are never allowed on prod.")
        netloc = u.netloc.rsplit("@", 1)
        netloc[-1] = netloc[-1].lower()
        href = urlunsplit((u.scheme.lower(), "@".join(netloc), u.path or "/", u.query, u.fragment))
        args = [href, "--no-open", *auth_args]
        push_common(args, opts)
        return spawn_run(args)
    t = targets()
    proj = t.get(opts.get("project")) if isinstance(opts.get("project"), str) else None
    if not proj:
        raise ValueError("Pick a project.")
    envs = opts.get("envs") if opts.get("envs") is not None else []
    if not isinstance(envs, list):
        raise ValueError("Pick at least one environment.")
    envs = [e for e in envs if isinstance(e, str) and truthy(proj.get("envs", {}).get(e))]
    if not envs:
        raise ValueError("Pick at least one environment.")
    if truthy(opts.get("allowWrites")) and "prod" in envs:
        raise ValueError("Real uploads / saves are never allowed on prod.")
    target = "all" if opts.get("scope") == "all" else js_str(opts.get("path") if truthy(opts.get("path")) else proj.get("defaultPath")).strip()
    if target != "all" and not target.startswith("/"):
        raise ValueError('A page path starts with "/", e.g. /apps/jobs.')
    args = [opts["project"], ",".join(envs), target, "--no-open", *auth_args]
    if opts.get("scope") == "all" and truthy(opts.get("module")) and opts.get("module") != "every":
        args.append(f"--module={js_str(opts.get('module'))}")
    push_common(args, opts)
    return spawn_run(args)


def push_common(args: list[str], opts: dict) -> None:
    if opts.get("viewport") == "mobile":
        args.append("--mobile")
    if opts.get("viewport") == "both":
        args.append("--both")
    if truthy(opts.get("allowWrites")):
        args.append("--allow-writes")
    if truthy(opts.get("onlyPage")):
        args.append("--only-page")
    cond = opts.get("conditions")
    if isinstance(cond, str) and cond:
        if not re.fullmatch(r"[a-z0-9-]+\.md", cond, re.I) or not (RULES / cond).exists():
            raise ValueError("Pick a conditions file from the list.")
        args.append(f"--conditions={cond}")
    if truthy(opts.get("headed")):
        args.append("--headed")
    n = js_number(opts.get("maxSteps"))
    if isinstance(n, (int, float)) and not math.isnan(n) and n > 0:
        args.append(f"--max-steps={js_str(n)}")


def spawn_run(args: list[str]) -> None:
    global run
    env = {**os.environ, "FORCE_COLOR": "0", "PYTHONUNBUFFERED": "1"}
    child = subprocess.Popen(bot_command() + args, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    with lock:
        run = Run(args, child)
        this = run
        broadcast("start", {"id": this.id, "args": this.args, "startedAt": this.started_at})

    def read(stream):
        for raw in iter(stream.readline, b""):
            line = raw.decode("utf-8", errors="replace").rstrip("\n")
            if not line.strip():
                continue
            m = re.match(r"REPORT_DIR=(.+)$", line)
            with lock:
                if m:
                    this.report_dir = os.path.basename(m.group(1).strip())
                    continue
                this.lines.append(line)
                broadcast("line", {"line": line})
        stream.close()

    readers = [threading.Thread(target=read, args=(s,), daemon=True) for s in (child.stdout, child.stderr)]
    for r in readers:
        r.start()

    def wait():
        for r in readers:
            r.join()
        code = child.wait()
        with lock:
            this.done = True
            this.exit_code = code if code >= 0 else None  # killed by a signal -> null, like Node
            this.child = None
            broadcast("done", {"exitCode": this.exit_code, "reportDir": this.report_dir})

    threading.Thread(target=wait, daemon=True).start()


# ---------- HTTP ----------
class TooLarge(Exception):
    pass


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "qa-bot-app"

    def log_message(self, *a):  # quiet, like the Node server
        pass

    def send(self, status: int, body, type_: str = "application/json") -> None:
        if type_ == "application/json" and not isinstance(body, (str, bytes)):
            data = to_json(body)
        else:
            data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("content-type", type_)
        self.send_header("cache-control", "no-store")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def read_body(self, limit: int = 25 * 1024 * 1024) -> bytes:
        if "chunked" in (self.headers.get("transfer-encoding") or "").lower():
            chunks, size = [], 0
            while True:
                n = int(self.rfile.readline().split(b";")[0].strip() or b"0", 16)
                if n == 0:
                    while self.rfile.readline() not in (b"\r\n", b"\n", b""):
                        pass
                    break
                size += n
                if size > limit:
                    raise TooLarge()
                chunks.append(self.rfile.read(n))
                self.rfile.readline()
            return b"".join(chunks)
        n = int(self.headers.get("content-length") or 0)
        if n > limit:
            raise TooLarge()
        return self.rfile.read(n) if n else b""

    def do_GET(self):
        self.handle_any()

    def do_POST(self):
        self.handle_any()

    def do_PUT(self):
        self.handle_any()

    def do_DELETE(self):
        self.handle_any()

    def handle_any(self):
        try:
            u = urlsplit(self.path)
            try:
                path = unquote(_remove_dot_segments(u.path), errors="strict")
            except UnicodeDecodeError:
                return self.send(400, {"error": "Bad path"})
            self.route(self.command, path, parse_qs(u.query, keep_blank_values=True))
        except TooLarge:
            self.close_connection = True
            self.send(413, {"error": "Too large"})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:  # noqa: BLE001
            try:
                self.send(500, {"error": str(e) or e.__class__.__name__})
            except Exception:  # noqa: BLE001
                pass

    def route(self, method: str, path: str, query: dict):
        global run
        if method == "GET" and path in ("/", "/index.html"):
            return self.send(200, APP_HTML.read_bytes(), TYPES[".html"])

        if path == "/api/config" and method == "GET":
            rules_files = sorted(f for f in os.listdir(RULES) if (f.endswith(".yml") and not f.endswith(".fields.yml")) or f.endswith(".md")) if RULES.exists() else []
            conditions = [f for f in rules_files if f.endswith(".md")]
            # Each file's own "Page:" line, so the form shows the page a file really runs on.
            from qa_bot.conditions import parse as parse_conditions
            pages = {}
            for f in conditions:
                try:
                    pages[f] = parse_conditions((RULES / f).read_text())["page"]
                except Exception:
                    pages[f] = None
            return self.send(200, {"projects": targets(), "resumes": resumes(), "rules": rules_files, "conditions": conditions,
                                   "conditionPages": pages, "run": run_state()})

        if path == "/api/run" and method == "POST":
            with lock:
                if run and not run.done:
                    return self.send(409, {"error": "A test is already running. Stop it first or wait for it to finish."})
                opts = json.loads(self.read_body().decode("utf-8") or "{}")
                start_run(opts)
            return self.send(200, run_state())
        if path == "/api/run/stop" and method == "POST":
            with lock:
                if run and run.child:
                    run.child.send_signal(signal.SIGTERM)
            return self.send(200, {"ok": True})
        if path == "/api/run/events" and method == "GET":
            return self.events()

        if path == "/api/reports" and method == "GET":
            return self.send(200, report_list())

        if path == "/api/resumes" and method == "GET":
            return self.send(200, resumes())
        if path.startswith("/api/resumes/"):
            name = path[len("/api/resumes/"):]
            if not safe_name(name) or not RESUME_RE.search(name):
                return self.send(400, {"error": "Only PDF, DOC, DOCX or RTF files."})
            file = RESUMES / name
            if method == "PUT":
                body = self.read_body(15 * 1024 * 1024)
                file.write_bytes(body)
                return self.send(200, resumes())
            if method == "DELETE":
                if file.exists():
                    file.unlink()
                return self.send(200, resumes())

        # Field rules (what each kind of text box must allow), edited as rows in the app: rules/<project>.fields.yml
        if path.startswith("/api/field-rules/"):
            project = path[len("/api/field-rules/"):]
            if not re.fullmatch(r"[a-z0-9-]+", project, re.I):
                return self.send(400, {"error": "Unknown project."})
            file = RULES / f"{project}.fields.yml"
            if method == "GET":
                doc = yaml.safe_load(file.read_text(encoding="utf-8")) if file.exists() else {}
                rules = doc.get("fieldRules") if isinstance(doc, dict) else None
                return self.send(200, {"rules": rules if rules is not None else []})
            if method == "PUT":
                payload = json.loads(self.read_body(256 * 1024).decode("utf-8") or "{}")
                rows = payload.get("rules") if isinstance(payload, dict) else None
                rows = [] if rows is None else rows
                if not isinstance(rows, list):
                    raise ValueError("rules must be a list")
                clean = []
                for i, r in enumerate(rows):
                    r = r if isinstance(r, dict) else {}
                    match = js_str(r.get("match") if r.get("match") is not None else "").strip()
                    if not match:
                        continue
                    try:
                        re.compile(match, re.I)
                    except re.error:
                        return self.send(400, {"error": f'Row {i + 1}: "{match}" isn\'t a valid pattern.'})
                    allow = r.get("allow") if r.get("allow") in FIELD_ALLOW else "any"
                    mn = js_number(r.get("min"))
                    mx = js_number(r.get("max"))
                    mn = 0 if isinstance(mn, float) and math.isnan(mn) else mn
                    mx = 0 if isinstance(mx, float) and math.isnan(mx) else mx
                    if mn < 0 or mx < 0 or (mx and mn > mx):
                        return self.send(400, {"error": f"Row {i + 1}: min must be ≤ max."})
                    page = js_str(r.get("page") if r.get("page") is not None else "").strip() or "*"
                    if page != "*" and not page.startswith("/"):
                        return self.send(400, {"error": f'Row {i + 1}: page must be "*" or start with "/".'})
                    row = {"match": match, "allow": allow}
                    if mn:
                        row["min"] = mn
                    if mx:
                        row["max"] = mx
                    if truthy(r.get("required")):
                        row["required"] = True
                    row["page"] = page
                    clean.append(row)
                head = ""
                if file.exists():
                    m = re.match(r"(#.*\n)+", file.read_text(encoding="utf-8"))
                    head = m.group(0) if m else ""
                file.write_text(head + field_rules_yaml(clean), encoding="utf-8")
                return self.send(200, {"rules": clean})

        if path.startswith("/api/rules/"):
            name = path[len("/api/rules/"):]
            if not re.fullmatch(r"[a-z0-9-]+\.(yml|md)", name, re.I):
                return self.send(400, {"error": "Unknown rules file (a name like next-jobs.md or next.yml)."})
            file = RULES / name
            if method == "GET":
                return self.send(200, file.read_bytes() if file.exists() else b"", TYPES[".yml"])
            if method == "PUT":
                text = self.read_body(1024 * 1024).decode("utf-8", errors="replace")
                if name.lower().endswith(".md"):
                    from qa_bot.conditions import parse as parse_conditions
                    if not parse_conditions(text)["sections"]:
                        return self.send(400, {"error": 'No conditions found: add a "## Section" with numbered lines like "1. … → see \"Text\"".'})
                    file.write_text(text, encoding="utf-8")
                    return self.send(200, {"ok": True})
                try:
                    yaml.safe_load(text)
                except yaml.YAMLError as e:
                    return self.send(400, {"error": "Not valid YAML: " + yaml_error(e)})
                file.write_text(text, encoding="utf-8")
                return self.send(200, {"ok": True})

        # report files: /reports/<folder>/<file…>
        if method == "GET" and path.startswith("/reports/"):
            file = inside(REPORTS, path[len("/reports/"):])
            if not file or not file.exists() or file.is_dir():
                return self.send(404, "Not found", TYPES[".txt"])
            size = file.stat().st_size
            self.send_response(200)
            self.send_header("content-type", TYPES.get(file.suffix.lower(), "application/octet-stream"))
            self.send_header("content-length", str(size))
            if re.search(r"\.(pdf|zip)$", file.name, re.I) and "download" in query:
                self.send_header("content-disposition", f'attachment; filename="{file.name}"')
            self.end_headers()
            with file.open("rb") as f:
                shutil.copyfileobj(f, self.wfile, 1024 * 1024)
            return

        return self.send(404, {"error": "Not found"})

    def events(self):
        q: queue.Queue = queue.Queue()
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("cache-control", "no-store")
        self.send_header("connection", "keep-alive")
        self.end_headers()
        self.close_connection = True  # no length: the stream ends when either side closes
        with lock:
            q.put(f"event: state\ndata: {to_json(run_state()).decode('utf-8')}\n\n".encode("utf-8"))
            listeners.add(q)
        try:
            while not self.server.stopping:
                try:
                    msg = q.get(timeout=20)
                except queue.Empty:
                    msg = b": ping\n\n"
                self.wfile.write(msg)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            with lock:
                listeners.discard(q)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    stopping = False


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    REPORTS.mkdir(parents=True, exist_ok=True)
    RESUMES.mkdir(parents=True, exist_ok=True)
    port = int(os.environ.get("PORT") or 4567)
    server = Server(("127.0.0.1", port), Handler)
    link = f"http://localhost:{port}"
    print(f"QA bot app: {link}  (Ctrl+C to stop)", flush=True)
    if os.environ.get("QA_BOT_CMD"):
        print(f"Bot command: {os.environ['QA_BOT_CMD']}", flush=True)
    elif not (ROOT / "qa_bot" / "cli.py").exists():
        print("Note: qa_bot/cli.py isn't there yet; set QA_BOT_CMD (e.g. QA_BOT_CMD=\"node qa.mjs\").", flush=True)
    if "--no-open" not in argv:
        opener = "open" if sys.platform == "darwin" else "start" if sys.platform == "win32" else "xdg-open"
        try:
            subprocess.run([opener, link], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=sys.platform == "win32")
        except OSError:
            pass

    def stop(*_):
        with lock:
            if run and run.child:
                run.child.send_signal(signal.SIGTERM)
        os._exit(0)

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    server.serve_forever()


if __name__ == "__main__":
    main()
