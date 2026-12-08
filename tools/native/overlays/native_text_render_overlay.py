"""Use the native Proc payload for text drawing registrations."""

from native_call_overlay import Edit, GAME


DISPLAY = GAME / 'rR_80175E5C'
EVENT = GAME / 'rE_800E5DE4'
SCENE = GAME / 'rF_8017F400'
ASSET = GAME / 'rG_800A3D88'
DRAW_HEADER = '#include "native_text_draw_proc.h"'
TEXT_DRAW_FALLBACKS = ('fn_801B05F8', 'fn_802811E8')


def text_render_edits(edit: Edit) -> None:
    registration(edit)
    popup_callbacks(edit)
    scene_callbacks(edit)


def registration(edit: Edit) -> None:
    owner = DISPLAY / 'fn_80175E7C.cpp'
    reader = DISPLAY / 'fn_80177270.cpp'
    for path in (owner, reader):
        types = '#include "game/rR_80175E5C/types.h"'
        edit(path, types, types + '\n' + DRAW_HEADER)
    edit(owner, DRAW_HEADER, DRAW_HEADER + '\n#include "proc_script.h"')
    edit(owner, '''void
#if TARGET_PC
*
#endif
fn_80177284(int v, void* parent) {
#if TARGET_PC
    void* p = fn_80081050(lbl_803879F8, parent);
    F(p, int, 0x30) = v;
    return p;
#else
    F(fn_80081050(lbl_803879F8, parent), int, 0x30) = v;
#endif
}''', '''static NativeTextDrawProc* create_draw_proc(Fe10TextDrawCallback callback, void* parent, u32 wiiAddress) {
    if (!callback) return 0;
    NativeTextDrawProc* p = static_cast<NativeTextDrawProc*>(fn_80081050(lbl_803879F8, parent));
    if (p) {
        p->callback = callback;
        p->wiiAddress = wiiAddress;
    }
    return p;
}

void* fe10_native_register_draw(Fe10TextDrawCallback callback, void* parent) {
    return create_draw_proc(callback, parent, 0);
}

void* fn_80177284(u32 wiiAddress, void* parent) {
    Fe10TextDrawCallback callback =
        reinterpret_cast<Fe10TextDrawCallback>(fe10_proc_resolve_wii_code(wiiAddress));
    return create_draw_proc(callback, parent, wiiAddress);
}''')
    edit(reader, '''void fn_80177270(u8* o) {
    (*F(o, Fn2, 0x30))(F(o, void*, 0x18), o);
}''', '''void fn_80177270(NativeTextDrawProc* proc) {
    proc->callback(proc->parent, proc);
}''')


def popup_callbacks(edit: Edit) -> None:
    path = EVENT / 'evproc.h'
    edit(path, '''/* Text/label window process. */
typedef struct MsgProc {
    u8 pad0[0x30];
    void* font;   /* 0x30 */
    Vec pos;      /* 0x34 */
    u8 pad40[8];
    f32 offY;     /* 0x48 */
    s32 timer;    /* 0x4C */
    s32 alpha;    /* 0x50 */
    s32 width;    /* 0x54 */
    s32 unk58;    /* 0x58 */
    u8 pad5C[4];
    u8 unk60;     /* 0x60 */
} MsgProc;''', '#include "native_text_popup.h"')
    edit(path, '''#if TARGET_PC
extern FE10_PROTO void fn_80177284(int, MsgProc*);
#else
extern void fn_80177284(void (*)(MsgProc*), MsgProc*);
#endif

''', '')
    path = EVENT / 'fn_800EDB70.c'
    edit(path, '#include "game/rE_800E5DE4/evproc.h"',
         '#include "game/rE_800E5DE4/evproc.h"\n' + DRAW_HEADER)
    for render, init, name in (
        ('800EDBB8', '800EDC80', 'draw_vertical_message'),
        ('800EDF7C', '800EE044', 'draw_horizontal_message'),
        ('800EE324', '800EE48C', 'draw_numeric_popup'),
    ):
        edit(path, f'void fn_{init}(MsgProc* m) {{', f'''static void {name}(void* parent, void* draw) {{
    (void)draw;
    fn_{render}((MsgProc*)parent);
}}

void fn_{init}(MsgProc* m) {{''')
        edit(path, f'fn_80177284(fn_{render}, m);', f'fe10_native_register_draw({name}, m);')
    path = EVENT / 'fn_800EE324.cpp'
    edit(path, '''typedef struct Popup {
    u8 pad[0x30];
    void* font;   /* 0x30 */
    Vec pos;      /* 0x34 */
    u8 pad40[8];
    f32 f48;      /* 0x48 */
    u8 pad4C[4];
    s32 alpha;    /* 0x50 */
    s32 y;        /* 0x54 */
    s32 n;        /* 0x58 */
} Popup;''', '#include "native_text_popup.h"')
    for old, new in (('Popup* p', 'MsgProc* p'), ('p->f48', 'p->offY'),
                     ('p->y', 'p->width'), ('p->n', 'p->unk58')):
        edit(path, old, new)


def scene_callbacks(edit: Edit) -> None:
    for region, callers in (
        (ASSET, ('800C0BD0',)),
        (SCENE, ('8018EB3C', '8019F0F4', '801AD0D0', '80192F48', '801B45AC', '801B603C', '801B78F0')),
    ):
        for symbol in callers:
            path = region / f'fn_{symbol}.cpp'
            include = f'#include "game/{region.name}/types.h"'
            edit(path, include, include + '\n' + DRAW_HEADER)
            for old, new in SCENE_CALLS[symbol]:
                edit(path, old, new)

    # These exported callbacks are declared as unary generic callbacks by their callers.
    for region, source, symbol, type_, variable in (
        (ASSET, '800B7F98', '800C0A88', 'T3', 't'),
        (SCENE, '80186FA4', '8018708C', 'Cfg', 'c'),
        (SCENE, '801912E0', '801912E0', 'CI', 'd'),
        (SCENE, '801ACD98', '801ACD98', 'PrepD', 'd'),
        (SCENE, '801B486C', '801B486C', 'UWin', 'p'),
        (SCENE, '801B603C', '801B7290', 'GView', 'p'),
    ):
        edit(region / f'fn_{source}.cpp', f'void fn_{symbol}({type_}* {variable}) {{',
             f'void fn_{symbol}(void* argument) {{\n    {type_}* {variable} = static_cast<{type_}*>(argument);')
    edit(SCENE / 'fn_801B78F0.cpp', 'extern void fn_801B7290(LView*);', 'extern void fn_801B7290(void*);')


SCENE_CALLS = {
    '800C0BD0': (
        ('#if TARGET_PC\nFE10_PROTO void fn_80177284(ptr32<const void>, Ef2*);\n'
         '#else\nvoid fn_80177284(void*, Ef2*);\n#endif\n', ''),
        ('fn_80177284((void*)fn_800C0A88, e->m40)', 'fe10_native_register_draw(fe10_draw_parent<void, fn_800C0A88>, e->m40)'),
    ),
    '8018EB3C': (
        ('#if TARGET_PC\nextern FE10_PROTO void* fn_80177284(ptr32<const void>, void*);\n'
         '#else\nextern void* fn_80177284(void*, void*);\n#endif\n', ''),
        ('fn_80177284(fn_8018708C, c)', 'fe10_native_register_draw(fe10_draw_parent<void, fn_8018708C>, c)'),
    ),
    '8019F0F4': (
        ('#if TARGET_PC\nextern FE10_PROTO void* fn_80177284(ptr32<const void>, void* arg); /* register draw callback */\n'
         '#else\nextern void* fn_80177284(void (*func)(void), void* arg); /* register draw callback */\n#endif\n', ''),
        ('fn_80177284(fn_80197BF0, lbl_804CB930)', 'fe10_native_register_draw(fe10_draw_no_args<fn_80197BF0>, lbl_804CB930)'),
    ),
    '801AD0D0': (
        ('extern FE10_PROTO void* fn_80177284(ptr32<const void>, void* arg);\n', ''),
        ('extern void* fn_80177284(void* cb, void* arg);\n', ''),
        ('fn_80177284((void*)fn_801ACD98, p)', 'fe10_native_register_draw(fe10_draw_parent<void, fn_801ACD98>, p)'),
        ('fn_80177284((void*)fn_801AFEB0, p)', 'fe10_native_register_draw(fe10_draw_parent<PProc, fn_801AFEB0>, p)'),
    ),
    '80192F48': (
        ('#if TARGET_PC\nextern FE10_PROTO void fn_80177284(ptr32<const void>, void* arg); /* register draw callback */\n'
         '#else\nextern void fn_80177284(void (*func)(void*), void* arg); /* register draw callback */\n#endif\n', ''),
        ('fn_80177284(fn_801912E0, p)', 'fe10_native_register_draw(fe10_draw_parent<void, fn_801912E0>, p)'),
    ),
    '801B45AC': (
        ('extern FE10_PROTO void* fn_80177284(ptr32<const void>, void* arg);\n', ''),
        ('extern void* fn_80177284(void* cb, void* arg);\n', ''),
        ('fn_80177284((void*)fn_801B486C, p)', 'fe10_native_register_draw(fe10_draw_parent<void, fn_801B486C>, p)'),
    ),
    '801B603C': (
        ('#if TARGET_PC\nextern FE10_PROTO void* fn_80177284(ptr32<const void>, void* arg);\n'
         '#else\nextern void* fn_80177284(void* cb, void* arg);\n#endif\n', ''),
        ('fn_80177284((void*)fn_801B7290, p)', 'fe10_native_register_draw(fe10_draw_parent<void, fn_801B7290>, p)'),
    ),
    '801B78F0': (
        ('extern void* fn_80177284(void*, void*);\n', ''),
        ('fn_80177284((void*)fn_801B7290, p)', 'fe10_native_register_draw(fe10_draw_parent<void, fn_801B7290>, p)'),
    ),
}


def text_draw_fallback_source(name: str, source: str) -> str:
    edits = {
        'fn_801B05F8': (
            ('extern void fn_80177284(void*, void*);', DRAW_HEADER),
            ('fn_80177284((void*)fn_801B378C, lbl_804CB9B8)',
             'fe10_native_register_draw(fe10_draw_no_args<fn_801B378C>, lbl_804CB9B8)'),
        ),
        'fn_802811E8': (
            ('void* fn_80177284(void (*f)(void*), void* p);', DRAW_HEADER),
            ('void fn_802818FC(void* p);', 'struct RecScr;\nvoid fn_802818FC(RecScr* p);'),
            ('fn_80177284(fn_802818FC, o)',
             'fe10_native_register_draw(fe10_draw_parent<RecScr, fn_802818FC>, o)'),
        ),
    }
    for old, new in edits[name]:
        if old not in source:
            raise ValueError(f'{name}: native text drawing edit no longer applies to {old!r}')
        source = source.replace(old, new)
    return source
