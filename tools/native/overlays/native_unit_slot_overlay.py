"""One layout for the item slots of a unit (`struct Slot`) in every source that defines `Slot::init`.

docs/porting-notes.md, section 7.3.

`Slot::init` is an inline member function: each source that defines it emits a COMDAT copy, and the linker keeps
one. The public base gives `rH_80112B48` (the unit constructor fn_8012E264, fn_80118D24) a slot of 8 bytes, its item
as a 32-bit window offset (FE10_P32), the console layout of the unit array. `rF_8017F400/fn_80185D0C.cpp` kept a
host pointer, a slot of 16 bytes. When the linker kept that copy, fn_8012E264 constructed its 8-byte local slot
with a 16-byte `init`, which overwrote the loop counter next to it: the unit array constructor looped forever
(bench check-20261206-x64-gfx-26-2, watchdog in fn_8012E264).
"""

from pathlib import Path

from native_call_overlay import Edit, GAME


SOURCES: tuple[Path, ...] = (GAME / 'rF_8017F400/fn_80185D0C.cpp',)
CONSOLE_SLOT = 'struct Slot {\n    u8* item;\n    u8 uses;\n    u8 flags;\n'
NATIVE_SLOT = ('struct Slot {\n'
               '    FE10_P32(u8) item; /* host: 32-bit window offset, as in rH_80112B48/fn_8012E264.cpp */\n'
               '    u8 uses;\n'
               '    u8 flags;\n')


def unit_slot_edits(edit: Edit) -> None:
    for path in SOURCES:
        edit(path, CONSOLE_SLOT, f'#if TARGET_PC\n{NATIVE_SLOT}#else\n{CONSOLE_SLOT}#endif\n')
