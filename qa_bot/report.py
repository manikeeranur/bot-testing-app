"""Builds <report dir>/index.html from <report dir>/results.json, then a PDF and a ZIP of the folder.

Usage: qa-bot-report <report dir> [--pdf]
       python -m qa_bot.report <report dir> [--pdf]

The page is one self-contained file: the results are embedded as JSON and drawn in the browser.
The page itself lives in report_template.html (HTML + CSS + browser JS, exactly as the browser
receives it). It has three placeholders, each replaced once:
  {{TITLE_PROJECT}}  the project name, HTML-escaped (in <title>)
  {{REPORT_DATA}}    results.json as JSON, with "<" written as \\u003c
  {{FILES_JSON}}     {"pdf": <pdf file name or null>, "zip": <zip file name>}
"""

from __future__ import annotations

import json
import math
import re
import sys
import zipfile
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / "report_template.html"
_PLACEHOLDER = re.compile(r"\{\{(TITLE_PROJECT|REPORT_DATA|FILES_JSON)\}\}")
_ESC = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}
_LONE_SURROGATE = re.compile(r"[\ud800-\udfff]")


def _esc(v) -> str:
    return re.sub(r"[&<>\"']", lambda m: _ESC[m.group(0)], "" if v is None else _js_str(v))


def _js_str(v) -> str:
    if isinstance(v, str):
        return v
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def _js_numbers(v):
    """Make numbers print like JavaScript's JSON.stringify (5.0 -> 5)."""
    if isinstance(v, float):
        if math.isfinite(v) and v == int(v) and abs(v) < 1e21:
            return int(v)
        return v if math.isfinite(v) else None
    if isinstance(v, dict):
        return {k: _js_numbers(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_js_numbers(x) for x in v]
    return v


def _to_json(v) -> str:
    s = json.dumps(_js_numbers(v), ensure_ascii=False, separators=(",", ":"))
    # A lone surrogate can't be written as UTF-8; JSON.stringify escapes it the same way.
    return _LONE_SURROGATE.sub(lambda m: "\\u%04x" % ord(m.group(0)), s)


def render(data: dict, files: dict) -> str:
    values = {
        "TITLE_PROJECT": _esc(data.get("project") if data.get("project") is not None else ""),
        "REPORT_DATA": _to_json(data).replace("<", "\\u003c"),
        "FILES_JSON": _to_json(files),
    }
    return _PLACEHOLDER.sub(lambda m: values[m.group(1)], TEMPLATE.read_text(encoding="utf-8"))


def _make_pdf(report_dir: Path, pdf_name: str, title) -> bool:
    from playwright.sync_api import sync_playwright

    footer_title = re.sub(r"[<&]", "", _js_str(title) if title is not None else "QA report")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            p = browser.new_page(viewport={"width": 1500, "height": 900})
            p.emulate_media(media="print", color_scheme="light")
            # Web fonts aren't needed for the PDF (the system fonts take over) and can hang offline.
            p.route(re.compile(r"fonts\.(googleapis|gstatic)\.com"), lambda route: route.abort())
            p.goto((report_dir / "index.html").as_uri() + "?print", wait_until="domcontentloaded", timeout=60000)
            p.wait_for_function("() => window.__QA_READY === true", timeout=30000)
            # every screenshot loaded (fonts may be offline — not waited for)
            try:
                p.wait_for_function("() => [...document.images].every((i) => i.complete)", timeout=60000)
            except Exception:
                pass
            p.pdf(
                path=str(report_dir / pdf_name), format="A4", landscape=True, print_background=True,
                margin={"top": "10mm", "bottom": "12mm", "left": "10mm", "right": "10mm"},
                display_header_footer=True, header_template="<span></span>",
                footer_template='<div style="font:9px sans-serif;color:#888;width:100%;padding:0 10mm;display:flex;justify-content:space-between"><span>'
                + footer_title
                + '</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>',
            )
            return True
        finally:
            browser.close()


def _make_zip(report_dir: Path, zip_name: str) -> None:
    files = sorted(f for f in report_dir.rglob("*") if f.is_file() and not f.name.endswith(".zip"))
    tmp = report_dir / (zip_name + ".part")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in files:
            if f == tmp:
                continue
            z.write(f, report_dir.name + "/" + f.relative_to(report_dir).as_posix())
    tmp.replace(report_dir / zip_name)


def build(report_dir: Path, pdf: bool = False) -> Path:
    """Write index.html (and the PDF only when pdf=True: it is slow and rarely used, and the ZIP) into report_dir. Returns index.html's path."""
    report_dir = Path(report_dir).resolve()
    results = report_dir / "results.json"
    if not results.exists():
        raise FileNotFoundError(f"No results.json in {report_dir}")
    data = json.loads(results.read_text(encoding="utf-8"))
    # Older reports: "variants" was the name for steps.
    if data.get("steps") is None:
        data["steps"] = data.get("variants") if data.get("variants") is not None else []
    # Download names: qa-report-<report folder>.pdf / .zip, saved next to index.html.
    stem = "qa-report-" + report_dir.name
    pdf_name, zip_name = stem + ".pdf", stem + ".zip"
    index = report_dir / "index.html"

    index.write_text(render(data, {"pdf": pdf_name if pdf else None, "zip": zip_name}), encoding="utf-8")
    if pdf:
        ok = False
        try:
            ok = _make_pdf(report_dir, pdf_name, data.get("title"))
        except Exception as e:  # noqa: BLE001 — same as the JS: report it, keep the page
            print("PDF not made: " + str(e).split("\n")[0], file=sys.stderr)
        if not ok:
            index.write_text(render(data, {"pdf": None, "zip": zip_name}), encoding="utf-8")
    _make_zip(report_dir, zip_name)
    return index


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    positional = [a for a in argv if not a.startswith("--")]
    report_dir = Path(positional[0] if positional else ".").resolve()
    if not (report_dir / "results.json").exists():
        print(f"No results.json in {report_dir}", file=sys.stderr)
        sys.exit(1)
    print(build(report_dir, pdf="--pdf" in argv))


if __name__ == "__main__":
    main()
