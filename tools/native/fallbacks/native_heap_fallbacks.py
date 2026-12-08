"""Native version of the game heap fallback fn_800787E4 (pop the top heap), and a fallback lot derived with it.

fn_800787E4 is precompiled from the workshop source rJ_800799AC/equiv/fn_800787E4.cpp, which declares
Block and Heap with host pointers: on x64, Heap::below at 0x10 is read as 8 bytes and Heap::size at 0x28.
The compiled heap functions (fn_80077F98.cpp, fn_800785FC.cpp, fn_80079088.cpp) keep the Wii layout
with 32-bit window links under TARGET_PC, and lock the shared Windows heap lock. Under TARGET_PC the
fallback takes the same declarations and lock; the workshop text stays in the #else branches.

native_fallbacks.py applies heap_fallback_sources() when it builds a lot. This script derives a lot from an
existing one: it copies the lot, rewrites this source and recompiles its object with the flags
native_fallbacks.py gives the sources it adapts.
"""

import argparse
from collections.abc import Callable
import json
from pathlib import Path
import subprocess
import sys

ROOT: Path = Path(__file__).resolve().parents[3]
TREE: Path = ROOT / '.local/retarget/rd-rev1'
HEAP_RELATIVE: Path = Path('src/game/rJ_800799AC/fn_80077F98.cpp')
TREE_HEAP: Path = TREE / HEAP_RELATIVE
NAME: str = 'fn_800787E4'
INCLUDE: str = '#include "game/rJ_800799AC/types.h"\n'
CONSOLE_START: str = 'struct Block {\n'
CONSOLE_END: str = '    u32 v2C;      /* 0x2C */\n};\n'
LOCKS: tuple[tuple[str, str], ...] = (
    ('    fn_8031DD44(lbl_803CD8A8 + 4);\n', '    fe10_native_game_heap_lock();\n'),
    ('    fn_8031DE20(lbl_803CD8A8 + 4);\n', '    fe10_native_game_heap_unlock();\n'),
)
MARKER: str = '#include "windows_arenas.h"'


def native_layout(tree_heap: Path = TREE_HEAP) -> str:
    """The TARGET_PC Block and Heap declarations of the compiled heap source."""
    text: str = tree_heap.read_text(encoding='utf-8')
    start: int = text.index('#if TARGET_PC\n') + len('#if TARGET_PC\n')
    end: int = text.index('#else\n', start)
    layout: str = text[start:end]
    if 'FE10_P32(Block) prev;' not in layout or 'FE10_P32(Heap) below;' not in layout:
        raise ValueError(f'{tree_heap}: the first TARGET_PC block is no longer the heap layout')
    return layout


def heap_fallback_source(source: str, tree: Path = TREE) -> str:
    if source.count(INCLUDE) != 1 or source.count(CONSOLE_START) != 1 or source.count(CONSOLE_END) != 1:
        raise ValueError(f'{NAME}: heap fallback edit no longer applies to the Block/Heap declarations')
    start: int = source.index(CONSOLE_START)
    end: int = source.index(CONSOLE_END) + len(CONSOLE_END)
    console: str = source[start:end]
    result: str = (source[:start] + '#if TARGET_PC\n' + native_layout(tree / HEAP_RELATIVE) + '#else\n' + console + '#endif\n'
                   + source[end:])
    for console_lock, native_lock in LOCKS:
        body: int = result.index(f'void {NAME}(void) {{')
        if result.count(console_lock, body) != 1:
            raise ValueError(f'{NAME}: heap fallback edit no longer applies to {console_lock.strip()!r}')
        result = result[:body] + result[body:].replace(
            console_lock, f'#if TARGET_PC\n{native_lock}#else\n{console_lock}#endif\n')
    return result.replace(INCLUDE, f'{INCLUDE}#if TARGET_PC\n{MARKER}\n#endif\n', 1)


def heap_fallback_sources(tree: Path = TREE) -> dict[str, Callable[[str], str]]:
    return {NAME: (lambda source, tree=tree: heap_fallback_source(source, tree))}


def main() -> int:
    from native_gx_fallbacks import copy_lot
    from native_resource_fallbacks import defined_symbols, native_command, undefined_symbols

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-lot', type=Path, required=True)
    parser.add_argument('--lot', type=Path, required=True, help='new lot directory (must not exist)')
    parser.add_argument('--native-port-overlay', type=Path, required=True,
                        help='native-overlay.json of the native source compile')
    args = parser.parse_args()
    old: Path = args.source_lot.resolve()
    new: Path = args.lot.resolve()
    overlay: Path = args.native_port_overlay.resolve(strict=True)
    if new.exists():
        parser.error(f'{new} already exists, use a fresh lot name')
    if not new.is_relative_to(ROOT / '.local/native-fallbacks'):
        parser.error('--lot must be under .local/native-fallbacks')
    copy_lot(old, new)
    manifest: list[dict] = json.loads((new / 'manifest.json').read_text(encoding='utf-8'))
    commands: list[dict] = json.loads((new / 'compile_commands.json').read_text(encoding='utf-8'))
    entries: list[dict] = [entry for entry in manifest if entry['name'] == NAME]
    if len(entries) != 1:
        raise SystemExit(f'the source lot has {len(entries)} entries for {NAME}')
    entry: dict = entries[0]
    source = Path(entry['source'])
    text: str = source.read_text(encoding='utf-8')
    if MARKER in text:
        raise SystemExit(f'{NAME}: the source lot already has the native version')
    patched: Path = new / 'src/native' / source.relative_to(new / 'src')
    patched.parent.mkdir(parents=True, exist_ok=True)
    patched.write_text(heap_fallback_source(text), encoding='utf-8', newline='\n')
    command: list[str] = native_command(entry['command'], patched, overlay)
    result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace')
    Path(entry['log']).write_text(result.stdout + result.stderr, encoding='utf-8')
    obj = Path(entry['object'])
    exports: dict[str, str] = defined_symbols(obj) if result.returncode == 0 else {}
    console_lock: bool = bool(exports) and 'fn_8031DD44' in undefined_symbols(obj)
    ok: bool = exports.get(NAME) in ('T', 'W') and not console_lock
    for unit in commands:
        if unit['file'] == str(source):
            unit.update(file=str(patched), arguments=command)
    entry.update(source=str(patched), command=command, native_port_overlay=str(overlay),
                 status='ok' if ok else 'compile_error', heap_lot=old.name,
                 extra_symbols=sorted(set(exports) - {NAME}))
    (new / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (new / 'compile_commands.json').write_text(json.dumps(commands, indent=2) + '\n', encoding='utf-8')
    report: dict = {'source_lot': old.name, 'lot': new.name, 'native_port_overlay': str(overlay),
                    'name': NAME, 'compile': result.returncode, 'exported': exports.get(NAME),
                    'console_lock': console_lock}
    (new / 'heap.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f"{NAME}: compile {result.returncode}, exported {exports.get(NAME)}, console lock {console_lock}")
    if result.returncode:
        print(result.stdout + result.stderr)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
