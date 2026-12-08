"""Native edits for the game's DVD callers that kept a console layout (docs/porting-notes.md,
section 9.5).

- fn_802465E0 (save banner): the local DVDFileInfo is Aurora's, 0x60 bytes, with the length at its own
  offset; the icon speeds are stored in the console's byte order, like the rest of banner.bin.
- fn_8023F9F4 (state of a named file): the entry has the native layout of archive_entry.h, and the
  third list and the lock are the archive manager's native objects (fn_fe.h), not the zero-filled
  storage of their console addresses.
"""

from collections.abc import Callable
from pathlib import Path

SAVE = Path('src/game/rS_8023FD30')
ARCHIVE = Path('src/game/rI_801DD7D4')


def dvd_edits(edit: Callable[[Path, str, str], None]) -> None:
    path = SAVE / 'fn_802465E0.cpp'
    console_file = 'struct FI { u8 pad[0x34]; u32 length; u8 pad2[8]; };'
    edit(path, console_file,
         '#if TARGET_PC\n#include "archive_entry.h"\ntypedef FE10ArchiveFile FI;\n#else\n' + console_file + '\n#endif')
    edit(path, '    fn_80079978(buf);\n    do {',
         '    fn_80079978(buf);\n#if TARGET_PC\n    b->flags = __builtin_bswap16(b->flags);\n#endif\n    do {')

    path = ARCHIVE / 'fn_8023F9F4.cpp'
    console_entry = 'struct FE { u8 p[0x50]; volatile u32 flags; };'
    edit(path, console_entry, '#if TARGET_PC\n#include "archive_entry.h"\n#else\n' + console_entry + '\n#endif')
    console_lists = 'extern u8 lbl_80425490[0xC];\nextern u8 lbl_8042549C[0x1C];'
    edit(path, console_lists,
         '#if TARGET_PC\nextern u8 fe10_fe_sPad[0x20];\nextern u8 fe10_fe_sLock[0x40];\n'
         '#define lbl_80425490 fe10_fe_sPad\n#define lbl_8042549C fe10_fe_sLock\n#else\n'
         + console_lists + '\n#endif')
