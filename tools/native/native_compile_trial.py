"""Try the reconstructed FE10 sources with a modern compiler, without linking anything.

The question it answers: what does a current clang say about the decompiled C as it stands, for a native
target? Each unit of the reconstructed project is parsed and type-checked (-fsyntax-only) once per
language mode and per target, and every diagnostic is kept, attributed to the function it falls in and
sorted into a porting theme by the rules of native_compile_rules.json. With the decompdecomp database, each
function also gets its status there, so matched functions can be told from attempts in progress.

The sources are taken from a commit of the reconstructed project (git archive), not from its working
tree, so agents' attempts in progress are left out and the run can be repeated. Files the commit lacks
can be added from the working tree with --add; their SHA-256 is recorded.

Limits: no object code is produced and nothing runs. A unit that parses is not a unit that behaves the
same on a PC: structure layouts, byte order and inlined hardware accesses are not checked here.
Nothing is written outside --out.
"""

import argparse
from bisect import bisect_right
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from dataclasses import dataclass, field
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import tarfile

ROOT: Path = Path(__file__).resolve().parents[2]
PROJECT: Path = ROOT / '.local/reconstruction'
RULES: Path = ROOT / 'tools/native/native_compile_rules.json'
DEFAULT_TARGET: str = 'x86_64-w64-windows-gnu'
DATABASE: Path = ROOT / '.local/decompdecomp/.decomp/decomp.db'
UNCLASSIFIED: str = 'unclassified'
FILE_SCOPE: str = ''
C_REGION: str = 'c'
CPLUSPLUS_REGION: str = 'cplusplus'
HEADER: str = 'header'
UNKNOWN_STATUS: str = 'not in database'

NON_CODE: re.Pattern[str] = re.compile(
    r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.DOTALL)
PREPROCESSOR: re.Pattern[str] = re.compile(r'^[ \t]*#(?:\\\r?\n|[^\n])*', re.MULTILINE)
BLOCK_TOKEN: re.Pattern[str] = re.compile(r'[{};]')
LINKAGE_HEADER: re.Pattern[str] = re.compile(r'extern')
NAME_BEFORE_PARAMETERS: re.Pattern[str] = re.compile(r'([A-Za-z_~][\w:~]*)\s*$')
TRAILING_QUALIFIER: re.Pattern[str] = re.compile(r'\)\s*const\s*$')
# Old-style definition: `name(a, b) int a; char *b;` up to the body.
OLD_STYLE_DECLARATOR: re.Pattern[str] = re.compile(
    r'^(?P<declarator>[^;{}]*\))\s*(?:[A-Za-z_][^(){};]*;\s*)*$', re.DOTALL)
OLD_STYLE_PENDING: re.Pattern[str] = re.compile(
    r'^[^;{}=]*\)\s*(?:[A-Za-z_][^(){};]*;\s*)*[A-Za-z_][^(){};]*$', re.DOTALL)
LANGUAGE_PRAGMA: re.Pattern[str] = re.compile(
    r'^[ \t]*#[ \t]*pragma[ \t]+(?:(?P<stack>push|pop)\b|cplusplus[ \t]+(?P<state>on|off|reset)\b)', re.MULTILINE)
ALIAS: re.Pattern[str] = re.compile(
    r'^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)[ \t]+([A-Za-z_]\w*)[ \t]*$', re.MULTILINE)
DIAGNOSTIC: re.Pattern[str] = re.compile(
    r'^(?P<path>[^:\n]+):(?P<line>\d+):(?P<column>\d+): (?P<severity>warning|error|fatal error): (?P<message>.*)$')
FLAG_SUFFIX: re.Pattern[str] = re.compile(r' \[(?P<flags>-W[^\]]+)\]$')
QUOTED: re.Pattern[str] = re.compile(r"'[^']*'")
NUMBER: re.Pattern[str] = re.compile(r'\b\d+\b')


@dataclass
class Function:
    name: str
    first_line: int
    last_line: int
    region: str = C_REGION  # language the original compiler was in at the definition
    status: str = UNKNOWN_STATUS  # status in the decompdecomp database


@dataclass
class Diagnostic:
    path: str
    line: int
    severity: str  # 'warning' or 'error' (fatal errors are counted as errors)
    flag: str
    message: str
    function: str = FILE_SCOPE
    region: str = HEADER
    source: str = ''  # the line of the unit the diagnostic points at
    theme: str = UNCLASSIFIED


@dataclass
class Rule:
    """`languages` and `regions` restrict where the rule applies. `flags`, `messages` (searched in the compiler
    message) and `sources` (searched in the source line) are alternatives; a rule with none of them takes every
    diagnostic of its languages and regions."""
    theme: str
    description: str
    languages: frozenset[str]
    regions: frozenset[str]
    flags: frozenset[str]
    messages: list[re.Pattern[str]]
    sources: list[re.Pattern[str]]

    def matches(self, diagnostic: Diagnostic, language: str) -> bool:
        if self.languages and language not in self.languages:
            return False
        if self.regions and diagnostic.region not in self.regions:
            return False
        if not self.flags and not self.messages and not self.sources:
            return True
        if diagnostic.flag in self.flags:
            return True
        if any(pattern.search(diagnostic.message) for pattern in self.messages):
            return True
        return any(pattern.search(diagnostic.source) for pattern in self.sources)


@dataclass
class UnitResult:
    unit: str
    functions: list[Function]
    diagnostics: list[Diagnostic]
    exit_code: int

    def errors(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == 'error']

    def warnings(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == 'warning']

    def functions_with_errors(self) -> set[str]:
        return {d.function for d in self.errors() if d.function != FILE_SCOPE}


@dataclass
class Run:
    language: str
    target: str
    command: list[str]
    units: list[UnitResult] = field(default_factory=list)

    @property
    def label(self) -> str:
        return f'{self.language}@{self.target}'


def load_rules(path: Path) -> list[Rule]:
    """Rules are tried in file order; the first one that matches names the theme."""
    entries: list[dict[str, object]] = json.loads(path.read_text(encoding='utf-8'))
    rules: list[Rule] = []
    for entry in entries:
        rules.append(Rule(theme=str(entry['theme']), description=str(entry.get('description', '')),
                          languages=frozenset(entry.get('languages', [])),
                          regions=frozenset(entry.get('regions', [])),
                          flags=frozenset(entry.get('flags', [])),
                          messages=[re.compile(text) for text in entry.get('messages', [])],
                          sources=[re.compile(text) for text in entry.get('sources', [])]))
    return rules


def classify(diagnostic: Diagnostic, rules: list[Rule], language: str) -> str:
    for rule in rules:
        if rule.matches(diagnostic, language):
            return rule.theme
    return UNCLASSIFIED


def blank(match: re.Match[str]) -> str:
    return re.sub(r'[^\n]', ' ', match.group())


def code_only(text: str) -> str:
    """The source with comments, literals and preprocessor lines turned into spaces; offsets and line
    numbers are unchanged."""
    return PREPROCESSOR.sub(blank, NON_CODE.sub(blank, text))


def function_name(header: str) -> str | None:
    """The name a top-level block is defined under if its header is a function declarator, else None."""
    declarator: str = TRAILING_QUALIFIER.sub(')', header.rstrip())
    if not declarator.endswith(')'):
        old_style: re.Match[str] | None = OLD_STYLE_DECLARATOR.match(declarator)
        if old_style is None:
            return None
        declarator = old_style['declarator'].rstrip()
    depth: int = 0
    position: int = len(declarator) - 1
    while position >= 0:
        character: str = declarator[position]
        if character == ')':
            depth += 1
        elif character == '(':
            depth -= 1
            if depth == 0:
                break
        position -= 1
    if position < 0:
        return None
    name: re.Match[str] | None = NAME_BEFORE_PARAMETERS.search(declarator[:position])
    return name.group(1) if name else None


def find_functions(text: str) -> list[Function]:
    """Top-level function definitions of a C file, by brace matching. `extern "C" {` blocks are seen
    through. Methods defined inside a class body are not listed: they stay part of file scope."""
    code: str = code_only(text)
    line_starts: list[int] = [0] + [m.end() for m in re.finditer(r'\n', code)]

    def line_of(offset: int) -> int:
        return bisect_right(line_starts, offset)

    functions: list[Function] = []
    blocks: list[str] = []  # 'linkage', 'function' or 'other', innermost last
    depth: int = 0  # blocks that are not linkage blocks
    boundary: int = 0  # end of the previous top-level statement or block
    current: tuple[str, int] | None = None
    for token in BLOCK_TOKEN.finditer(code):
        offset: int = token.start()
        character: str = token.group()
        if character == ';':
            # The parameter declarations of an old-style definition do not end a statement.
            if depth == 0 and not OLD_STYLE_PENDING.match(code[boundary:offset]):
                boundary = offset + 1
        elif character == '{':
            if depth > 0:
                blocks.append('other')
                depth += 1
                continue
            header: str = code[boundary:offset]
            if LINKAGE_HEADER.fullmatch(header.strip()):
                blocks.append('linkage')
                boundary = offset + 1
                continue
            name: str | None = function_name(header)
            if name is None:
                blocks.append('other')
            else:
                blocks.append('function')
                first: int = boundary + len(header) - len(header.lstrip())
                current = (name, line_of(first))
            depth += 1
        elif blocks:
            kind: str = blocks.pop()
            if kind == 'linkage':
                boundary = offset + 1
                continue
            depth -= 1
            if depth == 0:
                if kind == 'function' and current is not None:
                    functions.append(Function(current[0], current[1], line_of(offset)))
                current = None
                boundary = offset + 1
    return functions


def language_regions(text: str) -> tuple[list[int], list[str]]:
    """Lines where `#pragma cplusplus` changes the language of a C unit, with the language from each line on.

    As CodeWarrior does it (checked with Wii/1.0, GC/3.0a5.2 and GC/2.7 on small files): `on` and `off` remember
    the value they replace and `reset` goes back to it, so `on`, `on`, `reset` leaves C++ on. `#pragma push` and
    `#pragma pop` save and restore the language with the other settings."""
    lines: list[int] = [0]
    regions: list[str] = [C_REGION]
    replaced: list[str] = []  # values that `reset` goes back to, most recent last
    saved: list[tuple[str, list[str]]] = []
    for pragma in LANGUAGE_PRAGMA.finditer(text):
        current: str = regions[-1]
        following: str = current
        if pragma['stack'] == 'push':
            saved.append((current, list(replaced)))
        elif pragma['stack'] == 'pop':
            if saved:
                following, replaced = saved.pop()
        elif pragma['state'] == 'reset':
            following = replaced.pop() if replaced else C_REGION
        else:
            replaced.append(current)
            following = CPLUSPLUS_REGION if pragma['state'] == 'on' else C_REGION
        if following != current:
            lines.append(text.count('\n', 0, pragma.start()) + 1)
            regions.append(following)
    return lines, regions


def region_at(lines: list[int], regions: list[str], line: int) -> str:
    return regions[bisect_right(lines, line) - 1]


def load_aliases(tree: Path) -> dict[str, str]:
    """`#define readable_name fn_80012345` in the project headers: the name the sources use for a symbol."""
    aliases: dict[str, str] = {}
    for header in sorted((tree / 'include').rglob('*.h')):
        for alias in ALIAS.finditer(header.read_text(encoding='utf-8', errors='replace')):
            aliases[alias.group(1)] = alias.group(2)
    return aliases


def load_statuses(database: Path) -> dict[str, str]:
    connection: sqlite3.Connection = sqlite3.connect(f'file:{database.as_posix()}?mode=ro', uri=True)
    try:
        return {name: status for name, status in connection.execute('select name, status from functions')}
    finally:
        connection.close()


def enclosing_function(functions: list[Function], first_lines: list[int], line: int) -> str:
    index: int = bisect_right(first_lines, line) - 1
    if index >= 0 and functions[index].first_line <= line <= functions[index].last_line:
        return functions[index].name
    return FILE_SCOPE


def parse_diagnostics(output: str) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    for text in output.splitlines():
        found: re.Match[str] | None = DIAGNOSTIC.match(text)
        if found is None:
            continue
        message: str = found['message']
        flag: str = ''
        suffix: re.Match[str] | None = FLAG_SUFFIX.search(message)
        if suffix is not None:
            flag = suffix['flags'].split(',')[-1]  # "-Werror,-Wfoo" names the warning last
            message = message[:suffix.start()]
        severity: str = 'warning' if found['severity'] == 'warning' else 'error'
        diagnostics.append(Diagnostic(found['path'].replace('\\', '/'), int(found['line']), severity, flag, message))
    return diagnostics


def normalised(message: str) -> str:
    """A message with the quoted names and the numbers taken out, to count messages of the same kind."""
    return NUMBER.sub('N', QUOTED.sub("'…'", message))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def take_snapshot(project: Path, revision: str, added: list[str], tree: Path) -> tuple[str, dict[str, str]]:
    """Extract src/ and include/ of a commit into `tree`, then copy the added working-tree files over it."""
    commit: str = subprocess.run(['git', '-C', str(project), 'rev-parse', revision], check=True,
                                 capture_output=True, text=True).stdout.strip()
    archive: bytes = subprocess.run(['git', '-C', str(project), 'archive', '--format=tar', commit, 'src', 'include'],
                                    check=True, capture_output=True).stdout
    if tree.exists():
        shutil.rmtree(tree)
    tree.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(tree, filter='data')
    hashes: dict[str, str] = {}
    for relative in added:
        source: Path = project / relative
        destination: Path = tree / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        hashes[relative] = sha256(source)
    return commit, hashes


@dataclass
class Trial:
    """What every compilation of a run shares."""
    tree: Path
    language: str
    command: list[str]
    rules: list[Rule]
    statuses: dict[str, str]
    aliases: dict[str, str]

    def status_of(self, name: str) -> str:
        return self.statuses.get(name) or self.statuses.get(self.aliases.get(name, ''), UNKNOWN_STATUS)


def compile_unit(trial: Trial, unit: str) -> UnitResult:
    process: subprocess.CompletedProcess[str] = subprocess.run(
        [*trial.command, unit], cwd=trial.tree, capture_output=True, text=True, encoding='utf-8', errors='replace')
    text: str = (trial.tree / unit).read_text(encoding='utf-8', errors='replace')
    functions: list[Function] = find_functions(text)
    region_lines, regions = language_regions(text)
    for function in functions:
        function.region = region_at(region_lines, regions, function.first_line)
        function.status = trial.status_of(function.name)
    first_lines: list[int] = [function.first_line for function in functions]
    source_lines: list[str] = text.splitlines()
    diagnostics: list[Diagnostic] = parse_diagnostics(process.stderr)
    for diagnostic in diagnostics:
        if diagnostic.path == unit:
            diagnostic.function = enclosing_function(functions, first_lines, diagnostic.line)
            diagnostic.region = region_at(region_lines, regions, diagnostic.line)
            if diagnostic.line <= len(source_lines):
                diagnostic.source = source_lines[diagnostic.line - 1]
        diagnostic.theme = classify(diagnostic, trial.rules, trial.language)
    return UnitResult(unit, functions, diagnostics, process.returncode)


def count_functions(run: Run, key: str) -> dict[str, dict[str, int]]:
    """Function definitions and those with an error inside, grouped by one of their attributes. A name defined in
    several units (an inline helper kept by each file of a split) counts once in `names`."""
    counts: dict[str, dict[str, int]] = {}
    names: dict[str, set[str]] = {}
    for unit in run.units:
        failing: set[str] = unit.functions_with_errors()
        clean_unit: bool = not unit.errors()
        for function in unit.functions:
            value: str = getattr(function, key)
            group: dict[str, int] = counts.setdefault(
                value, {'functions': 0, 'names': 0, 'with_errors': 0, 'in_units_without_error': 0})
            names.setdefault(value, set()).add(function.name)
            group['functions'] += 1
            group['with_errors'] += function.name in failing
            group['in_units_without_error'] += clean_unit
    for value, group in counts.items():
        group['names'] = len(names[value])
    return dict(sorted(counts.items()))


def summarise(run: Run) -> dict[str, object]:
    errors: list[Diagnostic] = [d for unit in run.units for d in unit.errors()]
    warnings: list[Diagnostic] = [d for unit in run.units for d in unit.warnings()]
    themes: dict[str, dict[str, int]] = {}
    for theme in sorted({d.theme for d in errors + warnings}):
        themes[theme] = {
            'errors': sum(1 for d in errors if d.theme == theme),
            'warnings': sum(1 for d in warnings if d.theme == theme),
            'units': sum(1 for unit in run.units if any(d.theme == theme for d in unit.diagnostics)),
            'units_with_errors': sum(1 for unit in run.units if any(d.theme == theme for d in unit.errors())),
        }
    unclassified: Counter[str] = Counter(
        f'{d.severity}: {normalised(d.message)}' + (f' [{d.flag}]' if d.flag else '')
        for d in errors + warnings if d.theme == UNCLASSIFIED)
    return {
        'language': run.language,
        'target': run.target,
        'command': run.command,
        'units': len(run.units),
        'units_without_error': sum(1 for unit in run.units if not unit.errors()),
        'functions': sum(len(unit.functions) for unit in run.units),
        'functions_with_errors': sum(len(unit.functions_with_errors()) for unit in run.units),
        'functions_in_units_without_error': sum(len(unit.functions) for unit in run.units if not unit.errors()),
        'functions_by_status': count_functions(run, 'status'),
        'functions_by_region': count_functions(run, 'region'),
        'errors': len(errors),
        'errors_at_file_scope': sum(1 for d in errors if d.function == FILE_SCOPE),
        'errors_by_region': dict(sorted(Counter(d.region for d in errors).items())),
        'warnings': len(warnings),
        'themes': themes,
        'unclassified': dict(unclassified.most_common(40)),
    }


def write_tables(runs: list[Run], out: Path) -> None:
    with (out / 'diagnostics.tsv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle, delimiter='\t', lineterminator='\n')
        writer.writerow(['run', 'unit', 'path', 'line', 'severity', 'theme', 'flag', 'region', 'function', 'message'])
        for run in runs:
            for unit in run.units:
                for d in unit.diagnostics:
                    writer.writerow([run.label, unit.unit, d.path, d.line, d.severity, d.theme, d.flag, d.region,
                                     d.function, d.message])
    with (out / 'units.tsv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle, delimiter='\t', lineterminator='\n')
        writer.writerow(['run', 'unit', 'functions', 'functions_with_errors', 'errors', 'errors_at_file_scope',
                         'warnings'])
        for run in runs:
            for unit in run.units:
                unit_errors: list[Diagnostic] = unit.errors()
                writer.writerow([run.label, unit.unit, len(unit.functions), len(unit.functions_with_errors()),
                                 len(unit_errors), sum(1 for d in unit_errors if d.function == FILE_SCOPE),
                                 len(unit.warnings())])
    with (out / 'functions.tsv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle, delimiter='\t', lineterminator='\n')
        writer.writerow(['run', 'unit', 'function', 'status', 'region', 'first_line', 'last_line', 'errors',
                         'unit_errors'])
        for run in runs:
            for unit in run.units:
                per_function: Counter[str] = Counter(d.function for d in unit.errors())
                unit_error_count: int = len(unit.errors())
                for function in unit.functions:
                    writer.writerow([run.label, unit.unit, function.name, function.status, function.region,
                                     function.first_line, function.last_line, per_function[function.name],
                                     unit_error_count])


def print_summary(summary: dict[str, object]) -> None:
    print(f"\n== {summary['language']} @ {summary['target']}")
    print(f"   units without error: {summary['units_without_error']} / {summary['units']}")
    print(f"   functions: {summary['functions']}, with an error inside: {summary['functions_with_errors']}, "
          f"in units without error: {summary['functions_in_units_without_error']}")
    for key in ('functions_by_status', 'functions_by_region'):
        groups: dict[str, dict[str, int]] = summary[key]  # type: ignore[assignment]
        for group, counts in groups.items():
            print(f"   {key[13:]:<7} {group:<10} functions {counts['functions']:>6} ({counts['names']:>5} names)  "
                  f"with an error inside {counts['with_errors']:>5}  in units without error "
                  f"{counts['in_units_without_error']:>5}")
    print(f"   errors: {summary['errors']} (at file scope: {summary['errors_at_file_scope']}, by region: "
          f"{summary['errors_by_region']}), warnings: {summary['warnings']}")
    themes: dict[str, dict[str, int]] = summary['themes']  # type: ignore[assignment]
    for theme, counts in sorted(themes.items(), key=lambda item: (-item[1]['errors'], -item[1]['warnings'])):
        print(f"   {theme:<28} errors {counts['errors']:>7}  warnings {counts['warnings']:>7}  "
              f"units {counts['units']:>4} ({counts['units_with_errors']} with errors)")


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--clang', type=Path, required=True, help='clang executable')
    parser.add_argument('--out', type=Path, required=True, help='output directory (the source snapshot goes there)')
    parser.add_argument('--project', type=Path, default=PROJECT, help='reconstructed project (a git repository)')
    parser.add_argument('--revision', default='HEAD', help='commit of the project to try')
    parser.add_argument('--add', action='append', default=[], metavar='PATH',
                        help='working-tree file to add to the snapshot, relative to the project (repeatable)')
    parser.add_argument('--language', action='append', default=[], choices=['c', 'c++'],
                        help='language mode to try (repeatable, default: c)')
    parser.add_argument('--target', action='append', default=[], help=f'target triple (repeatable, default: '
                                                                      f'{DEFAULT_TARGET})')
    parser.add_argument('--define', action='append', default=['FE10_INIT_SECTION'], metavar='NAME',
                        help='preprocessor definition, as in the project flags (repeatable)')
    parser.add_argument('--clang-arg', action='append', default=[], metavar='ARG',
                        help='extra clang argument, written as --clang-arg=-fms-extensions (repeatable)')
    parser.add_argument('--rules', type=Path, default=RULES, help='theme rules (JSON)')
    parser.add_argument('--database', type=Path, default=DATABASE,
                        help='decompdecomp database, read only, for the status of each function; skipped if absent')
    parser.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    arguments: argparse.Namespace = parser.parse_args()

    out: Path = arguments.out.resolve()
    tree: Path = out / 'tree'
    out.mkdir(parents=True, exist_ok=True)
    commit, added = take_snapshot(arguments.project, arguments.revision, arguments.add, tree)
    rules: list[Rule] = load_rules(arguments.rules)
    statuses: dict[str, str] = load_statuses(arguments.database) if arguments.database.exists() else {}
    aliases: dict[str, str] = load_aliases(tree)
    units: list[str] = sorted(path.relative_to(tree).as_posix() for path in (tree / 'src').rglob('*.c'))
    clang: str = str(arguments.clang.resolve())
    version: str = subprocess.run([clang, '--version'], check=True, capture_output=True,
                                  text=True).stdout.splitlines()[0]

    runs: list[Run] = []
    for language in arguments.language or ['c']:
        for target in arguments.target or [DEFAULT_TARGET]:
            # `-I .` is for the units that write `#include "include/common.h"`.
            command: list[str] = [clang, f'--target={target}', '-x', language, '-fsyntax-only', '-ferror-limit=0',
                                  '-fno-caret-diagnostics', '-fno-color-diagnostics', '-I', 'include', '-I', '.',
                                  *[f'-D{name}' for name in arguments.define], *arguments.clang_arg]
            run: Run = Run(language, target, command)
            trial: Trial = Trial(tree, language, command, rules, statuses, aliases)
            with ThreadPoolExecutor(max_workers=arguments.jobs) as pool:
                run.units = list(pool.map(lambda unit: compile_unit(trial, unit), units))
            runs.append(run)

    summaries: list[dict[str, object]] = [summarise(run) for run in runs]
    write_tables(runs, out)
    report: dict[str, object] = {'project': str(arguments.project), 'commit': commit, 'added_files': added,
                                 'clang': version, 'rules': str(arguments.rules),
                                 'database': str(arguments.database) if statuses else None, 'runs': summaries}
    (out / 'summary.json').write_text(json.dumps(report, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')

    print(f'commit {commit}, {len(units)} units, {version}')
    for summary in summaries:
        print_summary(summary)
    print(f'\nwritten: {out}')


if __name__ == '__main__':
    main()
