"""Use native references at the sprite and record resource boundaries."""

from native_call_overlay import Edit, GAME, automatic


def proc_resource_edits(edit: Edit) -> None:
    sprite_palette_edits(edit)
    unit_records_edits(edit)
    bonus_portrait_edits(edit)
    transform_skill_edits(edit)


def sprite_palette_edits(edit: Edit) -> None:
    owner = GAME / 'rK_800CF8BC/fn_800CE04C.cpp'
    edit(owner, 'virtual const char* v30();', 'virtual u32 v30();')
    edit(owner, '''struct TexInfo { u8 pad[4]; void* p4; };
#if TARGET_PC
FE10_PROTO TexInfo* fn_80006A0C(void*, ptr32<const void>);
#else
TexInfo* fn_80006A0C(void*, const char*);
#endif
#if TARGET_PC
FE10_PROTO void fn_80006B84(void*, void*, void*, int, ptr32<const void>);
#else
void fn_80006B84(void*, void*, void*, int, const char*);
#endif
#if TARGET_PC
FE10_PROTO void fn_80006A64(void*, void*, ptr32<const void>);
#else
void fn_80006A64(void*, void*, const char*);
#endif''', '''int fn_80006CC8(void*, u32);
void fn_80006B84(void*, void*, void*, u32, u32);
void fn_80006A64(void*, void*, u32);''')
    edit(owner, '        fn_800068A0(p, p->v2C());',
         '        fn_800068A0(&p->h, p->v2C());')
    edit(owner, 'if (fn_80006A0C(p->h, p->v30())->p4)', 'if (fn_80006CC8(p->h, p->v30()))')
    edit(owner, 'extern "C" void fn_800CE208(Spr* p, int x, int y, int k) {', '''extern "C" void fn_80006A2C(void*);
extern "C" void fn_80079978(void*);

extern "C" void fe10_native_release_sprite_palette(void* object) {
    Spr* p = static_cast<Spr*>(object);
    if (p->h != 0) {
        fn_80006A2C(&p->h);
        if (p->hasTlut) {
            fn_80079978(p->tint);
            p->tint = 0;
        }
    }
}

extern "C" void fn_800CE208(Spr* p, int x, int y, int k) {''')
    release = automatic('800CE1B4')
    edit(release, '#if TARGET_PC\nFE10_PROTO void fn_80079978(void *);\n#else',
         '#if TARGET_PC\nFE10_PROTO void fe10_native_release_sprite_palette(void *);\n#else')
    edit(release, 'void fn_800CE1B4(s8 *arg0) {\n',
         'void fn_800CE1B4(s8 *arg0) {\n#if TARGET_PC\n'
         '    fe10_native_release_sprite_palette(arg0);\n#else\n')
    edit(release, '    }\n}', '    }\n#endif\n}')


def unit_records_edits(edit: Edit) -> None:
    records = GAME / 'rN_8025EEF0'
    setup = records / 'fn_80283BC8.cpp'
    portrait = GAME / 'rG_800A3D88/fn_800C6210.cpp'
    edit(portrait, 'Fc* fn_800C6210(const char* name, u32 fl) {', '''void fe10_native_mark_record_portrait(Fc* portrait) {
    if (portrait != 0) {
        portrait->m48 |= 0x400;
    }
}

Fc* fn_800C6210(const char* name, u32 fl) {''')
    edit(setup, '#include "game/rN_8025EEF0/calls.h"',
         '#include "game/rN_8025EEF0/calls.h"\n#include "actor_fields.h"')
    edit(setup, 'u32* fn_80006E1C(void);', 'GActor* fn_80006E1C(void);')
    edit(setup, 'void fn_80006F20(u32* p);', 'void fn_80006F20(GActor* p);')
    edit(setup, 'void* fn_801246A4(u8* u);', 'const char* fn_801246A4(u8* u);')
    edit(setup, 'u8* fn_800C6210(void* p, int a);', '''struct Fc;
Fc* fn_800C6210(const char* p, u32 a);
void fe10_native_mark_record_portrait(Fc* portrait);''')
    edit(setup, 'inline void* operator new(unsigned long, void* p) { return p; }\n', '')
    edit(setup, 'struct W2a { u32 w[2]; };\n', '')
    edit(setup, '''    u8* u;
    u32* p;
    E() {}
    E(u8* x, u32* y) : u(x), p(y) {}
    E(const E& o) { u = o.u; p = o.p; }''', '''    u8* u;
    GActor* p;''')
    edit(setup, 'static inline void push_back(PVec* v, u8* xu, u32* xp) {',
         'static inline void push_back(PVec* v, u8* xu, GActor* xp) {\n'
         '    const u32 maxCount = 0xFFFFFFFFu / sizeof(T);')
    edit(setup, '0x1FFFFFFF', 'maxCount')
    edit(setup, 'if (cc < 0xAAAAAAA)', 'if (cc < maxCount / 3)')
    edit(setup, 'else if (cc < 0x15555554)', 'else if (cc < (maxCount / 3) * 2)')
    edit(setup, 'if (d) *(W2a*)d = *(const W2a*)e;', '*d = *e;')
    edit(setup, 'SplitBuffer(u32 z, void* a) { first = (T*)z; size = z; cap = z; alloc = a; start = z; }',
         'SplitBuffer(u32 z, void* a) { first = 0; size = z; cap = z; alloc = a; start = z; }')
    edit(setup, '    int jo;\n', '')
    edit(setup, '    int io;\n', '')
    edit(setup, '    u8* x7C[5];', '    Fc* x7C[5];')
    edit(setup, 'for (j = 0, jo = 0; j < o->x78 - 1 - i; j++, jo += 8)',
         'for (j = 0; j < o->x78 - 1 - i; j++)')
    edit(setup, '((E*)((u8*)o->v.data + jo))->u', 'o->v.data[j].u')
    edit(setup, '*(E*)((u8*)o->v.data + jo)', 'o->v.data[j]')
    edit(setup, '''    {
        E* e = o->v.data;
        e->p = fn_80006E1C();
        e->p[1] = (u32)(e->u + 0x28);
        e->p[0x11] = (u32)fn_8000BD3C(fn_800F4544(e->u, "\\x91\\xD2\\x8B\\x40"));
        e->p[0] |= 0xE021A000;
        fn_80006F20(e->p);
    }''', '''    if (o->v.size != 0) {
        E* e = o->v.data;
        e->p = fn_80006E1C();
        fe10_native_configure_actor(e->p, e->u + 0x28,
                                    fn_8000BD3C(fn_800F4544(e->u, "\\x91\\xD2\\x8B\\x40")),
                                    0xE021A000);
        fn_80006F20(e->p);
    }''')
    edit(setup, '''        for (m = o->x78 - 5, io = m * 8; m < (n = o->x78); m++, io += 8) {
            u8* q = fn_800C6210(fn_801246A4(*(u8**)((u8*)o->v.data + io)), 1);
            *(u32*)(q + 0x48) |= 0x400;''',
         '''        for (m = o->x78 > 5 ? o->x78 - 5 : 0; m < (n = o->x78); m++) {
            Fc* q = fn_800C6210(fn_801246A4(o->v.data[m].u), 1);
            fe10_native_mark_record_portrait(q);''')
    reserve = records / 'fn_80287188.cpp'
    edit(reserve, 'struct Item8 { int a; int b; };\nstruct W2a { int w[2]; };',
         'struct Item8 { void* unit; void* actor; };')
    edit(reserve, 'fn_80079150(0x280)', 'fn_80079150(0x50 * sizeof(Item8))')
    edit(reserve, '*(W2a*)d = *(const W2a*)s;', '*d = *s;')
    edit(reserve, 'swapI(*(int*)&v->data, *(int*)&t.data);',
         'Item8* oldData = v->data;\n        v->data = t.data;\n        t.data = oldData;')
    load = records / 'fn_80286B44.cpp'
    edit(load, '#include "game/rN_8025EEF0/calls.h"',
         '#include "game/rN_8025EEF0/calls.h"\n#include "actor_fields.h"')
    edit(load, 'u8* fn_80006E1C(void);', 'GActor* fn_80006E1C(void);')
    edit(load, 'struct Pair { u8* unit; u8* model; };', 'struct Pair { u8* unit; GActor* model; };')
    edit(load, '''    u8* m = fn_80006E1C();
    e->model = m;
    *(u8**)(m + 4) = e->unit + 0x28;
    *(void**)(e->model + 0x44) = fn_8000BD3C(fn_800F4544(e->unit, lbl_80373C40 + 0x14));
    *(u32*)e->model |= 0xE021A000;''', '''    e->model = fn_80006E1C();
    fe10_native_configure_actor(e->model, e->unit + 0x28,
                                fn_8000BD3C(fn_800F4544(e->unit, lbl_80373C40 + 0x14)),
                                0xE021A000);''')
    # The visible count follows the full vector, including its capacity field.
    edit(records / 'fn_802845C8.cpp', '''    int size;
    RI rbegin()''', '''    int size;
    u32 cap;
    RI rbegin()''')
    edit(records / 'fn_802845C8.cpp', '    u8 pad74[4];\n', '')


def bonus_portrait_edits(edit: Edit) -> None:
    page = automatic('801C692C')
    header = '#include "bonus_portrait.h"'
    edit(page, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n' + header)
    edit(page, 'FE10_PROTO void * fn_800C6210(char *, unsigned int);',
         'FE10_PROTO void * fn_800C6210(const char *, unsigned int);')
    edit(page, 'FE10_PROTO char * fn_801246A4(void *);',
         'FE10_PROTO const char * fn_801246A4(void *);')
    edit(page, '    s8 *temp_r31;', '    BonusPortraitFields *page;')
    edit(page, '    temp_r31 = M2C_FIELD(arg0, s8 **, 0x30);',
         '    page = M2C_FIELD(arg0, BonusPortraitFields **, FE10_PROC_PAYLOAD_OFFSET);')
    edit(page, 'M2C_FIELD(temp_r31, s32 *, 4)', 'page->mode')
    edit(page, 'M2C_FIELD(temp_r31, s32 *, 0x10)', 'page->direction')
    edit(page, 'M2C_FIELD(temp_r31, s8 **, 0x44)', 'page->unit')
    edit(page, '''    if ((s32) M2C_FIELD(temp_r31, s32 *, 0x48) != 0) {
        fn_800C429C(M2C_FIELD(temp_r31, s32 *, 0x48));
    }
    M2C_FIELD(temp_r31, s32 *, 0x48) = fn_800C6210(fn_801246A4(page->unit), 0);''',
         '''    if (page->portrait != NULL) {
        fn_800C429C(page->portrait);
    }
    page->portrait = fn_800C6210(fn_801246A4(page->unit), 0);''')
    edit(page, 'fn_801C6114(temp_r31);', 'fn_801C6114(page);')
    edit(page, 'M2C_FIELD(temp_r31, s16 *, 8)', 'page->timer')
    constructor = GAME / 'rF_8017F400/fn_801BCB08.cpp'
    bonus = GAME / 'rF_8017F400'
    include = '#include "game/rF_8017F400/types.h"'
    for symbol in ('801BCB08', '801BC88C', '801C6034', '801C6114', '801C62D8', '801C63F0'):
        source = bonus / f'fn_{symbol}.cpp'
        edit(source, include, include + '\n' + header)
        edit(source, 'typedef struct BProc {\n    u8 pad[0x30];',
             'typedef struct BProc {\n    u8 pad[FE10_PROC_PAYLOAD_OFFSET];')
    cleanup = automatic('801C6C30')
    edit(cleanup, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n#include "proc_layout.h"')
    edit(cleanup, 'M2C_FIELD(arg0, s8 **, 0x30)', 'M2C_FIELD(arg0, s8 **, FE10_PROC_PAYLOAD_OFFSET)')
    checks = '\n'.join(
        f'typedef char BonusPortrait{field.title()}Offset[__builtin_offsetof(BData, {source}) == '
        f'__builtin_offsetof(BonusPortraitFields, {field}) ? 1 : -1];'
        for source, field in (('x4', 'mode'), ('t', 'timer'), ('dir', 'direction'),
                              ('unit', 'unit'), ('x48', 'portrait'))
    )
    edit(constructor, '} BData;', '} BData;\n' + checks)
    edit(constructor, 'fn_80078CCC(0x74, s + 0x3F, 0)', 'fn_80078CCC(sizeof(*d), s + 0x3F, 0)')
    edit(constructor, 'memset(d, 0, 0x74)', 'memset(d, 0, sizeof(*d))')


def transform_skill_edits(edit: Edit) -> None:
    loader = GAME / 'rP_80105B04/fn_8010A2FC.cpp'
    edit(loader, '#include "game/rP_80105B04/rp.h"',
         '#include "game/rP_80105B04/rp.h"\n#include "job_transform_skill.h"')
    edit(loader, 'W(j, 0xB4) = Rd(q);', 'W(j, FE10_JOB_TRANSFORM_SKILL_OFFSET) = Rd(q);')
    # Unit.gauge, Unit.job and Unit.skills share the native object used by
    # the portrait helpers. The job record itself retains its packed skill slot.
    reader = GAME / 'rH_80112B48/fn_801246A4.cpp'
    edit(reader, '#include "game/rH_80112B48/unit.h"',
         '#include "game/rH_80112B48/unit.h"\n#include "job_transform_skill.h"')
    edit(reader, 'extern void* lbl_804CA4E0;', 'extern void* lbl_804CA4E0;\nextern void* lbl_804CA4E8;')
    edit(reader, 'const char* fn_801246A4(Unit* u) {', '''int fe10_native_can_transform_unit(Unit* unit) {
    if (fn_8011B77C(unit->skills, lbl_804CA4E8) == 0 || unit->gauge < 0x1E || unit->job == 0) {
        return 0;
    }
    const u8* job = reinterpret_cast<const u8*>(unit->job);
    void* skill = fe10_native_ptr32_load(job + FE10_JOB_TRANSFORM_SKILL_OFFSET);
    return skill != 0 && fn_8011B77C(unit->skills, skill) == 0;
}

const char* fn_801246A4(Unit* u) {''')
    predicate = automatic('801C7750')
    edit(predicate, '#if TARGET_PC\nFE10_PROTO int fn_8011B77C(void *, void *);\n#else',
         '#if TARGET_PC\nFE10_PROTO int fe10_native_can_transform_unit(void *);\n#else')
    edit(predicate, '''#if TARGET_PC
FE10_PROTO extern void *lbl_804CA4E8;
#else
extern s32 lbl_804CA4E8;
#endif''', '''#if !TARGET_PC
extern s32 lbl_804CA4E8;
#endif''')
    edit(predicate, 's32 fn_801C7750(s8 *arg0) {\n',
         's32 fn_801C7750(s8 *arg0) {\n#if TARGET_PC\n    return fe10_native_can_transform_unit(arg0);\n#else\n')
    edit(predicate, '    return fn_8011B77C(arg0 + 0x12C, t) == 0;\n}',
         '    return fn_8011B77C(arg0 + 0x12C, t) == 0;\n#endif\n}')
