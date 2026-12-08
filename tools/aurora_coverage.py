"""Compare the SDK functions FE10 references with what an Aurora checkout defines.

Static comparison only. FE10 side: the dtk assembly of a build tree (one .s per unit) gives every reference
to a function, and the SDK function map (one row per function of the SDK block) gives its library. Aurora
side: function definitions and prototypes are read from the sources by pattern, not by compiling them.

A function "needed" here is one referenced from code that the port keeps: the game or a library that is not
set aside. Inlined SDK code (GX vertex writes to the write-gather pipe) leaves no reference and is not seen.
Nothing is written outside --out.
"""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass, field
import json
from pathlib import Path
import re

ROOT: Path = Path(__file__).resolve().parents[1]
SDK_MAP: Path = ROOT / '.local/diagnostics/sdk-libraries-20261130/sdk-function-map.tsv'
SET_ASIDE: Path = ROOT / '.local/reconstruction/config/RFEE01/set_aside.json'
EXTRA_NAMES: Path = ROOT / 'tools/aurora_extra_names.json'
GAME: str = 'game'
DATA: str = 'data'

FN_START: re.Pattern[str] = re.compile(r'^\.fn\s+("[^"]+"|\S+?),')
OBJ_START: re.Pattern[str] = re.compile(r'^\.obj\s+("[^"]+"|\S+?),')
SYM_HEADER: re.Pattern[str] = re.compile(r'^# \.\w+:0x[0-9A-Fa-f]+ \| 0x([0-9A-Fa-f]{8}) \| size')
INSTRUCTION: re.Pattern[str] = re.compile(r'^/\* [0-9A-F]{8} [0-9A-F]{8}\s+(?:[0-9A-F]{2} ?)+\*/\s+(\S+)\s*(.*)$')
DATA_WORD: re.Pattern[str] = re.compile(r'^\s+\.4byte\s+(.*)$')
IDENT: re.Pattern[str] = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
C_DEF: re.Pattern[str] = re.compile(
    r'^(?P<ret>[A-Za-z_][\w \t\*&:<>,]*?[\s\*&])(?P<name>[A-Za-z_]\w*)[ \t]*\(', re.MULTILINE)
C_MACRO: re.Pattern[str] = re.compile(r'^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)', re.MULTILINE)
C_KEYWORDS: frozenset[str] = frozenset(
    {'if', 'for', 'while', 'switch', 'return', 'sizeof', 'else', 'do', 'case', 'typedef', 'using', 'defined'})


@dataclass
class SdkFunction:
    address: int
    size: int
    library: str
    public_name: str
    status: str


@dataclass
class AuroraSymbol:
    state: str  # 'code', 'empty', 'constant', 'prototype', 'macro'
    path: str
    todo: bool = False


@dataclass
class Row:
    function: SdkFunction
    name: str
    callers: Counter[str] = field(default_factory=Counter)
    address_taken: Counter[str] = field(default_factory=Counter)


def load_sdk_map(path: Path) -> dict[int, SdkFunction]:
    functions: dict[int, SdkFunction] = {}
    with path.open(encoding='utf-8', newline='') as handle:
        for line in csv.DictReader(handle, delimiter='\t'):
            address: int = int(line['address'], 16)
            functions[address] = SdkFunction(address, int(line['size']), line['library'],
                                             line['public_name'], line['status'])
    return functions


def unquote(name: str) -> str:
    return name[1:-1] if name.startswith('"') else name


def scan_assembly(asm_root: Path) -> tuple[dict[str, list[int]], dict[int, str], list[tuple[str, str, int | None, str]]]:
    """Return name -> addresses, address -> name, and raw references (target name, source name, source
    address, kind). Jump-table words such as `VIInit+0x490` are not references to a function."""
    addresses: dict[str, list[int]] = defaultdict(list)
    names: dict[int, str] = {}
    raw: list[tuple[str, str, int | None, str]] = []
    for path in sorted(asm_root.rglob('*.s')):
        pending: int | None = None
        current_name: str = path.stem
        current_address: int | None = None
        in_function: bool = False
        for text in path.read_text(encoding='utf-8', errors='replace').splitlines():
            header: re.Match[str] | None = SYM_HEADER.match(text)
            if header:
                pending = int(header.group(1), 16)
                continue
            start: re.Match[str] | None = FN_START.match(text)
            if start:
                current_name, current_address, in_function = unquote(start.group(1)), pending, True
                if pending is not None:
                    addresses[current_name].append(pending)
                    names[pending] = current_name
                continue
            data_object: re.Match[str] | None = OBJ_START.match(text)
            if data_object:
                current_name, current_address, in_function = unquote(data_object.group(1)), pending, False
                continue
            instruction: re.Match[str] | None = INSTRUCTION.match(text)
            if instruction and in_function:
                mnemonic: str = instruction.group(1)
                kind: str = 'call' if mnemonic in ('bl', 'b') else 'address'  # 'address': pointer taken
                for operand in instruction.group(2).split(','):
                    operand = operand.strip()
                    if '+0x' in operand:
                        continue
                    found: re.Match[str] | None = IDENT.match(operand)
                    if found and not re.fullmatch(r'r\d+|f\d+|cr\d+|lt|gt|eq|so|un', found.group(0)):
                        raw.append((found.group(0), current_name, current_address, kind))
                continue
            word: re.Match[str] | None = DATA_WORD.match(text)
            if word and not in_function:
                value: str = word.group(1).strip()
                if IDENT.fullmatch(value):
                    raw.append((value, current_name, None, 'address'))
    return addresses, names, raw


def matching_close(text: str, start: int, opener: str, closer: str) -> int:
    """Index after the bracket that closes text[start]; -1 if unbalanced. Comments and strings are skipped."""
    depth: int = 0
    index: int = start
    while index < len(text):
        char: str = text[index]
        if text.startswith('//', index):
            index = text.find('\n', index)
            if index < 0:
                return -1
            continue
        if text.startswith('/*', index):
            index = text.find('*/', index) + 2
            if index < 2:
                return -1
            continue
        if char in '"\'':
            index += 1
            while index < len(text) and text[index] != char:
                index += 2 if text[index] == '\\' else 1
        elif char == opener:
            depth += 1
        elif char == closer:
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    return -1


def body_state(body: str) -> tuple[str, bool]:
    todo: bool = bool(re.search(r'TODO|STUB|unimplemented|not implemented', body, re.IGNORECASE))
    code: str = re.sub(r'//[^\n]*|/\*.*?\*/', '', body, flags=re.DOTALL)
    code = re.sub(r'\(void\)\s*\w+\s*;', '', code).strip()
    if not code:
        return 'empty', todo
    if re.fullmatch(r'return\s+[-\w.\(\)\*]*\s*;', code) and not re.search(r'\w\s*\(', code.replace('return', '', 1)):
        return 'constant', todo
    return 'code', todo


def scan_aurora(aurora: Path) -> dict[str, AuroraSymbol]:
    rank: dict[str, int] = {'code': 5, 'constant': 4, 'empty': 3, 'macro': 2, 'prototype': 1}
    symbols: dict[str, AuroraSymbol] = {}

    def keep(name: str, symbol: AuroraSymbol) -> None:
        known: AuroraSymbol | None = symbols.get(name)
        if known is None or rank[symbol.state] > rank[known.state]:
            symbols[name] = symbol

    for folder in ('lib', 'include'):
        for path in sorted((aurora / folder).rglob('*')):
            if path.suffix.lower() not in ('.c', '.cpp', '.h', '.hpp', '.inc'):
                continue
            text: str = path.read_text(encoding='utf-8', errors='replace')
            relative: str = path.relative_to(aurora).as_posix()
            for macro in C_MACRO.finditer(text):
                keep(macro.group(1), AuroraSymbol('macro', relative))
            for found in C_DEF.finditer(text):
                name: str = found.group('name')
                if name in C_KEYWORDS or found.group('ret').split()[0] in C_KEYWORDS:
                    continue
                end: int = matching_close(text, found.end() - 1, '(', ')')
                if end < 0:
                    continue
                tail: re.Match[str] | None = re.compile(r'\s*(?:const\b|noexcept\b|override\b|\s)*([;{])').match(text, end)
                if not tail:
                    continue
                if tail.group(1) == ';':
                    keep(name, AuroraSymbol('prototype', relative))
                    continue
                close: int = matching_close(text, tail.end() - 1, '{', '}')
                if close < 0:
                    continue
                state, todo = body_state(text[tail.end():close - 1])
                keep(name, AuroraSymbol(state, relative, todo))
    return symbols


def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--asm', type=Path, required=True, help='build/<id>/asm of a freshly built tree')
    parser.add_argument('--aurora', type=Path, required=True, help='Aurora checkout')
    parser.add_argument('--out', type=Path, required=True, help='output folder')
    parser.add_argument('--sdk-map', type=Path, default=SDK_MAP)
    parser.add_argument('--set-aside', type=Path, default=SET_ASIDE)
    parser.add_argument('--extra-names', type=Path, default=EXTRA_NAMES,
                        help='names proposed by reading the code, for functions the SDK map leaves unnamed')
    args: argparse.Namespace = parser.parse_args()

    sdk: dict[int, SdkFunction] = load_sdk_map(args.sdk_map)
    extra: dict[int, str] = {int(address, 16): entry['name']
                             for address, entry in json.loads(args.extra_names.read_text(encoding='utf-8')).items()}
    block_start: int = min(sdk)
    block_end: int = max(function.address + function.size for function in sdk.values())
    set_aside: set[str] = set(json.loads(args.set_aside.read_text(encoding='utf-8')))
    addresses, names, raw = scan_assembly(args.asm)
    aurora: dict[str, AuroraSymbol] = scan_aurora(args.aurora)

    def owner(address: int | None) -> str:
        if address is None:
            return DATA
        if address in sdk:
            return sdk[address].library
        return GAME if not block_start <= address < block_end else '?'

    rows: dict[int, Row] = {address: Row(function, names.get(address, function.public_name))
                            for address, function in sdk.items()}
    ambiguous: Counter[str] = Counter()
    for target_name, source_name, source_address, kind in raw:
        candidates: list[int] = [address for address in addresses.get(target_name, ()) if address in sdk]
        if not candidates:
            continue
        if len(candidates) > 1:
            ambiguous[target_name] += 1
            continue
        row: Row = rows[candidates[0]]
        source: str = owner(source_address)
        if source == row.function.library and source_address is not None:
            source = 'internal'
        elif source not in (GAME, DATA) and source_name in set_aside:
            source = f'{source} (set aside)'
        (row.callers if kind == 'call' else row.address_taken)[source] += 1

    def needed_by(row: Row) -> list[str]:
        users: set[str] = set(row.callers) | {key for key in row.address_taken if key != DATA}
        return sorted(user for user in users if user != 'internal' and not user.endswith('(set aside)'))

    args.out.mkdir(parents=True, exist_ok=True)
    summary: dict[str, dict[str, int]] = {}
    with (args.out / 'aurora-coverage.tsv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle, delimiter='\t', lineterminator='\n')
        writer.writerow(['address', 'library', 'name', 'public_name', 'name_source', 'fe10_status', 'needed_by',
                         'calls_game', 'calls_kept_libraries', 'calls_set_aside', 'calls_internal',
                         'pointer_in_data', 'aurora_state', 'aurora_todo', 'aurora_path'])
        for address in sorted(rows):
            row = rows[address]
            users: list[str] = needed_by(row)
            lookup: str = row.function.public_name or extra.get(address, '')
            name_source: str = 'map' if row.function.public_name else 'read' if lookup else ''
            symbol: AuroraSymbol | None = aurora.get(lookup) if lookup else None
            state: str = symbol.state if symbol else 'absent' if lookup else 'unknown'
            kept: int = sum(count for key, count in row.callers.items()
                            if key not in (GAME, 'internal') and not key.endswith('(set aside)'))
            aside: int = sum(count for key, count in row.callers.items() if key.endswith('(set aside)'))
            writer.writerow([f'{address:08X}', row.function.library, row.name, lookup, name_source,
                             row.function.status, ','.join(users), row.callers[GAME], kept, aside,
                             row.callers['internal'], row.address_taken[DATA], state,
                             int(symbol.todo) if symbol else 0, symbol.path if symbol else ''])
            counts: dict[str, int] = summary.setdefault(row.function.library, Counter())
            counts['functions'] += 1
            if users:
                counts['needed'] += 1
                counts[f'needed_{state}'] += 1
    report: dict[str, object] = {
        'asm': str(args.asm), 'aurora': str(args.aurora), 'sdk_functions': len(sdk),
        'aurora_symbols': len(aurora), 'ambiguous_names': dict(ambiguous), 'libraries': summary}
    (args.out / 'summary.json').write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8')

    states: list[str] = ['code', 'constant', 'empty', 'macro', 'prototype', 'absent', 'unknown']
    print(f"{'library':<16}{'fns':>5}{'needed':>8}" + ''.join(f'{state:>11}' for state in states))
    for library in sorted(summary, key=lambda key: -summary[key].get('needed', 0)):
        counts = summary[library]
        print(f"{library:<16}{counts['functions']:>5}{counts.get('needed', 0):>8}"
              + ''.join(f"{counts.get(f'needed_{state}', 0):>11}" for state in states))
    if ambiguous:
        print('ambiguous names skipped:', dict(ambiguous))


if __name__ == '__main__':
    main()
