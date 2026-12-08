"""Use native command callbacks with compact, arena-relative Prim2D links."""

from native_call_overlay import Edit, GAME, automatic


PRIM = GAME / 'rJ_800799AC'
MODEL = GAME / 'rK_800CF8BC'
AI = GAME / 'rM_8014C9F8'


def render_queue_edits(edit: Edit) -> None:
    command_storage(edit)
    command_callbacks(edit)
    animated_model(edit)
    ai_battle_specs(edit)
    ai_candidate_order(edit)


def command_storage(edit: Edit) -> None:
    writer = PRIM / 'fn_8007DEE4.cpp'
    edit(writer, '#include "native_render_color.h"', '#include "prim2d_queue_storage.h"')
    edit(writer, '''struct Mat8 {
    u32 w[8];
};

struct Col3 {
    u32 w[3];
};

struct GState {
    GState* self;   /* 0x00 */
    u32 size;       /* 0x04 */
    u8 pad08[4];
    u8* list;       /* 0x0C */
    int v10;        /* 0x10 */
    int v14;        /* 0x14 */
    u32 v18;        /* 0x18 */
    u8 pad1C[4];
    u16 flags;      /* 0x20 */
    u8 alpha;       /* 0x22 */
    u8 v23;         /* 0x23 */
    u8 v24;         /* 0x24 */
    u8 pad25[3];
    f32 time;       /* 0x28 */
    int v2C;        /* 0x2C */
    int v30;        /* 0x30 */
    Mat8 mat;       /* 0x34 */
    Col3 color;     /* 0x54 */
    f32 m60[13];    /* 0x60 */
    f32 v94;        /* 0x94 */
    f32 v98;        /* 0x98 */
    f32 v9C;        /* 0x9C */
    f32 vA0;        /* 0xA0 */
    u8 padA4[4];
    u8 mode;        /* 0xA8 */
    u8 vA9;         /* 0xA9 */
};

''', '')
    for old, new in (
        ('*(u8**)(lbl_804CB5C0->list + 4)', 'prim2d_link_load(lbl_804CB5C0->list + 4)'),
        ('*(u8**)(g->list + 4)', 'prim2d_link_load(g->list + 4)'),
        ('prev = n, n = *(u8**)n', 'prev = n, n = prim2d_link_load(n)'),
        ('*(u8**)prev = *(u8**)n;', 'prim2d_link_store(prev, prim2d_link_load(n));'),
        ('*(u8**)n = lbl_804CB5C0->list;', 'prim2d_link_store(n, lbl_804CB5C0->list);'),
        ('u32* g = (u32*)lbl_804CB5C0;\n    g[2] = g[0] + 0xAC;',
         'GState* g = lbl_804CB5C0;\n    g->cursor = (u8*)(g->self + 1);'),
        ('*(s16*)((u8*)lbl_804CB5C0 + 0x90)', 'lbl_804CB5C0->nodeCount'),
        ('*(s16*)((u8*)lbl_804CB5C0 + 0x92)', 'lbl_804CB5C0->commandCount'),
        ('u8** list = *(u8***)((u8*)lbl_804CB5C0 + 8);',
         'GState* state = lbl_804CB5C0;\n'
         '    __UINTPTR_TYPE__ cursor = (__UINTPTR_TYPE__)state->cursor;\n'
         '    cursor = (cursor + sizeof(u8*) - 1) & ~(__UINTPTR_TYPE__)(sizeof(u8*) - 1);\n'
         '    u8** list = (u8**)cursor;'),
        ('*(u8***)((u8*)lbl_804CB5C0 + 8) = list + (lbl_804CB5C0->nodeCount + 1);',
         'state->cursor = (u8*)(list + state->nodeCount + 1);'),
        ('c != 0; c = *(u8**)c', 'c != 0; c = prim2d_link_load(c)'),
        ('*(u8**)((u8*)g + 8)', 'g->cursor'),
        ('*(u8**)((u8*)lbl_804CB5C0 + 8)', 'lbl_804CB5C0->cursor'),
        ('*(int*)(n + 4) = 0;', 'prim2d_link_store(n + 4, 0);'),
        ('*(u8**)c = prim2d_link_load(lbl_804CB5C0->list + 4);',
         'prim2d_link_store(c, prim2d_link_load(lbl_804CB5C0->list + 4));'),
        ('prim2d_link_load(lbl_804CB5C0->list + 4) = c;',
         'prim2d_link_store(lbl_804CB5C0->list + 4, c);'),
        ('case 11:\n        size = 0x18;\n        break;\n    case 12:\n        size = 0x18;',
         'case 11:\n        size = 0x10 + sizeof(Prim2dCallbackPayload<Prim2dCallback>);\n        break;\n'
         '    case 12:\n        size = 0x10 + sizeof(Prim2dCallbackPayload<Prim2dColoredCallback>);'),
    ):
        edit(writer, old, new)
    for symbol, callback in (('80080910', 'Prim2dCallback'), ('80080928', 'Prim2dColoredCallback')):
        edit(writer, f'''void fn_{symbol}(int a, int b) {{
    u8* c = CUR();
    *(int*)(c + 0x10) = a;
    *(int*)(c + 0x14) = b;
}}''', f'''void fn_{symbol}({callback} callback, void* argument) {{
    prim2d_callback_store(CUR(), callback, argument);
}}''')

    reader = PRIM / 'fn_8007F048.cpp'
    include = '#include "game/rJ_800799AC/types.h"'
    edit(reader, include, include + '\n#include "prim2d_queue_storage.h"')
    edit(reader, '    PrimCmd* next; /* 0x00 */\n    u8 type;       /* 0x04 */',
         '    u32 next;      /* 0x00 */\n    u8 type;       /* 0x04 */\n    u8 size;\n    u8 pad06[2];')
    edit(reader, '''        struct {
            void (*fn)(void*); /* 0x10 */
            void* arg;  /* 0x14 */
        } cb;
        struct {
            void (*fn)(void*, RGBA*, u32, u8, f32); /* 0x10 */
            void* arg;  /* 0x14 */
        } cb2;
''', '')
    edit(reader, '    RGBA t2;\n', '')
    edit(reader, 'c != 0; c = c->next', 'c != 0; c = (PrimCmd*)prim2d_link_load(&c->next)')
    edit(reader, '''        case 11:
            c->cb.fn(c->cb.arg);
            break;
        case 12:
            t2.r = c->col.r;
            t2.g = c->col.g;
            t2.b = c->col.b;
            t2.a = c->col.a;
            c->cb2.fn(c->cb2.arg, &t2, alpha, s, c->z);
            break;''', '''        case 11: {
            Prim2dCallbackPayload<Prim2dCallback> draw = prim2d_callback_load<Prim2dCallback>(c);
            draw.callback(draw.argument);
            break;
        }
        case 12: {
            Prim2dCallbackPayload<Prim2dColoredCallback> draw = prim2d_callback_load<Prim2dColoredCallback>(c);
            fe10_rgba color = {c->col.r, c->col.g, c->col.b, c->col.a};
            draw.callback(draw.argument, &color, alpha, s, c->z);
            break;
        }''')

    render = PRIM / 'fn_8007F874.cpp'
    edit(render, include, include + '\n#include "prim2d_queue_storage.h"')
    edit(render, '''struct GState2 {
    u8 pad00[0x94];
    f32 v94;
    f32 v98;
    f32 v9C;
    f32 vA0;
    u32 tick;
    u8 padA8;
    u8 vA9;
};

extern GState2* lbl_804CB5C0;
''', '')
    edit(render, 'GState2* g;', 'GState* g;')
    edit(render, '*(void**)(k + 4)', 'prim2d_link_load(k + 4)')


def command_callbacks(edit: Edit) -> None:
    callers = (
        ('rN_8025EEF0', '80286FC0', '80080910', 'void* f, void* m', ''),
        ('rN_8025EEF0', '802845C8', '80080910', 'void* f, void* a', ''),
        ('rN_8025EEF0', '8027DA1C', '80080910', 'void* f, void* p', ''),
        ('rL_80133EB4', '80144938', '80080910', 'void (*)(DP2*), DP2*', 'extern '),
        ('rL_80133EB4', '80146BAC', '80080910', 'void*, void*', 'extern '),
        ('rK_800CF8BC', '800D2560', '80080928', 'void*, void*', ''),
        ('rK_800CF8BC', '800D194C', '80080928', 'void*, void*', ''),
        ('rJ_800799AC', '8008C594', '80080910', 'void*, void*', ''),
        ('rI_801DD7D4', '8021B14C', '80080928', 'void*, void*', ''),
        ('rI_801DD7D4', '8021ABE4', '80080910', 'void*, void*', ''),
        ('rI_801DD7D4', '80219018', '80080910', 'void*, void*', ''),
        ('rG_800A3D88', '800C48A8', '80080910', 'void (*)(void*), void*', ''),
        ('rF_8017F400', '801820CC', '80080910', 'void*, void*', 'extern '),
        ('rF_8017F400', '801B6738', '80080910', 'void*, void*', 'extern '),
    )
    for region, name, symbol, legacy_parameters, linkage in callers:
        path = GAME / region / f'fn_{name}.cpp'
        edit(path, f'#if TARGET_PC\n{linkage}FE10_PROTO void fn_{symbol}(ptr32<const void>, ptr32<const void>);\n'
             f'#else\n{linkage}void fn_{symbol}({legacy_parameters});\n#endif\n', '#include "prim2d_queue.h"\n')
    for region, name, decl in (
        ('rI_801DD7D4', '80217DF8', 'void fn_80080910(void*, void*);'),
        ('rF_8017F400', '801A6220', 'extern void fn_80080910(void (*)(void*), void*);'),
    ):
        path = GAME / region / f'fn_{name}.cpp'
        edit(path, decl + '\n', '#include "prim2d_queue.h"\n')

    for region, name, callback in (
        ('rN_8025EEF0', '80286FC0', '80287138'),
        ('rN_8025EEF0', '802845C8', '802852F4'),
        ('rJ_800799AC', '8008C594', '8008CA90'),
        ('rF_8017F400', '801B6738', '801B6698'),
        ('rF_8017F400', '801B6738', '801B66E8'),
    ):
        path = GAME / region / f'fn_{name}.cpp'
        cast = '(void*)' if name == '801B6738' else ''
        edit(path, f'fn_80080910({cast}fn_{callback}, 0)',
             f'fn_80080910(prim2d_draw_without_argument<fn_{callback}>, 0)')
    edit(GAME / 'rN_8025EEF0/fn_802845C8.cpp', 'void fn_802852F4(void*);', 'void fn_802852F4(void);')
    for region, name, symbol in (
        ('rN_8025EEF0', '8027DA1C', '8027D7CC'),
        ('rF_8017F400', '801820CC', '80182D24'),
        ('rF_8017F400', '801B6738', '8001A4DC'),
    ):
        edit(GAME / region / f'fn_{name}.cpp', f'fn_80080910((void*)fn_{symbol},',
             f'fn_80080910(fn_{symbol},')

    # These callback definitions accept a concrete object, then use it exclusively as that type.
    for region, name, type_, var in (
        ('rN_8025EEF0', '8027D7CC', 'u8', 'p'),
        ('rL_80133EB4', '801445E8', 'u8', 'o'),
        ('rI_801DD7D4', '802170E8', 'Sci', 's'),
        ('rG_800A3D88', '800C43C4', 'Quad', 'q'),
    ):
        edit(GAME / region / f'fn_{name}.cpp', f'void fn_{name}({type_}* {var}) {{',
             f'void fn_{name}(void* argument) {{\n    {type_}* {var} = ({type_}*)argument;')
    edit(GAME / 'rL_80133EB4/fn_80144938.cpp', 'extern void fn_801445E8(DP2*);',
         'extern void fn_801445E8(void*);')

    for name, owner, callback, type_ in (
        ('800D2560', '800D27E0', '800D2690', 'Mov2'),
        ('800D194C', '800D194C', '800D1B4C', 'MovProc'),
    ):
        path = MODEL / f'fn_{name}.cpp'
        function_start = f'void fn_{owner}({type_}* p) {{' if name == '800D194C' else f'void fn_{owner}({type_}* p,'
        edit(path, function_start,
             f'static void draw_movie(void* argument, fe10_rgba* color, int alpha, int scale, f32 z) {{\n'
             f'    Color rgba = {{color->r, color->g, color->b, color->a}};\n'
             f'    fn_{callback}(({type_}*)argument, rgba, alpha, scale, z);\n'
             '}\n\n'
             + function_start)
        edit(path, f'fn_80080928(fn_{callback}, p)', 'fn_80080928(draw_movie, p)')
    edit(GAME / 'rI_801DD7D4/fn_8021B14C.cpp',
         '#if TARGET_PC\nFE10_PROTO void fn_8021BB04(void* p, void* a, ptr32<const void>, ptr32<const void>, f32 t);\n'
         '#else\nvoid fn_8021BB04(void* p, void* a, void* b, void* c, f32 t);\n#endif',
         'void fn_8021BB04(void* p, fe10_rgba* color, int alpha, int scale, f32 depth);')

    path = GAME / 'rE_800E5DE4/fn_800F3360.c'
    edit(path, '#if TARGET_PC\nextern FE10_PROTO void fn_80080910(int, int);\n'
         '#else\nextern void fn_80080910(void*, int);\n#endif', '#include "prim2d_queue.h"')
    edit(path, 'void fn_800F3984(void) {',
         'void fn_800F3984(void);\n\n'
         'static void draw_map_overlay(void* argument) {\n'
         '    (void)argument;\n    fn_800F3984();\n}\n\n'
         'void fn_800F3984(void) {')
    edit(path, 'fn_80080910(fn_800F3984, 0)', 'fn_80080910(draw_map_overlay, 0)')


def animated_model(edit: Edit) -> None:
    # Share the typed model fields used by the local C++ constructors and the C callbacks.
    for symbol in ('800E1E00', '800E24F8', '800E28E4'):
        path = MODEL / f'fn_{symbol}.cpp'
        edit(path, '#include "game/rK_800CF8BC/types.h"',
             '#include "game/rK_800CF8BC/types.h"\n#include "proc_layout.h"')
        edit(path, '    u8 pad4[0x14];\n    ModelProc* parent; /* 0x18 */\n'
             '    ModelProc* child;  /* 0x1C */\n    u8 pad20[4];\n'
             '    ModelProc* next;   /* 0x24 */\n    u8 pad28[8];',
             '    u8 untilParent[FE10_PROC_PARENT_OFFSET - sizeof(void*)];\n'
             '    ModelProc* parent;\n    ModelProc* child;\n    void* nextSibling;\n'
             '    ModelProc* next; // Older sibling, the scheduler\'s prev field.\n'
             '    u8 belowLinks[FE10_PROC_PAYLOAD_OFFSET - 10 * sizeof(void*)];')
        edit(path, '    u8 pad14[4];\n    u32 flags;', '    u32 seed;\n    u32 flags;')
        edit(path, 'fn_80078CCC(0xC8, "", 0)', 'fn_80078CCC(sizeof(ModelData), "", 0)')
    owner = MODEL / 'fn_800E1E00.cpp'
    edit(owner, 'int fn_800E4674(ModelProc* p) {', '''void* fe10_native_model_host(ModelProc* proc) {
    return proc->d->h;
}

u32 fe10_native_model_flags(ModelProc* proc) {
    return proc->d->flags;
}

u16 fe10_native_model_definition_flags(ModelProc* proc) {
    return proc->d->def ? proc->d->def->flags : 0;
}

s16 fe10_native_model_priority(ModelProc* proc) {
    return proc->d->x8;
}

const char* fe10_native_model_definition_name(ModelProc* proc) {
    return proc->d->def ? proc->d->def->name : 0;
}

void fe10_native_model_set_seed(ModelProc* proc, u32 seed) {
    proc->d->seed = seed;
}

int fn_800E4674(ModelProc* p) {''')
    for name in ('800E2D14', '800E2CA4', '800E3614', '800E56B8'):
        edit(automatic(name), '#include "game/auto/m2c_prelude.h"',
             '#include "game/auto/m2c_prelude.h"\n#include "native_animated_model.h"')

    path = automatic('800E56B8')
    edit(path, '#if TARGET_PC\nFE10_PROTO void fn_80080910(int, int);\n'
         '#else\nM2C_UNK fn_80080910();\n#endif\nextern u8 fn_800E3594[0x80];',
         '#include "prim2d_queue.h"\nvoid fn_800E3594(void*);')
    edit(path, 'FE10_PROTO void fn_8007E4E4(float, float, float, float, ...);',
         'FE10_PROTO void fn_8007E4E4(float, float, float, float);')
    edit(path, '    s32 temp_r3;\n    s32 temp_r31;\n    s8 *temp_r4;\n    s32 temp_r5;\n\n'
         '    temp_r4 = M2C_FIELD(arg0, s8 **, 0x30);\n'
         '    temp_r31 = M2C_FIELD(temp_r4, s32 *, 0);\n'
         '    if (temp_r31 != 0) {\n'
         '        temp_r5 = M2C_FIELD(temp_r4, s32 *, 0x18);\n'
         '        if (!(temp_r5 & 8) && !(M2C_FIELD(M2C_FIELD(temp_r4, s8 **, 0xC4), u16 *, 8) & 7)) {',
         '    void *host = fe10_native_model_host(arg0);\n'
         '    if (host != NULL) {\n'
         '        u32 flags = fe10_native_model_flags(arg0);\n'
         '        if (!(flags & 8) && !(fe10_native_model_definition_flags(arg0) & 7)) {')
    edit(path, 'temp_r5 & 0x100', 'flags & 0x100')
    edit(path, 'temp_r31', 'host')
    edit(path, '        temp_r3 = M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), s16 *, 8);\n'
         '        fn_8007E4E4(temp_r3, lbl_804CD8D8, lbl_804CD8D8, (f32) temp_r3, lbl_804CD8FC);',
         '        fn_8007E4E4(lbl_804CD8D8, lbl_804CD8D8, fe10_native_model_priority(arg0), lbl_804CD8FC);')
    edit(automatic('800E3594'), 'void fn_800E3594(s8 *a){', 'void fn_800E3594(void *host){ s8 *a = host;')
    edit(automatic('800E3614'), 'M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), s32 *, 0x18)',
         'fe10_native_model_flags(arg0)')
    path = automatic('800E2D14')
    edit(path, 'fn_800E272C(char *);', 'fn_800E272C(const char *);')
    edit(path, '''    s32 var_r3;
    s8 *temp_r3;

    temp_r3 = M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), s8 **, 0xC4);
    if (temp_r3 == NULL) {
        var_r3 = 0;
    } else {
        var_r3 = M2C_FIELD(temp_r3, s32 *, 4);
    }
    if (fn_800E272C(var_r3) == 0) {''',
         '    if (fn_800E272C(fe10_native_model_definition_name(arg0)) == 0) {')
    path = automatic('800E2CA4')
    edit(path, 'fn_800E24F8(char *);', 'fn_800E24F8(const char *);')
    edit(path, '''    s32 var_r3;
    s8 *temp_r3;
    s8 *temp_r3_2;

    M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), s32 *, 0x14) = fn_8017FA1C();
    temp_r3 = M2C_FIELD(arg0, s8 **, 0x30);
    if (M2C_FIELD(temp_r3, s32 *, 0x18) & 0x8000) {
        temp_r3_2 = M2C_FIELD(temp_r3, s8 **, 0xC4);
        if (temp_r3_2 == NULL) {
            var_r3 = 0;
        } else {
            var_r3 = M2C_FIELD(temp_r3_2, s32 *, 4);
        }
        fn_800E24F8(var_r3);''', '''    fe10_native_model_set_seed(arg0, fn_8017FA1C());
    if (fe10_native_model_flags(arg0) & 0x8000) {
        fn_800E24F8(fe10_native_model_definition_name(arg0));''')


def ai_battle_specs(edit: Edit) -> None:
    for symbol in ('80157548', '8015797C'):
        path = AI / f'fn_{symbol}.cpp'
        edit(path, 'struct BA { Unit* u; s8 x; s8 y; u8 p; u8 e; int a; int b; };',
             '#include "native_ai_battle_spec.h"')
        edit(path, 'extern BA lbl_80386EE0, lbl_80386EF0, lbl_80386F00, lbl_80386F10;\n', '')
    path = AI / 'fn_80157548.cpp'
    edit(path, 'extern BA lbl_80386F20;\nextern BA lbl_80386F30;\n', '')
    edit(path, 'BA b2 = lbl_80386F30;', 'BA b2 = {0, 0, 0, -1, 1, 0, 1, 0, 0, 0};')
    edit(path, 'BA b1 = lbl_80386F20;', 'BA b1 = {0, 0, 0, -1, 1, 0, 1, 0, 0, 0};')
    edit(path, 'b1.a = (int)fn_80066D18(t);', 'b1.a = fn_80066D18(t);')
    path = AI / 'fn_8015797C.cpp'
    edit(path, 'extern BA lbl_80386F40, lbl_80386F50;\n', '')
    edit(path, 'struct Obj { u8 d[0x28]; };', '#include "native_item_slot_storage.h"')
    edit(path, 'Obj o;', 'NativeItemSlot o;')
    edit(path, 'Obj o2;', 'NativeItemSlot o2;')
    for variable, address, index, mode in (
        ('b2', '80386EF0', 0, 0), ('b1', '80386EE0', 0, 0),
        ('b2', '80386F50', 0, 1), ('b1', '80386F40', -1, 1),
    ):
        edit(path, f'BA {variable} = lbl_{address};',
             f'BA {variable} = {{0, 0, 0, {index}, {mode}, 0, 1, 0, 0, 0}};')
    edit(path, 'b1.a = (int)&o2;', 'b1.a = &o2;')

    for symbol in ('80110BB4', '80110D00'):
        path = automatic(symbol)
        edit(path, '#include "game/auto/m2c_prelude.h"',
             '#include "game/auto/m2c_prelude.h"\n#include "native_item_slot_storage.h"')
    edit(automatic('80110BB4'), 's32 fn_80110BB4(s8 *arg0, s8 *arg1) {\n'
         '    fn_80110D38(arg0);\n'
         '    M2C_FIELD(arg0, s8 **, 0) = arg1;\n'
         '    M2C_FIELD(arg0, u8 *, 4) = (u8) M2C_FIELD(arg1, u8 *, 0x1B);',
         's32 fn_80110BB4(NativeItemSlot *slot, s8 *item) {\n'
         '    fn_80110D38(slot);\n'
         '    slot->item = item;\n'
         '    slot->uses = (u8)M2C_FIELD(item, u8 *, 0x1B);')
    edit(automatic('80110D00'), 's32 fn_80110D00(s8* slot, s32 uses) {\n    *(u8*)(slot + 4) = uses;',
         's32 fn_80110D00(NativeItemSlot* slot, s32 uses) {\n    slot->uses = uses;')
    trap = GAME / 'rO_80065D64/fn_80065D64.cpp'
    edit(trap, 'extern u8 lbl_803CB790[];', '#include "native_item_slot_storage.h"\n'
         'static NativeItemSlot trapItem;')
    for call in ('fn_80111B34', '__register_global_object', 'fn_80110BB4', 'fn_80110D00'):
        edit(trap, f'{call}(lbl_803CB790', f'{call}(&trapItem')
    edit(trap, 'return lbl_803CB790;', 'return &trapItem;')


def ai_candidate_order(edit: Edit) -> None:
    result_header = '''/* lbl_804183F0: AI state. */
struct AiCfg {
    u8 b0;       /* 0x00 */
    u8 b1;       /* 0x01 */
    u8 flags;    /* 0x02 */
    u8 pad3[5];
    int op;      /* 0x08 */
    int padC;
'''
    state_tail = '''    u8 done;     /* 0x22C */
    u8 pad22D[0x250 - 0x22D];
};'''
    edit(AI / 'ai.h', result_header + '    int res[0x87]; /* 0x10 */\n\n' + state_tail,
         '#include "native_ai_config.h"')
    edit(GAME / 'rQ_80163178/types.h', result_header
         + '    int res[5];  /* 0x10 */\n    Unit* order[0x80]; /* 0x24 */\n'
         '    Unit** cursor; /* 0x224 */\n    u8 pad228[4];\n' + state_tail,
         '#include "native_ai_config.h"')
    for symbol in ('8015F2DC', '8015F408', '8015F680', '80160018'):
        path = AI / f'fn_{symbol}.cpp'
        edit(path, '#define CFGLIST (*(Unit***)&lbl_804183F0.res[0x85])\n'
             '#define CFGPASS (lbl_804183F0.res[0x86])\n\n', '')
        edit(path, 'lbl_804183F0.res[0x86]', 'lbl_804183F0.pass')
        if symbol == '8015F680':
            edit(path, 'Unit*** list = (Unit***)&lbl_804183F0.res[0x85];',
                 'Unit*** list = &lbl_804183F0.cursor;')
            edit(path, 'lbl_804183F0.res[0x85] = (int)&lbl_804183F0.res[5];',
                 'lbl_804183F0.cursor = lbl_804183F0.order;')
        else:
            edit(path, '(*(Unit***)&lbl_804183F0.res[0x85])++', 'lbl_804183F0.cursor++')
    edit(AI / 'fn_8015F914.cpp', '(*(Unit***)&lbl_804183F0.res[0x85]) -= 1;',
         '--lbl_804183F0.cursor;')
    edit(AI / 'fn_8015A6B0.cpp', 'lbl_804183F0.res[0x86]', 'lbl_804183F0.pass')
    edit(AI / 'fn_8015F2DC.cpp', '*(int*)((u8*)&lbl_804183F0 + 0x228)', 'lbl_804183F0.pass')
    path = GAME / 'rI_801DD7D4/fn_80234954.cpp'
    edit(path, 'extern u8 lbl_804183F0[0x300];', '#include "native_ai_config.h"\nextern AiCfg lbl_804183F0;')
    edit(path, 'lbl_804183F0[2]', 'lbl_804183F0.flags')
    edit(path, 'lbl_804183F0[0x22c]', 'lbl_804183F0.done')
    path = automatic('80163164')
    edit(path, 'extern u8 lbl_804183F0[0x250];', '#include "native_ai_config.h"\nAiCfg lbl_804183F0;')
    edit(path, 'memset(lbl_804183F0, 0, 0x250)', 'memset(&lbl_804183F0, 0, sizeof(lbl_804183F0))')
