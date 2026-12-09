"""Try the units of the public base with a modern compiler for a PC target, without linking anything.

The same question as native_compile_trial.py, asked of the public base instead of the old workshop: what does a
current clang say about the reconstructed sources as they stand? The units and their flags are those of the
tree's compile_commands.json, written by its build: each unit keeps its own language, defines and include
paths, and only the target changes. Units are type-checked (-fsyntax-only) by default. With --emit-objects,
Clang also generates objects. Diagnostics are kept, attributed to their function and sorted by porting theme.
In native sources mode, the port can select C++ for specific mixed-language CodeWarrior extracts.

Functions are told apart by where their unit lives (game code under src/tu/game, libraries under lib/) and by
whether their body is a CodeWarrior `asm` block.

The tree is read where it is (by default the revision 1 working tree, .local/retarget/rd-rev1) and is not
modified; `stage` recreates it. Nothing is written outside --out. The check stops before link and execution.
"""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _paths  # noqa: E402,F401
from native_compile_trial import (  # noqa: E402
    RULES, Diagnostic, Function, Run, UnitResult, classify, enclosing_function, find_functions, language_regions,
    load_rules, parse_diagnostics, print_summary, region_at, summarise, write_tables)
from native_port_overlay import MEMORY_RANGES, NATIVE_CPP_SOURCES, create_overlay  # noqa: E402
from native_audio_sdk_overlay import AUDIO_SDK_UNITS  # noqa: E402
from native_nw4r_overlay import is_nw4r_unit, nw4r_include_flags  # noqa: E402
from native_nw4r_sap_approximation import SAP_FLAGS_FROM, SAP_SOURCE  # noqa: E402

ROOT: Path = Path(__file__).resolve().parents[2]
TREE: Path = ROOT / '.local/retarget/rd-rev1'
DEFAULT_TARGETS: list[str] = ['x86_64-w64-windows-gnu', 'i686-w64-windows-gnu']
ASM_BODY: re.Pattern[str] = re.compile(r'^\s*(?:static\s+)?(?:inline\s+)?asm\b', re.MULTILINE)
SOURCE_LINE: re.Pattern[str] = re.compile(r'^ \*   (src/game/\S+\.(?:c|cpp))$', re.MULTILINE)
PRELUDE: Path = Path(__file__).resolve().parent / 'native_port_prelude.h'
SECTION: re.Pattern[str] = re.compile(r'^/\* ---- (?P<name>\w+)(?: from (?P<source>\S+)|:)')
# Arguments of the PowerPC build that do not carry over: the target, the output and the compile step.
DROPPED: frozenset[str] = frozenset({'-c'})


def native_arguments(arguments: list[str], target: str) -> list[str]:
    """The unit's own flags with the PowerPC target replaced, the output dropped and the source left out."""
    # The compiler comes first and `-c <source> -o <object>` last (checked by the caller).
    kept: list[str] = [a for a in arguments[1:-4] if not a.startswith('--target=') and a not in DROPPED]
    return [f'--target={target}', *kept]


def origin(unit: str) -> str:
    return 'game' if unit.startswith(('src/tu/game/', 'src/game/')) else 'library'


@dataclass
class Job:
    source: str  # relative to the tree
    language: str  # 'c' or 'c++'
    flags: list[str]  # everything but the compiler and the source


def unit_jobs(tree: Path, entries: list[dict[str, object]], target: str) -> list[Job]:
    """One job per unit of compile_commands.json, with the unit's own flags for `target`."""
    jobs: list[Job] = []
    for entry in entries:
        arguments: list[str] = list(entry['arguments'])  # type: ignore[arg-type]
        source: str = Path(str(entry['file'])).resolve().relative_to(tree).as_posix()
        if arguments[-4:-2] != ['-c', str(entry['file'])] or arguments[-2] != '-o':
            raise SystemExit(f'unexpected command shape for {source}: {arguments[-4:]}')
        language: str = next(a.split('=', 1)[1] for a in arguments if a.startswith('--language='))
        jobs.append(Job(source, language, native_arguments(arguments, target)))
    return jobs


def source_job(source: str, flags: list[str], language: str | None = None) -> Job:
    language = language or ('c++' if source.endswith('.cpp') else 'c')
    common: list[str] = [f for f in flags if not f.startswith(('--language=', '--std='))]
    standard: str = '--std=c++98' if language == 'c++' else '--std=c99'
    return Job(source, language, [*common, f'--language={language}', standard])


def source_jobs(tree: Path, entries: list[dict[str, object]], target: str, all_sources: bool = False) -> list[Job]:
    """One job per per-function source file named in the header of a generated game unit, with the flags of the
    first unit that names it and the language of its own extension. These are the files that keep the
    `#if TARGET_PC` branches, which gen_tu.py strips from the units."""
    jobs: dict[str, Job] = {}
    game_units = [job for job in unit_jobs(tree, entries, target) if origin(job.source) == 'game']
    for job in game_units:
        header: str = (tree / job.source).read_text(encoding='utf-8', errors='replace').split('*/', 1)[0]
        for source in SOURCE_LINE.findall(header):
            if source in jobs:
                continue
            jobs[source] = source_job(source, job.flags)
    if all_sources:
        # The survey also covers sources that the final DOL leaves out of its generated units.
        survey = json.loads((tree / 'build/tmp/buildtree/survey.json').read_text(encoding='utf-8'))
        for record in survey:
            source = record['file']
            if source not in jobs and '/equiv/' not in source:
                jobs[source] = source_job(source, game_units[0].flags)
    return [jobs[source] for source in sorted(jobs)]


def unit_regions(text: str, language: str) -> tuple[list[int], list[str]]:
    """Language of each line, following `#pragma cplusplus` from the language the unit is compiled in."""
    if language == 'c':
        return language_regions(text)
    lines, regions = language_regions('#pragma cplusplus on\n' + text)
    return [max(line - 1, 0) for line in lines], regions


def game_sections(text: str) -> list[Function]:
    """The functions of a generated game unit, one per `/* ---- fn_X ...` section, up to the next section.

    gen_tu.py writes a section per function: its exact source (`from <file>`), or the original instructions as an
    `asm` block when it does not match yet, followed or not by a C version kept under FE10_NONMATCHING."""
    lines: list[str] = text.splitlines()
    starts: list[tuple[int, re.Match[str]]] = [(i + 1, m) for i, line in enumerate(lines)
                                               if (m := SECTION.match(line)) is not None]
    functions: list[Function] = []
    for index, (first, marker) in enumerate(starts):
        last: int = starts[index + 1][0] - 1 if index + 1 < len(starts) else len(lines)
        body: str = '\n'.join(lines[first - 1:last])
        if marker['source']:
            status = 'game'
        elif 'FE10_NONMATCHING' in body:
            status = 'game-asm-with-c'
        else:
            status = 'game-asm-without-c'
        functions.append(Function(marker['name'], first, last, status=status))
    return functions


def compile_unit(tree: Path, clang: str, rules: list, extra: list[str], job: Job,
                 patched: dict[str, Path] | None = None, objects: Path | None = None) -> UnitResult:
    source: str = job.source
    language: str = job.language
    flags = ['-fsyntax-only']
    output = None
    if objects is not None:
        output = objects / (source + '.obj')
        output.parent.mkdir(parents=True, exist_ok=True)
        flags = ['-c', '-o', str(output)]
        if patched and source in ('src/game/rJ_800799AC/fn_80077F98.cpp',
                                  'src/game/rI_801DD7D4/fn_80226BF0.cpp'):
            flags.append('-ffunction-sections')
    command: list[str] = [clang, *job.flags, *extra, *flags, '-ferror-limit=0', '-fno-caret-diagnostics',
                          '-fno-color-diagnostics', source]
    process: subprocess.CompletedProcess[str] = subprocess.run(
        command, cwd=tree, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if output is not None and process.returncode == 0 and not output.is_file():
        raise RuntimeError(f'Clang reported success without producing {output}')
    source_path = patched.get(source, tree / source) if patched else tree / source
    text: str = source_path.read_text(encoding='utf-8', errors='replace')
    lines: list[str] = text.splitlines()
    region_lines, regions = unit_regions(text, language)
    if source.startswith('src/tu/game/'):
        functions = game_sections(text)
    elif origin(source) == 'game':
        functions = find_functions(text)
        for function in functions:
            function.status = 'game'
    else:
        functions = find_functions(text)
        for function in functions:
            body: str = '\n'.join(lines[function.first_line - 1:function.last_line])
            function.status = 'library-asm' if ASM_BODY.search(body) else 'library'
    for function in functions:
        function.region = region_at(region_lines, regions, function.first_line)
    first_lines: list[int] = [function.first_line for function in functions]
    diagnostics: list[Diagnostic] = parse_diagnostics(process.stderr)
    for diagnostic in diagnostics:
        if diagnostic.path == source:
            diagnostic.function = enclosing_function(functions, first_lines, diagnostic.line)
            diagnostic.region = region_at(region_lines, regions, diagnostic.line)
            if diagnostic.line <= len(lines):
                diagnostic.source = lines[diagnostic.line - 1]
        diagnostic.theme = classify(diagnostic, rules, language)
    return UnitResult(source, functions, diagnostics, process.returncode)


def by_origin(run: Run, languages: dict[str, str]) -> dict[str, dict[str, int]]:
    groups: dict[str, dict[str, int]] = {}
    for unit in run.units:
        group: dict[str, int] = groups.setdefault(origin(unit.unit), Counter())  # type: ignore[arg-type]
        language = languages[unit.unit]
        group['units'] += 1
        group[f'units_{language}'] += 1
        group['units_without_error'] += not unit.errors()
        group[f'units_{language}_without_error'] += not unit.errors()
        group['errors'] += len(unit.errors())
        group['warnings'] += len(unit.warnings())
        group['functions'] += len(unit.functions)
        group['functions_with_errors'] += len(unit.functions_with_errors())
    return {key: dict(value) for key, value in sorted(groups.items())}


def themes_by_origin(run: Run) -> dict[str, dict[str, int]]:
    counts: dict[str, Counter[str]] = {}
    for unit in run.units:
        for d in unit.errors():
            counts.setdefault(d.theme, Counter())[origin(unit.unit)] += 1
    return {theme: dict(value) for theme, value in sorted(counts.items())}


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--clang', type=Path, required=True, help='clang executable')
    parser.add_argument('--out', type=Path, required=True, help='output directory')
    parser.add_argument('--tree', type=Path, default=TREE, help='public base tree with its compile_commands.json')
    parser.add_argument('--target', action='append', default=[],
                        help=f'target triple (repeatable, default: {" ".join(DEFAULT_TARGETS)})')
    parser.add_argument('--mode', choices=['units', 'sources'], default='units',
                        help='units: the generated units as the DOL build compiles them; sources: the per-function '
                             'game files they are made from, with TARGET_PC=1 and the port prelude')
    parser.add_argument('--define', action='append', default=['FE10_NONMATCHING'], metavar='NAME',
                        help='added preprocessor definition (repeatable; default FE10_NONMATCHING, which the '
                             'public base reserves for the port: C versions instead of asm blocks)')
    parser.add_argument('--no-target-pc', action='store_true',
                        help='sources mode without TARGET_PC: the files as the DOL build reads them, to measure the PC work '
                             'not yet done by the author')
    parser.add_argument('--all-sources', action='store_true',
                        help='also check primary game sources from the survey that are outside the final DOL units')
    parser.add_argument('--native-port', action='store_true',
                        help='apply the native-only source overlay for the Windows port')
    parser.add_argument('--emit-objects', action='store_true', help='compile to objects under --out/objects')
    parser.add_argument('--prelude', type=Path, default=PRELUDE,
                        help='header forced into every file in sources mode (our guess at the port macros)')
    parser.add_argument('--rules', type=Path, default=RULES, help='theme rules (JSON)')
    parser.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    arguments: argparse.Namespace = parser.parse_args()
    if arguments.all_sources and arguments.mode != 'sources':
        parser.error('--all-sources requires --mode sources')
    if arguments.native_port and (arguments.mode != 'sources' or arguments.no_target_pc):
        parser.error('--native-port requires --mode sources with TARGET_PC enabled')

    tree: Path = arguments.tree.resolve()
    out: Path = arguments.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands_path: Path = tree / 'compile_commands.json'
    entries: list[dict[str, object]] = json.loads(commands_path.read_text(encoding='utf-8'))
    rules = load_rules(arguments.rules)
    clang: str = str(arguments.clang.resolve())
    version: str = subprocess.run([clang, '--version'], check=True, capture_output=True,
                                  text=True).stdout.splitlines()[0]
    tree_commit: str = subprocess.run(['git', '-C', str(tree), 'rev-parse', 'HEAD'], capture_output=True,
                                      text=True).stdout.strip()

    runs: list[Run] = []
    extra: list[str] = [f'-D{name}' for name in arguments.define]
    patched: dict[str, Path] = {}
    if arguments.mode == 'sources':
        extra += ['-include', str(arguments.prelude.resolve())]
        if not arguments.no_target_pc:
            extra += ['-DTARGET_PC=1']
    if arguments.native_port:
        overlay, patched = create_overlay(tree, out, clang=Path(clang), workers=arguments.jobs)
        extra += ['-ivfsoverlay', str(overlay), '-include', str(MEMORY_RANGES),
                  '-I', str(MEMORY_RANGES.parent), '-DFE10_NATIVE_POINTER_SLOTS']
    collected: list[dict[str, object]] = []
    for target in arguments.target or DEFAULT_TARGETS:
        jobs: list[Job] = (source_jobs(tree, entries, target, arguments.all_sources)
                           if arguments.mode == 'sources' else unit_jobs(tree, entries, target))
        cpp_sources = []
        if arguments.native_port and arguments.mode == 'sources':
            # The original audio SDK (native_audio_sdk_overlay.py) is compiled with its own unit flags.
            library = {job.source: job for job in unit_jobs(tree, entries, target)}
            missing = [unit for unit in AUDIO_SDK_UNITS if unit not in library]
            if missing:
                raise SystemExit(f'audio SDK units missing from compile_commands.json: {missing}')
            jobs += [library[unit] for unit in AUDIO_SDK_UNITS]
            # nw4r::snd and nw4r::ut (native_nw4r_overlay.py), with the Bluetooth headers CodeWarrior finds
            # by its recursive search.
            nw4r_flags = nw4r_include_flags(tree)
            jobs += [Job(job.source, job.language, [*job.flags, *nw4r_flags])
                     for source, job in sorted(library.items()) if is_nw4r_unit(source)]
            # FE10's SoundArchivePlayer has no unit: the ogws source, an approximation, with a sibling's flags.
            sibling = library[SAP_FLAGS_FROM]
            jobs.append(source_job(SAP_SOURCE, [*sibling.flags, *nw4r_flags], 'c++'))
        if arguments.native_port:
            cpp_sources = [job.source for job in jobs if job.source in NATIVE_CPP_SOURCES]
            jobs = [source_job(job.source, job.flags, 'c++') if job.source in NATIVE_CPP_SOURCES else job
                    for job in jobs]
        objects = out / 'objects' / target if arguments.emit_objects else None
        if objects is not None:
            objects.mkdir(parents=True)
        run: Run = Run(arguments.mode, target, [clang, f'--target={target}', '<flags of each unit>', *extra,
                                                '-c' if objects else '-fsyntax-only'])
        with ThreadPoolExecutor(max_workers=arguments.jobs) as pool:
            run.units = list(pool.map(lambda job: compile_unit(tree, clang, rules, extra, job, patched, objects), jobs))
        runs.append(run)
        details: dict[str, object] = {
            'by_origin': by_origin(run, {job.source: job.language for job in jobs}),
            'error_themes_by_origin': themes_by_origin(run),
            'native_cpp_sources': cpp_sources,
        }
        if objects is not None:
            details['objects_emitted'] = sum(unit.exit_code == 0 for unit in run.units)
        collected.append(details)

    summaries: list[dict[str, object]] = []
    for run, more in zip(runs, collected):
        summary: dict[str, object] = summarise(run)
        summary.update(more)
        summaries.append(summary)
    write_tables(runs, out)
    report: dict[str, object] = {
        'tree': str(tree), 'tree_commit': tree_commit,
        'compile_commands_sha256': hashlib.sha256(commands_path.read_bytes()).hexdigest(),
        'mode': arguments.mode, 'all_sources': arguments.all_sources, 'native_port': arguments.native_port,
        'emit_objects': arguments.emit_objects,
        'overlaid_sources': list(patched), 'extra_flags': extra,
        'prelude_sha256': (hashlib.sha256(arguments.prelude.read_bytes()).hexdigest()
                           if arguments.mode == 'sources' else None), 'clang': version, 'rules': str(arguments.rules), 'runs': summaries}
    (out / 'summary.json').write_text(json.dumps(report, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')

    print(f'tree {tree} at {tree_commit}, mode {arguments.mode}, {len(runs[0].units)} files, {version}')
    for summary in summaries:
        print_summary(summary)
        if 'objects_emitted' in summary:
            print(f"   objects emitted: {summary['objects_emitted']} / {summary['units']}")
        for name, group in summary['by_origin'].items():  # type: ignore[union-attr]
            print(f'   {name:<13} {group}')
        for theme, group in summary['error_themes_by_origin'].items():  # type: ignore[union-attr]
            print(f'   errors {theme:<26} {group}')
    print(f'\nwritten: {out}')


if __name__ == '__main__':
    main()
