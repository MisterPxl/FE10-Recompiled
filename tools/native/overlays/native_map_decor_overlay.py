"""Keep the Wii decor stream packed and use native actors in the loaded table."""

from native_call_overlay import Edit, GAME, automatic


ACTOR_OWNER = GAME / 'rA_800068A0/fn_80006CF8.c'
MAP = GAME / 'rL_80133EB4'
EVENT = GAME / 'rF_8017F400'
MAP_HEADER = '#include "game/rL_80133EB4/map3d.h"'
DECOR_HEADER = '#include "map_decor.h"'
MESH_HEADER = '#include "map_mesh.h"'
EVENT_HEADER = '#include "game/rF_8017F400/types.h"'
FALLBACKS = {'fn_80138FF8', 'fn_80139A7C', 'fn_801CC5CC'}


def map_decor_edits(edit: Edit) -> None:
    actor_layout_edits(edit)
    decor_loader_edits(edit)
    decor_consumers(edit)
    map_model_edits(edit)
    mesh_edits(edit)
    mesh_readers(edit)
    map_fallback_support(edits=edit)
    map_native_readers(edit)


def actor_layout_edits(edit: Edit) -> None:
    edit(ACTOR_OWNER, '''#include "actor_fields.h"

typedef struct GColor {
    u8 r, g, b, a;
} GColor;

typedef struct GKey {
    u16 id;
    s16 val;
} GKey;
''', '#include "actor_layout.h"\n')
    edit(ACTOR_OWNER, '''struct GActor {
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
};

''', '')


def decor_loader_edits(edit: Edit) -> None:
    path = automatic('801C9FC4')
    edit(path, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n'
         '#if TARGET_PC\n' + DECOR_HEADER + '\n#include "map_decor_loader.inc"\n#else')
    edit(path, '    return sp8;\n}', '    return sp8;\n}\n#endif')


def decor_consumers(edit: Edit) -> None:
    header = MAP / 'map3d.h'
    edit(header, '''struct MapGroup {
    u8 pad0[0xB8];
    u32 flags;      /* 0xB8 */
    u8 padBC[4];
};''', DECOR_HEADER)
    edit(MAP / 'fn_80143D88.cpp', '    int off;\n', '')
    edit(MAP / 'fn_80143D88.cpp', 'for (i = 0, off = 0; i < mm->nGroup; off += 0xC0, i++) {\n'
         '                g2 = (MapGroup*)((u8*)mm->group + off);',
         'for (i = 0; i < mm->nGroup; i++) {\n                g2 = &mm->group[i];')
    edit(MAP / 'fn_80138000.cpp', 'fn_80006EE0((u8*)&mm->group[k] + 4)', 'fn_80006EE0(&mm->group[k].actor)')
    association = EVENT / 'fn_801CA138.cpp'
    edit(association, '#include "game/rF_8017F400/types.h"',
         '#include "game/rF_8017F400/types.h"\n' + DECOR_HEADER)
    edit(association, 'int fn_801CA138(u8* p, const char* a, void* b, void* c) {\n'
         '    return fn_80014E24(fn_80007F3C(p + 4), a, b, c);',
         'int fn_801CA138(MapGroup* group, const char* a, void* b, void* c) {\n'
         '    return fn_80014E24(fn_80007F3C(&group->actor), a, b, c);')
    edit(association, 'u8* p, const char* a, void* b\n#else', 'MapGroup* p, const char* a, void* b\n#else')
    edit(association, '    fn_80014F64(fn_80007F3C(p + 4), a, b);',
         '#if TARGET_PC\n    fn_80014F64(fn_80007F3C(&p->actor), a, b);\n'
         '#else\n    fn_80014F64(fn_80007F3C(p + 4), a, b);\n#endif')
    edit(association, '''typedef struct MFlags {
    u32 pad0 : 11;
    u32 b11 : 1;
    u32 pad12 : 7;
    u32 b19 : 1;
    u32 b20 : 1;
    u32 pad21 : 1;
    u32 b22 : 1;
    u32 pad23 : 4;
    u32 b27 : 1;
    u32 pad28 : 4;
} MFlags;

typedef struct MInner {
    u8 pad[0xB8];
    union {
        MFlags f;
        u32 w;
    };
} MInner;''', 'typedef MapGroup MInner;')
    for old, new in (('m->in->f.b22', '(m->in->flags >> 9) & 1'),
                     ('m->in->f.b19', '(m->in->flags >> 12) & 1'),
                     ('in->f.b19', '(in->flags >> 12) & 1'),
                     ('in->f.b11', '(in->flags >> 20) & 1'), ('in->w', 'in->flags')):
        edit(association, old, new)


def map_model_edits(edit: Edit) -> None:
    header = MAP / 'map3d.h'
    edit(header, 'struct MapModel {\n    u8 pad0[4];', 'struct MapModel {\n    void* archive;')
    edit(header, '    u8 pad14[0x3C - 0x14];',
         '    void* x14;\n    void* x18;\n    u8 pad1c[0x3C - 0x14 - 2 * sizeof(void*)];')
    edit(header, '    u8 pad54[0x80 - 0x54];', '''    u8 x54, x55, x56, x57;
    f32 x58, x5c;
    u8 x60, x61, x62, x63, x64, x65;
    GColor x66;
    u8 x6A, x6B;
    Vec environment;
    u8 pad78[4];
    void* x7c;''')
    edit(header, '    u8 padBC[8];', '    void* xbc;')
    edit(header, '    u8 padCC[4];\n    f32 scale;', '    u8 xcc;\n    u8 padCD[3];\n    f32 scale;')
    edit(header, '    u8 padD4[0xE4 - 0xD4];', '    Vec translation;\n    f32 rotation;')
    edit(header, 'struct QTNode;', '''struct QTNode {
    u8 split;
    u8 visible;
    u16 count;
    Vec min, max;
    Mesh* head;
    Mesh* tail;
    QTNode* kid[4];
};''')
    # This file owns the native map descriptor. Its allocation and typed initialization
    # serve both the fallback loader and the public readers.
    allocator = MAP / 'fn_801386AC.cpp'
    edit(allocator, 'fn_80078CCC(0x294, lbl_803694D4 + 0x103, 0)',
         'fn_80078CCC(sizeof(MapModel), lbl_803694D4 + 0x103, 0)')
    init = MAP / 'fn_80138E6C.cpp'
    edit(init, 'struct IVec { int x, y, z; };', '')
    edit(init, 'void fn_80138E6C(u32* p) {\n    MapModel* mm = (MapModel*)p;\n    IVec v;\n    IVec dead;',
         'void fn_80138E6C(MapModel* mm) {\n    __builtin_memset(mm, 0, sizeof(*mm));')
    edit(init, '''    *(volatile u32*)&p[0x2F] = 0;
    p[0x2D] = 0;
    p[0] = 0;
    p[1] = 0;
    p[2] = 0;
    p[3] = 0;
''', '')
    edit(init, '''    p[5] = 0;
    p[6] = 0;
    p[4] = 0;
    p[0x2F] = 0;
    *(s8*)&mm->x4e = -1;
    *(f32*)&p[0x31] = 1.0f;
    *(f32*)&p[0x32] = 1000.0f;''', '''    mm->x4e = 0xFF;
    mm->xc4 = 1.0f;
    mm->xc8 = 1000.0f;''')
    edit(init, '''    ((u8*)p)[0x6A] = 0;
    ((u8*)p)[0x6B] = 0;
    *(f32*)&p[0x1B] = 8.0f;
    *(f32*)&p[0x1C] = 8.0f;
    *(f32*)&p[0x1D] = 1.0f;''', '''    mm->environment.x = 8.0f;
    mm->environment.y = 8.0f;
    mm->environment.z = 1.0f;''')
    edit(init, '''    p[7] = 0;
    p[8] = 0;
    p[9] = 0;
    p[10] = 0;
    p[0xB] = 0;
    p[0xC] = 0;
    p[0xD] = 0;
    p[0xE] = 0;
    p[0xF] = 0;
    p[0x10] = 0;
    p[0x11] = 0;
    p[0x12] = 0;
    ((u8*)p)[0x54] = 0xF8;
    ((u8*)p)[0x55] = 0;
    *(f32*)&p[0x16] = 1.0f;
    ((u8*)p)[0x56] = 0;
    ((u8*)p)[0x57] = 0;
    *(f32*)&p[0x17] = 0.0f;
    ((u8*)p)[0x64] = 0;
    ((u8*)p)[0x60] = 0;
    *(f32*)&p[0x1E] = 0.0f;
    v.x = 0;
    v.y = 0;
    v.z = 0;
    *(f32*)&p[0x35] = *(f32*)&v.x;
    *(f32*)&p[0x36] = *(f32*)&v.y;
    *(f32*)&p[0x37] = *(f32*)&v.z;
    *(f32*)&p[0x38] = 0.0f;
    ((u8*)p)[0xCC] = 0;
    *(int*)&dead.x = 0;
    *(int*)&dead.y = 0;
    *(int*)&dead.z = 0;''', '    mm->x54 = 0xF8;\n    mm->x58 = 1.0f;')
    shutdown = MAP / 'fn_80138000.cpp'
    edit(shutdown, '    u32* p = (u32*)mm;\n    if (MapLoaded(mm))', '    if (MapLoaded(mm))')
    for old, new in (('p[6]', 'mm->x18'), ('p[5]', 'mm->x14'), ('p[4]', 'mm->x10'),
                     ('p[0x1F]', 'mm->x7c'), ('p[0x2F]', 'mm->xbc'), ('p[0]', 'mm->archive')):
        # Replace complete pointer access forms, leaving unrelated functions' byte views alone.
        if old in ('p[6]', 'p[5]', 'p[4]'):
            edit(shutdown, f'        fn_80081A90((void*){old});', f'        fn_80081A90({new});')
            edit(shutdown, f'        {old} = 0;', f'        {new} = 0;')
        elif old == 'p[0x1F]':
            edit(shutdown, '        fn_8001D424((void*)p[0x1F]);',
                 '        if (mm->x7c) {\n            fn_8001D424(mm->x7c);\n            mm->x7c = 0;\n        }')
        else:
            release = 'fn_80078E24' if old == 'p[0x2F]' else 'fn_8023F1A8'
            edit(shutdown, f'if ({old}) {{', f'if ({new}) {{')
            edit(shutdown, f'{release}((void*){old});', f'{release}({new});')
            edit(shutdown, f'{old} = 0;', f'{new} = 0;')
    layout = MAP / 'fn_801369BC.cpp'
    edit(layout, '#include "game/rL_80133EB4/types.h"', MAP_HEADER)
    edit(layout, 'struct Color { u8 r, g, b, a; };', 'typedef GColor Color;')
    edit(layout, '''struct MM {
    u8 pad0[0x10];
    void* x10;
    u8 pad14[0x54 - 0x14];
    u8 x54, x55, x56, x57;
    f32 x58, x5c;
    u8 x60, x61, x62, x63, x64, x65;
    Color x66;
    u8 pad6a[0x8A - 0x6A];
    char name[1];
};''', 'typedef MapModel MM;')
    tree = MAP / 'fn_80133EB4.cpp'
    edit(tree, '#include "game/rL_80133EB4/types.h"', MAP_HEADER)
    edit(tree, '''struct Mesh {
    u8 flags;         /* 0x00 */
    u8 pad1[0xF];
    u8* owner;        /* 0x10 */
    u8 pad14[0xB0 - 0x14];
    f32 minx, miny, minz; /* 0xB0 */
    f32 maxx, maxy, maxz; /* 0xBC */
    Mesh* next;       /* 0xC8 */
    u8 padCC[4];
};

struct QTNode {
    u8 split;         /* 0x00 */
    u8 visible;       /* 0x01 */
    u16 count;        /* 0x02 */
    Vec min;          /* 0x04 */
    Vec max;          /* 0x10 */
    Mesh* head;       /* 0x1C */
    Mesh* tail;       /* 0x20 */
    QTNode* kid[4];   /* 0x24 */
};
''', '')
    edit(tree, '*(u32*)(m->owner + 0xB8)', 'm->group->flags')


def mesh_edits(edit: Edit) -> None:
    header = MAP / 'map3d.h'
    edit(header, DECOR_HEADER, MESH_HEADER)
    edit(header, '''/* One map block, 0xD0 bytes. Quadtree nodes chain them through next. */
struct Mesh {
    u8 flags;         /* 0x00: 4 hidden, 0x20 culled, 0x40 ... */
    s8 tx, ty;        /* 0x01 tile position */
    u8 pad3;
    s8 x0, y0, x1, y1; /* 0x04 tile bounds */
    u8 pad8[8];
    MapGroup* group;  /* 0x10 */
    u8 pos14[0xB0 - 0x14];
    f32 minx, miny, minz; /* 0xB0 */
    f32 maxx, maxy, maxz; /* 0xBC */
    Mesh* next;       /* 0xC8 */
    u8 padCC[4];
};
''', '')
    edit(MAP / 'fn_80134ECC.cpp', '(u8*)m + 0x14', '&m->actor')
    shutdown = MAP / 'fn_80138000.cpp'
    edit(shutdown, 'fn_80006EE0(mm->mesh[k].pos14)', 'fn_80006EE0(&mm->mesh[k].actor)')
    for plural, count in (('mesh', 'nMesh'), ('group', 'nGroup')):
        edit(shutdown, f'k < mm->{count}; k++) fn_80006EE0(&mm->{plural}[k].actor)',
             f'mm->{plural} && k < mm->{count}; k++) fn_80006EE0(&mm->{plural}[k].actor)')
    loader = MAP / 'fn_8013608C.cpp'
    edit(loader, 'extern u8* fn_801CBA60(Mesh*, u8*);', '''extern u8* fn_801CBA60(Mesh*, u8*);
extern MapModel* fn_8013B9A8(void);

MapGroup* fe10_native_map_group_at(unsigned int index) {
    MapModel* map = fn_8013B9A8();
    return map && map->group && map->nGroup > 0 && index < (unsigned int)map->nGroup ? &map->group[index] : 0;
}

u8 fe10_native_map_variant(void) {
    MapModel* map = fn_8013B9A8();
    return map ? map->xb1 : 0;
}

void* fe10_native_map_x7c(void) {
    MapModel* map = fn_8013B9A8();
    return map ? map->x7c : 0;
}

int fe10_native_load_map_groups(MapModel* map, u8* stream, const char* path) {
    if (map->nGroup <= 0) {
        map->group = 0;
        return 1;
    }
    if (!stream) return 0;
    MapGroup* groups = static_cast<MapGroup*>(fn_800791B0((u32)map->nGroup * sizeof(MapGroup)));
    if (!groups) return 0;
    for (int i = 0; i < map->nGroup; ++i) stream = fn_801C9FC4(&groups[i], stream, path);
    map->group = groups;
    return 1;
}''')
    edit(loader, 'mm->nMesh * 0xD0', 'mm->nMesh * sizeof(Mesh)')
    edit(loader, '        p = fn_801CBA60(m, p);', '        p = fn_801CBA60(m, p);\n'
         '        if (!p) {\n            mm->nMesh = i;\n            return 0;\n        }')
    edit(loader, '    m = mm->mesh;', '    m = mm->mesh;\n    if (!m && mm->nMesh > 0) return 0;')
    edit(header, 'static inline Mesh* MeshAt(',
         'extern "C" int fe10_native_load_map_groups(MapModel*, u8*, const char*);\n\nstatic inline Mesh* MeshAt(')

    for symbol in ('801CBA60', '801CC06C'):
        path = EVENT / f'fn_{symbol}.cpp'
        edit(path, EVENT_HEADER, EVENT_HEADER + '\n' + MESH_HEADER)
        read = symbol == '801CBA60'
        first = 'u8 x0, x1, x2, x3; s8 x4, x5, x6, x7;' if read else 'u8 x0; s8 x1, x2; u8 x3; s8 x4, x5, x6, x7;'
        tail = 'u16' if read else 's16'
        last = 'u8 xCC, xCD, xCE, xCF;' if read else 'u8 xCC, xCD; s8 xCE, xCF;'
        edit(path, f'''typedef struct MDef {{ u8 pad[0xB8]; u32 fl; }} MDef;
typedef struct MH {{ u32 fl; void* x4; u8 pad[0x54]; f32 x5C; u8 pad60[0xC8 - 0x74]; }} MH;
typedef struct MObj {{
    {first}
    {tail} x8; s16 xA; f32 xC; MDef* def;
    MH h;
    u32 xC8; {last}
}} MObj;
typedef struct MMap {{ u8 pad[8]; u8* defs; u8 padC[0xB1 - 0xC]; u8 xB1; }} MMap;
extern MMap* fn_8013B9A8(void);''', 'typedef MapGroup MDef;\ntypedef GActor MH;\ntypedef Mesh MObj;')
        for old, new in (('o->x0', 'o->flags'), ('o->def', 'o->group'), ('&o->h', '&o->actor'),
                         ('d->fl', 'd->flags'), ('h->fl', 'h->flags')):
            edit(path, old, new)
        if read:
            edit(path, '    MMap* m = fn_8013B9A8();\n', '')
            edit(path, 'd = (MDef*)(m->defs + di * 0xC0);', 'd = fe10_native_map_group_at(di);\n    if (!d) return 0;')
            edit(path, 'o->xC8 = 0;', 'o->next = 0;')
            edit(path, 'h->x4 = (u8*)d + 4;', 'h->parent = &d->actor;')
            edit(path, 'switch (m->xB1)', 'switch (fe10_native_map_variant())')
            edit(path, 'h->x5C', 'h->scale')
            for old, new in (('o->x1', 'o->tx'), ('o->x2', 'o->ty'), ('o->x3', 'o->pad3'),
                             ('o->x4', 'o->x0'), ('o->x5', 'o->y0'), ('o->x6', 'o->x1'), ('o->x7', 'o->y1')):
                edit(path, old, new)
        else:
            edit(path, 'fn_80006A64(*(void**)((u8*)fn_8013B9A8() + 0x7C), tex, 0);',
                 'fn_80006A64(fe10_native_map_x7c(), tex, 0);')
            edit(path, 'void fn_801CC06C(u8* o)', 'void fn_801CC06C(Mesh* o)')
            edit(path, 'fn_8001D44C(o + 0x20, mtx);', 'fn_8001D44C(o->actor.xC, mtx);')
            edit(path, 'u8 a = o[0x1F];', 'u8 a = o->actor.color.a;')
            edit(path, 'o->x3 = s;', 'o->pad3 = s;')

    association = EVENT / 'fn_801CA138.cpp'
    edit(association, DECOR_HEADER, MESH_HEADER)
    edit(association, 'p + 0x14', '&reinterpret_cast<Mesh*>(p)->actor')
    edit(association, 'u8* t = &reinterpret_cast<Mesh*>(p)->actor;',
         'GActor* t = &reinterpret_cast<Mesh*>(p)->actor;')
    bounds = EVENT / 'fn_801CCA38.cpp'
    edit(bounds, EVENT_HEADER, EVENT_HEADER + '\n' + MESH_HEADER)
    edit(bounds, 'typedef struct BDef { u8 pad[0xa0]; Vec3 lo; Vec3 hi; u32 fl; } BDef;', 'typedef MapGroup BDef;')
    edit(bounds, 'typedef struct BObj { u8 pad[0x10]; BDef* def; u8 pad14[0x24 - 0x14]; f32 mtx[3][4]; u8 pad54[0xb0 - 0x54]; Vec3 mn; Vec3 mx; } BObj;',
         'typedef Mesh BObj;')
    for old, new in (('o->def', 'o->group'), ('Vec3 a = d->lo;', 'Vec3 a = {d->xA0, d->xA4, d->xA8};'),
                     ('Vec3 b = d->hi;', 'Vec3 b = {d->xAC, d->xB0, d->xB4};'), ('d->fl', 'd->flags'),
                     ('o->mtx', 'o->actor.x10')):
        edit(bounds, old, new)
    for abbreviation, field, initial in (('mn', 'min', 'lbl_8036E994'), ('mx', 'max', 'lbl_8036E9A0')):
        edit(bounds, f'{{ Vec3 k = {initial}; o->{abbreviation} = k; }}',
             f'{{ Vec3 k = {initial}; o->{field}x = k.x; o->{field}y = k.y; o->{field}z = k.z; }}')
        for axis in 'xyz':
            edit(bounds, f'o->{abbreviation}.{axis}', f'o->{field}{axis}')


def mesh_readers(edit: Edit) -> None:
    owner = EVENT / 'fn_801CAE88.cpp'
    edit(owner, EVENT_HEADER, EVENT_HEADER + '\n' + MESH_HEADER)
    edit(owner, '''typedef struct MInn { u8 pad[0xB8]; u32 xB8; u8 padBC[0xCD - 0xBC]; u8 xCD; } MInn;
typedef struct MObj {
    u8 x0[0x10];
    MInn* x10;
    u8 x14[0xB9];
    u8 xCD;
} MObj;''', 'typedef Mesh MObj;')
    for old, new in (('p->m->x14', '&p->m->actor'), ('m->x14', '&m->actor'),
                     ('m->x10->xB8', 'm->group->flags')):
        edit(owner, old, new)
    for symbol in ('801CA4FC', '801CA688'):
        path = EVENT / f'fn_{symbol}.cpp'
        edit(path, EVENT_HEADER, EVENT_HEADER + '\n' + MESH_HEADER)
        edit(path, '''typedef struct Mdl { u32 flags; u8 pad[0x58]; f32 x5C; u8 pad60[0x18]; f32 x78; } Mdl;
typedef struct MInn { u8 pad[0xA]; s16 xA; u8 padC[0xAC]; u32 xB8; u8 padBC[0]; } MInn;
typedef struct MObj {
    u8 x0;
    u8 pad1[3];
    s8 x4, x5, x6, x7;
    u8 pad8[4];
    f32 xC;
    MInn* x10;
    Mdl x14;
} MObj;''', 'typedef GActor Mdl;\ntypedef MapGroup MInn;\ntypedef Mesh MObj;')
        edit(path, '->xB8', '->flags')
        if symbol == '801CA4FC':
            edit(path, 'ptr32<MInn> m;', 'ptr32<Mesh> m;')
            edit(path, 'p->m = (MInn*)m;', 'p->m = static_cast<Mesh*>(m);')
            for old, new in (('p->m->x14', 'p->m->actor'), ('m->x14', 'm->actor'),
                             (')->x14', ')->actor'),
                             ('p->m->x10', 'p->m->group'), ('m->x10->flags', 'm->group->flags')):
                edit(path, old, new)
        else:
            edit(path, 'm->x14', 'm->actor')
            edit(path, 'm->x10', 'm->group')
            edit(path, '&((MdlM*)a)->mtx', 'a->x10')
            edit(path, '(u8*)a + 0x10', 'a->x10')
        for old, new in (('a->x5C', 'a->scale'), ('m->x0', 'm->flags'),
                         ('m->x4', 'm->x0'), ('m->x5', 'm->y0'), ('m->x6', 'm->x1'), ('m->x7', 'm->y1')):
            # Some of these fields are used only by the other member of the pair.
            if old in ('a->x5C', 'm->x0') or symbol == '801CA4FC':
                edit(path, old, new)
    plate = EVENT / 'fn_801CD478.cpp'
    edit(plate, EVENT_HEADER, EVENT_HEADER + '\n' + MESH_HEADER)
    edit(plate, 'typedef struct MObj { u8 x0; u8 pad1[3]; s8 x0l, y0l, x1l, y1l; u8 pad8[0x14 - 8]; u8 mdl[1]; } MObj;',
         'typedef Mesh MObj;')
    for old, new in (('o->x0l', 'o->x0'), ('o->y0l', 'o->y0'),
                     ('o->x1l', 'o->x1'), ('o->y1l', 'o->y1'), ('o->mdl', '&o->actor')):
        edit(plate, old, new)


def map_fallback_support(edits: Edit) -> None:
    camera = GAME / 'rA_800068A0/fn_8000F48C.cpp'
    edits(camera, 'void fn_8000FA18(GCamera* c, f32 n, f32 f) {', '''void fe10_native_set_map_camera(f32 fov) {
    GCamera* c = lbl_804CB080;
    if (!c) return;
    c->fovy = fov;
    c->aspect = c->vpW / c->vpH;
}

void fn_8000FA18(GCamera* c, f32 n, f32 f) {''')
    # The loader already uses the typed map name. Its environment helpers must
    # use the same object before the quadtree is populated.
    sound = MAP / 'fn_8013AC48.cpp'
    edits(sound, '#include "game/rL_80133EB4/types.h"', MAP_HEADER)
    edits(sound, '''struct Env2 { u8 pad[0x6A]; u8 a, b; f32 x, y, z; };
struct MA2 { u8 pad0[0x8A]; char name[0x27]; u8 xb1; };
#define MapModel MA2
''', '')
    edits(sound, '''            Env2* v = (Env2*)mm;
            v->a = e->a;
            v->b = e->b;
            v->x = e->x;
            v->y = e->y;
            v->z = e->z;''', '''            mm->x6A = e->a;
            mm->x6B = e->b;
            mm->environment.x = e->x;
            mm->environment.y = e->y;
            mm->environment.z = e->z;''')
    transforms = MAP / 'fn_8013AF10.cpp'
    edits(transforms, '''struct MMx {
    u8 pad0[0xC];
    Mesh* mesh;
    u8 pad10[0x52 - 0x10];
    s16 nMesh;
    u8 pad54[0xB1 - 0x54];
    u8 xb1;
    u8 padb2[0xCC - 0xB2];
    u8 xcc;
    u8 padcd[0xD0 - 0xCD];
    f32 scale;
    Vec t;
    f32 rot;
    u8 xe4[0x30];
    MapEntry18 lights[16];
};''', 'typedef MapModel MMx;')
    edits(transforms, 'mm->t;', 'mm->translation;')
    edits(transforms, 'mm->rot;', 'mm->rotation;')
    edits(transforms, '''struct Env {
    u8 pad[0x6A];
    u8 a, b;
    f32 x, y, z;
    u8 pad78[0xD0 - 0x78];
    f32 scale;
};''', 'typedef MapModel Env;')
    for old, new in (('e->a', 'e->x6A'), ('e->b', 'e->x6B'), ('e->z', 'e->environment.z'),
                     ('e->x;', 'e->environment.x;'), ('e->y;', 'e->environment.y;')):
        edits(transforms, old, new)
    edits(transforms, 'EnvSet((Env*)mm);', 'EnvSet(mm);')
    draw = MAP / 'fn_801368DC.cpp'
    edits(draw, 'struct H18 { u8 pad[0x18]; u8* w; };', '')
    edits(draw, 'u8* w = ((H18*)mm)->w;', 'u8* w = static_cast<u8*>(mm->x18);')


def map_decor_fallback_source(name: str, source: str) -> str:
    def replace(old: str, new: str) -> None:
        nonlocal source
        if old not in source:
            raise ValueError(f'{name}: missing native fallback anchor {old!r}')
        source = source.replace(old, new)

    if name == 'fn_80139A7C':
        if 'fn_80139A7C(' not in source:
            raise ValueError(f'{name}: original map loader is missing')
        return '#include "map_decor_fallback.inc"\n'
    if name == 'fn_80138FF8':
        replace('struct Emit { u8 pad0[0x14]; Mesh* mesh; };', 'typedef MapEntry18 Emit;')
        replace('for (I = mm->nMesh - 1, O = I * 0xD0; I >= 0; O -= 0xD0, I--)',
                'for (I = mm->nMesh - 1; I >= 0; I--)')
        replace('M = (Mesh*)((u8*)mm->mesh + O);', 'M = MeshAt(mm, I);')
        replace('if (((Emit*)&mm->lights[i])->mesh == m) return (Emit*)&mm->lights[i];',
                'if (mm->lights[i].mesh == m) return &mm->lights[i];')
        return source
    if name != 'fn_801CC5CC':
        raise ValueError(f'{name}: no native map fallback')
    replace(EVENT_HEADER, MAP_HEADER)
    replace('''typedef struct MDef { u8 pad[0xB8]; u32 fl; } MDef;
typedef struct MH { u32 fl; void* x4; u8 pad[0x54]; f32 x5C; u8 pad60[0xC8 - 0x74]; } MH;
typedef struct MObj {
    u8 x0; s8 x1, x2; u8 x3; s8 x4, x5, x6, x7;
    s16 x8; s16 xA; f32 xC; MDef* def;
    MH h;
    u32 xC8; u8 xCC, xCD; s8 xCE, xCF;
} MObj;
typedef struct MMap { u8 pad[8]; u8* defs; u8 padC[0xB1 - 0xC]; u8 xB1; } MMap;
extern MMap* fn_8013B9A8(void);''',
            'typedef MapGroup MDef;\ntypedef Mesh MObj;\nextern MapModel* fn_8013B9A8(void);')
    for old, new in (('    u8* m;', '    MapModel* m;'), ('(u8*)fn_8013B9A8()', 'fn_8013B9A8()'),
                     ('o->def', 'o->group'), ('o->x0', 'o->flags'), ('o->x1', 'o->tx'),
                     ('o->x2', 'o->ty'), ('o->x3', 'o->pad3'), ('d->fl', 'd->flags'),
                     ('((u8*)d)[0xBC]', 'd->xBC'), ('((u8*)d)[0xBD]', 'd->xBD'),
                     ('*(f32*)(m + 0xD0)', 'm->scale'), ('m[0xB1]', 'm->xb1'),
                     ('m + 0xE4', 'm->xe4'), ('(u8*)o + 0x24', 'o->actor.x10'),
                     ('m[0x56]', 'm->x56'), ('*(f32*)(m + 0x58)', 'm->x58')):
        replace(old, new)
    return source


def map_native_readers(edit: Edit) -> None:
    header = MAP / 'map3d.h'
    edit(header, '    u8 pad0[0x18];\n};', '    u8 sound[0x18];\n    Mesh* mesh;\n};')
    edit(header, '    u8 pad78[4];', '    f32 x78;')

    mirror = automatic('801CCC44')
    edit(mirror, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n' + MESH_HEADER)
    edit(mirror, 'void fn_801CCC44(s8 *arg0, s32 arg1)', 'void fn_801CCC44(Mesh *arg0, s32 arg1)')
    edit(mirror, 'M2C_FIELD(arg0, u8 *, 0)', 'arg0->flags')
    edit(mirror, 'M2C_FIELD(arg0, s32 *, 0x14)', 'arg0->actor.flags')

    association = EVENT / 'fn_801CA138.cpp'
    edit(association, '    p[0xCD] = a;', '    reinterpret_cast<Mesh*>(p)->xCD = a;')

    audio = MAP / 'fn_8013A8D8.cpp'
    edit(audio, '((u8*)m)[0xcd]', 'm->xCD')
    edit(audio, '    u8* out;', '    MapEntry18* out;')
    edit(audio, 'out = (u8*)mm->lights;', 'out = mm->lights;')
    edit(audio, 'for (i = 0; i < c; i++, e++)', 'for (i = 0; i < c && n < 16; i++, e++)')
    edit(audio, 'out += 0x18', 'out++')
    edit(audio, '*(Mesh**)(out + 0x14) = m;', 'out->mesh = m;')
    edit(MAP / 'fn_8013B74C.cpp', '*(Mesh**)((u8*)e + 0x14) == m', 'e->mesh == m')
    entry = MAP / 'fn_8013F13C.cpp'
    edit(entry, '''    u8* e;
    int i;
    if (key) {
        e = (u8*)mm->lights;
        for (i = 0; i < 16; i++) {
            if (*(Mesh**)(e + 0x14) == key) return &mm->lights[i];
            e += 0x18;
        }
    }''', '''    if (key) {
        for (int i = 0; i < 16; ++i) {
            if (mm->lights[i].mesh == key) return &mm->lights[i];
        }
    }''')
    edit(MAP / 'fn_801386AC.cpp', '*(f32*)((u8*)mm + 0x78)', 'mm->x78')

    teardown = MAP / 'fn_80138000.cpp'
    edit(teardown, '''#if TARGET_PC
extern FE10_PROTO void fn_8000FA18(f32, f32, p32arg);
#else
extern void fn_8000FA18(f32, f32, int);
#endif''', 'struct GCamera;\nextern void fn_8000FA18(GCamera*, f32, f32);')
    edit(teardown, 'fn_8000FA18(2.0f, 2000.0f, 0);', 'fn_8000FA18(0, 2.0f, 2000.0f);')
    edit(teardown, 'for (j = 0; j < 16; j++) fn_802726C8(&mm->lights[j], 0);',
         'for (j = 0; j < 16; j++) {\n        fn_802726C8(&mm->lights[j], 0);\n        mm->lights[j].mesh = 0;\n    }')

    wrappers = MAP / 'fn_small.cpp'
    edit(wrappers, '#include "game/rL_80133EB4/types.h"', MAP_HEADER)
    edit(wrappers, 'struct Sc;', 'typedef MapModel Sc;')
    edit(wrappers, '''struct M0D { u8 pad0[0x14]; u32 flags; u8 pad18[0xD0 - 0x18]; };
struct T0D { u8 pad0[0xC]; M0D* m; u8 pad10[0x52 - 0x10]; s16 n; };

void fn_8013B288(T0D* t, u32 x) {
    M0D* m = t->m;
    int i;
    for (i = 0; i < t->n; i++) {
        m->flags ^= x;
        m++;
    }
}''', '''void fn_8013B288(MapModel* map, u32 flags) {
    for (int i = 0; i < map->nMesh; ++i) map->mesh[i].actor.flags ^= flags;
}''')
    edit(wrappers, 'struct Sc { u8 pad0[0x10]; u32 x10; u8 pad14[0x60 - 0x14]; u8 x60; '
         'u8 pad61[0xB4 - 0x61]; u32 pad_b0_bit31 : 1; u32 bit30 : 1; };', '')
    edit(wrappers, 'return s->x10;', 'return fe10_c32(s->x10);')
    edit(wrappers, 'return s->bit30;', 'return (s->flags >> 30) & 1;')

    for file, pairs in (
        ('fn_801435E4.cpp', (('((u8*)mm)[0x65]', 'mm->x65'),)),
        ('fn_8014348C.cpp', (('col = *(Color*)((u8*)mm + 0x66);',
                            'Color value = {mm->x66.r, mm->x66.g, mm->x66.b, mm->x66.a};\n        col = value;'),)),
        ('fn_80146BAC.cpp', (('*(u8**)((u8*)mm + 0x14)', 'static_cast<u8*>(mm->x14)'),
                             ('*(void**)((u8*)mm + 0x14)', 'mm->x14'),
                             ('((u8*)mm)[0x57]', 'mm->x57'), ('((u8*)mm)[0x60]', 'mm->x60'))),
    ):
        for old, new in pairs:
            edit(MAP / file, old, new)
