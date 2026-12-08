"""APPROXIMATION of FE10's nw4r::snd::SoundArchivePlayer for the Windows x64 port (decision A1, 6 December 2026).

This is NOT a proven reconstruction of FE10's code. FE10's SoundArchivePlayer (0x802AEFEC-0x802B1510, 32
functions in config/RFEE01/symbols.txt, NW4R SND "final build Jul 17 2007") belongs to no unit of units.json.
The source compiled here is lib/ogws/src/nw4r/snd/snd_SoundArchivePlayer.cpp (lib/status.txt: "32/62", 62 being
the functions the source emits, inlines and templates included). Checked on 6 December 2026 with the tree's
tools/lib/libcheck.py (MWCC GC/3.0a5.2, the flags of lib/manifest.json): 30 of the 32 functions of the range
match FE10 byte for byte; 27 functions of the source are not in the DOL. Two differ:
- detail_GetFileAddress (0x802AFE14): 8 of 84 words, the prologue's order (FE10 loads mFileManager before
  saving r28-r31). The source already asks the file manager first, as FE10 does.
- detail_SetupSoundImpl (0x802B00C4): 10 of 641 words, r15 and r16 swapped (the clamped priority and the sound
  of the inlined SoundInstanceManager::Alloc).
Source and declaration-order variants tried (local copies, the ternary form, scopes, order of allocPriority and
pExtPlayer, pSound declared first in a copy of snd_SoundInstanceManager.h, compilers GC/3.0a3 and GC/3.0a5) did
not match: the fidelity of these two functions is not proven. The class layout has the same size on the console
(0xE0, the base of the game's 0xEC object).

It is kept apart (this module, its own compile job, its own alias source) so that it can be replaced by an exact
reconstruction (decision A2) without touching the rest of nw4r. The game's names for its functions come from
symbols.txt (no unit renames them), restricted to SAP_RANGE.
"""

from collections.abc import Callable
from pathlib import Path

SAP_SOURCE = 'lib/ogws/src/nw4r/snd/snd_SoundArchivePlayer.cpp'
# The flags of a matching snd unit of compile_commands.json (the SAP source has no entry of its own).
SAP_FLAGS_FROM = 'lib/ogws/src/nw4r/snd/snd_SoundArchive.cpp'
# FE10's SoundArchivePlayer text, first function to end of the last (symbols.txt).
SAP_RANGE = (0x802AEFEC, 0x802B1510)


def sap_edits(edit: Callable[[Path, str, str], None]) -> None:
    # The wave sound callback's argument has host width (native_nw4r_overlay.py, snd_SoundArchivePlayer.h).
    edit(Path(SAP_SOURCE), '    u32 callbackArg) const {', '    uintptr_t callbackArg) const {')
