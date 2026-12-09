"""Inventory of float ABI mismatches in bridge and game-to-game function declarations.

On the Wii (PowerPC EABI) floating-point arguments go in FPRs and the others in GPRs, each class numbered on
its own: `fn_803128AC(f32 x, f32 y, f32 z, Mtx m)` and the SDK's `C_MTXTrans(Mtx m, f32 x, f32 y, f32 z)` are the
same call there, and m2c often writes the floats first. On x64/ARM64 every argument has a position: the callee
then receives arguments in the wrong registers. The same holds for unprototyped C declarations
(`M2C_UNK fn_8031292C();`), whose float arguments are also promoted to double.

Bridge truth is the signature the bridge exports (exports.def: Aurora's header for `fn_X=Name`, or the bridge's
own definition for a plain `fn_X`). Game-to-game truth is the active external definition of each `fn_80XXXXXX`
function across the scanned game sources (native compile units and fallback lots). Declarations of undefined game
functions that disagree on float parameter classes across files are also reported.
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
NON_CODE = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*[\s\S]*?\*/')
DECLARATION = re.compile(
    r'(?m)^(?![ \t]*#)[^\n]*?(?<![\w.>])(?P<head>(?:[A-Za-z_][\w:<>]*[ \t*&]+)+?)\**[ \t]*(?P<name>fn_8[0-9A-F]{7})\s*\((?P<params>[^()]*)\)\s*;')
DEFINITION = re.compile(
    r'(?m)^(?![ \t]*#)[^\n]*?(?<![\w.>])(?P<head>(?:[A-Za-z_][\w:<>]*[ \t*&]+)+?)\**[ \t]*(?P<name>fn_8[0-9A-F]{7})\s*\((?P<params>[^()]*)\)\s*\{')
NOT_TYPES: frozenset[str] = frozenset({
    'return', 'else', 'case', 'do', 'goto', 'throw', 'new', 'delete', 'sizeof',
    'if', 'while', 'for', 'switch',
})
CALL = re.compile(r'(?<![\w.>])(?P<name>fn_8[0-9A-F]{7})\s*\(')
SKIPPED_FOLDERS: frozenset[str] = frozenset({'tu', 'wip', 'equiv'})


@dataclass(frozen=True)
class Signature:
    classes: str  # one letter per parameter: F float, I other
    text: str


@dataclass(frozen=True)
class GameDefinition:
    signature: Signature
    file: str
    line: int


def mask_comments(text: str) -> str:
    """Replace comments and non-\"C\" literals with spaces, preserving newlines and character offsets."""
    def replace(match: re.Match[str]) -> str:
        token: str = match.group(0)
        if token == '"C"':
            return token
        return re.sub(r'[^\n]', ' ', token)

    return NON_CODE.sub(replace, text)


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
        result.append('F' if FLOAT.search(param) and '*' not in param and '[' not in param and '&' not in param else 'I')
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


FN_NAME = re.compile(r'\bfn_8[0-9A-F]{7}\b')


def tree_sources(tree: Path) -> list[tuple[Path, Path]]:
    """All .c/.cpp/.h files under `tree`, excluding skipped scratch folders."""
    sources: list[tuple[Path, Path]] = []
    for path in sorted([*tree.rglob('*.c'), *tree.rglob('*.cpp'), *tree.rglob('*.h')]):
        if SKIPPED_FOLDERS & set(path.relative_to(tree).parts[:-1]):
            continue
        sources.append((path, path))
    return sources


def extract_definitions(text: str, filename: str,
                        exclude: set[str] | frozenset[str] = frozenset()) -> list[tuple[str, GameDefinition]]:
    """Active external `fn_80XXXXXX` definitions in a single source text."""
    if 'fn_8' not in text:
        return []
    stripped: str = mask_comments(text)
    active: list[bool] = active_lines(stripped)
    found: list[tuple[str, GameDefinition]] = []
    for match in DEFINITION.finditer(stripped):
        name: str = match['name']
        if name in exclude:
            continue
        line_idx: int = stripped.count('\n', 0, match.start('name'))
        if not active[line_idx]:
            continue
        prefix: str = match.group(0)[:match.start('name') - match.start()]
        if re.search(r'\b(static|inline)\b', prefix):
            continue
        if match['head'].split()[-1].strip('*&') in NOT_TYPES:
            continue
        if re.search(r'->|\(', match['params']):
            continue
        if any(re.match(r'\s*[-+]?[\d.]', param) for param in match['params'].split(',')):
            continue
        classes = classes_of(match['params'])
        if classes is None:
            continue
        sig = Signature(classes, f'{name}({" ".join(match["params"].split())})')
        found.append((name, GameDefinition(sig, filename, line_idx + 1)))
    return found


def game_definitions_from_texts(
    texts: dict[str, str],
    exclude: set[str] | frozenset[str] = frozenset(),
) -> tuple[dict[str, GameDefinition], dict[str, list[GameDefinition]]]:
    """(unambiguous definitions, conflicting definitions) across in-memory source texts."""
    defs: dict[str, GameDefinition] = {}
    conflicts: dict[str, list[GameDefinition]] = {}
    for filename, text in texts.items():
        if not filename.endswith(('.c', '.cpp')):
            continue
        for name, defn in extract_definitions(text, filename, exclude=exclude):
            if name in conflicts:
                conflicts[name].append(defn)
                continue
            existing = defs.get(name)
            if existing is None:
                defs[name] = defn
            elif existing.signature.classes != defn.signature.classes:
                conflicts[name] = [existing, defn]
                del defs[name]
    return defs, conflicts


def game_definitions(
    sources: list[tuple[Path, Path]],
    exclude: set[str] | frozenset[str] = frozenset(),
) -> tuple[dict[str, GameDefinition], dict[str, list[GameDefinition]]]:
    """(unambiguous definitions, conflicting definitions) across source files."""
    texts: dict[str, str] = {}
    for shown, read in sources:
        if shown.suffix not in ('.c', '.cpp'):
            continue
        try:
            texts[shown.as_posix()] = read.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
    return game_definitions_from_texts(texts, exclude=exclude)


def game_truth_from_texts(
    texts: dict[str, str],
    exclude: set[str] | frozenset[str] = frozenset(),
) -> dict[str, Signature]:
    """Unambiguous game function definitions with at least one float parameter."""
    defs, _ = game_definitions_from_texts(texts, exclude=exclude)
    return {name: defn.signature for name, defn in defs.items() if 'F' in defn.signature.classes}


def game_truth(
    sources: list[tuple[Path, Path]],
    exclude: set[str] | frozenset[str] = frozenset(),
) -> dict[str, Signature]:
    """Unambiguous game function definitions with at least one float parameter."""
    defs, _ = game_definitions(sources, exclude=exclude)
    return {name: defn.signature for name, defn in defs.items() if 'F' in defn.signature.classes}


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


def _active_declarations(stripped: str, active: list[bool]) -> list[tuple[re.Match[str], int, str | None]]:
    """Return (match, line_number, classes) for every valid active declaration in `stripped`."""
    results: list[tuple[re.Match[str], int, str | None]] = []
    for match in DECLARATION.finditer(stripped):
        if match['head'].split()[-1].strip('*&') in NOT_TYPES:
            continue
        line_idx: int = stripped.count('\n', 0, match.start('name'))
        if not active[line_idx] or re.search(r'->|\(', match['params']):
            continue
        if any(re.match(r'\s*[-+]?[\d.]', param) for param in match['params'].split(',')):
            continue
        results.append((match, line_idx + 1, classes_of(match['params'])))
    return results


def inventory(sources: list[tuple[Path, Path]], truth: dict[str, Signature]) -> list[dict]:
    rows: list[dict] = []
    for shown, read in sources:
        try:
            text: str = read.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        if 'fn_8' not in text or not any(m.group(0) in truth for m in FN_NAME.finditer(text)):
            continue
        stripped: str = mask_comments(text)
        active: list[bool] = active_lines(stripped)
        decls = _active_declarations(stripped, active)
        prototyped: set[str] = {match['name'] for match, _, classes in decls
                                if match['name'] in truth and classes}
        for match, line, classes in decls:
            name: str = match['name']
            if name not in truth:
                continue
            expected: Signature = truth[name]
            if classes == expected.classes:
                continue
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


def game_inventory(
    sources: list[tuple[Path, Path]],
    exclude: set[str] | frozenset[str] = frozenset(),
) -> dict:
    """Inventory game-to-game float ABI mismatches, definition conflicts, and undefined-function declaration conflicts."""
    defs, conflicts = game_definitions(sources, exclude=exclude)
    float_truth: dict[str, Signature] = {
        name: defn.signature for name, defn in defs.items() if 'F' in defn.signature.classes
    }
    mismatches: list[dict] = inventory(sources, float_truth)
    for row in mismatches:
        defn = defs[row['function']]
        row['defined_in'] = defn.file
        row['defined_line'] = defn.line

    non_float_defs: dict[str, GameDefinition] = {
        name: defn for name, defn in defs.items() if 'F' not in defn.signature.classes
    }
    undefined_decls: dict[str, list[dict]] = defaultdict(list)
    for shown, read in sources:
        try:
            text: str = read.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        if 'fn_8' not in text:
            continue
        stripped: str = mask_comments(text)
        active: list[bool] = active_lines(stripped)
        decls = _active_declarations(stripped, active)
        prototyped: set[str] = {match['name'] for match, _, classes in decls if classes}
        for match, line, classes in decls:
            name: str = match['name']
            if name in exclude or name in float_truth or name in conflicts:
                continue
            if name in non_float_defs:
                if classes is not None and 'F' in classes:
                    defn = non_float_defs[name]
                    mismatches.append({
                        'function': name,
                        'file': shown.as_posix(),
                        'line': line,
                        'declared': ' '.join(match['params'].split()),
                        'declared_classes': classes,
                        'expected': defn.signature.text,
                        'expected_classes': defn.signature.classes,
                        'kind': 'arity_or_classes',
                        'call_arities': [],
                        'defined_in': defn.file,
                        'defined_line': defn.line,
                    })
                continue
            if classes is None and name in prototyped:
                continue
            undefined_decls[name].append({
                'file': shown.as_posix(),
                'line': line,
                'declared': ' '.join(match['params'].split()),
                'declared_classes': classes,
            })

    conflicting_declarations: dict[str, list[dict]] = {}
    for name, entries in sorted(undefined_decls.items()):
        distinct: set[str | None] = {entry['declared_classes'] for entry in entries}
        if len(distinct) > 1 and any(c is not None and 'F' in c for c in distinct):
            conflicting_declarations[name] = entries

    float_conflicts: dict[str, list[dict]] = {
        name: [
            {'signature': d.signature.text, 'classes': d.signature.classes, 'file': d.file, 'line': d.line}
            for d in items
        ]
        for name, items in sorted(conflicts.items())
        if any('F' in d.signature.classes for d in items)
    }

    return {
        'game_functions_with_floats': {
            name: {
                'signature': defs[name].signature.text,
                'classes': defs[name].signature.classes,
                'file': defs[name].file,
                'line': defs[name].line,
            }
            for name in sorted(float_truth)
        },
        'mismatches': mismatches,
        'definition_conflicts': float_conflicts,
        'conflicting_declarations': conflicting_declarations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, help='native compile directory')
    parser.add_argument('--fallbacks', type=Path, help='fallback lot')
    parser.add_argument('--tree', type=Path, help='source tree directory to scan directly')
    parser.add_argument('--scope', choices=('all', 'bridge', 'game'), default='all',
                        help='which call sites to inventory (default: all)')
    parser.add_argument('--report', type=Path, required=True, help='new report directory')
    args = parser.parse_args()
    if args.tree is None and (args.sources is None or args.fallbacks is None):
        parser.error('pass either --tree or both --sources and --fallbacks')

    sources: list[tuple[Path, Path]] = []
    if args.tree is not None:
        sources.extend(tree_sources(args.tree.resolve()))
    if args.sources is not None:
        sources.extend(overlay_sources(args.sources.resolve()))
    if args.fallbacks is not None:
        sources.extend(lot_sources(args.fallbacks.resolve()))

    report: Path = args.report.resolve()
    report.mkdir(parents=True, exist_ok=False)

    bridge = bridge_truth()
    bridge_rows: list[dict] = inventory(sources, bridge) if args.scope in ('all', 'bridge') else []
    game_report: dict = (game_inventory(sources, exclude=set(bridge))
                         if args.scope in ('all', 'game')
                         else {'game_functions_with_floats': {}, 'mismatches': [],
                               'definition_conflicts': {}, 'conflicting_declarations': {}})

    (report / 'inventory.json').write_text(json.dumps({
        'bridge_functions_with_floats': {name: signature.text for name, signature in sorted(bridge.items())},
        'mismatches': bridge_rows,
        'game_functions_with_floats': game_report['game_functions_with_floats'],
        'game_mismatches': game_report['mismatches'],
        'game_definition_conflicts': game_report['definition_conflicts'],
        'game_conflicting_declarations': game_report['conflicting_declarations'],
    }, indent=2) + '\n', encoding='utf-8')

    if args.scope in ('all', 'bridge'):
        by_function: dict[str, list[dict]] = defaultdict(list)
        for row in bridge_rows:
            by_function[row['function']].append(row)
        kinds: dict[str, int] = defaultdict(int)
        for row in bridge_rows:
            kinds[row['kind']] += 1
        print(f'{len(bridge)} bridge functions with float parameters; {len(bridge_rows)} mismatching declarations '
              f'in {len({row["file"] for row in bridge_rows})} files, {len(by_function)} functions: {dict(kinds)}')
        for name, items in sorted(by_function.items()):
            print(f'  [bridge] {name} {bridge[name].text}: {len(items)} '
                  f'({", ".join(sorted({item["kind"] for item in items}))})')

    if args.scope in ('all', 'game'):
        game_rows: list[dict] = game_report['mismatches']
        by_game: dict[str, list[dict]] = defaultdict(list)
        for row in game_rows:
            by_game[row['function']].append(row)
        game_kinds: dict[str, int] = defaultdict(int)
        for row in game_rows:
            game_kinds[row['kind']] += 1
        print(f'{len(game_report["game_functions_with_floats"])} game functions with float parameters; '
              f'{len(game_rows)} mismatching declarations in {len({row["file"] for row in game_rows})} files, '
              f'{len(by_game)} functions: {dict(game_kinds)}')
        for name, items in sorted(by_game.items()):
            print(f'  [game] {name} {items[0]["expected"]}: {len(items)} '
                  f'({", ".join(sorted({item["kind"] for item in items}))})')
        if game_report['definition_conflicts']:
            print(f'{len(game_report["definition_conflicts"])} game functions with conflicting float definitions:')
            for name, items in sorted(game_report['definition_conflicts'].items()):
                sigs = ', '.join(f'{d["classes"]} ({d["file"]}:{d["line"]})' for d in items)
                print(f'  [def-conflict] {name}: {sigs}')
        if game_report['conflicting_declarations']:
            print(f'{len(game_report["conflicting_declarations"])} undefined game functions with conflicting float '
                  f'declarations:')
            for name, items in sorted(game_report['conflicting_declarations'].items()):
                classes_set = ', '.join(sorted({str(d['declared_classes']) for d in items}))
                print(f'  [decl-conflict] {name}: {len(items)} declarations ({classes_set})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
