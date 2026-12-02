"""Test conditions written in a Markdown file, run by the bot itself (no AI, no tokens).

    qa-bot next test /apps/jobs --conditions=rules/next-jobs-user.md [--mobile | --both] [--auth=in | --auth=both]

The file:

    # Anything (title, notes)
    Page: `/apps/jobs`                      ← where each section starts (default: the run's page)

    ## Tabs [signed out] [desktop]          ← a section; tags pick when it runs (none = always)
    1. Only the Search tab → see "Search"; not see "Applied"
    2. Saved asks to sign in → open "/apps/jobs?tab=saved"; see "Sign in to see your jobs"

Every numbered line is one condition: a description, then `→` (or `->`), then steps separated by `;`. Each condition starts
on a fresh load of `Page:` (unless its first step is an `open`), so one condition's modal or search never leaks into the next. A line with no `→` is listed as
"not automated" (UNCLEAR). Tags: [signed out] [signed in] [desktop] [mobile] [tablet].

Steps (text in "double quotes"; matching is case-sensitive, as shown on screen):
    open "/path" | open "https://…"         go to a page (a path is on the env's site)
    click "Text"                            the visible button / link / tab / option / label / text with that name
    click "Text" #2                         the 2nd one
    click css "selector"                    the first visible match of a CSS selector (#N works here too)
    click "Text" if there                   click it only when it is on the page (no fail when it isn't)
    click "Text" opens "part-of-url"        the click opens a new tab whose URL contains that text (the tab is closed)
    type "value" in "Field"                 fill a field found by its label, placeholder or name
    press "Enter"                           a key on the focused element
    focus css "selector" [#N]               put the keyboard focus there (for arrow-key controls like drag handles)
    value "Field" is "text" | is not "text" what the field holds now (e.g. a mobile box that keeps digits only)
    upload "resumes/x.pdf"                  put that file (path from the qa-bot folder) in the open dialog's file box, else the page's
    download "Button" ".pdf"                click it and wait for a file download (that ends in .pdf)
    order "A" before "B"                    heading / text A is above B on the page
Section tags also take [local] [test] [prod]: the section runs only on those envs (e.g. real downloads, uploads).
    back | reload | wait 2s | wait 500ms
    print "Download report (PDF)"           a button that opens the print dialog (a PDF download): checks it does, then shows the
                                            page as it prints, so this condition's picture is the PDF's look
    screen                                  back to the normal view after print
    send "/sessions"                        test / local only (fails on prod): for the rest of this condition, really send the page's
                                            writes whose URL has that text (e.g. start a mock interview: uses a credit)
    forget "resumeBuilder"                  remove saved browser data (local / session storage) whose key has that text, then reload
    see "Text"                              on the page within 8 s
    not see "Text"                          not on the page (after 1 s)
    url has "x" | url not has "x"
    count css "selector" is 10 | at most 10 | at least 1
    style css "selector" font-size is "16px"   a computed style of the first visible match
    link "Text" has "part-of-href"
    clipboard has "x"
    pick "Filter" #2 | pick "Filter" "Option"   open a filter dropdown, tick an option (remembered as "picked"), close it
    clear "Filter"                          open that filter and press its Clear
    tick "Location" #1                      in the open All Filter panel, tick that group's 1st option (remembered as "picked")
    ticked "Location" #1                    that option is ticked
    api "/jobs" status 200                  every call this condition made whose URL has that text answered 200
    api "/jobs" under 3s | under 800ms      the slowest of them was faster than that
    api "/jobs" at most 1 time              the exact same call (method + full URL) was not made more often
    #-1 / #-2                               after click css, tick, ui: the last one / the one before it
    every css "card" has picked             every visible card's text has the picked option (outlined green / red)
    every css "card" has "text"             every visible card's text has that text
    every css "card" in range picked        the picked option is a number range ("0-3 years", "8+ years"): every card's
                                            "N-M yrs" overlaps it
    remember number "jobs found"            the number before that text ("1,612 jobs found" → 1612)
    number "jobs found" is remembered | is at most remembered | is not remembered
    ui "Education card" around "Education"  the same, for the card round that heading / text (no selector needed)
    ui "Job card" css "selector" [#N]       the UI tab shows that component: one picture with each part numbered, its box
                                            (background, border, radius, padding) and each part's text, colours (hex), font

On live envs every non-GET request from the page is answered by the bot itself (nothing is sent), as in normal runs.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

SIZES = {'desktop': {'width': 1440, 'height': 900}, 'mobile': {'width': 390, 'height': 844}, 'tablet': {'width': 820, 'height': 1180}}
AUTH_TAGS = {'signed out': 'out', 'signed-out': 'out', 'logged out': 'out', 'signed in': 'in', 'signed-in': 'in', 'logged in': 'in'}
VIEW_TAGS = {'desktop', 'mobile', 'tablet'}
ENV_TAGS = {'local', 'test', 'prod'}
SEND: set[str] = set()  # url parts the guard lets through for the running condition (the `send` step)
HERE = Path(__file__).resolve().parent.parent  # qa-bot/: upload paths are relative to it (resumes/…, files/…)
ARROW = re.compile(r'\s*(?:→|->)\s*')
NUMBERED = re.compile(r'^\s*(\d+)[.)]\s+(.*\S)\s*$')
CLICKABLE_ROLES = ('button', 'link', 'tab', 'menuitem', 'option', 'radio', 'checkbox', 'switch')


# ---------- parsing ----------
def parse(text: str) -> dict:
    """{'page': '/apps/jobs' | None, 'sections': [{'name', 'auth', 'view', 'items': [{'n', 'text', 'steps' | None}]}]}"""
    page, auth = None, None
    sections: list[dict] = []
    current = None
    for raw in text.splitlines():
        line = raw.rstrip()
        m = re.match(r'^\s*page\s*:\s*`?([^`\s]+)`?', line, re.I)
        if m and current is None:
            page = m.group(1)
            continue
        # Auth: signed out | signed in | both — how the file runs when the command gives no --auth
        m = re.match(r'^\s*auth\s*:\s*`?([a-z -]+?)`?\s*$', line, re.I)
        if m and current is None:
            word = m.group(1).strip().lower()
            auth = 'both' if word.startswith('both') else AUTH_TAGS.get(word)
            continue
        if line.startswith('## '):
            head = line[3:]
            tags = [t.strip().lower() for t in re.findall(r'\[([^\]]+)\]', head)]
            current = {'name': re.sub(r'\s*\[[^\]]+\]', '', head).strip(),
                       'auth': next((AUTH_TAGS[t] for t in tags if t in AUTH_TAGS), None),
                       'view': next((t for t in tags if t in VIEW_TAGS), None),
                       'envs': [t for t in tags if t in ENV_TAGS], 'items': []}
            sections.append(current)
            continue
        m = NUMBERED.match(line)
        if m and current is not None:
            body = m.group(2)
            parts = ARROW.split(body, maxsplit=1)
            steps = split_steps(parts[1]) if len(parts) == 2 else None
            current['items'].append({'n': int(m.group(1)), 'text': strip_md(parts[0]), 'steps': steps})
    return {'page': page, 'auth': auth, 'sections': sections}


def strip_md(s: str) -> str:
    return re.sub(r'\*\*|`', '', s).strip()


def split_steps(s: str) -> list[str]:
    """Split on ';' outside double quotes."""
    out, buf, quoted = [], '', False
    for ch in s:
        if ch == '"':
            quoted = not quoted
        if ch == ';' and not quoted:
            if buf.strip():
                out.append(buf.strip())
            buf = ''
        else:
            buf += ch
    if buf.strip():
        out.append(buf.strip())
    return out


def quoted(s: str) -> list[str]:
    return re.findall(r'"([^"]*)"', s)


# ---------- running ----------
class StepFailed(Exception):
    pass


def visible_first(loc):
    try:
        n = min(loc.count(), 30)
    except Exception:
        return None
    for i in range(n):
        el = loc.nth(i)
        try:
            if el.is_visible():
                return el
        except Exception:
            pass
    return None


def find_clickable(p, text: str, nth: int = 1):
    pools = [p.get_by_role(r, name=text, exact=True) for r in CLICKABLE_ROLES]
    pools += [p.get_by_label(text, exact=True), p.get_by_text(text, exact=True), p.get_by_role('button', name=text), p.get_by_text(text)]
    for loc in pools:
        seen = 0
        try:
            count = min(loc.count(), 30)
        except Exception:
            continue
        for i in range(count):
            el = loc.nth(i)
            try:
                if el.is_visible():
                    seen += 1
                    if seen == nth:
                        return el
            except Exception:
                pass
    # not on the page itself: a frame in it (e.g. the hosted mock interview's Start Interview / End Interview)
    for f in (getattr(p, 'frames', None) or [])[1:]:
        el = find_clickable(f, text, nth)
        if el is not None:
            return el
    return None


def find_field(p, name: str):
    for loc in (p.get_by_label(name, exact=True), p.get_by_placeholder(name, exact=True), p.get_by_role('textbox', name=name),
                p.get_by_role('searchbox', name=name), p.get_by_label(name), p.get_by_placeholder(name), p.locator(f'[name="{name}"]')):
        # only something you can type in: a list labelled like the field (e.g. the skill chips under it) is not the field
        el = visible_first(loc.and_(p.locator('input, textarea, select, [contenteditable]:not([contenteditable="false"])')))
        if el is not None:
            return el
    return None


def ws(t: str) -> str:
    # the page shows runs of spaces as one ("M.Ponnisha -  resume.pdf" reads "M.Ponnisha - resume.pdf")
    return re.sub(r'\s+', ' ', t)


def safe_off(p, ev, fn):
    try:
        p.remove_listener(ev, fn)
    except Exception:
        pass


def body_text(p) -> str:
    # the page and the frames in it (e.g. the hosted mock interview), so `see` finds text inside a frame too
    out = []
    for i, f in enumerate(getattr(p, 'frames', None) or [p]):
        try:
            out.append(f.locator('body').inner_text(timeout=5000 if i == 0 else 1500))
        except Exception:
            pass
    return '\n'.join(out)


def wait_until(p, check, timeout_ms: int) -> bool:
    waited = 0
    while True:
        if check():
            return True
        if waited >= timeout_ms:
            return False
        p.wait_for_timeout(250)
        waited += 250


def nth_of(step: str) -> int:
    """#2 = the 2nd; #-1 = the last, #-2 = the one before it."""
    m = re.search(r'#(-?\d+)\s*$', step)
    return int(m.group(1)) if m else 1


def pick_nth(items: list, n: int):
    try:
        return items[n - 1] if n > 0 else items[n]
    except IndexError:
        return None


JS_OUTLINE = """(els, bad) => els.forEach((el, i) => { el.style.outline = bad.includes(i) ? '3px solid #dc2626' : '3px solid #16a34a';
  el.style.outlineOffset = '-3px'; })"""


def number_before(text: str, label: str):
    m = re.search(r'([\d,]+)\s*%?\s*' + re.escape(label), text)
    return int(m.group(1).replace(',', '')) if m else None


def range_of(text: str):
    """"0-3 years" → (0, 3); "8+ years" → (8, 99); "5 yrs" → (5, 5); None when there is no number."""
    t = text.replace('–', '-').replace('—', '-')
    m = re.search(r'(\d+)\s*-\s*(\d+)', t)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r'(\d+)\s*\+', t)
    if m:
        return int(m.group(1)), 99
    m = re.search(r'(\d+)', t)
    return (int(m.group(1)), int(m.group(1))) if m else None


def open_filter(p, label: str):
    btn = visible_first(p.get_by_role('button', name=re.compile('^' + re.escape(label) + r'(\s*\d+)?$')))
    if btn is None:
        raise StepFailed(f'No "{label}" filter button')
    btn.click(timeout=10000)
    p.wait_for_timeout(400)


def visible_items(loc) -> list:
    return [loc.nth(i) for i in range(min(sel_count(loc), 200)) if loc.nth(i).is_visible()]


def mark(mem: dict, els, label: str) -> None:
    """Remember the element(s) a step looked at; their boxes go on the condition's screenshot with this step's number."""
    els = [e for e in (els if isinstance(els, list) else [els]) if e is not None]
    if els:
        mem.setdefault('marks', []).append({'step': mem.get('step_no', 0), 'label': label, 'els': els})


JS_MARKS = """(boxes) => boxes.forEach((b) => {
  const mk = (css, text) => { const d = document.createElement('div'); d.setAttribute('data-qa-badge', '');
    d.style.cssText = 'position:fixed;z-index:2147483647;pointer-events:none;' + css; if (text) d.textContent = text; document.documentElement.appendChild(d); };
  mk(`left:${b.x - 3}px;top:${b.y - 3}px;width:${b.w + 6}px;height:${b.h + 6}px;border:3px solid ${b.c};border-radius:6px;box-shadow:0 0 0 9999px rgba(0,0,0,${b.dim})`);
  if (b.tag) mk(`left:${Math.max(0, b.x - 3)}px;top:${b.y > 24 ? b.y - 24 : b.y + b.h + 4}px;background:${b.c};color:#fff;font:700 12px/20px system-ui;padding:0 7px;border-radius:5px;white-space:nowrap;max-width:420px;overflow:hidden;text-overflow:ellipsis`, b.tag);
})"""
MARK_COLORS = ['#ea580c', '#2563eb', '#9333ea', '#0891b2', '#db2777', '#65a30d']


def draw_marks(p, marks: list) -> None:
    """Boxes (numbered by step) round everything the condition checked; the rest of the page is dimmed a little."""
    boxes = []
    for i, m in enumerate(marks):
        first = True
        for el in m['els']:
            try:
                if not el.is_visible():
                    continue
                if not boxes:
                    el.scroll_into_view_if_needed(timeout=2000)
                bb = el.bounding_box()
            except Exception:
                continue
            if bb and bb['width'] and bb['height']:
                boxes.append({'x': bb['x'], 'y': bb['y'], 'w': bb['width'], 'h': bb['height'], 'c': MARK_COLORS[i % len(MARK_COLORS)],
                              'tag': f"{m['step']}. {m['label']}" if first else '', 'dim': 0})
                first = False
    if boxes:
        boxes[0]['dim'] = 0.12  # one shadow is enough to dim the page
        try:
            p.evaluate(JS_MARKS, boxes)
        except Exception:
            pass


def plain(step: str, mem: dict) -> str:
    """A step in everyday words for the report."""
    s, q, low = step.strip(), quoted(step), step.strip().lower()
    n = nth_of(s)
    which = '' if not re.search(r'#-?\d+\s*$', s) else ('the last ' if n == -1 else 'the one before the last ' if n == -2 else f'the #{n} ')
    rules = [
        (r'^open ', lambda: f'Opened {q[0]}'), (r'^back$', lambda: 'Pressed the browser Back'), (r'^reload$', lambda: 'Reloaded the page'),
        (r'^wait ', lambda: 'Waited ' + s[5:]), (r'^forget ', lambda: f'Started clean (forgot saved "{q[0]}" data) and reloaded'), (r'^press ', lambda: f'Pressed {q[0]}'),
        (r'^type ', lambda: f'Typed "{q[0]}" in the {q[1]} box'),
        (r'^value .* is not ', lambda: f'The {q[0]} box no longer has "{q[1]}"'), (r'^value ', lambda: f'The {q[0]} box has "{q[1]}"'),
        (r'^upload ', lambda: f'Chose the file {q[0]}'), (r'^download ', lambda: f'Clicked "{q[0]}" and a file downloaded'),
        (r'^order ', lambda: f'"{q[0]}" is above "{q[1]}"'), (r'^focus ', lambda: f'Put the keyboard focus on {which or "the first "}match of {q[0]}'),
        (r'^click css ', lambda: f'Clicked {which or "the first "}match of {q[0]}'), (r'^click ', lambda: f'Clicked {which}"{q[0]}"'),
        (r'^not see ', lambda: f'"{q[0]}" is not on the page'), (r'^see ', lambda: f'"{q[0]}" is on the page'),
        (r'^url not has', lambda: f'The URL does not have "{q[0]}"'), (r'^url has', lambda: f'The URL has "{q[0]}"'),
        (r'^count ', lambda: f'{mem.get("said") or "Counted"} (needed {re.search(r"(is|at most|at least) \d+$", low).group(0)})'),
        (r'^style ', lambda: f'{q[0]}: ' + re.search(r'"\s+([a-z-]+)\s+is', s).group(1) + f' is {q[1]}'),
        (r'^pick ', lambda: f'Picked {which}option in the {q[0]} filter' + (f': "{mem["picked"]}"' if mem.get('pickedFilter') == q[0] else '')),
        (r'^clear ', lambda: f'Cleared the {q[0]} filter'),
        (r'^ticked ', lambda: f'Option {n} in {q[0]} is ticked'), (r'^tick ', lambda: f'Ticked option {n} in {q[0]}'),
        (r'^every .* in range', lambda: 'Every card is in the picked range (green outline; red = wrong)'),
        (r'^every ', lambda: 'Every card shows ' + ('the picked option' if 'picked' in low else f'"{q[1]}"') + ' (green outline; red = wrong)'),
        (r'^remember ', lambda: f'Noted the number before "{q[0]}"'),
        (r'^number .* at most', lambda: f'The "{q[0]}" number did not go up'), (r'^number .* not ', lambda: f'The "{q[0]}" number changed'),
        (r'^number ', lambda: f'The "{q[0]}" number is back to what it was'),
        (r'^api .*status', lambda: f'API calls with "{q[0]}" answered ' + low.split()[-1]),
        (r'^api .*under', lambda: f'API calls with "{q[0]}" answered in under ' + low.split()[-1]),
        (r'^api ', lambda: f'The same "{q[0]}" call was not repeated'),
        (r'^ui ', lambda: f'Measured the {q[0]} (see the UI tab)'),
    ]
    for pat, say in rules:
        if re.search(pat, low):
            try:
                return say()
            except Exception:
                break
    return s


def run_step(p, context, base: str, step: str, settle, mem: dict | None = None) -> None:
    mem = mem if mem is not None else {}
    s = step.strip()
    low = s.lower()
    q = quoted(s)

    if low.startswith('open '):
        if not q:
            raise StepFailed('open needs a "path"')
        url = q[0] if re.match(r'https?://', q[0]) else base.rstrip('/') + '/' + q[0].lstrip('/')
        p.goto(url, wait_until='domcontentloaded', timeout=60000)
        settle(p)
        return
    if low == 'back':
        p.go_back(wait_until='domcontentloaded')
        settle(p)
        return
    if low == 'screen':  # back from a `print` step's print view
        p.emulate_media(media='screen')
        settle(p, 300)
        return
    if low.startswith('print '):
        # "Download (PDF)" buttons that open the browser's print dialog: catch the call instead of the dialog,
        # then show the page as it prints (the picture of this condition is the PDF's look)
        el = find_clickable(p, q[0])
        if el is None:
            raise StepFailed(f'Nothing visible called "{q[0]}" to click')
        p.evaluate("() => { window.__qaPrinted = 0; window.print = () => { window.__qaPrinted++; }; }")
        el.click(timeout=10000)
        if not wait_until(p, lambda: p.evaluate('() => window.__qaPrinted || 0') > 0, 5000):
            raise StepFailed(f'"{q[0]}" did not start printing (no print dialog)')
        p.emulate_media(media='print')
        settle(p, 500)
        mark(mem, el, 'print')
        mem['said'] = 'the print dialog opened; the picture shows the page as it prints'
        return
    if low.startswith('send '):
        if mem.get('env') == 'prod':
            raise StepFailed('send is never allowed on prod')
        SEND.add(q[0])
        mem['said'] = f'writes to "{q[0]}" are sent for real'
        return
    if low.startswith('forget '):
        if not q:
            raise StepFailed('forget needs a "part of the key"')
        p.evaluate("""(part) => [localStorage, sessionStorage].forEach((st) =>
            Object.keys(st).filter((k) => k.includes(part)).forEach((k) => st.removeItem(k)))""", q[0])
        p.reload(wait_until='domcontentloaded')
        settle(p)
        return
    if low == 'reload':
        p.reload(wait_until='domcontentloaded')
        settle(p)
        return
    m = re.match(r'^wait\s+(\d+(?:\.\d+)?)\s*(ms|s)?$', low)
    if m:
        p.wait_for_timeout(float(m.group(1)) * (1 if m.group(2) == 'ms' else 1000))
        return
    if low.startswith('press '):
        p.keyboard.press(q[0] if q else s.split(None, 1)[1])
        settle(p, 300)
        return
    if low.startswith('type '):
        if len(q) < 2:
            raise StepFailed('type needs "value" in "Field"')
        el = find_field(p, q[1])
        if el is None:
            raise StepFailed(f'No field "{q[1]}" on the page')
        el.fill(q[0])
        mark(mem, el, f'typed "{q[0][:20]}"')
        settle(p, 300)
        return
    m = re.match(r'^value\s+"[^"]*"\s+is\s+(not\s+)?"', low)
    if m:
        el = find_field(p, q[0])
        if el is None:
            raise StepFailed(f'No field "{q[0]}" on the page')
        got = el.input_value()
        if m.group(1) and got == q[1]:
            raise StepFailed(f'The {q[0]} box still has "{got}"')
        if not m.group(1) and got != q[1]:
            raise StepFailed(f'The {q[0]} box has "{got}", expected "{q[1]}"')
        mark(mem, el, f'= "{got[:20]}"')
        return
    if low.startswith('upload '):
        if not q:
            raise StepFailed('upload needs a "file path"')
        path = (HERE / q[0]) if not Path(q[0]).is_absolute() else Path(q[0])
        if not path.exists():
            raise StepFailed(f'No file {path}')
        # the file box of an open dialog first (an upload modal), else the page's first one; file inputs are usually hidden
        loc = p.locator('[role=dialog] input[type=file]')
        if not sel_count(loc):
            loc = p.locator('input[type=file]')
        if not sel_count(loc):
            raise StepFailed('No file box on the page (open the upload first)')
        loc.first.set_input_files(str(path))
        settle(p, 500)
        return
    m = re.match(r'^download\s+"', low)
    if m:
        el = find_clickable(p, q[0], nth_of(s))
        if el is None:
            raise StepFailed(f'Nothing visible called "{q[0]}" to click')
        mark(mem, el, 'download')
        with p.expect_download(timeout=90000) as info:
            el.click(timeout=10000)
        name = info.value.suggested_filename
        if len(q) > 1 and not name.lower().endswith(q[1].lower()):
            raise StepFailed(f'Downloaded "{name}", not a {q[1]} file')
        mem['note'] = f'Downloaded "{name}".'
        settle(p, 300)
        return
    m = re.match(r'^order\s+"[^"]*"\s+before\s+"', low)
    if m:
        def top(text):
            el = visible_first(p.get_by_role('heading', name=text, exact=True)) or visible_first(p.get_by_text(text, exact=True))
            if el is None:
                raise StepFailed(f'"{text}" is not on the page')
            return el, el.bounding_box()['y']
        (a, ya), (b, yb) = top(q[0]), top(q[1])
        mark(mem, [a, b], f'"{q[0]}" above "{q[1]}"')
        if ya >= yb:
            raise StepFailed(f'"{q[0]}" is below "{q[1]}"')
        return
    if low.startswith('focus css '):
        el = pick_nth(visible_items(p.locator(q[0])), nth_of(s)) if q else None
        if el is None:
            raise StepFailed(f'Nothing visible matches "{q[0] if q else ""}" to focus')
        el.focus()
        mark(mem, el, 'focused')
        return
    if low.startswith('click '):
        if low.startswith('click css '):
            if not q:
                raise StepFailed('click css needs a "selector"')
            el = pick_nth(visible_items(p.locator(q[0])), nth_of(s))
            target = q[0]
        else:
            if not q:
                raise StepFailed('click needs a "Text"')
            el = find_clickable(p, q[0], nth_of(s))
            target = q[0]
        if el is None:
            if low.endswith(' if there'):  # optional: e.g. a terms box shown only to someone who hasn't agreed yet
                mem['said'] = 'not there, skipped'
                return
            raise StepFailed(f'Nothing visible called "{target}" to click')
        opens = re.search(r'\bopens\s+"([^"]*)"', s)
        if opens:
            with context.expect_page(timeout=15000) as info:
                el.click(timeout=10000)
            tab = info.value
            try:
                tab.wait_for_load_state('domcontentloaded', timeout=20000)
            except Exception:
                pass
            ok = wait_until(tab, lambda: opens.group(1) in tab.url, 10000)
            url = tab.url
            tab.close()
            if not ok:
                raise StepFailed(f'The new tab went to {url[:160]}, not a URL with "{opens.group(1)}"')
            settle(p, 300)
            return
        mark(mem, el, 'clicked')
        el.click(timeout=10000)
        settle(p)
        return
    if low.startswith('not see '):
        p.wait_for_timeout(1000)
        if ws(q[0]) in ws(body_text(p)):
            raise StepFailed(f'"{q[0]}" is on the page')
        return
    if low.startswith('see '):
        if not wait_until(p, lambda: ws(q[0]) in ws(body_text(p)), 8000):
            raise StepFailed(f'"{q[0]}" is not on the page')
        # the heading or the page's own content first, the side menu last
        main = p.locator('main, [role=main], [role=dialog]')
        found = next((e for e in (visible_first(p.get_by_role('heading', name=q[0], exact=True)), visible_first(main.get_by_text(q[0], exact=True)),
                                  visible_first(main.get_by_text(q[0])), visible_first(p.get_by_text(q[0], exact=True)), visible_first(p.get_by_text(q[0]))) if e), None)
        mark(mem, found, f'"{q[0][:30]}"')
        return
    m = re.match(r'^url\s+(not\s+)?has\s+', low)
    if m:
        has = q[0] in p.url
        if m.group(1) and has:
            raise StepFailed(f'The URL {p.url} has "{q[0]}"')
        if not m.group(1) and not wait_until(p, lambda: q[0] in p.url, 5000):
            raise StepFailed(f'The URL {p.url} has no "{q[0]}"')
        return
    m = re.match(r'^count\s+css\s+"[^"]*"\s+(is|at most|at least)\s+(\d+)$', low)
    if m:
        loc = p.locator(q[0])
        n = sum(1 for i in range(min(sel_count(loc), 500)) if loc.nth(i).is_visible())
        want = int(m.group(2))
        ok = n == want if m.group(1) == 'is' else n <= want if m.group(1) == 'at most' else n >= want
        if not ok:
            raise StepFailed(f'{n} visible "{q[0]}", expected {m.group(1)} {want}')
        mem['said'] = f'{n} found'
        mark(mem, visible_items(loc)[:12], f'{n} found')
        return
    m = re.match(r'^style\s+css\s+"[^"]*"\s+([a-z-]+)\s+is\s+"', low)
    if m:
        p.mouse.move(0, 0)  # a hover colour is not the colour
        p.wait_for_timeout(300)
        el = visible_first(p.locator(q[0]))
        if el is None:
            raise StepFailed(f'Nothing visible matches "{q[0]}"')
        got = el.evaluate('(e, prop) => getComputedStyle(e).getPropertyValue(prop)', m.group(1)).strip()
        if got != q[1]:
            raise StepFailed(f'{m.group(1)} is {got}, expected {q[1]}')
        mark(mem, el, f'{m.group(1)} {got}')
        return
    if low.startswith('link '):
        el = visible_first(p.get_by_role('link', name=q[0]))
        if el is None:
            raise StepFailed(f'No visible link "{q[0]}"')
        href = el.get_attribute('href') or ''
        if q[1] not in href:
            raise StepFailed(f'The link goes to {href[:160]}, not a URL with "{q[1]}"')
        return
    if low.startswith('clipboard has'):
        got = p.evaluate('() => navigator.clipboard.readText().catch(() => "")') or ''
        if q[0] not in got:
            raise StepFailed(f'The clipboard holds "{got[:120]}", not "{q[0]}"')
        return
    if low.startswith('pick '):
        if not q:
            raise StepFailed('pick needs a "Filter"')
        open_filter(p, q[0])
        items = visible_items(p.get_by_role('menuitemcheckbox')) or visible_items(p.get_by_role('menuitem')) or visible_items(p.get_by_role('option'))
        if not items:
            p.keyboard.press('Escape')
            raise StepFailed(f'The "{q[0]}" filter has no options')
        if len(q) > 1:
            item = next((it for it in items if q[1] in (it.inner_text() or '')), None)
            if item is None:
                p.keyboard.press('Escape')
                raise StepFailed(f'No "{q[1]}" option in the "{q[0]}" filter')
        else:
            n = nth_of(s)
            if n > len(items):
                p.keyboard.press('Escape')
                raise StepFailed(f'The "{q[0]}" filter has only {len(items)} options')
            item = items[n - 1]
        mem['picked'] = re.sub(r'\s+', ' ', item.inner_text() or '').strip()
        mem['pickedFilter'] = q[0]
        item.click(timeout=10000)
        p.keyboard.press('Escape')
        settle(p)
        return
    if low.startswith('tick ') or low.startswith('ticked '):
        if not q:
            raise StepFailed('tick needs a "Group"')
        group = p.locator('[role=dialog] fieldset').filter(has=p.locator('legend', has_text=re.compile(rf'^\s*{re.escape(q[0])}\s*$')))
        if not sel_count(group):
            raise StepFailed(f'No "{q[0]}" group in the open panel (open it with click "All Filter")')
        boxes = visible_items(group.first.locator('label'))
        box = pick_nth(boxes, nth_of(s))
        if box is None:
            raise StepFailed(f'The "{q[0]}" group has only {len(boxes)} options')
        label = re.sub(r'\s+', ' ', box.inner_text() or '').strip()
        if low.startswith('ticked '):
            if not box.locator('input').first.is_checked():
                raise StepFailed(f'"{label}" in {q[0]} is not ticked')
            return
        mem['picked'], mem['pickedFilter'] = label, q[0]
        mem.setdefault('ticked', []).append(f'{q[0]}: "{label}"')
        box.click(timeout=10000)
        return
    if low.startswith('clear '):
        open_filter(p, q[0])
        btn = visible_first(p.get_by_role('button', name=f'Clear {q[0].lower()} filter'))
        if btn is None:
            p.keyboard.press('Escape')
            raise StepFailed(f'No Clear button in the "{q[0]}" filter (nothing picked?)')
        btn.click(timeout=10000)
        settle(p)
        return
    m = re.match(r'^every\s+css\s+"[^"]*"\s+(has|in range)\s+(picked|")', low)
    if m:
        want = mem.get('picked') if m.group(2) == 'picked' else (q[1] if len(q) > 1 else '')
        if not want:
            raise StepFailed('Nothing picked yet (use a pick step first)')
        cards = visible_items(p.locator(q[0]))
        if not cards:
            raise StepFailed(f'No visible "{q[0]}" to check')
        texts = [re.sub(r'\s+', ' ', c.inner_text() or '') for c in cards]
        bad = []
        if m.group(1) == 'in range':
            want_r = range_of(want)
            if want_r is None:
                raise StepFailed(f'"{want}" is not a number range')
            for i, t in enumerate(texts):
                got = re.search(r'(\d+\s*(?:-\s*\d+|\+)?)\s*yrs', t)
                r = range_of(got.group(1)) if got else None
                if r is None or r[1] < want_r[0] or r[0] > want_r[1]:
                    bad.append(i)
        else:
            needle = want.split(',')[0].strip().lower()
            bad = [i for i, t in enumerate(texts) if needle not in t.lower()]
        safe_outline(p, q[0], bad)
        if bad:
            examples = ' | '.join(texts[i][:70] for i in bad[:3])
            raise StepFailed(f'{len(bad)} of {len(cards)} cards don\'t match "{want}" (outlined red): {examples}')
        mem['note'] = f'{len(cards)} of {len(cards)} cards match "{want}" (outlined green).'
        return
    m = re.match(r'^remember\s+number\s+"', low)
    if m:
        if not wait_until(p, lambda: number_before(body_text(p), q[0]) is not None, 8000):
            raise StepFailed(f'No number before "{q[0]}"')
        mem['number'] = number_before(body_text(p), q[0])
        return
    m = re.match(r'^number\s+"[^"]*"\s+is\s+(at most\s+|not\s+)?remembered$', low)
    if m:
        if mem.get('number') is None:
            raise StepFailed('Nothing remembered yet (use remember number first)')
        before = mem['number']
        ok = False
        got = None
        for _ in range(16):
            got = number_before(body_text(p), q[0])
            if got is not None:
                ok = got <= before if (m.group(1) or '').startswith('at most') else got != before if m.group(1) else got == before
                if ok:
                    break
            p.wait_for_timeout(500)
        if not ok:
            raise StepFailed(f'"{q[0]}" shows {got}, remembered {before} ({(m.group(1) or "same as").strip()})')
        mem.setdefault('notes', []).append(f'{q[0]}: {before} → {got}')
        return
    m = re.match(r'^api\s+"[^"]*"\s+(status\s+(\d{3})|under\s+(\d+(?:\.\d+)?)\s*(ms|s)|at most\s+(\d+)\s+times?)$', low)
    if m:
        p.wait_for_timeout(1500)  # let calls still on their way finish
        # a repeat costs the same whether or not the bot answered it; status and time only count calls that really went out
        hits = [c for c in mem.get('calls', lambda: [])() if q[0] in c['url'] and (m.group(5) or not c.get('faked'))]
        if not hits:
            raise StepFailed(f'No API call with "{q[0]}" in its URL during this condition')
        if m.group(2):
            bad = [c for c in hits if c['status'] != int(m.group(2))]
            if bad:
                raise StepFailed(f'{len(bad)} of {len(hits)} "{q[0]}" calls answered {bad[0]["status"]}, not {m.group(2)}: {bad[0]["url"][:150]}')
        elif m.group(3):
            limit = float(m.group(3)) * (1000 if m.group(4) == 's' else 1)
            slow = max(hits, key=lambda c: c['ms'])
            if slow['ms'] > limit:
                raise StepFailed(f'"{q[0]}" took {slow["ms"]:,} ms ({slow["ms"] / 1000:.2f} s), over {m.group(3)}{m.group(4)}: {slow["url"][:150]}')
        else:
            same: dict = {}
            for c in hits:
                k = c['method'] + ' ' + c['url'] + (' ' + c['request'] if c.get('request') else '')
                same[k] = same.get(k, 0) + 1
            url, n = max(same.items(), key=lambda kv: kv[1])
            if n > int(m.group(5)):
                raise StepFailed(f'The same call was made {n} times: {url[:160]}')
        mem['note'] = f'{len(hits)} "{q[0]}" call(s), slowest {max(c["ms"] for c in hits):,} ms ({max(c["ms"] for c in hits) / 1000:.2f} s).'
        return
    if low.startswith('ui '):
        around = re.match(r'^ui\s+"[^"]*"\s+around\s+"', low)
        if len(q) < 2 or (' css ' not in low and not around):
            raise StepFailed('ui needs a "Name" and css "selector" or around "Heading"')
        if 'ui_dir' not in mem:
            return  # run outside the conditions runner: nothing to save to
        if around:
            text = q[1]
            el = next((e for e in (visible_first(p.get_by_role('heading', name=text, exact=True)), visible_first(p.get_by_role('dialog', name=text)),
                                   visible_first(p.get_by_text(text, exact=True)), visible_first(p.get_by_text(text))) if e), None)
            if el is None:
                raise StepFailed(f'"{text}" is not on the page')
            el.evaluate(JS_CARD)
            selector, nth = '[data-qa-card]', 1
        else:
            selector, nth = q[1], nth_of(s)
        n = len(mem.setdefault('components', []))
        try:
            mem['components'].append(collect_component(p, q[0], selector, nth, mem['ui_dir'] / f"{mem['ui_prefix']}-{n}.png"))
            mark(mem, pick_nth(visible_items(p.locator(selector)), nth).element_handle(), f'UI: {q[0]}')
        finally:
            p.evaluate("() => document.querySelectorAll('[data-qa-card]').forEach((e) => e.removeAttribute('data-qa-card'))")
        return
    raise StepFailed(f'Unknown step: {s}')


# ---------- UI: one component (a job card, the filter bar…) and every part inside it ----------
JS_COMP = r"""(el) => {
  const hex = (c) => {
    const m = (c || '').match(/rgba?\(([^)]+)\)/);
    if (!m) return c || '';
    const [r, g, b, a] = m[1].split(/[ ,/]+/).filter(Boolean).map(Number);
    const h2 = (n) => Math.round(n).toString(16).padStart(2, '0');
    return '#' + h2(r) + h2(g) + h2(b) + (a !== undefined && a < 1 ? h2(a * 255) : '');
  };
  const clear = (c) => !c || c === 'transparent' || /rgba\([^)]*,\s*0\)$/.test(c);
  const bgOf = (e) => { for (; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor; if (!clear(c)) return c; } return 'rgb(255, 255, 255)'; };
  const border = (cs) => { const w = parseFloat(cs.borderTopWidth) || 0; return w && cs.borderTopStyle !== 'none' ? `${w}px ${hex(cs.borderTopColor)}` : 'none'; };
  const font = (cs) => cs.fontFamily.split(',')[0].replace(/["']/g, '').trim().replace(/^_+/, '').replace(/_[0-9a-f]{5,}(_Fallback)?$/i, '').replace(/_/g, ' ');
  const radius = (cs) => cs.borderTopLeftRadius === '0px' ? '0' : cs.borderTopLeftRadius;
  const INTER = 'button,a[href],[role=button],[role=tab],[role=link],input,textarea,select';
  const kindOf = (e) => {
    const t = e.tagName.toLowerCase(), r = e.getAttribute('role');
    if (/^h[1-6]$/.test(t)) return 'Heading';
    if (r === 'tab') return 'Tab';
    if (t === 'button' || r === 'button') return 'Button';
    if (t === 'a' || r === 'link') return 'Link';
    if (t === 'input' || t === 'textarea' || t === 'select') return 'Field';
    return 'Text';
  };
  const ownText = (e) => [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ').replace(/\s+/g, ' ').trim();
  const shown = (e) => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width && r.height && cs.visibility !== 'hidden' && +cs.opacity !== 0; };
  const cs0 = getComputedStyle(el), r0 = el.getBoundingClientRect();
  const box = { background: hex(bgOf(el)), border: border(cs0), radius: radius(cs0), padding: cs0.padding, shadow: cs0.boxShadow === 'none' ? 'none' : 'yes',
                size: `${Math.round(r0.width)}×${Math.round(r0.height)}` };
  const parts = [];
  for (const e of [el, ...el.querySelectorAll('*')]) {
    if (parts.length >= 30) break;
    if (!shown(e)) continue;
    const kind = kindOf(e);
    const inner = e !== el && e.parentElement.closest(INTER);
    if (inner && el.contains(inner) && inner !== el) continue;  // text inside a button is the button's
    let text = kind === 'Text' || kind === 'Heading' ? ownText(e) : (e.innerText || e.value || e.placeholder || '').replace(/\s+/g, ' ').trim();
    if (!text && kind !== 'Text' && kind !== 'Heading') text = e.getAttribute('aria-label') ? `[${e.getAttribute('aria-label')}]` : '';
    if (!text) continue;
    const cs = getComputedStyle(e), r = e.getBoundingClientRect();
    parts.push({ kind, text: text.slice(0, 80), color: hex(cs.color), background: hex(bgOf(e)), border: border(cs), fontSize: cs.fontSize,
                 fontWeight: cs.fontWeight, font: font(cs), radius: radius(cs) });
    // a numbered badge + dashed box over the part, so the picture shows which row is which (removed after the screenshot)
    const n = parts.length;
    const mk = (css) => { const d = document.createElement('div'); d.setAttribute('data-qa-badge', ''); d.style.cssText = 'position:fixed;z-index:2147483647;pointer-events:none;' + css; document.body.appendChild(d); return d; };
    mk(`left:${r.left - 1}px;top:${r.top - 1}px;width:${r.width + 2}px;height:${r.height + 2}px;border:1px dashed #ea580c;border-radius:3px`);
    mk(`left:${Math.max(r0.left, r.left - 7)}px;top:${Math.max(r0.top, r.top - 7)}px;min-width:14px;height:14px;padding:0 3px;border-radius:7px;background:#ea580c;color:#fff;font:700 10px/14px system-ui;text-align:center`).textContent = n;
  }
  return { box, parts };
}"""


# From a heading (or any text), up to the nearest box that looks like its card: a dialog, a section / article / list item /
# header / nav / form, or anything with its own border, shadow or background, clearly bigger than the text itself.
JS_CARD = """(start) => {
  const r0 = start.getBoundingClientRect();
  // a block with no card of its own (an empty state, a page heading) stops before the page itself: at most half the screen
  const big = (r) => r.width * r.height > 0.5 * innerWidth * innerHeight;
  let best = null;
  const clear = (c) => !c || c === 'transparent' || /rgba\\([^)]*,\\s*0\\)$/.test(c);
  for (let e = start.parentElement; e && e !== document.body; e = e.parentElement) {
    const cs = getComputedStyle(e), r = e.getBoundingClientRect();
    if (r.width < r0.width + 16 && r.height < r0.height + 16) continue;
    if (big(r) && e.getAttribute('role') !== 'dialog' && best) { best.setAttribute('data-qa-card', ''); return true; }
    if (!big(r)) best = e;
    const boxed = ['top', 'right', 'bottom', 'left'].filter((k) => parseFloat(cs['border-' + k + '-width']) > 0 && cs['border-' + k + '-style'] !== 'none').length >= 3;
    const own = boxed || cs.boxShadow !== 'none' || (!clear(cs.backgroundColor) && cs.backgroundColor !== getComputedStyle(e.parentElement).backgroundColor);
    if (e.getAttribute('role') === 'dialog' || /^(SECTION|ARTICLE|LI|HEADER|NAV|FORM|FIELDSET|ASIDE)$/.test(e.tagName) || own) {
      e.setAttribute('data-qa-card', ''); return true;
    }
  }
  start.setAttribute('data-qa-card', ''); return false;
}"""


def collect_component(p, name: str, selector: str, nth: int, shot_path: Path) -> dict:
    """The nth visible match of selector as one component: its box (background, border, radius, padding) and every part
    inside it (text, colours as hex, font), with one screenshot of the component where each part carries its number."""
    el = pick_nth(visible_items(p.locator(selector)), nth)
    if el is None:
        raise StepFailed(f'no visible match #{nth} for css "{selector}"')
    el.scroll_into_view_if_needed(timeout=5000)
    p.wait_for_timeout(200)
    data = el.evaluate(JS_COMP)
    try:
        el.screenshot(path=str(shot_path), timeout=5000, animations='disabled')
        data['shot'] = f'shots/{shot_path.name}'
    except Exception:
        data['shot'] = None
    finally:
        p.evaluate("() => document.querySelectorAll('[data-qa-badge]').forEach((e) => e.remove())")
    return {'name': name, **data}


def safe_outline(p, selector: str, bad: list[int]) -> None:
    try:
        p.locator(selector).evaluate_all(JS_OUTLINE.replace('els.forEach', 'els.filter((e) => e.offsetParent !== null).forEach'), bad)
    except Exception:
        pass


def sel_count(loc) -> int:
    try:
        return loc.count()
    except Exception:
        return 0


def run_conditions(spec: dict, *, context, env: str, base: str, viewport: str, auth: str, tid: str, default_path: str,
                   shots_dir: Path, settle, guard=None, ran: set | None = None, log=print, ui_out: list | None = None,
                   api_out: list | None = None, blocked: set | None = None, ignore_api: str = r'$^') -> list[dict]:
    """Runs every section that fits this pass (auth, screen size) and returns report steps."""
    steps: list[dict] = []
    ran = ran if ran is not None else set()
    start_path = spec.get('page') or default_path
    for si, section in enumerate(spec['sections']):
        if section['auth'] and section['auth'] != auth:
            continue
        if section.get('envs') and env not in section['envs']:
            continue
        view = section['view']
        # an untagged section runs at every size; a tagged one in the pass of its size (tablet: in the first pass)
        if view in ('desktop', 'mobile') and view != viewport:
            continue
        size = view or viewport
        key = (si, tid, auth, size)  # per env too: the same file runs on local, test and prod
        if key in ran:
            continue
        ran.add(key)
        log(f"\n  ▸ {section['name']} [{size} · {'signed in' if auth == 'in' else 'signed out'}]")
        # the tab already open in the window (the one you logged in in), not a new window per section
        p = next((x for x in context.pages if not x.is_closed()), None) or context.new_page()
        errors: list[str] = []
        on_err = lambda e: errors.append(str(e)[:200])
        # Every fetch / XHR (not analytics): method, URL, status, time. Tagged with the condition that made it.
        calls: list[dict] = []
        started: dict = {}
        cur = {'step': None}
        skip = re.compile(ignore_api, re.I)

        def on_req(req):
            if req.resource_type in ('fetch', 'xhr') and not skip.search(req.url):
                started[req] = time.monotonic()

        def on_done(req, failed=False):
            t0 = started.pop(req, None)
            if t0 is None:
                return
            res = None if failed else req.response()
            body = ''
            try:
                body = res.body().decode('utf-8', 'replace')[:30000] if res else ''
            except Exception:
                pass
            try:
                post = (req.post_data or '')[:4000]
            except Exception:
                post = ''
            entry = {'method': req.method, 'url': req.url, 'request': post, 'ms': round((time.monotonic() - t0) * 1000),
                     'status': f'failed: {req.failure}' if failed else (res.status if res else None), 'size': len(body), 'body': body,
                     'step': cur['step'], 'target': tid, 'viewport': size, 'page': re.sub(r'^https?://[^/]+', '', p.url)}
            if blocked is not None and req in blocked:
                entry['faked'] = 'blocked by the bot (live env: nothing is sent)'
            calls.append(entry)
            if api_out is not None:
                api_out.append(entry)
        on_fail = lambda r: on_done(r, True)

        def attach(pg):
            pg.set_viewport_size(SIZES[size])
            if guard is not None:
                pg.route('**/*', guard)
            for ev, fn in (('pageerror', on_err), ('request', on_req), ('requestfinished', on_done), ('requestfailed', on_fail)):
                pg.on(ev, fn)
        attach(p)
        for item in section['items']:
            if p.is_closed():
                # the tab was closed (by hand or a crash): carry on in a new one instead of failing every condition after it
                try:
                    p = context.new_page()
                    attach(p)
                    log('    (the tab was closed: carrying on in a new one)')
                except Exception:
                    pass
            cur['step'] = f"{si + 1}.{item['n']}"
            first_call = len(calls)
            try:
                p.emulate_media(media='screen')  # a `print` step in the last condition left the page in print view
            except Exception:
                pass
            if item['steps'] and not item['steps'][0].lower().startswith('open '):
                try:
                    p.goto(base.rstrip('/') + '/' + start_path.lstrip('/'), wait_until='domcontentloaded', timeout=60000)
                    settle(p)
                except Exception as e:
                    log(f'    ✗ could not open {start_path}: {str(e)[:120]}')
            shot = f"shots/c{si + 1:02d}-{item['n']:02d}-{tid}-{size}.png"
            if not item['steps']:
                verdict, reason = 'UNCLEAR', 'No "→ steps" written for this condition, so the bot can\'t check it.'
            else:
                errors.clear()
                SEND.clear()
                mem: dict = {'env': env, 'calls': lambda: calls[first_call:], 'ui_dir': shots_dir, 'ui_prefix': f"ui-c{si + 1:02d}-{item['n']:02d}-{tid}-{auth}-{size}"}
                verdict, lines = 'PASS', []
                for i, st in enumerate(item['steps'], 1):
                    mem['step_no'], mem['said'] = i, ''
                    try:
                        run_step(p, context, base, st, settle, mem)
                        boxed = any(m['step'] == i for m in mem.get('marks', []))
                        lines.append(f'{i}. ✓ {plain(st, mem)}' + (' — box ' + str(i) + ' in the picture' if boxed else ''))
                    except Exception as e:
                        verdict = 'FAIL'
                        lines.append(f'{i}. ✗ {plain(st, mem)} — FAILED: ' + (str(e) if isinstance(e, StepFailed) else str(e).splitlines()[0][:200]))
                        lines += [f'{k}. – {plain(x, mem)} (not run)' for k, x in enumerate(item['steps'][i:], i + 1)]
                        break
                extra = [x for x in [mem.get('note'), '; '.join(mem.get('notes', []))] if x]
                if errors:
                    extra.append('Page errors: ' + ' | '.join(errors[:2]))
                reason = ('All steps passed:' if verdict == 'PASS' else 'Failed:') + '\n' + '\n'.join(lines + extra)
                if ui_out is not None and mem.get('components'):
                    ui_out.append({'target': tid, 'viewport': size, 'auth': auth, 'page': start_path, 'components': mem['components']})
            try:
                if item['steps']:
                    draw_marks(p, mem.get('marks', []))
                p.screenshot(path=str(shots_dir / Path(shot).name))
                p.evaluate("() => document.querySelectorAll('[data-qa-badge]').forEach((e) => e.remove())")
            except Exception:
                shot = None
            mark = {'PASS': '✓', 'FAIL': '✗', 'UNCLEAR': '?'}.get(verdict, '?')
            log(f"    {mark} {item['n']}. {item['text']}" + ('' if verdict == 'PASS' else ' — ' + next((x for x in reason.split('\n') if '✗' in x), reason)))
            steps.append({'target': tid, 'viewport': size, 'page': re.sub(r'^https?://[^/]+', '', p.url) or start_path,
                          'group': f"Conditions · {section['name']}", 'label': f"{item['n']}. {item['text']}",
                          'expect': ' ; '.join(item['steps'] or []) or 'Checked by hand', 'url': p.url,
                          'verdict': verdict, 'reason': reason, 'consoleErrors': list(errors), 'shot': shot, 'api': calls[first_call:]})
        # keep the tab for the next section: drop this section's listeners and guard instead of closing it
        for ev, fn in (('pageerror', on_err), ('request', on_req), ('requestfinished', on_done), ('requestfailed', on_fail)):
            safe_off(p, ev, fn)
        if guard is not None:
            try:
                p.unroute('**/*', guard)
            except Exception:
                pass
    return steps


def never_ran(spec: dict, ran: set, auth_modes: list[str], viewports: list[str]) -> list[dict]:
    """A SKIPPED step for each condition whose section never fit this run (e.g. [signed in] in a signed-out run)."""
    out = []
    for si, section in enumerate(spec['sections']):
        if any(isinstance(k, tuple) and k[0] == si for k in ran):
            continue
        need = []
        if section['auth'] and section['auth'] not in auth_modes:
            need.append('--auth=in' if section['auth'] == 'in' else '--auth=out')
        if section.get('envs'):
            need.append(' or '.join(section['envs']) + ' (this section only runs there)')
        if section['view'] in ('mobile', 'desktop') and section['view'] not in viewports:
            need.append('--mobile' if section['view'] == 'mobile' else 'desktop (no --mobile)')
        for item in section['items']:
            out.append({'target': '-', 'viewport': section['view'] or viewports[0], 'page': '-', 'group': f"Conditions · {section['name']}",
                        'label': f"{item['n']}. {item['text']}", 'expect': ' ; '.join(item['steps'] or []) or 'Checked by hand',
                        'verdict': 'SKIPPED', 'reason': 'Not run: needs ' + (' and '.join(need) or 'another run') + '.'})
    return out
