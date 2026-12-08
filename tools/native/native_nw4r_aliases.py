"""Link names between the game's objects and the native nw4r objects.

Forward: the game calls nw4r by its DOL names (fn_802AEFEC for the SoundArchivePlayer constructor). units.json
renames them to CodeWarrior names (__ct__Q34nw4r3snd18SoundArchivePlayerFv), which native_cw_names.py reads into
the text llvm-cxxfilt gives the Itanium names clang emits; a name is aliased only to a symbol that a native nw4r
object defines with the same text. Constructors and destructors take the complete-object variant (C1, D1). The
SoundArchivePlayer of FE10 has no unit: its names come from symbols.txt (0x802AEFEC-0x802B1510).

Reverse: what the nw4r and audio SDK objects leave undefined and no object defines (an OS or MTX function the
game provides under its DOL name) is aliased to that DOL name, when a rename of units.json names it and the
game's objects define it.

Vtables are never aliased: the Wii and native layouts differ. Names that cannot be read or matched are listed in
the report, never guessed. The aliases are /alternatename: directives, used by lld only when nothing defines the
name itself.
"""

import json
from pathlib import Path
import re
import subprocess

from native_cw_names import demangle
from native_nw4r_overlay import NW4R_UNIT_PREFIXES
from native_nw4r_sap_approximation import SAP_RANGE


def nw4r_renames(tree: Path) -> dict[str, str]:
    units = json.loads((tree / 'config/RFEE01/units.json').read_text(encoding='utf-8'))['units']
    renames: dict[str, str] = {}
    for unit in units:
        if unit['name'].startswith(NW4R_UNIT_PREFIXES):
            renames.update(unit.get('renames') or {})
    low, high = SAP_RANGE
    for line in (tree / 'config/RFEE01/symbols.txt').read_text(encoding='utf-8').splitlines():
        match = re.match(r'(\S+) = \.text:0x([0-9A-F]+);', line)
        if match and low <= int(match[2], 16) < high:
            renames[f'fn_{match[2]}'] = match[1]
    return renames


def all_renames(tree: Path) -> dict[str, str]:
    units = json.loads((tree / 'config/RFEE01/units.json').read_text(encoding='utf-8'))['units']
    renames: dict[str, str] = {}
    for unit in units:
        renames.update(unit.get('renames') or {})
    return renames


def _nm(clang: Path, paths: list[Path], rsp: Path, *flags: str) -> list[str]:
    rsp.write_text(''.join(f'"{path.as_posix()}"\n' for path in paths), encoding='utf-8')
    result = subprocess.run([str(clang.with_name('llvm-nm.exe')), *flags, '--extern-only', '-j', f'@{rsp}'],
                            check=True, capture_output=True, text=True, encoding='utf-8')
    return [line.strip() for line in result.stdout.splitlines() if line.strip() and not line.endswith(':')]


def _demangle_all(clang: Path, symbols: list[str]) -> dict[str, str]:
    if not symbols:
        return {}
    result = subprocess.run([str(clang.with_name('llvm-cxxfilt.exe'))], input='\n'.join(symbols),
                            check=True, capture_output=True, text=True, encoding='utf-8')
    return dict(zip(symbols, result.stdout.splitlines()))


def _preferred(symbols: list[str]) -> str | None:
    """One symbol per text: the complete-object constructor or destructor when the text names several, else the
    base-object one (clang emits only D2 when the class has no virtual base), never the deleting D0."""
    if len(symbols) == 1:
        return symbols[0]
    for marker in ('C1E', 'D1E', 'C2E', 'D2E'):
        chosen = [symbol for symbol in symbols if marker in symbol]
        if len(chosen) == 1:
            return chosen[0]
    return None


def nw4r_aliases(tree: Path, clang: Path, nw4r_objects: list[Path], library_objects: list[Path],
                 all_objects: list[Path], report: Path) -> dict[str, str]:
    """{name left undefined: name defined} for the link, with nw4r-aliases.tsv in the report directory."""
    defined_nw4r = _nm(clang, nw4r_objects, report / 'nw4r-objects.rsp', '--defined-only')
    texts = _demangle_all(clang, sorted({s for s in defined_nw4r if s.startswith('_Z')}))
    by_text: dict[str, list[str]] = {}
    for symbol, text in texts.items():
        by_text.setdefault(text, []).append(symbol)
    defined_nw4r_set = set(defined_nw4r)

    aliases: dict[str, str] = {}
    rows: list[tuple[str, str, str, str]] = []
    for game, cw in sorted(nw4r_renames(tree).items()):
        if cw in defined_nw4r_set:  # a C name, defined as it is
            aliases[game] = cw
            rows.append((game, cw, cw, 'forward'))
            continue
        text = demangle(cw)
        if text is None:
            rows.append((game, cw, '', 'not-read'))
            continue
        symbol = _preferred(by_text.get(text, []))
        if symbol is None:
            rows.append((game, cw, text, 'not-found' if text not in by_text else 'ambiguous'))
            continue
        aliases[game] = symbol
        if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', cw):
            aliases.setdefault(cw, symbol)
        rows.append((game, cw, symbol, 'forward'))

    defined_all = set(_nm(clang, all_objects, report / 'all-objects.rsp', '--defined-only'))
    undefined = set(_nm(clang, library_objects, report / 'library-objects.rsp', '--undefined-only'))
    missing = sorted(undefined - defined_all - aliases.keys())
    missing_texts = _demangle_all(clang, [s for s in missing if s.startswith('_Z')])
    game_by_name: dict[str, str] = {}
    for game, cw in all_renames(tree).items():
        if not game.startswith('fn_') or game not in defined_all:
            continue
        game_by_name.setdefault(cw, game)
        text = demangle(cw)
        if text is not None:
            game_by_name.setdefault(text, game)
    for symbol in missing:
        game = game_by_name.get(missing_texts.get(symbol, symbol))
        if game is None:
            rows.append(('', symbol, missing_texts.get(symbol, ''), 'undefined'))
            continue
        aliases[symbol] = game
        rows.append((game, symbol, missing_texts.get(symbol, symbol), 'reverse'))

    with (report / 'nw4r-aliases.tsv').open('w', encoding='utf-8', newline='\n') as stream:
        stream.write('game\tname\tnative\tstatus\n')
        stream.writelines('\t'.join(row) + '\n' for row in rows)
    return aliases
