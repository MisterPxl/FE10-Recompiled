"""Out-of-project trial: compile units of the reconstructed project as C++ instead of C and compare.

Each selected unit is compiled twice with the compiler and flags of the project's build.ninja, and each object
is compared by objdiff with the unit's target object:

  c      the project's own flags (-lang=c): the baseline
  cpp    -lang=c++; every function definition that was compiled as C is wrapped in `extern "C" { }` so that
         it keeps its C name. Code already under `#pragma cplusplus on` is left exactly as it is.

The sources hold C that is not valid C++ (calls without prototype, implicit conversions from void *, K&R
definitions). The trial does not rewrite it. What generates no code (prototypes, types, data) stays in C, as
do K&R definitions, and each definition the C++ compiler refuses is put back in C with
`#pragma cplusplus off`; the unit is compiled again until it builds. How many definitions stay in C is part
of the result.

Whether a definition is compiled as C or as C++ today is asked of the compiler (see `probe_languages`), not
deduced from the pragmas: `#pragma cplusplus reset` undoes the last `on` or `off` rather than returning to
the command-line language (checked on GC/3.0a5.2), so two `on` and one `reset` leave C++ on.

The project is only read: sources are copied to --out before being compiled, no build runs in the project.
"""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import subprocess

ROOT: Path = Path(__file__).resolve().parents[2]
PROJECT: Path = ROOT / '.local/reconstruction'
TOOLCHAINS: Path = ROOT / '.tools/decomp-toolchains'
MAX_PASSES: int = 16
UNIT_RULE: re.Pattern[str] = re.compile(
    r'^build build.RFEE01.src.auto.(text_([0-9A-F]{8}))\.o: mwcc\w* (\S+).*\n((?:  .*\n)+)', re.MULTILINE)
ERROR: re.Pattern[str] = re.compile(r'^#\s+(\d+): .*\n#\s+Error:.*\n((?:#   .*\n?)+)', re.MULTILINE)
TOKEN: re.Pattern[str] = re.compile(r'//|/\*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[{}]')
PRAGMA: re.Pattern[str] = re.compile(r'\s*#\s*pragma\s+(\w+)\s*(\w*)')
CALLED: re.Pattern[str] = re.compile(r'\b([A-Za-z_]\w*)\s*\(')
QUOTED_NAME: re.Pattern[str] = re.compile(r"'([A-Za-z_]\w*)\(")
NOT_A_NAME: frozenset[str] = frozenset({'__declspec', '__attribute__', 'section', 'if', 'while', 'for', 'switch'})
NOT_A_FUNCTION: re.Pattern[str] = re.compile(r'(typedef|struct|union|enum|class)\b[^()]*$')


@dataclass
class Unit:
    name: str
    address: int
    compiler: str
    flags: list[str]


@dataclass
class Chunk:
    first: int
    last: int
    was_cpp: bool
    function: str  # the function it defines, or '' when it generates no code
    empty_parameters: bool  # defined as `name()`: no parameter in C++, any in C
    old_style: bool  # K&R definition


@dataclass
class Build:
    compiled: bool
    errors: Counter[str]
    error_lines: list[int]
    error_names: set[str]
    percents: dict[str, float] = field(default_factory=dict)
    unpaired: list[str] = field(default_factory=list)


@dataclass
class Result:
    unit: Unit
    base: Build
    cpp: Build
    passes: int
    chunks: list[Chunk]
    in_c: set[int]
    refused: Counter[str]


def load_units(low: int, high: int) -> list[Unit]:
    text: str = (PROJECT / 'build.ninja').read_text(encoding='utf-8').replace('$\n', '')
    units: list[Unit] = []
    for found in UNIT_RULE.finditer(text):
        address: int = int(found.group(2), 16)
        if not low <= address < high:
            continue
        variables: dict[str, str] = dict(re.findall(r'^  (\w+) = (.*)$', found.group(4), re.MULTILINE))
        units.append(Unit(found.group(1), address, variables['mw_version'].replace('\\', '/'),
                          re.sub(r' +', ' ', variables['cflags']).split()))
    return units


def code_of(line: str, in_comment: bool) -> tuple[str, bool]:
    """The line without comments, its string and character literals emptied."""
    code: list[str] = []
    position: int = 0
    while position < len(line):
        if in_comment:
            end: int = line.find('*/', position)
            if end < 0:
                break
            in_comment, position = False, end + 2
            continue
        found: re.Match[str] | None = TOKEN.search(line, position)
        if not found:
            code.append(line[position:])
            break
        code.append(line[position:found.start()])
        token: str = found.group(0)
        if token == '//':
            break
        if token == '/*':
            in_comment, position = True, found.end()
            continue
        code.append(token if token in '{}' else '""')
        position = found.end()
    return ''.join(code).strip(), in_comment


def split_chunks(lines: list[str]) -> list[Chunk]:
    """Top-level declarations, preprocessor lines between them left out. `was_cpp` is only set here for the
    content of an `extern "C" { }` block; `probe_languages` sets it for the rest."""
    chunks: list[Chunk] = []
    depth: int = 0
    start: int | None = None
    in_comment: bool = False
    continued: bool = False
    linkage_blocks: int = 0
    parts: list[str] = []
    old_style: bool = False
    for index, line in enumerate(lines):
        if start is None and not in_comment and (continued or line.lstrip().startswith('#')):
            continued = line.rstrip().endswith('\\')
            continue
        text, in_comment = code_of(line, in_comment)
        if start is None:
            if not text:
                continue
            if re.fullmatch(r'extern\s*""\s*\{', text):
                linkage_blocks += 1
                continue
            if text == '}' and linkage_blocks:
                linkage_blocks -= 1
                continue
            start, parts, old_style = index, [], False
        before: str = ' '.join(parts)
        parts.append(text)
        if depth == 0 and '{' not in before and text.endswith(';') and re.search(r'\)\s*$', before) \
                and '=' not in before and not NOT_A_FUNCTION.match(before):
            old_style = True  # `name(a, b)` then `int a;`: a K&R definition, its body is still to come
        depth += text.count('{') - text.count('}')
        whole: str = ' '.join(parts)
        if depth <= 0 and text.endswith((';', '}')) and not (old_style and '{' not in whole):
            header: str = whole.split('{')[0]
            names: list[str] = [name for name in CALLED.findall(header) if name not in NOT_A_NAME]
            defines: bool = '{' in whole and bool(names) and '=' not in header \
                and not NOT_A_FUNCTION.match(header.strip())
            name: str = names[0] if defines else ''
            chunks.append(Chunk(start, index, linkage_blocks > 0, name,
                                bool(name and re.search(r'\b' + re.escape(name) + r'\s*\(\s*\)', header)),
                                old_style))
            start, depth = None, 0
    return chunks


def probe_languages(unit: Unit, lines: list[str], chunks: list[Chunk], folder: Path) -> bool:
    """Set `was_cpp` from the compiler itself: a small function is added before every chunk and the unit is
    compiled as the project does; a probe whose symbol comes out mangled stood in C++. The file's pragmas are
    not modelled: `reset` undoes the last `on` or `off`, and regions left open reach far."""
    starts: dict[int, int] = {chunk.first: number for number, chunk in enumerate(chunks)}
    out: list[str] = []
    for index, line in enumerate(lines):
        if index in starts:
            out.append(f'int fe10_probe_{starts[index]}(int x) {{ return x; }}')
        out.append(line)
    folder.mkdir(parents=True, exist_ok=True)
    copy: Path = folder / f'{unit.name}.c'
    copy.write_text('\n'.join(out) + '\n', encoding='utf-8', newline='\n')
    target: Path = folder / f'{unit.name}.o'
    target.unlink(missing_ok=True)
    subprocess.run([str(TOOLCHAINS / 'mwcc' / unit.compiler / 'mwcceppc.exe'), *unit.flags, '-c', str(copy),
                    '-o', str(target)], cwd=PROJECT, capture_output=True)
    if not target.exists():
        return False
    symbols: str = subprocess.run([str(TOOLCHAINS / 'gc-wii-binutils/powerpc-eabi-nm.exe'), str(target)],
                                  capture_output=True, text=True).stdout
    for number in re.findall(r'\bfe10_probe_(\d+)__F', symbols):
        chunks[int(number)].was_cpp = True
    return True


def render(lines: list[str], chunks: list[Chunk], in_c: set[int]) -> tuple[str, list[int | None]]:
    """The C++ source and the original line of each of its lines. The file's own `#pragma cplusplus` lines
    are blanked: under -lang=c++ everything is C++ except the chunks explicitly put back in C."""
    before: dict[int, list[str]] = {}
    after: dict[int, list[str]] = {}
    for number, chunk in enumerate(chunks):
        if chunk.was_cpp:
            continue
        if number in in_c:
            before[chunk.first], after[chunk.last] = ['#pragma push', '#pragma cplusplus off'], ['#pragma pop']
        else:
            before[chunk.first], after[chunk.last] = ['extern "C" {'], ['}']
    inside: set[int] = {line for chunk in chunks for line in range(chunk.first, chunk.last + 1)}
    out: list[str] = []
    origin: list[int | None] = []
    for index, line in enumerate(lines):
        for added in before.get(index, []):
            out.append(added)
            origin.append(None)
        pragma: re.Match[str] | None = PRAGMA.match(line)
        if re.match(r'\s*#\s*include\b', line) and index not in inside:
            out += ['#pragma push', '#pragma cplusplus off', line, '#pragma pop']  # headers are C, as today
            origin += [None, None, index, None]
            continue
        out.append('' if pragma and pragma.group(1) == 'cplusplus' else line)
        origin.append(index)
        for added in after.get(index, []):
            out.append(added)
            origin.append(None)
    return '\n'.join(out) + '\n', origin


def generalise(message: str) -> str:
    """An error message without its quoted names and numbers, so that the same kind of error counts once."""
    text: str = ' '.join(part.strip('# \t') for part in message.splitlines())
    return re.sub(r'\d+', 'N', re.sub(r"'[^']*'", "'…'", text))[:70]


def compile_and_diff(unit: Unit, source: str, cpp: bool, folder: Path) -> Build:
    folder.mkdir(parents=True, exist_ok=True)
    copy: Path = folder / f'{unit.name}.c'
    copy.write_text(source, encoding='utf-8', newline='\n')
    flags: list[str] = list(unit.flags)
    if cpp:
        flags = [flag for flag in flags if not flag.startswith('-lang')] + ['-lang=c++']
    target: Path = folder / f'{unit.name}.o'
    target.unlink(missing_ok=True)
    done: subprocess.CompletedProcess[str] = subprocess.run(
        [str(TOOLCHAINS / 'mwcc' / unit.compiler / 'mwcceppc.exe'), *flags, '-maxerrors', '0', '-c', str(copy),
         '-o', str(target)], cwd=PROJECT, capture_output=True, text=True, errors='replace')
    log: str = done.stdout + done.stderr
    (folder / f'{unit.name}.log').write_text(log, encoding='utf-8')
    found: list[tuple[str, str]] = ERROR.findall(log)
    build: Build = Build(not done.returncode and target.exists(), Counter(generalise(text) for _, text in found),
                         [int(line) for line, _ in found],
                         {name for _, text in found for name in QUOTED_NAME.findall(text)})
    if not build.compiled:
        return build
    report: Path = folder / f'{unit.name}.json'
    subprocess.run([str(TOOLCHAINS / 'objdiff-cli/objdiff-cli.exe'), 'diff', '-1',
                    f'build/RFEE01/obj/auto/{unit.name}.o', '-2', str(target), '-o', str(report), '--format', 'json'],
                   cwd=PROJECT, capture_output=True)
    diff: dict = json.loads(report.read_text(encoding='utf-8'))
    report.unlink()
    build.percents = {symbol['name']: float(symbol.get('match_percent', 0.0))
                      for symbol in diff.get('left', {}).get('symbols', [])
                      if symbol.get('kind') == 'SYMBOL_FUNCTION'}
    build.unpaired = [symbol['name'] for symbol in diff.get('right', {}).get('symbols', [])
                      if symbol.get('kind') == 'SYMBOL_FUNCTION' and symbol['name'] not in build.percents]
    return build


def run_unit(unit: Unit, out: Path) -> Result:
    source: str = (PROJECT / 'src/auto' / f'{unit.name}.c').read_text(encoding='utf-8')
    lines: list[str] = source.split('\n')
    base: Build = compile_and_diff(unit, source, False, out / 'c')
    chunks: list[Chunk] = split_chunks(lines)
    if not probe_languages(unit, lines, chunks, out / 'probe'):
        return Result(unit, base, Build(False, Counter({'the language probes did not compile': 1}), [], set()),
                      0, chunks, set(), Counter())
    chunk_of: dict[int, int] = {line: number for number, chunk in enumerate(chunks)
                                for line in range(chunk.first, chunk.last + 1)}
    in_c: set[int] = {number for number, chunk in enumerate(chunks)
                      if not chunk.was_cpp and (not chunk.function or chunk.old_style)}
    refused: Counter[str] = Counter()
    build: Build = Build(False, Counter(), [], set())
    passes: int = 0
    while passes < MAX_PASSES:
        passes += 1
        text, origin = render(lines, chunks, in_c)
        build = compile_and_diff(unit, text, True, out / 'cpp')
        if build.compiled:
            break
        if passes == 1:
            refused = build.errors
        wanted: set[int] = set()
        for line in build.error_lines:
            original: int | None = origin[line - 1] if 0 < line <= len(origin) else None
            if original is not None and original in chunk_of and not chunks[chunk_of[original]].was_cpp:
                wanted.add(chunk_of[original])
        # `void f() { }` takes no argument once in C++: a call that passes some is refused until f is C again
        wanted |= {number for number, chunk in enumerate(chunks)
                   if chunk.empty_parameters and not chunk.was_cpp and chunk.function in build.error_names}
        if not wanted - in_c:
            break  # the remaining errors are not cured by compiling their definition as C
        in_c |= wanted
    return Result(unit, base, build, passes, chunks, in_c, refused)


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--low', type=lambda value: int(value, 16), default=0x801DD72C)
    parser.add_argument('--high', type=lambda value: int(value, 16), default=0x80260000)
    parser.add_argument('--out', type=Path, required=True)
    args: argparse.Namespace = parser.parse_args()
    args.out = args.out.resolve()  # the compiler runs from the project folder

    units: list[Unit] = load_units(args.low, args.high)
    with ThreadPoolExecutor(8) as pool:
        results: list[Result] = list(pool.map(lambda unit: run_unit(unit, args.out), units))

    summary: list[dict[str, object]] = []
    print(f"{'unit':<15}{'compiler':<12}{'fns':>6}{'matched':>8}{'built':>7}{'passes':>7}{'C->C++':>8}"
          f"{'kept C':>7}{'was C++':>8}{'gained':>7}{'lost':>6}{'better':>7}{'worse':>6}")
    for result in results:
        base: dict[str, float] = result.base.percents
        after: dict[str, float] = result.cpp.percents if result.cpp.compiled else {}
        defined: dict[str, str] = {}
        for number, chunk in enumerate(result.chunks):
            if chunk.function:
                defined[chunk.function] = 'was_cpp' if chunk.was_cpp else 'kept_c' if number in result.in_c \
                    else 'converted'
        modes: Counter[str] = Counter(defined.get(name, 'unknown') for name in base)
        gained: list[str] = [name for name, percent in after.items() if percent >= 100 > base.get(name, 0.0)]
        lost: list[str] = [name for name, percent in base.items() if after and percent >= 100 > after.get(name, 0.0)]
        better: list[str] = [name for name, percent in after.items() if 100 > percent > base.get(name, 0.0) + 0.5]
        worse: list[str] = [name for name, percent in base.items()
                            if after and 100 > percent and after.get(name, 0.0) < percent - 0.5]
        matched: int = sum(percent >= 100 for percent in base.values())
        print(f'{result.unit.name:<15}{result.unit.compiler:<12}{len(base):>6}{matched:>8}'
              f'{str(result.cpp.compiled):>7}{result.passes:>7}{modes["converted"]:>8}{modes["kept_c"]:>7}'
              f'{modes["was_cpp"]:>8}{len(gained):>7}{len(lost):>6}{len(better):>7}{len(worse):>6}')
        summary.append({
            'unit': result.unit.name, 'compiler': result.unit.compiler, 'functions': len(base), 'matched': matched,
            'cpp_compiled': result.cpp.compiled, 'passes': result.passes, 'modes': dict(modes),
            'mode_of': {name: defined.get(name, 'unknown') for name in base},
            'old_style_definitions': sum(1 for chunk in result.chunks if chunk.old_style and chunk.function),
            'refused_first_pass': dict(result.refused.most_common()),
            'errors_last_pass': dict(result.cpp.errors.most_common()), 'gained': gained, 'lost': lost,
            'better': better, 'worse': worse, 'unpaired_c': result.base.unpaired,
            'unpaired_cpp': result.cpp.unpaired, 'percents_c': base, 'percents_cpp': after})
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
