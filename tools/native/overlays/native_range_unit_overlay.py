"""Use the live roster layout in range callbacks and their unit dependencies."""

from native_call_overlay import Edit, GAME


RANGE = GAME / 'rB_8002E1C4'
UNIT = GAME / 'rH_80112B48'
HEADER = '#include "range_map_unit.h"'
UNIT_HEADER = '#include "game/rH_80112B48/unit.h"'
SIDE_HEADER = '#include "unit_side_list.h"'
LOCAL_CALLBACK_TYPES = '''#include "game/rB_8002E1C4/types.h"

/* Map-range highlight functor callbacks: visit(self, target) marks the
 * target's tile in the highlight layer lbl_803E7320 when it qualifies. */

typedef struct MapUnit {
    u8 pad[0xf4];
    void* xf4;  /* 0x0f4 faction / army */
    u8 padf8[0xfc - 0xf8];
    u8 xfc;     /* 0x0fc */
    u8 padfd[0x102 - 0xfd];
    s8 x;       /* 0x102 */
    s8 y;       /* 0x103 */
    u8 pad104[0x10c - 0x104];
    u32 x10c;
    u16 x110;
    u8 pad112[2];
    s8 x114;    /* current HP */
    u8 pad115[0x12c - 0x115];
    u8 x12c[0x1bc - 0x12c]; /* skills */
} MapUnit;

typedef struct Functor {
    void* vt;
    MapUnit* u;
} Functor;

extern u8 lbl_803E7320[];
void fn_800CFB34(void* map);
#if TARGET_PC
FE10_PROTO void fn_800CFC50(void* layer, s8 x, s8 y, u8 v, void *);
#else
void fn_800CFC50(void* layer, s8 x, s8 y, u8 v, int mode);
#endif
MapUnit* fn_8012CF28(s8 x, s8 y);
int fn_8010E398(void* a, void* b);
s16 fn_801237EC(MapUnit* u);
int fn_80108F68(void* p);'''


def range_unit_edits(edit: Edit) -> None:
    layout = UNIT / 'unit.h'
    edit(layout, '#include "game/rH_80112B48/types.h"',
         '#include "game/rH_80112B48/types.h"\n\n'
         '#ifndef __cplusplus\n'
         'typedef struct Unit Unit;\n'
         'typedef struct Person Person;\n'
         'typedef struct Job Job;\n'
         'typedef struct Inv Inv;\n'
         '#endif')
    edit(layout, '/* A unit: 0x3F0 bytes, in the array at lbl_804CB810. */',
         '/* Live unit in the array at lbl_804CB810. Use sizeof(Unit) for its stride. */')
    edit(layout, '        u8 skills110[4];', '        u8 skills110[4];\n        u16 status110;')
    edit(layout, '    u8 pad2F4[0x300 - 0x2F4];',
         '    void* linkedPerson; /* Wii +0x2FC, in the aligned native storage before sup. */\n'
         '    u8 pad2F4[4];')
    edit(layout, '    u8 pad348[0x37E - 0x348];',
         '    u8 pad348[0x37C - 0x348];\n    u16 resource37C;')
    edit(layout, '    s16 s2D4[0x10]; /* 0x2D4 */',
         '    s16 s2D4[12]; /* 0x2D4 */\n'
         '    u8* bitset2ECVtable;\n'
         '    u32 bitset2ECWords[3];')
    edit(layout, '    u8 pad2F4[4];\n', '')
    edit(layout, '    u8 pad348[0x37C - 0x348];',
         '    u8* supportBitsetVtables[3];\n'
         '    u32 supportBitsetWords[3][3];\n'
         '    s8 support378, support379;\n'
         '    s16 support37A;')
    edit(layout, '    u8 pad381[0x390 - 0x381];',
         '    u8 pad381;\n'
         '    u16 support382[6];\n'
         '    u8 support38E, support38F;')
    edit(layout, '    u32 w3C4;', '    void* p3C4;')
    edit(layout, '    u8 pad3C9[7];', '    u8 pad3C9[3];')
    edit(layout, '    u8 pad3D1[0x3F0 - 0x3D1];', '    u8 pad3D1[3];')
    edit(UNIT / 'fn_801282F0.cpp', 'u->w3C4 = 0;', 'u->p3C4 = 0;')

    ctor = UNIT / 'fn_8012E264.cpp'
    edit(ctor, UNIT_HEADER, UNIT_HEADER + '\n#include "array_runtime.h"')
    for declaration in (
        'extern void fn_8028BFD8(void*, void*, void*, u32, u32);',
        'extern void fn_80129150(void*);',
    ):
        edit(ctor, declaration + '\n', '')
    edit(ctor, '''    {
        Slot* s = (Slot*)u->skills;
        do {
            s->init();
            s++;
        } while (s < (Slot*)u->inv);
    }
    fn_8028BFD8(u->inv, (void*)fn_80111B34, (void*)fn_80111C24, 0x28, 7);
    *(u16*)((u8*)u + 0x382) = 0;
    *(u8**)((u8*)u + 0x2ec) = lbl_80379438;
    *(u8**)((u8*)u + 0x348) = lbl_80379438;
    *(u8**)((u8*)u + 0x358) = lbl_80379438;
    *(u8**)((u8*)u + 0x368) = lbl_80379438;
    *(u16*)((u8*)u + 0x384) = 0;
    *(u16*)((u8*)u + 0x386) = 0;
    *(u16*)((u8*)u + 0x388) = 0;
    *(u16*)((u8*)u + 0x38a) = 0;
    *(u16*)((u8*)u + 0x38c) = 0;
    *((u8*)u + 0x38e) = 0;
    *((u8*)u + 0x38f) = 0;
    fn_80129150((u8*)u + 0x3c4);''', '''    for (unsigned i = 0; i < sizeof(u->skills) / sizeof(Slot); ++i) {
        Slot slot;
        slot.init();
        const unsigned initialized = __builtin_offsetof(Slot, flags) + sizeof(slot.flags);
        __builtin_memcpy(u->skills + i * sizeof(Slot), &slot, initialized);
    }
    fn_8028BFD8(u->inv, (void*)fn_80111B34, (void*)fn_80111C24,
                sizeof(u->inv[0]), sizeof(u->inv) / sizeof(u->inv[0]));
    u->bitset2ECVtable = lbl_80379438;
    for (unsigned i = 0; i < 3; ++i) u->supportBitsetVtables[i] = lbl_80379438;
    __builtin_memset(u->support382, 0, sizeof(u->support382));
    u->support38E = u->support38F = 0;
    u->p3C4 = 0;
    u->b3C8 = 0;''')
    reset = UNIT / 'fn_80121E3C.cpp'
    edit(reset, '''typedef void (Sk::*SkMF)();
struct SkFn {
    SkMF f;
    SkFn() {}
    SkFn(SkMF x) : f(x) {}
};
extern SkMF lbl_80385D70;
static inline SkFn Mk(SkMF f) { return SkFn(f); }

static inline SkFn SkEach(Sk* a, Sk* e, SkFn f) {
    while (a != e) {
        (a->*f.f)();
        a++;
    }
    return f;
}

''', '')
    edit(reset, 'static inline void SkEach2(Sk* a, Sk* e, SkFn f) { SkFn h = SkEach(a,e,f); }\n', '')
    edit(reset, '''    {
        SkFn g(lbl_80385D70); SkEach(SKS(u), SKS(u) + 18, g);
    }''', '''    // The Wii member callback clears only the 32-bit skill reference.
    for (unsigned i = 0; i < sizeof(u->skills); i += sizeof(Sk))
        fe10_native_ptr32_store(u->skills + i, 0);''')
    edit(reset, '''    {
        int i;
        for (i = 0; i < 12; i++) {
            u->s2D4[i] = 0;
        }
        for (i = 0; i < 4; i++) {
            *(u32*)((u8*)u + 0x2f0 + i * 4) = 0;
        }
    }''', '''    memset(u->s2D4, 0, sizeof(u->s2D4));
    memset(u->bitset2ECWords, 0, sizeof(u->bitset2ECWords));
    u->linkedPerson = 0;''')
    edit(reset, '''    {
        int i;
        for (i = 0; i < 3; i++) {
            *(u32*)((u8*)u + 0x34c + i * 4) = 0;
        }
        for (i = 0; i < 3; i++) {
            *(u32*)((u8*)u + 0x35c + i * 4) = 0;
        }
        for (i = 0; i < 3; i++) {
            *(u32*)((u8*)u + 0x36c + i * 4) = 0;
        }
        for (i = 0; i < 6; i++) {
            *(u16*)((u8*)u + 0x382 + i * 2) = 0;
        }
    }
    *((u8*)u + 0x38e) = 0;
    *((u8*)u + 0x38f) = 0;''', '''    memset(u->supportBitsetWords, 0, sizeof(u->supportBitsetWords));
    memset(u->support382, 0, sizeof(u->support382));
    u->support38E = u->support38F = 0;''')
    for offset, field in (('378', 'support378'), ('379', 'support379')):
        edit(reset, f'*((s8*)u + 0x{offset})', f'u->{field}')
    edit(reset, '*(s16*)((u8*)u + 0x37a)', 'u->support37A')
    edit(reset, '*(u16*)((u8*)u + 0x37c) = 0;', 'u->resource37C = 0;')

    side_skill = GAME / 'auto/80100000/fn_80106DD0.c'
    edit(side_skill, '''#include "game/auto/m2c_prelude.h"
#if TARGET_PC
FE10_PROTO int fn_8011B77C(void *, void *);
#else
s32 fn_8011B77C();
#endif
#if TARGET_PC
FE10_PROTO extern void *lbl_804CA4D8;
#else
extern s32 lbl_804CA4D8;
#endif''', UNIT_HEADER + '\n' + SIDE_HEADER + '\n#include "native_skill_lookup.h"\n\n'
         'extern void *lbl_804CA4D8;')
    edit(side_skill, 'u8 *arg0, s8 *arg1', 'u8 *arg0, Unit *unit')
    edit(side_skill, 'arg1 + 0x12C', 'unit->skills')
    edit(side_skill, 'M2C_FIELD(M2C_FIELD(arg1, s8 **, 0xF4), u8 *, 8)',
         '(u8)fe10_unit_side_index(unit->team)')

    bits = UNIT / 'fn_8012E440.cpp'
    save = UNIT / 'fn_801213D0.cpp'
    for index, (object_offset, words_offset) in enumerate((
        ('348', '34c'), ('358', '35c'), ('368', '36c'),
    )):
        words = f'u->supportBitsetWords[{index}]'
        edit(bits, f'(u32*)((u8*)u + 0x{words_offset})', words)
        edit(save, f'VS(u, 0x{object_offset})->save(s)', f'fn_8008A780(s, sizeof({words}), {words})')
        edit(save, f'VS(u, 0x{object_offset})->load(s)', f'fn_8008A43C(s, sizeof({words}), {words})')
    edit(save, 'VS(u, 0x2ec)->save(s)', 'fn_8008A780(s, sizeof(u->bitset2ECWords), u->bitset2ECWords)')
    edit(save, 'VS(u, 0x2ec)->load(s)', 'fn_8008A43C(s, sizeof(u->bitset2ECWords), u->bitset2ECWords)')
    for offset, width, field in (
        ('378', 8, 'support378'), ('379', 8, 'support379'),
        ('37a', 16, 'support37A'), ('37c', 16, 'resource37C'),
    ):
        edit(save, f'U{width}(u, 0x{offset})', f'u->{field}')
    edit(save, '(u8*)u + 0x382', 'u->support382')
    update = UNIT / 'fn_8011D580.cpp'
    for index in range(6):
        edit(update, f'*(u16*)((u8*)u + 0x{0x382 + 2 * index:x})', f'u->support382[{index}]')
    for path, offsets in ((update, ('38e', '38f', '378', '379')),
                          (UNIT / 'fn_8011E414.cpp', ('38e',))):
        for offset in offsets:
            edit(path, f'*((u8*)u + 0x{offset})', f'u->support{offset.upper()}')
    edit(update, '*(u16*)((u8*)u + 0x37a)', 'u->support37A')

    producer = UNIT / 'fn_8012C5D8.cpp'
    edit(producer, UNIT_HEADER, UNIT_HEADER + '\n#include "array_runtime.h"')
    edit(producer, 'extern void* fn_8028BE18(void*, void*, void*, u32, u32);\n', '')
    for elements in ('sizeof(Unit) * 0xfe', 'sizeof(Team) * 0xb'):
        edit(producer, elements + ' + 0x10', elements + ' + FE10_ARRAY_HEADER_SIZE')

    links = UNIT / 'fn_8012D280.cpp'
    edit(links, '''struct UnitExt {
    u8 pad0[0x2FC];
    void* p2FC;
};

''', '')
    edit(links, 'UnitExt* u', 'Unit* u')
    edit(links, 'u->p2FC', 'u->linkedPerson')
    resource = GAME / 'rF_8017F400/fn_801C6830.cpp'
    edit(resource, '__builtin_memcpy(lbl_803CA870.unit2->pad348 + (0x37C - 0x348), &result, sizeof(result));',
         'lbl_803CA870.unit2->resource37C = result;')

    position = UNIT / 'fn_8012CF28.cpp'
    edit(position, UNIT_HEADER, UNIT_HEADER + '\n' + SIDE_HEADER)
    for declaration in ('void fn_8010E27C(void*, Unit*);', 'void fn_8010E168(void*, Unit*);',
                        'void fn_8010DF10(void*, int);'):
        edit(position, 'extern ' + declaration + '\n', '')
    edit(position, 'tbl[v->team[8]]', 'tbl[fe10_unit_side_index(v->team)]')
    edit(position, '!(v->flags & 0x80000001C)', '!(v->flags108 & 8) && !(v->flags10C & 0x1C)')

    header = RANGE / 'range.h'
    edit(header, '#include "game/rB_8002E1C4/types.h"\n', '')
    edit(header, '''typedef struct MapUnit {
    u8 pad[0xec];
    void* xec;  /* 0x0ec job data */
    void* xf0;
    void* xf4;  /* 0x0f4 faction / army */
    struct MapUnit* xf8; /* 0x0f8 rescued / carried unit */
    u8 xfc;     /* 0x0fc */
    u8 padfd[0x102 - 0xfd];
    s8 x;       /* 0x102 */
    s8 y;       /* 0x103 */
    u8 pad104[0x108 - 0x104];
    u32 x108;
    u32 x10c;
    u16 x110;
    u8 pad112[2];
    s8 x114;    /* current HP */
    u8 pad115[0x12c - 0x115];
    u8 x12c[0x1bc - 0x12c]; /* skills */
    Item items[7];          /* 0x1bc */
    u8 pad2d4[0x37c - 0x2d4];
    u16 x37c;
} MapUnit;''', HEADER)
    edit(header, 'MapUnit* fn_8012CF28(s8 x, s8 y);', 'MapUnit* fn_8012CF28(int x, int y);')
    edit(header, 'int fn_8010E398(void* a, void* b);   /* same side? */',
         'int fn_8010E398(s8* a, s8* b);')
    edit(header, 'int fn_80111F5C(Item* s);', '_Bool fn_80111F5C(Inv* s);')
    edit(header, 't->xfc', 't->padFC')
    edit(header, 'self->u->xf4, t->xf4', '(s8*)self->u->team, (s8*)t->team')
    callbacks = RANGE / 'fn_8003B6D0.c'
    path_walk = RANGE / 'fn_8003B5C8.c'
    for path in (callbacks, path_walk):
        edit(path, LOCAL_CALLBACK_TYPES, '#include "game/rB_8002E1C4/range.h"')
    edit(callbacks, '(u8)fn_8010E398(self->u->xf4, t->xf4)', 'sameSide(self, t)')
    edit(callbacks, 't->x110 & 1', 't->status110 & 1')
    edit(callbacks, 'fn_800CFC50(lbl_803E7320, t->x, t->y, t->xfc, 0);', 'markT(t, 0);')

    filters = RANGE / 'fn_8003B8EC.c'
    for field, member in (('x12c', 'skills'), ('x10c', 'flags10C'), ('xfc', 'padFC'),
                          ('x37c', 'resource37C'), ('xec', 'person')):
        edit(filters, f't->{field}', f't->{member}')
    for path in (callbacks, filters):
        edit(path, 't->x114', 't->hp')
        edit(path, '&t->x110', 't->skills110')
    edit(filters, 'Item* s', 'Inv* s')
    edit(filters, 't->items[i]', 't->inv[i]')
    edit(filters, 's->data', 's->item')
    edit(filters, 'self->u->xf4 != t->xf4', 'self->u->team != t->team')
    edit(filters, 't->xf8->xfc', 'fe10_range_carried_unit(t)->padFC')
    edit(filters, 't->xf8)', 'fe10_range_carried_unit(t))')
    edit(filters, '(struct Unit*)t', 't')

    carried = RANGE / 'fn_8003C4F0.c'
    edit(carried, 'self->u->xf4 != t->xf4', 'self->u->team != t->team')
    edit(carried, 't->x10c', 't->flags10C')
    edit(carried, 'self->u->xf8->xfc', 'fe10_range_carried_unit(self->u)->padFC')
    edit(carried, 'self->u->xf8)', 'fe10_range_carried_unit(self->u))')

    edit(path_walk, 'fn_800CFC50(lbl_803E7320, u->x, u->y, u->xfc, 0);', 'markT(u, 0);')
