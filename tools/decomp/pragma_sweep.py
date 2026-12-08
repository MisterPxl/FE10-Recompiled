"""Out-of-tree sweep of #pragma variants around chosen functions of the decompdecomp workshop.

For each unit holding a chosen function, the unit's source as it is now in the workshop
(.local/reconstruction/src/auto) is copied to OUT; each chosen function is wrapped in
`#pragma push` / <variant> / `#pragma pop`, the copy is compiled with the unit's own compiler and flags
(build.ninja), and objdiff compares it with the unit's original object. Nothing in the workshop is written.
Also reported, for each variant: the other functions of the unit whose match changes (a pragma can still
reach past its pop, as on 29/11/2026, when four functions were refused for breaking matched neighbours).

Method of the sweep of 29/11/2026, narrowed to chosen functions.

    python tools/decomp/pragma_sweep.py --triage .local/diagnostics/triage-missing-20261201/triage.json --recipe lmw_stmw
    python tools/decomp/pragma_sweep.py --functions fn_801C92F8 fn_800756D4
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / '.local/reconstruction'
T = ROOT / '.tools/decomp-toolchains'
VARIANTS = {
    'lmw': ['use_lmw_stmw on'],
    'go_off_lmw': ['global_optimizer off', 'use_lmw_stmw on'],
    'go_off': ['global_optimizer off'],
    'lmw_sched_off': ['use_lmw_stmw on', 'scheduling off'],
    'lmw_peep_off': ['use_lmw_stmw on', 'peephole off'],
    'lmw_O3': ['use_lmw_stmw on', 'optimization_level 3'],
    'lmw_O2': ['use_lmw_stmw on', 'optimization_level 2'],
    'lmw_size': ['use_lmw_stmw on', 'optimize_for_size on'],
    'sched_off': ['scheduling off'],
    'peep_off': ['peephole off'],
    'sched_peep_off': ['scheduling off', 'peephole off'],
    'O3': ['optimization_level 3'],
    'O2': ['optimization_level 2'],
    'O1': ['optimization_level 1'],
    'O0': ['optimization_level 0'],
    'size': ['optimize_for_size on'],
    'prop_off': ['opt_propagation off'],
    'cse_off': ['opt_common_subs off'],
    'sr_off': ['opt_strength_reduction off'],
    'li_off': ['opt_loop_invariants off'],
    'life_off': ['opt_lifetimes off'],
    'da_off': ['opt_dead_assignments off'],
    'unroll_off': ['opt_unroll_loops off'],
    'fpc_off': ['fp_contract off'],
    'noinline': ['dont_inline on'],
}


def units_of_build() -> dict[str, tuple[str, list[str]]]:
    text = (R / 'build.ninja').read_text(encoding='utf-8').replace('$\n', '')
    found = {}
    for m in re.finditer(r'^build build.RFEE01.src.auto.(\w+)\.o: mwcc (\S+).*\n((?:  .*\n)+)', text, re.M):
        v = dict(re.findall(r'^  (\w+) = (.*)$', m.group(3), re.M))
        found[m.group(1)] = (v['mw_version'].replace('\\', '/'), re.sub(r' +', ' ', v['cflags']).split())
    return found


def skip(s, i):
    """Index after a comment or a string literal starting at i, or i."""
    if s.startswith('//', i):
        j = s.find('\n', i)
        return len(s) if j < 0 else j
    if s.startswith('/*', i):
        j = s.find('*/', i + 2)
        return len(s) if j < 0 else j + 2
    if s[i] in '"\'':
        q, j = s[i], i + 1
        while j < len(s) and s[j] != q:
            j += 2 if s[j] == '\\' else 1
        return j + 1
    return i


def closing(s, i, o, c):
    d = 0
    while i < len(s):
        j = skip(s, i)
        if j != i:
            i = j
            continue
        if s[i] == o:
            d += 1
        elif s[i] == c:
            d -= 1
            if d == 0:
                return i
        i += 1
    return -1


def extent(s, name):
    """(start, end) of the function's definition in the source, or None."""
    for m in re.finditer(r'(?m)^[A-Za-z_][^\n;{}#]*?\b' + re.escape(name) + r'\s*\(', s):
        e = closing(s, m.end() - 1, '(', ')')
        if e < 0:
            continue
        k = e + 1
        while k < len(s) and s[k].isspace():
            k += 1
        if k < len(s) and s[k] == '{':
            b = closing(s, k, '{', '}')
            if b > 0:
                return m.start(), b + 1
    return None


def build(out, unit, ver, flags, label, src):
    d = out / label
    d.mkdir(parents=True, exist_ok=True)
    (d / f'{unit}.c').write_text(src, encoding='utf-8', newline='\n')
    o = d / f'{unit}.o'
    if o.exists():
        o.unlink()
    p = subprocess.run([str(T / 'mwcc' / ver / 'mwcceppc.exe'), *flags, '-i', 'src/auto', '-c', str(d / f'{unit}.c'),
                        '-o', str(o)], cwd=R, capture_output=True, text=True, timeout=600)
    if p.returncode or not o.exists():
        return None, (p.stdout + p.stderr)[-300:]
    j = d / f'{unit}.json'
    subprocess.run([str(T / 'objdiff-cli/objdiff-cli.exe'), 'diff', '-1', f'build/RFEE01/obj/auto/{unit}.o', '-2', str(o),
                    '-o', str(j), '--format', 'json'], cwd=R, capture_output=True, timeout=600)
    scores = {s['name']: s.get('match_percent', 0.0)
              for s in json.loads(j.read_text(encoding='utf-8'))['left']['symbols'] if s.get('kind') == 'SYMBOL_FUNCTION'}
    j.unlink()
    o.unlink()
    (d / f'{unit}.c').unlink()
    return scores, None


def sweep(out, unit, ver, flags, names):
    src = (R / 'src/auto' / f'{unit}.c').read_text(encoding='utf-8')
    base, err = build(out, unit, ver, flags, 'base', src)
    if base is None:
        return unit, {'error': 'base: ' + err}
    spans = {f: extent(src, f) for f in names}
    res = {'functions': {f: {'base': base.get(f)} for f in names},
           'unlocated': [f for f, x in spans.items() if not x], 'errors': {}, 'collateral': {}}
    spans = {f: x for f, x in spans.items() if x}
    for label, prags in VARIANTS.items():
        text = src
        pre = '#pragma push\n' + ''.join(f'#pragma {p}\n' for p in prags)
        for f, (a, b) in sorted(spans.items(), key=lambda kv: -kv[1][0]):
            text = text[:a] + pre + text[a:b] + '\n#pragma pop\n' + text[b:]
        scores, err = build(out, unit, ver, flags, label, text)
        if scores is None:
            res['errors'][label] = err
            continue
        for f in spans:
            res['functions'][f][label] = scores.get(f)
        res['collateral'][label] = {g: [p, scores.get(g)] for g, p in base.items()
                                    if g not in spans and scores.get(g) != p}
    return unit, res


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--functions', nargs='*', default=[])
    parser.add_argument('--triage', type=Path, help='triage.json of tools/decomp/triage_missing.py')
    parser.add_argument('--recipe', help='take the triage functions with this recipe')
    parser.add_argument('--category', help='take the triage functions of this category')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    wanted = {}  # function -> unit file name
    if args.triage:
        for r in json.loads(args.triage.read_text(encoding='utf-8')):
            if (args.recipe and args.recipe in r['recipes']) or (args.category and r['category'] == args.category) \
                    or r['name'] in args.functions:
                wanted[r['name']] = r['unit'].rsplit('/', 1)[-1]
    if not wanted:
        raise SystemExit('no function chosen')
    units = units_of_build()
    out = args.out or ROOT / '.local/diagnostics' / ('pragma-sweep-' + datetime.now().strftime('%Y%m%d-%H%M'))
    out = out.resolve()  # the compiler runs from the workshop's folder
    out.mkdir(parents=True, exist_ok=True)
    by_unit = {}
    for f, u in wanted.items():
        by_unit.setdefault(u, []).append(f)
    missing = [u for u in by_unit if u not in units]
    if missing:
        raise SystemExit(f'units not in build.ninja: {missing}')
    with ThreadPoolExecutor(6) as ex:
        results = dict(ex.map(lambda u: sweep(out, u, *units[u], by_unit[u]), by_unit))
    (out / 'result.json').write_text(json.dumps(results, indent=1), encoding='utf-8')
    for unit, res in results.items():
        if 'error' in res:
            print(unit, res['error'])
            continue
        for f, scores in res['functions'].items():
            best = max(((v, k) for k, v in scores.items() if k != 'base' and v is not None), default=(None, None))
            hurt = {k: len(v) for k, v in res['collateral'].items() if k == best[1] and v}
            print(f'{f} ({unit}): base {scores["base"]} best {best[0]} with {best[1]}'
                  f'{" collateral " + str(hurt) if hurt else ""}')
        if res['unlocated'] or res['errors']:
            print(unit, 'unlocated', res['unlocated'], 'errors', list(res['errors']))
    print('Written:', out / 'result.json')


if __name__ == '__main__':
    main()
