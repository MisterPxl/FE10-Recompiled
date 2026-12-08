"""Use paired native callback and dialogue layouts at scene boundaries."""

from native_call_overlay import Edit, GAME, automatic


MODEL = GAME / 'rK_800CF8BC'
UI = GAME / 'rI_801DD7D4'


def dialogue_render_edits(edit: Edit) -> None:
    rescue_callbacks(edit)
    model_parameters(edit)
    shop_dialogue(edit)


def rescue_callbacks(edit: Edit) -> None:
    for symbol in ('800DC770', '800DC824'):
        source = MODEL / f'fn_{symbol}.cpp'
        edit(source, '#include "game/rK_800CF8BC/types.h"',
             '#include "game/rK_800CF8BC/types.h"\n#include "native_rescue_proc.h"')
        edit(source, 'struct Pair {\n    u8 pad[0x54];\n    UX* a;\n    UX* b;\n    UX* c;\n};\n', '')
        if symbol == '800DC770':
            edit(source, 'Pair* q = (Pair*)fn_80081050', 'RescueProc* q = (RescueProc*)fn_80081050')
            edit(source, 'void fn_800893E4(void*, void*, void*);',
                 'struct Proc;\nProc* fn_800893E4(void*, Proc* (*)(Proc*, void*), void*);')
            edit(source, 'int fn_800E02FC(HideProc* p, HideArg* a) {',
                 'Proc* fn_800E02FC(Proc* proc, void* context) {\n'
                 '    HideProc* p = reinterpret_cast<HideProc*>(proc);\n'
                 '    HideArg* a = static_cast<HideArg*>(context);')
    for symbol in ('800E05BC', '800E0A08'):
        source = automatic(symbol)
        edit(source, '#include "game/auto/m2c_prelude.h"',
             '#include "game/auto/m2c_prelude.h"\n#include "native_rescue_proc.h"')
        edit(source, f'void fn_{symbol}(s8 *arg0)', f'void fn_{symbol}(RescueProc *proc)')
    edit(automatic('800E05BC'), '''    s32 temp_r31;

    temp_r31 = M2C_FIELD(arg0, s32 *, 0x58);
    fn_8011E294(M2C_FIELD(arg0, s32 *, 0x54), temp_r31);''',
         '''    void *unit = proc->b;
    fn_8011E294(proc->a, unit);''')
    edit(automatic('800E05BC'), 'fn_800F39DC(temp_r31);', 'fn_800F39DC(unit);')
    edit(automatic('800E0A08'), 'fn_8011E294(M2C_FIELD(arg0, s32 *, 0x58), M2C_FIELD(arg0, s32 *, 0x5C));',
         'fn_8011E294(proc->b, proc->c);')


def model_parameters(edit: Edit) -> None:
    header = '#include "native_model_parameters.h"'
    for symbol in ('800E1E00', '800E24F8', '800E28E4'):
        source = MODEL / f'fn_{symbol}.cpp'
        edit(source, '#include "proc_layout.h"', '#include "proc_layout.h"\n' + header)
        edit(source, '    u32 xA4[8];   /* 0xA4 */', '    __UINTPTR_TYPE__ params[8];')
        edit(source, '    u32 xA0;      /* 0xA0 */', '    void (*cbA0)(ModelProc*);')
    owner = MODEL / 'fn_800E1E00.cpp'
    edit(owner, '    d->xA0 = 0;', '    d->cbA0 = 0;')
    for n in range(8):
        edit(owner, f'd->xA4[{n}] = 0;', f'd->params[{n}] = 0;')
    edit(owner, 's16 fe10_native_model_priority(ModelProc* proc) {', '''void* fe10_native_model_pointer(void* proc, int index) {
    return reinterpret_cast<void*>(static_cast<ModelProc*>(proc)->d->params[index]);
}

int fe10_native_model_integer(void* proc, int index) {
    return static_cast<int>(static_cast<u32>(static_cast<ModelProc*>(proc)->d->params[index]));
}

void fe10_native_model_set_pointer(void* proc, int index, void* value) {
    static_cast<ModelProc*>(proc)->d->params[index] = reinterpret_cast<__UINTPTR_TYPE__>(value);
}

void fe10_native_model_set_integer(void* proc, int index, int value) {
    static_cast<ModelProc*>(proc)->d->params[index] = static_cast<u32>(value);
}

void* fe10_native_model_transform(void* proc) {
    return static_cast<ModelProc*>(proc)->d->m68;
}

void fe10_native_model_add_flags(void* proc, u32 flags) {
    static_cast<ModelProc*>(proc)->d->flags |= flags;
}

void* fe10_native_model_definition(void* proc) {
    return static_cast<ModelProc*>(proc)->d->def;
}

u16 fe10_native_model_mark(void* proc) {
    return static_cast<ModelProc*>(proc)->d->x4;
}

void fe10_native_model_set_mark(void* proc, u16 value) {
    static_cast<ModelProc*>(proc)->d->x4 = value;
}

void fn_800ECD90(ModelProc*);
void fn_800ECE7C(ModelProc*);
void fn_800ED0E0(ModelProc*);

void fe10_native_prepare_battle_model(void* proc) {
    ModelData* data = static_cast<ModelProc*>(proc)->d;
    data->cb98 = fn_800ECD90;
    data->cb9C = fn_800ECE7C;
    data->cbA0 = fn_800ED0E0;
    data->x8 = 500;
    data->x4 = 1;
    data->flags |= 0x200;
}

void fe10_native_model_run_end_callback(void* proc) {
    ModelProc* model = static_cast<ModelProc*>(proc);
    if (model->d->cbA0) model->d->cbA0(model);
}

void* fe10_native_model_data(void* proc) {
    return static_cast<ModelProc*>(proc)->d;
}

s16 fe10_native_model_priority(ModelProc* proc) {''')
    path = automatic('800E4904')
    edit(path, '''void fn_800E4904(
#if TARGET_PC
s8 *arg0, s32 arg1, void *arg2
#else
s8 *arg0, s32 arg1, s32 arg2
#endif
) {
    M2C_FIELD((M2C_FIELD(arg0, s32 *, 0x30) + (arg1 * 4)), s32 *, 0xA4) = arg2;
}''', '''void fn_800E4904(void *proc, int index, void *value) {
    fe10_native_model_set_pointer(proc, index, value);
}''')
    path_int = automatic('800E48F0')
    edit(path_int, '''void fn_800E48F0(s8 *arg0, s32 arg1, s32 arg2) {
    M2C_FIELD((M2C_FIELD(arg0, s32 *, 0x30) + (arg1 * 4)), s32 *, 0xA4) = arg2;
}''', '''void fn_800E48F0(void *proc, int index, int value) {
    fe10_native_model_set_integer(proc, index, value);
}''')
    for source in (path, path_int):
        edit(source, '#include "game/auto/m2c_prelude.h"',
             '#include "game/auto/m2c_prelude.h"\n' + header)
    reader = MODEL / 'fn_800DC770.cpp'
    edit(reader, '#include "native_rescue_proc.h"', '#include "native_rescue_proc.h"\n' + header)
    edit(reader, '''    MData* d = p->d;
    u = d->xA4;
    k = d->xA8;
    has = (u32)(-d->xAC | d->xAC) >> 31;''', '''    u = static_cast<UX*>(fe10_native_model_pointer(p, 0));
    k = fe10_native_model_integer(p, 1);
    has = fe10_native_model_integer(p, 2) != 0;''')
    edit(reader, 'fn_80312344(&a, &p->d->m68);', 'fn_80312344(&a, (Mtx34*)fe10_native_model_transform(p));')
    edit(reader, 'p->d->flags |= 0x10000;', 'fe10_native_model_add_flags(p, 0x10000);')

    end = automatic('800E376C')
    edit(end, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n' + header + '\n#include "native_animated_model.h"')
    edit(end, 'extern u8 fn_800E36E4[0x88];', 'void fn_800E36E4(void *data);')
    edit(end, '''    M2C_UNK (*temp_r12)();
    s8 *temp_r3;

    temp_r12 = M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), M2C_UNK (**)(), 0xA0);
    if (temp_r12 != NULL) {
        temp_r12();
    }''', '''    s8 *temp_r3;

    fe10_native_model_run_end_callback(arg0);''')
    edit(end, 'M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), s32 *, 0x18)', 'fe10_native_model_flags(arg0)')
    edit(end, 'fn_80011CBC(fn_800E36E4, M2C_FIELD(arg0, s8 **, 0x30));',
         'fn_80011CBC(fn_800E36E4, fe10_native_model_data(arg0));')

    for path, anchor, replacements in (
        (GAME / 'rF_8017F400/fn_801CAE88.cpp', 'typedef struct Pt { f32 x, y, z; } Pt;',
         (('p->x30->xA4', 'fe10_native_model_pointer(p, 0)'),)),
        (GAME / 'rG_800A3D88/fn_800B9D18.cpp', 'struct EffI {',
         (('e->m30->mA4 & 0xFFFF', 'fe10_native_model_integer(e, 0) & 0xFFFF'),)),
        (GAME / 'rG_800A3D88/fn_800B1540.cpp', 'struct View {\n    u8 pad[0x30];',
         (('w->ctx->a, w->ctx->b', '(Chr*)fe10_native_model_pointer(w, 0), fe10_native_model_integer(w, 1)'),
          ('Chr* c = x->a;', 'Chr* c = (Chr*)fe10_native_model_pointer(w, 0);'))),
        (GAME / 'rG_800A3D88/fn_800AADBC.cpp', 'struct Hh {',
         (('Chr* c = p->m30->a4;', 'Chr* c = (Chr*)fe10_native_model_pointer(p, 0);'),
          ('Chr* c = n->a4;', 'Chr* c = (Chr*)fe10_native_model_pointer(p, 0);'),
          ('st != n->mb0', 'st != fe10_native_model_pointer(p, 3)'))),
    ):
        edit(path, anchor, header + '\n' + anchor)
        for old, new in replacements:
            edit(path, old, new)
    edit(GAME / 'rG_800A3D88/fn_800B1540.cpp',
         '#if TARGET_PC\nFE10_PROTO int fn_800A6F98(ChrData*, p32arg);\n'
         '#else\nint fn_800A6F98(ChrData*, int);\n#endif',
         'int fn_800A6F98(ChrData*, void*);')
    battle_effect_parameters(edit)


def battle_effect_parameters(edit: Edit) -> None:
    event = GAME / 'rE_800E5DE4'
    header = '#include "native_model_parameters.h"'
    for symbol in ('800ECD90', '800ECE7C', '800ED100'):
        suffix = 'c' if symbol == '800ECD90' else 'cpp'
        source = event / f'fn_{"800ECCCC" if symbol == "800ECD90" else symbol}.{suffix}'
        edit(source, '#include "game/rE_800E5DE4/types.h"',
             '#include "game/rE_800E5DE4/types.h"\n' + header)

    path = event / 'fn_800ED100.cpp'
    edit(path, '''        c->ctl->h8 = 500;
        c->ctl->v98 = fn_800ECD90;
        c->ctl->v9C = fn_800ECE7C;
        c->ctl->vA0 = fn_800ED0E0;
        c->ctl->flags |= 0x200;
        c->ctl->h4 = 1;''', '        fe10_native_prepare_battle_model(c);')
    edit(path, 'extern FE10_PROTO char* fn_800E28AC(p32arg, int);',
         'extern char* fn_800E28AC(void*, int);')
    path = event / 'fn_800ECCCC.c'
    edit(path, '''    Ctl* ctl = c->ctl;
    BtlProc* a = ctl->a;
    void* b = ctl->b;
    s32 d = ctl->d;''', '''    BtlProc* a = fe10_native_model_pointer(c, 0);
    void* b = fe10_native_model_pointer(c, 1);
    s32 d = fe10_native_model_integer(c, 4);''')
    path = event / 'fn_800ECE7C.cpp'
    edit(path, '''    BtlProc* o = c->ctl->a4;
    MAct* a = c->ctl->a8;
    MAct* b = c->ctl->aC;
    int n = c->ctl->b4;
    Cmd* nc;
    switch (c->ctl->b0) {''', '''    BtlProc* o = (BtlProc*)fe10_native_model_pointer(c, 0);
    MAct* a = (MAct*)fe10_native_model_pointer(c, 1);
    MAct* b = (MAct*)fe10_native_model_pointer(c, 2);
    int n = fe10_native_model_integer(c, 4);
    Cmd* nc;
    switch (fe10_native_model_integer(c, 3)) {''')
    for old, new in (
        ('c->ctl->c4', 'fe10_native_model_definition(c)'),
        ('nc->ctl->h4 = c->ctl->h4;', 'fe10_native_model_set_mark(nc, fe10_native_model_mark(c));'),
        ('c->ctl->h4 = 0;', 'fe10_native_model_set_mark(c, 0);'),
        ('c->ctl->h4 = 2;', 'fe10_native_model_set_mark(c, 2);'),
        ('fn_80312344(m, c->ctl->m68);', 'fn_80312344(m, (f32 (*)[4])fe10_native_model_transform(c));'),
        ('fn_800E48C8(Cmd*, Vec);', 'fn_800E48C8(Cmd*, const Vec*);'),
        ('fn_800E48C8(c, pa);', 'fn_800E48C8(c, &pa);'),
    ):
        edit(path, old, new)
    path = event / 'fn_800EA3DC.c'
    edit(path, '#include "game/rE_800E5DE4/evproc.h"',
         '#include "game/rE_800E5DE4/evproc.h"\n' + header
         + '\nvoid fn_800E5DE4(EvProc*, void (*)(EvProc*), const char*);')
    edit(path, '''    EvAnimCtl* ctl = c->ctl;
    u16 kind = *(u16*)((u8*)ctl + 4);
    void* a = *(void**)&ctl->unkA8;''',
         '''    u16 kind = fe10_native_model_mark(c);
    void* a = fe10_native_model_pointer(c, 1);''')


def shop_dialogue(edit: Edit) -> None:
    scene_header = '#include "native_shop_scene.h"'
    owner = UI / 'fn_80205778.cpp'
    edit(owner, '#include "game/rI_801DD7D4/rlist.h"',
         '#include "game/rI_801DD7D4/rlist.h"\n' + scene_header)
    edit(owner, '''typedef struct Pr {
    u8 pad[0x40];
    IL l;
    int x4c, x50, x54, x58;
    u8 x5c, x5d, x5e;
    f32 x60;
    void* x64;
    int x68;
} Pr;''', '''typedef NativeShopSceneLayout<IL, void, void> Pr;
typedef char NativeShopStockSize[sizeof(IL) == sizeof(NativeShopStock) ? 1 : -1];
typedef char NativeShopTableOffset[__builtin_offsetof(Pr, x64) == __builtin_offsetof(NativeShopScene, x64) ? 1 : -1];''')
    edit(owner, 'n = (ILN*)fn_80079150(0x30);', 'n = (ILN*)fn_80079150(sizeof(ILN));')
    edit(owner, 'typedef struct It { u8 pad[0x26]; u8 x26; u8 p27[0x28 - 0x27]; } It;',
         'typedef struct It { void* item; u8 fields[0x26 - 4]; u8 x26; u8 tail; } It;')

    # Views used by the C++ shop commands share the same offsets as the constructor.
    for symbol in ('fn_shop.h', 'fn_80208264.cpp', 'fn_80208844.cpp'):
        source = UI / symbol
        edit(source, '#include "game/rI_801DD7D4/types.h"',
             '#include "game/rI_801DD7D4/types.h"\n' + scene_header)
        edit(source, '''typedef struct Sc {
    u8 pad[0x4c];
    W* x4c;
    W* x50;
    W* x54;
    RO* x58;
    u8 pad5c[2];
    u8 x5e;
    u8 pad5f;
'''+ ('    f32 x60;\n' if symbol == 'fn_80208844.cpp' else '    u8 pad60[4];\n')
             + '    Msgs* x64;\n    void* x68;\n} Sc;',
             'typedef NativeShopSceneLayout<NativeShopStock, W, RO> Sc;')
        edit(source, '''#if TARGET_PC
FE10_PROTO void fn_8014C2AC(p32arg);
#else
void fn_8014C2AC(int);
#endif''', 'void fn_8014C2AC(void*);')
        if symbol != 'fn_80208264.cpp':
            edit(source, 'static inline void setH(Sc* o, Msgs* m) { const char* s = m->x68; W* p = fn_801E5640(o, -0x1000, 0); if (p != NULL) p->x64 = s; }',
                 'static inline void setH(Sc* o, const void* table) { fe10_native_ui_set_help(o, fe10_native_ui_resource_reference(table, 0x68)); }')
            edit(source, '#define HELP(o, fld) {     const char* s = o->x64->fld;     W* p = fn_801E5640(o, -0x1000, 0);     if (p != NULL) {         p->x64 = s;     } }',
                 '#define HELP(o, field) { fe10_native_ui_set_help(o, fe10_native_ui_resource_reference((o)->x64, 0 ## field)); }')
            edit(source, '*(f32*)((u8*)o + 0x60)', '(o)->x60')
        if symbol == 'fn_80208264.cpp':
            edit(source, '''#define setHelp(o, e) { \\
    const char* s = e; \\
    W* p = fn_801E5640(o, -0x1000, 0); \\
    if (p != NULL) { \\
        p->x64 = s; \\
    } \\
}''', '#define setHelp(o, value) { fe10_native_ui_set_help(o, value); }')
        if symbol == 'fn_80208844.cpp':
            edit(source, 'static inline void setHf(Sc* o, const char* s) { W* p = fn_801E5640(o, -0x1000, 0); if (p != NULL) p->x64 = s; }',
                 'static inline void setHf(Sc* o, const char* s) { fe10_native_ui_set_help(o, s); }')

    source = UI / 'fn_802102C8.cpp'
    edit(source, '#include "game/rI_801DD7D4/rlist.h"', '#include "game/rI_801DD7D4/rlist.h"\n' + scene_header)
    edit(source, 'typedef struct Proc { u8 pad[0x5e]; u8 x5e; u8 pad5f[5]; P64* x64; } Proc;',
         'typedef NativeShopScene Proc;')
    edit(source, '''            LM* p = (LM*)fn_801E5640(o, -0x1000, 0);
            if (p != NULL) {
                p->x64 = s;
            }''', '            fe10_native_ui_set_help(o, s);')
    edit(source, '''        LM* p = (LM*)fn_801E5640(o, -0x1000, 0);
        if (p != NULL) {
            p->x64 = s;
        }''', '        fe10_native_ui_set_help(o, s);')

    for symbol, fields in (
        ('80208264', ('x6c', 'x28', 'xc', 'x7c', 'x2c', 'x48', 'x38', 'x14', 'x44')),
        ('80208844', ('x34', 'x1c', 'xc', 'x7c', 'x4', 'x70', 'x54', 'x74',
                      'x8', 'x64s', 'x58', 'x50', 'x5c', 'x78')),
        ('80207670', ('x14', 'x40', 'x74', 'x4c', 'x18', 'x10', 'x7c', 'x30', 'x24')),
        ('80206E14', ('x34',)),
        ('802102C8', ('x44', 'x50', 'x5c', 'x78', 'x3c')),
    ):
        for field in sorted(fields, key=len, reverse=True):
            # Include the following punctuation where one actual field is a prefix of another.
            if symbol == '80208844' and field == 'x4':
                edit(UI / f'fn_{symbol}.cpp', 'o->x64->x4)', 'fe10_native_ui_resource_reference(o->x64, 0x4))')
            else:
                edit(UI / f'fn_{symbol}.cpp', f'o->x64->{field}',
                     f'fe10_native_ui_resource_reference(o->x64, 0{field.removesuffix("s")})')

    for symbol in ('80205E50', '8020B408'):
        source = UI / f'fn_{symbol}.cpp'
        edit(source, '#include "game/helpbar.h"', '#include "game/helpbar.h"\n' + scene_header)
        edit(source, '''struct Dat { u8 p[0x70]; const char* x70; };
struct Sc { u8 p[0x50]; G3* a50; u8 p54[8]; u8 a5c; u8 a5d; u8 p5e[2]; f32 a60; Dat* a64; };''',
             'typedef NativeShopSceneLayout<NativeShopStock, G3, void> Sc;')
        edit(source, 'fn_80079150(0x48)', 'fn_80079150(sizeof(G3))')
        edit(source, 'setHelp(s, s->a64->x70);', 'setHelp(s, fe10_native_ui_resource_reference(s->x64, 0x70));')
        for field in ('50', '5c', '5d', '60'):
            edit(source, f's->a{field}', f's->x{field}')

    # Both versions read the side's dialogue table and write the same help-bar field.
    for symbol in ('802082E8', '8020D8A0'):
        edit(automatic(symbol), '#include "game/auto/m2c_prelude.h"',
             '#include "game/auto/m2c_prelude.h"\n' + scene_header + '\n#include "combat_action_state.h"')
        edit(automatic(symbol), 'extern u8 lbl_803CA870[0x130];', 'extern CombatActionState lbl_803CA870;')
        edit(automatic(symbol), f'''void fn_{symbol}(s8 *arg0) {{
    s32 temp_r31;
    s8 *temp_r3;
    s8 *temp_r6;

    switch ((s32) M2C_FIELD(lbl_803CA870, u8 *, 0xC)) {{ /* irregular */
    case 0x81:
        fn_8014C2AC(M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x64), s32 *, 0x28));
        return;
    case 0x80:
        fn_8014C2AC(M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x64), s32 *, 0x14));
        temp_r6 = M2C_FIELD(arg0, s8 **, 0x64);
        temp_r31 = M2C_FIELD(temp_r6, s32 *, 0x64);
        temp_r3 = fn_801E5640(arg0, -0x1000, 0, temp_r6);
        if (temp_r3 != NULL) {{
            M2C_FIELD(temp_r3, s32 *, 0x64) = temp_r31;
        }}
        fn_80083DC4(arg0, 8);
        return;
    }}
}}''', f'''void fn_{symbol}(NativeShopScene *shop) {{
    switch (lbl_803CA870.action) {{
    case 0x81:
        fn_8014C2AC(fe10_native_ui_resource_reference(shop->x64, 0x28));
        return;
    case 0x80:
        fn_8014C2AC(fe10_native_ui_resource_reference(shop->x64, 0x14));
        fe10_native_ui_set_help(shop, fe10_native_ui_resource_reference(shop->x64, 0x64));
        fn_80083DC4(shop, 8);
        return;
    }}
}}''')
    for symbol in ('80208A04', '8020DFBC', '8020B170'):
        source = automatic(symbol)
        edit(source, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n' + scene_header)
        if symbol == '8020B170':
            edit(source, 'FE10_PROTO void fn_8014C2AC(void *, ...);', 'FE10_PROTO void fn_8014C2AC(void *);')
            edit(source, f'''void fn_{symbol}(s8 *arg0) {{
    s32 temp_r31;
    s8 *temp_r3;
    s8 *temp_r4;
    s8 *temp_r6;

    temp_r4 = M2C_FIELD(arg0, s8 **, 0x64);
    fn_8014C2AC(M2C_FIELD(temp_r4, s32 *, 0x3C), temp_r4);
    temp_r6 = M2C_FIELD(arg0, s8 **, 0x64);
    temp_r31 = M2C_FIELD(temp_r6, s32 *, 0x78);
    temp_r3 = fn_801E5640(arg0, -0x1000, 0, temp_r6);
    if (temp_r3 != NULL) {{
        M2C_FIELD(temp_r3, s32 *, 0x64) = temp_r31;
    }}
}}''', f'''void fn_{symbol}(NativeShopScene *shop) {{
    fn_8014C2AC(fe10_native_ui_resource_reference(shop->x64, 0x3C));
    fe10_native_ui_set_help(shop, fe10_native_ui_resource_reference(shop->x64, 0x78));
}}''')
        else:
            edit(source, 'FE10_PROTO char * fn_800D0AE4(int, int, ...);', 'FE10_PROTO char * fn_800D0AE4(int, int);')
            edit(source, f'void fn_{symbol}(s8 *arg0)', f'void fn_{symbol}(NativeShopScene *arg0)')
            edit(source, '(M2C_FIELD(arg0, f32 *, 0x60) * temp_f1), temp_f1',
                 '(arg0->x60 * temp_f1)')
            edit(source, 'M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x64), s32 *, 0x20)',
                 'fe10_native_ui_resource_reference(arg0->x64, 0x20)')
    for symbol in ('80111074', '80110BFC'):
        source = automatic(symbol)
        edit(source, '#include "game/auto/m2c_prelude.h"',
             '#include "game/auto/m2c_prelude.h"\n#include "native_item_slot_storage.h"')
        edit(source, 'M2C_FIELD(arg0, u8 *, 4)', '((NativeItemSlot*)arg0)->uses')
    edit(automatic('80110BFC'), 'fn_8010B228(char *);', 'fn_8010B228(const char *);')


SHOP_STOCK_FALLBACKS = ('fn_80206310', 'fn_8020B8C8')


def shop_stock_fallback_source(name: str, source: str) -> str:
    for old, new in (
        ('void fn_8014BED4(int, void*);', 'void fn_8014BED4(const char*, void*);'),
        ('n = *(LS**)((u8*)o + 0x48);', 'n = (LS*)o->l.next;'),
        ('e = (LS*)((u8*)o + 0x44);', 'e = (LS*)&o->l.prev;'),
        ('*(f32*)((u8*)o + 0x60)', 'o->x60'),
        ('fn_8014BED4(*(int*)o->x64, o);',
         'fn_8014BED4(fe10_native_ui_resource_reference(o->x64, 0), o);'),
    ):
        if old not in source:
            raise ValueError(f'{name}: native stock dialogue edit no longer applies to {old!r}')
        source = source.replace(old, new)
    return source
