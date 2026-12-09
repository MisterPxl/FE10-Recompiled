"""Adapt native engine signatures after identifying the original argument types."""

from native_call_overlay import Edit, GAME, automatic


EVENTS = GAME / 'rE_800E5DE4'


def battle_and_menu_edits(edit: Edit) -> None:
    battle = GAME / 'rB_8002E1C4'
    edit(battle / 'fn_8002F220.cpp', 'int fn_80123D1C(WU* u);', 's16 fn_80123D1C(WU* u);')
    edit(battle / 'fn_8002F220.cpp',
         '(int)((char*)fn_80123D1C(u) + t * 2); /* the cast only fixes the add operand order */',
         '(fn_80123D1C(u) + t * 2);')

    edit(automatic('8002C1C4'), 'void fn_8002C1C4(s32 arg0, s32 arg1) {',
         'void fn_8002C1C4(void *battle_unit, s32 arg1) {\n    u8 *arg0 = battle_unit;')
    edit(automatic('8002C1C4'), 'M2C_UNK fn_8006D19C();',
         'void fn_8006D19C(void *, int, u8 *);')

    combat_menu = GAME / 'rT_80026898/fn_80048260.cpp'
    edit(combat_menu, 'FE10_PROTO void fn_8002C1C4(ptr32<const void>, int);',
         'FE10_PROTO void fn_8002C1C4(void*, int);')
    for name in ('800484AC', '800485B8'):
        edit(automatic(name), f'void fn_{name}(int a)', f'void fn_{name}(void *a)')
        edit(combat_menu, f'FE10_PROTO void fn_{name}(ptr32<const void>);',
             f'FE10_PROTO void fn_{name}(void*);')

    for name in ('8004B2A8', '8004B610'):
        edit(automatic(name), f'void fn_{name}(s32 arg0, s32 arg1)',
             f'void fn_{name}(void *arg0, void *arg1)')
    edit(automatic('8004AFB8'), 'void fn_8004AFB8(s32 arg0)', 'void fn_8004AFB8(void *arg0)')
    edit(automatic('8004AFB8'), 's32 temp_r30;', 'u8 *temp_r30;')
    edit(automatic('8004AFB8'), 'M2C_UNK fn_8011A36C();', 'void fn_8011A36C(void *);')
    edit(automatic('8004AEF0'), 'void fn_8004AEF0(s32 arg0)', 'void fn_8004AEF0(void *arg0)')
    # This symbol holds an item record in place. Pass its address rather than its first field.
    edit(automatic('8004AEF0'), 'FE10_PROTO extern void *lbl_804CB3E8;',
         'FE10_PROTO extern u8 lbl_804CB3E8[];')

    # Both menu variants use the common native pointer at the start of the command state.
    edit(automatic('80049E2C'), 'extern u8 lbl_803CA870[0x130];',
         'extern struct { void *active_unit; } lbl_803CA870;')
    edit(automatic('80049E2C'), 'void fn_80049E2C(s32 arg0)', 'void fn_80049E2C(void *arg0)')
    edit(automatic('80049E2C'), 'M2C_FIELD(lbl_803CA870, s32 *, 0)', 'lbl_803CA870.active_unit')
    edit(automatic('8004A278'), 'struct S870 { s32 a; s32 b; u8 pad[0x128]; };',
         'struct S870 { void *active_unit; };')
    edit(automatic('8004A278'), 'void fn_8004A278(s32 arg0)', 'void fn_8004A278(void *arg0)')
    edit(automatic('8004A278'), 'lbl_803CA870.a, arg0', 'lbl_803CA870.active_unit, arg0')

    edit(automatic('80044C64'), 's32 temp_r3;', 'void *temp_r3;')


def event_edits(edit: Edit) -> None:
    # The scene selection is already represented by a native pointer in the target declaration.
    edit(EVENTS / 'fn_800ECCCC.c', 'int g = fn_8013B9A8();', 'void* g = fn_8013B9A8();')

    # C and C++ share the already declared Vec by-value ABI for these two messages.
    edit(EVENTS / 'evproc.h', 'fe10_vec3 pos, void* parent', 'Vec pos, void* parent')
    edit(EVENTS / 'fn_800EDB70.c', 'fe10_vec3 posv, void* parent', 'Vec posv, void* parent')
    edit(EVENTS / 'fn_800EDB70.c', 'Vec* pos = (Vec*)&posv;', 'Vec* pos = &posv;')
    for name in ('800EB988', '800EBB74'):
        edit(EVENTS / f'fn_{name}.cpp', 'fn_800EE1BC(const Vec&, BtlProc*);', 'fn_800EE1BC(Vec, BtlProc*);')
    aftermath = GAME / 'rG_800A3D88/fn_800ABFB8.cpp'
    edit(aftermath, 'fn_800EE1BC(Vec*, Bat*);', 'fn_800EE1BC(Vec, Bat*);')
    edit(aftermath, 'fn_800EE1BC(&v1, b);', 'fn_800EE1BC(v1, b);')

    # TEV stage, texture map and texture coordinate are numeric IDs (including the 0xFF sentinel).
    material = EVENTS / 'fn_800FB9D0.cpp'
    for name in ('80011E28', '80011EB4', '80011F38'):
        edit(material, f'ptr32<void> fn_{name}(void);', f'u32 fn_{name}(void);')
    edit(material, 'fn_80021CB4(ptr32<const void>, int, int, int);',
         'fn_80021CB4(int, int, int, int);')
    for name in ('80021F7C', '80021E20', '80021D18', '80021E8C', '80021D9C', '80022158'):
        edit(material, f'fn_{name}(ptr32<const void>,', f'fn_{name}(u32,')
    edit(material, 'fn_80022254(void*, ptr32<const void>);', 'fn_80022254(void*, u32);')
    edit(material, 'extern void fn_80021EF8(void*, int);', 'extern void fn_80021EF8(u32, int);')
    for local, name in (('g', '80011E28'), ('x', '80011EB4'), ('y', '80011F38')):
        edit(material, f'void* {local} = fn_{name}();', f'u32 {local} = fn_{name}();')
    edit(material, 'fn_80021CB4(g, (int)y, (int)x, 4);', 'fn_80021CB4(g, y, x, 4);')

    model = EVENTS / 'fn_800F3360.c'
    edit(model, 'FE10_PROTO int fn_80007630(void*, char *);',
         'FE10_PROTO int fn_80007630(void*, const char *);')
    edit(model, 'static inline int MU_Joint(MapUnit* m, int k)',
         'static inline int MU_Joint(MapUnit* m, const char* k)')
    edit(model, 'BOOL fn_800F42A0(MapUnit* m, int k, Vec* out)',
         'BOOL fn_800F42A0(MapUnit* m, const char* k, Vec* out)')
    edit(EVENTS / 'fn_800ECE7C.cpp', 'fn_800F42A0(MAct*, ptr32<const void>, Vec*);',
         'fn_800F42A0(MAct*, const char*, Vec*);')

    # The weapon code is a string formatted into the two model node names.
    model_effect = EVENTS / 'fn_800FC5D8.c'
    edit(model_effect, 'FE10_PROTO void* fn_800F08DC(unsigned int);',
         'FE10_PROTO char* fn_800F08DC(unsigned int);')
    edit(model_effect, 'void* k;', 'char* k;')
    edit(model_effect, 'fn_80179040(void*, int, int, void *);',
         'fn_80179040(void*, const char*, int, void *);')
    edit(GAME / 'rR_80175E5C/fn_80175E7C.cpp',
         'fn_80179040(void* a, int b, int c, void* parent)',
         'fn_80179040(void* a, const char* b, int c, void* parent)')
    edit(GAME / 'rG_800A3D88/fn_800C0BD0.cpp', 'fn_80179040(void*, ptr32<const void>, int, Eg*);',
         'fn_80179040(void*, const char*, int, Eg*);')
    edit(EVENTS / 'fn_800FD65C.c', 'fn_80179040(void*, int, int, void *);',
         'fn_80179040(void*, const char*, int, void *);')

    # All three paths use the leading pointer in the selection entry.
    event = automatic('800EB4AC')
    edit(event, 's32 *temp_r31;', 'void **temp_r31;')
    edit(event, 's32 temp_r3;\n    s32 t;', 'void *temp_r3;\n    const char *t;')
    edit(event, 'f32 fn_800D5F6C(s32*);', 'f32 fn_800D5F6C(void *);')
    edit(event, 'void * fn_800D64B0(void *, int);', 'const char * fn_800D64B0(void *, int);')
    edit(event, 'fn_800E3A10(char *, s8*);', 'fn_800E3A10(const char *, s8*);')
    edit(event, 'fn_800E5BB0(void *, char *);', 'fn_800E5BB0(void *, void *);')

    battle_selection = automatic('801D080C')
    edit(battle_selection, '#include "game/auto/m2c_prelude.h"', '#include "game/rE_800E5DE4/types.h"')
    edit(battle_selection, 's32 fn_801D080C(u8 *arg0) {',
         'void *fn_801D080C(void *selection) {\n    u8 *arg0 = selection;')
    edit(battle_selection, 's8 **var_r3;\n    s8 *temp_r3;', 'UnitObj **var_r3;\n    UnitObj *temp_r3;')
    edit(battle_selection, 'var_r3 = arg0 + (var_r4 << 5) + 0x50;',
         'var_r3 = (UnitObj **)(arg0 + (var_r4 << 5) + 0x50);')
    edit(battle_selection, 'return M2C_FIELD(temp_r3, s32 *, 0x3F0);', 'return temp_r3->actor;')
    edit(EVENTS / 'evproc.h', 'FE10_PROTO int fn_801D080C(void*);', 'FE10_PROTO void* fn_801D080C(void*);')

    effect_position = automatic('800E5BB0')
    edit(effect_position, '#include "game/auto/m2c_prelude.h"', '#include "game/rE_800E5DE4/types.h"')
    edit(effect_position, 'void *arg0, s8 *arg1', 'void *arg0, UnitObj *arg1')
    edit(effect_position, 'M2C_FIELD(arg1, s32 *, 0x3F0)', 'arg1->actor')
    pair_position = automatic('800E5BC0')
    edit(pair_position, '#include "game/auto/m2c_prelude.h"', '#include "game/rE_800E5DE4/types.h"')
    edit(pair_position, 'void *a, s8 *p, s8 *q', 'void *a, UnitObj *p, UnitObj *q')
    edit(pair_position, '*(s32*)(p+0x3F0), *(s32*)(q+0x3F0)', 'p->actor, q->actor')

    # All callers pass coordinate numbers, including a signed minus-one sentinel.
    move = EVENTS / 'fn_80103638.c'
    edit(move, 'void* a; u16 b; void* c; void* d; } P3CE4;',
         'void* a; u16 b; int c; int d; } P3CE4;')
    edit(move, 'fn_80103CE4(void* a, int b, void* c, void* d, void* parent)',
         'fn_80103CE4(void* a, int b, int c, int d, void* parent)')
    edit(EVENTS / 'evproc.h', 'FE10_PROTO void fn_80103CE4(void*, u16, void *, void *, void*);',
         'FE10_PROTO void* fn_80103CE4(void*, int, int, int, void*);')

    # The original interpolation passes four float registers; the first integer
    # shown by the decompiler does not belong to the interpolation's arguments.
    fade = automatic('800FEE3C')
    edit(fade, 'float fn_8001EF30(float, float, float, float, ...);',
         'float fn_8001EF30(float, float, float, float);')
    edit(fade, 'void fn_800FEE3C(s8 *arg0) {',
         'typedef struct MoveFade {\n'
         '    u8 pad0[0x18];\n    void *owner;\n    u8 pad1C[0x14];\n    void *unit;\n'
         '    u16 duration, reserved, elapsed;\n    u8 pad3A[0x16];\n    u8 start, end;\n'
         '} MoveFade;\n\nvoid fn_800FEE3C(MoveFade *arg0) {')
    for offset, field in (('34', 'duration'), ('38', 'elapsed')):
        edit(fade, f'M2C_FIELD(arg0, u16 *, 0x{offset})', f'arg0->{field}')
    edit(fade, 'M2C_FIELD(arg0, s32 *, 0x30)', 'arg0->unit')
    edit(fade, 'fn_8001EF30(temp_r3, (f32) M2C_FIELD(arg0, u8 *, 0x50), (f32) M2C_FIELD(arg0, u8 *, 0x51), (f32) temp_r3, (f32) arg0->elapsed)',
         'fn_8001EF30(arg0->start, arg0->end, temp_r3, arg0->elapsed)')


def resource_edits(edit: Edit) -> None:
    # These resource tables retain the original record sizes and store big-endian window offsets.
    restore = EVENTS / 'fn_80104248.c'
    edit(restore, 'extern int* fn_800F0AA8(s32);', 'extern char* fe10_native_effect_name(s32);')
    edit(restore, '*fn_800F0AA8(a)', 'fe10_native_effect_name(a)')
    edit(restore, 'int a = *fn_800F0AA8(p->a);', 'char* a = fe10_native_effect_name(p->a);')
    edit(restore, 'fn_800F4E08(MapUnit*, char *);', 'fn_800F4E08(MapUnit*, const char *);')
    event_names = EVENTS / 'fn_800EF6F0.c'
    edit(EVENTS / 'evproc.h', 'typedef struct NameEntry {\n    char* name;',
         'typedef struct NameEntry {\n    u8 name[4];')
    edit(event_names, 'fn_80291188(e->name, name)', 'fn_80291188(fe10_p32(fe10_ld32(e->name)), name)')
    edit(event_names, 'u8* fn_800F0AF4(int i) {',
         'char* fe10_native_effect_name(int i) {\n'
         '    return fe10_p32(fe10_ld32(fn_800F0AA8(i)->name));\n}\n\n'
         'u8* fn_800F0AF4(int i) {')

    # ID lookups search the big-endian table, then decode the matched name's relocated word.
    ids = EVENTS / 'fn_800F080C.c'
    edit(EVENTS / 'evproc.h', 'FE10_PROTO unsigned int fn_800F173C(u16);',
         'FE10_PROTO char* fn_800F173C(u32);')
    edit(ids, 'extern u32 fn_800F173C(u32);', 'extern char* fn_800F173C(u32);')
    edit(ids, 'u32 fn_800F173C(u32 id)', 'char* fn_800F173C(u32 id)')
    edit(ids, '        int lo = 0;\n        int n = t->n;',
         '        int lo = 0;\n        int n = fe10_ld32(&t->n);')
    edit(ids, 's32 k = e[mid].id;', 's32 k = fe10_ld32(&e[mid].id);')
    edit(ids, 'return e[mid].v;', 'return fe10_p32(fe10_ld32(&e[mid].v));')
    edit(ids, 'u32 r = 0;\n            for (i = 0; i < n; i++, e++) {\n'
              '                if (e->id == id) {\n                    r = e->v;',
         'char* r = 0;\n            for (i = 0; i < n; i++, e++) {\n'
         '                if (fe10_ld32(&e->id) == id) {\n                    r = fe10_p32(fe10_ld32(&e->v));')
    edit(ids, '    u32 out[64];', '    char* out[64];')
    edit(ids, '    u32* r;\n    int ng;', '    char** r;\n    int ng;')
    edit(ids, '    u32* q;\n    int cnt;', '    char** q;\n    int cnt;')
    edit(ids, 'u32 v = fn_800F173C(ip[2]);', 'char* v = fn_800F173C(ip[2]);')

    subentry = automatic('800E1FA0')
    edit(subentry, 's32* fn_8010AF20(int);\ns32\n#if TARGET_PC\n*\n#endif',
         'u8* fn_8010AF20(int);\nchar*')
    edit(subentry, '    s32 *t;', '    u8 *t;')
    edit(subentry, 'return t[1];', 'return fe10_p32(fe10_ld32(t + 4));')
    edit(automatic('8010AF20'), 's32\n#if TARGET_PC\n*\n#endif\nfn_8010AF20',
         'u8* fn_8010AF20')
    edit(GAME / 'rP_80105B04/fn_80109B18.cpp', 'fn_80076D48(fe10_ld32(q + 4), q);',
         'fn_80076D48(FE10_PTRINT(fe10_p32(fe10_ld32(q + 4))), q);')
    model_def_orig = '''struct ModelDef {
    u8 pad0[4];
    const char* name; /* 0x04 */
    u16 flags;        /* 0x08 */
    u8 padA[3];
    u8 xD;            /* 0x0D */
    u8 xE;            /* 0x0E */
    u8 xF;            /* 0x0F */
    s16 sub10;        /* 0x10 */
    s16 sub12;        /* 0x12 */
    void* snd;        /* 0x14 */
};'''
    model_def_pc = '''struct Fe10BePtr32Str {
    u8 raw[4];
    operator const char*() const { return (const char*)fe10_p32(fe10_ld32(raw)); }
};
struct Fe10BePtr32Void {
    u8 raw[4];
    operator void*() const { return fe10_p32(fe10_ld32(raw)); }
};
struct Fe10BeU16 {
    u8 raw[2];
    operator u16() const { return (u16)(((u16)raw[0] << 8) | raw[1]); }
};
struct Fe10BeS16 {
    u8 raw[2];
    operator s16() const { return (s16)(((u16)raw[0] << 8) | raw[1]); }
};
struct ModelDef {
    u8 pad0[4];
    Fe10BePtr32Str name;  /* 0x04 */
    Fe10BeU16 flags;      /* 0x08 */
    u8 padA[3];
    u8 xD;                /* 0x0D */
    u8 xE;                /* 0x0E */
    u8 xF;                /* 0x0F */
    Fe10BeS16 sub10;      /* 0x10 */
    Fe10BeS16 sub12;      /* 0x12 */
    Fe10BePtr32Void snd;  /* 0x14 */
};
typedef char fe10_modeldef_size_check[sizeof(ModelDef) == 0x18 ? 1 : -1];'''
    for name in ('800E1E00', '800E24F8', '800E28E4'):
        path = GAME / f'rK_800CF8BC/fn_{name}.cpp'
        edit(path, model_def_orig, model_def_pc)
        edit(path, 'struct SubEntry {\n    u8 pad[4];\n    const char* name;',
             'struct SubEntry {\n    u8 pad[4];\n    u8 name[4];')
        edit(path, 'if (e) return e->name;', 'if (e) return (const char*)fe10_p32(fe10_ld32(e->name));')
        if name == '800E1E00':
            edit(path, 'cname = e->name;', 'cname = (const char*)fe10_p32(fe10_ld32(e->name));')

    # BGM entries are in that same resource format. Keep the existing word-return ABI.
    music = GAME / 'rO_80065D64/fn_800677E4.cpp'
    edit(music, 'struct BgmEnt {\n    char* chap;   /* 0 */', 'struct BgmEnt {\n    u8 chap[4];   /* 0 */')
    edit(music, 'char* c = e->chap;', 'const char* c = (const char*)fe10_p32(fe10_ld32(e->chap));')
    edit(music, '    BgmEnt* e = (BgmEnt*)(t + 1);\n    u32 n = *t;',
         '    BgmEnt* e = (BgmEnt*)(t + 1);\n    u32 n = fe10_ld32(t);')
    edit(music, 'u32 v = e->a[k];', 'u32 v = fe10_ld32(&e->a[k]);')
    for field in ('a[0]', 'b[k]', 'f28', 'f2C', 'f30'):
        edit(music, f'return e->{field};', f'return fe10_ld32(&e->{field});')
    lookup = 'fn_80068424(fn_8006074C(lbl_803CAB38), M2C_FIELD(lbl_803CAB38, u8 *, 0x11))'
    for name in ('80043DE8', '80044180', '800441F0'):
        edit(automatic(name), lookup, f'fe10_p32({lookup})')
    for name in ('80044180', '800441F0'):
        edit(automatic(name), 'FE10_PROTO s8 fn_8024F7EC(char *);',
             'FE10_PROTO int fn_8024F7EC(const char *);')
    edit(automatic('80043DE8'), 'FE10_PROTO void fn_80252418(char *, float);',
         'FE10_PROTO void fn_80252418(const char *, float);')


def system_edits(edit: Edit) -> None:
    edit(automatic('800226A0'), 's32 fn_800226A0(void)', 'void *fn_800226A0(void)')
    dvd = GAME / 'rD_8008E3B4/fn_80089AA8.cpp'
    edit(dvd, 'u32 fn_800226A0(void);', 'void* fn_800226A0(void);')
    edit(dvd, '    u32 c;\n    u32 d;\n    lbl_804CB700',
         '    void* c;\n    void* d;\n    lbl_804CB700')
    edit(dvd, 'FE10_PROTO p32ret fn_8031F69C(void);', 'FE10_PROTO void* fn_8031F69C(void);')
    edit(dvd, 'FE10_PROTO void fn_80320548(p32arg);', 'FE10_PROTO void fn_80320548(void*);')
    sound = GAME / 'rS_8023FD30/fn_80259718.cpp'
    edit(sound, '        goto out; \\\n    } \\\n    if (!p->canSetB())',
         '        goto out; \\\n    } \\\n    { \\\n    if (!p->canSetB())')
    edit(sound, '    g1.off(); \\\nout: \\', '    } \\\n    g1.off(); \\\nout: \\')


def rotation_edits(edit: Edit) -> None:
    # Rotation duration and animation flags are numbers. The process itself is returned by pointer.
    rotation = EVENTS / 'fn_801021D8.c'
    edit(rotation, 'fn_80102E10(MapUnit* u, int n, void* b, f32 ang, void* parent)',
         'fn_80102E10(MapUnit* u, int n, u16 b, f32 ang, void* parent)')
    edit(rotation, '__fabs(q->from - f)', '__builtin_fabs(q->from - f)')
    edit(EVENTS / 'evproc.h', 'FE10_PROTO void fn_80102E10(void*, int, void *, f32, void *);',
         'FE10_PROTO void* fn_80102E10(void*, int, u16, f32, void*);')

    for name in ('801006F0', '801010F0', '80101568'):
        edit(EVENTS / f'fn_{name}.c', 'FE10_PROTO void fn_80102E10(MapUnit*, int, void *, f32, void*);',
             'FE10_PROTO void* fn_80102E10(MapUnit*, int, u16, f32, void*);')
    for name in ('800FD7F0', '800FDFFC', '800FE7EC', '800FF420', '800FF998', '800FFEB8', '800FFFDC'):
        edit(EVENTS / f'fn_{name}.cpp', 'FE10_PROTO void fn_80102E10(MapUnit*, int, p32arg, f32, void*);',
             'FE10_PROTO void* fn_80102E10(MapUnit*, int, u16, f32, void*);')
    for name in ('800FDDE8', '80103410'):
        edit(EVENTS / f'fn_{name}.cpp', 'extern void fn_80102E10(MapUnit*, int, int, f32, void*);',
             'extern void* fn_80102E10(MapUnit*, int, u16, f32, void*);')
    for name, result in (('80101E38', 'p32ret'), ('80100C70', 'void *')):
        edit(EVENTS / f'fn_{name}.cpp', f'FE10_PROTO {result} fn_80102E10(MapUnit*, ptr32<const void>, void*, f32, void*);',
             'FE10_PROTO void* fn_80102E10(MapUnit*, int, u16, f32, void*);')
    edit(EVENTS / 'fn_80101E38.cpp', 'int fn_8010316C(MapUnit* u, int c, void* a, void* b, void* d)',
         'void* fn_8010316C(MapUnit* u, int c, int a, u16 b, void* d)')
    edit(EVENTS / 'fn_80103D80.cpp', 'FE10_PROTO p32ret fn_80102E10(MapUnit*, int, p32arg, f32, void*);',
         'FE10_PROTO void* fn_80102E10(MapUnit*, int, u16, f32, void*);')
    edit(EVENTS / 'fn_80103D80.cpp', 'static inline int Face(MapUnit* u, int c, int a, int b, void* d)',
         'static inline void* Face(MapUnit* u, int c, int a, u16 b, void* d)')

    for name, arg in (('8010301C', 'arg3'), ('801030B8', 'arg4')):
        edit(automatic(name), 'fn_80102E10(void *, int, void *, float, void *);',
             'fn_80102E10(void *, int, u16, float, void *);')
        edit(automatic(name), f'(void *) (intptr_t) {arg}', arg)
    edit(automatic('8010301C'), 's32 fn_8010301C(', 'void* fn_8010301C(')
    edit(automatic('8010301C'),
         'return (s32) FE10_PTRINT(fn_80102E10(arg0, arg2, arg3, (f32) (s32) fn_800FB08C(arg0, arg1), arg4));',
         'return fn_80102E10(arg0, arg2, arg3, (f32) (s32) fn_800FB08C(arg0, arg1), arg4);')

    cutscene = GAME / 'rK_800CF8BC'
    for name in ('800D7D74', '800DADA0', '800DE534', '800DE794'):
        edit(cutscene / f'fn_{name}.cpp', 'FE10_PROTO void fn_80102E10(Unit*, int, p32arg, float, void *);',
             'FE10_PROTO void* fn_80102E10(Unit*, int, u16, float, void*);')
    for name in ('800D9FA8', '800DA430', '800DF0B8'):
        edit(cutscene / f'fn_{name}.cpp', 'void fn_80102E10(Unit*, int, u8, void*, f32);',
             'void* fn_80102E10(Unit*, int, u16, f32, void*);')
    for old, new in (
        ('fl, 0, a', 'fl, a, 0'), ('fl, Get30(), a', 'fl, a, Get30()'),
        ('dir, 0, a', 'dir, a, 0'), ('dir, Get30(), a', 'dir, a, Get30()'),
        ('x, 0, y', 'x, y, 0'), ('x, Get30(), y', 'x, y, Get30()'),
    ):
        edit(cutscene / 'fn_800DA430.cpp', f', {old});', f', {new});')
    edit(cutscene / 'fn_800D9FA8.cpp', 'fn_80102E10(u, 0, fl, 0, a);', 'fn_80102E10(u, 0, fl, a, 0);')
    edit(cutscene / 'fn_800D9FA8.cpp', 'fn_80102E10(u, dur, fl, Get30(), a);',
         'fn_80102E10(u, dur, fl, a, Get30());')


def remaining_engine_edits(edit: Edit) -> None:
    battle_and_menu_edits(edit)
    event_edits(edit)
    resource_edits(edit)
    system_edits(edit)
    rotation_edits(edit)
    for name in ('80077308', '80077340'):
        edit(automatic(name), f'void fn_{name}(s32 arg0)', f'void fn_{name}(u8 *arg0)')
