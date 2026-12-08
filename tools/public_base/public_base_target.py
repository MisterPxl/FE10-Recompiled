"""Keeps the helpers of our decompdecomp project on the functions the public base still lacks.

Our decompdecomp project (fe10-rfee01, revision 0) is the workshop of the helpers; the code base is the public
project (docs/public-base.md). Most functions still open in the workshop have an exact source in the base
already. This script lists them in the workshop's set-aside file, config/RFEE01/set_aside.json, so that helpers
are only offered the game functions the base has no exact source for.

    python tools/public_base/public_base_target.py            what would change; writes nothing
    python tools/public_base/public_base_target.py --apply    writes the file (the old one is copied to .local/backups) and
                                                  asks the running decompdecomp server to apply it

It reads the last pass of the chain in the working tree (survey, symbols, units), the workshop's database
without writing to it, and public-base/revision.json to pass from one revision to the other. The entries it
wrote before are recognised by the first words of their reason and replaced, so it can be run again after an
update of the base; an entry it drops gives the function back to the helpers.

Needs the Python of decompdecomp for --apply.
"""

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
import sqlite3
import time
from typing import Any

from public_retarget_revision import Revision

ROOT: Path = Path(__file__).resolve().parents[2]
SERIES: Path = ROOT / 'public-base'
MARK: str = 'Public base: '
FUNCTION_LINE: re.Pattern[str] = re.compile(
    r'^(\S+) = (\.\w+):0x([0-9A-F]{8}); // type:function size:0x([0-9A-F]+)')
GAME_TEXT: re.Pattern[str] = re.compile(r'^GAME_TEXT = \(0x([0-9A-Fa-f]{8}), 0x([0-9A-Fa-f]{8})\)', re.M)


@dataclass
class Base:
    """What the last pass of the chain says, at the addresses of revision 1."""
    names: dict[int, str]       # address -> function
    exact: dict[str, str]       # function -> the source that gives it exactly
    libraries: list[tuple[int, int, str]]  # code of a library object linked from its source
    game: range                 # the game's own code, as the base's tools bound it
    commit: str

    @classmethod
    def read(cls, tree: Path) -> 'Base':
        names: dict[int, str] = {}
        for line in (tree / 'config/RFEE01/symbols.base.txt').read_text(encoding='utf-8').splitlines():
            found: re.Match[str] | None = FUNCTION_LINE.match(line)
            if found:
                names[int(found.group(3), 16)] = found.group(1)
        exact: dict[str, str] = {}
        for record in json.loads((tree / 'build/tmp/buildtree/survey.json').read_text(encoding='utf-8')):
            if '/equiv/' in record['file']:  # sources kept as equivalent, not exact: the chain does not count them
                continue
            for function, status in record.get('funcs', {}).items():
                if status == 'OK':
                    exact.setdefault(function, record['file'])
        units: list[dict[str, Any]] = json.loads(
            (tree / 'config/RFEE01/units.json').read_text(encoding='utf-8'))['units']
        libraries: list[tuple[int, int, str]] = []
        for unit in units:
            if unit['kind'] == 'lib' and '.text' in unit.get('ranges', {}):
                start, end = (int(bound, 16) for bound in unit['ranges']['.text'])
                libraries.append((start, end, unit['name']))
        bounds: re.Match[str] | None = GAME_TEXT.search(
            (tree / 'tools/build/dolmodel.py').read_text(encoding='utf-8'))
        if not names or not exact or not units or bounds is None:
            raise SystemExit(f'{tree} has no finished pass of the chain to read')
        commit: str = json.loads((SERIES / 'upstream.json').read_text(encoding='utf-8'))['commit'][:8]
        return cls(names, exact, libraries, range(int(bounds.group(1), 16), int(bounds.group(2), 16)), commit)

    def reason(self, address: int) -> str | None:
        """Why a function at this address is not for the helpers; None when the base lacks it."""
        name: str | None = self.names.get(address)
        if name is None:
            return f'{MARK}outside the game code the base lacks (no function of that address in its tables)'
        if address in self.game:
            source: str | None = self.exact.get(name)
            return None if source is None else f'{MARK}exact there as {name} ({source}, commit {self.commit})'
        library: str | None = next((unit for start, end, unit in self.libraries if start <= address < end), None)
        if library is not None:
            return f'{MARK}linked from source there as {name} ({library}, commit {self.commit})'
        return f'{MARK}outside the game code the base lacks ({name}, start-up or library code)'


def workshop_functions(database: Path, slug: str) -> list[sqlite3.Row]:
    connection: sqlite3.Connection = sqlite3.connect(f'file:{database.resolve().as_posix()}?mode=ro', uri=True)
    connection.row_factory = sqlite3.Row
    try:
        project: sqlite3.Row | None = connection.execute('SELECT id FROM projects WHERE slug=?', (slug,)).fetchone()
        if project is None:
            raise SystemExit(f'no project {slug} in {database}')
        return connection.execute('SELECT name, status, vram, size FROM functions WHERE project_id=?',
                                  (project['id'],)).fetchall()
    finally:
        connection.close()


def apply(home: Path, slug: str) -> dict[str, Any]:
    """Has the running server measure the project again, which applies the file (its /api/scope)."""
    from decompnet.app.cli import _call, _state  # decompdecomp's own client, from its environment

    server: dict[str, Any] | None = _state(home / '.decomp/server.json')
    if not server:
        raise SystemExit('the decompdecomp server is not running: start tools/decomp/decompdecomp.ps1, then run again')
    job_id: str = _call(server, '/api/scope', {'slug': slug, 'scope': 'game'}, timeout=60)['job']
    while True:
        job: dict[str, Any] = _call(server, '/api/job?id=' + job_id, timeout=60)
        if job.get('state') != 'running':
            return job
        time.sleep(3)


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--tree', type=Path, default=ROOT / '.local/retarget/rd-rev1',
                        help='working tree of revision 1, its chain done')
    parser.add_argument('--workshop', type=Path, default=ROOT / '.local/reconstruction',
                        help='folder of our decompdecomp project')
    parser.add_argument('--home', type=Path, default=ROOT / '.local/decompdecomp', help='home of decompdecomp')
    parser.add_argument('--slug', default='fe10-rfee01')
    parser.add_argument('--apply', action='store_true', help='write the file and have the server apply it')
    args: argparse.Namespace = parser.parse_args()

    base: Base = Base.read(args.tree.resolve())
    to_revision_1: Revision = Revision.load().inverse()
    path: Path = args.workshop / 'config/RFEE01/set_aside.json'
    written: bytes = path.read_bytes()
    listed: dict[str, str] = json.loads(written.decode('utf-8'))
    ours_before: dict[str, str] = {name: why for name, why in listed.items() if why.startswith(MARK)}
    others: dict[str, str] = {name: why for name, why in listed.items() if not why.startswith(MARK)}

    ours: dict[str, str] = {}
    kept: list[sqlite3.Row] = []
    kinds: Counter[str] = Counter()
    for function in workshop_functions(args.home / '.decomp/decomp.db', args.slug):
        # what helpers are offered now, and what an earlier run of this script took from them
        if function['status'] != 'open' and function['name'] not in ours_before:
            continue
        if function['name'] in others or function['vram'] is None:
            continue
        address: int | None = to_revision_1(function['vram'])
        why: str | None = base.reason(address) if address is not None else \
            f'{MARK}outside the game code the base lacks (no address in revision 1)'
        if why is None:
            kept.append(function)
        else:
            ours[function['name']] = why
            kinds[why[len(MARK):].split(' as ')[0].split(' (')[0]] += 1

    print(f'base at {base.commit}: {len(kept)} functions stay with the helpers, '
          f'{sum(function["size"] for function in kept)} bytes')
    for kind, count in kinds.most_common():
        print(f'  set aside, {kind}: {count}')
    print(f'entries of this script: {len(ours_before)} before, {len(ours)} now; '
          f'{len(set(ours_before) - set(ours))} given back, {len(set(ours) - set(ours_before))} added; '
          f'{len(others)} entries of other origins untouched')
    if not args.apply:
        print('nothing written (--apply to write and apply)')
        return
    if ours != ours_before:
        backup: Path = ROOT / '.local/backups' / f'set_aside.before-target-{time.strftime("%Y%m%d-%H%M%S")}.json'
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, backup)
        path.write_text(json.dumps(others | ours, indent=1, ensure_ascii=False) + '\n', encoding='utf-8',
                        newline='\r\n' if b'\r\n' in written else '\n')  # the line endings the file had
        print(f'{path} written; the file as it was is {backup}')
    job: dict[str, Any] = apply(args.home, args.slug)
    print(f'server: {job.get("state")}', job.get('error') or '')
    after: Counter[str] = Counter(function['status']
                                  for function in workshop_functions(args.home / '.decomp/decomp.db', args.slug))
    print('functions by status now:', dict(after))


if __name__ == '__main__':
    main()
