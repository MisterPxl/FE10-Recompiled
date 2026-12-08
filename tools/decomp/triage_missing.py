"""Sorts the functions the public base still lacks by what keeps each one from matching.

For every function still open in our decompdecomp workshop (fe10-rfee01, revision 0: the functions the public base
has no exact source for, docs/public-base.md), it reads from the running decompdecomp server, without changing
anything, the objdiff diff of the C now in the workshop's tree (/api/diff) and the helpers' notes (/api/function).
It then puts the function in one category, from the rows of that diff:

  no_c              no C for the function, in the tree or in the database
  does_not_compile  C exists but the tree gives no diff of it (does not compile, or not found in the file)
  registers_order   registers, stack slots and order aside, the instructions are the target's, and the stack frame
                    is the same: register allocation or instruction order only (the permuter's domain)
  stack             same, but at least one row differs by a stack offset: frame size or locals' layout
  references        only a reference or a loaded constant differs (objdiff's problems), the code is the target's
  few_insns         at most FEW instructions differ once registers, stack slots and order are set aside
  code_gap          more instructions differ, at 90 % or above
  far               below 90 %

It also records, with revision 1's name, whether the public base has a source of its own for the function
(an equivalent source under equiv/, kept out of the reference build), and the keywords of the helpers' notes.

    python tools/decomp/triage_missing.py            writes .local/diagnostics/triage-missing-<date>/
    python tools/decomp/triage_missing.py --limit 5  a quick check on five functions

Run with decompdecomp's Python. The database is opened read-only.
"""

import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
import sqlite3
import sys
import urllib.parse
import urllib.request

from decompnet.app.cli import _call
from decompnet.scoring import residue

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _paths  # noqa: E402,F401
from public_base_target import Base
from public_retarget_revision import Revision

ROOT = Path(__file__).resolve().parents[2]
SLUG = 'fe10-rfee01'
FEW = 6
REG = re.compile(r'^(r\d+|f\d+|cr\d|lr|ctr)$')
NUM = re.compile(r'^-?(0x[0-9a-fA-F]+|\d+)$')
TOKEN = re.compile(r'[\w.$<>+@-]+|\S')
STACK = re.compile(r'\(r1\)|\br1\b')
KEYWORDS = {  # what the helpers' notes say the gap is, as words they use (the stored notes include French ones)
    'stack': r'stack|frame|0x1[0-9a-f]0\b|pile',
    'registers': r'regist|regalloc|\br\d{2}\b',
    'order': r'\border\b|schedul|ordre',
    'pragma_options': r'pragma|optimi[sz]|flag|-O\d|peephole|inline',
    'compiler': r'compiler version|mwcc|GC/\d|codewarrior',
    'virtual_cpp': r'vtable|virtual|class|c\+\+|this->',
    'floats': r'float|double|fmadd|fmul|fctiwz|\bf\d+\b',
    'switch': r'switch|jump table|jumptable',
    'loop': r'loop|unroll|boucle',
}


def row_kind(mark, target, mine):
    """' ' same, 'r' registers only, 's' a stack offset (a slot or a slot's address, `addi r4, r1, 0xd8`, with
    registers maybe too), 'i' other operands, '<' '>' missing or extra. objdiff's own marker says only that a row
    differs; the tokens say how."""
    if mark == ' ' or target == mine:
        return ' '
    if not target or not mine:
        return '<' if target else '>'
    a, b = TOKEN.findall(target), TOKEN.findall(mine)
    if len(a) == len(b) and a[0] == b[0]:
        pairs = [(x, y) for x, y in zip(a, b) if x != y]
        if all(REG.match(x) and REG.match(y) for x, y in pairs):
            return 'r'
        if STACK.search(target) and STACK.search(mine) and \
                all((NUM.match(x) and NUM.match(y)) or (REG.match(x) and REG.match(y)) for x, y in pairs):
            return 's'
    return 'i'


def kinds_of_rows(rows):
    return Counter(k for k in (row_kind(*row) for row in rows) if k != ' ')


def recipes(rest):
    """Known recipes the residue points to."""
    target, mine = ' '.join(rest[0]), ' '.join(rest[1])
    found = []
    if re.search(r'\b[sl]mw\b', target) and '_savegpr' in mine or '_savegpr' in target and re.search(r'\bstmw\b', mine):
        found.append('lmw_stmw')
    return found


def category(diff, rows_kinds, rest, has_source):
    percent = diff.get('percent')
    if not diff.get('rows') or percent is None:
        return 'does_not_compile' if has_source else 'no_c'
    left = len(rest[0]) + len(rest[1])
    if left == 0 and not diff.get('problems'):
        return 'stack' if rows_kinds['s'] else 'registers_order'
    if left == 0:
        return 'references'
    if left <= FEW:
        return 'few_insns'
    return 'code_gap' if percent >= 90 else 'far'


def public_sources(tree: Path) -> dict[str, list[tuple[str, str]]]:
    """Revision 1 name -> (file, status) of every source the public base has for it, exact or not."""
    found: dict[str, list[tuple[str, str]]] = {}
    for record in json.loads((tree / 'build/tmp/buildtree/survey.json').read_text(encoding='utf-8')):
        for function, status in record.get('funcs', {}).items():
            found.setdefault(function, []).append((record['file'], status))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev1')
    parser.add_argument('--limit', type=int, default=0)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))
    info = json.loads((ROOT / '.local/decompdecomp/.decomp/server.json').read_text(encoding='utf-8'))
    db = sqlite3.connect((ROOT / '.local/decompdecomp/.decomp/decomp.db').as_uri() + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    functions = db.execute("SELECT f.name,f.size,f.n_insns,f.vram,f.unit,f.best_score,f.attempts,f.abandons "
                           "FROM functions f JOIN projects p ON p.id=f.project_id WHERE p.slug=? AND f.status='open' "
                           "ORDER BY f.size", (SLUG,)).fetchall()
    if args.limit:
        functions = functions[:args.limit]
    base = Base.read(args.tree.resolve())
    to_revision_1 = Revision.load().inverse()
    public = public_sources(args.tree.resolve())
    out = args.out or ROOT / '.local/diagnostics' / ('triage-missing-' + datetime.now().strftime('%Y%m%d-%H%M'))
    out.mkdir(parents=True, exist_ok=True)

    results = []
    for n, fn in enumerate(functions, 1):
        q = urllib.parse.urlencode({'slug': SLUG, 'name': fn['name']})
        try:
            diff = _call(info, '/api/diff?' + q, None, timeout=300)
        except Exception as exc:  # noqa: BLE001 - one function's failure is recorded, the others go on
            diff = {'rows': None, 'error': f'{type(exc).__name__}: {exc}'}
        detail = _call(info, '/api/function?' + q, None, timeout=120)
        rows = diff.get('rows') or []
        rows_kinds = kinds_of_rows(rows)
        # stack-offset rows are set aside like registers: decompdecomp's residue keeps a slot's address
        rest = residue([(' ' if row_kind(*r) == 's' else r[0], r[1], r[2]) for r in rows]) if rows else ([], [])
        notes = ' '.join(note['text'] for note in detail.get('notes') or [])
        address = to_revision_1(fn['vram']) if fn['vram'] is not None else None
        name_1 = base.names.get(address) if address is not None else None
        theirs = public.get(name_1 or '', [])
        record = dict(
            name=fn['name'], name_rev1=name_1, size=fn['size'], insns=fn['n_insns'], unit=fn['unit'],
            cpp=any(f.endswith(('.cpp', '.cp')) for f, _ in theirs), best_score=fn['best_score'],
            attempts=fn['attempts'], abandons=fn['abandons'], tree_source=detail.get('source_kind'),
            percent=diff.get('percent'), problems=diff.get('problems') or [], error=diff.get('error'),
            rows=dict(rows_kinds), residue_target=rest[0][:12], residue_mine=rest[1][:12],
            residue_count=len(rest[0]) + len(rest[1]), recipes=recipes(rest),
            category=category(diff, rows_kinds, rest, bool(detail.get('source'))),
            public=[dict(file=f, status=s) for f, s in theirs],
            public_equiv=any('/equiv/' in f for f, _ in theirs),
            notes_keywords=sorted(k for k, rx in KEYWORDS.items() if re.search(rx, notes, re.I)),
            notes_count=len(detail.get('notes') or []))
        results.append(record)
        print(f'{n}/{len(functions)} {fn["name"]} {record["category"]} {record["percent"]} '
              f'residue {record["residue_count"]} equiv {record["public_equiv"]}', flush=True)
        (out / 'triage.json').write_text(json.dumps(results, indent=1), encoding='utf-8')

    summary = dict(
        at=datetime.now().isoformat(timespec='seconds'), functions=len(results),
        bytes=sum(r['size'] for r in results),
        by_category={c: dict(functions=sum(1 for r in results if r['category'] == c),
                             bytes=sum(r['size'] for r in results if r['category'] == c),
                             public_equiv=sum(1 for r in results if r['category'] == c and r['public_equiv']),
                             cpp=sum(1 for r in results if r['category'] == c and r['cpp']))
                     for c in Counter(r['category'] for r in results)},
        public_equiv=sum(r['public_equiv'] for r in results),
        public_any=sum(bool(r['public']) for r in results),
        notes_keywords=Counter(k for r in results for k in r['notes_keywords']),
        recipes=Counter(k for r in results for k in r['recipes']),
        errors=[r['name'] for r in results if r['error']])
    (out / 'summary.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary, indent=1))
    print('Written:', out)


if __name__ == '__main__':
    main()
