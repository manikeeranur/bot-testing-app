"""Reads impacteers-frontend-new's code and writes rules/next.auto.yml: every /apps page and the form fields its code
renders (label, placeholder, required, file:line). The bot runs this before every `next` run, so a page or a field
added in the code is checked on the very next run. Hand-written rules in rules/next.yml are applied on top.

    qa-bot-sync            # writes rules/next.auto.yml
    qa-bot-sync --print    # prints a summary too

Python port of sync-rules.mjs: parses the code with tree-sitter instead of the TypeScript compiler.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

import tree_sitter as ts
import tree_sitter_typescript as tst
import yaml

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / 'rules' / 'next.auto.yml'

# Pages not worth checking: OAuth callbacks, the docs site and the component showcase.
SKIP_ROUTES = re.compile(r'^/apps/(auth/|docs\b|reusable-ui\b)')
# The UI library: shared by every page, holds no page-specific fields.
LIB_DIRS = re.compile(r'/src/components/(base|application|foundations|shared-assets)/')
FIELD_TAGS = re.compile(
    r'^(Input|InputBase|InputGroup|Select|NativeSelect|ComboBox|MultiSelect|TagSelect|TextArea|Textarea|Checkbox|'
    r'RadioGroup|Radio|Toggle|Switch|DatePicker|DateRangePicker|PhoneInput|PinInput|FileUpload\w*|FileTrigger|'
    r'input|textarea|select)$'
)
LABEL_PROPS = ('label', 'aria-label', 'placeholder')
CONFIG_KEYS = ('placeholder', 'required', 'isRequired', 'inputType', 'fieldType')

TSX = ts.Language(tst.language_tsx())
TS = ts.Language(tst.language_typescript())
PARSERS = {True: ts.Parser(TSX), False: ts.Parser(TS)}
_DYN = '(call_expression function: (import) arguments: (arguments . (string) @spec))'
QUERIES = {
    True: (ts.Query(TSX, _DYN), ts.Query(TSX, '(jsx_self_closing_element) @n (jsx_opening_element) @n (object) @n')),
    False: (ts.Query(TS, _DYN), ts.Query(TS, '(object) @n')),
}
UNWRAP = {'as_expression', 'satisfies_expression', 'parenthesized_expression', 'type_assertion'}

_ESC = re.compile(r'\\(u\{[0-9a-fA-F]+\}|u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|\r\n|[\s\S])')
_SIMPLE_ESC = {'n': '\n', 't': '\t', 'r': '\r', 'b': '\b', 'f': '\f', 'v': '\v', '0': '\0',
               '\n': '', '\r\n': '', '\r': '', '\u2028': '', '\u2029': ''}


def _cook(raw: str) -> str:
    """JS string escapes → the string's value."""
    if '\\' not in raw:
        return raw

    def one(m: re.Match) -> str:
        e = m.group(1)
        if e[0] == 'u' and len(e) > 1:
            return chr(int(e[2:-1] if e[1] == '{' else e[1:], 16))
        if e[0] == 'x' and len(e) == 3:
            return chr(int(e[1:], 16))
        return _SIMPLE_ESC.get(e, e)

    return _ESC.sub(one, raw)


def _named(n):
    """Named children without comments."""
    return [c for c in n.named_children if c.type != 'comment']


def _first(n):
    c = _named(n)
    return c[0] if c else None


def _unwrap(n):
    while n is not None and n.type in UNWRAP:
        n = _first(n) if n.type != 'type_assertion' else (_named(n) or [None])[-1]
    return n


def _route_key(s: str):
    """Approximates String.prototype.localeCompare (ICU root collation) for route paths."""
    punct = '_-,;:!?.\'"()[]{}@*/\\&#%`^+<=>|~$'
    out = []
    for ch in s:
        lo = ch.lower()
        if lo in punct:
            out.append((0, punct.index(lo)))
        elif lo.isdigit():
            out.append((1, ord(lo)))
        else:
            out.append((2, ord(lo)))
    return out, [ch.isupper() for ch in s]


_YAML_LOADER = getattr(yaml, 'CSafeLoader', yaml.SafeLoader)
_SAFE_PLAIN = re.compile(r"[A-Za-z][A-Za-z0-9 .,/()&'+-]*[A-Za-z0-9.)]")
_YAML_WORDS = re.compile(r'(?i)(y|n|yes|no|true|false|on|off|null|nan|inf)')


def _yaml_str(s: str) -> str:
    if _SAFE_PLAIN.fullmatch(s) and not _YAML_WORDS.fullmatch(s) and '  ' not in s:
        return s
    plain_ok = (
        s and s == s.strip() and '\n' not in s and ': ' not in s and ' #' not in s and not s.endswith(':')
        and s[0] not in '-?:,[]{}#&*!|>\'"%@`'
    )
    if plain_ok:
        try:
            if yaml.load(f'k: {s}', Loader=_YAML_LOADER) == {'k': s}:
                return s
        except yaml.YAMLError:
            pass
    return json.dumps(s, ensure_ascii=False)


def _yaml_scalar(v) -> str:
    if v is True:
        return 'true'
    if v is False:
        return 'false'
    if isinstance(v, (int, float)):
        return str(v)
    return _yaml_str(str(v))


def _dump(v, indent: int = 0) -> list[str]:
    """Block YAML in the style of the `yaml` npm package (sequences indented under their key)."""
    pad = ' ' * indent
    lines: list[str] = []
    if isinstance(v, dict):
        for k, x in v.items():
            key = _yaml_str(str(k))
            if isinstance(x, dict) and x:
                lines.append(f'{pad}{key}:')
                lines += _dump(x, indent + 2)
            elif isinstance(x, list) and x:
                lines.append(f'{pad}{key}:')
                lines += _dump(x, indent + 2)
            elif isinstance(x, dict):
                lines.append(f'{pad}{key}: {{}}')
            elif isinstance(x, list):
                lines.append(f'{pad}{key}: []')
            else:
                lines.append(f'{pad}{key}: {_yaml_scalar(x)}')
    else:
        for x in v:
            if isinstance(x, dict) and x:
                sub = _dump(x, indent + 2)
                lines.append(f'{pad}- {sub[0][indent + 2:]}')
                lines += sub[1:]
            else:
                lines.append(f'{pad}- {_yaml_scalar(x)}')
    return lines


def sync_next_rules(print_: bool = False) -> dict:
    targets = json.loads((HERE / 'targets.json').read_text('utf8'))
    repo_s = str(((targets.get('projects') or {}).get('next') or {}).get('repo') or '')
    repo = os.path.abspath(re.sub(r'^~', lambda _: os.path.expanduser('~'), repo_s))
    src = os.path.join(repo, 'src')
    if not os.path.exists(src):
        return {'ok': False, 'why': f'frontend-new not found at {repo}'}

    # ---------- files ----------
    parsed: dict[str, tuple] = {}  # file → (root node, source bytes, is_tsx)

    # Opening a file is slow on this machine (~0.8 ms each, ~1000 files), so files are read ahead in threads as soon
    # as an import names them.
    pool = ThreadPoolExecutor(max_workers=16)
    reads: dict[str, Future] = {}

    def _read(file: str) -> bytes:
        with open(file, 'rb') as fh:
            return fh.read()

    def prefetch(files) -> None:
        for f in files:
            if f not in reads and not LIB_DIRS.search(f):
                reads[f] = pool.submit(_read, f)

    def parse(file: str):
        r = parsed.get(file)
        if r is None:
            fut = reads.get(file)
            data = fut.result() if fut is not None else _read(file)
            tsx = file.endswith('x')
            r = (PARSERS[tsx].parse(data).root_node, data, tsx)
            parsed[file] = r
        return r

    def text(node, data: bytes) -> str:
        return data[node.start_byte:node.end_byte].decode('utf8', 'replace')

    exists_cache: dict[str, bool] = {}

    def is_file(f: str) -> bool:
        r = exists_cache.get(f)
        if r is None:
            r = exists_cache[f] = os.path.isfile(f)
        return r

    def resolve_import(frm: str, spec: str):
        if spec.startswith('@/'):
            base = os.path.normpath(os.path.join(src, spec[2:]))
        elif spec.startswith('.'):
            base = os.path.normpath(os.path.join(os.path.dirname(frm), spec))
        else:
            return None
        for f in (base, base + '.tsx', base + '.ts', os.path.join(base, 'index.tsx'), os.path.join(base, 'index.ts')):
            if is_file(f):
                return f
        return None

    def string_value(n, data: bytes) -> str:
        raw = text(n, data)[1:-1]
        if n.parent is not None and n.parent.type == 'jsx_attribute':
            return raw  # JSX attribute strings have no escapes
        return _cook(raw)

    def source_of(st, data):
        s = st.child_by_field_name('source')
        return string_value(s, data) if s is not None and s.type == 'string' else None

    imports_cache: dict[str, tuple] = {}

    def imports_of(file: str):
        r = imports_cache.get(file)
        if r is not None:
            return r
        root, data, tsx = parse(file)
        names: dict[str, tuple] = {}  # local name → (file, name)
        files: list[str] = []
        for st in root.named_children:
            if st.type not in ('import_statement', 'export_statement'):
                continue
            spec = source_of(st, data)
            if spec is None:
                continue
            f = resolve_import(file, spec)
            if not f:
                continue
            files.append(f)
            if st.type == 'import_statement':
                for clause in st.named_children:
                    if clause.type != 'import_clause':
                        continue
                    for ni in clause.named_children:
                        if ni.type != 'named_imports':
                            continue
                        for el in ni.named_children:
                            if el.type != 'import_specifier':
                                continue
                            nm = el.child_by_field_name('name')
                            al = el.child_by_field_name('alias')
                            ntext = string_value(nm, data) if nm.type == 'string' else text(nm, data)
                            names[text(al or nm, data)] = (f, ntext)
        # next/dynamic(() => import('…')) pulls a component in too
        caps = ts.QueryCursor(QUERIES[tsx][0]).captures(root).get('spec', [])
        for s in sorted(caps, key=lambda n: n.start_byte):
            f = resolve_import(file, string_value(s, data))
            if f:
                files.append(f)
        prefetch(files)
        r = imports_cache[file] = (names, files)
        return r

    # ---------- constants: const X = 'a' / { a: 'b', c: { d: 'e' } } / [...] ----------
    const_cache: dict[str, dict] = {}

    def consts_of(file: str) -> dict:
        m = const_cache.get(file)
        if m is not None:
            return m
        m = const_cache[file] = {}
        root, data, _ = parse(file)
        for st in root.named_children:
            if st.type == 'export_statement':
                st = st.child_by_field_name('declaration')
                if st is None:
                    continue
            if st.type not in ('lexical_declaration', 'variable_declaration'):
                continue
            for d in st.named_children:
                if d.type != 'variable_declarator':
                    continue
                nm, val = d.child_by_field_name('name'), d.child_by_field_name('value')
                if nm is not None and nm.type == 'identifier' and val is not None:
                    m[text(nm, data)] = val
        return m

    def lookup(file: str, name: str, depth: int = 0):
        """Finds what an identifier means in a file: its own const, or the const it imports."""
        if depth > 6:
            return None
        own = consts_of(file).get(name)
        if own is not None:
            return own, file
        imp = imports_of(file)[0].get(name)
        if imp:
            return lookup(imp[0], imp[1], depth + 1)
        # `export * from` / `export { X } from` barrels
        root, data, _ = parse(file)
        for st in root.named_children:
            if st.type == 'export_statement':
                spec = source_of(st, data)
                if spec is not None:
                    f = resolve_import(file, spec)
                    if f:
                        r = lookup(f, name, depth + 1)
                        if r:
                            return r
        return None

    def key_text(k, data) -> str | None:
        if k.type == 'string':
            return string_value(k, data)
        if k.type == 'computed_property_name':
            return None
        return text(k, data)

    def prop(obj, key: str, data: bytes):
        obj = _unwrap(obj)
        if obj is None or obj.type != 'object':
            return None
        for p in obj.named_children:
            if p.type == 'pair' and key_text(p.child_by_field_name('key'), data) == key:
                return p.child_by_field_name('value')
        return None

    def eval_str(file: str, n, depth: int = 0):
        """Evaluates a label expression to a string when the code makes it a fixed string; None when it depends on data."""
        n = _unwrap(n)
        if n is None or depth > 8:
            return None
        t = n.type
        data = parse(file)[1]
        if t == 'string':
            return string_value(n, data)
        if t == 'template_string':
            out = []
            pos = n.start_byte + 1
            for c in n.named_children:
                if c.type != 'template_substitution':
                    continue
                out.append(_cook(data[pos:c.start_byte].decode('utf8', 'replace')))
                v = eval_str(file, _first(c), depth + 1)
                if v is None:
                    return None
                out.append(v)
                pos = c.end_byte
            out.append(_cook(data[pos:n.end_byte - 1].decode('utf8', 'replace')))
            return ''.join(out)
        if t == 'jsx_expression':
            return eval_str(file, _first(n), depth + 1)
        if t == 'identifier':
            r = lookup(file, text(n, data))
            return eval_str(r[1], r[0], depth + 1) if r else None
        if t == 'member_expression':
            r = eval_node(file, n.child_by_field_name('object'), depth + 1)
            if not r:
                return None
            v = prop(r[0], text(n.child_by_field_name('property'), data), parse(r[1])[1])
            return eval_str(r[1], v, depth + 1) if v is not None else None
        if t == 'binary_expression' and text(n.child_by_field_name('operator'), data) == '+':
            a = eval_str(file, n.child_by_field_name('left'), depth + 1)
            b = eval_str(file, n.child_by_field_name('right'), depth + 1)
            return a + b if a is not None and b is not None else None
        return None

    def eval_node(file: str, n, depth: int = 0):
        n = _unwrap(n)
        if n is None or depth > 8:
            return None
        if n.type == 'object':
            return n, file
        data = parse(file)[1]
        if n.type == 'identifier':
            r = lookup(file, text(n, data))
            return eval_node(r[1], r[0], depth + 1) if r else None
        if n.type == 'member_expression':
            r = eval_node(file, n.child_by_field_name('object'), depth + 1)
            v = r and prop(r[0], text(n.child_by_field_name('property'), data), parse(r[1])[1])
            return eval_node(r[1], v, depth + 1) if v is not None and v else None
        return None

    # ---------- fields in one file ----------
    field_cache: dict[str, list] = {}

    def fields_of(file: str) -> list:
        r = field_cache.get(file)
        if r is not None:
            return r
        root, data, tsx = parse(file)
        rel = os.path.relpath(file, repo)
        out: list[dict] = []
        caps = ts.QueryCursor(QUERIES[tsx][1]).captures(root).get('n', [])
        for n in sorted(caps, key=lambda x: (x.start_byte, -x.end_byte)):
            at = f'{rel}:{n.start_point.row + 1}'
            if n.type == 'object':
                # field configs in data files: { label: 'Job title', placeholder: '…', required: true }
                keys = [text(p.child_by_field_name('key'), data) for p in n.named_children if p.type == 'pair']
                if 'label' in keys and any(k in CONFIG_KEYS for k in keys):
                    label = eval_str(file, prop(n, 'label', data))
                    placeholder = eval_str(file, prop(n, 'placeholder', data))
                    req = prop(n, 'required', data)
                    if req is None:
                        req = prop(n, 'isRequired', data)
                    if label:
                        out.append({'label': label, 'placeholder': placeholder,
                                    'required': True if req is not None and req.type == 'true' else None,
                                    'kind': 'config', 'from': at})
                continue
            name = n.child_by_field_name('name')
            if name is None:
                continue
            tag = text(name, data).split('.')[-1]
            if not FIELD_TAGS.match(tag):
                continue
            attrs: dict[str, str] = {}
            required = False
            for a in n.named_children:
                if a.type != 'jsx_attribute':
                    continue
                parts = _named(a)
                aname = text(parts[0], data)
                init = parts[1] if len(parts) > 1 else None
                if aname in ('isRequired', 'required'):
                    required = init is None or 'true' in text(init, data)
                if aname in LABEL_PROPS and init is not None:
                    v = eval_str(file, init)
                    if v and v.strip():
                        attrs[aname] = v.strip()
            # a hidden <input type=file> under a FileUpload has no label of its own — skip unnamed native inputs
            label = attrs.get('label') or attrs.get('aria-label')
            if label or attrs.get('placeholder'):
                out.append({'label': label, 'placeholder': attrs.get('placeholder'),
                            'required': True if required else None, 'kind': tag, 'from': at})
        field_cache[file] = out
        return out

    # ---------- routes ----------
    app_dir = os.path.join(src, 'app')
    routes: list[tuple[str, str]] = []

    def walk(d: str):
        with os.scandir(d) as it:
            for e in it:
                if e.is_dir(follow_symlinks=False):
                    walk(e.path)
                elif e.name in ('page.tsx', 'page.ts'):
                    parts = os.path.relpath(d, app_dir).split(os.sep)
                    route = '/' + '/'.join(s for s in parts if not re.match(r'^\(.*\)$', s))
                    if route.startswith('/apps') and not SKIP_ROUTES.search(route):
                        routes.append((route, e.path))

    walk(os.path.join(app_dir, 'apps'))
    routes.sort(key=lambda r: _route_key(r[0]))

    prefetch(f for _, f in routes)
    pages: dict[str, dict] = {}
    for route, file in routes:
        # every file the page pulls in, except the UI library
        seen: dict[str, None] = {}
        queue = deque([file])
        while queue:
            f = queue.popleft()
            if f in seen or LIB_DIRS.search(f):
                continue
            seen[f] = None
            for g in imports_of(f)[1]:
                if g not in seen:
                    queue.append(g)
        fields = []
        keys = set()
        for f in seen:
            for fl in fields_of(f):
                key = f"{(fl['label'] or '').lower()}|{(fl['placeholder'] or '').lower()}"
                if key in keys:
                    continue
                keys.add(key)
                fields.append({k: v for k, v in fl.items() if v is not None})
        pages[route] = {'fields': fields} if fields else {}

    pool.shutdown(wait=False, cancel_futures=True)
    home_rel = os.path.relpath(repo, os.path.expanduser('~'))
    doc = {
        '_generated': f'by qa_bot/sync_rules.py from ~/{home_rel} — do not edit; put your own rules in rules/next.yml',
        'routes': [r for r, _ in routes],
        'pages': pages,
    }
    out_text = ("# GENERATED from the frontend-new code on every run (qa-bot-sync). Don't edit — rules/next.yml wins over this.\n"
                + '\n'.join(_dump(doc)) + '\n')
    out_path = OUT
    old = out_path.read_text('utf8') if out_path.exists() else ''
    changed = old != out_text
    if changed:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(out_text, 'utf8')
    n_fields = sum(len(p.get('fields', [])) for p in pages.values())
    if print_:
        for r, p in pages.items():
            print(f"{r}: {len(p.get('fields', []))} field(s)")
    return {'ok': True, 'routes': len(routes), 'fields': n_fields, 'changed': changed, 'file': str(out_path)}


def main() -> None:
    r = sync_next_rules(print_='--print' in sys.argv[1:])
    if r['ok']:
        print(f"rules/next.auto.yml: {r['routes']} pages, {r['fields']} fields from the code"
              f"{' (updated)' if r['changed'] else ' (no change)'}")
    else:
        print(r['why'])


if __name__ == '__main__':
    main()
