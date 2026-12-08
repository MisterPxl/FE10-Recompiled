"""Lists, for each game function the base has no exact source for, the C that could stand in for it in a native build.

The reference build keeps these functions as `asm` blocks of PowerPC words (docs/public-base.md), which a PC cannot
run. A native build needs a C body for each. This script finds every candidate we already have and picks one,
without judging whether it behaves like the original: that is not checked anywhere yet.

Candidates, for each function still open in our decompdecomp workshop (fe10-rfee01, revision 0):

  public:equiv    a source the public project keeps under equiv/ as equivalent but not exact
  public:source   any other non-exact source in the public tree (the survey of the last chain pass says DIFF/SKIP)
  public:wip      a draft under wip/, one per round of the project's helpers, often several
  workshop:best   the best attempt of our workshop's helpers (its `best_source`, a body without its declarations,
                  and its score: 0 is exact, lower is closer)

The public tree is the working tree of revision 1, at the pinned commit: the files are read there, nothing is
fetched. A function is also listed when the base or our overlay already has an exact source for it
(`exact_in_base`, `exact_in_overlay`): such a function is not a gap and is set aside.

    python tools/decomp/fallback_sources.py                  writes .local/diagnostics/fallback-sources-<date>/
    python tools/decomp/fallback_sources.py --prefer workshop our workshop's attempt first, then the public ones

Output, all under --out: `candidates.json` (every candidate of every function), `summary.tsv` (one row per function),
`summary.json` (counts) and `chosen/` (a copy of the chosen source of each function). Nothing is written in the
repository, the trees or the workshop: the database is opened read-only.

Run with decompdecomp's Python.
"""

import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
import sqlite3
import sys
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _paths  # noqa: E402,F401
from public_base_target import Base
from public_retarget_revision import Revision

ROOT: Path = Path(__file__).resolve().parents[2]
OVERLAY: Path = ROOT / 'public-base/overlay'
SLUG: str = 'fe10-rfee01'
ORDERS: dict[str, tuple[str, ...]] = {
    'equiv': ('public:equiv', 'workshop:best', 'public:source', 'public:wip'),
    'workshop': ('workshop:best', 'public:equiv', 'public:source', 'public:wip'),
}
SOURCE_SUFFIXES: frozenset[str] = frozenset({'.c', '.cpp', '.cp'})
ROUND: re.Pattern[str] = re.compile(r'r(\d+)')


def function_files(tree: Path) -> dict[str, list[Path]]:
    """Revision 1 name -> every file of src/game named after it that sits under equiv/ or wip/."""
    found: dict[str, list[Path]] = {}
    for path in (tree / 'src/game').rglob('*'):
        if path.suffix not in SOURCE_SUFFIXES or not ({'equiv', 'wip'} & set(path.parts)):
            continue
        name: re.Match[str] | None = re.match(r'(fn_[0-9A-Fa-f]{8})', path.stem)
        if name:
            found.setdefault(name.group(1), []).append(path)
    return found


def survey_files(tree: Path) -> dict[str, list[tuple[str, str]]]:
    """Revision 1 name -> (file, status) of every source the last chain pass compared, exact or not."""
    found: dict[str, list[tuple[str, str]]] = {}
    for record in json.loads((tree / 'build/tmp/buildtree/survey.json').read_text(encoding='utf-8')):
        for function, status in record.get('funcs', {}).items():
            found.setdefault(function, []).append((record['file'], status))
    return found


def overlay_names() -> set[str]:
    return {path.stem for path in OVERLAY.rglob('fn_*.c')}


def rank(path: str) -> tuple[int, str]:
    """Later rounds of the project's helpers first; the file name breaks ties."""
    found: re.Match[str] | None = ROUND.search(path)
    return (-(int(found.group(1)) if found else 0), path)


def candidates_of(name_1: str, row: sqlite3.Row, tree: Path, files: dict[str, list[Path]],
                  survey: dict[str, list[tuple[str, str]]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for file, status in survey.get(name_1, []):
        if status == 'OK':
            continue
        origin: str = 'public:equiv' if '/equiv/' in file else 'public:source'
        seen.add(file)
        out.append(dict(origin=origin, path=file, status=status, score=None,
                        lines=len((tree / file).read_text(encoding='utf-8', errors='replace').splitlines())))
    for path in files.get(name_1, []):
        file: str = path.relative_to(tree).as_posix()
        if file in seen:
            continue
        origin = 'public:equiv' if 'equiv' in path.parts else 'public:wip'
        out.append(dict(origin=origin, path=file, status=None, score=None,
                        lines=len(path.read_text(encoding='utf-8', errors='replace').splitlines())))
    if row['best_source']:
        out.append(dict(origin='workshop:best', path=None, status=None, score=row['best_score'],
                        lines=len(row['best_source'].splitlines())))
    out.sort(key=lambda c: (c['origin'], rank(c['path'] or '')))
    return out


def choose(candidates: list[dict[str, Any]], order: tuple[str, ...]) -> dict[str, Any] | None:
    for origin in order:
        for candidate in candidates:
            if candidate['origin'] == origin:
                return candidate
    return None


def text_of(candidate: dict[str, Any], row: sqlite3.Row, tree: Path) -> str:
    if candidate['origin'] == 'workshop:best':
        return (f"/* {row['name']}: best attempt of our workshop (revision 0 name), score {row['best_score']}, "
                f"not exact. A body only: its declarations are in the unit {row['unit']}. */\n"
                + row['best_source'] + '\n')
    return (tree / candidate['path']).read_text(encoding='utf-8', errors='replace')


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev1',
                        help='working tree of revision 1, its chain done')
    parser.add_argument('--database', type=Path, default=ROOT / '.local/decompdecomp/.decomp/decomp.db')
    parser.add_argument('--slug', default=SLUG)
    parser.add_argument('--prefer', choices=sorted(ORDERS), default='equiv',
                        help='which candidate wins: the public equiv/ source (default) or our workshop attempt')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--no-copy', action='store_true', help='do not copy the chosen sources')
    args: argparse.Namespace = parser.parse_args()

    tree: Path = args.tree.resolve()
    base: Base = Base.read(tree)
    to_revision_1: Revision = Revision.load().inverse()
    files: dict[str, list[Path]] = function_files(tree)
    survey: dict[str, list[tuple[str, str]]] = survey_files(tree)
    overlay: set[str] = overlay_names()
    order: tuple[str, ...] = ORDERS[args.prefer]

    connection: sqlite3.Connection = sqlite3.connect(f'file:{args.database.resolve().as_posix()}?mode=ro', uri=True)
    connection.row_factory = sqlite3.Row
    rows: list[sqlite3.Row] = connection.execute(
        "SELECT f.name, f.size, f.unit, f.vram, f.best_score, f.best_source, f.attempts "
        "FROM functions f JOIN projects p ON p.id=f.project_id WHERE p.slug=? AND f.status='open' ORDER BY f.size",
        (args.slug,)).fetchall()
    connection.close()

    out: Path = args.out or ROOT / '.local/diagnostics' / ('fallback-sources-' + datetime.now().strftime('%Y%m%d-%H%M'))
    (out / 'chosen').mkdir(parents=True, exist_ok=True)

    records: list[dict[str, Any]] = []
    workshop_names_1: set[str] = set()
    for row in rows:
        address: int | None = to_revision_1(row['vram']) if row['vram'] is not None else None
        name_1: str | None = base.names.get(address) if address is not None else None
        if name_1:
            workshop_names_1.add(name_1)
        candidates: list[dict[str, Any]] = candidates_of(name_1 or '', row, tree, files, survey)
        exact_in_base: str | None = base.exact.get(name_1 or '')
        chosen: dict[str, Any] | None = choose(candidates, order)
        record: dict[str, Any] = dict(
            name=row['name'], name_rev1=name_1, size=row['size'], unit=row['unit'], attempts=row['attempts'],
            exact_in_base=exact_in_base, exact_in_overlay=(name_1 in overlay) if name_1 else False,
            candidates=candidates, chosen=chosen['origin'] if chosen else None,
            chosen_path=chosen['path'] if chosen else None, chosen_score=chosen['score'] if chosen else None,
            alternatives=len(candidates) - 1 if chosen else 0)
        if chosen and not args.no_copy:
            suffix: str = Path(chosen['path']).suffix if chosen['path'] else '.c'
            (out / 'chosen' / f"{name_1 or row['name']}{suffix}").write_text(
                text_of(chosen, row, tree), encoding='utf-8')
        records.append(record)
    (out / 'candidates.json').write_text(json.dumps(records, indent=1), encoding='utf-8')

    with (out / 'summary.tsv').open('w', encoding='utf-8') as table:
        table.write('name\tname_rev1\tsize\tunit\tchosen\tchosen_path\tscore\tcandidates\texact_elsewhere\n')
        for r in records:
            table.write('\t'.join(str(x) for x in (
                r['name'], r['name_rev1'], r['size'], r['unit'], r['chosen'] or '-', r['chosen_path'] or '',
                '' if r['chosen_score'] is None else r['chosen_score'], len(r['candidates']),
                'base' if r['exact_in_base'] else 'overlay' if r['exact_in_overlay'] else '')) + '\n')

    # the base's own count, from the last pass of the chain, for comparison with the workshop's open functions
    base_missing: set[str] = {name for address, name in base.names.items()
                              if address in base.game and name not in base.exact and name not in overlay}
    by_origin: Counter[str] = Counter(r['chosen'] or 'none' for r in records)
    size_by_origin: Counter[str] = Counter()
    for r in records:
        size_by_origin[r['chosen'] or 'none'] += r['size']
    summary: dict[str, Any] = dict(
        functions=len(records), bytes=sum(r['size'] for r in records), prefer=args.prefer,
        commit=base.commit, by_chosen=dict(by_origin), bytes_by_chosen=dict(size_by_origin),
        with_two_or_more=sum(len(r['candidates']) >= 2 for r in records),
        exact_in_base=[r['name'] for r in records if r['exact_in_base']],
        exact_in_overlay=[r['name'] for r in records if r['exact_in_overlay']],
        base_missing=len(base_missing),
        base_missing_not_open_in_workshop=sorted(base_missing - workshop_names_1),
        open_in_workshop_not_missing_in_base=sorted(workshop_names_1 - base_missing))
    (out / 'summary.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')

    print(f'{len(records)} functions open in the workshop, {summary["bytes"]} bytes, order: {args.prefer}')
    for origin in (*order, 'none'):
        print(f'  {origin:15} {by_origin.get(origin, 0):4} functions {size_by_origin.get(origin, 0):8} bytes')
    print(f'  with two candidates or more: {summary["with_two_or_more"]}')
    print(f'  the base alone counts {len(base_missing)} missing; '
          f'{len(summary["base_missing_not_open_in_workshop"])} of them are not open in the workshop, '
          f'{len(summary["open_in_workshop_not_missing_in_base"])} open ones are not missing in the base')
    print(f'  exact already in the base: {len(summary["exact_in_base"])}, in our overlay: '
          f'{len(summary["exact_in_overlay"])}')
    print(f'written to {out}')


if __name__ == '__main__':
    main()
