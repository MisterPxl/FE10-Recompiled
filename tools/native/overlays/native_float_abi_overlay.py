"""Puts the float arguments of bridge and game-to-game calls back at the callee's positions.

The console passes floats in FPRs and the other arguments in GPRs, each class in its own order, so a
declaration such as `void fn_803128AC(f32, f32, f32, void*)` (m2c) calls the SDK's `C_MTXTrans(Mtx, f32, f32, f32)`
correctly there — and the same happens between two game functions when a caller declares parameters in a
different float/int order than the callee's definition. On x64/ARM64 the positions count: the callee would
read arguments from the wrong registers.

For every active declaration of a float-taking bridge or game function (native_float_abi_inventory.py) whose
parameter classes are a permutation of the callee's truth signature, the declaration and the calls of the file
(as well as calls in `.c`/`.cpp` files that include a rewritten `.h` header) are reordered under TARGET_PC: the
n-th float of the declaration goes to the n-th float position of the callee's signature, likewise for the other
arguments. The console text stays in the #else branch.

A file is left unchanged, and reported, when a call has another argument count, sits in a macro, or the file
declares the function twice with different orders.
"""

import argparse
from dataclasses import dataclass, field
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import _paths  # noqa: E402,F401
from _paths import remap_moved_tool_paths  # noqa: E402
from native_float_abi_inventory import (
    CALL,
    DECLARATION,
    DEFINITION,
    FN_NAME,
    NOT_TYPES,
    Signature,
    active_lines,
    bridge_truth,
    classes_of,
    game_truth,
    game_truth_from_texts,
    lot_sources,
    mask_comments,
    overlay_sources,
)

SKIPPED_FOLDERS: frozenset[str] = frozenset({'tu', 'wip', 'equiv'})
NOT_A_TYPE = re.compile(r'->|^\s*[-+]?[\d.]|\(')
INCLUDE = re.compile(r'(?m)^[ \t]*#[ \t]*include[ \t]*"([^"]+)"')


@dataclass
class Report:
    rewritten: dict[str, list[str]] = field(default_factory=dict)
    skipped: dict[str, str] = field(default_factory=dict)


def permutation(declared: str, expected: str) -> list[int]:
    """perm[k] = index of the declared parameter that goes to position k of the callee's signature."""
    positions: dict[str, list[int]] = {kind: [i for i, c in enumerate(declared) if c == kind] for kind in 'FI'}
    used: dict[str, int] = {'F': 0, 'I': 0}
    result: list[int] = []
    for kind in expected:
        result.append(positions[kind][used[kind]])
        used[kind] += 1
    return result


def split_top_level(text: str, masked: str | None = None) -> list[str]:
    scan: str = text if masked is None else masked
    parts: list[str] = []
    depth: int = 0
    start: int = 0
    for index, char in enumerate(scan):
        if char in '([{':
            depth += 1
        elif char in ')]}':
            depth -= 1
        elif char == ',' and depth == 0:
            parts.append(text[start:index])
            start = index + 1
    parts.append(text[start:])
    return parts


def call_end(text: str, open_paren: int) -> int | None:
    depth: int = 0
    for index in range(open_paren, len(text)):
        if text[index] in '([{':
            depth += 1
        elif text[index] in ')]}':
            depth -= 1
            if depth == 0:
                return index
    return None


def line_of(text: str, offset: int) -> int:
    return text.count('\n', 0, offset)


def _float_abi_rewrite(
    text: str,
    truth: dict[str, Signature],
    inherited_orders: dict[str, list[int]] | None = None,
) -> tuple[str, list[str], dict[str, list[int]], str | None]:
    """(new text, rewritten functions, local declaration orders, reason when left unchanged)."""
    inherited: dict[str, list[int]] = inherited_orders or {}
    if 'fn_8' not in text:
        return text, [], {}, None
    if not inherited and not any(m.group(0) in truth for m in FN_NAME.finditer(text)):
        return text, [], {}, None
    masked: str = mask_comments(text)
    active: list[bool] = active_lines(masked)

    definitions: set[int] = set()
    defined_names: set[str] = set()
    for match in DEFINITION.finditer(masked):
        if not active[line_of(masked, match.start('name'))]:
            continue
        if match['head'].split()[-1].strip('*&') in NOT_TYPES:
            continue
        definitions.add(match.start('name'))
        defined_names.add(match['name'])

    local_orders: dict[str, list[int]] = {}
    replacements: list[tuple[int, int, str]] = []
    declarations: set[int] = set()
    touched: set[str] = set()
    for match in DECLARATION.finditer(masked):
        name: str = match['name']
        if name not in truth or not active[line_of(masked, match.start('name'))]:
            continue
        if match['head'].split()[-1].strip('*&') in NOT_TYPES:
            continue
        open_paren: int = match.start('params') - 1
        close: int | None = call_end(masked, open_paren)
        if close is None:
            continue
        params: list[str] = split_top_level(text[open_paren + 1:close], masked[open_paren + 1:close])
        if any(NOT_A_TYPE.search(param) for param in params):
            continue
        declarations.add(match.start('name'))
        classes = classes_of(match['params'])
        expected: str = truth[name].classes
        if classes is None or classes == expected or sorted(classes) != sorted(expected):
            if classes == expected and (name in local_orders or name in inherited):
                return text, [], {}, f'{name}: declared in two orders'
            continue
        order: list[int] = permutation(classes, expected)
        if local_orders.get(name, order) != order or inherited.get(name, order) != order:
            return text, [], {}, f'{name}: declared in two orders'
        local_orders[name] = order
        touched.add(name)
        replacements.append((open_paren + 1, close, ', '.join(params[i].strip() for i in order)))

    orders: dict[str, list[int]] = {**inherited, **local_orders}
    if not orders:
        return text, [], {}, None
    for name in defined_names:
        if name in orders:
            return text, [], {}, f'{name}: defined in file with conflicting declared order'

    for match in CALL.finditer(masked):
        name = match['name']
        if name not in orders or match.start('name') in declarations or match.start('name') in definitions:
            continue
        line: int = line_of(masked, match.start())
        if not active[line]:
            continue
        open_paren = match.end() - 1
        close = call_end(masked, open_paren)
        if close is None:
            return text, [], {}, f'{name}: unbalanced call at line {line + 1}'
        raw_args: str = text[open_paren + 1:close]
        masked_args: str = masked[open_paren + 1:close]
        arguments: list[str] = ([] if not masked_args.strip()
                                else split_top_level(raw_args, masked_args))
        if len(arguments) != len(orders[name]):
            return text, [], {}, f'{name}: call with {len(arguments)} arguments at line {line + 1}'
        stripped: list[str] = [argument.strip() for argument in arguments]
        replacements.append((open_paren + 1, close, ', '.join(stripped[i] for i in orders[name])))
        touched.add(name)

    if not replacements:
        return text, [], local_orders, None

    lines: list[str] = text.split('\n')
    spans: list[tuple[int, int]] = []
    for start, end, _ in replacements:
        first, last = line_of(text, start), line_of(text, end)
        if any(lines[index].rstrip().endswith('\\') for index in range(max(first - 1, 0), last + 1)):
            return text, [], {}, f'call or declaration in a macro at line {first + 1}'
        spans.append((first, last))
    merged: list[list[int]] = []
    for first, last in sorted(spans):
        if merged and first <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], last)
        else:
            merged.append([first, last])
    native: str = text
    for start, end, new in sorted(replacements, reverse=True):
        native = native[:start] + new + native[end:]
    native_lines: list[str] = native.split('\n')
    if len(native_lines) != len(lines):
        return text, [], {}, 'a rewrite changed the line count'
    output: list[str] = []
    cursor: int = 0
    for first, last in merged:
        output.extend(lines[cursor:first])
        output.append('#if TARGET_PC')
        output.extend(native_lines[first:last + 1])
        output.append('#else')
        output.extend(lines[first:last + 1])
        output.append('#endif')
        cursor = last + 1
    output.extend(lines[cursor:])
    return '\n'.join(output), sorted(touched), local_orders, None


def float_abi_source(
    text: str,
    truth: dict[str, Signature],
    inherited_orders: dict[str, list[int]] | None = None,
) -> tuple[str, list[str], str | None]:
    """(new text, rewritten functions, reason when the file is left unchanged)."""
    updated, functions, _, reason = _float_abi_rewrite(text, truth, inherited_orders=inherited_orders)
    return updated, functions, reason


def _resolve_include(relative: Path, include_name: str, known: dict[str, Path]) -> Path | None:
    """Resolve a local `#include \"...\"` against the file's directory, `src/`, or `include/`."""
    candidates: tuple[Path, ...] = (
        relative.parent / include_name,
        Path('src') / include_name,
        Path('include') / include_name,
    )
    for candidate in candidates:
        normalized: str = Path(*candidate.parts).as_posix().lower()
        if normalized in known:
            return known[normalized]
    return None


def _direct_includes(relative: Path, text: str, known: dict[str, Path]) -> list[Path]:
    found: list[Path] = []
    for match in INCLUDE.finditer(text):
        resolved = _resolve_include(relative, match[1], known)
        if resolved is not None:
            found.append(resolved)
    return found


def _inherited_orders_for(
    relative: Path,
    sources: dict[Path, str],
    known: dict[str, Path],
    header_orders: dict[Path, dict[str, list[int]]],
) -> tuple[dict[str, list[int]], str | None]:
    """Collect reordered declaration permutations inherited from included headers."""
    visited: set[Path] = {relative}
    queue: list[Path] = _direct_includes(relative, sources[relative], known)
    inherited: dict[str, list[int]] = {}
    while queue:
        header = queue.pop()
        if header in visited:
            continue
        visited.add(header)
        for name, order in header_orders.get(header, {}).items():
            if inherited.get(name, order) != order:
                return {}, f'{name}: included headers declare two orders'
            inherited[name] = order
        if header in sources:
            queue.extend(_direct_includes(header, sources[header], known))
    return inherited, None


def float_abi_edits(
    tree: Path,
    edits: dict[Path, str],
    report: Report | None = None,
    extra_truth: dict[str, Signature] | None = None,
) -> Report:
    report = report or Report()
    game: Path = tree / 'src/game'
    paths: list[Path] = []
    for path in sorted([*game.rglob('*.c'), *game.rglob('*.cpp'), *game.rglob('*.h')]):
        if SKIPPED_FOLDERS & set(path.relative_to(game).parts[:-1]):
            continue
        paths.append(path)

    sources: dict[Path, str] = {}
    for path in paths:
        relative: Path = path.relative_to(tree)
        sources[relative] = edits.get(relative) or path.read_text(encoding='utf-8')

    bridge: dict[str, Signature] = bridge_truth()
    game_sigs: dict[str, Signature] = game_truth_from_texts(
        {rel.as_posix(): src for rel, src in sources.items()},
        exclude=set(bridge),
    )
    truth: dict[str, Signature] = {**(extra_truth or {}), **game_sigs, **bridge}
    known: dict[str, Path] = {rel.as_posix().lower(): rel for rel in sources}

    header_orders: dict[Path, dict[str, list[int]]] = {}
    for relative in sorted(rel for rel in sources if rel.suffix == '.h'):
        updated, functions, local_orders, reason = _float_abi_rewrite(sources[relative], truth)
        if reason:
            report.skipped[relative.as_posix()] = reason
        elif functions:
            edits[relative] = updated
            report.rewritten[relative.as_posix()] = functions
            if local_orders:
                header_orders[relative] = local_orders

    for relative in sorted(rel for rel in sources if rel.suffix in ('.c', '.cpp')):
        inherited: dict[str, list[int]] = {}
        if header_orders:
            inherited, conflict = _inherited_orders_for(relative, sources, known, header_orders)
            if conflict:
                report.skipped[relative.as_posix()] = conflict
                continue
        updated, functions, _, reason = _float_abi_rewrite(sources[relative], truth, inherited_orders=inherited)
        if reason:
            report.skipped[relative.as_posix()] = reason
        elif functions:
            edits[relative] = updated
            report.rewritten[relative.as_posix()] = functions
    return report


@lru_cache(maxsize=1)
def cached_truth() -> dict[str, Signature]:
    return bridge_truth()


def float_abi_fallback_source(source: str, truth: dict[str, Signature] | None = None) -> str:
    updated, _, reason = float_abi_source(source, cached_truth() if truth is None else truth)
    return source if reason else updated


def main() -> int:
    """Derive a fallback lot whose sources get the same rewrite, recompiling only the changed objects."""
    from native_gx_fallbacks import copy_lot
    from native_resource_fallbacks import defined_symbols, native_command

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-lot', type=Path, required=True)
    parser.add_argument('--lot', type=Path, required=True, help='new lot directory (must not exist)')
    parser.add_argument('--native-port-overlay', type=Path, required=True,
                        help='native-overlay.json of the native source compile')
    args = parser.parse_args()
    root: Path = Path(__file__).resolve().parents[3]
    old: Path = args.source_lot.resolve()
    new: Path = args.lot.resolve()
    overlay: Path = args.native_port_overlay.resolve(strict=True)
    if new.exists():
        parser.error(f'{new} already exists, use a fresh lot name')
    if not new.is_relative_to(root / '.local/native-fallbacks'):
        parser.error('--lot must be under .local/native-fallbacks')
    copy_lot(old, new)
    manifest: list[dict] = json.loads((new / 'manifest.json').read_text(encoding='utf-8'))
    commands: list[dict] = json.loads((new / 'compile_commands.json').read_text(encoding='utf-8'))
    bridge: dict[str, Signature] = cached_truth()
    all_sources: list[tuple[Path, Path]] = lot_sources(old)
    if (overlay.parent / 'units.tsv').is_file():
        all_sources = [*overlay_sources(overlay.parent), *all_sources]
    game_sigs: dict[str, Signature] = game_truth(all_sources, exclude=set(bridge))
    truth: dict[str, Signature] = {**game_sigs, **bridge}
    report: list[dict] = []
    for entry in manifest:
        if entry.get('status') != 'ok':
            continue
        name: str = entry['name']
        source = Path(entry['source'])
        text: str = source.read_text(encoding='utf-8')
        updated, functions, reason = float_abi_source(text, truth)
        if reason:
            report.append({'name': name, 'skipped': reason})
            continue
        if not functions:
            continue
        patched: Path = source if source.is_relative_to(new / 'src/native') else (
            new / 'src/native' / source.relative_to(new / 'src'))
        patched.parent.mkdir(parents=True, exist_ok=True)
        patched.write_text(updated, encoding='utf-8', newline='\n')
        command: list[str] = (remap_moved_tool_paths(entry['command']) if '-ivfsoverlay' in entry['command']
                              else native_command(entry['command'], patched, overlay))
        command = [str(patched) if part == str(source) else part for part in command]
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace')
        Path(entry['log']).write_text(result.stdout + result.stderr, encoding='utf-8')
        exports: dict[str, str] = defined_symbols(Path(entry['object'])) if result.returncode == 0 else {}
        ok: bool = exports.get(name) in ('T', 'W')
        for unit in commands:
            if unit['file'] == str(source):
                unit.update(file=str(patched), arguments=command)
        entry.update(source=str(patched), command=command, status='ok' if ok else 'compile_error')
        report.append({'name': name, 'functions': functions, 'compile': result.returncode,
                       'exported': exports.get(name)})
        if result.returncode:
            print(result.stdout + result.stderr)
    (new / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (new / 'compile_commands.json').write_text(json.dumps(commands, indent=2) + '\n', encoding='utf-8')
    (new / 'float-abi.json').write_text(json.dumps({'source_lot': old.name, 'lot': new.name,
                                                    'native_port_overlay': str(overlay), 'rewritten': report},
                                                   indent=2) + '\n', encoding='utf-8')
    for row in report:
        print(row)
    return 0 if all(row.get('compile', 0) == 0 and row.get('exported', 'T') in ('T', 'W') for row in report) else 1


if __name__ == '__main__':
    sys.exit(main())
