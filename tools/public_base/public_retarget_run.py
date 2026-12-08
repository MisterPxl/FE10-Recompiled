"""Runs steps of the public FE10 decompilation's build chain (its docs/BUILD.md) in one of our working trees.

    python tools/public_base/public_retarget_run.py all            revision 1, the tree we work in: every step below
    python tools/public_base/public_retarget_run.py all --revision 0 the same for the tree moved to revision 0
    python tools/public_base/public_retarget_run.py stage          make the tree (replaces an existing one)
    python tools/public_base/public_retarget_run.py build          gen_config, configure, ninja, compare main.dol
    python tools/public_base/public_retarget_run.py catalog survey analyze
    python tools/public_base/public_retarget_run.py try units build

Steps run in the order given and stop at the first failure. Everything is written under the tree,
.local/retarget/rd-rev1 or rd-rev0.

`try` writes the selection of units to link. Where public-base/overrides.json asks for it, a unit is then put
back on the line it had in the published selection; nothing else is edited by hand.
"""

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import time
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from public_retarget_revision import AUTO_NAME, Revision  # noqa: E402

ROOT: Path = Path(__file__).resolve().parents[2]
SERIES: Path = ROOT / 'public-base'
TOOLCHAINS: Path = ROOT / '.tools/decomp-toolchains'
WINDOWS: bool = os.name == 'nt'
PREVIOUS_SELECTION: str = 'build/tmp/link_select.published.txt'
SURVEY: str = 'build/tmp/buildtree/survey.json'


@dataclass
class Context:
    work: Path
    reference: Path
    jobs: int
    dol: Path | None
    revision: int
    commit: str | None


def environment(shim: Path | None) -> dict[str, str]:
    values: dict[str, str] = dict(os.environ)
    values.pop('PYTHONPATH', None)
    if WINDOWS:
        values['PYTHONUTF8'] = '1'
        if shim is not None:
            values['PYTHONPATH'] = str(shim)
    return values


def tool(context: Context, label: str, *arguments: str) -> None:
    """One of the public project's generation tools. On Windows it needs the shim (paths and newlines as on
    Linux, worker pools); elsewhere it runs as its documentation says, isolated from the environment."""
    command: list[str] = [sys.executable, *arguments] if WINDOWS else [sys.executable, '-I', *arguments]
    launch(context, label, command, environment(context.work / 'tools/winshim'))


def launch(context: Context, label: str, command: list[str], values: dict[str, str]) -> None:
    started: float = time.monotonic()
    code: int = subprocess.run(command, cwd=context.work, env=values).returncode
    print(f'[{label}] exit {code} in {time.monotonic() - started:.0f} s', flush=True)
    if code:
        raise SystemExit(f'{label} failed')


def stage(context: Context) -> None:
    command: list[str] = [sys.executable, str(ROOT / 'tools/public_base/public_retarget.py'), '--reference',
                          str(context.reference), '--work', str(context.work), '--force', '--revision',
                          str(context.revision)]
    if context.dol is not None:
        command += ['--dol', str(context.dol)]
    if context.commit is not None:
        command += ['--commit', context.commit]
    values: dict[str, str] = environment(None)
    if subprocess.run(command, cwd=ROOT, env=values).returncode:
        raise SystemExit('stage failed')
    # what `try` falls back on, and what the overrides restore: the published selection, at our addresses
    target: Path = context.work / PREVIOUS_SELECTION
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(context.work / 'config/RFEE01/link_select.txt', target)


def catalog(context: Context) -> None:
    (context.work / 'docs/signatures').mkdir(parents=True, exist_ok=True)
    tool(context, 'catalog', 'tools/protos.py', '--catalog', 'docs/signatures/CATALOG.tsv')


def survey(context: Context) -> None:
    tool(context, 'survey', 'tools/build/survey.py', '-j', str(context.jobs))
    superseded: list[str] = superseded_files(context.work / SURVEY, overlay_files(context))
    if superseded:
        raise SystemExit('the public project now has an exact source for functions of our files; theirs wins, '
                         'drop ours from public-base/overlay:\n' + '\n'.join(superseded))


def overlay_files(context: Context) -> set[str]:
    """Our files as the survey names them: the paths of public-base/overlay, moved like the tree for revision 0."""
    overlay: Path = SERIES / 'overlay'
    names: set[str] = {path.relative_to(overlay).as_posix() for path in overlay.rglob('*') if path.is_file()}
    if context.revision == 1:
        return names
    revision: Revision = Revision.load()

    def moved(found: re.Match[str]) -> str:
        return revision.rename(found.group(0)) or found.group(0)
    # as public_retarget.py renames files: the name of the file moves, its folder does not
    return {str(PurePosixPath(name).with_name(AUTO_NAME.sub(moved, PurePosixPath(name).name))) for name in names}


def superseded_files(survey_path: Path, ours: set[str]) -> list[str]:
    """Our files with a function that a file of the public project also gives exactly. `stage` only sees a
    file of the same name; the public project may publish the function under another name or suffix.
    A source under equiv/ does not count: the build never links it, even when one of its functions is exact."""
    records: list[dict[str, Any]] = json.loads(survey_path.read_text(encoding='utf-8'))
    exact: dict[str, list[str]] = {}
    for record in records:
        if '/equiv/' in record['file']:
            continue
        for function, status in record.get('funcs', {}).items():
            if status == 'OK':
                exact.setdefault(function, []).append(record['file'])
    found: list[str] = []
    for record in records:
        if record['file'] not in ours:
            continue
        for function, status in record.get('funcs', {}).items():
            theirs: list[str] = [name for name in exact.get(function, []) if name not in ours]
            if status == 'OK' and theirs:
                found.append(f"{record['file']}: {function} is exact in {', '.join(theirs)}")
    return found


def analyze(context: Context) -> None:
    tool(context, 'tu_analyze', 'tools/build/tu_analyze.py')


def try_units(context: Context) -> None:
    tool(context, 'try_units', 'tools/build/try_units.py', '-j', str(context.jobs), '--asm', '--write-select',
         '--prev', PREVIOUS_SELECTION)
    keep_previous_selection(context)


def unit_here(context: Context, unit: str) -> str:
    """A unit of overrides.json, written at the addresses of the public project, at those of this tree."""
    if context.revision == 1:
        return unit
    revision: Revision = Revision.load()
    bounds: list[int | None] = [revision(int(bound, 16)) for bound in unit.split('-')]
    if None in bounds:
        raise SystemExit(f'unit {unit} of overrides.json has no address in revision 0')
    return '-'.join(f'{bound:08X}' for bound in bounds)


def keep_previous_selection(context: Context) -> None:
    wanted: list[dict[str, str]] = json.loads(
        (SERIES / 'overrides.json').read_text(encoding='utf-8')).get('keep_previous_selection', [])
    path: Path = context.work / 'config/RFEE01/link_select.txt'
    lines: list[str] = path.read_text(encoding='utf-8').split('\n')
    published: list[str] = (context.work / PREVIOUS_SELECTION).read_text(encoding='utf-8').split('\n')
    for entry in wanted:
        unit: str = f"game {unit_here(context, entry['unit'])}"
        before: str | None = next((line for line in published if (line + ' ').startswith(unit + ' ')), None)
        places: list[int] = [index for index, line in enumerate(lines) if (line + ' ').startswith(unit + ' ')]
        if before is None or len(places) != 1:
            # the units are cut differently now: the override has nothing to hold on to, and may be obsolete
            print(f'override not applied, unit {unit[5:]} is not in both selections', flush=True)
            continue
        if lines[places[0]] != before:
            lines[places[0]] = before
            print(f"unit {unit[5:]} put back on its published line: {entry['why']}", flush=True)
    path.write_text('\n'.join(lines), encoding='utf-8', newline='\n')


def units(context: Context) -> None:
    tool(context, 'gen_units', 'tools/build/gen_units.py', '-j', str(context.jobs))


def libs(context: Context) -> None:
    tool(context, 'check_lib', 'tools/lib/check_lib.py', '--all', '-j', str(context.jobs))


def build(context: Context) -> None:
    tool(context, 'gen_config', 'tools/build/gen_config.py')
    # configure.py and ninja are dtk-template's own and know every platform: no shim
    configure: list[str] = [sys.executable, 'configure.py']
    ninja: str = 'ninja'
    if WINDOWS:
        configure += ['--dtk', str(TOOLCHAINS / 'dtk/dtk.exe'), '--binutils', str(TOOLCHAINS / 'gc-wii-binutils'),
                      '--compilers', str(TOOLCHAINS / 'mwcc'), '--objdiff',
                      str(TOOLCHAINS / 'objdiff-cli/objdiff-cli.exe'), '--sjiswrap',
                      str(TOOLCHAINS / 'sjiswrap/sjiswrap.exe')]
        ninja = str(Path(sys.executable).with_name('ninja.exe'))
    launch(context, 'configure', configure, environment(None))
    # after a failed build the main.dol on disk is the one of an earlier build: launch() stops before it is read
    launch(context, 'ninja', [ninja], environment(None))
    built: str = hashlib.sha1((context.work / 'build/RFEE01/main.dol').read_bytes()).hexdigest()
    original: str = hashlib.sha1((context.work / 'orig/RFEE01/sys/main.dol').read_bytes()).hexdigest()
    print(f'main.dol built {built}, original {original}: {"identical" if built == original else "DIFFERENT"}',
          flush=True)
    if built != original:
        raise SystemExit('main.dol differs')


STEPS: dict[str, Callable[[Context], None]] = {
    'stage': stage, 'catalog': catalog, 'survey': survey, 'analyze': analyze, 'try': try_units, 'units': units,
    'build': build, 'libs': libs}
# `build` first: the chain reads the disassembly dtk writes during a build with nothing linked from source
ALL: tuple[str, ...] = ('stage', 'build', 'catalog', 'survey', 'analyze', 'try', 'units', 'build')


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('steps', nargs='+', choices=[*STEPS, 'all'])
    parser.add_argument('--revision', type=int, choices=(0, 1), default=1,
                        help='revision of RFEE01 (default: 1, the one the public project targets)')
    parser.add_argument('--work', type=Path, help='the tree (default: .local/retarget/rd-rev<revision>)')
    parser.add_argument('--reference', type=Path, default=ROOT / '.local/references/Cenzo239__radiant-dawn-decomp')
    parser.add_argument('--dol', type=Path, help='main.dol of that revision (default: where we keep ours)')
    parser.add_argument('--commit', help='commit of the public project to stage instead of the pinned one')
    parser.add_argument('--jobs', type=int, default=14)
    args: argparse.Namespace = parser.parse_args()
    work: Path = args.work or ROOT / f'.local/retarget/rd-rev{args.revision}'
    context: Context = Context(work.resolve(), args.reference.resolve(), args.jobs,
                               args.dol.resolve() if args.dol else None, args.revision, args.commit)
    names: list[str] = [name for step in args.steps for name in (ALL if step == 'all' else (step,))]
    for name in names:
        STEPS[name](context)


if __name__ == '__main__':
    main()
