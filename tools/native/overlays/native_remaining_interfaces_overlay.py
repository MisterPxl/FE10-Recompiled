"""Use native pointers and exact scalar types in UI and media interfaces."""

from native_call_overlay import Edit, GAME, automatic


UI = GAME / 'rI_801DD7D4'


def remaining_interfaces_edits(edit: Edit) -> None:
    interface_arguments(edit)
    map_callbacks(edit)
    movie_queue_arguments(edit)
    shop_purchase_edits(edit)
    catalog_selection_edits(edit)
    map_model_process_edits(edit)


def interface_arguments(edit: Edit) -> None:
    # These member function visitors forward the render context unchanged.
    for name in ('801FF6D4', '80217DF8', '8021ABE4', '8021C6FC'):
        source = UI / f'fn_{name}.cpp'
        edit(source, 'typedef void (RObj::*MF)(int);', 'typedef void (RObj::*MF)(void*);')
        edit(source, 'MF f; int arg;', 'MF f; void* arg;')
        edit(source, 'g.arg = (int)', 'g.arg = ')

    source = UI / 'fn_801F7388.cpp'
    edit(source, 'u32 sh;', 'u8* sh;')
    edit(source, 'sh = (u32)lbl_803CA870.x0;', 'sh = lbl_803CA870.x0;')
    edit(source, '(void*)sh', 'sh')
    edit(UI / 'fn_802135E0.cpp', '(VO0N*)((u32)p + 0x44)', '(VO0N*)((u8*)p + 0x44)')
    edit(UI / 'fn_8021B14C.cpp', 'fn_8007E174((int)buf,', 'fn_8007E174(FE10_PTRINT(buf),')
    edit(UI / 'fn_8021CA54.cpp', 'fn_80119F24(b, (int)o)', 'fn_80119F24(b, FE10_PTRINT(o))')
    edit(UI / 'fn_80226BF0.cpp', '(u8*)((u32)o + 0x44) != NULL && ', '')
    edit(UI / 'fn_8021D0BC.cpp', '(LS*)((u32)o + 0x74)', '(LS*)(o + 0x74)')

    # Experience gain and glyph width are integers in their respective APIs.
    edit(UI / 'fn_8021DAD4.cpp', '(int)((char*)fn_80126B0C(u)+n)/100',
         '(fn_80126B0C(u) + n) / 100')
    edit(UI / 'fn_8021ED04.cpp', '(s16)(int)((char*)FONT->v4c() + k)',
         '(s16)(FONT->v4c() + k)')
    edit(UI / 'fn_8021D0BC.cpp', 'fn_8021DA10(void* a, void* b)', 'fn_8021DA10(void* a, int b)')
    edit(UI / 'fn_8021D0BC.cpp', 'if (b == NULL) {\n        v = 0.0f;', 'if (b == 0) {\n        v = 0.0f;')
    edit(UI / 'fn_8021D0BC.cpp', 'fn_80120524(a, (int)b)', 'fn_80120524(a, b)')
    edit(UI / 'fn_8021D0BC.cpp', 'fn_8021DA10(o, (void*)1)', 'fn_8021DA10(o, 1)')
    edit(UI / 'fn_8021D17C.cpp', 'fn_8021DA10(void* a, void* b)', 'fn_8021DA10(void* a, int b)')
    edit(UI / 'fn_80225DB4.cpp', 'fn_8021DA10(void*, p32arg)', 'fn_8021DA10(void*, int)')
    edit(UI / 'fn_80230EDC.cpp', 'void fn_802344EC(S81* s) {',
         'class SelectionWidget { public:\n'
         '    virtual int v08(); virtual int v0C(); virtual int v10(); virtual int v14();\n'
         '    virtual int v18(); virtual int v1C(); virtual int v20(); virtual int v24();\n'
         '    virtual int v28(); virtual int v2C(); virtual int v30(); virtual int v34(void*);\n'
         '};\n'
         'void fn_802344EC(S81* s) {')
    edit(UI / 'fn_80230EDC.cpp', '((VO0*)b)->v34((int)fn_801E7A28(a))',
         '((SelectionWidget*)b)->v34(fn_801E7A28(a))')
    edit(UI / 'fn_801E7024.cpp', 'u8 (*x7c)(int, void*);', 'u8 (*x7c)(p32arg, void*);')
    edit(UI / 'fn_801E7024.cpp', 'o->x7c((int)a, o->x80)', 'o->x7c(FE10_PTRINT(a), o->x80)')

    edit(UI / 'fn_802355D4.cpp', 'fn_8032D644(void*, u32, int)', 'fn_8032D644(void*, void*, int)')
    edit(UI / 'fn_802355D4.cpp', '(u32)ptr + *sizes * T.ec', 'ptr + *sizes * T.ec')
    edit(automatic('8024CF4C'), 'fn_8024CF4C(int a)', 'fn_8024CF4C(char *a)')
    edit(automatic('801CA49C'), 's32 t;', 'void *t;')
    edit(automatic('801C6E64'), 'M2C_UNK fn_801C0638(s32, s8, s8, s8, s8, s32, f32, f32);',
         'FE10_PROTO void fn_801C0638(const char *, s8, s8, s8, s8, void *, f32, f32);')
    edit(automatic('801C6E64'), 's8 *arg0, s8 arg1, s8 arg2, s8 arg3, s8 arg4, s32 arg5, f32 arg6, f32 arg7',
         'const char *arg0, s8 arg1, s8 arg2, s8 arg3, s8 arg4, void *arg5, f32 arg6, f32 arg7')


def map_callbacks(edit: Edit) -> None:
    # Action handlers are invoked with their owning process as the first argument.
    for name in ('801C7068', '801C7378', '801C74B4', '801C92D0',
                 '801C94C8', '801C971C', '801C9980', '801C9BC8', '801C9C50',
                 '801C9E0C', '801CDA08'):
        edit(automatic(name), f'fn_{name}(s32 arg0)', f'fn_{name}(void *arg0)')
    edit(GAME / 'rG_800A3D88/fn_800B9D18.cpp',
         'FE10_PROTO void fn_801CDA08(ptr32<const void>);', 'FE10_PROTO void fn_801CDA08(void*);')
    for name in ('801C7378', '801C74B4', '801C7A04', '801C92D0', '801C9980'):
        edit(automatic(name), 'unsigned char * fn_80044FD0(char *);',
             'unsigned char **fn_80044FD0(void *);')
    edit(automatic('801C7378'), 's32 temp_r30;', 'unsigned char *temp_r30;')
    edit(automatic('801C7378'), 'temp_r30 + 0x22', '(char *)temp_r30 + 0x22')
    edit(automatic('801C74B4'), 's8 *temp_r29;', 'unsigned char *temp_r29;')

    edit(automatic('801C89B4'), 'void *arg0, void *arg1, s32 arg2',
         'void *arg0, void *arg1, void (*arg2)(void *)')
    edit(automatic('801C8ED0'), 'fn_801C8ED0(void)', 'fn_801C8ED0(void *context)')
    edit(automatic('801C8ED0'), 'M2C_FIELD(lbl_803C8E80, s32 *, 0x890)',
         'M2C_FIELD(lbl_803C8E80, u8 **, 0x890)')
    for name in ('801C92D0', '801C9980'):
        edit(automatic(name), 'fn_801C89B4(void *, void *, int);',
             'fn_801C89B4(void *, void *, void (*)(void *));')
    edit(automatic('801C9980'), 'extern u8 fn_801C9890[0xf0];',
         'extern void fn_801C9890(void);\n'
         'static void run_action_animation(void *context) { (void)context; fn_801C9890(); }')
    edit(automatic('801C9980'), 'arg0, fn_801C9890);', 'arg0, run_action_animation);')

    # The value being compared is the first member of an inventory slot.
    source = automatic('801C875C')
    edit(source, 'fn_801C875C(u32 arg0)', 'fn_801C875C(void *arg0)')
    edit(source, 'u32 temp_r3;', 'void *temp_r3;')
    edit(source, '((s32) ~((arg0 - temp_r3) | (temp_r3 - arg0)) >> 0x1F) & 0x14',
         'arg0 == temp_r3 ? 0x14 : 0')
    caller = GAME / 'rC2_8005259C/fn_8005449C.cpp'
    edit(caller, 'struct Item { u32 f0; };',
         'struct ItemFlags { u32 f0; };\nstruct InventorySlot { void* item; };')
    edit(caller, 'Item* fn_8012759C(MU*);', 'InventorySlot* fn_8012759C(MU*);')
    edit(caller, 'Item* fn_801116B8(Item*);', 'ItemFlags* fn_801116B8(InventorySlot*);')
    edit(caller, 'fn_801C875C(u32);', 'fn_801C875C(void*);')
    edit(caller, 'fn_8012759C(u)->f0', 'fn_8012759C(u)->item')


def movie_queue_arguments(edit: Edit) -> None:
    # OS message requests and results carry addresses of frame buffers.
    for name in ('80237C68', '80237CB0'):
        source = automatic(name)
        edit(source, f's32 fn_{name}(void)', f'void *fn_{name}(void)')
        edit(source, 's32 sp8;', 'void *sp8;')
    for name in ('80237C9C', '80237CE4', '80238170'):
        edit(automatic(name), f'void fn_{name}(s32 arg0)', f'void fn_{name}(void *arg0)')
    source = automatic('802357E4')
    edit(source, 's32 fn_80237C68();', 'FE10_PROTO void *fn_80237C68(void);')
    edit(source, 'void fn_80237CE4(int);', 'void fn_80237CE4(void *);')
    edit(source, 's32 temp_r31;', 'void *temp_r31;')
    source = automatic('80236978')
    for name in ('80237C9C', '80238170'):
        edit(source, f'void fn_{name}(int);', f'void fn_{name}(void *);')
    source = UI / 'fn_80237CF8.cpp'
    for name in ('80237C68', '80237CB0'):
        edit(source, f'ptr32<RB> fn_{name}(void);', f'RB* fn_{name}(void);')
    edit(source, 'fn_80237C9C(ptr32<const void>);', 'fn_80237C9C(RB*);')
    edit(source, 'static u32 mQ1[3];\nstatic u32 mQ2[3];',
         'static void* mQ1[3];\nstatic void* mQ2[3];')
    for queue in ('mFree', 'mRead', 'mRead2'):
        edit(UI / 'fn_80237A80.cpp', f'static u32 {queue}[10];', f'static void* {queue}[10];')
    edit(UI / 'fn_802356BC.cpp', 'static u32 mQ1[6];\nstatic u32 mQ2[6];',
         'static void* mQ1[6];\nstatic void* mQ2[6];')
    edit(UI / 'fn_802373BC.cpp', 'fn_80238170(ptr32<const void>);', 'fn_80238170(void*);')


def shop_purchase_edits(edit: Edit) -> None:
    declarations = UI / 'fn_shop.h'
    edit(declarations, '''struct WF {
    void* vt; int rc; s16 id; s16 x0, y0, x1, y1; s16 ix0, iy0, ix1, iy1;
    s16 a1a, a1c, tx, ty; u8 c[4]; s16 a26, a28; f32 sx, sy, sz; u32 flags; void* a3c;
};''', '#include "shop_purchase_window.h"')
    edit(declarations, 'struct Item { int* x0;', 'struct Item { void* x0;')
    edit(declarations, '(f32)fn_80111074(it)', '(f32)fn_80111074(FE10_PTRINT(it))')
    edit(declarations, 'int fn_801E7A28(void*);', 'p32ret fn_801E7A28(void*);')

    shop = UI / 'fn_80206E14.cpp'
    edit(shop, 'int it;', 'Item* it;')
    edit(shop, 'fn_801A1F64(lbl_8041EB20, (int)*p,', 'fn_801A1F64(lbl_8041EB20, FE10_PTRINT(*p),')
    edit(shop, 'fn_801A1BE0(lbl_8041EB20, o, (int)*p,', 'fn_801A1BE0(lbl_8041EB20, o, FE10_PTRINT(*p),')
    edit(shop, 'it = (int)*p;', 'it = (Item*)*p;')
    edit(shop, '((Item*)it)->x26', 'it->x26')

    shop = UI / 'fn_80207670.cpp'
    edit(shop, 'struct Col { u8 r, g, b, a; Col& operator=(const Col& o) { if (this != &o) { r = o.r; g = o.g; b = o.b; a = o.a; } return *this; } };\n'
         'struct Eff { void* vt; int a4; int a8; u8 ac, ad; u8 pe[6]; s16 a14; u8 p16[2]; f32 a18, a1c; Col c; f32 a24; };\n'
         'struct LA0 { WF w; int a40, a44; s16 a48, a4a; u8 a4c; u8 p4d[3]; Eff m1; Eff m2; };',
         'typedef ShopPurchaseTint Col;\n'
         'typedef ShopPurchaseEffect Eff;\n'
         'typedef ShopPurchaseWindow LA0;')
    edit(shop, '(LA0*)fn_80079150(0xa0)', '(LA0*)fn_80079150(sizeof(LA0))')
    edit(shop, 'o->a44 = 0;', 'o->item = NULL;')
    edit(shop, '->a44 = it;', '->item = it;')
    edit(shop, 'int it;', 'Item* it;')
    edit(shop, '(int)*AT(w, w->v34())', '(Item*)*AT(w, w->v34())')
    edit(shop, '(u8)fn_8012BDFC((int)u)', '(u8)fn_8012BDFC(FE10_PTRINT(u))')
    edit(shop, 'static inline void give(int u,', 'static inline void give(p32arg u,')
    edit(shop, 'it->x0 != NULL ? *it->x0 : 0', 'FE10_PTRINT(it->x0)')
    edit(shop, 'int id2;', 'void* id2;')
    edit(shop, 'if (it->x0 != NULL) id2 = *it->x0; else id2 = 0;', 'id2 = it->x0;')
    edit(shop, 'fn_80105260(fn_801059B0(), id2);', 'fn_80105260(fn_801059B0(), FE10_PTRINT(id2));')
    edit(shop, 'PRICE(o, (int)it)', 'PRICE(o, it)')
    edit(shop, '((W*)o->x58)->x48', '((LA0*)o->x58)->a48')
    edit(shop, '((W*)o->x58)->x44p->x26', '((Item*)((LA0*)o->x58)->item)->x26')
    edit(shop, 'W* sel;', 'LA0* sel;')
    edit(shop, 'sel = (W*)o->x58;', 'sel = (LA0*)o->x58;')
    edit(shop, 'sel->x48', 'sel->a48')
    edit(shop, 'typedef ShopPurchaseWindow LA0;',
         'typedef ShopPurchaseWindow LA0;\n\n'
         'void* fe10_native_shop_purchase_item(const void* scene) {\n'
         '    return ((const LA0*)((const Sc*)scene)->x58)->item;\n'
         '}')

    shop = UI / 'fn_80208844.cpp'
    edit(shop, '#include "game/rI_801DD7D4/vobj.h"', '#include "game/rI_801DD7D4/vobj.h"\n#include "shop_purchase_window.h"')
    edit(shop, '(f32)fn_80111074(it)', '(f32)fn_80111074(FE10_PTRINT(it))')
    edit(shop, 'W* a = (W*)o->x58;', 'ShopPurchaseWindow* a = (ShopPurchaseWindow*)o->x58;')
    edit(shop, 'int it = (int)a->x44p;', 'void* it = a->item;')
    edit(shop, 'setCB(b, fn_802056E4, a->x48)', 'setCB(b, fn_802056E4, ((ShopPurchaseWindow*)a)->a48)')
    edit(shop, 's16 n = a->x48;', 's16 n = a->a48;')
    edit(shop, '((W*)o->x58)->x48', '((ShopPurchaseWindow*)o->x58)->a48')
    edit(shop, '((W*)o->x58)->x4c', '((ShopPurchaseWindow*)o->x58)->a4c')
    edit(shop, '(int)((W*)o->x58)->x44p', 'FE10_PTRINT(((ShopPurchaseWindow*)o->x58)->item)')
    edit(shop, 'a->x40b = 1;', '((ShopPurchaseWindow*)a)->a40 = 1;')

    shop = UI / 'fn_80208C98.cpp'
    edit(shop, '*(int*)((u8*)a + 0x40) = 0;', '((ShopPurchaseWindow*)a)->a40 = 0;')
    edit(shop, '    a->x4c = 0;', '    ((ShopPurchaseWindow*)a)->a4c = 0;')

    for name in ('80208A04', '8020DFBC'):
        source = automatic(name)
        edit(source, 'FE10_PROTO int fn_80111074(char *, ...);',
             'FE10_PROTO unsigned int fn_80111074(void *);\n'
             'FE10_PROTO void *fe10_native_shop_purchase_item(const void *);')
        edit(source, '    s8 *temp_r4;\n\n'
             '    temp_r4 = M2C_FIELD(arg0, s8 **, 0x58);\n'
             '    temp_f1 = (f32) fn_80111074(M2C_FIELD(temp_r4, s32 *, 0x44), temp_r4);',
             '    temp_f1 = (f32) fn_80111074(fe10_native_shop_purchase_item(arg0));')


def catalog_selection_edits(edit: Edit) -> None:
    # Keep the process's table selector in the existing four-byte slot.
    # The descriptor data itself still comes from the source's placeholder arrays.
    source = UI / 'fn_80204348.cpp'
    edit(source, 'int x48; int x4c;', 'int tableIndex; int x4c;')
    edit(source, 'o->x48 = 0;', 'o->tableIndex = 0;')
    for index in range(1, 7):
        edit(source, f'case {index}: o->x48 = (int)s_t{index}; break;',
             f'case {index}: o->tableIndex = {index}; break;')
    edit(source, 'struct WV {',
         'const u8* fe10_native_catalog_table(const void* process) {\n'
         '    static const u8* const tables[] = { NULL, s_t1, s_t2, s_t3, s_t4, s_t5, s_t6 };\n'
         '    unsigned int index = ((const O4*)process)->tableIndex;\n'
         '    return index < sizeof(tables) / sizeof(tables[0]) ? tables[index] : NULL;\n'
         '}\n'
         'struct WV {')
    source = automatic('8020411C')
    edit(source, 'FE10_PROTO void fn_8014C2AC(void *, ...);',
         'FE10_PROTO void fn_8014C2AC(void *, ...);\n'
         'FE10_PROTO const u8 *fe10_native_catalog_table(const void *);')
    edit(source, 's8 *temp_r4;', 'const u8 *temp_r4;')
    edit(source, 's8 *temp_r6;', 'const u8 *temp_r6;')
    edit(source, 'temp_r4 = M2C_FIELD(arg0, s8 **, 0x48);',
         'temp_r4 = fe10_native_catalog_table(arg0);\n    if (temp_r4 == NULL) return;')
    edit(source, 'temp_r6 = M2C_FIELD(arg0, s8 **, 0x48);',
         'temp_r6 = fe10_native_catalog_table(arg0);\n    if (temp_r6 == NULL) return;')


def map_model_process_edits(edit: Edit) -> None:
    # The model pointer precedes the timer at 0x34 in these process records.
    for name in ('801CB2CC', '801CB3B4'):
        edit(automatic(name), 'M2C_FIELD(var_r3, s8 **, 0x30) = arg0;',
             'fe10_native_ptr32_store(var_r3 + 0x30, arg0);')
    for name in ('801CB190', '801CB4A0', '801CB6A4'):
        source = automatic(name)
        if name == '801CB190':
            edit(source, 's32 temp_r5;', 's8 *temp_r5;')
            edit(source, 'M2C_FIELD(arg0, s32 *, 0x30)', 'fe10_native_ptr32_load(arg0 + 0x30)')
        else:
            edit(source, 'M2C_FIELD(arg0, s8 **, 0x30)', '(s8 *)fe10_native_ptr32_load(arg0 + 0x30)')
    edit(automatic('801CA674'), '(u32) M2C_FIELD(arg0, u32 *, 0x30) != (u32) FE10_PTRINT(arg1)',
         'fe10_native_ptr32_load(arg0 + 0x30) != arg1')

    effects = GAME / 'rF_8017F400'
    for name in ('801CB1A0', '801CAE88'):
        edit(effects / f'fn_{name}.cpp', 'MObj* m; int x34;', 'ptr32<MObj> m; int x34;')
    for name in ('801CA4FC', '801CA688'):
        edit(effects / f'fn_{name}.cpp', 'MObj* m;\n    Mdl* x34;',
             'ptr32<MObj> m;\n    ptr32<Mdl> x34;')
    edit(effects / 'fn_801CA4FC.cpp', 'MInn* m;\n    u8 pad34[4];', 'ptr32<MInn> m;\n    u8 pad34[4];')
    edit(effects / 'fn_801CA4FC.cpp', 'MCol* m; int x34;', 'ptr32<MCol> m; int x34;')
    edit(effects / 'fn_801CA4FC.cpp', '((MObj*)p->m)->x14', '((MObj*)p->m.get())->x14')
