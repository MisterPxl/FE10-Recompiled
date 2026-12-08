"""Run decomp-permuter on directories prepared by tools/decomp/permuter_prepare.py, one function after another.

Each function gets a fixed time (--minutes), with --better-only and --stop-on-zero. When the time is up the
permuter's process tree is killed; what it found stays in the function's directory (output-<score>-<n>/).
After each function, the best output is recorded; a score of 0 is checked with objdiff: the candidate is
compiled again with compile.sh and compared with the original object, and only a 100 % is reported as a
match (candidate.c then holds the function to submit to the workshop by /api/try, with the pragmas left open
above it). Nothing is submitted, and nothing in the workshop is written.

Runs only on CPU: no model, no token. Can be stopped at any time (Ctrl+C) and started again; functions with
a recorded result are skipped unless --again.

    .tools\\decomp-toolchains\\decomp-permuter\\venv\\Scripts\\python.exe tools\\decomp\\run_permuter_batch.py \\
        .local\\permuter\\<batch> --minutes 30 -j 14
"""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
MAIN = ROOT / 'tools/decomp/permuter_main.py'
OBJDIFF = ROOT / '.tools/decomp-toolchains/objdiff-cli/objdiff-cli.exe'


def kill_tree(pid: int) -> None:
    if os.name == 'nt':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)], capture_output=True)
    else:
        os.killpg(pid, 9)


def outputs(d: Path) -> list[tuple[int, Path]]:
    found = []
    for o in d.glob('output-*'):
        m = re.fullmatch(r'output-(\d+)-\d+', o.name)
        if m and (o / 'source.c').exists():
            found.append((int(m.group(1)), o))
    return sorted(found)


def objdiff_percent(d: Path, name: str, source: Path) -> float | None:
    """Match percent of the function compiled from source, as objdiff gives it."""
    d, source = d.resolve(), source.resolve()  # compile.sh runs from the workshop's folder
    with tempfile.TemporaryDirectory() as tmp:
        o, j = Path(tmp) / 'cand.o', Path(tmp) / 'diff.json'
        p = subprocess.run(['bash', str(d / 'compile.sh'), str(source), '-o', str(o)], capture_output=True)
        if p.returncode or not o.exists():
            return None
        subprocess.run([str(OBJDIFF), 'diff', '-1', str(d / 'target.o'), '-2', str(o), '-o', str(j),
                        '--format', 'json'], capture_output=True)
        if not j.exists():
            return None
        for s in json.loads(j.read_text(encoding='utf-8'))['left']['symbols']:
            if s.get('name') == name:
                return s.get('match_percent', 0.0)
    return None


def function_text(source: str, name: str) -> str:
    """The candidate's definition of the function, from its source.c."""
    sys.path.insert(0, str(ROOT / 'tools/decomp'))
    import pragma_sweep as ps
    span = ps.extent(source, name)
    return source[span[0]:span[1]] + '\n' if span else source


def run_one(d: Path, minutes: float, jobs: int, log) -> dict:
    meta = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
    name = meta['name']
    start = datetime.now()
    with open(d / 'permuter.log', 'ab') as out:
        p = subprocess.Popen([PY, "-X", "utf8", str(MAIN), str(d), '-j', str(jobs), '--better-only', '--stop-on-zero', '--quiet'],
                             stdout=out, stderr=subprocess.STDOUT, cwd=ROOT,
                             start_new_session=os.name != 'nt')
        try:
            p.wait(timeout=minutes * 60)
        except subprocess.TimeoutExpired:
            kill_tree(p.pid)
            p.wait()
    found = outputs(d)
    res = {'name': name, 'unit': meta['unit'], 'base_score': meta['base_score'],
           'best_score': found[0][0] if found else meta['base_score'], 'outputs': len(found),
           'seconds': round((datetime.now() - start).total_seconds()), 'exit': p.returncode}
    if found and found[0][0] == 0:
        for _, o in (x for x in found if x[0] == 0):
            pct = objdiff_percent(d, name, o / 'source.c')
            res.setdefault('objdiff_checks', []).append([o.name, pct])
            if pct == 100.0:
                (d / 'candidate.c').write_text(function_text((o / 'source.c').read_text(encoding='utf-8'), name),
                                               encoding='utf-8', newline='\n')
                res['match'] = o.name
                break
    (d / 'result.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    line = (f"{datetime.now():%H:%M:%S} {name:<13} base {res['base_score']:>5} -> best {res['best_score']:>5}"
            f"  {res['seconds']:>5} s" + ('  MATCH (objdiff 100 %)' if 'match' in res else '')
            + (f"  0 but objdiff {res['objdiff_checks']}" if res['best_score'] == 0 and 'match' not in res else ''))
    print(line, flush=True)
    log.write(line + '\n')
    log.flush()
    return res


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('batch', type=Path, help='directory written by tools/decomp/permuter_prepare.py')
    parser.add_argument('--minutes', type=float, default=30, help='time per function')
    parser.add_argument('-j', '--jobs', type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument('--functions', nargs='*', help='only these functions')
    parser.add_argument('--again', action='store_true', help='also rerun functions with a recorded result')
    args = parser.parse_args()
    args.batch = args.batch.resolve()
    prepared = json.loads((args.batch / 'prepared.json').read_text(encoding='utf-8'))
    todo = [r['name'] for r in prepared if r['status'] == 'ready'
            and (not args.functions or r['name'] in args.functions)
            and (args.again or not (args.batch / r['name'] / 'result.json').exists())]
    print(f'{len(todo)} functions, {args.minutes} min each, -j {args.jobs}: '
          f'about {len(todo) * args.minutes / 60:.1f} h', flush=True)
    with open(args.batch / 'batch.log', 'a', encoding='utf-8') as log:
        log.write(f'--- {datetime.now():%Y-%m-%d %H:%M} {len(todo)} functions, {args.minutes} min, -j {args.jobs}\n')
        for name in todo:
            run_one(args.batch / name, args.minutes, args.jobs, log)
    results = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(args.batch.glob('*/result.json'))]
    (args.batch / 'results.json').write_text(json.dumps(results, indent=1), encoding='utf-8')
    print(f"matches: {[r['name'] for r in results if 'match' in r]}")
    print('Written:', args.batch / 'results.json')


if __name__ == '__main__':
    main()
