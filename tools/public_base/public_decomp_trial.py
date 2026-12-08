"""Out-of-project trial: do the functions of a public FE10 decompilation match our copy of the game?

Reference: a checkout of Cenzo239/radiant-dawn-decomp (CC0), which targets another revision of RFEE01 (its
main.dol has another SHA-1). Its per-function sources name everything by address (fn_/lbl_), so they are
translated to our addresses first:

  functions  the two lists of function sizes are aligned (difflib); a function keeps its rank
  data       each data section is shifted by a constant; checked on the symbols of both projects

Each translated source is then checked with the reference's own checker, tools/check_func.py: it compiles the
file and compares every function with the bytes of main.dol, relocation targets included. The checker is
used as published, with four constants replaced (our main.dol, our compiler folder, no wibo wrapper, our
small-data bases). Nothing is copied into this repository and nothing is written in our project.
"""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from dataclasses import dataclass
import difflib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

ROOT: Path = Path(__file__).resolve().parents[2]
PROJECT: Path = ROOT / '.local/reconstruction'
DATABASE: Path = ROOT / '.local/decompdecomp/.decomp/decomp.db'
TOOLCHAINS: Path = ROOT / '.tools/decomp-toolchains'
SYMBOL: re.Pattern[str] = re.compile(r'^(\S+) = (\.\w+):0x([0-9A-F]{8});(?: // (.*))?')
IDENTIFIER: re.Pattern[str] = re.compile(r'\b[A-Za-z_]\w*\b')
RESULT: re.Pattern[str] = re.compile(r'^  (OK|DIFF|SKIP)\s+(\w+)')
TEXT_SUFFIXES: frozenset[str] = frozenset({'.c', '.cpp', '.h', '.hpp', '.inc', '.json'})


@dataclass
class Symbol:
    name: str
    section: str
    address: int
    size: int | None
    function: bool


@dataclass
class Checked:
    path: str
    kind: str  # 'match', 'equiv' or 'wip': the folder the reference keeps the file in
    outcomes: dict[str, str]  # our function name -> OK / DIFF / SKIP
    unverified: bool  # the checker could not verify every reference of the file
    compiled: bool


def load_symbols(path: Path) -> list[Symbol]:
    symbols: list[Symbol] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        found: re.Match[str] | None = SYMBOL.match(line)
        if not found:
            continue
        attributes: str = found.group(4) or ''
        size: re.Match[str] | None = re.search(r'size:0x([0-9A-F]+)', attributes)
        symbols.append(Symbol(found.group(1), found.group(2), int(found.group(3), 16),
                              int(size.group(1), 16) if size else None, 'type:function' in attributes))
    return symbols


def address_map(theirs: list[Symbol], ours: list[Symbol]) -> tuple[dict[int, int], dict[str, int]]:
    """Their address -> our address, and the shift found for each data section."""
    mapping: dict[int, int] = {}
    their_functions: list[Symbol] = sorted((s for s in theirs if s.function and s.section == '.text'),
                                           key=lambda s: s.address)
    our_functions: list[Symbol] = sorted((s for s in ours if s.function and s.section == '.text'),
                                         key=lambda s: s.address)
    matcher: difflib.SequenceMatcher = difflib.SequenceMatcher(
        None, [s.size for s in their_functions], [s.size for s in our_functions], autojunk=False)
    for first, second, length in matcher.get_matching_blocks():
        for offset in range(length):
            mapping[their_functions[first + offset].address] = our_functions[second + offset].address
    shifts: dict[str, int] = {}
    for section in sorted({s.section for s in theirs} - {'.text', '.init'}):
        their_section: list[Symbol] = [s for s in theirs if s.section == section]
        our_addresses: set[int] = {s.address for s in ours if s.section == section}
        if not their_section or not our_addresses:
            continue
        shift: int = min(s.address for s in their_section) - min(our_addresses)
        shifts[section] = shift
        for symbol in their_section:
            mapping[symbol.address] = symbol.address - shift
    for symbol in theirs:
        if symbol.section == '.init':
            mapping[symbol.address] = symbol.address
    return mapping, shifts


def name_map(theirs: list[Symbol], ours: list[Symbol], mapping: dict[int, int]) -> dict[str, str]:
    our_names: dict[int, str] = {}
    for symbol in ours:
        if symbol.section != '.text' or symbol.function:
            our_names.setdefault(symbol.address, symbol.name)
    counts: Counter[str] = Counter(symbol.name for symbol in theirs)
    names: dict[str, str] = {}
    for symbol in theirs:
        if counts[symbol.name] > 1 or (symbol.section == '.text' and not symbol.function):
            continue
        target: int | None = mapping.get(symbol.address)
        if target is not None and target in our_names:
            names[symbol.name] = our_names[target]
        elif re.fullmatch(r'(fn|lbl)_[0-9A-F]{8}', symbol.name):
            names[symbol.name] = f'unmapped_{symbol.name}'  # never the address of something else of ours
    return names


def stage(reference: Path, out: Path, names: dict[str, str], sda: int, sda2: int) -> list[Path]:
    """Their sources with our names, their checker with our paths. Returns the sources to check."""
    sources: list[Path] = []
    for path in sorted((reference / 'src').rglob('*')):
        if not path.is_file():
            continue
        target: Path = out / path.relative_to(reference)
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix not in TEXT_SUFFIXES:
            continue
        text: str = path.read_text(encoding='utf-8', errors='replace')
        target.write_text(IDENTIFIER.sub(lambda found: names.get(found.group(0), found.group(0)), text),
                          encoding='utf-8', newline='\n')
        if re.fullmatch(r'fn_[0-9A-F]{8}\.(c|cpp)', path.name) and 'game' in path.parts:
            sources.append(target)
    (out / 'config/RFEE01').mkdir(parents=True, exist_ok=True)
    (out / 'config/RFEE01/symbols.txt').write_text(
        (PROJECT / 'config/RFEE01/symbols.txt').read_text(encoding='utf-8'), encoding='utf-8')
    checker: str = (reference / 'tools/check_func.py').read_text(encoding='utf-8')
    replacements: list[tuple[str, str]] = [
        ('os.path.join(ROOT, "orig/RFEE01/sys/main.dol")', repr(str(PROJECT / 'orig/RFEE01/sys/main.dol'))),
        ('os.path.join(ROOT, "build/compilers", args.cc, "mwcceppc.exe")',
         f'os.path.join({str(TOOLCHAINS / "mwcc")!r}, args.cc, "mwcceppc.exe")'),
        ('cmd = [WIBO, cc,', 'cmd = [cc,'),
        ('0x804CA040 + 0x8000, 0x804CCA60 + 0x8000', f'{sda:#x} + 0x8000, {sda2:#x} + 0x8000'),
    ]
    for old, new in replacements:
        if checker.count(old) != 1:
            raise SystemExit(f'the reference checker changed, cannot adapt it: {old}')
        checker = checker.replace(old, new)
    (out / 'tools').mkdir(parents=True, exist_ok=True)
    (out / 'tools/check_func.py').write_text(checker, encoding='utf-8')
    return sources


def check(source: Path, out: Path, flags: str) -> Checked:
    relative: str = source.relative_to(out).as_posix()
    command: list[str] = [sys.executable, 'tools/check_func.py', relative]
    if flags:
        command += ['--flags', flags]
    aliases: Path = source.with_name(source.stem + '.symbols.json')
    if aliases.exists():
        command += ['--symbol-map', aliases.relative_to(out).as_posix()]
    done: subprocess.CompletedProcess[str] = subprocess.run(command, cwd=out, capture_output=True, text=True,
                                                            errors='replace')
    outcomes: dict[str, str] = {}
    for line in done.stdout.splitlines():
        found: re.Match[str] | None = RESULT.match(line)
        if found and outcomes.get(found.group(2)) != 'DIFF':
            outcomes[found.group(2)] = found.group(1)
    kind: str = 'wip' if '/wip/' in relative else 'equiv' if '/equiv/' in relative else 'match'
    return Checked(relative, kind, outcomes, 'were not checked' in done.stdout, 'COMPILE FAILED' not in done.stdout)


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--reference', type=Path, required=True, help='checkout of the public decompilation')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--limit', type=int, default=0, help='check only the first N sources')
    parser.add_argument('--flags', default='', help="compiler flags instead of the reference's own, "
                        'to see what still matches under the flags of our units (add -i src)')
    args: argparse.Namespace = parser.parse_args()
    reference: Path = args.reference.resolve()
    out: Path = args.out.resolve()

    theirs: list[Symbol] = load_symbols(reference / 'config/RFEE01/symbols.base.txt')
    ours: list[Symbol] = load_symbols(PROJECT / 'config/RFEE01/symbols.txt')
    mapping, shifts = address_map(theirs, ours)
    names: dict[str, str] = name_map(theirs, ours, mapping)
    their_functions: int = sum(1 for s in theirs if s.function and s.section == '.text')
    aligned: int = sum(1 for s in theirs if s.function and s.section == '.text' and s.address in mapping)
    print(f'functions aligned: {aligned} of {their_functions}; data shifts: '
          + ', '.join(f'{section} {shift:#x}' for section, shift in shifts.items()))
    sda: int = min(s.address for s in ours if s.section == '.sdata')
    sda2: int = min(s.address for s in ours if s.section == '.sdata2')
    sources: list[Path] = stage(reference, out / 'stage', names, sda, sda2)
    if args.limit:
        sources = sources[:args.limit]
    with ThreadPoolExecutor(12) as pool:
        checked: list[Checked] = list(pool.map(lambda source: check(source, out / 'stage', args.flags), sources))

    best: dict[str, tuple[str, str, bool, str]] = {}  # our name -> (outcome, kind, verified, path)
    rank: dict[str, int] = {'OK': 2, 'DIFF': 1, 'SKIP': 0}
    for item in checked:
        for name, outcome in item.outcomes.items():
            candidate: tuple[str, str, bool, str] = (outcome, item.kind, not item.unverified, item.path)
            known: tuple[str, str, bool, str] | None = best.get(name)
            if known is None or (rank[outcome], candidate[2]) > (rank[known[0]], known[2]):
                best[name] = candidate
    connection: sqlite3.Connection = sqlite3.connect(f'file:{DATABASE}?mode=ro', uri=True)
    status: dict[str, tuple[str, bool, int, int]] = {}
    for name, symbol, state, aside, size, attempts in connection.execute(
            "select name, json_extract(meta, '$.symbol'), status, aside_mark is not null, size, attempts "
            "from functions where status != 'nosource'"):
        status[symbol or name] = (state, bool(aside), size, attempts or 0)

    summary: Counter[tuple[str, str]] = Counter()
    weight: Counter[tuple[str, str]] = Counter()
    with (out / 'public-decomp-trial.tsv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle, delimiter='\t', lineterminator='\n')
        writer.writerow(['function', 'outcome', 'reference_kind', 'references_verified', 'our_status',
                         'set_aside', 'size', 'our_attempts', 'reference_source'])
        for name in sorted(best):
            outcome, kind, verified, path = best[name]
            state, aside, size, attempts = status.get(name, ('?', False, 0, 0))
            ours_state: str = 'set aside' if aside else state
            writer.writerow([name, outcome, kind, int(verified), state, int(aside), size, attempts, path])
            summary[(outcome, ours_state)] += 1
            weight[(outcome, ours_state)] += size
    report: dict[str, object] = {
        'reference': str(reference),
        'reference_commit': subprocess.run(['git', '-C', str(reference), 'rev-parse', 'HEAD'],
                                           capture_output=True, text=True).stdout.strip(),
        'functions_aligned': aligned, 'functions_in_reference': their_functions, 'data_shifts': shifts,
        'sources_checked': len(checked), 'sources_not_compiled': sum(1 for item in checked if not item.compiled),
        'outcomes': {f'{outcome}|{state}': {'functions': count, 'bytes': weight[(outcome, state)]}
                     for (outcome, state), count in sorted(summary.items())}}
    (out / 'summary.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(f'sources checked: {len(checked)}, not compiled: {report["sources_not_compiled"]}')
    print(f"{'outcome':<8}{'our status':<12}{'functions':>10}{'bytes':>11}")
    for (outcome, state), count in sorted(summary.items()):
        print(f'{outcome:<8}{state:<12}{count:>10}{weight[(outcome, state)]:>11}')


if __name__ == '__main__':
    main()
