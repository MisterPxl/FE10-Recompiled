"""Prepare decomp-permuter directories for chosen open functions of the decompdecomp workshop.

For each function, OUT/<function>/ receives what decomp-permuter needs (base.c, target.o, compile.sh,
settings.toml), built from the unit's source as it is now in the workshop (.local/reconstruction/src/auto)
and the unit's original object. Nothing in the workshop is written.

base.c is made so that the compiler sees exactly the unit's text up to the function, and pycparser only
what it can parse:

- the unit's text before the function goes in a `#pragma _permuter b64literal` line: the permuter writes it
  back verbatim into every candidate, with its includes, pragmas left open, C++ zones and inline functions;
- the declarations pycparser needs (typedefs, structs, prototypes) come from that text preprocessed by the
  unit's own compiler (-EP), function bodies cut, minus every declaration pycparser rejects. They sit in a
  `latedefine` block, which the permuter drops from the candidates;
- then the function itself, which the permuter rewrites. In a C++ zone, an `extern "C"` on it is moved to a
  prototype in the verbatim part, so the rewritten definition keeps its unmangled name.

target.o is the unit's whole original object. settings.toml has objdump go through
tools/decomp/permuter_objdump.py, which keeps the function only and makes branch targets and float constants
comparable between that object and a candidate.

The base score is checked as the permuter computes it (same parse, same normalisation, same scorer).
0 means the permuter sees no difference left.

Run it with the permuter's own Python (it imports the permuter):

    .tools\\decomp-toolchains\\decomp-permuter\\venv\\Scripts\\python.exe tools\\decomp\\permuter_prepare.py \\
        --triage .local\\diagnostics\\triage-missing-20261201\\triage.json --category registers_order stack
"""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/decomp'))
PERMUTER = ROOT / '.tools/decomp-toolchains/decomp-permuter'
sys.path.insert(0, str(PERMUTER))

import pragma_sweep as ps  # noqa: E402  (units_of_build, extent, skip, closing)
from perm_pycparser.plyparser import ParseError  # noqa: E402
from perm_pycparser.c_parser import CParser  # noqa: E402

R = ps.R
T = ps.T
# objdump of the function only, branch targets and float constants made comparable (tools/decomp/permuter_objdump.py)
OBJDUMP_CMD = f"{Path(sys.executable).as_posix()} {(ROOT / 'tools/decomp/permuter_objdump.py').as_posix()}"


def posix(p: Path) -> str:
    return p.resolve().as_posix()


def cplusplus_at(prefix: str) -> bool:
    """Whether `#pragma cplusplus` leaves C++ on at the end of prefix (units are compiled -lang=c)."""
    state = [False]
    for m in re.finditer(r'(?m)^\s*#pragma\s+cplusplus\s+(on|off|reset)\b', prefix):
        if m.group(1) == 'reset':
            if len(state) > 1:
                state.pop()
            else:
                state = [False]
        else:
            state.append(m.group(1) == 'on')
    return state[-1]


def open_braces(prefix: str) -> int:
    """Braces still open at the end of prefix: an `extern "C" {` block that closes after the function."""
    depth, i = 0, 0
    while i < len(prefix):
        j = ps.skip(prefix, i)
        if j != i:
            i = j
            continue
        depth += {'{': 1, '}': -1}.get(prefix[i], 0)
        i += 1
    return max(depth, 0)


def top_level_items(text: str) -> list[str]:
    """Split preprocessed C into top-level declarations; function definitions become prototypes."""
    items, start, i, depth = [], 0, 0, 0
    n = len(text)
    while i < n:
        j = ps.skip(text, i)
        if j != i:
            i = j
            continue
        c = text[i]
        if c == '#' and depth == 0 and text[start:i].strip() == '':
            e = text.find('\n', i)
            e = n if e < 0 else e
            start = i = e
            continue
        if c == '{' and depth == 0:
            head = text[start:i].rstrip()
            if head.endswith(')') or re.search(r'\)\s*(const)?$', head):
                e = ps.closing(text, i, '{', '}')
                if e < 0:
                    break
                items.append(head + ';')
                start = i = e + 1
                continue
            depth += 1
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
        elif c == ';' and depth == 0:
            item = text[start:i + 1].strip()
            if item and item != ';':
                items.append(item)
            start = i + 1
        i += 1
    return items


def parse_error(source: str) -> tuple[int, str] | None:
    """(line, message) of pycparser's first error in source, line 0 if unknown; None if it parses."""
    try:
        CParser().parse(source, '<source>')
        return None
    except ParseError as e:
        m = re.match(r'[^:]*:(\d+)(?::\d+)?: (.*)', str(e))
        return (int(m.group(1)), m.group(2)) if m else (0, str(e))
    except Exception as e:  # noqa: BLE001  (pycparser raises plain exceptions on some redeclarations)
        return 0, f'{type(e).__name__}: {e}'


def cplusplus_tags(text: str) -> list[str]:
    """`typedef struct X X;` for the C++ tags that no typedef already names (in C++, struct X {...} names a
    type; in C it does not), so that pycparser knows them. Placed first; the struct's own body may be dropped
    later (methods), leaving an incomplete type, which is enough to parse a function that uses it."""
    tags = dict.fromkeys(m.group(2) for m in re.finditer(r'\b(struct|class|union)\s+([A-Za-z_]\w*)\s*[:{;]', text))
    typedefs = set(re.findall(r'\btypedef\b[^;]*?\b([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*;', text))
    return [f'typedef struct {t} {t};' for t in tags if t not in typedefs]


def parsable_declarations(items: list[str], function: str) -> tuple[list[str], str | None]:
    """Drop the declarations pycparser rejects, until they and the function parse together."""
    items = [re.sub(r'\s+', ' ', it.replace('extern "C"', 'extern')) for it in items]
    items = [re.sub(r'\bclass\b', 'struct', it) for it in items]
    keep = list(range(len(items)))
    for _ in range(len(items) + 1):
        err = parse_error('\n'.join(items[k] for k in keep) + '\n' + function)
        if err is None:
            return [items[k] for k in keep], None
        line, msg = err
        if 1 <= line <= len(keep):
            del keep[line - 1]
            continue
        where = f'line {line - len(keep)} of the function' if line > len(keep) else 'position unknown'
        text = function.split('\n')[line - len(keep) - 1].strip()[:80] if line > len(keep) else ''
        return [], f'{where}: {msg}' + (f' in `{text}`' if text else '')
    return [], 'declarations never parse'


def build_objects(unit: str, ver: str, flags: list[str], d: Path) -> None:
    shutil.copyfile(R / 'build/RFEE01/obj/auto' / f'{unit}.o', d / 'target.o')
    mwcc = posix(T / 'mwcc' / ver / 'mwcceppc.exe')
    args = ' '.join(f"'{f}'" for f in flags)
    (d / 'compile.sh').write_text(
        '#!/bin/bash\n'
        '# decomp-permuter calls: compile.sh <in.c> -o <out.o>\n'
        f"cd '{posix(R)}' || exit 1\n"
        f"exec '{mwcc}' {args} -i src/auto -c \"$1\" -o \"$3\"\n", encoding='utf-8', newline='\n')


def check_base(d: Path, name: str) -> tuple[int | None, str | None]:
    """Base score as the permuter computes it, or an error."""
    from src import ast_util
    from src.compiler import Compiler
    from src.scorer import Scorer
    try:
        ast = ast_util.parse_c((d / 'base.c').read_text(encoding='utf-8'))
        fn, _ = ast_util.extract_fn(ast, name)
        ast_util.normalize_ast(fn, ast)
        source = ast_util.to_c(ast)
    except Exception as e:  # noqa: BLE001
        return None, f'permuter parse: {e}'[:300]
    o = Compiler(str(d / 'compile.sh'), show_errors=False, debug_mode=False).compile(source)
    if o is None:
        (d / 'base_failed.c').write_text(source, encoding='utf-8', newline='\n')
        return None, 'base does not compile after the permuter round trip (base_failed.c)'
    scorer = Scorer(str(d / 'target.o'), stack_differences=False, algorithm='difflib', debug_mode=False,
                    ign_branch_targets=False, objdump_command=f'{OBJDUMP_CMD} {name}')
    if not scorer.target_seq:
        Path(o).unlink(missing_ok=True)
        return None, 'function not found in target.o'
    score, _ = scorer.score(o)
    Path(o).unlink(missing_ok=True)
    return score, None


def prepare(out: Path, rec: dict, units: dict) -> dict:
    name, unit = rec['name'], rec['unit'].rsplit('/', 1)[-1]
    info = {'name': name, 'unit': unit, 'category': rec.get('category'), 'insns': rec.get('insns'),
            'objdiff_percent': rec.get('percent')}
    if unit not in units:
        return {**info, 'status': 'unit not in build.ninja'}
    ver, flags = units[unit]
    info['compiler'] = ver
    src = (R / 'src/auto' / f'{unit}.c').read_text(encoding='utf-8')
    span = ps.extent(src, name)
    if not span:
        return {**info, 'status': 'function not found in the unit'}
    a, b = span
    prefix, function = src[:a], src[a:b]
    cpp = cplusplus_at(prefix)
    info['cplusplus'] = cpp
    if 'extern "C"' in function.split('{', 1)[0]:
        head = function.split('{', 1)[0].rstrip()
        prefix += '\n' + head + ';\n'
        function = function.replace('extern "C"', '', 1).lstrip()
    d = out / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    pre = d / 'prefix.c'
    pre.write_text(prefix, encoding='utf-8', newline='\n')
    p = subprocess.run([str(T / 'mwcc' / ver / 'mwcceppc.exe'), *flags, '-i', 'src/auto', '-EP', str(pre)],
                       cwd=R, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
    if p.returncode:
        return {**info, 'status': 'prefix does not preprocess', 'detail': (p.stdout + p.stderr)[-300:]}
    items = top_level_items(p.stdout)
    if cpp:
        items = cplusplus_tags(p.stdout) + items
    decls, err = parsable_declarations(items, function)
    info['declarations'] = len(decls)
    if err:
        return {**info, 'status': 'not parsable by pycparser', 'detail': err}
    blob = base64.b64encode(prefix.encode('utf-8')).decode('ascii')
    closing = open_braces(prefix)
    tail = ('\n#pragma _permuter b64literal ' + base64.b64encode(b'}\n' * closing).decode('ascii') + '\n'
            if closing else '')
    (d / 'base.c').write_text(
        f'#pragma _permuter b64literal {blob}\n'
        '#pragma _permuter latedefine start\n' + '\n'.join(decls) + '\n'
        '#pragma _permuter latedefine end\n\n' + function + '\n' + tail, encoding='utf-8', newline='\n')
    pre.unlink()
    build_objects(unit, ver, flags, d)
    (d / 'settings.toml').write_text(
        f'func_name = "{name}"\ncompiler_type = "mwcc"\n'
        f'objdump_command = "{OBJDUMP_CMD} {name}"\n',
        encoding='utf-8', newline='\n')
    score, err = check_base(d, name)
    if err:
        return {**info, 'status': err}
    info['base_score'] = score
    info['status'] = 'already 0' if score == 0 else 'ready'
    (d / 'meta.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--triage', type=Path, required=True, help='triage.json of tools/decomp/triage_missing.py')
    parser.add_argument('--category', nargs='*', default=[])
    parser.add_argument('--functions', nargs='*', default=[])
    parser.add_argument('--out', type=Path)
    parser.add_argument('--jobs', type=int, default=6)
    args = parser.parse_args()
    if not shutil.which('bash'):
        raise SystemExit('bash is needed on PATH (Git for Windows provides one)')
    recs = [r for r in json.loads(args.triage.read_text(encoding='utf-8'))
            if r['category'] in args.category or r['name'] in args.functions]
    if not recs:
        raise SystemExit('no function chosen')
    out = (args.out or ROOT / '.local/permuter' / datetime.now().strftime('%Y%m%d-%H%M')).resolve()
    out.mkdir(parents=True, exist_ok=True)
    units = ps.units_of_build()
    with ThreadPoolExecutor(args.jobs) as ex:
        results = list(ex.map(lambda r: prepare(out, r, units), recs))
    results.sort(key=lambda r: (r['status'] != 'ready', r.get('base_score') or 0))
    (out / 'prepared.json').write_text(json.dumps(results, indent=1), encoding='utf-8')
    counts = {}
    for r in results:
        counts[r['status']] = counts.get(r['status'], 0) + 1
        print(f"{r['name']:<13} {r['unit']:<15} {r.get('insns') or '':>4} insns  "
              f"{r.get('objdiff_percent') or '':>5} %  base {r.get('base_score', '-'):>5}  {r['status']}"
              + (f"  [{r['detail']}]" if r.get('detail') else ''))
    print(counts)
    print('Written:', out / 'prepared.json')


if __name__ == "__main__":
    if not sys.flags.utf8_mode:  # sources hold non-ASCII text; Windows would write them in cp1252
        import subprocess as _sp
        raise SystemExit(_sp.call([sys.executable, "-X", "utf8", *sys.argv]))
    main()
