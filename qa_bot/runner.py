"""Standalone QA runner for the Impacteers frontends — no Claude needed. Python port of qa.mjs.

    qa-bot <astro|next> <local|test|prod|staging[,more]> [/path | all] [--mobile | --both] [--signed-in] [--headed]

Opens the page, finds its tabs, filters, search, pagination, modals, share / copy and forms by itself, clicks through
them like a user and checks every step: errors, results really filtered, counts, skeletons, faked API failures, UI breaks.
Page-specific rules (what a filter must match, text that must show…) come from rules/<project>.yml.
Writes reports/<time>-<project>-<envs>/ (results.json, shots/, index.html). Exit code 1 when anything FAILs.

The in-page JavaScript (every page.evaluate body) is kept verbatim from qa.mjs.
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qsl, quote_plus, urlencode, urlsplit, urlunsplit

import yaml

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT


# ---------- JS-compatible little helpers ----------
class JsError(Exception):
    """An error thrown on purpose (JS: throw new Error(msg)); String(e) → "Error: msg"."""


def err_msg(e) -> str:
    """JS e.message."""
    m = getattr(e, 'message', None)
    return m if isinstance(m, str) else str(e)


def err_str(e) -> str:
    """JS String(e) for an Error: "<name>: <message>"."""
    name = getattr(e, 'name', None)
    if isinstance(e, JsError):
        return f'Error: {e}'
    if isinstance(name, str) and getattr(e, 'message', None) is not None:
        # Python Playwright says "Locator.click: …", Node "locator.click: …"
        msg = re.sub(r'^(Locator|Page|Frame|ElementHandle|BrowserContext|Browser|Keyboard|Mouse|APIRequestContext|Request|Response|Route)\.',
                     lambda m: m.group(1)[0].lower() + m.group(1)[1:] + '.', e.message)
        return f'{name}: {msg}' if name else msg
    return f'Error: {e}'


def js_str(v) -> str:
    """JS String(v ?? '') for the values the bot stringifies."""
    if v is None:
        return ''
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, float):
        return num_str(v)
    return str(v)


def tpl(v) -> str:
    """A value inside a JS template literal (`${v}`)."""
    if v is None:
        return 'null'
    return js_str(v)


def num_str(x) -> str:
    """JS Number → string (1.0 → "1")."""
    if isinstance(x, bool):
        return 'true' if x else 'false'
    if isinstance(x, int):
        return str(x)
    if isinstance(x, float):
        if math.isnan(x):
            return 'NaN'
        if math.isinf(x):
            return 'Infinity' if x > 0 else '-Infinity'
        if x == int(x) and abs(x) < 1e21:
            return str(int(x))
        return repr(x)
    return str(x)


def js_num(v) -> float:
    """JS Number(v)."""
    if v is None:
        return 0
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip()
    if s == '':
        return 0
    try:
        if re.fullmatch(r'[+-]?\d+', s):
            return int(s)
        if re.fullmatch(r'0[xX][0-9a-fA-F]+', s):
            return int(s, 16)
        if re.fullmatch(r'[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?|[+-]?Infinity', s):
            return float(s.replace('Infinity', 'inf'))
    except ValueError:
        pass
    return float('nan')


def is_nan(x) -> bool:
    return isinstance(x, float) and math.isnan(x)


def is_num(x) -> bool:
    """typeof x === 'number'"""
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def js_round(x) -> int:
    return int(math.floor(x + 0.5))


def to_fixed(x, digits: int) -> str:
    """JS Number.prototype.toFixed (rounds the exact value half up)."""
    q = Decimal(1).scaleb(-digits)
    return str(Decimal(x).quantize(q, rounding=ROUND_HALF_UP))


def js_len(s) -> int:
    """JS string .length (UTF-16 code units)."""
    return len(str(s).encode('utf-16-le')) // 2


def nn(a, b):
    """a ?? b"""
    return a if a is not None else b


def now_ms() -> int:
    return int(time.time() * 1000)


def basename(f) -> str:
    return str(f).split('/')[-1]


def log(*a) -> None:
    print(*a, flush=True)


def en_in(n: int) -> str:
    """toLocaleString('en-IN'): 1,23,456"""
    neg = n < 0
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ','.join(groups + [tail])
    return ('-' if neg else '') + s


def fmt_ms(ms) -> str:
    return f'{en_in(js_round(ms))} ms ({to_fixed(ms / 1000, 2)} s)'


def short(s, n=160) -> str:
    s = js_str(s)
    return f'{s[:n]}…' if len(s) > n else s


def origin_of(u: str) -> str:
    x = urlsplit(u)
    return f'{x.scheme}://{x.netloc}'.lower() if x.scheme else ''


def host_of(u: str) -> str:
    return urlsplit(u).netloc.lower()


def pathname_of(u: str) -> str:
    x = urlsplit(u)
    return x.path or '/'


def search_of(u: str) -> str:
    q = urlsplit(u).query
    return f'?{q}' if q else ''


def url_params(u: str):
    return parse_qsl(urlsplit(u).query, keep_blank_values=True)


def _form_encode(pairs) -> str:
    # URLSearchParams serialisation (application/x-www-form-urlencoded)
    return urlencode(pairs, quote_via=lambda s, safe='', enc=None, err=None: quote_plus(s, safe='*'))


def url_set_param(u: str, k: str, v: str) -> str:
    """new URL(u); url.searchParams.set(k, v); url.toString()"""
    x = urlsplit(u)
    pairs = parse_qsl(x.query, keep_blank_values=True)
    out, done = [], False
    for pk, pv in pairs:
        if pk == k:
            if not done:
                out.append((k, v))
                done = True
            continue
        out.append((pk, pv))
    if not done:
        out.append((k, v))
    path = x.path or '/'
    return urlunsplit((x.scheme, x.netloc, path, _form_encode(out), x.fragment))


def url_set_path(u: str, path: str) -> str:
    x = urlsplit(u)
    return urlunsplit((x.scheme, x.netloc, path, x.query, x.fragment))


# YAML 1.2-like loading (as the JS `yaml` package): only true / false are booleans, dates stay strings.
class _Loader(yaml.SafeLoader):
    pass


_Loader.yaml_implicit_resolvers = {k: [(tag, rx) for tag, rx in v if tag not in ('tag:yaml.org,2002:bool', 'tag:yaml.org,2002:timestamp')]
                                   for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}
_Loader.add_implicit_resolver('tag:yaml.org,2002:bool', re.compile(r'^(?:true|True|TRUE|false|False|FALSE)$'), list('tTfF'))


def _yaml12_scan_plain():
    # YAML 1.2: a "?" inside a plain scalar in a flow list is text ([What's your career goal?, …]); PyYAML (1.1) stops
    # there. Same scanner method with "?" taken out of the flow-context stop characters.
    import inspect
    import textwrap
    from yaml.scanner import Scanner
    src = textwrap.dedent(inspect.getsource(Scanner.scan_plain))
    patched = src.replace("ch in ',?[]{}'", "ch in ',[]{}'")
    if patched == src:
        return
    ns: dict = {}
    exec(compile(patched, '<yaml12-scan-plain>', 'exec'), vars(sys.modules['yaml.scanner']), ns)
    _Loader.scan_plain = ns['scan_plain']


_yaml12_scan_plain()


def parse_yaml(text: str):
    return yaml.load(text, Loader=_Loader)


def js_json_value(v):
    """Make json.loads output stringify like JSON.stringify (1.0 → 1)."""
    if isinstance(v, float) and v == v and v not in (float('inf'), float('-inf')) and v == int(v) and abs(v) < 1e21:
        return int(v)
    if isinstance(v, list):
        return [js_json_value(x) for x in v]
    if isinstance(v, dict):
        return {k: js_json_value(x) for k, x in v.items()}
    return v


def _no_const(c):
    raise ValueError(c)


def json_parse(text: str):
    """JSON.parse (no NaN / Infinity)."""
    return json.loads(text, parse_constant=_no_const)


# ---------- the run's settings (filled in by run()) ----------
C = SimpleNamespace()

# Buttons the bot never presses (writes, payments, sign-in…), on any env.
DANGEROUS = re.compile(r'\b(apply now|submit|send|pay|checkout|buy|book|delete|remove|deactivate|sign ?up|register|log ?out|sign ?out|confirm|post|publish|follow|subscribe|upload|place order|enrol|enroll|continue with|verify|send otp|get otp)\b', re.I | re.A)
SKIP_EXPLORE = re.compile(r'^(login|log in|signup|sign up|skip to content|menu|close|×|x|back|go back|← back|cancel|dismiss)$|continue with (google|github|linkedin|apple|microsoft)|employer login|candidate login|forgot password|resend otp', re.I)
NEVER = re.compile(r'\b(log ?out|sign ?out|delete (my )?account|deactivate)\b', re.I | re.A)
PAYMENT = re.compile(r'\b(pay|checkout|buy|place order)\b', re.I | re.A)
SIZES = {'desktop': {'width': 1440, 'height': 900}, 'mobile': {'width': 390, 'height': 844}}
AUTH_LABEL = {'out': 'signed out', 'in': 'signed in'}
SECRET_KEYS = re.compile(r'token|password|secret|otp|authorization|cookie|session|api[_-]?key', re.I)
# POSTs that only read and save nothing, so they go through even when saves are blocked (never on prod).
# JD creator: reading an uploaded JD / drafting one, both sent with store=false — blocking them made the
# page show "Couldn't read this file" for every upload.
READ_ONLY_POSTS = [re.compile(r'/v1/jd/create(/upload)?(\?|$)', re.I)]


def flag_value(name, fallback):
    for a in C.argv:
        if a.startswith(f'--{name}='):
            return '='.join(a.split('=')[1:])
    return fallback


def file_kind(f) -> str:
    return 'pdf' if re.search(r'\.pdf$', f, re.I) else 'doc' if re.search(r'\.docx?$', f, re.I) else 'other'


def upload_queue(all_=False):
    """The files to upload, in order; call retry(file) after a failed one to queue a spare of the same kind."""
    queue = list(C.ALL_RESUMES) if all_ else list(C.RESUMES)
    used = set(queue)

    def retry(failed):
        if all_:
            return
        spare = next((f for f in C.ALL_RESUMES if f not in used and file_kind(f) == file_kind(failed)), None)
        if spare and len([f for f in queue if file_kind(f) == file_kind(failed)]) < 3:
            used.add(spare)
            queue.append(spare)

    return queue, retry


# "/apps/jobs/[jobId]" matches any /apps/jobs/<id>; "/apps/jobs/*" matches everything under /apps/jobs/.
def key_matches(key, path) -> int:
    key = str(key)
    if key == path:
        return 3
    if '[' in key:
        pat = re.sub(r'[.+?^${}()|\\]', lambda m: '\\' + m.group(0), key)
        pat = re.sub(r'\[\[?\.\.\.[^\]]+\]\]?', '.+', pat)
        pat = re.sub(r'\[[^\]]+\]', '[^/]+', pat)
        try:
            return 2 if re.search('^' + pat + r'/?\Z', path) else 0
        except re.error:
            return 0
    return 1 if key.endswith('/*') and path.startswith(key[:-1]) else 0


def best_rule(all_, path):
    best, score = None, 0
    for k in (all_ or {}):
        m = key_matches(k, path)
        if m > score:
            score = m
            best = all_[k]
    return best if best is not None else {}


def page_rules(full_path):
    path = str(full_path).split('?')[0]
    own = best_rule((C.rules or {}).get('pages'), path) or {}
    auto = best_rule((C.auto_rules or {}).get('pages'), path) or {}
    ignore = [js_str(x).lower() for x in (own.get('ignoreFields') or [])]
    fields = list(auto.get('fields') or []) + [({'label': f, 'from': 'rules/next.yml'} if isinstance(f, str) else f) for f in (own.get('fields') or [])]
    fields = [f for f in fields if not any(any(v and str(v).lower() == x for v in (f.get('label'), f.get('placeholder'))) for x in ignore)]
    return {**auto, **own, 'fields': fields}


# ---------- small helpers ----------
def norm(s) -> str:
    s = js_str(s).lower()
    s = unicodedata.normalize('NFKD', s)
    s = re.sub('[̀-ͯ]', '', s)
    s = re.sub('[–—]', '-', s)
    s = re.sub(r'[^a-z0-9+.#\- ]+', ' ', s)
    s = re.sub(r'\s+', ' ', s)
    return s.strip()


def number_in(text):
    m = re.search(r'([\d,]+)', js_str(text), re.A)
    if not m:
        return None
    return js_num(m.group(1).replace(',', ''))


def range_of(text):
    t = norm(text)
    m = re.search(r'(\d+)\s*-\s*(\d+)', t, re.A)
    if m:
        return [int(m.group(1)), int(m.group(2))]
    m = re.search(r'(\d+)\s*\+', t, re.A)
    if m:
        return [int(m.group(1)), math.inf]
    m = re.search(r'(\d+)', t, re.A)
    return [int(m.group(1)), int(m.group(1))] if m else None


def overlaps(a, b) -> bool:
    return bool(a and b and a[0] <= b[1] and b[0] <= a[1])


def is_live(env) -> bool:
    return env != 'local'


def read_only_post(req, env) -> bool:
    if env == 'prod' or req.method != 'POST':
        return False
    path = re.sub(r'^https?://[^/]+', '', req.url, count=1)
    if not any(r.search(path) for r in READ_ONLY_POSTS):
        return False
    body = ''
    try:
        buf = req.post_data_buffer
        body = buf.decode('latin1') if buf else ''
    except Exception:
        pass
    # JSON {"store":false} or multipart field store=false; anything else (or no body) stays blocked.
    return bool(re.search(r'"store"\s*:\s*false', body) or re.search(r'name="store"\r?\n\r?\n\s*false\b', body))


def kind_of(pathname: str) -> str:
    folded = re.sub(r'/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?=/|$)', '/{id}', pathname, flags=re.I)
    folded = re.sub(r'/\d+(?=/|$)', '/{id}', folded, flags=re.A)
    return folded if folded != pathname else '/'.join(pathname.split('/')[:-1]) + '/*'


def redact(text: str) -> str:
    def walk(v):
        if isinstance(v, list):
            return [walk(x) for x in v]
        if isinstance(v, dict):
            return {k: ('[hidden]' if SECRET_KEYS.search(k) else walk(x)) for k, x in v.items()}
        return v
    try:
        return json.dumps(js_json_value(walk(json_parse(text))), indent=2, ensure_ascii=False)
    except Exception:
        return text


# Waits until the page's tracked API calls are done (not "network idle": analytics and long polls never go quiet).
def settle(p, ms=500):
    inflight = getattr(p, '_qa_inflight', None)
    start = now_ms()
    p.wait_for_timeout(250)
    if inflight is not None:
        quiet_since = None
        while now_ms() - start < 20000:
            if len(inflight) == 0:
                if quiet_since is None:
                    quiet_since = now_ms()
                if now_ms() - quiet_since >= 400:
                    break
            else:
                quiet_since = None
            p.wait_for_timeout(100)
    else:
        try:
            p.wait_for_load_state('networkidle', timeout=10000)
        except Exception:
            pass
    p.wait_for_timeout(ms)


def sel_count(loc) -> int:
    try:
        return loc.count()
    except Exception:
        return 0


def safe(fn, fallback=None):
    try:
        return fn()
    except Exception:
        return fallback


# ---------- in-page JavaScript, verbatim from qa.mjs ----------
JS_UI = r'''(ui) => {
    const cv = document.createElement('canvas'); cv.width = cv.height = 1;
    const ctx = cv.getContext('2d', { willReadFrequently: true });
    // any CSS colour (oklch, color-mix, rgb, hex…) → [r,g,b,a] in sRGB, or null if it isn't a colour
    const rgba = (c) => {
      if (!c || /^(none|auto|inherit|initial|currentcolor)$/i.test(c.trim()) || /gradient|url\(/i.test(c)) return null;
      ctx.fillStyle = '#010203'; ctx.fillStyle = c.trim();
      if (ctx.fillStyle === '#010203' && !/^#010203$/i.test(c.trim())) return null;
      ctx.clearRect(0, 0, 1, 1); ctx.fillRect(0, 0, 1, 1);
      const d = ctx.getImageData(0, 0, 1, 1).data;
      return [d[0], d[1], d[2], +(d[3] / 255).toFixed(2)];
    };
    const hex = ([r, g, b, a]) => '#' + [r, g, b].map((x) => x.toString(16).padStart(2, '0')).join('') + (a < 1 ? ` @${Math.round(a * 100)}%` : '');
    const rootPx = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    const px = (v) => { v = String(v).trim(); const m = v.match(/^(-?[\d.]+)(px|rem|em)?$/); if (!m) return null; return +(parseFloat(m[1]) * (m[2] === 'rem' || m[2] === 'em' ? rootPx : 1)).toFixed(2); };
    const fam = (v) => String(v).split(',')[0].trim().replace(/^["']|["']$/g, '').replace(/^__/, '').replace(/_(fallback_)?[a-f0-9]{5,}$/i, '').replace(/_fallback$/i, '').toLowerCase();

    // --- tokens: every custom property declared in the page's stylesheets, resolved on :root
    const names = new Set();
    const walk = (rules) => { for (const r of rules) { try { if (r.style) for (let i = 0; i < r.style.length; i++) { const n = r.style[i]; if (n.startsWith('--')) names.add(n); } if (r.cssRules) walk(r.cssRules); } catch {} } };
    for (const s of document.styleSheets) { try { walk(s.cssRules); } catch {} }
    const rootCs = getComputedStyle(document.documentElement);
    const colors = []; const sizes = new Map(); const radii = new Map(); const fonts = new Map();
    for (const n of names) {
      const v = rootCs.getPropertyValue(n).trim();
      if (!v) continue;
      if (/radius/i.test(n)) { const x = px(v); if (x != null) radii.set(x, radii.get(x) ?? n); continue; }
      if (/font-size|^--text-[a-z0-9]+$/i.test(n)) { const x = px(v); if (x != null) sizes.set(x, sizes.get(x) ?? n); continue; }
      if (/font-family|^--font-(body|display|sans|serif|mono|heading|inter)/i.test(n)) { fonts.set(fam(v), fonts.get(fam(v)) ?? n); continue; }
      if (/^-?[\d.]+(px|rem|em|%)?$/.test(v)) continue;
      if (/^--tw-/.test(n)) continue; // Tailwind internals, not design tokens
      const c = rgba(v); if (c) colors.push([c, n]);
    }
    colors.sort((a, b) => Number(!/^--color-/.test(a[1])) - Number(!/^--color-/.test(b[1])));
    // Scoped themes (AccentScope etc.) re-set tokens on an element: tokens resolved there count too.
    const scopes = [...document.querySelectorAll('[style*="--"]')].slice(0, 40);
    const colorNames = [...names].filter((n) => !/radius|font|text-|spacing|width|shadow|duration|ease/i.test(n));
    for (const s of scopes) {
      const cs = getComputedStyle(s);
      for (const n of colorNames) { const v = cs.getPropertyValue(n).trim(); if (v && v !== rootCs.getPropertyValue(n).trim()) { const c = rgba(v); if (c) colors.push([c, `${n} (scoped)`]); } }
    }
    // Tailwind's own scale + this app's tailwind.config radius 1–10 (written as literal px, not variables)
    for (const x of [0, 2, 4, 6, 8, 10, 12, 14, 16, 20, 24, 28, 30, 32, 36, 40, 9999]) if (!radii.has(x)) radii.set(x, 'tailwind');
    for (const x of [12, 14, 16, 18, 20, 24, 30, 36, 48, 60, 72, 96, 128]) if (!sizes.has(x)) sizes.set(x, 'tailwind');
    for (const c of ui.colors ?? []) { const v = rgba(c); if (v) colors.push([v, 'rules']); }
    for (const x of ui.fontSizes ?? []) sizes.set(px(x), 'rules');
    for (const x of ui.radii ?? []) radii.set(px(x), 'rules');
    for (const f of ui.fonts ?? []) fonts.set(fam(f), 'rules');
    const near = (a, b) => Math.abs(a[0] - b[0]) <= 3 && Math.abs(a[1] - b[1]) <= 3 && Math.abs(a[2] - b[2]) <= 3;
    // a token used with an opacity modifier (bg-brand-600/50) keeps the token's rgb
    const colorToken = (c) => (colors.find(([t]) => near(t, c) && Math.abs(t[3] - c[3]) <= 0.02) ?? colors.find(([t]) => near(t, c)))?.[1] ?? null;

    // --- elements
    const ignore = ['svg', 'svg *', 'iframe', 'script', 'style', 'noscript', '[data-qa-pick]', '[data-qa-spot]', ...(ui.ignore ?? [])].join(',');
    const KIND = { H1: 'Heading 1', H2: 'Heading 2', H3: 'Heading 3', H4: 'Heading 4', H5: 'Heading 5', H6: 'Heading 6', P: 'Paragraph', A: 'Link', BUTTON: 'Button', LABEL: 'Label', LI: 'List item', TH: 'Table heading', TD: 'Table cell', INPUT: 'Input', TEXTAREA: 'Text area', SELECT: 'Dropdown', LEGEND: 'Label', SMALL: 'Small text', STRONG: 'Bold text', B: 'Bold text', EM: 'Italic text', CODE: 'Code' };
    const kindOf = (el) => KIND[el.tagName] ?? (el.closest('button, [role=button]') ? 'Button text' : el.closest('a') ? 'Link text' : el.closest('label') ? 'Label text' : el.getAttribute('role') === 'tab' || el.closest('[role=tab]') ? 'Tab' : 'Text');
    const textOf = (el) => (/^(INPUT|TEXTAREA)$/.test(el.tagName) ? el.value || el.placeholder : [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ') || el.innerText || el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
    const label = (el) => { const t = textOf(el).slice(0, 40); return `${kindOf(el)}${t ? ` "${t}"` : ''}`; };
    // the colour actually behind an element: its own background, or the nearest parent's
    const bgBehind = (el) => { for (let a = el; a && a.nodeType === 1; a = a.parentElement) { const c = rgba(getComputedStyle(a).backgroundColor); if (c && c[3] > 0) return c; } return [255, 255, 255, 1]; };
    const texts = []; const textSeen = new Set();
    const ownText = (el) => [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) || /^(INPUT|TEXTAREA|SELECT|BUTTON)$/.test(el.tagName);
    const used = {}; // prop → value → { token, n, ex: [labels], ids: [] }
    const add = (prop, value, token, el) => {
      const u = ((used[prop] ??= {})[value] ??= { token, n: 0, ex: [], ids: [] });
      u.n++;
      if (u.ex.length < 3) u.ex.push(label(el));
      if (!token && u.ids.length < 3) { const id = `u${Math.random().toString(36).slice(2, 8)}`; el.setAttribute('data-qa-ui', (el.getAttribute('data-qa-ui') || '') + ' ' + id); u.ids.push(id); }
    };
    let checked = 0;
    for (const el of document.body.querySelectorAll('*')) {
      if (checked >= 5000) break;
      if (el.matches(ignore)) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) continue;
      const cs = getComputedStyle(el);
      if (cs.visibility !== 'visible' || +cs.opacity === 0 || cs.display === 'none') continue;
      checked++;
      if (ownText(el)) {
        const t = textOf(el);
        if (t && texts.length < 400) {
          const c0 = rgba(cs.color) ?? [0, 0, 0, 1], b0 = bgBehind(el), s0 = px(cs.fontSize);
          const row = { kind: kindOf(el), tag: el.tagName.toLowerCase(), text: t.slice(0, 90), size: `${s0}px`, sizeToken: sizes.get(s0) ?? null, weight: cs.fontWeight, lineHeight: cs.lineHeight, font: cs.fontFamily.split(',')[0].replace(/["']/g, '').replace(/^__/, '').replace(/_[a-f0-9]{5,}$/i, '').trim(), color: hex(c0), colorToken: colorToken(c0), bg: hex(b0), bgToken: colorToken(b0) };
          const key = [row.kind, row.text, row.size, row.color, row.bg].join('|');
          if (!textSeen.has(key)) { textSeen.add(key); texts.push(row); }
        }
        const c = rgba(cs.color); if (c && c[3] > 0) add('color', hex(c), colorToken(c), el);
        const s = px(cs.fontSize); add('fontSize', `${s}px`, sizes.get(s) ?? null, el);
        const f = fam(cs.fontFamily); add('fontFamily', cs.fontFamily.split(',')[0].trim(), [...fonts.keys()].some((k) => k && (f === k || f.includes(k) || k.includes(f))) ? fonts.get([...fonts.keys()].find((k) => k && (f === k || f.includes(k) || k.includes(f)))) : null, el);
        add('fontWeight', cs.fontWeight, [100, 200, 300, 400, 500, 600, 700, 800, 900].includes(+cs.fontWeight) ? 'scale' : null, el);
      }
      const bg = rgba(cs.backgroundColor); if (bg && bg[3] > 0) add('background', hex(bg), colorToken(bg), el);
      for (const side of ['Top', 'Right', 'Bottom', 'Left']) {
        if (parseFloat(cs[`border${side}Width`]) > 0 && !/none|hidden/.test(cs[`border${side}Style`])) {
          const c = rgba(cs[`border${side}Color`]); if (c && c[3] > 0) { add('border', hex(c), colorToken(c), el); break; }
        }
      }
      const rad = new Set(['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'].map((k) => cs[`border${k}Radius`].split(' ')[0]));
      for (const v of rad) {
        if (v === '0px') continue;
        if (/%$/.test(v)) { add('radius', v, v === '50%' || v === '100%' ? 'circle' : null, el); continue; }
        const x = px(v); if (x == null) continue;
        // a pill (radius ≥ half the height) looks the same at any bigger value
        add('radius', `${x}px`, radii.get(x) ?? (x >= Math.min(r.height, r.width) / 2 ? 'pill' : null), el);
      }
    }

    // --- exact expectations from the rules
    const expects = [];
    const norm = (prop, v) => (/color/i.test(prop) ? (rgba(v) ? hex(rgba(v)) : v) : /fontFamily/.test(prop) ? fam(v) : px(v) != null ? `${px(v)}px` : String(v).trim());
    for (const [sel, want] of Object.entries(ui.expect ?? {})) {
      let el = null; try { el = [...document.querySelectorAll(sel)].find((e) => e.getBoundingClientRect().height > 0); } catch {}
      if (!el) { expects.push({ sel, missing: true }); continue; }
      const cs = getComputedStyle(el);
      const id = `e${Math.random().toString(36).slice(2, 8)}`; el.setAttribute('data-qa-ui', (el.getAttribute('data-qa-ui') || '') + ' ' + id);
      const rows = Object.entries(want).map(([prop, v]) => {
        const got = prop === 'borderColor' ? cs.borderTopColor : prop === 'borderRadius' ? cs.borderTopLeftRadius : cs[prop];
        const a = norm(prop, got), b = norm(prop, String(v));
        return { prop, want: String(v), got: a, ok: prop === 'fontFamily' ? a.includes(b) || b.includes(a) : a === b };
      });
      expects.push({ sel, id, el: label(el), rows });
    }
    return { used, expects, checked, texts, tokens: { colors: colors.length, fontSizes: sizes.size, radii: radii.size, fonts: [...fonts.keys()].filter(Boolean) } };
  }'''

JS_UI_MARK = r'''(ids) => {
    for (const id of ids) { const el = document.querySelector(`[data-qa-ui~="${id}"]`); if (!el) continue; el.style.setProperty('outline', '3px solid #dc2626', 'important'); el.style.setProperty('outline-offset', '2px', 'important'); el.setAttribute('data-qa-ui-marked', ''); }
    const first = document.querySelector('[data-qa-ui-marked]'); first?.scrollIntoView({ block: 'center' });
  }'''

JS_COLLECT_FIELDS = r'''() => {
    const out = new Set();
    const add = (t) => { t = String(t ?? '').replace(/\*/g, '').replace(/\s+/g, ' ').trim().toLowerCase(); if (t && t.length < 200) out.add(t); };
    const vis = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
    const ctl = 'input, textarea, select, [role=combobox], [role=checkbox], [role=radio], [role=radiogroup], [role=switch], [role=textbox], [role=spinbutton], [role=listbox], [contenteditable=true]';
    for (const el of document.querySelectorAll(ctl)) {
      const box = el.type === 'file' || !vis(el) ? el.closest('label, [class*=upload i], [class*=drop i], div') : el;
      if (!box || !vis(box)) continue;
      add(el.getAttribute('aria-label')); add(el.getAttribute('placeholder'));
      for (const l of el.labels ?? []) add(l.innerText);
      for (const id of (el.getAttribute('aria-labelledby') ?? '').split(/\s+/).filter(Boolean)) add(document.getElementById(id)?.innerText);
      add(el.closest('label')?.innerText);
      if (el.type === 'file') add(box.innerText?.slice(0, 200));
    }
    for (const l of document.querySelectorAll('label, legend, [role=radiogroup] > span, [data-slot=label]')) if (vis(l)) add(l.innerText);
    return [...out];
  }'''

JS_FACTS = r'''({ countText, results, mustNotShow }) => {
        const visible = (el) => {
          const r = el.getBoundingClientRect();
          const s = getComputedStyle(el);
          return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
        };
        const main = document.querySelector('main') ?? document.body;
        // Result cards: the rule's selector, else the biggest group of look-alike siblings in <main>.
        let items = [];
        let groupSel = null;
        if (results) {
          try { items = [...document.querySelectorAll(results)].filter(visible); } catch { items = []; }
        } else {
          let best = [];
          for (const parent of main.querySelectorAll('*')) {
            // Result cards are clickable (a link / button inside or on them); description bullets are not.
            const clickable = (k) => k.matches('a,button,[role=button],[role=link],[tabindex]') || k.querySelector('a[href],button,[role=button],[role=link]');
            const kids = [...parent.children].filter((k) => visible(k) && k.innerText?.trim().length > 15 && clickable(k));
            if (kids.length < 3) continue;
            const key = (k) => k.tagName + '.' + [...k.classList].slice(0, 3).join('.');
            const groups = {};
            for (const k of kids) (groups[key(k)] ??= []).push(k);
            const top = Object.values(groups).sort((a, b) => b.length - a.length)[0];
            if (top.length >= 3 && top.length > best.length) best = top;
          }
          items = best;
          // Remember how to find these cards, so 1 or 2 results (after a filter) are still read.
          if (best.length) {
            const sel = (el) => el.tagName.toLowerCase() + [...el.classList].slice(0, 3).map((c) => '.' + CSS.escape(c)).join('');
            groupSel = `${sel(best[0].parentElement)} > ${best[0].tagName.toLowerCase()}`;
          }
        }
        const text = main.innerText ?? '';
        const countLine = countText ? text.split('\n').find((l) => l.toLowerCase().includes(countText.toLowerCase())) : null;
        const brokenImgs = [...document.images].filter((i) => visible(i) && i.complete && i.naturalWidth === 0 && !/^(blob|data):/.test(i.currentSrc || i.src)).map((i) => i.currentSrc || i.src).slice(0, 5);
        const offscreen = [...main.querySelectorAll('*')].filter((el) => visible(el) && el.getBoundingClientRect().right > innerWidth + 2 && getComputedStyle(el).position !== 'fixed').length;
        const bad = mustNotShow.filter((w) => new RegExp(`(^|[^a-z])${w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}([^a-z]|$)`).test(text));
        return {
          url: location.href,
          groupSel,
          items: items.slice(0, 60).map((el) => el.innerText.trim().replace(/\s+\n/g, '\n')),
          countLine,
          dialog: [...document.querySelectorAll('[role=dialog],[role=alertdialog]')].filter(visible).map((d) => d.innerText.trim().slice(0, 200))[0] ?? null,
          popup: [...document.querySelectorAll('[role=listbox],[role=menu]')].filter(visible).length,
          skeleton: !!document.querySelector('[class*=skeleton i]:not([hidden]), [class*=animate-pulse], [aria-busy=true]'),
          loadingText: /loading/i.test(text.slice(0, 2000)),
          empty: /no .{0,40}(found|match|results)|nothing (here|found)|0 (results|jobs|mentors|courses)/i.test(text),
          errorText: /(couldn.?t|could not|failed to|something went wrong|unable to) (load|fetch|get)?|error/i.test(text),
          hscroll: document.documentElement.scrollWidth > innerWidth + 1,
          brokenImgs,
          offscreen,
          bad,
          blank: text.trim().length < 20,
          title: document.title,
        };
      }'''

JS_SPOT_MARK = r'''(el, colour) => {
            const t = el.type === 'file' || getComputedStyle(el).display === 'none' ? el.closest('label, [class*=drop i], div') || el : el;
            t.setAttribute('data-qa-spot', '');
            t.style.setProperty('outline', `3px solid ${colour}`, 'important');
            t.style.setProperty('outline-offset', '3px', 'important');
            t.style.setProperty('box-shadow', `0 0 0 7px ${colour}33`, 'important');
            t.style.setProperty('border-radius', getComputedStyle(t).borderRadius || '6px', 'important');
          }'''

JS_AUTH_FORM = r'''(root) => {
      const t = (root.innerText || '').slice(0, 1500);
      const fields = [...root.querySelectorAll('input')];
      const cred = fields.some((i) => {
        const k = [i.type, i.name, i.id, i.placeholder, i.getAttribute('autocomplete'), i.getAttribute('aria-label'), i.labels && i.labels[0] && i.labels[0].innerText].join(' ').toLowerCase();
        return /password|otp|one-time-code|e-?mail|mobile|phone/.test(k);
      });
      return cred && /(log ?in|sign ?in|sign ?up|create (an |your )?account|verify|otp|one.time|continue with google|welcome back)/i.test(t);
    }'''

JS_ERRORS_IN = r'''(root) => {
      const vis = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
      const bad = [...root.querySelectorAll('[aria-invalid=true], input:invalid, textarea:invalid, select:invalid')].filter(vis);
      const msgs = [...root.querySelectorAll('[role=alert], [id*=error i], [class*=error i], [class*=invalid i]')].filter(vis).map((e) => e.innerText.trim())
        .filter((t) => t.length > 3 && !/^optional\b|^\d+\s*\/\s*\d+/i.test(t) && /required|invalid|enter|must|please|valid|at least|at most|too (long|short|many)|can.?t|cannot|error|failed|not allowed/i.test(t));
      const nameOf = (e) => ((e.labels && e.labels[0] && e.labels[0].innerText) || e.getAttribute('aria-label') || e.placeholder || (/^react-|^:r|^radix-/.test(e.name || e.id || '') ? e.type : e.name || e.id) || e.type).trim().split('\n')[0];
      return { fields: bad.map(nameOf).slice(0, 6), msgs: [...new Set(msgs)].slice(0, 4) };
    }'''

JS_FIELD_ERROR = r'''(node) => {
      if (node.getAttribute('aria-invalid') === 'true') return 'marked invalid';
      const ids = (node.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
      for (const id of ids) { const d = document.getElementById(id); if (d && /required|invalid|enter|must|please|valid|not allowed|at least|at most|too/i.test(d.innerText)) return d.innerText.trim(); }
      let box = node.parentElement;
      for (let k = 0; k < 3 && box; k++, box = box.parentElement) {
        const t = [...box.querySelectorAll('[role=alert], [class*=error i], [class*=invalid i], [id*=error i], p, span, small')]
          .filter((e) => !e.contains(node) && e.offsetParent !== null).map((e) => e.innerText.trim())
          .find((t) => t && t.length < 120 && /required|invalid|enter (a|an|your)|must|please|not valid|at least|at most|too (long|short)|can.?t be empty/i.test(t));
        if (t) return t;
      }
      if (node.willValidate && !node.checkValidity()) return 'browser: ' + node.validationMessage;
      return null;
    }'''

JS_FIELD_LIST = r'''(els) => els.map((el, i) => ({
      i, tag: el.tagName.toLowerCase(), type: (el.getAttribute('type') || 'text').toLowerCase(), name: el.name || el.id || '',
      label: ((el.labels && el.labels[0] && el.labels[0].innerText) || el.getAttribute('aria-label') || el.placeholder || el.name || '').trim().split('\n')[0],
      placeholder: el.placeholder || '', autocomplete: el.getAttribute('autocomplete') || '',
      required: el.required || el.getAttribute('aria-required') === 'true' || /\*\s*$/.test((el.labels && el.labels[0] && el.labels[0].innerText) || ''),
      min: el.min ?? '', max: el.max ?? '', maxlength: el.maxLength > 0 ? el.maxLength : 0, minlength: el.minLength > 0 ? el.minLength : 0, disabled: el.disabled,
    }))'''

JS_NAME_OF = r'''(el) => {
      const txt = (n) => (n?.innerText || n?.textContent || '').replace(/\s+/g, ' ').replace(/\*/g, '').trim();
      const by = (el.getAttribute('aria-labelledby') || '').split(/\s+/).map((id) => document.getElementById(id)).filter((n) => n && n !== el && !el.contains(n)).map(txt).filter(Boolean).join(' ');
      let t = (el.labels && el.labels[0] && txt(el.labels[0])) || el.getAttribute('aria-label') || by;
      if (!t) { let a = el.parentElement; for (let i = 0; i < 4 && a && !t; i++, a = a.parentElement) t = txt(a.querySelector(':scope > label, :scope > [data-slot=label], :scope > legend')); }
      return (t || txt(el) || el.name || '').slice(0, 50);
    }'''

JS_FILL_FIELDS = r'''(els) => els.map((el, i) => ({
        i, tag: el.tagName.toLowerCase(), type: (el.getAttribute('type') || '').toLowerCase(), name: el.name || el.id || '',
        label: (el.labels && el.labels[0] && el.labels[0].innerText) || el.getAttribute('aria-label') || '',
        placeholder: el.placeholder || '', autocomplete: el.getAttribute('autocomplete') || '',
        min: el.min ?? '', max: el.max ?? '', maxlength: el.maxLength > 0 ? el.maxLength : 0, minlength: el.minLength > 0 ? el.minLength : 0,
        disabled: el.disabled, checked: el.checked,
      }))'''

JS_DESCRIBE = r'''(els) =>
    els.map((el, k) => {
      const r = el.getBoundingClientRect();
      const st = getComputedStyle(el);
      const visible = r.width > 0 && r.height > 0 && st.visibility !== 'hidden' && st.display !== 'none';
      const byId = el.getAttribute('aria-labelledby') && document.getElementById(el.getAttribute('aria-labelledby'));
      const label = el.getAttribute('aria-label') || (el.labels && el.labels[0] && el.labels[0].innerText) || (byId && byId.innerText) || '';
      const text = el.tagName === 'SELECT' ? '' : el.innerText;
      const name = (label || text || el.getAttribute('name') || el.getAttribute('placeholder') || '').trim().split('\n')[0].replace(/[*:]\s*$/, '').trim();
      return { k, name, visible, disabled: !!el.disabled || el.getAttribute('aria-disabled') === 'true' };
    })'''

JS_BUTTON_INFO = r'''(els, cardSel) => els.map((e) => {
      const name = (e.getAttribute('aria-label') || e.innerText || '').trim().split('\n')[0].trim();
      let inCard = false;
      // inside a result card = a small item (a card), not a big panel that happens to match the same pattern
      try { const c = cardSel && e.closest(cardSel); inCard = !!c && c !== e && (c.innerText || '').length < 600; } catch {}
      // a button of a sign-in / OTP form (its Continue, Verify…) — the bot never signs in
      const box = e.closest('form, [role=dialog]');
      const inAuth = !!box && [...box.querySelectorAll('input')].some((i) => /password|otp|one-time-code|e-?mail|mobile|phone/.test([i.type, i.name, i.id, i.placeholder, i.getAttribute('autocomplete'), i.getAttribute('aria-label'), i.labels && i.labels[0] && i.labels[0].innerText].join(' ').toLowerCase())) && /(log ?in|sign ?in|sign ?up|otp|one.time|continue with google|welcome back)/i.test((box.innerText || '').slice(0, 1500));
      return { name, inCard, inAuth, disabled: !!e.disabled || e.getAttribute('aria-disabled') === 'true', inNav: !!e.closest('nav[aria-label*=pagin i], [aria-label*=pagination i]') };
    })'''

JS_LINKS = r'''(as, origin) => {
      const seen = new Set();
      return as
        .map((a) => ({ href: a.href, text: (a.getAttribute('aria-label') || a.innerText || a.title || '').trim().split('\n')[0].slice(0, 60) }))
        .filter((l) => {
          try {
            const u = new URL(l.href);
            if (u.origin !== origin || u.hash && u.pathname === location.pathname) return false;
            if (u.pathname === location.pathname && u.search === location.search) return false;
            if (seen.has(u.pathname + u.search)) return false;
            seen.add(u.pathname + u.search);
            return true;
          } catch { return false; }
        });
    }'''


# ---------- UI check ----------
# Reads the design tokens from the page itself (every CSS custom property: --color-*, --figma-font-size-*, --radius-*…),
# then looks at every visible element and reports, one step per property, which values it uses and which are not tokens.
# rules: ui: { skip, ignore: [css…], colors: [extra…], fontSizes: [...], radii: [...], fonts: [...], strict: false,
#              expect: { "<css selector>": { color, backgroundColor, fontSize, fontFamily, fontWeight, borderColor, borderRadius, lineHeight } } }
UI_PROPS = [
    ('color', 'Text colour'),
    ('background', 'Background colour'),
    ('border', 'Border colour'),
    ('fontSize', 'Font size'),
    ('fontFamily', 'Font family'),
    ('radius', 'Border radius'),
    ('fontWeight', 'Font weight'),
]


def check_ui(p, ui, record):
    if ui.get('skip'):
        return
    data = p.evaluate(JS_UI, ui)

    fail_verdict = 'UNCLEAR' if ui.get('strict') is False else 'FAIL'

    def mark(ids):
        try:
            p.evaluate(JS_UI_MARK, ids)
        except Exception:
            pass

    def unmark():
        try:
            p.evaluate("() => document.querySelectorAll('[data-qa-ui-marked]').forEach((el) => { el.removeAttribute('data-qa-ui-marked'); el.style.removeProperty('outline'); el.style.removeProperty('outline-offset'); })")
        except Exception:
            pass

    t = data['tokens']
    token_note = f"Tokens read from the page: {t['colors']} colours, {t['fontSizes']} font sizes, {t['radii']} radii, fonts {' / '.join(t['fonts']) or 'none'}."

    texts = data.get('texts') or []
    if texts:
        off = [r for r in texts if not r.get('colorToken') or not r.get('bgToken') or not r.get('sizeToken')]
        kinds: dict = {}
        for r in texts:
            kinds[r['kind']] = kinds.get(r['kind'], 0) + 1
        by_kind = ', '.join(f'{k} ×{n}' for k, n in sorted(kinds.items(), key=lambda x: -x[1]))

        def off_text(r):
            parts = [f"colour {r['color']}" if not r.get('colorToken') else None, f"background {r['bg']}" if not r.get('bgToken') else None, f"size {r['size']}" if not r.get('sizeToken') else None]
            return f"{r['kind']} \"{short(r['text'], 30)}\" ({', '.join(x for x in parts if x)})"
        if off:
            tail = f" {len(off)} use a value that isn't a token: {'; '.join(off_text(r) for r in off[:4])}{'…' if len(off) > 4 else ''}."
        else:
            tail = ' All text colours, backgrounds and font sizes are design tokens.'
        record('UI', 'Every text: tag, font, colour, background', 'Each text uses token colours and font sizes', fail_verdict if off else 'PASS',
               f'{len(texts)} text item(s) on the page — {by_kind}.{tail}', {'uiText': texts})

    for prop, name in UI_PROPS:
        vals = sorted((data['used'].get(prop) or {}).items(), key=lambda x: -x[1]['n'])
        if not vals:
            record('UI', f'{name}', 'Only design-token values', 'PASS', f"Nothing on this page uses it. {data['checked']} elements checked.")
            continue
        bad = [x for x in vals if not x[1].get('token')]

        def lst(arr, with_ex):
            return '; '.join(f"{v}{(' (' + u['token'] + ')') if u.get('token') and u['token'] != 'tailwind' and u['token'] != 'scale' else ''} ×{u['n']}{(' — e.g. ' + ', '.join(u['ex'])) if with_ex else ''}" for v, u in arr)
        used_text = f"Used: {lst(vals[:14], False)}{f'; +{len(vals) - 14} more' if len(vals) > 14 else ''}."
        extra = {'ui': {'prop': prop, 'values': [{'value': v, 'token': u.get('token'), 'count': u['n'], 'examples': u['ex']} for v, u in vals]}}
        if not bad:
            record('UI', f'{name}', 'Only design-token values', 'PASS', f'All {len(vals)} value(s) are tokens. {used_text}', extra)
        else:
            mark([i for _, u in bad for i in u['ids']])
            record('UI', f'{name}', 'Only design-token values', fail_verdict,
                   f"{len(bad)} value(s) not in the design tokens (outlined red): {lst(bad[:8], True)}{f'; +{len(bad) - 8} more' if len(bad) > 8 else ''}. {used_text} {token_note}", extra)
            unmark()
    for e in data['expects']:
        if e.get('missing'):
            record('UI', f"{e['sel']}: exact style", 'Element is on the page', 'FAIL', f"No visible element matches \"{e['sel']}\".")
            continue
        wrong = [r for r in e['rows'] if not r['ok']]
        mark([e['id']])
        record('UI', f"{e['sel']}: exact style", ', '.join(f"{r['prop']} {r['want']}" for r in e['rows']), 'FAIL' if wrong else 'PASS',
               f"{e['el']}: {', '.join(f'''{r['prop']} {r['got']}{' ✓' if r['ok'] else f' ✗ (want {r["want"]})'}''' for r in e['rows'])}.")
        unmark()
    try:
        p.evaluate("() => document.querySelectorAll('[data-qa-ui]').forEach((el) => el.removeAttribute('data-qa-ui'))")
    except Exception:
        pass



# ---------- one page × env × viewport ----------
FIELD_SEL = 'input:visible:not([type=hidden]):not([type=file]):not([type=submit]):not([type=button]):not([type=search]):not([type=password]):not([type=image]):not([type=reset]):not([readonly]), textarea:visible:not([readonly]), select:visible'
DRAFT_RE = re.compile(r'^(save (as )?draft|save to drafts?|draft)\b', re.I)
JS_FIELDS_SIG = "(els) => els.map((e) => e.name || e.id || e.placeholder || (e.labels && e.labels[0] && e.labels[0].innerText) || '').join('|')"


def run_page(context, env, viewport, path, auth='out', tid=None, partial=None):
    if tid is None:
        tid = env
    if partial is None:
        partial = []
    proj, report, DEFAULTS, DIR = C.proj, C.report, C.DEFAULTS, C.DIR
    base = proj['envs'][env]
    # Both can change: a page that redirects (e.g. /apps/resume-builder → /apps/resume-builder/templates) is tested
    # where it lands.
    url = base + path
    rule = page_rules(path)
    p = context.new_page()
    p.set_viewport_size(SIZES[viewport])
    p.set_default_timeout(8000)
    S = SimpleNamespace(consoleErrors=[], failed=[], stepApi=[], fakeMode=None, n=0, spot=None, pickedShot=None,
                        learned=None, currentGroup='', noteOutside='', resumeTurn=0)
    blocked = []

    # "Failed to load resource" console lines carry no URL; the same failures are recorded below with their URL instead.
    def on_console(m):
        try:
            if m.type == 'error' and not re.match(r'Failed to load resource', m.text):
                S.consoleErrors.append(short(m.text, 220))
        except Exception:
            pass
    p.on('console', on_console)
    p.on('pageerror', lambda e: S.consoleErrors.append('pageerror: ' + short(err_str(e), 220)))

    api_re = re.compile(nn(rule.get('api'), DEFAULTS['api']), re.I)
    ignore_re = re.compile(DEFAULTS['ignoreApi'], re.I)

    def is_api(req):
        return req.resource_type in ('fetch', 'xhr') and bool(api_re.search(req.url)) and not ignore_re.search(req.url)

    # Every fetch / XHR the page makes (not analytics): method, URL, status, time, response. Shown per step and in one list.
    def tracked(req):
        return req.resource_type in ('fetch', 'xhr') and not ignore_re.search(req.url)
    inflight: dict = {}
    p._qa_inflight = inflight
    blocked_reqs = set()
    api_log = []
    headers_of = {}  # id(entry) → request headers (for the API tests; never written to the report)

    def log_api(entry):
        entry['step'] = S.n + 1
        if S.fakeMode and api_re.search(entry['url']) and not ignore_re.search(entry['url']):
            entry['faked'] = S.fakeMode
        api_log.append(entry)
        S.stepApi.append(entry)

    def on_request(req):
        if tracked(req):
            inflight[req] = now_ms()

    def on_finished(req):
        if req not in inflight:
            return
        t0 = inflight[req]
        ms = now_ms() - t0
        res = safe(lambda: req.response())
        body = ''
        try:
            body = res.body().decode('utf-8', 'replace') if res else ''
        except Exception:
            body = ''
        inflight.pop(req, None)
        status = 'blocked by bot' if req in blocked_reqs else (res.status if res else None)
        try:
            post = req.post_data_buffer
            post = post.decode('utf-8', 'replace') if post else ''
        except Exception:
            post = ''
        entry = {'method': req.method, 'url': req.url, 'status': status, 'ms': ms, 'size': js_len(body),
                 'type': (safe(lambda: res.headers, {}) or {}).get('content-type', '') if res else '',
                 'request': short(post, 1000), 'body': short(redact(body), 6000)}
        # kept for the API tests (replaying a call with the same sign-in), never written to the report
        if req.method == 'GET':
            headers_of[id(entry)] = safe(lambda: req.all_headers(), {})
        log_api(entry)
        if is_num(status) and status >= 400:
            S.failed.append(f'{status} {req.method} {short(req.url, 150)}')

    def on_failed(req):
        err = safe(lambda: req.failure) or 'failed'
        if req in inflight:
            log_api({'method': req.method, 'url': req.url, 'status': f'failed: {err}', 'ms': now_ms() - inflight[req], 'size': 0, 'request': '', 'body': ''})
            inflight.pop(req, None)
        if not ignore_re.search(req.url) and 'ERR_ABORTED' not in err:
            S.failed.append(f'{err} {req.method} {short(req.url, 150)}')
    p.on('request', on_request)
    p.on('requestfinished', on_finished)
    p.on('requestfailed', on_failed)

    # Live envs: nothing but reads ever leaves the bot's browser.
    if is_live(env) and not C.allow_writes:
        def guard(route):
            req = route.request
            # Refreshing the sign-in token is allowed, so a signed-in run doesn't get logged out halfway.
            token_refresh = re.search(r'/auth/(refresh|token)(/|\?|$)', req.url, re.I)
            try:
                if req.resource_type in ('fetch', 'xhr') and req.method not in ('GET', 'HEAD', 'OPTIONS') and not token_refresh and not read_only_post(req, env):
                    blocked.append(f'{req.method} {short(req.url, 140)}')
                    blocked_reqs.add(req)
                    # Answer it here instead of aborting: an aborted request logs a console error the page didn't cause.
                    return route.fulfill(status=204, body='')
                return route.fallback()
            except Exception:
                pass
        p.route('**/*', guard)

    steps = []
    sub_pages = []
    # Every form field the bot has seen on this page so far (labels, placeholders, aria-labels), popups included —
    # compared at the end with the fields the code renders (rules/next.auto.yml).
    seen_fields = set()

    def collect_fields():
        try:
            for t in p.evaluate(JS_COLLECT_FIELDS):
                seen_fields.add(t)
        except Exception:
            pass

    def fields_check():
        want = rule.get('fields') or []
        if not want:
            return
        collect_fields()

        def norm2(t):
            return re.sub(r'\s+', ' ', js_str(t).replace('*', '')).strip().lower()
        seen = list(seen_fields)

        def has(t):
            t = norm2(t)
            return bool(t) and any(x == t or t in x or (len(x) >= 4 and x in t) for x in seen)

        def name(f):
            return f'"{tpl(nn(f.get("label"), f.get("placeholder")))}"{" (required)" if f.get("required") else ""}'
        found_ids = {id(f) for f in want if has(f.get('label')) or has(f.get('placeholder'))}
        found = [f for f in want if id(f) in found_ids]
        missing = [f for f in want if id(f) not in found_ids]

        def lst(arr, where):
            return '; '.join(f"{name(f)}{(' — ' + js_str(f['from']) if 'from' in f else ' — undefined') if where else ''}" for f in arr)
        record('Fields', 'Every field in the code is on the page', f'{len(want)} field(s) the code renders here', 'UNCLEAR' if missing else 'PASS',
               f"{len(found)} of {len(want)} seen{(': ' + lst(found, False)) if found else ''}.{f' Not reached in this run (behind a step, a choice, a sign-in or another popup — or no longer shown): {lst(missing, True)}.' if missing else ''}",
               {'fields': [{**f, 'seen': id(f) in found_ids} for f in want]})

    # ---------- API tests: like a tester with Postman, on the calls this page made ----------
    # 1. page-load calls: count, slowest, the same call made twice
    # 2. each endpoint's response: valid JSON when it says JSON, no HTML page instead of data, size
    # 3. edge inputs (GET only, never on prod): -1, 0, huge, letters for numbers, <script>, SQL quote, 2000 chars,
    #    Tamil + emoji, an id that doesn't exist — never a 5xx, never the <script> sent back as HTML
    # 4. signed-in runs: the same call without the sign-in must answer 401 / 403
    def api_checks():
        if rule.get('apiTests') is False:
            return
        calls = [a for a in api_log if not a.get('faked') and a['status'] != 'blocked by bot' and api_re.search(a['url'])]
        if not calls:
            return

        def key(a):
            return f"{a['method']} {a['url']}"

        def endpoint(u):
            try:
                x = pathname_of(u)
                x = re.sub(r'/[0-9a-f]{8}-[0-9a-f-]{27,}(?=/|$)', '/:id', x, flags=re.I)
                return re.sub(r'/\d{2,}(?=/|$)', '/:id', x, flags=re.A)
            except Exception:
                return u
        # 1
        counts: dict = {}
        for a in calls:
            counts[key(a)] = counts.get(key(a), 0) + 1
        dupes = [(k, n) for k, n in counts.items() if n > 1]
        slowest = sorted(calls, key=lambda a: -a['ms'])[0]
        errors = [a for a in calls if not is_num(a['status']) or a['status'] >= 400]
        msg = f"{len(calls)} call(s) to {len(set(a['method'] + ' ' + endpoint(a['url']) for a in calls))} endpoint(s); slowest {slowest['method']} {endpoint(slowest['url'])} {fmt_ms(slowest['ms'])}."
        if errors:
            msg += f" Failed: {'; '.join(f'''{tpl(a['status'])} {a['method']} {endpoint(a['url'])}''' for a in errors[:4])}."
        if dupes:
            msg += f" Made more than once (wasted calls): {'; '.join(f'''{short(re.sub(r'^(\w+) https?://[^/]+', r'\1 ', k, count=1), 80)} ×{n}''' for k, n in dupes[:4])}."
        else:
            msg += ' No call was made twice.'
        record('API tests', 'Calls the page makes', 'Each call made once, answered OK and fast', 'FAIL' if errors else 'UNCLEAR' if dupes else 'PASS', msg)

        # 2 + 3 + 4, one step per GET endpoint (up to 8)
        seen = set()
        gets = []
        for a in calls:
            if a['method'] == 'GET' and is_num(a['status']) and a['status'] < 400 and endpoint(a['url']) not in seen:
                seen.add(endpoint(a['url']))
                gets.append(a)
        gets = gets[:8]
        probe_allowed = env != 'prod'
        anon = None
        try:
            for a in gets:
                if not budget():
                    break
                rows = []
                V = {'v': 'PASS'}

                def bad(v):
                    if v == 'FAIL' or (v == 'UNCLEAR' and V['v'] == 'PASS'):
                        V['v'] = v
                body = a.get('body') or ''
                says_json = bool(re.search('json', a.get('type') or '', re.I))
                looks_json = bool(re.match(r'^\s*[\[{]', body))
                json_ok = None
                if says_json or looks_json:
                    try:
                        json_parse(body)
                        json_ok = True
                    except Exception:
                        json_ok = None if body.endswith('…') else False
                is_html = bool(re.search('html', a.get('type') or '', re.I))
                rows.append({'test': 'Response format', 'sent': '(as the page sent it)', 'status': a['status'], 'ms': a['ms'], 'size': a['size'],
                             'result': 'an HTML page, not data ✗' if is_html else 'says JSON but is not valid JSON ✗' if json_ok is False else 'valid JSON ✓' if json_ok else 'JSON (too large to check all of it here) ✓' if says_json else f"{a.get('type') or 'no content type'}",
                             'ok': not is_html and json_ok is not False})
                if is_html or json_ok is False:
                    bad('FAIL')
                if a['size'] > 1.5e6:
                    rows.append({'test': 'Response size', 'sent': '', 'status': a['status'], 'ms': a['ms'], 'size': a['size'], 'result': f"{to_fixed(a['size'] / 1e6, 1)} MB — very large for one call", 'ok': False})
                    bad('UNCLEAR')

                headers = {k: v for k, v in (headers_of.get(id(a)) or {}).items() if not re.match(r'^(host|content-length|connection|accept-encoding|:)', k, re.I)}

                def send(ctx, u, h):
                    t = now_ms()
                    try:
                        r = ctx.get(u, headers=h, timeout=20000, fail_on_status_code=False, max_redirects=0)
                        try:
                            txt = r.body().decode('utf-8', 'replace')
                        except Exception:
                            txt = ''
                        return {'status': r.status, 'ms': now_ms() - t, 'size': js_len(txt), 'type': r.headers.get('content-type', ''), 'txt': txt}
                    except Exception as e:
                        return {'status': 'no answer', 'ms': now_ms() - t, 'size': 0, 'type': '', 'txt': err_msg(e).split('\n')[0]}

                if probe_allowed:
                    u0 = a['url']
                    variants = []
                    for k, v in url_params(u0)[:4]:
                        num = bool(re.match(r'^-?\d+$', v, re.A)) or bool(re.match(r'^(page|limit|size|offset|per_?page|count|skip|take)$', k, re.I))
                        tries = [('-1', 'negative'), ('0', 'zero'), ('99999999', 'huge'), ('abc', 'letters for a number')] if num else \
                            [('<script>alert(1)</script>', 'script tag'), ("' OR '1'='1", 'SQL quote'), ('a' * 2000, '2000 characters'), ('தமிழ் 😀', 'Tamil + emoji'), ('', 'empty')]
                        for val, what in tries:
                            variants.append((f'{k} = {what}', url_set_param(u0, k, val), val))
                    # an id in the path that doesn't exist
                    id_re = re.compile(r'/([0-9a-f]{8}-[0-9a-f-]{27,}|\d{2,})(?=/|$)', re.I | re.A)
                    if id_re.search(pathname_of(u0)):
                        variants.append(('id that does not exist', url_set_path(u0, id_re.sub('/00000000-0000-0000-0000-000000000000', pathname_of(u0), count=1)), ''))
                    if not urlsplit(u0).query:
                        for k, val, what in [('page', '-1', 'page = -1'), ('limit', '100000', 'limit = 100000')]:
                            variants.append((what, url_set_param(u0, k, val), val))
                    for what, u, val in variants[:14]:
                        r = send(p.request, u, headers)
                        reflected = bool(re.search(r'<script>alert\(1\)</script>', r['txt'])) and bool(re.search('html', r['type'], re.I))
                        ok = r['status'] != 'no answer' and not (is_num(r['status']) and r['status'] >= 500) and not reflected
                        rows.append({'test': what, 'sent': short(val or re.sub(r'^https?://[^/]+', '', u, count=1), 60), 'status': r['status'], 'ms': r['ms'], 'size': r['size'],
                                     'result': 'sends the <script> back as HTML — XSS risk ✗' if reflected else f"server error ✗ {short(re.sub(r'\s+', ' ', r['txt']), 80)}" if is_num(r['status']) and r['status'] >= 500 else f"no answer ✗ {short(r['txt'], 60)}" if r['status'] == 'no answer' else 'refused cleanly ✓' if r['status'] >= 400 else 'handled ✓',
                                     'ok': ok})
                        if not ok:
                            bad('FAIL')

                if auth == 'in' and (headers.get('authorization') or headers.get('cookie')):
                    if anon is None:
                        anon = C.pw.request.new_context(ignore_https_errors=True)
                    h = {k: v for k, v in headers.items() if not re.match(r'^(authorization|cookie|x-api-key)$', k, re.I)}
                    r = send(anon, a['url'], h)
                    opened = is_num(r['status']) and r['status'] < 300 and r['size'] > 2 and abs(r['size'] - a['size']) <= max(50, a['size'] * 0.05)
                    rows.append({'test': 'Without sign-in', 'sent': 'same call, no token / cookie', 'status': r['status'], 'ms': r['ms'], 'size': r['size'],
                                 'result': 'refused ✓' if r['status'] in (401, 403) else 'returns the same data without sign-in — fine only if it is public ⚠' if opened else f"answered {tpl(r['status'])}", 'ok': not opened})
                    if opened:
                        bad('UNCLEAR')

                failed_rows = [r for r in rows if not r['ok']]
                record('API tests', f"{a['method']} {short(endpoint(a['url']), 70)}", 'Valid response; bad inputs refused cleanly (never a 5xx); needs sign-in when it should' if probe_allowed else 'Valid response (edge inputs are not sent to prod)', V['v'],
                       f"{len(rows)} check(s), {(str(len(failed_rows)) + ' need a look: ' + '; '.join(f'''{r['test']} → {tpl(r['status'])} {r['result']}''' for r in failed_rows[:3])) if failed_rows else 'all fine'}.{'' if probe_allowed else ' Edge inputs are only sent on local / test.'}",
                       {'apiProbe': {'url': re.sub(r'^https?://[^/]+', '', a['url'], count=1), 'rows': rows}})
        finally:
            if anon is not None:
                safe(lambda: anon.dispose())

    # a second screenshot taken during the step: the choice being made, outlined
    def outline_and_shoot(loc, name):
        try:
            safe(lambda: loc.scroll_into_view_if_needed(timeout=1500))
            loc.evaluate("""(el) => {
        el.setAttribute('data-qa-pick', '');
        el.style.setProperty('outline', '3px solid #2563eb', 'important');
        el.style.setProperty('outline-offset', '2px', 'important');
        el.style.setProperty('background', 'rgba(37,99,235,.12)', 'important');
      }""")
            file = f'shots/p{S.n + 1:03d}-{tag}.png'
            p.screenshot(path=str(DIR / file))
            S.pickedShot = {'file': file, 'name': name}
            safe(lambda: loc.evaluate("(el) => { el.removeAttribute('data-qa-pick'); ['outline', 'outline-offset', 'background'].forEach((k) => el.style.removeProperty(k)); }"))
        except Exception:
            pass

    deep_done = set()  # one linked page per kind is tested in full (from tabs, buttons and links)
    tag = f"{env}{('-' + auth) if len(C.AUTH_MODES) > 1 else ''}-{viewport}{'' if path == proj['defaultPath'] else re.sub(r'[^a-z0-9]+', '-', path, flags=re.I)[:60]}"

    def budget():
        return len(steps) < C.MAX_STEPS

    # In-page facts used by most checks.
    def facts():
        return p.evaluate(JS_FACTS, {'countText': nn(rule.get('count'), None), 'results': nn(rule.get('results'), S.learned),
                                     'mustNotShow': list(DEFAULTS['mustNotShow']) + list(rule.get('mustNotShow') or [])})

    def facts_or_none():
        try:
            return facts()
        except Exception:
            return None

    def record(group, label, expect, verdict, reason, extra=None):
        S.n += 1
        shot = f'shots/s{S.n:03d}-{tag}.png'
        # Scroll to the element this step was about and outline it, so the screenshot shows exactly what was tested.
        marked = False
        if S.spot is not None:
            try:
                if S.spot.count():
                    S.spot.first.scroll_into_view_if_needed(timeout=2000)
                    S.spot.first.evaluate(JS_SPOT_MARK, '#dc2626' if verdict == 'FAIL' else '#16a34a' if verdict == 'PASS' else '#d97706')
                    marked = True
            except Exception:
                pass
        collect_fields()
        safe(lambda: p.screenshot(path=str(DIR / shot)))
        if marked:
            safe(lambda: p.evaluate("() => document.querySelectorAll('[data-qa-spot]').forEach((el) => { el.removeAttribute('data-qa-spot'); ['outline', 'outline-offset', 'box-shadow', 'border-radius'].forEach((k) => el.style.removeProperty(k)); })"))
        S.spot = None
        step = {'target': tid, 'viewport': viewport, 'page': path, 'group': group, 'label': label, 'expect': expect, 'url': p.url,
                'verdict': verdict, 'reason': reason, 'consoleErrors': list(S.consoleErrors), 'failed': list(S.failed), 'shot': shot, 'api': list(S.stepApi), **(extra or {})}
        if S.pickedShot:
            step['pickedShot'] = S.pickedShot['file']
            step['picked'] = S.pickedShot['name']
        S.pickedShot = None
        S.stepApi = []
        steps.append(step)
        partial.append(step)  # kept even if the run stops halfway (e.g. the window is closed)
        mark = {'PASS': '✓', 'FAIL': '✗', 'UNCLEAR': '?', 'SKIPPED': '-'}.get(verdict, '?')
        # "[test · mobile · signed in]" only when the run has more than one env / screen size / login state.
        where = [x for x in [env if len(C.envs) > 1 else None, viewport if len(C.viewports) > 1 else None, AUTH_LABEL[auth] if len(C.AUTH_MODES) > 1 else None] if x]
        log(f"  {mark} {('[' + ' · '.join(where) + '] ') if where else ''}{group}: {label}{'' if verdict == 'PASS' else f' — {reason}'}")
        return step

    seen_errors = set()  # the same console error is reported once per page

    # Common checks after any step: errors, UI breaks, words that should never show, slow steps.
    def problems(f, ms):
        out = []
        errs = [e for e in S.consoleErrors if not re.search(r'favicon|third-party|DevTools', e, re.I) and e[:120] not in seen_errors]
        for e in errs:
            seen_errors.add(e[:120])
        if errs:
            out.append(f'console error: {short(errs[0], 120)}')
        # The page's own requests (same site or its API) fail the step; files from other sites (company logos, trackers)
        # are only noted — a logo that really shows broken is caught by the broken-image check.

        def own(x):
            return host_of(base) in x or bool(api_re.search(x))
        fails = [x for x in S.failed if not ignore_re.search(x) and own(x) and ('req:' + x[:120]) not in seen_errors]
        for x in fails:
            seen_errors.add('req:' + x[:120])
        outside = [x for x in S.failed if not ignore_re.search(x) and not own(x)]
        S.noteOutside = f" Note: {len(outside)} file(s) from other sites didn't load (e.g. {short(re.sub(r'^\S+ \S+ ', '', outside[0], count=1), 70)})." if outside else ''
        if fails:
            out.append(f'request failed: {short(fails[0], 120)}')
        if f['hscroll']:
            out.append('page scrolls sideways')
        if f['offscreen'] > 0:
            out.append(f"{f['offscreen']} element(s) spill past the right edge")
        if f['brokenImgs']:
            out.append(f"broken image: {short(f['brokenImgs'][0], 80)}")
        if f['bad']:
            out.append(f"""shows "{'", "'.join(f['bad'])}\"""")
        if f['blank']:
            out.append('page is blank')
        slow_ms = nn(rule.get('slowMs'), DEFAULTS['slowMs'])
        slow_api = sorted([a for a in S.stepApi if a['ms'] > slow_ms], key=lambda a: -a['ms'])
        if slow_api:
            sa = slow_api[0]
            out.append(f"slow API: {sa['method']} {short(re.sub(r'^https?://[^/]+', '', sa['url'], count=1), 70)} took {fmt_ms(sa['ms'])}")
        elif ms > slow_ms * 2 and S.currentGroup not in ('Form', 'Fields', 'Upload'):
            out.append(f'slow: {fmt_ms(ms)} until the page settled')
        return out

    # Do one action, then judge it: `judge(before, after)` returns (verdict, reason) or None for "just the common checks".
    def act(group, label, expect, action, judge=None):
        if not budget():
            return None
        S.currentGroup = group
        S.consoleErrors = []
        S.failed = []
        S.stepApi = []
        before = facts_or_none()
        t0 = now_ms()
        error = None
        try:
            action()
        except Exception as e:
            error = short(err_str(e).split('\n')[0], 160)
        settle(p)
        ms = now_ms() - t0
        after = facts_or_none()
        if not after:
            # the click opened another page and it was still loading — wait a moment and read again
            safe(lambda: p.wait_for_load_state('domcontentloaded'))
            p.wait_for_timeout(1500)
            after = facts_or_none()
        if error:
            return record(group, label, expect, 'UNCLEAR', f"The bot couldn't do this step: {error}", {'ms': ms})
        if not after:
            return record(group, label, expect, 'UNCLEAR', 'Page state could not be read after the step.', {'ms': ms})
        issues = problems(after, ms)
        verdict = 'PASS'
        reason = 'Did what it should; no errors.'
        if judge:
            j = judge(before, after)
            if j:
                verdict, reason = j
        if issues and verdict == 'PASS':
            verdict = 'FAIL'
            reason = '; '.join(issues)
        elif issues:
            reason += f" Also: {'; '.join(issues)}."
        reason += S.noteOutside
        return record(group, label, expect, verdict, reason, {'ms': ms})

    def go():
        safe(lambda: p.goto(url, wait_until='domcontentloaded', timeout=45000))
        if p.url.startswith('chrome-error'):
            p.wait_for_timeout(2000)
            safe(lambda: p.goto(url, wait_until='domcontentloaded', timeout=45000))

    # Ready = no skeleton / "Loading…" any more and nothing still disabled because it's loading. Slow servers (test)
    # can take several seconds; without this the bot sees disabled filters and 0 cards and skips them.
    def wait_ready(max_ms=20000):
        until = now_ms() + max_ms
        last = ''
        stable_since = now_ms()
        while now_ms() < until:
            f = facts_or_none()
            disabled = sel_count(p.locator('button[aria-haspopup]:disabled, [role=combobox][aria-disabled=true], select:disabled'))
            sig = f"{len(f['items'])}|{tpl(f['countLine'])}|{disabled}" if f else ''
            if sig != last:
                last = sig
                stable_since = now_ms()
            loading = not f or f['skeleton'] or f['loadingText']
            if not loading and now_ms() - stable_since >= 700:
                return f
            p.wait_for_timeout(300)
        return facts_or_none()

    def open_():
        S.stepApi = []
        go()
        settle(p, 500)
        wait_ready(15000)
        S.stepApi = []

    def api_export():
        return [{**a, 'target': tid, 'viewport': viewport, 'page': path} for a in api_log]

    # ---------- 1. open ----------
    status = None
    try:
        # One retry: the test servers sometimes drop the first request.
        try:
            res = p.goto(url, wait_until='domcontentloaded', timeout=45000)
        except Exception as e:
            log(f"  … {url} didn't load ({short(err_str(e).split(chr(10))[0], 80)}); retrying once")
            p.wait_for_timeout(3000)
            res = p.goto(url, wait_until='domcontentloaded', timeout=60000)
        status = res.status if res else None
        settle(p, 1500)
    except Exception as e:
        record('Page', f'Open {path}', 'Page loads', 'FAIL', f'Could not open: {short(err_str(e), 160)}')
        p.close()
        return {'steps': steps, 'status': status, 'finalUrl': url, 'title': None, 'blocked': blocked}
    first = wait_ready() or facts()
    if not rule.get('results') and first.get('groupSel'):
        S.learned = first['groupSel']
    # Sent somewhere else (a page that needs sign-in, an employer-only page…): say where, and don't test the other page as if it were this one.
    landed_origin = origin_of(first['url'])
    landed_path = pathname_of(first['url'])
    same_page = landed_origin == origin_of(base) and (re.sub(r'/$', '', landed_path) or '/') == (re.sub(r'/$', '', path.split('?')[0]) or '/')
    same_site = landed_origin == origin_of(base)
    to_path = landed_path + search_of(first['url']) if same_site else first['url']
    to_login = bool(re.search(r'auth=|login|signin|sign-in|^/$|^/apps/?$', to_path if same_site else ''))
    if not same_page and same_site and not to_login:
        # Redirected to another page of the same site: say so, then test the page it landed on.
        record('Page', f'Open {path}', 'The page opens', 'PASS', f'Redirects to {to_path} — testing that page.')
        path = to_path
        url = base + path
        rule = page_rules(path)
    elif not same_page:
        to = to_path
        needs_sign_in = auth == 'out' and to_login
        record('Page', f'Open {path}', 'The page itself opens', 'SKIPPED' if needs_sign_in else 'UNCLEAR',
               f"Needs sign-in: a signed-out visitor is sent to {to}.{' See the signed-in run for this page.' if 'in' in C.AUTH_MODES else ' Test it signed in (--signed-in or \"Before and after login\").'}" if needs_sign_in else f'Opened {to} instead of {path}.')
        p.close()
        return {'steps': steps, 'status': status, 'finalUrl': first['url'], 'title': first['title'], 'blocked': blocked, 'apiLog': api_export()}
    # A sign-in popup over the page as soon as it opens: the page needs sign-in (everything else would click the popup).
    auth_dlg = p.locator('[role=dialog]:visible, [role=alertdialog]:visible').last
    if auth == 'out' and auth_dlg.count() and safe(lambda: auth_dlg.evaluate(JS_AUTH_FORM), False):
        record('Page', f'Open {path}', 'The page itself opens', 'SKIPPED', f"Needs sign-in: a signed-out visitor gets the sign-in popup on top of the page.{' See the signed-in run for this page.' if 'in' in C.AUTH_MODES else ' Test it signed in (--signed-in or \"Before and after login\").'}")
        p.close()
        return {'steps': steps, 'status': status, 'finalUrl': first['url'], 'title': first['title'], 'blocked': blocked, 'apiLog': api_export()}
    issues0 = problems(first, 0)
    record('Page', f'Open {path}', 'Page loads with content', 'FAIL' if status and status >= 400 else 'FAIL' if issues0 else 'PASS',
           (f'HTTP {status}' if status and status >= 400 else '; '.join(issues0) if issues0 else f"Loaded ({len(first['items'])} result cards found{(', \"' + first['countLine'].strip() + '\"') if first['countLine'] else ''}).") + S.noteOutside)
    safe(lambda: p.screenshot(path=str(DIR / f'shots/{tag}-full.png'), full_page=True))
    full_shot = f'shots/{tag}-full.png'
    if re.sub(r'/$', '', first['url']) != re.sub(r'/$', '', url):
        report['notes'].append(f"{env}: {path} sent the browser to {first['url']}.")

    # ---------- 2. rules: text that must / must not show ----------
    body_text = safe(lambda: p.locator('body').inner_text(), '')
    for want in rule.get('mustShow') or []:
        want = js_str(want)
        record('Rules', f'Shows "{want}"', f'"{want}" is on the page', 'PASS' if want in body_text else 'FAIL', 'Found.' if want in body_text else f'"{want}" is not on the page.')

    # ---------- 2b. UI: colours, fonts, borders, radius against the page's own design tokens ----------
    try:
        api_checks()
    except Exception as e:
        record('API tests', "Test the page's API calls", 'Runs', 'UNCLEAR', f'The API tests stopped: {short(err_msg(e), 160)}')
    d_ui = DEFAULTS.get('ui') or {}
    r_ui = rule.get('ui') or {}
    try:
        check_ui(p, {**d_ui, **r_ui, 'expect': {**(d_ui.get('expect') or {}), **(r_ui.get('expect') or {})}}, record)
    except Exception as e:
        record('UI', 'Check the UI against the design tokens', 'Runs', 'UNCLEAR', f'The UI check stopped: {short(err_msg(e), 160)}')

    if '--only-page' in C.flags:
        fields_check()
        p.close()
        return {'steps': steps, 'status': status, 'finalUrl': first['url'], 'title': first['title'], 'fullShot': full_shot, 'blocked': blocked}

    main = p.locator('main').first
    scope = main if main.count() else p.locator('body')

    def count(f):
        if f and f.get('countLine'):
            return number_in(f['countLine'])
        return len(f['items']) if f and f.get('items') is not None else None

    writes_blocked = is_live(env) and not C.allow_writes

    # ---------- form helpers ----------
    # A valid test value for a field, from its type, name, label and placeholder.
    def value_for(f):
        key = f"{tpl(f.get('type'))} {tpl(f.get('name'))} {tpl(f.get('label'))} {tpl(f.get('placeholder'))} {tpl(f.get('autocomplete'))}".lower()
        typ = f.get('type')
        today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        if typ == 'email' or re.search(r'e-?mail', key):
            return 'qa.bot.test@example.com'
        if typ == 'tel' or re.search(r'phone|mobile|whatsapp|contact no', key):
            return '9000000000'
        if re.search('linkedin', key):
            return 'https://www.linkedin.com/in/qa-bot-test'
        if re.search('github', key):
            return 'https://github.com/qa-bot-test'
        if typ == 'url' or re.search(r'url|website|portfolio|link', key):
            return 'https://example.com/qa-bot'
        if typ == 'date':
            return today
        if typ == 'month':
            return today[:7]
        if typ == 'time':
            return '10:30'
        if re.search(r'pin ?code|zip|postal', key):
            return '600001'
        if re.search(r'salary|ctc|stipend|pay|compensation|amount|price|budget', key):
            return '600000' if re.search(r'max|maximum|upper|\bto\b', key, re.A) else '300000'
        if re.search('experience', key):
            return '5' if re.search(r'max|maximum|\bto\b', key, re.A) else '1'
        if re.search('year', key) and not re.search(r'per year|/year|a year', key):
            return '2020'
        if typ == 'number' or re.search(r'experience|years|age|count|amount|salary|ctc|number|qty', key):
            fmin, fmax = f.get('min'), f.get('max')
            mn = js_num(fmin) if fmin != '' and not is_nan(js_num(fmin)) else 1
            mx = js_num(fmax) if fmax != '' and not is_nan(js_num(fmax)) else mn + 10
            return num_str(min(mx, max(mn, mn + 2)))
        if re.search(r'first ?name', key):
            return 'QA'
        if re.search(r'last ?name|surname', key):
            return 'Bot'
        if re.search('name', key):
            return 'QA Bot Test'
        if re.search(r'city|location|town', key):
            return 'Chennai'
        if re.search('state', key):
            return 'Tamil Nadu'
        if re.search('country', key):
            return 'India'
        if re.search(r'company|organi[sz]ation|employer', key):
            return 'QA Bot Pvt Ltd'
        if re.search(r'title|role|designation|position', key):
            return 'QA Engineer'
        if re.search(r'college|university|school|institute', key):
            return 'Anna University'
        if re.search(r'degree|course|qualification', key):
            return 'B.E. Computer Science'
        if re.search('skill', key):
            return 'Testing'
        if re.search(r'otp|code|captcha', key):
            return None  # never typed
        v = 'This text was filled in by the QA bot to check the form.' if f.get('tag') == 'textarea' else 'QA Bot Test'
        if (f.get('maxlength') or 0) > 0:
            v = v[:f['maxlength']]
        if (f.get('minlength') or 0) > len(v):
            v = v.ljust(f['minlength'], 'x')
        return v

    def errors_in(container):
        return safe(lambda: container.evaluate(JS_ERRORS_IN), {'fields': [], 'msgs': []})

    # Is this field showing an error right now? Its own aria-invalid / browser validity, or an error-looking message next
    # to it (described-by, or new text in its little wrapper).
    def field_error(el):
        return safe(lambda: el.evaluate(JS_FIELD_ERROR))

    # One step per field: empty (when required), wrong values for its type, over max length, then a valid value clears it.
    def check_each_field(container, where, no_submit=False):
        lst = safe(lambda: container.locator(FIELD_SEL).evaluate_all(JS_FIELD_LIST), [])
        # no_submit (sign-in / sign-up forms): an empty locator, so the button is never pressed
        submit_btn = container.locator('[data-qa-never-matches]') if no_submit else main_submit(container)
        for f in lst:
            if not budget():
                break
            if f['disabled'] or f['type'] in ('checkbox', 'radio', 'range', 'color', 'hidden') or f['tag'] == 'select':
                continue
            el = container.locator(FIELD_SEL).nth(f['i'])
            label = re.sub(r'\s*\*\s*$', '', f['label'] or f['name'] or f['type'])[:40]
            key = f"{f['type']} {f['name']} {f['label']} {f['placeholder']} {f['autocomplete']}".lower()
            tries = []
            if f['required']:
                tries.append(('empty', '', True, None))

            # the field rule for this field (rules/<project>.fields.yml, set in the app): first one whose words match
            def matches(r):
                try:
                    return bool(re.search(js_str(r['match']), f"{f['label']} {f['placeholder']} {f['name']} {f['autocomplete']}".strip(), re.I))
                except Exception:
                    return False
            fr = next((r for r in C.FIELD_RULES if (not r.get('page') or r.get('page') == '*' or key_matches(r['page'], path)) and matches(r)), None)
            good_override = None
            if fr:
                allow = js_str(fr.get('allow') or 'any').lower()
                mn = js_num(fr.get('min'))
                mn = 0 if is_nan(mn) or not mn else mn
                mx = js_num(fr.get('max'))
                mx = 0 if is_nan(mx) or not mx else mx
                BAD = {
                    'digits': [('letters', 'abcd', re.compile('[a-z]', re.I)), ('special characters', '!@#$%', re.compile('[!@#$%]')), ('digits mixed with letters and symbols', '98a7@6#5', re.compile('[a-z@#]', re.I)), ('spaces inside', '98 76', re.compile(r'\s'))],
                    'letters': [('digits', '12345', re.compile(r'\d')), ('special characters', '@#$%!', re.compile('[@#$%!]')), ('letters with digits', 'John123', re.compile(r'\d')), ('letters with symbols', 'Ravi@#', re.compile('[@#]')), ('punctuation', "Ravi.K-O'N", re.compile(r"[.'-]"))],
                    'name': [('digits', '12345', re.compile(r'\d')), ('special characters', '@#$%!', re.compile('[@#$%!]')), ('letters with digits', 'John123', re.compile(r'\d')), ('letters with symbols', 'Ravi@#', re.compile('[@#]'))],
                    'alphanumeric': [('special characters', '@#$%!', re.compile('[@#$%!]')), ('letters with symbols', 'abc@123', re.compile('[@]'))],
                    'email': [('wrong email', 'not-an-email', None), ('no domain', 'qa.bot@', None)],
                    'url': [('wrong link', 'not a url', None)],
                }.get(allow, [])
                for what, v, badc in BAD:
                    tries.append((what, v, True, badc))
                unit = '9' if allow == 'digits' else 'a1' if allow == 'alphanumeric' else 'a'
                if mn > 1:
                    tries.append((f'too short ({num_str(mn - 1)} of min {num_str(mn)})', (unit * int(mn))[:int(mn) - 1], True, None))
                if mx > 0:
                    tries.append((f'too long ({num_str(mx + 5)}, max {num_str(mx)})', (unit * int(mx + 5))[:int(mx + 5)], True, re.compile(f'^.{{{num_str(mx + 1)},}}$')))
                if fr.get('required') and not any(t[0] == 'empty' for t in tries):
                    f['required'] = True
                    tries.insert(0, ('empty', '', True, None))
                ln = max(mn, min(mx or 10, 10))
                good_override = {'digits': ('9876543210' + '0' * 20)[:int(ln) or 10], 'letters': 'Ravi Kumar', 'name': "Ravi O'Neil", 'alphanumeric': 'Test 123', 'email': 'qa.bot@example.com', 'url': 'https://example.com'}.get(allow)
                if good_override and mx and len(good_override) > mx:
                    good_override = good_override[:int(mx)]
            elif f['type'] == 'email' or re.search(r'e-?mail', key):
                tries.append(('wrong email', 'not-an-email', True, None))
            elif f['type'] == 'url' or re.search(r'url|website|linkedin|github|portfolio', key):
                tries.append(('wrong link', 'not a url', True, None))
            elif f['type'] == 'number':
                if f['min'] != '':
                    tries.append(('below the minimum', num_str(js_num(f['min']) - 1), True, None))
                if f['max'] != '':
                    tries.append(('above the maximum', num_str(js_num(f['max']) + 1), True, None))
            if f['required'] and f['tag'] != 'select' and f['type'] != 'number':
                tries.append(('only spaces', '   ', None, None))
            good = nn(good_override, value_for(f))
            results = []
            V = {'v': 'PASS'}
            S.spot = el
            rule_text = f"Rule \"{fr['match']}\": {fr.get('allow') or 'any'}{(', min ' + js_str(fr['min'])) if fr.get('min') else ''}{(', max ' + js_str(fr['max'])) if fr.get('max') else ''}{', required' if fr.get('required') else ''} — " if fr else ''

            def action(el=el, tries=tries, f=f, good=good, results=results, V=V, submit_btn=submit_btn):
                for what, v, should_err, bad_chars in tries:
                    # type it like a user (keystrokes), so input masks that drop bad characters get the chance to
                    safe(lambda: el.fill(''))
                    try:
                        el.press_sequentially(v, delay=15)
                    except Exception:
                        safe(lambda: el.fill(v))
                    safe(lambda: el.blur())
                    p.wait_for_timeout(250)
                    # the field didn't take the bad characters at all → refused, which is fine
                    if bad_chars:
                        kept = safe(lambda: el.input_value(), '')
                        if not bad_chars.search(kept):
                            results.append(f'{what} "{v}" → refused (kept "{short(kept, 20)}") ✓')
                            continue
                    err = field_error(el)
                    if not err and should_err and sel_count(submit_btn):
                        # many forms only show errors after Submit (the request is answered by the bot on test / prod)
                        if writes_blocked or not is_live(env):
                            safe(lambda: submit_btn.click(timeout=3000))
                            p.wait_for_timeout(500)
                            err = field_error(el)
                    if should_err is None:
                        results.append(f"{what} → {'error ✓' if err else 'accepted (note)'}")
                    elif should_err and err:
                        results.append(f"{what}{(' \"' + v + '\"') if bad_chars else ''} → \"{short(err, 40)}\" ✓")
                    elif should_err and not err and sel_count(submit_btn) and not (writes_blocked or not is_live(env)):
                        results.append(f'{what} → no error yet (this form may only check on submit; not pressed because saves are real)')
                        if V['v'] == 'PASS':
                            V['v'] = 'UNCLEAR'
                    elif should_err and not err:
                        results.append(f"{what} \"{v}\" → accepted as \"{short(safe(lambda: el.input_value(), ''), 20)}\", no error ✗" if bad_chars else f'{what} → no error ✗')
                        V['v'] = 'FAIL'
                if f['maxlength'] > 0:
                    safe(lambda: el.fill('x' * (f['maxlength'] + 5)))
                    n_len = len(safe(lambda: el.input_value(), ''))
                    if n_len > f['maxlength']:
                        results.append(f"{f['maxlength'] + 5} chars → kept {n_len} (max {f['maxlength']}) ✗")
                        V['v'] = 'FAIL'
                    else:
                        results.append(f'over max → stops at {n_len} ✓')
                if good is not None:
                    safe(lambda: el.fill(good))
                    safe(lambda: el.blur())
                    p.wait_for_timeout(250)
                    err = field_error(el)
                    if err and not re.match(r'^browser:', err):
                        results.append(f'valid "{short(good, 25)}" → still "{short(err, 40)}" ✗')
                        V['v'] = 'FAIL'
                    else:
                        results.append('valid → clears ✓')

            act('Fields', f'{where} · {label}', f'{rule_text}wrong values are refused or show an error; a valid value clears it', action,
                lambda _b, _a, results=results, V=V, label=label: (V['v'] if results else 'PASS', f"{label}: {' · '.join(results)}." if results else f'{label}: accepts input; no rules to check.'))

    # One step per dropdown, radio group and checkbox: pick / tick like a user, screenshot it (the open list with the
    # chosen option outlined, then the field with the choice in it) and check the choice stuck.
    def check_each_choice(container, where):
        def name_of(loc):
            return safe(lambda: loc.evaluate(JS_NAME_OF), '')

        def value_of(loc):
            return safe(lambda: loc.evaluate("(el) => (el.tagName === 'SELECT' ? el.options[el.selectedIndex]?.text : el.value || el.innerText || '').replace(/\\s+/g, ' ').trim()"), '')

        # native <select>
        natives = container.locator('select:visible')
        i, n_ = 0, min(sel_count(natives), 15)
        while i < n_ and budget():
            el = natives.nth(i)
            i += 1
            if safe(lambda: el.is_disabled(), True):
                continue
            # react-aria keeps a hidden <select> behind its own dropdown button: that one is checked as the button
            if safe(lambda: el.evaluate("(e) => { const r = e.getBoundingClientRect(); return r.width < 4 || r.height < 4 || !!e.closest('[aria-hidden=true], [data-react-aria-hidden], [data-a11y-ignore]') || getComputedStyle(e).clip !== 'auto' || +getComputedStyle(e).opacity === 0; }"), True):
                continue
            label = name_of(el) or f'dropdown {i}'
            opts = safe(lambda: el.locator('option').evaluate_all('(os) => os.map((o) => ({ v: o.value, t: o.text.trim(), d: o.disabled }))'), [])
            real = [o for o in opts if not o['d'] and o['v'] != '' and not re.match(r'^select|^choose|^--', o['t'], re.I)]
            pick = real[1] if len(real) > 1 else next((o for o in opts if not o['d'] and o['v'] != ''), None)
            S.spot = el

            def act_native(el=el, pick=pick):
                if pick:
                    safe(lambda: el.select_option(pick['v']))

            def judge_native(_b, _a, el=el, pick=pick, label=label, opts=opts):
                v = value_of(el)
                if not pick:
                    return ('UNCLEAR', f'{label}: no option to pick ({len(opts)} option(s)).')
                return ('PASS', f"{label}: picked \"{pick['t']}\" ({len(opts)} options).") if v == pick['t'] else ('FAIL', f"{label}: picked \"{pick['t']}\" but it shows \"{v}\".")
            act('Fields', f'{where} · {label}', 'Pick an option; it shows as chosen', act_native, judge_native)

        # dropdowns built from buttons / comboboxes (react-aria Select, ComboBox, MultiSelect)
        drops = container.locator('button[aria-haspopup=listbox]:visible, [role=combobox]:visible')
        i, n_ = 0, min(sel_count(drops), 20)
        while i < n_ and budget():
            el = drops.nth(i)
            i += 1
            if safe(lambda: el.is_disabled(), True):
                continue
            label = name_of(el) or f'dropdown {i}'
            before = value_of(el)
            ch = {'picked': None, 'total': 0}
            S.spot = el

            def act_drop(el=el, ch=ch):
                safe(lambda: el.click(timeout=3000))
                p.wait_for_timeout(400)
                lst = p.locator('[role=listbox]:visible').last
                opts = lst.locator('[role=option]:visible:not([aria-disabled=true])')
                ch['total'] = sel_count(opts)
                if not ch['total']:
                    return
                k = 1 if ch['total'] > 1 else 0
                ch['picked'] = re.sub(r'\s+', ' ', safe(lambda: opts.nth(k).inner_text(), '') or '').strip()
                outline_and_shoot(opts.nth(k), ch['picked'])
                safe(lambda: opts.nth(k).click(timeout=3000))
                p.wait_for_timeout(400)
                if sel_count(p.locator('[role=listbox]:visible')):
                    safe(lambda: p.keyboard.press('Escape'))  # multi-selects stay open
                p.wait_for_timeout(200)

            def judge_drop(_b, _a, el=el, ch=ch, label=label, before=before):
                if not ch['total']:
                    return ('FAIL', f'{label}: clicked it, but no list of options opened.')
                after = value_of(el)
                field_text = safe(lambda: el.evaluate("(e) => (e.closest('[data-rac], div')?.innerText || '').replace(/\\s+/g, ' ')"), '')
                picked = ch['picked']
                shows = picked.lower()[:25] in (f'{after} {field_text}').lower()
                return ('PASS', f"{label}: {ch['total']} option(s); picked \"{short(picked, 40)}\" and it shows{(' (was \"' + short(before, 30) + '\")') if before and before != after else ''}.") if shows \
                    else ('FAIL', f'{label}: picked "{short(picked, 40)}" but the field shows "{short(after, 40)}".')
            act('Fields', f'{where} · {label}', 'Opens a list; the picked option shows in the field', act_drop, judge_drop)

        # radio groups
        groups = container.locator('[role=radiogroup]:visible')
        i, n_ = 0, min(sel_count(groups), 12)
        while i < n_ and budget():
            g = groups.nth(i)
            i += 1
            label = name_of(g) or f'choice {i}'
            radios = g.locator('input[type=radio], [role=radio]')
            total = sel_count(radios)
            if not total:
                continue
            k = total - 1
            name = safe(lambda: radios.nth(k).evaluate("(r) => (r.closest('label')?.innerText || r.getAttribute('aria-label') || r.parentElement?.innerText || '').replace(/\\s+/g, ' ').trim()"), '')
            S.spot = g

            def act_radio(radios=radios, k=k):
                try:
                    radios.nth(k).check(force=True, timeout=3000)
                except Exception:
                    safe(lambda: radios.nth(k).click(force=True, timeout=3000))
                p.wait_for_timeout(300)

            def judge_radio(_b, _a, radios=radios, k=k, label=label, total=total, name=name):
                on = safe(lambda: radios.evaluate_all("(rs) => rs.map((r) => r.checked || r.getAttribute('aria-checked') === 'true')"), [])
                cnt = len([x for x in on if x])
                on_k = on[k] if k < len(on) else None
                return ('PASS', f'{label}: {total} option(s); picked "{short(name, 40)}", only it is selected.') if on_k and cnt == 1 \
                    else ('FAIL', f"{label}: picked \"{short(name, 40)}\" but {f'{cnt} options are selected' if on_k else 'it is not selected'}.")
            act('Fields', f'{where} · {label}', 'Pick an option; only it is selected', act_radio, judge_radio)

        # checkboxes and switches (outside radio groups)
        boxes = container.locator('input[type=checkbox]:not([role=radiogroup] *), [role=checkbox]:not(input), [role=switch]:not(input)')
        n_boxes = min(sel_count(boxes), 15)
        i = 0
        while i < n_boxes and budget():
            el = boxes.nth(i)
            i += 1
            target = el if safe(lambda: el.is_visible(), False) else el.locator('xpath=ancestor::label[1]')
            if not safe(lambda: target.is_visible(), False) or safe(lambda: el.is_disabled(), False):
                continue
            label = name_of(el) or f'checkbox {i}'

            def state(el=el):
                return safe(lambda: el.evaluate("(e) => e.checked ?? e.getAttribute('aria-checked') === 'true'"))
            was = state()
            S.spot = target

            def act_box(el=el, target=target):
                # a native input (often visually hidden by the UI kit) is clicked in the page, like a user clicking its label
                if safe(lambda: el.evaluate("(e) => e.tagName === 'INPUT'"), False):
                    safe(lambda: el.evaluate('(e) => e.click()'))
                else:
                    safe(lambda: target.click(timeout=3000))
                p.wait_for_timeout(300)

            def judge_box(_b, _a, state=state, was=was, label=label):
                now = state()
                return ('PASS', f"{label}: {'ticked' if now else 'unticked'} ✓.") if now != was else ('FAIL', f"{label}: clicked it, but it stayed {'ticked' if was else 'unticked'}.")
            act('Fields', f'{where} · {label}', 'Ticks and unticks', act_box, judge_box)

    # Fill every field with a valid value, check nothing turns red, press the form's own Save / Submit and report what
    # happened (on test / prod the request is answered by the bot — the report shows what would have been sent).
    def is_auth_form(container):
        return safe(lambda: container.evaluate(JS_AUTH_FORM), False)

    # The form's main button: Publish / Post first, then Next / Continue, then Save / Submit… — never "Save as draft"
    # (that is its own pass) or "Preview".
    def main_submit(container):
        tries = [
            container.get_by_role('button', name=re.compile(r'^(publish|post( (the |a )?job)?|go live|submit)\b', re.I)),
            container.get_by_role('button', name=re.compile(r'^(next|continue|proceed|save (and|&) continue)\b', re.I)),
            container.locator('button[type=submit]:visible, input[type=submit]:visible'),
            container.get_by_role('button', name=re.compile(r'^(save|update|done|create|finish|send|confirm|download)\b', re.I)),
        ]
        for t in tries:
            for b in safe(lambda: t.all(), []):
                nm = (safe(lambda: b.inner_text(), '') or safe(lambda: b.get_attribute('value'), '') or '').strip()
                if DRAFT_RE.search(nm) or re.match('^preview', nm, re.I):
                    continue
                if safe(lambda: b.evaluate("(e) => !!e.closest('nav, [aria-label*=pagin i], [class*=pagination i]')"), False):
                    continue
                if safe(lambda: b.is_visible(), False):
                    return b
        return container.locator('#__none__')

    def fill_and_check(container, where, step_no=1, prefer='submit'):
        if not budget():
            return
        if is_auth_form(container):
            record('Form', f'{where}: sign-in form', 'Opens properly', 'PASS', 'A sign-in / sign-up / OTP form — the bot checks what each field accepts but never sends it (no code / OTP is requested; you sign in yourself with "Signed in" / "Before and after login").')
            # wrong values typed into each field (digits in a name, letters in a phone…) — its button is never pressed
            check_each_field(container, where, no_submit=True)
            return
        # Sections that only appear after "Add experience" / "Add education" / "+ Add skill"… — open each once.
        add_btns = safe(lambda: container.get_by_role('button', name=re.compile(r'^(\+\s*)?add\b|add (another|more|new)|^\+$', re.I)).all(), [])
        opened = 0
        for b in add_btns[:8]:
            nm = (safe(lambda: b.inner_text(), '') or safe(lambda: b.get_attribute('aria-label'), '') or '').strip().split('\n')[0]
            if not nm or NEVER.search(nm) or not safe(lambda: b.is_visible(), False) or safe(lambda: b.is_disabled(), True):
                continue
            try:
                b.click(timeout=4000)
                opened += 1
            except Exception:
                pass
            p.wait_for_timeout(300)
        if opened:
            record('Form', f'{where}: open "Add" sections', 'Every section shows its fields', 'PASS', f'Opened {opened} "Add …" section(s) so their fields can be checked too.')
        check_each_field(container, where)
        check_each_choice(container, where)
        filled = []
        S.spot = container

        def fill_all():
            fields = container.locator(FIELD_SEL).evaluate_all(JS_FILL_FIELDS)
            radios_done = set()
            for f in fields:
                if f['disabled']:
                    continue
                el = container.locator(FIELD_SEL).nth(f['i'])
                label = re.sub(r'\s*\*\s*$', '', (f['label'] or f['name'] or f['placeholder'] or f['type'] or f['tag']).strip().split('\n')[0])[:30]
                if f['tag'] == 'select':
                    opt = safe(lambda: el.locator('option').evaluate_all("(os) => os.find((o) => !o.disabled && o.value !== '')?.textContent.trim()"))
                    if opt:
                        safe(lambda: el.select_option(label=opt))
                        filled.append(f'{label} = {opt}')
                elif f['type'] == 'checkbox':
                    if not f['checked']:
                        safe(lambda: el.check())
                    filled.append(f'{label} ✓')
                elif f['type'] == 'radio':
                    if f['name'] in radios_done:
                        continue
                    radios_done.add(f['name'])
                    safe(lambda: el.check())
                    filled.append(f'{label} ●')
                elif f['type'] in ('range', 'color'):
                    continue
                else:
                    v = value_for(f)
                    if v is None:
                        continue
                    safe(lambda: el.fill(v))
                    safe(lambda: el.blur())
                    filled.append(f'{label} = {v}')
            # custom dropdowns (a button / combobox that opens a list): open each and pick its first real option
            customs = container.locator('button[aria-haspopup=listbox]:visible, button[aria-haspopup=true]:visible, [role=combobox]:visible:not(input):not(select)')
            n_custom = min(sel_count(customs), 20)
            for k in range(n_custom):
                c = customs.nth(k)
                if safe(lambda: c.is_disabled(), True) or safe(lambda: c.evaluate("(e) => !!e.closest('nav')"), False):
                    continue
                cname = (safe(lambda: c.get_attribute('aria-label'), '') or safe(lambda: c.evaluate("(e) => (e.labels && e.labels[0] && e.labels[0].innerText) || e.closest('label')?.innerText || ''"), '') or safe(lambda: c.inner_text(), '') or 'dropdown').strip().split('\n')[0][:30]
                safe(lambda: c.click(timeout=4000))
                p.wait_for_timeout(350)
                lst = p.locator('[role=listbox]:visible, [role=menu]:visible').last
                opt = lst.locator('[role=option]:not([aria-disabled=true]), [role=menuitemradio], [role=menuitemcheckbox], [role=menuitem]').first
                opt_text = (safe(lambda: opt.inner_text(), '') or '').strip().split('\n')[0]
                if opt_text and not re.match(r'^(select|choose|none|--)', opt_text, re.I):
                    safe(lambda: opt.click(timeout=4000))
                    filled.append(f'{cname} = {opt_text}')
                elif sel_count(opt):
                    # the first item is a placeholder — take the second
                    opt2 = lst.locator('[role=option]:not([aria-disabled=true]), [role=menuitemradio], [role=menuitem]').nth(1)
                    t2 = (safe(lambda: opt2.inner_text(), '') or '').strip().split('\n')[0]
                    if t2:
                        safe(lambda: opt2.click(timeout=4000))
                        filled.append(f'{cname} = {t2}')
                safe(lambda: p.keyboard.press('Escape'))
                p.wait_for_timeout(200)
            # a file field in the form gets the next test resume
            file = container.locator('input[type=file]').first
            if C.RESUMES and file.count() and takes_docs(file):
                res = C.RESUMES[S.resumeTurn % len(C.RESUMES)]
                S.resumeTurn += 1
                safe(lambda: file.set_input_files(res))
                filled.append(f'file = {basename(res)}')

        def judge_fill(_b, _a):
            e = errors_in(container)
            if not filled:
                return ('UNCLEAR', 'Found no fields the bot could fill.')
            if e['fields'] or e['msgs']:
                return ('FAIL', f"After valid values, still flagged: {', '.join(f'\"{short(x, 40)}\"' for x in e['fields'] + e['msgs'])}. Filled: {'; '.join(filled[:8])}.")
            return ('PASS', f"Filled {len(filled)} field(s), none flagged: {'; '.join(filled[:8])}{'…' if len(filled) > 8 else ''}.")
        act('Form', f'{where}: fill every field with valid values', 'All fields accept valid values; nothing turns red', fill_all, judge_fill)
        # press the form's own submit / save
        submit = container.get_by_role('button', name=DRAFT_RE).first if prefer == 'draft' else main_submit(container)
        if not submit.count() or not budget():
            return
        submit_name = (safe(lambda: submit.inner_text(), '') or safe(lambda: submit.get_attribute('value'), '') or 'Submit').strip().split('\n')[0]
        if NEVER.search(submit_name) or (env == 'prod' and PAYMENT.search(submit_name)):
            return
        if safe(lambda: submit.is_disabled(), False):
            record('Form', f'{where}: "{submit_name}" with every field filled', 'The button is enabled once the form is valid', 'FAIL', f'"{submit_name}" is still disabled after filling every field.')
            return
        fields_before = safe(lambda: container.locator(FIELD_SEL).evaluate_all(JS_FIELDS_SIG), '')
        url_before_submit = p.url
        S.spot = submit

        def judge_submit(_b, _a):
            sent = [x for x in S.stepApi if x['method'] not in ('GET', 'HEAD', 'OPTIONS')]
            e = errors_in(container)
            text = safe(lambda: p.locator('body').inner_text(), '')
            ok = bool(re.search(r'saved|success|submitted|updated|thank you|done|added|created', text, re.I))
            if e['fields'] or e['msgs']:
                return ('FAIL', f"Validation errors after pressing \"{submit_name}\" with valid values: {', '.join(f'\"{short(x, 40)}\"' for x in e['fields'] + e['msgs'])}.")
            if not sent:
                return ('PASS', 'A success message showed (no request needed).') if ok else ('UNCLEAR', f'Nothing was sent and no message showed after "{submit_name}".')
            req = sent[0]
            if writes_blocked:
                return ('PASS', f"Would send {req['method']} {short(re.sub(r'^https?://[^/]+', '', req['url'], count=1), 70)}{(' with ' + short(re.sub(r'\s+', ' ', req['request']), 160)) if req.get('request') else ''} (answered by the bot — nothing reached {env}).")
            if is_num(req['status']) and req['status'] >= 400:
                return ('FAIL', f"{req['method']} {short(req['url'], 70)} answered {req['status']}: {short(req['body'], 120)}")
            return ('PASS' if ok else 'UNCLEAR', f"{req['method']} {short(re.sub(r'^https?://[^/]+', '', req['url'], count=1), 70)} → {tpl(req['status'])}{'; success message shown' if ok else '; no success message seen'}.")
        act('Form', f'{where}: press "{submit_name}"', 'Sends the right request (answered by the bot on this env)' if writes_blocked else 'Saved, with a success message', lambda: submit.click(), judge_submit)
        # Saving took us to another page (e.g. Publish → the new job's page): test that page next too — and from there its
        # Edit page — so a post is followed by editing what was posted.
        if p.url != url_before_submit and origin_of(p.url) == origin_of(base) and pathname_of(p.url) != pathname_of(url):
            k = kind_of(pathname_of(p.url))
            if k not in deep_done:
                deep_done.add(k)
                sub_pages.insert(0, pathname_of(p.url) + search_of(p.url))
                record('Form', f'{where}: after "{submit_name}"', 'Goes to the saved item', 'PASS', f'Went to {pathname_of(p.url)} — it is tested next (and its Edit page after that).')
            return
        # A wizard (Step 1 → Next → Step 2 …): if new fields showed up, this is the next step — fill it too.
        if re.match(r'^(next|continue|proceed|save (and|&) continue)', submit_name, re.I) and step_no < 8 and budget():
            p.wait_for_timeout(600)
            live = p.locator('[role=dialog]:visible').last
            nxt = container if safe(lambda: container.is_visible(), False) else live if live.count() else scope
            fields_after = safe(lambda: nxt.locator(FIELD_SEL).evaluate_all(JS_FIELDS_SIG), '')
            if fields_after and fields_after != fields_before:
                record('Form', f'{where}: step {step_no + 1}', 'The next step opens', 'PASS', f'"{submit_name}" opened step {step_no + 1} of the form.')
                fill_and_check(nxt, f'{where} · step {step_no + 1}', step_no + 1, prefer)

    # Upload every test resume into a container's file field (a popup or a form), one after another.
    def takes_docs(inp):
        accept = (safe(lambda: inp.get_attribute('accept'), '') or '').lower()
        return not accept or bool(re.search(r'pdf|doc|application/|\*/\*', accept))

    def upload_resumes_into(container, where):
        inp = container.locator('input[type=file]').first
        if not takes_docs(inp):
            record('Upload', f'{where}: file field', 'Takes the right kind of file', 'PASS', f'This file field takes "{tpl(inp.get_attribute("accept"))}" (not resumes) — skipped the resume uploads.')
            return
        if not C.RESUMES:
            record('Upload', f'{where}: upload resumes', 'Every test resume is accepted', 'SKIPPED', 'No resumes in qa-bot/resumes/ yet.')
            return
        queue, retry = upload_queue(rule.get('uploadAllFiles') is True)
        qi = 0
        while qi < len(queue):
            file = queue[qi]
            qi += 1
            if not budget():
                break
            name = basename(file)
            before = set(x.strip() for x in safe(lambda: container.inner_text(), '').split('\n'))
            if not sel_count(container.locator('input[type=file]')):
                record('Upload', f'{where}: upload "{short(name, 40)}"', 'Accepted; no error', 'SKIPPED', 'The upload moved on to the next step after the previous file — each file gets its own run of this flow.')
                break
            S.spot = container.locator('input[type=file]').first

            def act_up(file=file):
                container.locator('input[type=file]').first.set_input_files(file)
                p.wait_for_timeout(1200)
                if not writes_blocked:
                    settle(p, 2000)

            def judge_up(_b, _a, before=before):
                added = ' | '.join(x for x in (y.strip() for y in safe(lambda: container.inner_text(), '').split('\n')) if x and x not in before)
                if re.search(r'(not supported|unsupported|invalid|too (large|big)|couldn.?t (read|upload)|failed|wrong (file|format))', added, re.I):
                    return ('FAIL', f'Rejected a valid resume: "{short(added, 120)}".')
                sent = next((x for x in S.stepApi if x['method'] not in ('GET', 'HEAD', 'OPTIONS')), None)
                if sent and is_num(sent['status']) and sent['status'] >= 400:
                    return ('FAIL', f"Upload answered {sent['status']}: {short(sent['body'], 100)}")
                extra = ''
                if sent:
                    extra = f' (upload request answered by the bot on {env})' if writes_blocked else f" ({tpl(sent['status'])}, {fmt_ms(sent['ms'])})"
                return ('PASS', f"Accepted{(': \"' + short(added, 80) + '\"') if added else ''}{extra}.")
            act('Upload', f'{where}: upload "{short(name, 40)}"', 'Accepted; no error', act_up, judge_up)
            if (steps[-1]['verdict'] if steps else None) != 'PASS':
                retry(file)

    # ---------- 2b. a popup that is open when the page loads (e.g. "Set up your new job") ----------
    # It is the page's main thing: try each of its choices like a user — upload (resumes as the file), fill the form it
    # leads to (step by step, then post), or follow where it goes.
    start_dlg = p.locator('[role=dialog]:visible, [role=alertdialog]:visible').last
    if start_dlg.count() and not is_auth_form(start_dlg) and budget():
        title = (safe(lambda: start_dlg.locator('h1, h2, h3, [role=heading]').first.inner_text(), '') or 'a popup').strip().split('\n')[0]
        record('Popup', f'Opens with "{short(title, 50)}"', 'The popup shows its choices', 'PASS', f'The page opens with the "{short(title, 60)}" popup — each choice is tried below.')
        choices = safe(lambda: start_dlg.locator('button:visible, [role=button]:visible, a[href]:visible, [role=radio]:visible, label:visible').evaluate_all(
            "(els) => [...new Set(els.map((e) => (e.getAttribute('aria-label') || e.innerText || '').trim().split('\\n').map((x) => x.trim()).find((x) => x.length > 2) || '').filter(Boolean))]"), [])
        pick = [c for c in choices if len(c) < 50 and not re.match(r'^(close|×|x|cancel|dismiss|back|recommended)$', c, re.I) and not NEVER.search(c)][:6]
        for choice in pick:
            if not budget():
                break
            open_()
            dlg = p.locator('[role=dialog]:visible, [role=alertdialog]:visible').last
            if not dlg.count():
                break

            def act_choose(dlg=dlg, choice=choice):
                try:
                    dlg.get_by_text(choice, exact=True).first.click(timeout=6000)
                except Exception:
                    dlg.get_by_role('button', name=choice).first.click(timeout=6000)
                p.wait_for_timeout(800)
            act('Popup', f'Choose "{short(choice, 40)}"', 'It opens the next step', act_choose,
                lambda _b, a: ('PASS', f"Now shows: \"{short(re.sub(r'\s+', ' ', a['dialog']), 80)}\"." if a['dialog'] else f"Went to {pathname_of(a['url'])}."))
            # whatever the choice opened: a popup step or the page itself — wait until it has loaded
            settle(p, 600)
            wait_ready(15000)
            here = p.locator('[role=dialog]:visible').last
            area = here if here.count() else scope
            if sel_count(area.locator('input[type=file]')) and takes_docs(area.locator('input[type=file]').first):
                # Upload a test file and check the form it fills in (e.g. a job read from the JD). One file that works is
                # enough; a file that fails tries the next one, to tell a bad file from a broken page.
                # --all-files (or uploadAllFiles: true in the rules) runs every test file.
                queue, retry = upload_queue(rule.get('uploadAllFiles') is True)

                # Pages keep what you typed as a draft in localStorage (e.g. impacteers-employer-job-draft): clear it, or the
                # form comes back with the last file's values and looks "filled in" whatever this file says.
                def clear_drafts():
                    safe(lambda: p.evaluate('() => { for (const k of Object.keys(localStorage)) if (/draft/i.test(k)) localStorage.removeItem(k); }'))
                k = 0
                while k < len(queue) and budget():
                    file = queue[k]
                    fname = basename(file)
                    clear_drafts()
                    if k > 0:
                        open_()
                        d2 = p.locator('[role=dialog]:visible').last
                        safe(lambda: d2.get_by_text(choice, exact=True).first.click(timeout=6000))
                        p.wait_for_timeout(800)
                    up_area = p.locator('[role=dialog]:visible').last if p.locator('[role=dialog]:visible').count() else scope

                    def act_jd(up_area=up_area, file=file):
                        up_area.locator('input[type=file]').first.set_input_files(file)
                        p.wait_for_timeout(1500)
                        settle(p, 2500)
                        wait_ready(30000)

                    def judge_jd(_b, _a, fname=fname):
                        after = p.locator('[role=dialog]:visible').last if p.locator('[role=dialog]:visible').count() else scope
                        vals = safe(lambda: after.locator(FIELD_SEL).evaluate_all("(els) => els.filter((e) => (e.value || '').trim()).map((e) => ((e.labels && e.labels[0] && e.labels[0].innerText) || e.name || '').trim() + ': ' + e.value.trim().slice(0, 40))"), [])
                        text = safe(lambda: after.inner_text(), '')
                        stopped = any(x['method'] not in ('GET', 'HEAD', 'OPTIONS') and x['status'] == 'blocked by bot' for x in S.stepApi)
                        if stopped:
                            return ('UNCLEAR', f"The upload of {fname} was stopped on {env} (saves aren't real in this run), so the page couldn't read it. Turn on \"Send uploads and saves for real\" (--allow-writes) to check the JD reading.")
                        if re.search(r'(not supported|invalid|too (large|big)|couldn.?t|failed|error)', text[:600], re.I):
                            m = re.search(r'.{0,50}(not supported|invalid|too (large|big)|couldn.?t|failed|error).{0,50}', text, re.I)
                            return ('FAIL', f'After uploading {fname}: "{short(m.group(0) if m else "", 120)}".')
                        if not vals:
                            return ('UNCLEAR', f'Uploaded {fname}; no field was filled in from it (it may still be reading, or need a button press).')
                        # the file must really have been sent and read: an upload call answered 2xx in this step
                        sent = [x for x in S.stepApi if x['method'] not in ('GET', 'HEAD', 'OPTIONS') and re.search(r'upload|import|parse|jd|resume|file', x['url'], re.I)]
                        ok = next((x for x in sent if is_num(x['status']) and x['status'] < 300), None)
                        if sent and not ok:
                            return ('FAIL', f"Uploaded {fname}; the upload answered {', '.join(tpl(x['status']) for x in sent)}, but the form shows values anyway (left over from before?).")
                        return ('PASS', f"Read {fname}{(' (' + str(ok['status']) + ' in ' + fmt_ms(ok['ms']) + ')') if ok else ''} and filled {len(vals)} field(s): {'; '.join(vals[:4])}{'…' if len(vals) > 4 else ''}.")
                    act('Upload', f'"{short(choice, 25)}" with "{short(fname, 35)}"', 'The file is read and the form is filled in from it', act_jd, judge_jd)
                    if (steps[-1]['verdict'] if steps else None) != 'PASS':
                        retry(file)
                    if k == 0:
                        after = p.locator('[role=dialog]:visible').last if p.locator('[role=dialog]:visible').count() else scope
                        if sel_count(after.locator(FIELD_SEL)) and budget():
                            fill_and_check(after, f'"{short(choice, 30)}" → form')
                    k += 1
            elif sel_count(area.locator(FIELD_SEL)) and budget():
                fill_and_check(area, f'"{short(choice, 30)}"')
        open_()
        safe(lambda: p.keyboard.press('Escape'))
        p.wait_for_timeout(500)

    # ---------- 3. tabs ----------
    tab_names = list(dict.fromkeys(t.strip() for t in safe(lambda: scope.get_by_role('tab').all_inner_texts(), []) if t.strip()))
    hidden_tabs = []
    for name in tab_names:
        if not budget():
            break
        if not safe(lambda: scope.get_by_role('tab', name=name, exact=True).first.is_visible(), False):
            open_()
            if not safe(lambda: scope.get_by_role('tab', name=name, exact=True).first.is_visible(), False):
                hidden_tabs.append(name)
                continue
        S.spot = scope.get_by_role('tab', name=name, exact=True)

        def judge_tab(_b, _a, name=name):
            selected = scope.get_by_role('tab', name=name, exact=True).first.get_attribute('aria-selected')
            return None if selected == 'true' else ('FAIL', f"Clicked \"{name}\" but it isn't marked active (aria-selected={tpl(selected)}).")
        act('Tabs', f'Click tab "{name}"', f'"{name}" becomes the active tab and its content shows', lambda name=name: scope.get_by_role('tab', name=name, exact=True).first.click(), judge_tab)
        # what this tab lists (e.g. a draft under "Drafts"): its first item's page is tested later in the run
        tab_links = safe(lambda: scope.locator('[role=tabpanel] a[href]:visible, a[href]:visible').evaluate_all(
            '(as, origin) => as.map((a) => a.href).filter((h) => { try { const u = new URL(h); return u.origin === origin && u.pathname !== location.pathname; } catch { return false; } })', origin_of(base)), [])
        for h in tab_links:
            upath = pathname_of(h)
            k = kind_of(upath) + '#' + name.split('\n')[0].strip().lower()
            if k in deep_done or (kind_of(upath) + '#tab') in deep_done:
                continue
            if re.search(r'drafts?|closed|archived|expired|paused|scheduled', name, re.I):
                deep_done.add(k)
                sub_pages.append(upath + search_of(h))
                log(f"  + will also test {upath} (first item under the \"{name.split(chr(10))[0].strip()}\" tab)")
                break
    if hidden_tabs:
        record('Tabs', f'{len(hidden_tabs)} tab(s) not on screen', 'Tabs that can be clicked', 'SKIPPED',
               f"Not visible when the page opens (inside another section, or shown only after something else is clicked): {', '.join(f'\"{t}\"' for t in hidden_tabs)}.")
    if tab_names:
        open_()

    # ---------- 4. search ----------
    search = scope.locator('input[type=search], [role=searchbox], input[placeholder*="search" i]').first
    # A page full of form fields (an editor, a profile form) is a form, not a list: its search-looking box is checked as a field.
    form_page = sel_count(scope.locator('input:visible:not([type=hidden]):not([type=search]), textarea:visible')) >= 6
    if search.count() and not form_page and not first['items']:
        record('Search', 'Search box', 'Results can be checked', 'UNCLEAR', f"There's a search box, but the bot couldn't find this page's result cards to check what it returns. Set \"results:\" for {path} in rules/{C.project}.yml.")
    elif search.count() and not form_page:
        sample = first['items'][0] if first['items'] else ''
        first_line = next((ln for ln in (x.strip() for x in sample.split('\n')) if re.search('[a-z]{4,}', ln, re.I) and len(ln) < 60), '')
        words = sorted(re.findall('[A-Za-z]{4,}', first_line), key=lambda w: -len(w))
        word = words[0] if words else 'test'
        base_count = count(first)
        search_mode = nn(rule.get('search'), 'contains')
        tries = [
            ('full title', first_line or word, True),
            ('one word', word, True),
            ('part of a word', word[:max(3, math.ceil(len(word) * 0.6))], True),
            ('UPPER CASE', word.upper(), True),
            ('extra spaces', f'  {word}  ', True),
            ('special characters', 'c++', None),
            ('no match', 'zzqxwv', False),
            ('very long text', 'a' * 200, False),
        ]
        for kind, q, should_match in tries:
            S.spot = search

            def act_search(q=q):
                search.fill('')
                search.fill(q)
                search.press('Enter')
                p.wait_for_timeout(900)

            def judge_search(_b, a, q=q, should_match=should_match):
                needle = norm(q)
                if should_match is False:
                    if not first['items']:
                        return ('UNCLEAR', f"The bot couldn't find this page's result cards. Set \"results:\" for {path} in rules/{C.project}.yml.")
                    if a['items'] and count(a) != 0 and not a['empty']:
                        return ('FAIL', f"Expected no results for \"{short(q, 30)}\" but {len(a['items'])} cards show.")
                    if not a['empty']:
                        return ('FAIL', 'No results, but no empty-state message either.')
                    return ('PASS', 'Empty state shown.')
                if not first['items']:
                    return ('UNCLEAR', f"The bot couldn't find this page's result cards, so it can't tell what the search returned. Set \"results:\" for {path} in rules/{C.project}.yml.")
                if not a['items']:
                    return (('FAIL', f'No results for "{short(q, 30)}", which is on the page itself.') if should_match else None) if a['empty'] else ('FAIL', 'No result cards and no empty state.')
                if search_mode == 'contains' and should_match:
                    miss = [t for t in a['items'] if needle not in norm(t)]
                    if miss:
                        return ('UNCLEAR', f"{len(miss)} of {len(a['items'])} cards don't show \"{short(q.strip(), 30)}\" in their text (the match may be in the description): {', '.join(f'\"{short(t.split(chr(10))[0], 50)}\"' for t in miss[:2])}.")
                return ('PASS', f"{tpl(nn(count(a), len(a['items'])))} results{f' (was {base_count})' if base_count else ''}; every card shows it.")
            act('Search', f'Search {kind}: "{short(q.strip(), 40)}"', 'No results → proper empty state' if should_match is False else 'Every result contains the search text', act_search, judge_search)

        def act_clear():
            search.fill('')
            search.press('Enter')
            p.wait_for_timeout(900)
        act('Search', 'Clear the search', 'Back to the full list', act_clear,
            lambda _b, a: ('FAIL', f'Count after clearing is {tpl(count(a))}, was {base_count}.') if base_count and count(a) != base_count else None)
        open_()

    # ---------- 5. filters / dropdowns ----------
    # Each dropdown: native <select> or a button that opens a list. Named by its label (not its current value),
    # found again by position. Hidden or disabled ones (e.g. an edit form that isn't open) are listed, not clicked.
    SELECT_SEL = 'select'
    BUTTON_SEL = 'button[aria-haspopup]:not([aria-haspopup=dialog]), [role=combobox]:not(select):not(input), button[aria-expanded]'
    native_list = [{**d, 'native': True} for d in safe(lambda: scope.locator(SELECT_SEL).evaluate_all(JS_DESCRIBE), [])]
    button_list = [{**d, 'native': False} for d in safe(lambda: scope.locator(BUTTON_SEL).evaluate_all(JS_DESCRIBE), [])]
    skip_name = re.compile(r'share|more|menu|account|profile|settings|notification|sort by language', re.I)
    all_dd = [d for d in native_list + button_list if d['name'] and len(d['name']) < 50 and not skip_name.search(d['name'])]
    usable, unusable = [], []
    for d in all_dd:
        (usable if d['visible'] and not d['disabled'] else unusable).append(d)
    seen_names = set()
    filters = []
    for d in usable:
        if d['name'] in seen_names:
            continue
        seen_names.add(d['name'])
        filters.append(d)
    if unusable:
        record('Dropdowns', f'{len(unusable)} dropdown(s) not usable now', 'Dropdowns that can be used', 'SKIPPED',
               f"Hidden or disabled when the page opens (e.g. inside a form that opens with \"Edit\"): {', '.join(list(dict.fromkeys(f'\"{d['name']}\"' for d in unusable))[:12])}.")
    filter_names = [d['name'] for d in filters]
    popup_sel = '[role=listbox]:visible, [role=menu]:visible, [role=dialog]:visible'
    option_sel = '[role=option], [role=menuitemcheckbox], [role=menuitemradio], [role=menuitem], [role=checkbox], [role=radio]'

    def open_filter(d):
        btn = scope.locator(BUTTON_SEL).nth(d['k'])
        btn.click()
        p.wait_for_timeout(500)
        return p.locator(popup_sel).last
    if form_page and filters:
        record('Dropdowns', f'{len(filters)} dropdown(s) in the form', 'Filled with the form', 'PASS', f"This page is a form, so its dropdowns ({', '.join([f'\"{d['name']}\"' for d in filters][:8])}) are picked as part of filling the form below, not tested as list filters.")
    for d in ([] if form_page else filters):
        if not budget():
            break
        name = d['name']
        native = scope.locator(SELECT_SEL).nth(d['k']) if d['native'] else None
        options = []
        try:
            if native:
                options = [x for x in native.locator('option').evaluate_all("(os) => os.filter((o) => !o.disabled && o.value !== '').map((o) => o.textContent.trim())") if x]
            else:
                popup = open_filter(d)
                options = [t for t in (x.strip().split('\n')[0] for x in popup.locator(option_sel).all_inner_texts()) if t and len(t) < 80]
                p.keyboard.press('Escape')
                p.wait_for_timeout(300)
        except Exception:
            options = []
        options = list(dict.fromkeys(options))
        if not options:
            continue
        mx = nn(rule.get('maxOptions'), DEFAULTS['maxOptions'])
        pick = options
        if len(options) > mx:
            mid = len(options) // 2
            pick = options[:5] + options[max(mid - 2, 0):mid + 3] + options[-5:]
            report['notes'].append(f'{env} {path}: filter "{name}" has {len(options)} options; tried {len(pick)} (first, middle and last five).')
        # A dropdown inside a form (or on a page with no result list) is a form field, not a list filter.
        in_form = safe(lambda: (native or scope.locator(BUTTON_SEL).nth(d['k'])).evaluate("(el) => !!el.closest('form')"), False)
        form_field = in_form or not first['items']
        mode = 'field' if form_field else nn((rule.get('filters') or {}).get(name), 'any')
        base_count = count(first)
        for option in pick:
            if not budget():
                break
            open_()
            S.spot = native or scope.locator(BUTTON_SEL).nth(d['k'])

            def act_filter(native=native, d=d, option=option):
                if native:
                    native.select_option(label=option)
                else:
                    popup = open_filter(d)
                    opt = popup.locator(option_sel).filter(has_text=option).first
                    outline_and_shoot(opt, option)
                    opt.click()
                    apply = popup.get_by_role('button', name=re.compile('apply|done|show|search', re.I))
                    if apply.count():
                        apply.first.click()
                    safe(lambda: p.keyboard.press('Escape'))

            def judge_filter(_b, a, option=option, mode=mode, base_count=base_count):
                if mode == 'field':
                    return ('PASS', f'"{short(option, 40)}" picked.')
                if not a['items']:
                    return ('PASS', f'No results for "{option}" — empty state shown.') if a['empty'] else ('FAIL', f'No results and no empty-state message for "{option}".')
                c = count(a)
                if mode == 'contains':
                    want = norm(option.split(',')[0])
                    miss = [t for t in a['items'] if want not in norm(t)]
                    if miss:
                        return ('FAIL', f"{len(miss)} of {len(a['items'])} cards don't match \"{option}\": {', '.join(f'''\"{short(t.replace(chr(10), ' · '), 70)}\"''' for t in miss[:2])}.")
                if mode == 'range':
                    want = range_of(option)

                    def card_range(t):
                        m = re.search(r'[\d\s–\-+]+\s*(yrs?|years?)', t, re.I)
                        return range_of(m.group(0) if m else t)
                    miss = [t for t in a['items'] if not overlaps(card_range(t), want)]
                    if miss:
                        return ('FAIL', f"{len(miss)} of {len(a['items'])} cards are outside \"{option}\": {', '.join(f'''\"{short(t.replace(chr(10), ' · '), 70)}\"''' for t in miss[:2])}.")
                if first['countLine'] and a['countLine'] and base_count is not None and c is not None and c > base_count:
                    return ('FAIL', f'Filtering raised the count from {base_count} to {c}.')
                return ('PASS', f"{tpl(nn(c, len(a['items'])))} results{f' (was {base_count})' if base_count is not None else ''}{'; every card matches' if mode != 'any' else ''}.")
            act(f'Dropdown: {name}' if form_field else f'Filter: {name}', f'{name} = "{short(option, 40)}"',
                'The option can be picked; no errors' if mode == 'field' else 'List changes, no errors' if mode == 'any' else f'Every result matches "{option}"', act_filter, judge_filter)
            # the filter must survive paging
            if option == pick[0] and budget() and not form_field:
                before = facts()
                nxt = scope.get_by_role('button', name=re.compile(r'^(page )?2$', re.I)).first
                if nxt.count() and before['items']:
                    def judge_p2(_b, a, before=before, option=option, mode=mode):
                        if count(before) is not None and count(a) != count(before):
                            return ('FAIL', f'Count changed from {count(before)} to {tpl(count(a))} on page 2.')
                        if mode == 'contains':
                            want = norm(option.split(',')[0])
                            miss = [t for t in a['items'] if want not in norm(t)]
                            if miss:
                                return ('FAIL', f"Page 2 lost the filter: {len(miss)} cards don't match.")
                        return ('PASS', 'Page 2 still filtered.')
                    act(f'Filter: {name}', f'Page 2 with {name} = "{short(option, 30)}"', 'Still filtered, same count', lambda nxt=nxt: nxt.click(), judge_p2)
    if filters or unusable:
        open_()

    # ---------- 6. pagination ----------
    numbers = [x for x in safe(lambda: scope.locator('button:visible, a:visible').evaluate_all('(els) => els.map((e) => e.innerText.trim()).filter((t) => /^\\d+$/.test(t)).map(Number)'), []) if x > 0]
    if len(numbers) >= 2:
        last = max(numbers)

        def page_btn(k):
            return scope.locator('button:visible, a:visible').filter(has_text=re.compile(f'^{k}$')).first

        def goto(k, label):
            S.spot = page_btn(k)

            def act_page():
                if not page_btn(k).count():
                    # step "next" past an ellipsis
                    i = 0
                    while i < 4 and not page_btn(k).count():
                        scope.get_by_role('button', name=re.compile('next', re.I)).first.click()
                        i += 1
                page_btn(k).click()

            def judge_page(b, a):
                current = safe(lambda: scope.locator('[aria-current=page]').filter(has_text=re.compile(r'^\s*\d+\s*$')).first.inner_text())
                if current and current.strip() != str(k):
                    return ('FAIL', f'Clicked {k} but {current.strip()} is highlighted.')
                a0 = a['items'][0] if a['items'] else None
                if b and b.get('items') and b['items'][0] and a0 == b['items'][0] and b['url'] != a['url']:
                    return ('FAIL', f"Clicked {k} but the first result didn't change (\"{short(a0.split(chr(10))[0], 40)}\").")
                if not a['items']:
                    return ('FAIL', f'Page {k} has no results.')
                return ('PASS', f"Page {k} highlighted; first result \"{short(' · '.join(a0.split(chr(10))[:2]), 60)}\".")
            act('Pagination', label, f'Page {k} highlighted, different results', act_page, judge_page)
        goto(2, 'Click page 2')
        if last > 3:
            goto(last, f'Click the last page ({last})')
        if last > 3:
            goto(last - 1, f'Click the last-but-one page ({last - 1})')
        act('Pagination', 'Click "previous"', 'One page back', lambda: scope.get_by_role('button', name=re.compile('prev', re.I)).first.click())
        act('Pagination', 'Click "next"', 'One page forward', lambda: scope.get_by_role('button', name=re.compile('next', re.I)).first.click())
        goto(1, 'Click page 1')
        open_()

    # ---------- 7. buttons that open modals / menus / share / copy / save ----------
    # Only buttons no other section covers: not page numbers / prev / next (Pagination), not result cards or anything inside
    # them (the list), not tabs, filters or search. Disabled ones are listed, not clicked.
    button_info = safe(lambda: scope.locator('button:visible, [role=button]:visible').evaluate_all(JS_BUTTON_INFO, nn(rule.get('results'), S.learned)), [])
    has_file_input = sel_count(scope.locator('input[type=file]')) > 0

    def covered_elsewhere(b):
        return b['inCard'] or b['inNav'] or b['inAuth'] or (has_file_input and bool(re.search(r'upload|browse|choose( a)? file|select file|attach|drag', b['name'], re.I))) \
            or bool(re.search(r'^(page\s*)?\d+$|^…$|^\.\.\.$|prev|next', b['name'], re.I)) or b['name'] in tab_names or b['name'] in filter_names

    # Every button, including Save / Submit / Apply, when the page can't send anything (test / prod without --allow-writes:
    # writes are answered by the bot). Never Logout / Sign out (it would end the session), never payments on prod, and
    # with --allow-writes the risky ones stay skipped so nothing real is submitted.
    def allowed_btn(nm):
        return not NEVER.search(nm) and not (env == 'prod' and PAYMENT.search(nm)) and (writes_blocked or not DANGEROUS.search(nm))
    candidates = [b for b in button_info if b['name'] and len(b['name']) < 40 and allowed_btn(b['name']) and not SKIP_EXPLORE.search(b['name']) and not covered_elsewhere(b)]
    disabled_btns = list(dict.fromkeys(b['name'] for b in candidates if b['disabled']))
    if disabled_btns:
        record('Buttons', f'{len(disabled_btns)} button(s) disabled', 'Buttons that can be used', 'SKIPPED', f"Disabled on this page right now: {', '.join([f'\"{t}\"' for t in disabled_btns][:10])}.")
    explored = list(dict.fromkeys(b['name'] for b in candidates if not b['disabled']))[:40]
    for name in explored:
        if not budget():
            break
        by_role = scope.get_by_role('button', name=name, exact=True).first
        btn = by_role if by_role.count() else scope.locator('button:visible, [role=button]:visible').filter(has_text=name).first
        before_url = p.url
        S.spot = btn

        def judge_btn(_b, a, before_url=before_url):
            if a['dialog'] or a['popup']:
                return ('PASS', f"Opened: \"{short(re.sub(r'\s+', ' ', a['dialog']), 90)}\"." if a['dialog'] else 'Opened a menu.')
            if a['url'] != before_url:
                to_path_ = pathname_of(a['url'])
                k = kind_of(to_path_)
                if origin_of(a['url']) == origin_of(base) and to_path_ != pathname_of(url) and k not in deep_done:
                    deep_done.add(k)
                    sub_pages.append(to_path_ + search_of(a['url']))
                return ('PASS', f"Went to {a['url'].replace(base, '', 1)}.")
            return None
        act('Buttons', f'Click "{name}"', 'Opens / does what it says', lambda btn=btn: btn.click(), judge_btn)
        now = facts_or_none()
        if now and (now['dialog'] or now['popup']):
            # a popup with a form or an upload in it (Edit details, Analyse resume…): fill it / upload the resumes
            dlg = p.locator('[role=dialog]:visible, [role=alertdialog]:visible').last
            if now['dialog'] and dlg.count():
                if dlg.locator('input[type=file]').count() and not is_auth_form(dlg):
                    upload_resumes_into(dlg, f'"{name}" popup')
                if dlg.locator(FIELD_SEL).count():
                    fill_and_check(dlg, f'"{name}" popup')
                if not safe(lambda: dlg.is_visible(), False):
                    # the form closed itself (saved); nothing to Escape
                    open_()
                    continue
            # copy targets inside the menu / modal
            copy = p.locator(popup_sel).last.get_by_text(re.compile('copy', re.I)).first
            if copy.count():
                safe(lambda: context.grant_permissions(['clipboard-read', 'clipboard-write'], origin=base))

                def judge_copy(_b, _a, name=name):
                    clip = safe(lambda: p.evaluate('() => navigator.clipboard.readText()'), '') or ''
                    shown = bool(re.search('copied', p.locator('body').inner_text(), re.I))
                    if not clip:
                        return ('FAIL', 'Nothing was copied to the clipboard.')
                    if not re.match(r'^https?://', clip) and re.search('link', name + 'link', re.I):
                        return ('FAIL', f'Clipboard holds "{short(clip, 60)}", not a link.')
                    return ('PASS' if shown else 'UNCLEAR', f"{'\"Copied\" shown; ' if shown else 'No \"Copied\" message; '}clipboard: {short(clip, 90)}.")
                act('Copy', f'"{name}" → Copy', '"Copied" shown and the clipboard holds the link', lambda copy=copy: copy.click(), judge_copy)
            act('Buttons', f'Close "{name}" with Escape', 'It closes; page unchanged', lambda: p.keyboard.press('Escape'),
                lambda _b, a: ('FAIL', 'Still open after Escape.') if a['dialog'] or a['popup'] else None)
        elif p.url != before_url:
            safe(lambda: p.go_back())
            settle(p)

    # ---------- 7b. links on the page (template cards, "View" links, sub-pages) ----------
    # Each same-site link in the page content (not the header / side menu): open it, check that page loads properly,
    # then come back with Back and check this page is as it was.
    links = safe(lambda: scope.locator('a[href]:visible').evaluate_all(JS_LINKS, origin_of(base)), [])
    link_pick = [l for l in links if not DANGEROUS.search(l['text'])][:6]
    for l in link_pick:
        if not budget():
            break
        target = l['href'].replace(origin_of(base), '', 1)
        still_there = safe(lambda: scope.locator('a[href]:visible').evaluate_all('(as, href) => as.some((x) => x.href === href)', l['href']), False)
        if not still_there:
            record('Links', f"Open link \"{short(l['text'] or target, 40)}\"", f'{target} loads properly', 'SKIPPED', 'Not on the page any more (it was inside a popup that has closed).')
            continue

        def act_link(l=l):
            i = scope.locator('a[href]:visible').evaluate_all('(as, href) => as.findIndex((x) => x.href === href)', l['href'])
            if i < 0:
                raise JsError('GONE')
            scope.locator('a[href]:visible').nth(i).click()
            safe(lambda: p.wait_for_load_state('domcontentloaded'))
            wait_ready(12000)

        def judge_link(_b, a, target=target):
            text = safe(lambda: p.locator('body').inner_text(), '')
            if a['blank']:
                return ('FAIL', f'{target} opened blank.')
            if re.search(r'\b404\b|page not found|this page could not be found', text[:800], re.I | re.A):
                return ('FAIL', f'{target} shows "not found".')
            return ('PASS', f"{pathname_of(a['url'])} loaded ({short(a['title'], 50)}).")
        act('Links', f"Open link \"{short(l['text'] or target, 40)}\"", f'{target} loads properly; Back returns here', act_link, judge_link)
        # The linked page is tested fully as its own page later in this run (every button, field, upload…) — one per kind,
        # e.g. one template editor rather than six identical ones.
        here_url = p.url
        deep_key = kind_of(pathname_of(here_url))
        own_key = kind_of(pathname_of(url))  # a sibling of this page (another template) is the same kind
        if origin_of(here_url) == origin_of(base) and deep_key not in deep_done and deep_key != own_key and pathname_of(here_url) != pathname_of(url):
            deep_done.add(deep_key)
            sub_pages.append(pathname_of(here_url) + search_of(here_url))
        safe(lambda: p.go_back())
        wait_ready(10000)
        if pathname_of(p.url) + search_of(p.url) != pathname_of(url) + search_of(url):
            open_()

    # ---------- 8. forms (validation only; live envs can't send anything) ----------
    forms = scope.locator('form:visible')
    form_count = min(sel_count(forms), 3)
    # Fields outside any <form> (React pages often have none): treat the page content as one form when it has 2+ fields.
    if not form_count and sel_count(scope.locator(FIELD_SEL)) >= 2 and budget():
        fill_and_check(scope, 'Page form')
        open_()
        if sel_count(scope.get_by_role('button', name=DRAFT_RE)) and budget():
            fill_and_check(scope, 'Page form (save as draft)', 1, 'draft')
            open_()
    i = 0
    while i < form_count and budget():
        form = forms.nth(i)
        fill_and_check(form, f'Form {i + 1}')
        open_()
        if sel_count(forms.nth(i).get_by_role('button', name=DRAFT_RE)) and budget():
            fill_and_check(forms.nth(i), f'Form {i + 1} (save as draft)', 1, 'draft')
            open_()
        submit = form.locator('button[type=submit], input[type=submit]').first
        if submit.count():
            def judge_empty(_b, _a, form=form):
                invalid = form.locator(':invalid, [aria-invalid=true]').count()
                alert_text = safe(lambda: form.locator('[role=alert], [id*=error i], [class*=error i]').all_inner_texts(), [])
                first_alert = next((t for t in alert_text if js_str(t).strip()), None)
                if invalid or first_alert:
                    return ('PASS', f"{invalid} field(s) flagged{(': \"' + short(first_alert, 60) + '\"') if first_alert else ''}.")
                return ('UNCLEAR', 'No validation message after submitting empty (it may have no required fields).')
            act('Form', f'Form {i + 1}: submit empty', 'Required fields show errors; nothing is sent', lambda submit=submit: submit.click(trial=False), judge_empty)
        email = form.locator('input[type=email]').first
        if email.count():
            def act_email(email=email):
                email.fill('not-an-email')
                email.blur()
            act('Form', f'Form {i + 1}: invalid email', 'Email field shows an error', act_email,
                lambda _b, _a, email=email: None if email.evaluate("(el) => !el.checkValidity() || el.getAttribute('aria-invalid') === 'true'") else ('FAIL', '"not-an-email" was accepted.'))
        limited = form.locator('input[maxlength], textarea[maxlength]').first
        if limited.count():
            def act_limited(limited=limited):
                mx_ = js_num(limited.get_attribute('maxlength'))
                limited.fill('x' * max(0, int(mx_ + 5)) if not is_nan(mx_) else '')

            def judge_limited(_b, _a, limited=limited):
                ln, mx_ = limited.evaluate('(el) => [el.value.length, Number(el.maxLength)]')
                return ('FAIL', f'Holds {ln} characters, max is {mx_}.') if ln > mx_ else ('PASS', f'Stopped at {ln}.')
            act('Form', f'Form {i + 1}: over the max length', 'Stops at the max length', act_limited, judge_limited)
        i += 1
    if form_count:
        open_()

    # ---------- 8b. file uploads: every test resume, plus files that must be rejected ----------
    file_inputs = scope.locator('input[type=file]')
    if sel_count(file_inputs) and budget() and takes_docs(file_inputs.first):
        real_upload = C.allow_writes or not is_live(env)
        accept = safe(lambda: file_inputs.first.get_attribute('accept'), '') or ''
        # Bad files, made fresh in the report folder.
        bad_dir = DIR / '_bad-files'
        bad_dir.mkdir(parents=True, exist_ok=True)
        bad = [
            ('an empty (0-byte) PDF', bad_dir / 'zero-bytes.pdf', b''),
            ('a .txt file', bad_dir / 'notes.txt', b'not a resume'),
            ('a 6 MB PDF', bad_dir / 'too-big.pdf', b'%PDF-1.4\n' + b' ' * (6 * 1024 * 1024)),
        ]
        for _, f, b in bad:
            f.write_bytes(b)
        reject_src = r'(not supported|unsupported|invalid|too (large|big)|max(imum)?[^.]{0,20}(mb|size)|only (pdf|doc)|couldn.?t (read|upload)|file is empty|empty file|no content|wrong (file|format))'
        reject_re = re.compile(reject_src, re.I)
        # Only text that shows up after the upload counts (pages often show "PDF, DOC or DOCX (5 MB max)" all the time).
        BL = {'lines': set()}

        def new_text():
            return '\n'.join(x for x in (y.strip() for y in safe(lambda: p.locator('body').inner_text(), '').split('\n')) if x and x not in BL['lines'])

        def upload(file):
            open_()
            BL['lines'] = set(x.strip() for x in safe(lambda: p.locator('body').inner_text(), '').split('\n'))
            inp = scope.locator('input[type=file]').first
            inp.set_input_files(str(file))
            p.wait_for_timeout(1200)
        if not C.RESUMES:
            record('Upload', 'Upload test resumes', 'Every resume in ./resumes is accepted', 'SKIPPED', 'No resumes in qa-bot/resumes/ yet — add PDF / DOC / DOCX files there.')
        queue8, retry8 = upload_queue(rule.get('uploadAllFiles') is True)
        max_resumes = js_num(flag_value('max-resumes', len(queue8) + 4))
        qi = 0
        while qi < len(queue8) and qi < max_resumes:
            file = queue8[qi]
            qi += 1
            if not budget():
                break
            name = basename(file)
            S.spot = scope.locator('input[type=file]').first

            def act_res(file=file):
                upload(file)
                if real_upload:
                    settle(p, 2500)

            def judge_res(_b, _a, name=name):
                added = new_text()
                text = safe(lambda: p.locator('body').inner_text(), '')
                if reject_re.search(added):
                    m = re.search('.{0,60}' + reject_src + '.{0,40}', added, re.I)
                    return ('FAIL', f'A valid resume was rejected: "{short(m.group(0) if m else "", 120)}".')
                shown = name in text or re.sub(r'\.[^.]+$', '', name) in text
                upload_call = next((x for x in S.stepApi if x['method'] not in ('GET', 'HEAD', 'OPTIONS')), None)
                if real_upload:
                    if upload_call and is_num(upload_call['status']) and upload_call['status'] >= 400:
                        return ('FAIL', f"Upload failed: {upload_call['status']} {upload_call['method']} {short(upload_call['url'], 80)}.")
                    if not upload_call:
                        return ('UNCLEAR', f"No upload request was sent after choosing the file{' (the file name shows)' if shown else ''}; it may need a button press.")
                    return ('PASS', f"Uploaded ({tpl(upload_call['status'])}, {fmt_ms(upload_call['ms'])}){'; file name shown' if shown else ''}.")
                return ('PASS', f"Accepted in the browser{' and the file name shows' if shown else ''}. Upload request blocked on {env} (use --allow-writes on test to send it).")
            act('Upload', f'Upload resume "{short(name, 40)}"', 'Accepted, uploaded and a result shows' if real_upload else 'Accepted by the page (upload itself blocked on this env)', act_res, judge_res)
            if (steps[-1]['verdict'] if steps else None) != 'PASS':
                retry8(file)
        for label, file, _ in bad:
            if not budget():
                break
            ext = str(file).split('.')[-1]
            if accept and not re.search(f"(\\.{ext}|application/{'x?text' if ext == 'txt' else ext})", accept, re.I) and ext == 'txt':
                record('Upload', f'Upload {label}', 'Rejected', 'PASS', f'The file picker only allows "{accept}", so a .{ext} can\'t be chosen.')
                continue

            def judge_bad(_b, _a, label=label, file=file):
                added = new_text()
                sent = next((x for x in S.stepApi if x['method'] not in ('GET', 'HEAD', 'OPTIONS')), None)
                if reject_re.search(added):
                    m = re.search('.{0,40}' + reject_src + '.{0,40}', added, re.I)
                    return ('PASS', f'Rejected: "{short(m.group(0) if m else "", 110)}".')
                moved = basename(file) in safe(lambda: p.locator('body').inner_text(), '')
                if sent and real_upload and is_num(sent['status']) and sent['status'] < 400:
                    return ('FAIL', f"{label} was uploaded ({sent['status']}) instead of being rejected.")
                if not real_upload and moved:
                    return ('UNCLEAR', f"{label} was accepted by the page (its name shows, no error). The upload itself was stopped on {env}, so whether the server rejects it wasn't checked — run with --allow-writes on test to find out.")
                return ('FAIL', f"No message rejecting {label}{(' (the page tried to send it: ' + sent['method'] + ' ' + short(sent['url'], 60) + ')') if sent else ''}.")
            act('Upload', f'Upload {label}', 'Rejected with a clear message', lambda file=file: upload(file), judge_bad)
        open_()

    # ---------- 9. skeleton while loading (API slowed in this browser only) ----------
    def slow(route):
        try:
            if is_api(route.request):
                p.wait_for_timeout(3500)
            route.fallback()
        except Exception:
            pass
    p.route('**/*', slow)
    S.fakeMode = 'slowed by the bot (3.5 s)'
    S.consoleErrors = []
    S.failed = []
    S.stepApi = []
    go()
    p.wait_for_timeout(900)
    loading = facts_or_none()
    if loading is None:
        p.wait_for_timeout(600)
        loading = facts_or_none()
    record('Skeleton', 'Reload with the API slowed to 3.5 s (bot browser only)', 'A skeleton / loading state shows, not a blank or "no results"',
           'UNCLEAR' if not loading else 'FAIL' if loading['empty'] else 'PASS' if loading['skeleton'] or loading['loadingText'] else 'FAIL' if loading['blank'] else 'UNCLEAR',
           'Could not read the page.' if not loading else 'Shows an empty "no results" message while the data is still loading.' if loading['empty'] else 'Skeleton shown while loading.' if loading['skeleton'] else '"Loading…" shown.' if loading['loadingText'] else 'Blank while loading.' if loading['blank'] else 'No skeleton or loading text found; check the screenshot.')
    p.unroute('**/*', slow)
    settle(p, 3000)
    S.fakeMode = None

    # ---------- 10. API failure (500 / network down, in this browser only) ----------
    def answer_500(route):
        try:
            if is_api(route.request):
                return route.fulfill(status=500, content_type='application/json', body='{"message":"qa-bot test failure"}')
            return route.fallback()
        except Exception:
            pass

    def unreachable(route):
        try:
            if is_api(route.request):
                return route.abort('internetdisconnected')
            return route.fallback()
        except Exception:
            pass
    for kind, handler in [('answers 500', answer_500), ('is unreachable', unreachable)]:
        p.route('**/*', handler)
        S.fakeMode = f'faked by the bot: API {kind}'
        S.consoleErrors = []
        S.failed = []
        S.stepApi = []
        go()
        settle(p, 1200)
        f = facts_or_none()
        txt = safe(lambda: p.locator('body').inner_text(), '')
        misleading = bool(re.search(r'clear (a|the) filter|different search|no .{0,30}(found|match)', txt, re.I))
        broke_some = any(x.get('faked') for x in S.stepApi)
        if not broke_some:
            record('API failure', f'Reload while the API {kind} (bot browser only)', 'A clear error with a working retry', 'SKIPPED',
                   f"None of this page's calls matched the API pattern ({nn(rule.get('api'), DEFAULTS['api'])}), so nothing was broken. Set \"api:\" for {path} in rules/{C.project}.yml.")
            p.unroute('**/*', handler)
            S.fakeMode = None
            continue
        retry_btn = p.get_by_role('button', name=re.compile('try again|retry|reload', re.I)).first
        has_retry = retry_btn.count() > 0
        record('API failure', f'Reload while the API {kind} (bot browser only)', 'A clear error with a working retry; no blank page, no "no results"',
               'UNCLEAR' if not f else 'FAIL' if f['blank'] else 'FAIL' if not f['errorText'] else 'PASS' if has_retry else 'FAIL',
               'Could not read the page.' if not f else 'Page is blank.' if f['blank'] else ('Shows "no results" instead of an error.' if f['empty'] else 'No error message shown.') if not f['errorText'] else ('Error message with a Try again button.' if has_retry else 'Error shown but no way to retry.') + (' Note: its hint suggests changing the search / filters.' if misleading else ''))
        p.unroute('**/*', handler)
        S.fakeMode = None
        if has_retry:
            act('API failure', 'Click "Try again" with the API back', 'The content comes back', lambda: retry_btn.click(),
                lambda _b, a: None if a['items'] or not a['errorText'] else ('FAIL', 'Still showing the error after Try again.'))

    fields_check()
    p.close()
    if blocked:
        report['notes'].append(f'{env}/{viewport} {path}: blocked {len(blocked)} write request(s) so nothing was sent, e.g. {blocked[0]}.')
    return {'steps': steps, 'subPages': sub_pages, 'status': status, 'finalUrl': first['url'], 'title': first['title'], 'fullShot': full_shot, 'blocked': blocked, 'apiLog': api_export()}


# ---------- every page: follow the site's own navigation ----------
def discover_pages(context, env):
    proj, report = C.proj, C.report
    base = proj['envs'][env]
    p = context.new_page()
    seen = list(dict.fromkeys([proj['defaultPath']]))
    safe(lambda: p.goto(base + proj['defaultPath'], wait_until='domcontentloaded', timeout=45000))
    settle(p, 1500)
    links = safe(lambda: p.locator('a[href]').evaluate_all('(as) => as.map((a) => a.href)'), [])
    for href in links:
        try:
            if origin_of(href) != origin_of(base):
                continue
            path = re.sub(r'/$', '', pathname_of(href)) or '/'
            if C.project == 'next' and not path.startswith('/apps'):
                continue
            if C.project == 'astro' and path.startswith('/apps'):
                continue
            if re.search(r'/(auth|verify|reusable-ui|docs)(/|$)', path):
                continue
            if re.search(r'[0-9a-f]{8}-[0-9a-f]{4}', path, re.I):
                continue  # one item's page; reached by clicking cards instead
            if path not in seen:
                seen.append(path)
        except Exception:
            pass
    p.close()
    # Plus every module listed in targets.json (pages: { group: [paths] }), so nothing is missed when a menu doesn't link it.
    # --module=employer (or candidate…) limits the run to one group.
    groups = [(k, v) for k, v in (proj.get('pages') or {}).items() if not k.startswith('_')]
    only = flag_value('module', None)
    listed = [x for k, paths in groups if not only or k == only for x in paths]
    from_nav = list(seen)
    max_pages = int(js_num(flag_value('max-pages', 60)))
    if only:
        return listed[:max_pages]
    for path in listed:
        if path not in seen:
            report['notes'].append(f"{env}: {path} isn't linked from the menus a {'signed-in' if C.signed_in else 'signed-out'} visitor sees; checked it from the list in targets.json.")
            seen.append(path)
    for path in from_nav:
        if path not in listed and groups:
            report['notes'].append(f"{env}: {path} is linked from the menus but not in targets.json's page list — add it there.")
    return seen[:max_pages]


# ---------- sign-in by hand ----------
# You sign in (or sign up, OTP and all) in the visible browser; the bot notices the sign-in cookie and carries on.
# Signed-in checks never start without a login (Enter in the terminal only continues once you're in). Every signed-in run clears the last login and asks again.
def wait_for_sign_in(context, env, base):
    cookie_name = C.proj.get('signedInCookie')
    before = {c['name'] for c in safe(lambda: context.cookies(base), [])}

    # Known projects: their sign-in cookie. Any other site: a new cookie that looks like a session / token.
    def is_in():
        # an expired saved login is no login: the cookie must still be valid (expires -1 = until the browser closes)
        now = time.time()
        return any(c.get('value') and (c.get('expires', -1) in (-1, None) or c['expires'] > now + 60)
                   and (c['name'] == cookie_name if cookie_name else (c['name'] not in before and re.search(r'token|session|auth|sid|jwt', c['name'], re.I)))
                   for c in safe(lambda: context.cookies(base), []))
    if is_in():
        log(f'\n[{env}] Already signed in (saved from an earlier run).')
        return True
    tty = sys.stdin.isatty()
    # The window may open behind others and the terminal may be out of sight (a run from the app or in the background):
    # bring it to the front, say so on the page itself and as a Mac notification.
    banner_js = '''(msg) => { if (document.getElementById('qa-bot-login')) return; const d = document.createElement('div'); d.id = 'qa-bot-login';
      d.textContent = msg; d.style.cssText = 'position:fixed;left:50%;top:12px;transform:translateX(-50%);z-index:2147483647;background:#ea580c;color:#fff;' +
      'font:600 14px/1.4 system-ui;padding:10px 16px;border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.25);pointer-events:none;max-width:90vw;text-align:center';
      document.documentElement.appendChild(d); }'''
    banner_msg = f'QA bot is waiting for you: log in here ({env}), OTP too. The test carries on by itself once you are in.'

    def show_banner():
        for pg in safe(lambda: context.pages, []):
            safe(lambda: pg.evaluate(banner_js, banner_msg))

    def hide_banner():
        for pg in safe(lambda: context.pages, []):
            safe(lambda: pg.evaluate("() => document.getElementById('qa-bot-login')?.remove()"))
    def open_login(pg):
        # The Next.js app opens its login box on this window event; any other page: click its Log in / Sign in button.
        if pg is None:
            return
        # a dialog left over from the signed-out checks is not the login box: close it first
        if safe(lambda: pg.locator('[role=dialog]:visible').count(), 0) and not safe(
                lambda: pg.locator('[role=dialog]:visible').filter(has_text=re.compile(r'sign\s*up|log\s*in|otp|verif', re.I)).count(), 0):
            safe(lambda: pg.keyboard.press('Escape'))
            safe(lambda: pg.wait_for_timeout(500))
        if safe(lambda: pg.locator('[role=dialog]:visible').count(), 0):
            return
        safe(lambda: pg.evaluate("(d) => window.dispatchEvent(new CustomEvent('impacteers-open-login', {detail: d}))",
                                 {'redirectUrl': urlsplit(pg.url).path}))
        safe(lambda: pg.wait_for_timeout(1500))
        if not safe(lambda: pg.locator('[role=dialog]:visible').count(), 0):
            btn = pg.get_by_role('button', name=re.compile(r'^\s*(log\s*in|login|sign\s*in)\s*$', re.I)).or_(
                pg.get_by_role('link', name=re.compile(r'^\s*(log\s*in|login|sign\s*in)\s*$', re.I)))
            safe(lambda: btn.locator('visible=true').first.click(timeout=3000))
        show_banner()
    first = (safe(lambda: context.pages, []) or [None])[0]
    if first is not None:
        safe(lambda: first.bring_to_front())
    if sys.platform == 'darwin':
        safe(lambda: subprocess.Popen(['osascript', '-e', 'tell application "Google Chrome for Testing" to activate', '-e',
                                       f'display notification "Log in in the Chrome window ({env}). The test carries on by itself." with title "QA bot: log in needed" sound name "Glass"'],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    show_banner()
    open_login(first)
    log(f'\n[{env}] A Chrome window is open on {base} with the login box.')
    log(f"[{env}] Log in or sign up there and type the OTP yourself. The signed-in checks start by themselves once you're in (not before).")
    entered = threading.Event()
    if tty:
        def read():
            try:
                sys.stdin.readline()
                entered.set()
            except Exception:
                pass
        threading.Thread(target=read, daemon=True).start()
    until = time.time() + 15 * 60
    reopen = time.time() + 10
    while time.time() < until:
        if is_in():
            hide_banner()
            log(f'[{env}] Signed in — starting the checks.')
            return True
        show_banner()  # a page change (the login form, OTP) drops it, so put it back
        if time.time() > reopen:
            # the page may not have been ready for the first try, or the box was closed: open it again (no-op while it's open)
            reopen = time.time() + 10
            open_login((safe(lambda: context.pages, []) or [None])[0])
        if entered.is_set() and not is_in():
            # signed-in checks only ever run signed in: Enter without a login doesn't start them
            entered.clear()
            log(f'[{env}] Not logged in yet: log in in the Chrome window first. The signed-in checks start once you are in.')
        if entered.is_set():
            hide_banner()
            if not is_in():
                log(f'[{env}] Still no sign-in cookie; testing anyway.')
            return True
        time.sleep(2)
    return False


# ---------- settings from the command line ----------
def _setup(argv) -> int | None:
    C.argv = list(argv)
    C.flags = {a for a in argv if a.startswith('--')}
    pos = [a for a in argv if not a.startswith('--')] + [None, None, None]
    project, env_arg, path_arg = pos[0], pos[1], pos[2]
    targets = json.loads((HERE / 'targets.json').read_text(encoding='utf8'))['projects']
    # Any URL: `qa-bot https://frontend-test.impacteerstest.com/apps/jobs?tab=saved`. A URL of a known project picks its
    # project, env and rules; any other site is tested as a live site (look and click only, nothing sent).
    if re.match(r'^https?://', project or '', re.I):
        u = urlsplit(project)
        path = (u.path or '/') + (f'?{u.query}' if u.query else '')
        hits = [{'id': pid, 'env': env, 't': t} for pid, t in targets.items() for env, b in t['envs'].items() if origin_of(b) == origin_of(project)]
        # Same host for both projects (test / prod): /apps/* is the Next.js app, the rest the Astro site.
        hit = next((x for x in hits if (x['id'] == 'next') == (u.path or '/').startswith('/apps')), hits[0] if hits else None)
        if hit:
            project, env_arg, path_arg = hit['id'], hit['env'], path
        else:
            targets['url'] = {'label': u.netloc, 'envs': {'site': origin_of(project)}, 'defaultPath': path, 'signedInCookie': flag_value('cookie', None)}
            project, env_arg, path_arg = 'url', 'site', path
    if not project or not env_arg or project not in targets:
        log(f"Usage: qa-bot <{'|'.join(targets.keys())}> <local|test|prod[,…]> [/path | all] [--mobile | --both] [--signed-in | --auth=both] [--headed] [--max-steps=80]")
        log('   or: qa-bot <any URL> [--auth=both] …')
        return 2
    proj = targets[project]
    envs = [e.strip() for e in env_arg.split(',') if e.strip()]
    for env in envs:
        if env not in proj['envs']:
            print(f"No \"{env}\" env for {project}. Known: {', '.join(proj['envs'].keys())}", file=sys.stderr, flush=True)
            return 2
    C.project, C.proj, C.envs, C.path_arg, C.targets = project, proj, envs, path_arg, targets
    C.viewports = ['desktop', 'mobile'] if '--both' in C.flags else ['mobile'] if '--mobile' in C.flags else ['desktop']
    # Who to test as: out = signed out (default), in = signed in by hand, both = the same checks twice, before and after login.
    C.AUTH = 'both' if '--both-auth' in C.flags else flag_value('auth', 'in' if '--signed-in' in C.flags else 'out')
    C.AUTH_MODES = ['out', 'in'] if C.AUTH == 'both' else ['in' if C.AUTH == 'in' else 'out']
    C.signed_in = 'in' in C.AUTH_MODES
    # In the background by default (no window). --headed shows it. A run that needs your login always opens its one
    # window, and every check runs in that window's one tab.
    C.headed = '--headed' in C.flags
    C.MAX_STEPS = js_num(flag_value('max-steps', 40 if path_arg == 'all' else 200))
    # --allow-writes: let the page really send uploads / saves (local and test only — never prod).
    C.allow_writes = '--allow-writes' in C.flags
    # --conditions=<file.md>: run the conditions written in that file (see qa_bot/conditions.py) instead of the automatic checks.
    C.conditions, C.conditions_file, C.conditions_ran = None, None, set()
    cond_arg = flag_value('conditions', None)
    if cond_arg:
        from qa_bot.conditions import parse as parse_conditions
        cf = Path(cond_arg) if Path(cond_arg).is_absolute() else (HERE / cond_arg if (HERE / cond_arg).exists() else HERE / 'rules' / cond_arg)
        if not cf.exists():
            print(f'Conditions file not found: {cond_arg}', file=sys.stderr, flush=True)
            return 2
        C.conditions = parse_conditions(cf.read_text('utf8'))
        C.conditions_file = cf.name
        if not C.conditions['sections']:
            print(f'{cf.name} has no "## section" with numbered conditions.', file=sys.stderr, flush=True)
            return 2
        # A file with [signed in] sections runs signed out and signed in unless --auth says otherwise: the bot opens Chrome
        # and waits for you to log in (once per env; the login is saved for later runs).
        # The file's own "Auth:" line (signed out | signed in | both) unless the command gives --auth; with neither, a file
        # with [signed in] sections runs both. Signed in: the bot opens Chrome and waits for you to log in (once per env).
        explicit_auth = any(a.startswith('--auth=') for a in C.argv) or C.flags & {'--signed-in', '--both-auth'}
        want = C.conditions.get('auth') or ('both' if any(sec['auth'] == 'in' for sec in C.conditions['sections']) else None)
        if not explicit_auth and want:
            C.AUTH = want
            C.AUTH_MODES = ['out', 'in'] if want == 'both' else [want]
            C.signed_in = 'in' in C.AUTH_MODES
            log(f"{cf.name}: testing {'signed out, then signed in' if want == 'both' else 'signed in only' if want == 'in' else 'signed out only'}"
                f"{' (log in when the Chrome window asks)' if C.signed_in else ''}. Change it with the file's Auth: line or --auth=out|in|both.")
    if C.allow_writes and 'prod' in envs:
        print('--allow-writes is never allowed on prod.', file=sys.stderr, flush=True)
        return 2
    # Test resumes from ./resumes (PDF / DOC / DOCX / RTF), uploaded on every page with a file input.
    d = HERE / 'resumes'
    C.ALL_RESUMES = [str(d / f) for f in sorted(os.listdir(d)) if re.search(r'\.(pdf|docx?|rtf)$', f, re.I)] if d.exists() else []
    # Each upload is checked with ONE PDF and ONE Word file. If one fails, the next file of the same kind is tried
    # (to tell a bad file from a broken page). --all-files uploads every file in ./resumes.
    C.ALL_FILES = '--all-files' in C.flags
    C.RESUMES = list(C.ALL_RESUMES) if C.ALL_FILES else [f for f in (next((x for x in C.ALL_RESUMES if file_kind(x) == k), None) for k in ('pdf', 'doc')) if f]

    # ---------- rules ----------
    rules_file = HERE / 'rules' / f'{project}.yml'
    C.rules = (parse_yaml(rules_file.read_text(encoding='utf8')) or {}) if rules_file.exists() else {}
    # rules/<project>.auto.yml is generated from the frontend code (sync_rules) on every run: every page and its fields.
    # A field or page added in the code is checked on the next run; rules/<project>.yml is applied on top of it.
    # rules/<project>.fields.yml: what each kind of text box must allow (phone = digits, name = letters…), set in the app.
    field_rules_file = HERE / 'rules' / f'{project}.fields.yml'
    try:
        C.FIELD_RULES = [r for r in ((parse_yaml(field_rules_file.read_text(encoding='utf8')) or {}).get('fieldRules') or []) if r and r.get('match')] if field_rules_file.exists() else []
    except Exception as e:
        log(f'rules/{project}.fields.yml: {e}')
        C.FIELD_RULES = []
    C.auto_rules = {}
    if project == 'next':
        try:
            r = _sync_next_rules()
            log(f"Conditions from the code: {r['routes']} pages, {r['fields']} fields{' (updated from the latest code)' if r.get('changed') else ''}." if r.get('ok') else f"Conditions from the code: skipped — {r.get('why')}")
        except Exception as e:
            log(f'Conditions from the code: skipped — {err_msg(e)}')
        auto_file = HERE / 'rules' / f'{project}.auto.yml'
        if auto_file.exists():
            C.auto_rules = parse_yaml(auto_file.read_text(encoding='utf8')) or {}
    rd = C.rules.get('defaults') or {}
    C.DEFAULTS = {
        'slowMs': 5000,
        'api': '/api/|/v1/',
        'ignoreApi': r'google|gtag|clarity|hotjar|sentry|facebook|doubleclick|analytics|segment|mixpanel|cdn-cgi|cloudflareinsights|cdn\.',
        'mustNotShow': ['undefined', 'NaN', '[object Object]'],
        'maxOptions': 15,
        **rd,
    }
    # defaults add to the built-in lists instead of replacing them
    C.DEFAULTS['mustNotShow'] = list(dict.fromkeys(['undefined', 'NaN', '[object Object]'] + [js_str(x) for x in (rd.get('mustNotShow') or [])]))

    # ---------- report folder ----------
    now = datetime.now(timezone.utc)
    stamp = now.strftime('%Y-%m-%d_%H%M%S')
    who = re.sub(r'[^a-z0-9]+', '-', urlsplit(proj['envs']['site']).netloc, flags=re.I) if project == 'url' else project
    auth_part = '-before-after-login' if C.AUTH == 'both' else '-signed-in' if C.AUTH == 'in' else ''
    path_part = re.sub(r'[^a-z0-9]+', '-', path_arg, flags=re.I) if path_arg and path_arg != 'all' else '-all' if path_arg == 'all' else ''
    C.DIR = HERE / 'reports' / f"{stamp}-{who}-{'-'.join(envs)}{auth_part}{path_part}"
    (C.DIR / 'shots').mkdir(parents=True, exist_ok=True)
    C.report = {
        'title': f"{proj['label']} — {'every page' if path_arg == 'all' else nn(path_arg, proj['defaultPath'])}{' (before and after login)' if C.AUTH == 'both' else ' (signed in)' if C.signed_in else ' (signed out)'}",
        'project': project,
        'createdAt': now.isoformat(timespec='milliseconds').replace('+00:00', 'Z'),
        'targets': [],
        'conditions': [],
        'steps': [],
        'notes': [],
    }
    return None


def _sync_next_rules() -> dict:
    """qa_bot.sync_rules when it is there, else the JS sync-rules.mjs."""
    try:
        from qa_bot.sync_rules import sync_next_rules  # type: ignore
    except ImportError:
        sync_next_rules = None
    if sync_next_rules is not None:
        return sync_next_rules()
    code = "import { syncNextRules } from './sync-rules.mjs'; console.log(JSON.stringify(syncNextRules()));"
    out = subprocess.run(['node', '--input-type=module', '-e', code], cwd=str(HERE), capture_output=True, text=True, timeout=120)
    lines = [ln for ln in out.stdout.strip().split('\n') if ln.strip()]
    if out.returncode != 0 or not lines:
        raise RuntimeError((out.stderr.strip().split('\n') or ['sync-rules.mjs failed'])[-1])
    return json.loads(lines[-1])


def _run_conditions(context, env, base, viewport, auth, tid, path):
    """--conditions=<file.md>: run that file's conditions instead of the automatic page checks."""
    from qa_bot.conditions import run_conditions, SEND
    guard = None
    blocked: set = set()
    if is_live(env) and not C.allow_writes:
        def guard(route):
            req = route.request
            token_refresh = re.search(r'/auth/(refresh|token)(/|\?|$)', req.url, re.I)
            try:
                if (req.resource_type in ('fetch', 'xhr') and req.method not in ('GET', 'HEAD', 'OPTIONS') and not token_refresh and not read_only_post(req, env)
                        and not (env != 'prod' and any(x in req.url for x in SEND))):
                    blocked.add(req)
                    return route.fulfill(status=204, body='')
                return route.fallback()
            except Exception:
                pass
    return run_conditions(C.conditions, context=context, env=env, base=base, viewport=viewport, auth=auth, tid=tid,
                          default_path=path, shots_dir=C.DIR / 'shots', settle=settle, guard=guard, ran=C.conditions_ran, log=log,
                          ui_out=C.report.setdefault('ui', []), api_out=C.report.setdefault('api', []), blocked=blocked,
                          ignore_api=C.DEFAULTS['ignoreApi'])


def _build_report(report_dir: Path) -> None:
    """qa_bot.report.build when it is there, else node build-report.mjs (output ignored, as before)."""
    try:
        from qa_bot.report import build  # type: ignore
    except ImportError:
        build = None
    if build is not None:
        try:
            build(report_dir, pdf='--pdf' in C.flags)
            return
        except Exception as e:
            print(f'Report builder (Python) failed: {err_msg(e)} — using build-report.mjs', file=sys.stderr, flush=True)
    subprocess.run(['node', str(HERE / 'build-report.mjs'), str(report_dir)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _local_answers(base: str) -> bool:
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    try:
        urllib.request.build_opener(NoRedirect).open(urllib.request.Request(base, method='HEAD'), timeout=15)
        return True
    except urllib.error.HTTPError:
        return True  # it answered (any status)
    except Exception:
        return False


# ---------- main ----------
def run(argv) -> int:
    code = _setup(argv)
    if code is not None:
        return code
    from playwright.sync_api import sync_playwright
    proj, report, envs, viewports, path_arg = C.proj, C.report, C.envs, C.viewports, C.path_arg
    with sync_playwright() as pw:
        C.pw = pw
        browser = pw.chromium.launch(headless=not C.headed)
        try:
            for env in envs:
                base = proj['envs'][env]
                if env == 'local':
                    if not _local_answers(base):
                        log(f"- {env}: {base} isn't answering (dev server not running) — skipped.")
                        report['targets'].append({'id': env, 'label': env[0].upper() + env[1:], 'url': base, 'kind': 'local', 'viewports': viewports, 'status': None, 'consoleErrors': [], 'failedRequests': [], 'fullShots': {}})
                        report['steps'].append({'target': env, 'viewport': viewports[0], 'page': nn(path_arg, proj['defaultPath']), 'group': 'Page', 'label': 'Open', 'expect': 'Dev server answers', 'verdict': 'SKIPPED', 'reason': f"{base} isn't answering. Start the dev server and run again."})
                        continue
                shared = None  # the one visible window: signed out first (login cleared), then you log in in it, then signed in
                for auth in C.AUTH_MODES:
                    tid = f'{env}-{auth}' if len(C.AUTH_MODES) > 1 else env
                    if 'in' in C.AUTH_MODES:
                        # A real, visible browser with its own saved profile per env: you sign in by hand on every run.
                        profile = HERE / '.profiles' / f'{C.project}-{env}'

                        def persistent(headless):
                            try:
                                return pw.chromium.launch_persistent_context(str(profile), headless=headless, ignore_https_errors=True, viewport=SIZES[viewports[0]],
                                                                    permissions=['clipboard-read', 'clipboard-write', 'camera', 'microphone'],
                                                                    # a fake camera and mic, so a device check (mock interview) passes without real ones
                                                                    args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
                            except Exception as e:
                                if 'ProcessSingleton' in str(e) or 'SingletonLock' in str(e):
                                    # another run (from the app, a terminal or Claude) has this env's signed-in Chrome profile open
                                    print(f'\n✗ Another signed-in run on {env} is already going (its Chrome window uses the saved sign-in for {env}). '
                                          f'Wait for it to finish, or stop it, then run this again.', flush=True)
                                    sys.exit(3)
                                raise
                        if shared is None:
                            # Signed in always means: you log in now. Forget the last run's login (cookies and storage) and ask again.
                            shared = persistent(False)
                            safe(lambda: shared.clear_cookies())
                            pg = shared.pages[0] if shared.pages else shared.new_page()
                            try:
                                pg.goto(base)
                                pg.evaluate('() => { try { localStorage.clear(); sessionStorage.clear(); } catch {} }')
                            except Exception:
                                pass
                        context = shared
                    if auth == 'in':
                        pg = context.pages[0] if context.pages else context.new_page()
                        # Whatever the signed-out checks left in this window must not carry into the login: e.g. a guest's
                        # mock interview setup (IndexedDB) starts an interview by itself, spending a credit, once signed in.
                        safe(lambda: pg.goto(base))
                        safe(lambda: pg.evaluate("""async () => {
                            try { localStorage.clear(); sessionStorage.clear(); } catch {}
                            try { for (const d of (await indexedDB.databases?.()) || []) if (d.name) indexedDB.deleteDatabase(d.name); } catch {}
                        }"""))
                        safe(lambda: pg.goto(base + (path_arg if path_arg and path_arg != 'all' else proj['defaultPath'])))
                        ok = wait_for_sign_in(context, env, base)
                        if not ok:
                            log(f'- {env}: not signed in after 15 minutes — skipped.')
                            report['targets'].append({'id': tid, 'label': f'{env[0].upper() + env[1:]} · signed in', 'url': base, 'kind': 'live' if is_live(env) else 'local', 'viewports': viewports, 'status': None, 'consoleErrors': [], 'failedRequests': [], 'fullShots': {}})
                            report['steps'].append({'target': tid, 'viewport': viewports[0], 'page': nn(path_arg, proj['defaultPath']), 'group': 'Page', 'label': 'Sign in', 'expect': 'You sign in in the Chrome window', 'verdict': 'SKIPPED', 'reason': 'Nobody signed in within 15 minutes.'})
                            context.close()
                            continue
                    elif shared is None:
                        context = browser.new_context(ignore_https_errors=True, permissions=['clipboard-read', 'clipboard-write'])
                    paths = discover_pages(context, env) if path_arg == 'all' else [nn(path_arg, proj['defaultPath'])]
                    if path_arg == 'all':
                        nl = '\n  '
                        log(f'\n{env}: {len(paths)} pages reached from the navigation:\n  {nl.join(paths)}')
                    env_label = urlsplit(base).netloc if C.project == 'url' else env[0].upper() + env[1:]
                    target = {'id': tid, 'label': f'{env_label} · {AUTH_LABEL[auth]}' if len(C.AUTH_MODES) > 1 or auth == 'in' else env_label,
                              'url': base + (path_arg if path_arg and path_arg != 'all' else proj['defaultPath']), 'kind': 'live' if is_live(env) else 'local',
                              'viewports': viewports, 'consoleErrors': [], 'failedRequests': [], 'fullShots': {}}
                    report['targets'].append(target)
                    for viewport in viewports:
                        queue = [{'path': pth, 'depth': 0} for pth in paths]
                        queued = set(paths)
                        extra = 0
                        while queue:
                            item = queue.pop(0)
                            path, depth = item['path'], item['depth']
                            log(f'\n▶ {env} · {AUTH_LABEL[auth]} · {viewport} · {base}{path}')
                            partial = []
                            if C.conditions is not None:
                                out = {'steps': _run_conditions(context, env, base, viewport, auth, tid, path), 'subPages': []}
                                report['steps'].extend(out['steps'])
                                if out['steps']:
                                    target['status'] = 200
                                    target['finalUrl'] = base + path
                                break
                            try:
                                out = run_page(context, env, viewport, path, auth, tid, partial)
                            except Exception as e:
                                closed = bool(re.search(r'closed|Target page|has been closed', err_str(e), re.I))
                                log(f"  ✗ {'The browser window was closed — stopping here.' if closed else 'The bot stopped on an error: ' + short(err_str(e).split(chr(10))[0], 160)}")
                                out = {'steps': partial + [{'target': tid, 'viewport': viewport, 'page': path, 'group': 'Page', 'label': 'Run stopped', 'expect': 'The run finishes', 'verdict': 'SKIPPED' if closed else 'UNCLEAR', 'reason': 'The browser window was closed during the run.' if closed else short(err_str(e), 300)}], 'subPages': []}
                                if closed:
                                    report['steps'].extend(out['steps'])
                                    queue.clear()
                                    break
                            report['steps'].extend(out['steps'])
                            # pages reached through this page's links get the full test too (one level deep, up to 8 per run)
                            for sp in out.get('subPages') or []:
                                if depth >= js_num(flag_value('max-depth', 2)) or sp in queued or extra >= js_num(flag_value('max-linked', 10)):
                                    continue
                                queued.add(sp)
                                extra += 1
                                queue.append({'path': sp, 'depth': depth + 1})
                                log(f'  + will also test {sp} (reached from {path})')
                            report['api'] = (report.get('api') or []) + (out.get('apiLog') or [])
                            if path == paths[0]:
                                for k in ('status', 'finalUrl', 'title'):
                                    if k in out:
                                        target[k] = out[k]
                                if out.get('fullShot'):
                                    target['fullShots'][viewport] = out['fullShot']
                    if context is not shared or auth == 'in':  # the shared window stays open for the login after the signed-out part
                        context.close()
        finally:
            safe(lambda: browser.close())

    if C.conditions is not None:
        from qa_bot.conditions import never_ran
        report['steps'].extend(never_ran(C.conditions, C.conditions_ran, C.AUTH_MODES, viewports))
        report['notes'].append(f"Conditions from {C.conditions_file} (no AI: each condition's steps were run as written).")
    if any(is_live(e) for e in envs) and not C.allow_writes:
        report['notes'].append('Live env: every non-GET request from the page was blocked, so the bot could not submit, save or send anything.')
    if C.allow_writes:
        report['notes'].append('--allow-writes: uploads and saves were really sent (local / test only).')
    if C.RESUMES:
        report['notes'].append(f'All {len(C.ALL_RESUMES)} test files from qa-bot/resumes were uploaded (--all-files).' if C.ALL_FILES else f"Uploads were checked with one PDF and one Word file ({', '.join(basename(f) for f in C.RESUMES)}); another file of the same kind is tried only if one fails. --all-files uploads all {len(C.ALL_RESUMES)}.")
    report['notes'].append("Slow and failing APIs were faked inside the bot's own browser only.")

    (C.DIR / 'results.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf8')
    _build_report(C.DIR)
    tally: dict = {}
    for s in report['steps']:
        tally[s['verdict']] = tally.get(s['verdict'], 0) + 1
    log(f"\n{len(report['steps'])} steps: {tally.get('PASS', 0)} pass, {tally.get('FAIL', 0)} fail, {tally.get('UNCLEAR', 0)} unclear, {tally.get('SKIPPED', 0)} skipped")
    log(f"Report: {str(C.DIR / 'index.html').replace(str(Path.home()), '~')}")
    log(f'REPORT_DIR={C.DIR}')
    if '--no-open' not in C.flags and sys.platform == 'darwin':
        subprocess.run(['open', str(C.DIR / 'index.html')])
    return 1 if tally.get('FAIL') else 0
