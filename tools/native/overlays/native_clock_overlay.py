"""Replace the game's reads of the console's bus clock, a word in the low memory the native process lacks."""

from collections.abc import Callable
from pathlib import Path


# The OS global at 0x800000F8 holds the bus clock, 243 MHz on the Wii. The game reads it directly in 45
# places to convert ticks to time. Files that an earlier edit already rewrites in their own way are left to it.
BUS_CLOCK_WORD = '*(u32*)0x800000F8'
BUS_CLOCK = '((__UINT32_TYPE__)FE10_WII_BUS_CLOCK_HZ)'
HANDLED = frozenset({
    Path('src/game/rJ_800799AC/fn_8008BDDC.cpp'),
    Path('src/game/rS_8023FD30/fn_80246494.cpp'),
})
SKIPPED_FOLDERS = frozenset({'wip', 'equiv'})


def bus_clock_edits(tree: Path, edit: Callable[[Path, str, str], None]) -> int:
    count = 0
    for source in sorted((tree / 'src/game').rglob('*')):
        relative = source.relative_to(tree)
        if (source.suffix not in {'.c', '.cpp', '.h'} or relative in HANDLED
                or SKIPPED_FOLDERS & set(relative.parts)):
            continue
        if BUS_CLOCK_WORD in source.read_text(encoding='utf-8', errors='replace'):
            edit(relative, BUS_CLOCK_WORD, BUS_CLOCK)
            count += 1
    return count
