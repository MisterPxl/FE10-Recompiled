"""Use the native unit, battle item and inventory slot at the remaining calls."""

from native_call_overlay import Edit, GAME, automatic


BATTLE = GAME / 'rG_800A3D88'
UI = GAME / 'rI_801DD7D4'


def final_call_edits(edit: Edit) -> None:
    path = automatic('800B5344')
    edit(path, '#include "game/auto/m2c_prelude.h"',
         '#include "game/rB_8002E1C4/types.h"\n#include "battle_animation.h"')
    edit(path, 'arg1 != NULL', 'arg1 != 0')
    edit(path, 's8 *arg0, s8 *arg1', 'BattleAnimationCharacter *arg0, BUnit *arg1')
    for old, new in (('arg1 + 0x12C', 'arg1->x12c'), ('arg1 + 0x110', '&arg1->x110'),
                     ('M2C_FIELD(arg1, u8 *, 0xFE)', 'arg1->padfc[2]'),
                     ('M2C_FIELD(arg0, s32 *, 0x50)', 'arg0->flags')):
        edit(path, old, new)

    header = '#include "native_item_slot_storage.h"'
    path = BATTLE / 'fn_800AB41C.cpp'
    edit(path, '#include "game/rG_800A3D88/chr.h"', '#include "game/rG_800A3D88/chr.h"\n' + header)
    edit(path, 'FE10_PROTO char ** fn_801CE474(UP*);', 'const NativeItemSlot* fn_801CE474(UP*);')
    edit(path, 'FE10_PROTO void fn_800B4574(Ch*, p32arg, int);',
         'void fn_800B4574(Ch*, const NativeItemSlot*, int);')
    edit(path, 'FE10_PROTO p32ret fn_800A8008(const char*);', 'struct Entry24* fn_800A8008(const char*);')
    edit(path, 'FE10_PROTO int fn_800A67EC(p32arg);', 'u32 fn_800A67EC(u8*);')
    edit(path, 'int h = fn_800A8008(STR(0x2A));', 'Entry24* h = fn_800A8008(STR(0x2A));')
    edit(path, 'fn_800A67EC(h)', 'fn_800A67EC(reinterpret_cast<u8*>(h))')

    path = automatic('801CE474')
    edit(path, '#include "game/auto/m2c_prelude.h"', '#include "game/rB_8002E1C4/types.h"\n' + header)
    edit(path, 'FE10_PROTO void * fn_80030CF4(void *);', 'FE10_PROTO const NativeItemSlot *fn_80030CF4(BUnit *);')
    edit(path, 's8 **fn_801CE474(s8 **arg0)', 'const NativeItemSlot *fn_801CE474(BUnit **arg0)')
    for old, new in (
        ('s8 *var_r31;', 'BUnit *var_r31;'), ('s8 **temp_r30;', 'const NativeItemSlot *temp_r30;'),
        ('s8 **temp_r3;', 'const NativeItemSlot *temp_r3;'), ('s8 *temp_r0;', 'BUnit *temp_r0;'),
        ('s8 *temp_r4;', 'BUnit *temp_r4;'), ('M2C_FIELD(temp_r4, s8 **, 0x3F0)', 'temp_r4->unit'),
        ('var_r31 + 0x12C', 'var_r31->x12c'), ('temp_r3_2 = *temp_r30;', 'temp_r3_2 = temp_r30->item;'),
        ('M2C_FIELD(temp_r3_2, u8 *, 0x12)', '((u8 *)temp_r3_2)[0x12]'),
    ):
        edit(path, old, new)
    edit(path, 'NULL', '0')

    path = BATTLE / 'fn_800B056C.cpp'
    edit(path, '#include "game/rG_800A3D88/chr.h"', '#include "game/rG_800A3D88/chr.h"\n' + header)
    edit(path, 'struct ChrE {\n', '#if !TARGET_PC\nstruct ChrE {\n')
    edit(path, 'int fn_800C09E0(Eff*, int);',
         '#else\nstruct ChrE { FE10_BATTLE_CHARACTER_FIELDS(Mdl, Eff, void, void, ChrE, void, Vec); };\n'
         '#endif\nint fn_800C09E0(Eff*, int);')
    edit(path, 'FE10_PROTO void* fn_800A6F34(p32arg, int);', 'void* fn_800A6F34(void*, int);')
    edit(path, 'FE10_PROTO ptr32<void> fn_800A7324(p32arg, int, int);', 'void* fn_800A7324(void*, int, int);')
    edit(path, 'FE10_PROTO p32ret fn_800A80F8(p32arg);', 'struct Entry24* fn_800A80F8(const void*);')
    edit(path, 'FE10_PROTO int fn_800A67EC(p32arg);', 'u32 fn_800A67EC(u8*);')
    edit(path, '#define ADV(q) (q = (ChrE*)((u8*)q + 4))', '#define ADV(q) (q = (ChrE*)((u8*)q + sizeof(void*)))')
    edit(path, 'void fn_800C1218(Eff*, int*);', 'void fn_800C1218(Eff*, const NativeItemSlot*);')
    edit(path, 'void fn_800B4574(ChrE* c, int* p, int a)', 'void fn_800B4574(ChrE* c, const NativeItemSlot* p, int a)')
    edit(path, 'if (p == NULL || *p == 0) return;\n    int r = fn_800A80F8(*p);',
         'if (p == NULL || p->item == NULL) return;\n'
         '    Entry24* r = fn_800A80F8(p->item);')
    edit(path, 'fn_800A67EC(r)', 'fn_800A67EC(reinterpret_cast<u8*>(r))')
    path = BATTLE / 'fn_800A7528.cpp'
    edit(path, 'struct Entry24 {\n    const char* name;\n    const char* name2;',
         'struct Entry24 {\n    u8 name[4];\n    u8 name2[4];')
    for data, loop in (('Entry24* e = (Entry24*)Data(lbl_804CB674);', 'for (int i = 0; i < n; i++, e++) {'),
                       ('TBL_DATA(e, Entry24, lbl_804CB674);', 'for (i = 0; i < n; i++, e++) {')):
        entrance = f'{data}\n    {loop}\n'
        edit(path, entrance + '        if (fn_80291188(name, e->name) == 0)',
             entrance + '        const char* effect = fe10_resource_name(e->name);\n'
             '        if (effect && fn_80291188(name, effect) == 0)')
    edit(path, 'Entry24* fn_800A80F8(u8** p) {\n    const char* s = (const char*)(*p + 4);',
         'Entry24* fn_800A80F8(const void* item) {\n'
         '    if (!item || !lbl_804CB674) return NULL;\n'
         '    const char* name = fe10_resource_name(item);\n'
         '    if (!name) return NULL;\n'
         '    const char* s = name + 4;')
    edit(path, 'if (fn_80291188(e->name2, s) == 0)',
         'const char* target = fe10_resource_name(e->name2);\n'
         '        if (target && fn_80291188(target, s) == 0)')
    path = BATTLE / 'fn_800BA1C0.cpp'
    edit(path, 'void fn_80108618(void*, void*);',
         'struct GActor;\nstruct NativeItemSlot;\nvoid fn_80108618(GActor*, const NativeItemSlot*);')
    edit(path, 'void fn_800C1218(Eff* e, void* p)', 'void fn_800C1218(Eff* e, const NativeItemSlot* p)')
    edit(path, 'fn_80108618(e->m34, p);', 'fn_80108618(reinterpret_cast<GActor*>(e->m34), p);')

    inventory_edits(edit)


def inventory_edits(edit: Edit) -> None:
    inventory = '#include "native_inventory_list.h"'
    path = UI / 'fn_8021D0BC.cpp'
    edit(path, '#pragma auto_inline off', inventory + '\n#pragma auto_inline off')
    edit(path, 'fn_80111C24((u8*)o + 0x70, -1);',
         'fn_80111C24(&reinterpret_cast<NativeInventoryList*>(o)->slot, -1);')

    path = UI / 'fn_8021773C.cpp'
    edit(path, '#pragma auto_inline off', inventory + '\n#pragma auto_inline off')
    edit(path, 'FE10_PROTO void * fn_8010B228(p32arg);', 'void* fn_8010B228(const char*);')
    edit(path, 'FE10_PROTO void fn_80110BB4(void*, p32arg);', 's32 fn_80110BB4(NativeItemSlot*, s8*);')
    edit(path, 'struct WK { WF w; void* a40; };', 'typedef NativeInventoryItemWidget WK;')
    edit(path, 'newK(LV* p,', 'newK(s16 depth,')
    edit(path, 's16 a = p->a26;', 's16 a = depth;')
    edit(path, 'o->a40 = 0;', 'o->slot = 0;')
    edit(path, '(WK*)fn_80079150(0x44)', '(WK*)fn_80079150(sizeof(WK))')
    edit(path, 'newK(&o->v,', 'newK(o->v.a26,')
    edit(path, 'k->a40 = 0;', 'k->slot = 0;')
    edit(path, '''void fn_8021773C(LV* o) {
    Slot* s;
    setI(o, 4, 3, W(o) - 4, H(o) - 3);
    o->tx = 0x12;
    o->ty = 9;
    o->a54 = 0x1c;
    s = (Slot*)((u8*)o->a6c + o->a98 * 0x78);
    {
        int n = ((LVV*)o)->v34();
        int j;
        int k = 0;
        for (j = 0; j < 10; j++, s++) {
            if (s->a8 != 0) {
                if ((s16)k++ == n) break;
            }
        }
    }
    fn_80110BB4(o->a70, fn_8010B228(s->a8));
    ((LVV*)o)->v50(o->a70);
    rm((LVV*)o, o->a9c);
    {
        WK* k = newK(o, 0x5d, -0x1c, 0x161, 4, 0x104, 0x20);
        o->a9c = k;
        k->a40 = o->a70;
        fn_801E2F40(o, o->a9c);
    }
}''', '''void fn_8021773C(NativeInventoryList* o) {
    WF& widget = o->base.w;
    LVV* view = reinterpret_cast<LVV*>(o);
    widget.ix0 = 4;
    widget.iy0 = 3;
    widget.ix1 = widget.x1 - widget.x0 - 4;
    widget.iy1 = widget.y1 - widget.y0 - 3;
    widget.tx = 0x12;
    widget.ty = 9;
    o->base.x54 = 0x1c;
    const char* name = fe10_inventory_item_name(o->base.x6c, o->page, view->v34());
    s8* item = name ? static_cast<s8*>(fn_8010B228(name)) : 0;
    if (item) {
        fn_80110BB4(&o->slot, item);
        view->v50(&o->slot);
    }
    rm(view, o->title);
    o->title = newK(widget.a26, 0x5d, -0x1c, 0x161, 4, 0x104, 0x20);
    if (o->title) {
        o->title->slot = &o->slot;
        fn_801E2F40(o, o->title);
    }
}''')
    edit(path, '(WF*)fn_80079150(0x40)', '(WF*)fn_80079150(sizeof(WF))')

    path = UI / 'fn_8022EF60.cpp'
    edit(path, '#include "game/rI_801DD7D4/types.h"', inventory)
    edit(path, 'FE10_PROTO ptr32<void> fn_802172F8(void*);', 'int fn_802172F8(void*);')
    edit(path, 'struct WA { void* vt; int rc; s16 x8; u8 p[0x1e]; s16 x28; u8 p2[0x46]; u8 x70[0x28]; void* x98; int x9c; };',
         'typedef NativeInventoryList WA;')
    edit(path, 'fn_80079150(0xa0)', 'fn_80079150(sizeof(WA))')
    edit(path, '        a = fn_802172F8(a);', '        w->page = fn_802172F8(a);')
    edit(path, 'w->vt = lbl_8038F9A0;', 'w->base.w.vt = lbl_8038F9A0;')
    edit(path, 'fn_80111B34(w->x70);\n        w->x98 = a;\n        w->x9c = 0;',
         'fn_80111B34(&w->slot);\n        w->title = 0;')
    edit(path, '    if (w) w->rc++;\n    o->x6c->x8 = 1;\n    o->x6c->x28 = 8;',
         '    if (!w) return;\n    w->base.w.rc++;\n    w->base.w.id = 1;\n    w->base.w.a28 = 8;')

    path = UI / 'fn_802135E0.cpp'
    edit(path, 'struct Slot { u32 a, b; void* p; };', inventory + '\nstruct Slot { u32 a, b; void* p; };')
    edit(path, 'void* fn_8010B228(void*);', 'void* fn_8010B228(const char*);')
    edit(path, 's16 fn_802179DC(LW* o) {\n    Slot* s = o->tbl + o->page * 10;',
         's16 fn_802179DC(NativeInventoryList* o) {\n'
         '    if (!o->base.x6c || o->page < 0) return 0;\n'
         '    const NativeInventoryRow* s = o->base.x6c + o->page * 10;')
    edit(path, 'if (s->p != NULL) n++;', 'if (fe10_ld32(s->item)) n++;')
    edit(path, '''void
#if TARGET_PC
*
#endif
fn_80217ABC(const LW* o) {
    Slot* s = o->tbl + o->page * 10;
    s16 c = ((LW*)o)->v34();
    s16 n = 0;
    int j;
    for (j = 0; j < 10; j++, s++) {
        if (s->p != NULL && n++ == c) break;
    }
#if TARGET_PC
    return fn_8010B228(s->p);
#else
    fn_8010B228(s->p);
#endif
}''', '''void* fn_80217ABC(NativeInventoryList* o) {
    const char* name = fe10_inventory_item_name(o->base.x6c, o->page, reinterpret_cast<LW*>(o)->v34());
    return name ? fn_8010B228(name) : 0;
}''')
    edit(path, '''void* fn_80110BB4(void*, void*);
void fn_802185D4(LW* o, void* a) {
    s16 c = o->v34();
    fn_80216F84(o, a);
    if (c != o->v34()) {
        Slot* s = o->tbl + o->page * 10;
        s16 k = o->v34();
        int j;
        s16 n = 0;
        for (j = 0; j < 10; j++, s++) {
            if (s->p != NULL && n++ == k) break;
        }
        fn_80110BB4(&o->a70, fn_8010B228(s->p));
        o->v50(&o->a70);
        *(void**)((u8*)o->a9c + 0x40) = &o->a70;
    }
}''', '''s32 fn_80110BB4(NativeItemSlot*, s8*);
void fn_802185D4(NativeInventoryList* o, void* a) {
    LW* view = reinterpret_cast<LW*>(o);
    const s16 previous = view->v34();
    fn_80216F84(view, a);
    if (previous == view->v34()) return;
    void* item = fn_80217ABC(o);
    if (!item) return;
    fn_80110BB4(&o->slot, static_cast<s8*>(item));
    view->v50(&o->slot);
    if (o->title) o->title->slot = &o->slot;
}''')
