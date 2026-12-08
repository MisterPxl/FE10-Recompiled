"""Place the Wii controller field accessors after the native eight-byte vtable pointer."""

from native_call_overlay import Edit, GAME


PAD_FIELDS = GAME / 'rJ_800799AC/fn_800799AC.cpp'
PAD_LAYOUT = (
    '/* A Wii controller object holds a four-byte vtable pointer and the native object holds eight.\n'
    '   These accessors use Wii field offsets, so they start four bytes later. Pad in pad.h declares\n'
    '   the same fields. */\n'
)


PAD_PROBE = GAME / 'rJ_800799AC/fn_8007A868.cpp'
PAD_STATICS = (
    'static Pad* pads[4];\n'
    'static PadStatus status[4];\n'
    'static WiiData data[4];\n'
)
PAD_SHARED_STATICS = (
    '#if TARGET_PC\n'
    '/* The other controller files (fn_8007A528.cpp, fn_8007B2F4.cpp, fn_8007B594.cpp) read these objects\n'
    '   through lbl_803D7918, so the names refer to that label instead of copies of their own. */\n'
    'struct PadStatics {\n'
    '    Pad* pads[4];\n'
    '    PadStatus status[4];\n'
    '    WiiData data[4];\n'
    '};\n'
    'extern "C" PadStatics lbl_803D7918;\n'
    'static Pad* (&pads)[4] = lbl_803D7918.pads;\n'
    'static PadStatus (&status)[4] = lbl_803D7918.status;\n'
    'static WiiData (&data)[4] = lbl_803D7918.data;\n'
    '#else\n'
    + PAD_STATICS +
    '#endif\n'
)


def pad_edits(edit: Edit) -> None:
    edit(PAD_PROBE, PAD_STATICS, PAD_SHARED_STATICS)
    edit(PAD_FIELDS, '/* Controller object fields */\nvoid fn_8007A6A8(u8* o, int v) {\n',
         PAD_LAYOUT + 'void fn_8007A6A8(u8* o, int v) {\n    o += 4;\n')
    for name, body in (
        ('fn_8007A71C(u8* o, int v)', '    *(int*)(o + 4) = v;'),
        ('fn_8007A724(u8* o, int v)', '    *(int*)(o + 8) = v;'),
        ('fn_8007A72C(u8* o)', '    return *(int*)(o + 4);'),
    ):
        kind = 'int' if name.startswith('fn_8007A72C') else 'void'
        edit(PAD_FIELDS, f'{kind} {name} {{\n{body}', f'{kind} {name} {{\n    o += 4;\n{body}')
