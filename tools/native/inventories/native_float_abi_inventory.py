"""Inventory of the game's declarations of bridge functions whose float arguments sit at other positions.

On the Wii (PowerPC EABI) floating-point arguments go in FPRs and the others in GPRs, each class numbered on
its own: `fn_803128AC(f32 x, f32 y, f32 z, Mtx m)` and the SDK's `C_MTXTrans(Mtx m, f32 x, f32 y, f32 z)` are the
same call there, and m2c often writes the floats first. On x64 every argument has a position: the bridge then
receives the matrix pointer in the wrong register. The same holds for unprototyped C declarations
(`M2C_UNK fn_8031292C();`), whose float arguments are also promoted to double.

The truth is the signature the bridge exports (exports.def: Aurora's header for `fn_X=Name`, or the bridge's own
definition for a plain `fn_X`). The declarations are read from the sources of a native compile, with its overlay
applied, and from the sources of a fallback lot. Only functions with at least one float parameter are compared.
"""

import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

ROOT: Path = Path(__file__).resolve().parents[3]
BRIDGE: Path = ROOT / 'native-port/aurora'
AURORA_INCLUDE: Path = ROOT / '.local/references/aurora/include'
EXPORT = re.compile(r'^\s*(fn_8[0-9A-F]{7})(?:=(\w+))?\s*$', re.M)
FLOAT = re.compile(r'\b(f32|f64|float|double)\b')
DECLARATION = re.compile(
    r'(?m)^(?![ \t]*#)[^\n]*?(?<![\w.>])(?P<head>(?:[A-Za-z_][\w:<>]*[ \t*&]+)+?)\**[ \t]*(?P<name>fn_8[0-9A-F]{7})\s*\((?P<params>[^()]*)\)\s*;')
NOT_TYPES: frozenset[str] = frozenset({'return', 'else', 'case', 'do', 'goto', 'throw', 'new', 'delete', 'sizeof'})
CALL = re.compile(r'(?<![\w.>])(?P<name>fn_8[0-9A-F]{7})\s*\(')


@dataclass(frozen=True)
class Signature:
    classes: str  # one letter per parameter: F float, I other
    text: str


def classes_of(params: str) -> str | None:
    """F/I for each parameter; None when the list is unknown (empty in C, or variadic)."""
    params = re.sub(r'/\*.*?\*/', '', params).strip()
    if params in ('void', ''):
        return '' if params == 'void' else None
    result: list[str] = []
    for param in params.split(','):
        param = param.strip()
        if param == '...':
            return None
        result.append('F' if FLOAT.search(param) and '*' not in param and '[' not in param else 'I')
    return ''.join(result)


def active_lines(text: str) -> list[bool]:
    """Whether each line is code that TARGET_PC compiles (directives themselves count as inactive)."""
    stack: list[tuple[bool, bool]] = []  # (active, flips at #else)
    result: list[bool] = []
    for line in text.split('\n'):
        directive = re.match(r'\s*#\s*(\w+)\s*(.*)', line)
        parent: bool = stack[-1][0] if stack else True
        if directive and directive[1] in ('if', 'ifdef', 'ifndef'):
            condition = directive[2].strip()
            if directive[1] == 'if' and re.fullmatch(r'TARGET_PC', condition):
                stack.append((parent, True))
            elif directive[1] == 'if' and re.fullmatch(r'!\s*TARGET_PC', condition):
                stack.append((False, True))
            else:
                stack.append((parent, False))
            result.append(False)
            continue
        if directive and directive[1] in ('else', 'elif') and stack:
            active, flips = stack[-1]
            grand: bool = stack[-2][0] if len(stack) > 1 else True
            stack[-1] = ((grand and not active) if flips else active, flips)
            result.append(False)
            continue
        if directive and directive[1] == 'endif' and stack:
            stack.pop()
            result.append(False)
            continue
        result.append(parent)
    return result


def bridge_truth() -> dict[str, Signature]:
    exports: dict[str, str | None] = {name: alias for name, alias in EXPORT.findall(
        (BRIDGE / 'exports.def').read_text(encoding='utf-8'))}
    headers: str = '\n'.join(path.read_text(encoding='utf-8', errors='replace')
                             for path in AURORA_INCLUDE.rglob('*.h'))
    own: str = '\n'.join(path.read_text(encoding='utf-8') for path in BRIDGE.glob('*.c'))
    truth: dict[str, Signature] = {}
    for name, alias in exports.items():
        target, text = (alias, headers) if alias else (name, own)
        match = re.search(rf'\b{target}\s*\(([^()]*)\)\s*[;{{]', text)
        if not match:
            continue
        classes = classes_of(match[1])
        if classes is not None and 'F' in classes:
            truth[name] = Signature(classes, f'{target}({" ".join(match[1].split())})')
    return truth


def overlay_sources(compile_dir: Path) -> list[tuple[Path, Path]]:
    """(path as compiled, path read) for the compile's units and the headers of its overlay."""
    roots: list[dict] = json.loads((compile_dir / 'native-overlay.json').read_bytes())['roots']
    overlay: dict[str, Path] = {Path(row['name']).as_posix().lower(): Path(row['external-contents']) for row in roots}
    tree: Path = Path(roots[0]['name'].split('/src/')[0]) if roots else ROOT / '.local/retarget/rd-rev1'
    units: list[str] = [line.split('\t')[1] for line in
                        (compile_dir / 'units.tsv').read_text(encoding='utf-8').splitlines()[1:] if '\t' in line]
    files: dict[str, tuple[Path, Path]] = {}
    for unit in units:
        path = tree / unit
        files[path.as_posix().lower()] = (path, overlay.get(path.as_posix().lower(), path))
    for header in [*(tree / 'include').rglob('*.h'), *(tree / 'src').rglob('*.h'), *(ROOT / 'native-port').glob('*.h')]:
        files.setdefault(header.as_posix().lower(), (header, overlay.get(header.as_posix().lower(), header)))
    return list(files.values())


def lot_sources(lot: Path) -> list[tuple[Path, Path]]:
    manifest: list[dict] = json.loads((lot / 'manifest.json').read_bytes())
    return [(Path(entry['source']), Path(entry['source'])) for entry in manifest if entry.get('status') == 'ok']


def call_arguments(text: str, start: int) -> list[str] | None:
    depth, current, arguments = 0, [], []
    for index in range(start, len(text)):
        char = text[index]
        if char in '([{':
            depth += 1
            if depth == 1:
                continue
        elif char in ')]}':
            depth -= 1
            if depth == 0:
                arguments.append(''.join(current).strip())
                return [argument for argument in arguments if argument] if any(arguments) else []
        elif char == ',' and depth == 1:
            arguments.append(''.join(current).strip())
            current = []
            continue
        if depth >= 1:
            current.append(char)
    return None


def inventory(sources: list[tuple[Path, Path]], truth: dict[str, Signature]) -> list[dict]:
    rows: list[dict] = []
    for shown, read in sources:
        try:
            text: str = read.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        if not any(name in text for name in truth):
            continue
        stripped: str = re.sub(r'//[^\n]*', '', text)
        active: list[bool] = active_lines(stripped)
        prototyped: set[str] = {match['name'] for match in DECLARATION.finditer(stripped)
                                if match['name'] in truth and classes_of(match['params'])
                                and active[stripped.count('\n', 0, match.start('name'))]}
        for match in DECLARATION.finditer(stripped):
            name: str = match['name']
            if name not in truth or match['head'].split()[-1].strip('*&') in NOT_TYPES:
                continue
            if not active[stripped.count('\n', 0, match.start('name'))] or re.search(r'->|\(', match['params']):
                continue
            if any(re.match(r'\s*[-+]?[\d.]', param) for param in match['params'].split(',')):
                continue
            classes = classes_of(match['params'])
            expected: Signature = truth[name]
            if classes == expected.classes:
                continue
            line: int = stripped.count('\n', 0, match.start('name')) + 1
            if classes is None and name in prototyped:
                continue  # C keeps the prototype across another `fn_X();`
            calls: list[int] = []
            if classes is None:
                calls = sorted({len(arguments) for call in CALL.finditer(stripped) if call['name'] == name
                                and call.start() != match.start('name')
                                and (arguments := call_arguments(stripped, call.end() - 1)) is not None})
            rows.append({'function': name, 'file': shown.as_posix(), 'line': line,
                         'declared': ' '.join(match['params'].split()), 'declared_classes': classes,
                         'expected': expected.text, 'expected_classes': expected.classes,
                         'kind': 'unprototyped' if classes is None else
                                 'order' if classes is not None and sorted(classes) == sorted(expected.classes)
                                 else 'arity_or_classes',
                         'call_arities': calls})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True, help='native compile directory')
    parser.add_argument('--fallbacks', type=Path, required=True, help='fallback lot')
    parser.add_argument('--report', type=Path, required=True, help='new report directory')
    args = parser.parse_args()
    report: Path = args.report.resolve()
    report.mkdir(parents=True, exist_ok=False)
    truth = bridge_truth()
    rows = inventory([*overlay_sources(args.sources.resolve()), *lot_sources(args.fallbacks.resolve())], truth)
    by_function: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_function[row['function']].append(row)
    (report / 'inventory.json').write_text(json.dumps({
        'bridge_functions_with_floats': {name: signature.text for name, signature in sorted(truth.items())},
        'mismatches': rows}, indent=2) + '\n', encoding='utf-8')
    kinds: dict[str, int] = defaultdict(int)
    for row in rows:
        kinds[row['kind']] += 1
    print(f'{len(truth)} bridge functions with float parameters; {len(rows)} mismatching declarations '
          f'in {len({row["file"] for row in rows})} files, {len(by_function)} functions: {dict(kinds)}')
    for name, items in sorted(by_function.items()):
        print(f'{name} {truth[name].text}: {len(items)} ({", ".join(sorted({item["kind"] for item in items}))})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
