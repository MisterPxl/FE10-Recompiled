"""Use native references for effects and unit portrait lookups."""

from native_call_overlay import Edit, GAME, automatic


def effect_layout_edits(edit: Edit) -> None:
    lights = GAME / 'rA_800068A0/fn_8000F48C.cpp'
    # The cache is private to the light loader. The default set can live in static data.
    edit(lights, 'extern u32 lbl_804CB088;', 'static GLightSet* loadedLightSet;')
    edit(lights, 'lbl_804CB088 = 0;', 'loadedLightSet = NULL;')
    edit(lights, '(GLightSet*)lbl_804CB088 == s', 'loadedLightSet == s')
    edit(lights, 'lbl_804CB088 = (u32)s;', 'loadedLightSet = s;')

    portrait_edits(edit)
    trail_edits(edit)
    climb_edits(edit)


def portrait_edits(edit: Edit) -> None:
    # The alternate C source also participates in the all-sources check.
    # Read the same fields as the selected C++ implementation.
    canonical = GAME / 'rH_80112B48/fn_801246A4.cpp'
    edit(canonical, 'const char* fn_8012486C(Unit* u) {',
         'void fe10_native_unit_portrait_fields(Unit* unit, void** person, void** skills) {\n'
         '    *person = unit->person;\n'
         '    *skills = unit->skills;\n'
         '}\n\n'
         'const char* fn_8012486C(Unit* u) {')
    alternate = automatic('8012486C')
    edit(alternate, 'FE10_PROTO void * fn_8010B1D8(char *);',
         'FE10_PROTO void * fn_8010B1D8(const char *);\n'
         'FE10_PROTO void fe10_native_unit_portrait_fields(void *, void **, void **);')
    edit(alternate, 'extern u8 lbl_80369088[0xe8];', 'extern const char lbl_80369088[0xe8];')
    edit(alternate, '''s8 *fn_8012486C(s8 *arg0) {
    u32 temp_r30;
    u32 temp_r30_2;
    u32 temp_r30_3;
    u32 temp_r30_4;
    u32 temp_r30_5;
    s8 *var_r29;

    var_r29 = NULL;
    temp_r30 = M2C_FIELD(arg0, u32 *, 0xEC);''',
         '''const char *fn_8012486C(void *unit) {
    void *person;
    void *skills;
    const char *var_r29 = NULL;
    fe10_native_unit_portrait_fields(unit, &person, &skills);''')
    for level, suffix in enumerate(('_2', '_3', '_4', '_5'), start=2):
        edit(alternate, ' ' * (4 * level) + f'temp_r30{suffix} = M2C_FIELD(arg0, u32 *, 0xEC);\n', '')
        edit(alternate, f'temp_r30{suffix} == fn_8010B1D8', 'person == fn_8010B1D8')
    edit(alternate, 'temp_r30 == fn_8010B1D8', 'person == fn_8010B1D8')
    edit(alternate, 'arg0 + 0x12C', 'skills')
    edit(alternate, 'M2C_FIELD(arg0, u32 *, 0xEC)', 'person')


def trail_edits(edit: Edit) -> None:
    directory = GAME / 'rR_80175E5C'
    header = '#include "trail_effect.h"'
    scheduler = GAME / 'rJ_800799AC/fn_80081050.cpp'
    edit(scheduler, '#include "game/rJ_800799AC/proc.h"',
         '#include "game/rJ_800799AC/proc.h"\n' + header + '\n\n'
         'typedef char ProcParentOffset[__builtin_offsetof(Proc, parent) == FE10_PROC_PARENT_OFFSET ? 1 : -1];\n'
         'typedef char ProcPayloadOffset[__builtin_offsetof(Proc, pad2F) + 1 == FE10_PROC_PAYLOAD_OFFSET ? 1 : -1];\n'
         'typedef char ProcTrailCapacity[sizeof(Proc) >= sizeof(TrailEffect) ? 1 : -1];')
    common = '''struct C4 { u8 r, g, b, a; };
struct Trail {
    u8 pad0[0x30];
    void* arch;
    void* tex;
    C4 c0;
    C4 c1;
    void* segs;
    void* verts;
    u16 head;
    u16 x4A;
    u16 count;
    u16 cap;
    u8 flags;
    u8 pad51;
    u8 sub;
    u8 x53;
    u8 x54;
    u8 fade;
    s16 speed;
    char name0[8];
    char name1[8];
};'''
    for symbol in ('8017794C', '80177A5C'):
        edit(directory / f'fn_{symbol}.cpp', common,
             header + '\ntypedef TrailEffect Trail;\ntypedef TrailColor C4;')

    for symbol, typ, reference in (
        ('80177270', 'x4A', 'x4A'),
        ('80178364', 'nv', 'x4A'),
    ):
        source = directory / f'fn_{symbol}.cpp'
        edit(source, '#include "game/rR_80175E5C/types.h"',
             '#include "game/rR_80175E5C/types.h"\n' + header)
        edit(source, 'struct Trail {\n    u8 pad0[0x30];',
             'struct Trail {\n    u8 pad0[FE10_PROC_PAYLOAD_OFFSET];')
        checks = (
            ('arch', 'arch'), ('tex', 'tex'), ('segs', 'segs'), ('verts', 'verts'),
            (typ, reference), ('flags', 'flags'), ('speed', 'speed'),
        )
        end = '    char name1[8];\n};' if symbol == '80177270' else '    s16 speed;\n};'
        assertions = '\n'.join(
            f'typedef char TrailOffset_{field}[__builtin_offsetof(Trail, {field}) == '
            f'__builtin_offsetof(TrailEffect, {target}) ? 1 : -1];'
            for field, target in checks
        )
        edit(source, end, end + '\n' + assertions)
    draw = directory / 'fn_80177270.cpp'
    edit(draw, 'void fn_80010788(int, int, void*, void*);', 'void fn_80010788(int, u8, void*, void*);')
    edit(draw, 'fn_80010788(layer, 0x97, fn_8017751C, t);', 'fn_80010788(layer, 0x97, (void*)fn_8017751C, t);')

    callbacks = {
        '80178048': (
            ('M2C_FIELD(arg0, s32 *, 0x30)', 'arg0->arch'),
            ('M2C_FIELD(arg0, u8 *, 0x50)', 'arg0->flags'),
        ),
        '80178D44': (
            ('M2C_FIELD(arg0, u8 *, 0x50)', 'arg0->flags'),
            ('M2C_FIELD(arg0, s32 *, 0x30)', 'arg0->arch'),
            ('M2C_FIELD(arg0, s32 *, 0x40)', 'arg0->segs'),
            ('M2C_FIELD(arg0, s32 *, 0x44)', 'arg0->verts'),
        ),
        '80178C98': (('M2C_FIELD(arg0, u8 *, 0x50)', 'arg0->flags'),),
        '801780A0': (('M2C_FIELD(arg0, s16 *, 0x4E)', 'arg0->cap'),),
        '801780A8': (('M2C_FIELD(arg0, s8 *, 0x52)', 'arg0->sub'),),
    }
    for symbol, replacements in callbacks.items():
        path = automatic(symbol)
        edit(path, '#include "game/auto/m2c_prelude.h"',
             '#include "game/auto/m2c_prelude.h"\n' + header)
        edit(path, f'fn_{symbol}(s8 *arg0', f'fn_{symbol}(TrailEffect *arg0')
        for old, new in replacements:
            edit(path, old, new)
    edit(automatic('80178D44'), 'M2C_UNK fn_80020EEC();', 'void fn_80020EEC(void);')

    tint = directory / 'fn_80175E7C.cpp'
    edit(tint, '#include "game/rR_80175E5C/types.h"',
         '#include "game/rR_80175E5C/types.h"\n' + header)
    edit(tint, 'u8* p, Color c\n#else', 'TrailEffect* p, Color c\n#else')
    edit(tint, '''    p[0x38] = r;
    p[0x39] = g;
    p[0x3A] = b;
    p[0x3B] = a;
    p[0x3C] = r;
    p[0x3D] = g;
    p[0x3E] = b;
    p[0x3F] = a;''', '''    TrailColor value = {r, g, b, a};
    p->c0 = value;
    p->c1 = value;''')
    edit(tint, 'p[0x50] = (p[0x50] & 0xFE) | 2;', 'p->flags = (p->flags & 0xFE) | 2;')
    edit(tint, 'p[0x50] = (p[0x50] & ~2) | 1;', 'p->flags = (p->flags & ~2) | 1;')

    scene = GAME / 'rG_800A3D88/fn_800C0BD0.cpp'
    edit(scene, 'struct C4 { u8 r, g, b, a; };\n'
         'struct Ef2 { u8 p[0x50]; u8 m50; u8 p51[5]; s16 m56; };',
         header + '\ntypedef TrailColor C4;\ntypedef TrailEffect Ef2;')
    edit(scene, 'void fn_80177FCC(Ef2*, C4*);', 'void fn_80177FCC(Ef2*, C4);')
    edit(scene, 'fn_80177FCC(e->m40, &c);', 'fn_80177FCC(e->m40, c);')
    edit(scene, 'q->m56', 'q->speed')
    edit(scene, 'e->m40->m50', 'e->m40->flags')

    parent = GAME / 'rG_800A3D88/fn_800B7F98.cpp'
    edit(parent, 'struct T3 { u8 p[0x18]; E3* m18; };',
         '#include "proc_layout.h"\nstruct T3 { u8 p[FE10_PROC_PARENT_OFFSET]; E3* m18; };')
    map_trail = GAME / 'rE_800E5DE4/fn_800FC5D8.c'
    edit(map_trail, 'extern void fn_80177FCC(void*, GXColor);',
         header + '\nextern void fn_80177FCC(void*, GXColor);')
    edit(map_trail, '*((u8*)p->e + 0x50) |= 0x20;', '((TrailEffect*)p->e)->flags |= 0x20;')

    resample = directory / 'fn_80178364.cpp'
    edit(resample, '''static inline void InitCast() {
    asm {
        li r3, 4
        oris r3, r3, 4
        mtspr GQR2, r3
        li r3, 5
        oris r3, r3, 5
        mtspr GQR3, r3
        li r3, 6
        oris r3, r3, 6
        mtspr GQR4, r3
        li r3, 7
        oris r3, r3, 7
        mtspr GQR5, r3
    }
}
static inline f32 U8F(register u8* p) { register f32 r; asm { psq_l r, 0(p), 1, 2 } return r; }
static inline u8 ToU8(register f32 f) {
    u32 tmp;
    register u8* p = (u8*)&tmp;
    register u8 r;
    asm {
        psq_st f, 0(p), 1, 2
        lbz r, 0(p)
    }
    return r;
}''', '''static inline f32 U8F(const u8* p) { return *p; }
static inline u8 ToU8(f32 f) {
    if (!(f > 0.0f)) return 0;
    if (f >= 255.0f) return 255;
    return (u8)f;
}''')
    edit(resample, '    InitCast();\n', '')


def climb_edits(edit: Edit) -> None:
    directory = GAME / 'rE_800E5DE4'
    header = '#include "unit_animation_proc.h"'
    # The process script at lbl_803855CC schedules this callback after the climb setup.
    edit(directory / 'fn_80103D80.cpp', '''typedef struct Climb {
    u8 pad[0x30];
    MapUnit* u; /* 0x30 */
    s16 dir;    /* 0x34 */
    s16 x0;     /* 0x36 */
    s16 y0;     /* 0x38 */
    s16 x1;     /* 0x3A */
    s16 y1;     /* 0x3C */
    u8 pad3E[2];
    f32 z0;     /* 0x40 */
    f32 z1;     /* 0x44 */
    u8 pad48[0x18];
    f32 f60;    /* 0x60 */
    u8 pad64[2];
    s16 dur;    /* 0x66 */
    u8 pad68[2];
    s8 anim;    /* 0x6A */
    u8 b6B;     /* 0x6B */
} Climb;''', header)

    writer = directory / 'fn_80103638.c'
    writer_type = 'typedef struct P46B0 { u8 pad[0x30]; MapUnit* u; u16 b; u8 pad36[0x32]; s16 h; u8 pad6A[2]; u8 c; } P46B0;'
    edit(writer, writer_type, header + '\n' + writer_type + '\n'
         'typedef char ClimbUnitOffset[__builtin_offsetof(P46B0, u) == __builtin_offsetof(Climb, u) ? 1 : -1];\n'
         'typedef char ClimbSpeedOffset[__builtin_offsetof(P46B0, c) == __builtin_offsetof(Climb, fast) ? 1 : -1];')

    path = automatic('801041DC')
    edit(path, '#include "game/auto/m2c_prelude.h"', header)
    edit(path, 'FE10_PROTO void fn_800F3F14(void *, float);', 'FE10_PROTO void fn_800F3F14(MapUnit *, float);')
    edit(path, 'FE10_PROTO void fn_80102928(void *, s32, s32, s32, void *);',
         'FE10_PROTO void *fn_80102928(MapUnit *, int, int, u16, void *);')
    edit(path, 'fn_801041DC(s8 *arg0)', 'fn_801041DC(Climb *arg0)')
    edit(path, 'M2C_FIELD(arg0, s8 *, 0x6A)', 'arg0->anim')
    edit(path, 'M2C_FIELD(arg0, s32 *, 0x30)', 'arg0->u')
    edit(path, '(s32) M2C_FIELD(arg0, u8 *, 0x6C)', 'arg0->fast')
