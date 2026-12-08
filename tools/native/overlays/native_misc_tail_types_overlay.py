"""Use the verified scalar, resource and archive call contracts."""

from native_call_overlay import Edit, GAME, automatic


def misc_tail_types_edits(edit: Edit) -> None:
    # Keep the PowerPC table identities in the four-byte GameData slots.
    bootstrap = automatic('80063BB8')
    edit(bootstrap, 'extern u8 lbl_8037F7E0[0x10];\nextern u8 lbl_8037F7F0[0x10];\n', '')
    edit(bootstrap, '''    M2C_FIELD(lbl_803CAB38, M2C_UNK **, 0xD8) = lbl_8037F7E0;
    M2C_FIELD(lbl_803CAB38, M2C_UNK **, 0xEC) = lbl_8037F7E0;
    M2C_FIELD(lbl_803CAB38, M2C_UNK **, 0x100) = lbl_8037F7F0;''', '''    const u32 valueTable = 0x8037F7E0u;
    const u32 settingsTable = 0x8037F7F0u;
    __builtin_memcpy(lbl_803CAB38 + 0xD8, &valueTable, sizeof(valueTable));
    __builtin_memcpy(lbl_803CAB38 + 0xEC, &valueTable, sizeof(valueTable));
    __builtin_memcpy(lbl_803CAB38 + 0x100, &settingsTable, sizeof(settingsTable));''')

    scene = GAME / 'rG_800A3D88'
    source = scene / 'fn_800A6978.c'
    edit(source, 'extern void fn_800E24F8(void *);',
         'extern void fn_800E24F8(const char *);\nextern void fn_801CDAE8(void);\n'
         'extern void *fn_800AF114(void);\nextern int fn_800AEE68(void *, const char *);')
    edit(source, '    obj = (void *)fn_800AF114();', '    obj = fn_800AF114();')

    source = scene / 'fn_800AFC3C.cpp'
    edit(source, '''#if TARGET_PC
FE10_PROTO void* fn_800E2408(p32arg);
#else
void* fn_800E2408(void*);
#endif''', 'void* fn_800E2408(const char*);')
    edit(source, 'fn_800E2408(a)', 'fn_800E2408(static_cast<const char*>(a))')
    source = automatic('800E2408')
    edit(source, 'FE10_PROTO void * fn_80076F54(char *);',
         'FE10_PROTO void *fn_80076F54(const char *);')
    edit(source, 's8 *arg0', 'const char *arg0')

    source = GAME / 'rR_80175E5C/fn_801762B4.cpp'
    edit(source, '''#if TARGET_PC
FE10_PROTO void fn_80020764(int, int, int, int, p32arg);
#else
void fn_80020764(int, int, int, int, int);
#endif''', 'struct GColor;\nvoid fn_80020764(s16, int, int, int, const GColor*);')
    edit(source, 'fn_80020764(x, y, w, h, e);',
         'fn_80020764(x, y, w, h, static_cast<const GColor*>(e));')

    source = GAME / 'rM_8014C9F8/fn_8014F288.cpp'
    edit(source, '''#if TARGET_PC
FE10_PROTO u8* fn_800D0864(p32arg);
#else
u8* fn_800D0864(int);
#endif''', 'const char* fn_800D0864(const char*);')
    edit(source, '    u8* s = fn_800D0864(key);', '''    const char* text = fn_800D0864(key);
    if (text == 0) text = "";
    // The parser advances its cursor and copies tokens into separate storage.
    u8* s = reinterpret_cast<u8*>(const_cast<char*>(text));''')

    map_mark_pool_edits(edit)
    isbin_header_edits(edit)


def map_mark_pool_edits(edit: Edit) -> None:
    directory = GAME / 'rE_800E5DE4'
    header = '#include "native_map_mark_pool.h"'
    types = '#include "game/rE_800E5DE4/types.h"'
    source = directory / 'fn_800F35AC.cpp'
    edit(source, types, '#include "game/rH_80112B48/unit.h"\n' + header)
    edit(source, '''struct Nd { u32 a, b, c, d; };
struct Pl { Nd* pool; Nd** st; Nd** top; Nd* xc; Nd* x10; int x14; int n; };
struct UD { u8 pad8[8]; u8 x8; };
struct Un {
    u16 x0;
    u16 x2;
    u8 pad4[0x1c - 4];
    f32 x1c, x20, x24;
    u8 pad28[0xc4 - 0x28];
    u16 xc4;
    u8 xc6;
    u8 padc7[0xd8 - 0xc7];
    s8 xd8, xd9;
    s16 xda;
    u32 xdc, xe0;
    u8 pade4[0xec - 0xe4];
    void* xec;
    u8 padf0[4];
    UD* xf4;
    u8 padf8[0x3f0 - 0xf8];
};''', '''// Only fields in the fixed scalar prefix are addressed by their original offsets.
template <typename T> static void markUnitValue(Unit* unit, unsigned offset, T value) {
    __builtin_memcpy(reinterpret_cast<u8*>(unit) + offset, &value, sizeof(value));
}''')
    edit(source, 'extern Pl* lbl_804CB748;', 'extern ObjPair* lbl_804CB748;')
    edit(source, 'extern Un* lbl_804CB810;\n', '')
    edit(source, '''#if TARGET_PC
FE10_PROTO p32ret fn_8001D3B4(const char*);
#else
u32 fn_8001D3B4(const char*);
#endif''', 'void* fn_8001D3B4(const char*);')
    edit(source, '''#if TARGET_PC
FE10_PROTO p32ret fn_80079940(int, int);
#else
u32 fn_80079940(int, int);
#endif''', 'void* fn_80079940(int, int);')
    start = 'static inline Un* UAt(u8 id) { return id ? &lbl_804CB810[id - 1] : 0; }'
    edit(source, start, 'void fn_80078E24(void*);')
    edit(source, '''    /*P*/
    int i;
    int z;
    int z2;
    int o1;
    int o2;
    Pl* p;
    int j;
    Un* u;
/*E*/
    u8 mask[0x10];
    lbl_804CB730 = fn_8001D3B4(lbl_80367BA4);
    p = (Pl*)fn_80078CCC(0x1c, lbl_804CA4BC, 0);
    if (p) {
        p->pool = 0;
        p->st = 0;
        p->top = 0;
        p->x14 = 0;
        p->xc = 0;
        p->x10 = 0;
    }
    lbl_804CB748 = p;
    p->n = 0x40;
    p->pool = (Nd*)fn_80078CCC(0x400, lbl_804CA4B8, 0);
    p->st = (Nd**)fn_80078CCC(0x104, lbl_804CA4B4, 0);
    DCFlushRange(p->pool, 0x400);
    DCFlushRange(p->st, 0x104);
    z2 = 0;
    p->x14 = z2;
    i = 0;
    o1 = 0;
    o2 = 0;
    for (; i < p->n; i++) {
        Nd* q = (Nd*)((u8*)p->pool + o1);
        q->a = z2;
        q->b = z2;
        *(Nd**)((u8*)p->st + o2) = (Nd*)((u8*)p->pool + o1);
        o1 += 0x10; o2 += 4;
    }
    z = 0;
    p->top = p->st;
    p->st[p->n] = 0;
    p->xc = 0;
    p->x10 = 0;''', '''    const unsigned count = 0x40;
    ObjPair* pool = static_cast<ObjPair*>(fn_80078CCC(sizeof(ObjPair), lbl_804CA4BC, 0));
    if (!pool) return;
    PoolNode* nodes = static_cast<PoolNode*>(fn_80078CCC(count * sizeof(PoolNode), lbl_804CA4B8, 0));
    PoolNode** freeNodes = static_cast<PoolNode**>(fn_80078CCC((count + 1) * sizeof(PoolNode*), lbl_804CA4B4, 0));
    if (!nodes || !freeNodes) {
        if (freeNodes) fn_80078E24(freeNodes);
        if (nodes) fn_80078E24(nodes);
        fn_80078E24(pool);
        return;
    }
    for (unsigned i = 0; i < count; ++i) {
        nodes[i].a = 0;
        nodes[i].b = 0;
        freeNodes[i] = &nodes[i];
    }
    freeNodes[count] = 0;
    DCFlushRange(nodes, count * sizeof(PoolNode));
    DCFlushRange(freeNodes, (count + 1) * sizeof(PoolNode*));
    pool->a = nodes;
    pool->b = freeNodes;
    pool->cur = freeNodes;
    pool->head = 0;
    pool->tail = 0;
    pool->used = 0;
    pool->count = count;
    lbl_804CB748 = pool;
    lbl_804CB730 = fn_8001D3B4(lbl_80367BA4);''')
    edit(source, '''    fn_8010E41C(mask, 5);
    for (j = 1; j < 0xff; j++) {
        u = UAt(j);
        if (u->xec && mask[u->xf4->x8]) {
            u->xc4 = z;
            u->xc6 = 0x64;
            u->x2 = z;
            u->xda = -1;
            u->xd9 = -1;
            u->xd8 = -1;
            u->x1c = 0.0f;
            u->x20 = 0.0f;
            u->x24 = 0.0f;
            u->xe0 = z;
            u->x0 = z;
            u->x0 |= 0x3c0;
            u->xdc = z;
        }
    }''', '''    u8 mask[0x10];
    fn_8010E41C(mask, 5);
    for (int id = 1; id < 0xff; ++id) {
        Unit* unit = UnitGet(id);
        if (!unit->person || !unit->team || unit->team[8] >= sizeof(mask) || !mask[unit->team[8]]) {
            continue;
        }
        markUnitValue<u16>(unit, 0xC4, 0);
        markUnitValue<u8>(unit, 0xC6, 100);
        markUnitValue<u16>(unit, 2, 0);
        markUnitValue<s16>(unit, 0xDA, -1);
        markUnitValue<s8>(unit, 0xD9, -1);
        markUnitValue<s8>(unit, 0xD8, -1);
        markUnitValue<f32>(unit, 0x1C, 0.0f);
        markUnitValue<f32>(unit, 0x20, 0.0f);
        markUnitValue<f32>(unit, 0x24, 0.0f);
        markUnitValue<u32>(unit, 0xE0, 0);
        markUnitValue<u16>(unit, 0, 0x3C0);
        markUnitValue<u32>(unit, 0xDC, 0);
    }''')

    source = directory / 'fn_800F3360.c'
    edit(source, '''typedef struct PoolNode {
    struct PoolNode* a; /* 0x00 next */
    struct PoolNode* b; /* 0x04 prev */
    u8 timer;           /* 0x08 */
    u8 pad9;
    s16 id;             /* 0x0A */
    s16 x;              /* 0x0C */
    s16 y;              /* 0x0E */
} PoolNode;

/* Fixed-size node pool: node array, free list, cursor. */
typedef struct ObjPair {
    PoolNode* a;      /* 0x00 nodes */
    PoolNode** b;     /* 0x04 free list */
    PoolNode** cur;   /* 0x08 */
    PoolNode* head;   /* 0x0C */
    PoolNode* tail;   /* 0x10 */
    s32 used;         /* 0x14 */
    s32 count;        /* 0x18 */
} ObjPair;''', header)
    source = directory / 'fn_800FB398.cpp'
    edit(source, '''struct Mark {
    Mark* next;  /* 0x0 */
    Mark* prev;  /* 0x4 */
    u8 age;      /* 0x8 */
    u8 pad9;
    s16 angle;   /* 0xA */
    s16 x;       /* 0xC */
    s16 y;       /* 0xE */
};
struct MarkList { void* pool; void* st; void* top; Mark* head; Mark* tail; int count; int n; };''',
         header + '\ntypedef PoolNode Mark;\ntypedef ObjPair MarkList;')
    edit(source, 'lbl_804CB748->count', 'lbl_804CB748->used')
    edit(source, '->next', '->a')
    edit(source, '->age', '->timer')
    edit(source, '->angle', '->id')


def isbin_header_edits(edit: Edit) -> None:
    source = GAME / 'rO_80065D64/fn_80075AC0.cpp'
    edit(source, 'static inline Hdr* GetHdr(Hdr* h) {', '''static void fe10_isbin_meta_to_native(Hdr* header) {
    header->size = fe10_ld32(&header->size);
    header->nKey = fe10_ld32(&header->nKey);
    header->nSym = fe10_ld32(&header->nSym);
    header->nC = fe10_ld32(&header->nC);

    u32* keys = Keys(header);
    for (u32 i = 0; i < header->nKey; ++i) {
        keys[i] = fe10_ld32(&keys[i]);
    }

    Sym* symbols = reinterpret_cast<Sym*>(keys + header->nKey);
    for (u32 i = 0; i < header->nSym; ++i) {
        symbols[i].key = fe10_ld32(&symbols[i].key);
        symbols[i].off = fe10_ld32(&symbols[i].off);
    }
}

static inline Hdr* GetHdr(Hdr* h) {''')
