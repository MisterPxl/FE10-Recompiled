"""Verify the controller virtual tables and emit them as native method tables."""

from native_dol_vtables import verify_vtables


# Every table of the controller class family has the two null header words and 57 virtual slots,
# so the Wii symbol ends right after its last slot. Clang's object vptr points at the first
# method, which is the native symbol, as for the dialogue tables.
SLOTS = 57
PAD_VTABLES = {
    'lbl_80380978': ((0x80380978, SLOTS),),
    'lbl_80380A64': ((0x80380A64, SLOTS),),
    'lbl_80380B50': ((0x80380B50, SLOTS),),
    'lbl_80380C3C': ((0x80380C3C, SLOTS),),
    'lbl_80380D28': ((0x80380D28, SLOTS),),
    'lbl_80380E14': ((0x80380E14, SLOTS),),
    # The destructor table of the interrupt guard in the controller scan. A zero word follows.
    'lbl_80380F00': ((0x80380F00, 1),),
    # The tables of the archive manager: the lock that guards its two entry lists (destructor, lock and
    # unlock, then a zero word) and the table of its entries, which has the destructor only.
    'lbl_80380888': ((0x80380888, 3),),
    'lbl_80390C58': ((0x80390C58, 1),),
    # The resource holders of the camera and battle scenes (static objects lbl_804CB6E0 and lbl_804CB6E8):
    # a base table with 17 slots, six of them empty, and one table per subclass with the same 17 slots.
    'lbl_80383024': ((0x80383024, 17),),
    'lbl_80383070': ((0x80383070, 17),),
    'lbl_803830BC': ((0x803830BC, 17),),
    # The two static objects lbl_803E7290 and lbl_803E72D8 of the same scenes: 19 slots each.
    'lbl_803839D0': ((0x803839D0, 19),),
    'lbl_80383A24': ((0x80383A24, 19),),
}
# The base class table leaves two virtual slots empty. Subclasses override both.
NULL_SLOTS = frozenset({0x80380E14 + 8, 0x80380E14 + 0xC4,
                        *(0x80383024 + 8 + 4 * slot for slot in (0, 6, 13, 14, 15, 16))})


# The two static Spr objects grow from 0x48 bytes on Wii to 0x58 bytes on x64 (8-byte vptr and pointers).
PAD_ZERO_LAYOUTS = {
    'lbl_803E7290': 0x58,
    'lbl_803E72D8': 0x58,
}


def pad_vtables(dol, segments, symbols, covered, relocations, function_exports):
    regions = verify_vtables(PAD_VTABLES, dol, segments, symbols, covered, relocations,
                             function_exports, NULL_SLOTS)
    return {label: next(iter(tables.values())) for label, tables in regions.items()}
