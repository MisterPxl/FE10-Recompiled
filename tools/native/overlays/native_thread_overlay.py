"""Give the game's message receivers room for a native message, which is a pointer."""

from native_call_overlay import Edit, GAME


THP_QUEUE = GAME / 'rI_801DD7D4/fn_80226BF0.cpp'


def thread_edits(edit: Edit) -> None:
    # OSReceiveMessage stores a whole message. A Wii message is four bytes and a native one is a pointer,
    # so a four-byte local would be overwritten past its end.
    edit(THP_QUEUE, '    u32 r;\n    if (fn_8031D34C(lbl_804203C8, &r, a) == 1) return r;',
         '    __UINTPTR_TYPE__ r = 0;\n    if (fn_8031D34C(lbl_804203C8, &r, a) == 1) return (u32)r;')
