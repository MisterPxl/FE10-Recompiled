"""Adapt native pointer arithmetic and gameplay forwarding interfaces."""

from native_call_overlay import Edit, GAME, automatic


def remaining_core_edits(edit: Edit) -> None:
    unit_animation_edits(edit)
    glyph_tree_edits(edit)
    save_process_edits(edit)
    font = GAME / 'rJ_800799AC/fn_80077360.cpp'
    edit(font, '(Glyph*)((u32)f->hdr + h->glyphs)', '(Glyph*)((u8*)f->hdr + h->glyphs)')
    edit(font, '(void*)(g->cell * d->cellSize + ((u32)d + d->pixels))',
         '(u8*)d + d->pixels + g->cell * d->cellSize')
    # The font files are big-endian tables read in place on the console: convert them once as they load.
    edit(font, 'static inline void fontLoad(Font* f, FontHdr* h) {\n    Glyph* g;\n    f->hdr = h;',
         'void fe10_font_to_native(void*);\nstatic inline void fontLoad(Font* f, FontHdr* h) {\n    Glyph* g;\n'
         '    fe10_font_to_native(h);\n    f->hdr = h;')

    block = GAME / 'rJ_800799AC/fn_800799AC.cpp'
    edit(block, '(int)b->end - (int)b->p', '(int)((const u8*)b->end - (const u8*)b->p)')

    item = GAME / 'rH_80112B48/fn_801241F4.cpp'
    edit(item, 'i = (int)E5(u, base, i)->item;\n        if ((u8*)i ==',
         'const void* item = E5(u, base, i)->item;\n        if (item ==')

    paint = GAME / 'rK_800CF8BC/fn_800CE04C.cpp'
    edit(paint, 'p->hasTlut = (int)z;', 'p->hasTlut = 0;')
    options = GAME / 'rK_800CF8BC/fn_800D7D74.cpp'
    edit(options, 'switch ((int)fn_80083B84(lbl_80384030)) {\n    case 0:',
         'if (fn_80083B84(lbl_80384030) == 0) {')

    battle = GAME / 'rF_8017F400/fn_80185D0C.cpp'
    edit(battle, 'm->x15ec = (int)Ctor(u3) * 0;', 'Ctor(u3);\n        m->x15ec = 0;')

    status = GAME / 'rF_8017F400/fn_801C6830.cpp'
    edit(status, '(s16)(int)((char*)fn_801C8858(it) + a)', '(s16)(fn_801C8858(it) + a)')
    edit(status, 'fn_801C89B4(void*, void*, ptr32<const void>);',
         'fn_801C89B4(void*, void*, void (*)(void*));')
    edit(status, 'fn_801C8ED0(void);', 'fn_801C8ED0(void*);')
    edit(status, 'p, (void*)fn_801C8ED0);', 'p, fn_801C8ED0);')

    roster = GAME / 'rF_8017F400/fn_801B7644.cpp'
    # These cells receive the text palette index via the old virtual-call signature.
    edit(roster, 'fn_801B5EB4(2, (int)e,', 'fn_801B5EB4(2, (u8)FE10_PTRINT(e),')

    profile = GAME / 'rF_8017F400/fn_801A7150.cpp'
    edit(profile, 'struct Page {', '#include "actor_fields.h"\n\nstruct Page {')
    edit(profile, 'u32* x334;', 'GActor* x334;')
    edit(profile, 'u32* fn_80006E1C(void);', 'GActor* fn_80006E1C(void);')
    edit(profile, 'lbl_804CB964->x334[1] = (u32)(lbl_804CB964->cur->x14 + 0x28);\n'
         '        lbl_804CB964->x334[0] |= 0xE001A000;',
         'fe10_native_configure_actor(lbl_804CB964->x334, lbl_804CB964->cur->x14 + 0x28, 0, 0xE001A000);')

    resource = GAME / 'rO_80065D64/fn_80075AC0_m10.cpp'
    edit(resource, 'u32 q = (u32)h + (h->size & ~3);', 'u8* q = (u8*)h + (h->size & ~3u);')
    cursor = GAME / 'rP_80105B04/fn_8010B094.cpp'
    edit(cursor, '(u8*)(((u32)*s + 3) & ~3)', '(u8*)((FE10_PTRINT(*s) + 3) & ~p32arg(3))')
    name = automatic('8010E9A4')
    # fn_8010B180 indexes 12-byte records directly from the relocated ISBIN resource.
    edit(name, '''#if TARGET_PC
FE10_PROTO char * fn_800D0864(char *);
#else
M2C_UNK fn_800D0864();
#endif

void
#if TARGET_PC
*
#endif
fn_8010E9A4(s8 *arg0) {
#if TARGET_PC
    return fn_800D0864(M2C_FIELD(arg0, s32 *, 8));
#else
    fn_800D0864(M2C_FIELD(arg0, s32 *, 8));
#endif
}''', '''FE10_PROTO const char *fn_800D0864(const char *);

const char *fn_8010E9A4(const void *record) {
    const u8 *bytes = record;
    return fn_800D0864(fe10_p32(fe10_ld32(bytes + 8)));
}''')
    names = GAME / 'rH_80112B48/fn_80126AA4.cpp'
    edit(names, 'extern char* fn_8010E9A4(void*);', 'extern const char* fn_8010E9A4(const void*);')
    edit(names, 'char* fn_80127B28(Unit* u)', 'const char* fn_80127B28(Unit* u)')

    move = automatic('80172C10')
    edit(move, 's32 t;', 'void *t;')
    edit(automatic('80175414'), 'fn_80175414(s32 arg0)', 'fn_80175414(u8 *arg0)')
    edit(automatic('80175414'), 'fn_80006A2C(arg0 + 0x30);', 'fn_80006A2C((void **)(arg0 + 0x30));')
    edit(automatic('80101E30'), 'fn_80101E30(int a)', 'fn_80101E30(void *a)')
    edit(automatic('801F3CE8'), 'fn_801F3CE8(s32 arg0,', 'fn_801F3CE8(void *arg0,')
    edit(automatic('8016F9C0'), 'fn_8016F9C0(s32 arg0,', 'fn_8016F9C0(void *arg0,')

    weapon = automatic('8010B678')
    edit(weapon, 'fn_8010B678(s32 arg0)', 'fn_8010B678(void *arg0)')
    edit(GAME / 'rH_80112B48/fn_8011E120.cpp', 'fn_8010B678(ptr32<const void>);',
         'fn_8010B678(void*);')

    for symbol in ('801659F4', '80165A64', '80165AD4'):
        edit(automatic(symbol), 's32 arg1, s32 arg2,', 's32 arg1, void *arg2,')
    for symbol in ('8016CDEC', '80174C2C', '8016F488', '80171E5C'):
        edit(GAME / f'rQ_80163178/fn_{symbol}.cpp', 'fn_801659F4(int, int, int, int, int);',
             'fn_801659F4(int, int, void*, int, int);')
    edit(GAME / 'rQ_80163178/fn_80171E5C.cpp', 'fn_80165A64(int, int, int, int, int);',
         'fn_80165A64(int, int, void*, int, int);')
    edit(GAME / 'rQ_80163178/fn_8016F488.cpp', 'fn_80165AD4(int, int, int, u8*, int, int);',
         'fn_80165AD4(int, int, void*, u8*, int, int);')


def unit_animation_edits(edit: Edit) -> None:
    directory = GAME / 'rE_800E5DE4'
    header = '#include "unit_animation_proc.h"'
    slots = '''typedef union PSlot {
    s32 i;
    u32 u;
    f32 f;
    u16 h;
    GXColor c;
    void* p;
    MapUnit* m;
} PSlot;

typedef struct UProc {
    u8 pad0[0x30];
    MapUnit* unit; /* 0x30 */
    PSlot s34;     /* 0x34 */
    PSlot s38;     /* 0x38 */
    PSlot s3C;     /* 0x3C */
    PSlot s40;     /* 0x40 */
    PSlot s44;     /* 0x44 */
    PSlot s48;     /* 0x48 */
    PSlot s4C;     /* 0x4C */
    PSlot s50;     /* 0x50 */
} UProc;'''
    for symbol in ('801006F0', '801010F0', '80101568'):
        edit(directory / f'fn_{symbol}.c', slots, header)

    callback = '''typedef struct R0C70 {
    u8 pad[0x30];
    MapUnit* u;   /* 0x30 */
    MapUnit* q;   /* 0x34 */
    s32 x0, y0;   /* 0x38 */
    s32 x1, y1;   /* 0x40 */
    u8 b48;
    u8 pad49[3];
    void (*cb)(void*); /* 0x4C */
    void* arg;    /* 0x50 */
    u8 pad54;
    u8 b55;
} R0C70;'''
    for symbol in ('80100C70', '80101E38'):
        edit(directory / f'fn_{symbol}.cpp', callback, header)

    effects = {
        '80100978': ('UProc', (
            ('(s32) M2C_FIELD(arg0, u8 *, 0x48)', '*(u8*)&arg0->s48'),
            ('M2C_FIELD(arg0, s32 *, 0x30)', 'arg0->unit'),
            ('M2C_FIELD(arg0, s32 *, 0x40)', 'arg0->s40.i'),
            ('M2C_FIELD(arg0, s32 *, 0x44)', 'arg0->s44.i'),
        )),
        '80100C20': ('R0C70', (
            ('s32 temp_r31;', 'MapUnit *temp_r31;'),
            ('M2C_FIELD(arg0, s32 *, 0x30)', 'arg0->u'),
        )),
        '80100EF8': ('R0C70', (
            ('M2C_FIELD(arg0, s32 *, 0x30)', 'arg0->u'),
            ('M2C_FIELD(arg0, s8 *, 0x54)', 'arg0->b54'),
        )),
        '80100F40': ('R0C70', (
            ('M2C_UNK (*temp_r12)(s32);', 'void (*temp_r12)(void *);'),
            ('(s32) M2C_FIELD(arg0, u8 *, 0x54)', 'arg0->b54'),
            ('(s32) M2C_FIELD(arg0, u8 *, 0x55)', 'arg0->b55'),
            ('M2C_FIELD(arg0, s32 *, 0x30)', 'arg0->u'),
            ('M2C_FIELD(arg0, M2C_UNK (**)(s32), 0x4C)', 'arg0->cb'),
            ('M2C_FIELD(arg0, s32 *, 0x50)', 'arg0->arg'),
        )),
    }
    for symbol in ('801010A0', '8010139C', '801016A8'):
        effects[symbol] = ('UProc', (
            ('s32 temp_r31;', 'MapUnit *temp_r31;'),
            ('M2C_FIELD(arg0, s32 *, 0x34)', 'arg0->s34.m'),
        ))
    for symbol in ('80101228', '8010151C', '8010187C'):
        effects[symbol] = ('UProc', (('M2C_FIELD(arg0, s32 *, 0x34)', 'arg0->s34.m'),))
    for symbol, (proc, replacements) in effects.items():
        path = automatic(symbol)
        edit(path, '#include "game/auto/m2c_prelude.h"', header)
        edit(path, f'fn_{symbol}(s8 *arg0)', f'fn_{symbol}({proc} *arg0)')
        for old, new in replacements:
            edit(path, old, new)

    for symbol in ('80102618', '80102620', '80104908'):
        # These processes share only the leading map unit pointer.
        edit(automatic(symbol), 'M2C_FIELD(arg0, s32 *, 0x30)',
             'M2C_FIELD(arg0, void **, 0x30)')


def save_process_edits(edit: Edit) -> None:
    directory = GAME / 'rP_80105B04'
    header = '#include "save_process.h"'
    for symbol in ('80105B04', '80105EB0', '80106190'):
        edit(directory / f'fn_{symbol}.cpp',
             'struct NProc { u8 pad[0x54]; void* buf; u8 pad58[8]; void* cb; };', header)
    consume = automatic('801060A4')
    edit(consume, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n' + header)
    edit(consume, 'fn_801060A4(s8 *arg0)', 'fn_801060A4(NProc *arg0)')
    edit(consume, 'M2C_FIELD(arg0, s32 *, 0x54)', 'arg0->buf')


def glyph_tree_edits(edit: Edit) -> None:
    directory = GAME / 'rJ_800799AC'
    header = '#include "glyph_tree.h"'
    node = '''struct Node {
    Node* left;   /* 0x00 */
    Node* right;  /* 0x04 */
    u32 parent;   /* 0x08 parent pointer, colour in bit 0 */
    u16 key;      /* 0x0C */
};'''
    insert = directory / 'fn_8008B60C.cpp'
    edit(insert, node + '\nstruct Tree {\n    u32 size;\n    Node* root;\n    Node* first;\n};', header)
    edit(insert, 'fn_80079150(0x10)', 'fn_80079150(sizeof(Node))')
    edit(insert, 'NodeGuard g(&t->root, n);', 'NodeGuard g(&t->sentinel.left, n);')
    edit(insert, 'new (&n->parent) u32((u32)at);', 'n->parentAndColor = (__UINTPTR_TYPE__)at;')
    edit(insert, 'fn_8008B9B8(n, t->root);', 'fn_8008B9B8(n, t->sentinel.left);')

    balance = directory / 'fn_8008B9B8.cpp'
    edit(balance, '''struct Node {
    Node* left;
    Node* right;
    u32 pc;       /* parent pointer | colour */
    u16 key;
    Node* parent() const { return (Node*)(pc & ~1); }
    void setParent(Node* p) { pc = (u32)p | (pc & 1); }
    BOOL isRed() const { return (pc & 1) == 1; }
    void setRed() { pc |= 1; }
    void setBlack() { pc &= ~1; }
};''', header)

    release = directory / 'fn_8008B730.cpp'
    edit(release, '''struct Node {
    Node* left;
    Node* right;
    u32 parent;
    u16 key;
};
struct Tree;''', header)

    cache = directory / 'fn_8008A868.cpp'
    edit(cache, node, header)
    edit(cache, 'while (n != (p = (Node*)(n->parent & ~1))->left)', 'while (n != (p = n->parent())->left)')
    edit(cache, '''struct Tree {
    int size;
    Node* root;
    Node* first;
    It endi() { return It((Node*)&root); }
    Tree() { size = 0; root = 0; first = (Node*)&root; }
    ~Tree() { if (root) del3(this, root); }''',
         '''struct GlyphTree : Tree {
    It endi() { return It(&sentinel); }
    GlyphTree() : Tree() { first = &sentinel; }
    ~GlyphTree() { if (sentinel.left) del3(this, sentinel.left); }''')
    edit(cache, '    Tree tree;', '    GlyphTree tree;')
    edit(cache, '        Node* n = tree.first;', '        It it(tree.first);')
    edit(cache, '        for (; n != e.n; ((It*)&n)->incr(), g++) {',
         '        for (; it != e; ++it, ++g) {\n            Node* n = it.n;')
    edit(cache, 'void fn_8008B60C(Tree*', 'Node* fn_8008B60C(Tree*')

    search = automatic('8008BD3C')
    edit(search, '''s8 *fn_8008BD3C(s8 *arg0, u16 *arg1, s8 **arg2, s8 *arg3, s8 *arg4) {
    s8 *var_r10;
    s8 *var_r11;

    *arg2 = NULL;
    var_r10 = arg0 + 4;
    var_r11 = M2C_FIELD(arg0, s8 **, 4);
    *arg3 = 1;
    *arg4 = 1;
    goto loop_4;
block_1:
    var_r10 = var_r11;
    if ((u16) *arg1 >= (u16) M2C_FIELD(var_r11, u16 *, 0xC)) {
        goto block_3;
    }
    var_r11 = M2C_FIELD(var_r11, s8 **, 0);
    *arg3 = 1;
    goto loop_4;
block_3:
    *arg2 = var_r11;
    var_r11 = M2C_FIELD(var_r11, s8 **, 4);
    *arg3 = 0;
    *arg4 = 0;
loop_4:
    if (var_r11 != NULL) {
        goto block_1;
    }
    return var_r10;
}''', header + '''

Node *fn_8008BD3C(Tree *tree, const u16 *key, Node **lower, u8 *left, u8 *first) {
    Node *parent = &tree->sentinel;
    Node *node = parent->left;
    *lower = NULL;
    *left = 1;
    *first = 1;
    while (node != NULL) {
        parent = node;
        if (*key < node->key) {
            node = node->left;
            *left = 1;
        } else {
            *lower = node;
            node = node->right;
            *left = 0;
            *first = 0;
        }
    }
    return parent;
}''')
