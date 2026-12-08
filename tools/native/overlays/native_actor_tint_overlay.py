"""Use the native actor and material-hook layouts in the tint path."""

import re

from native_call_overlay import Edit, GAME, automatic


ACTOR_REGION = GAME / 'rA_800068A0'
ACTOR_MATERIAL = '#include "actor_material.h"'
ACTOR_LAYOUT = '#include "actor_layout.h"'
ACTOR_TINT_SOURCE = automatic('80108618')
ACTOR_TINT_FALLBACK = 'fn_8010830C'
TYPES = '#include "game/rA_800068A0/types.h"'
TINT_INCLUDE = '#include "actor_tint.inc"'
MATERIAL_SET = '''typedef struct GMatSet {
    u8 x0[0x34];
    GMatEntry* entries; /* 0x34 */
    u8 x38[0x54 - 0x38];
    u16 count;          /* 0x54 */
} GMatSet;'''
MATERIAL_ENTRY = '''typedef struct GMatEntry {
    const char* name;
    u16 flags;
    u8 x6[0x20 - 6];
} GMatEntry;'''
MATERIAL_LAYER = '''typedef struct GMatLayer {
    u16 flags;
    u8 stage;
    u8 type;
    u8 x4[0x1C - 4];
} GMatLayer;'''
ACTOR_MATERIAL_VIEW = '''typedef struct GEntry20 {
    char* name;
    u16 flags;
    u8 x6[0x1A];
} GEntry20;

typedef struct GRes48 {
    u8 x0[0x34];
    GEntry20* entries;  /* 0x34 */
    u8 x38[0x48 - 0x38];
    void* x48;
    u16 x4C;
    u16 x4E;
    u8 x50[4];
    u16 entryCount;     /* 0x54 */
} GRes48;'''


def trail_edits(edit: Edit) -> None:
    for name in ('fn_80006CF8.c', 'fn_80008B50.c', 'fn_80009454.c', 'fn_80009A2C.c'):
        source = ACTOR_REGION / name
        edit(source, TYPES, TYPES + '\n' + ACTOR_MATERIAL)
        edit(source, ACTOR_MATERIAL_VIEW, 'typedef GMaterial GEntry20;')
        if name != 'fn_80006CF8.c':
            edit(source, 'typedef struct GActor GActor;', ACTOR_LAYOUT)
            edit(source, '''typedef struct GColor {
    u8 r, g, b, a;
} GColor;

typedef struct GKey {
    u16 id;
    s16 val;
} GKey;
''', '')
            edit(source, '''struct GActor {
    u32 flags;          /* 0x00: bit0 = heap allocated */
    GActor* parent;     /* 0x04 */
    GColor color;       /* 0x08 */
    u8 xC[4];           /* 0x0C: initialised by fn_8001E540(.., 7) */
    u8 x10[0x30];       /* 0x10: initialised by fn_80312318 */
    struct GModel* model;   /* 0x40 */
    struct GRes44* x44;
    struct GRes48* x48;
    void* x4C;
    struct GRes50* x50;
    u32 x54;
    f32 x58;
    f32 scale;          /* 0x5C */
    struct Mtx30* x60;
    void* x64;
    u8* x68;
    u8* x6C;
    u8* x70;
    GActor* child;      /* 0x74 */
    f32 x78;
    struct GChildList* children; /* 0x7C */
    u8 x80;
    s8 x81;
    u8 x82;
    u8 x83;
    u32 x84;
    u32 x88;
    GKey keys[4];       /* 0x8C */
};\n''', '')
    edit(ACTOR_REGION / 'fn_80006CF8.c', '        e->flags |= mask;', '        e->x4 |= mask;')
    create = ACTOR_REGION / 'fn_80009454.c'
    edit(create, '->entries[j].flags', '->entries[j].x4')
    edit(create, 'fn_80078CCC(0x9C, lbl_80360AAC + 0x24, 0)', 'fn_80078CCC(sizeof(GActor), lbl_80360AAC + 0x24, 0)')
    edit(create, 'fn_80078CCC(0xC, lbl_80360AAC + 0x24, 0)', 'fn_80078CCC(sizeof(GChildList), lbl_80360AAC + 0x24, 0)')
    edit(create, 'fn_80078CCC(n * 4, lbl_80360AAC + 0x24, 0)',
         'fn_80078CCC(n * sizeof(*a->children->items), lbl_80360AAC + 0x24, 0)')
    for name in ('fn_80009454.c', 'fn_80009A2C.c'):
        source = ACTOR_REGION / name
        edit(source, '    s32 off;\n', '')
        edit(source, 'for (i = 0, off = 0; i < l2->count; i++, off += 4)',
             'for (i = 0; i < l2->count; i++)')
        edit(source, '*(GActor**)((u8*)l2->items + off)', 'l2->items[i]')
        edit(source, 's32 al = a->color.a - (a->color.a * i) / l2->x2;',
             's32 al = a->color.a;\n                if (l2->x2 != 0) al -= (a->color.a * i) / l2->x2;')


def material_edits(edit: Edit) -> None:
    reader = ACTOR_REGION / 'fn_80011E28.cpp'
    renderer = ACTOR_REGION / 'fn_800125A8.cpp'
    writer = ACTOR_REGION / 'fn_800148C0.c'
    remover = ACTOR_REGION / 'fn_800149F4.cpp'
    for source in (reader, renderer, writer, remover):
        edit(source, TYPES, TYPES + '\n' + ACTOR_MATERIAL)
    edit(reader, '''typedef struct GMatLayer {
    u16 flags;          /* 0x00: bit 7 keeps the stored stage */
    u8 stage;           /* 0x02 */
    u8 type;            /* 0x03 */
    u8 x4[0x1C - 4];
} GMatLayer;

typedef struct GMatHook {
    u8 type;
    u8 pad[3];
    void (*func)(void* a, void* b, struct GMaterial* m, void* d);
} GMatHook;

typedef struct GMaterial {
    u32 x0;
    u16 x4;
    u8 nLayers;         /* 0x06 */
    u8 flags;           /* 0x07 */
    u8 r, g, b;         /* 0x08 */
    u8 xB;
    u8 xC, xD, xE;
    u8 xF[0x13 - 0xF];
    u8 x13;
    GMatLayer* layers;  /* 0x14 */
    GMatHook* hooks;    /* 0x18 */
} GMaterial;
''', '')
    edit(reader, 'h->func(a, b, m, d);', 'h->func((GActor*)a, b, m, d);')
    edit(reader, MATERIAL_ENTRY + '\n\n' + MATERIAL_SET,
         'typedef GMaterial GMatEntry;\ntypedef GRes48 GMatSet;')
    edit(reader, 's->count', 's->entryCount')
    edit(reader, 'e->flags &', 'e->x4 &')
    edit(reader, '((u8*)e)[7]', 'e->flags')
    edit(reader, '''#if TARGET_PC
extern FE10_PROTO void fn_800148C0(GMatEntry* e, void* a, ptr32<const void>);
#else
extern void fn_800148C0(GMatEntry* e, void* a, void* b);
#endif
extern void fn_800149F4(GMatEntry* e, void* a);
''', '')
    edit(reader, 'BOOL fn_80014E24(GMatSet* s, const char* name, void* a, void* b)',
         'BOOL fn_80014E24(GMatSet* s, const char* name, void* a, int b)')
    edit(reader, '''#if TARGET_PC
extern FE10_PROTO ptr32<void> fn_8001AAB4(void);
#else
extern void* fn_8001AAB4(void);
#endif
#if TARGET_PC
extern FE10_PROTO ptr32<void> fn_8001C8EC(void);
#else
extern void* fn_8001C8EC(void);
#endif
#if TARGET_PC
extern FE10_PROTO void fn_80020E7C(i32arg);
#else
extern void fn_80020E7C(void* p);
#endif''', '''extern s32 fn_8001AAB4(void);
extern u32 fn_8001C8EC(void);
extern void fn_80020E7C(int size);''')
    edit(writer, '''typedef struct MatHook { u8 type; u8 b1; u16 h2; void* func; } MatHook;
typedef struct GMat { u8 pad[7]; u8 flags; u8 pad8[0x10]; MatHook* hooks; } GMat;

void fn_800148C0(GMat* m, void* func, u8 type) {
    MatHook* h;''', '''void fn_800148C0(GMaterial* m, void* func, u8 type) {
    GMaterialHook callback = (GMaterialHook)func;
    GMatHook* h;''')
    edit(writer, 'if (func == 0)', 'if (callback == 0)')
    edit(writer, 'fn_80078CCC(0x40, lbl_80360D24 + 0xBB, 0)',
         'fn_80078CCC(8 * sizeof(*h), lbl_80360D24 + 0xBB, 0)')
    edit(writer, '            h[i].b1 = 0;\n            h[i].h2 = 0;', '            __builtin_memset(h[i].padding, 0, sizeof(h[i].padding));')
    edit(writer, 'h->func == func', 'h->func == callback')
    edit(writer, 'h->func = func;', 'h->func = callback;')
    edit(remover, '''struct GHook {
    u8 type;
    u8 x1;
    u16 x2;
    void* func;
    GHook& operator=(const GHook& o) {
        type = o.type;
        x1 = o.x1;
        x2 = o.x2;
        func = o.func;
        return *this;
    }
};
typedef struct GEnt {
    u8 x0[7];
    u8 x7;
    u8 x8[0x18 - 8];
    GHook* hooks;
} GEnt;
''', '')
    edit(remover, 'fn_800149F4(GEnt* e, void* f)', 'fn_800149F4(GMaterial* e, void* f)')
    edit(remover, 'GHook* ', 'GMatHook* ')
    edit(remover, 'h->func == f', 'h->func == (GMaterialHook)f')
    edit(remover, '                    q->x1 = 0;\n                    q->x2 = 0;',
         '                    __builtin_memset(q->padding, 0, sizeof(q->padding));')
    edit(remover, 'e->x7 &=', 'e->flags &=')
    edit(renderer, TYPES + '\n' + ACTOR_MATERIAL, TYPES + '\n' + ACTOR_MATERIAL + '\n' + ACTOR_LAYOUT)
    edit(renderer, MATERIAL_LAYER + '''
typedef struct GMaterial {
    u32 x0;
    u16 x4;
    u8 nLayers;
    u8 flags;
    u8 r, g, b;
    u8 xB;
    u8 xC, xD, xE;
    u8 xF[0x13 - 0xF];
    u8 x13;
    GMatLayer* layers;
} GMaterial;\n''', '')
    edit(renderer, 'typedef struct GObj { u32 flags; u8 pad[0x81-4]; s8 x81; } GObj;', 'typedef GActor GObj;')
    edit(renderer, 'typedef struct GObj2 { u32 flags; u8 x4[4]; u8 r, g, b, a; u8 pad[0x58-0xC]; f32 frame; u8 x5c[0x80-0x5C]; u8 x80; } GObj2;',
         'typedef GActor GObj2;')
    for field, tokens in (('r', (' <', ' *', ' >', ' -')), ('g', (' <', ' *', ' >', ' -')),
                          ('b', (' <', ' *', ' >', ' -')), ('a', (' /', ' ==')),
                          ('frame', (')',))):
        for token in tokens:
            edit(renderer, f'a->{field}{token}',
                 f'a->{("x58" if field == "frame" else "color." + field)}{token}')


def material_call_edits(edit: Edit) -> None:
    for name in ('rF_8017F400/fn_801CAE88.cpp', 'rG_800A3D88/fn_800BF148.cpp',
                 'rN_8025EEF0/fn_8026AB7C.cpp', 'rN_8025EEF0/fn_8026A864.cpp',
                 'rN_8025EEF0/fn_8026A724.cpp', 'rR_80175E5C/fn_8017B638.cpp',
                 'rE_800E5DE4/fn_800F634C.cpp'):
        source = GAME / name
        signature = ('void* a, const char* name, void* fn, p32arg'
                     if '/fn_8026' in name else 'void*, const char*, void*, p32arg')
        edit(source, f'FE10_PROTO void fn_80014E24({signature});',
             'FE10_PROTO int fn_80014E24(void*, const char*, void*, int);')
    source = GAME / 'rR_80175E5C/fn_8017B160.cpp'
    edit(source, 'FE10_PROTO int fn_80014E24(void*, const char*, void*, void*);',
         'FE10_PROTO int fn_80014E24(void*, const char*, void*, int);')
    edit(source, '"waveB", (void*)fn_8017D84C, (void*)FE10_PTRINT(2));',
         '"waveB", (void*)fn_8017D84C, 2);')
    for name in ('rE_800E5DE4/fn_800F3360.c', 'rF_8017F400/fn_801CA138.cpp'):
        source = GAME / name
        actor_group = name.endswith('fn_801CA138.cpp')
        edit(source, ('FE10_PROTO int fn_80014E24(void* a, const char*, void*, void*);' if actor_group
                      else 'FE10_PROTO void fn_80014E24(void*, char*, void*, void *);'),
             'FE10_PROTO int fn_80014E24(void*, const char*, void*, int);')
        if actor_group:
            edit(source, 'const char* a, void* b, void* c)',
                 'const char* a, void* b, int c)')
    for name, old, new in (
        ('fn_80143D88.cpp', 'MapGroup*, const char*, void*, p32arg', 'MapGroup*, const char*, void*, int'),
        ('fn_8013B9EC.cpp', 'MapGroup*, p32arg, p32arg, p32arg', 'MapGroup*, const char*, void*, int'),
        ('fn_80135554.cpp', 'MapGroup*, const char*, void*, void*', 'MapGroup*, const char*, void*, int'),
    ):
        edit(GAME / 'rL_80133EB4' / name, f'FE10_PROTO int fn_801CA138({old});',
             f'FE10_PROTO int fn_801CA138({new});')
    map_group = GAME / 'rL_80133EB4'
    edit(map_group / 'fn_80135554.cpp', 'void* b, u32 need, u32 reject, void* c',
         'void* b, u32 need, u32 reject, int c')
    edit(map_group / 'fn_80143D88.cpp', 'MapModel*, const char*, void*, u32, u32, p32arg',
         'MapModel*, const char*, void*, u32, u32, int')
    for name in ('fn_801435E4.cpp', 'fn_8014531C.cpp', 'fn_80146BAC.cpp'):
        edit(map_group / name, 'FE10_PROTO void fn_80135F90(MapModel*, p32arg, void*, int, int, p32arg);',
             'FE10_PROTO MapGroup* fn_80135F90(MapModel*, const char*, void*, u32, u32, int);')
    edit(map_group / 'fn_801435E4.cpp', '0, fn_80147B58', '0, (void*)fn_80147B58')
    for name, callbacks in (
        ('rE_800E5DE4/fn_800F634C.cpp', ('fn_800FB9D0', 'fn_800FBC90')),
        ('rG_800A3D88/fn_800BF148.cpp', ('fn_800B053C', 'fn_800B0554')),
    ):
        for callback in callbacks:
            edit(GAME / name, f', {callback},', f', (void*){callback},')
    edit(GAME / 'rE_800E5DE4/fn_800F634C.cpp', ', fn_800FB9D0);', ', (void*)fn_800FB9D0);')


def actor_tint_edits(edit: Edit) -> None:
    trail_edits(edit)
    material_edits(edit)
    material_call_edits(edit)
    edit(ACTOR_TINT_SOURCE, '''#if TARGET_PC
FE10_PROTO void * fn_80007F3C(void *);
FE10_PROTO int fn_80014E24(void *, char *, void *, void *);
#else
M2C_UNK fn_80007F3C(void *);
M2C_UNK fn_80014E24();
#endif
extern u8 fn_8010830C[0x30c];
extern u8 lbl_80367F40[0x28];

void fn_80108618(
#if TARGET_PC
s8 *arg0, void *arg1
#else
s8 *arg0, s32 arg1
#endif
) {
    if (arg0 != NULL) {
        M2C_FIELD(arg0, s32 *, 0x88) = arg1;
        fn_80014E24(fn_80007F3C(arg0), lbl_80367F40 + 0x20, fn_8010830C, 1);
    }
}''', ACTOR_LAYOUT + '\n' + ACTOR_MATERIAL + '''

GRes48 *fn_80007F3C(GActor *);
extern char lbl_80367F40[0x28];

void fn_80108618(GActor *actor, const struct NativeItemSlot *slot) {
    if (actor != NULL) {
        actor->x88 = slot;
        fn_80014E24(fn_80007F3C(actor), lbl_80367F40 + 0x20, (void *)fn_8010830C, 1);
    }
}''')


def actor_tint_fallback_source(source: str) -> str:
    """Replace the Wii offsets and clock read in the selected material callback."""
    if re.search(r'\bvoid\s+fn_8010830C\s*\(', source) is None:
        raise ValueError(f'{ACTOR_TINT_FALLBACK} callback definition has changed')
    return TINT_INCLUDE + '\n'
