"""Adapt native UI and media values whose Wii representation uses 32-bit words."""

from native_call_overlay import Edit, GAME, automatic


UI = GAME / 'rI_801DD7D4'
SHOP_ITEM_WIDGET_SOURCE = UI / 'fn_80206E14.cpp'
SHOP_ITEM_WIDGET_FALLBACKS = ('fn_80206310', 'fn_8020B8C8', 'fn_802007E4')


def remaining_ui_edits(edit: Edit) -> None:
    item_display_name(edit)
    audio_dma_buffer(edit)
    by_value_color(edit)
    shop_item_widget(edit)
    catalog_dialogue(edit)
    nameplate_textures(edit)


def item_display_name(edit: Edit) -> None:
    source = automatic('8010F5E0')
    edit(source, '''s32
#if TARGET_PC
*
#endif
fn_8010F5E0(s8 *arg0) {
    if (fn_80076F54(M2C_FIELD(arg0, s32 *, 4)) != 0) {
        return fn_800D0864(M2C_FIELD(arg0, s32 *, 4));
    }
    return M2C_FIELD(arg0, s32 *, 0);
}''', '''typedef struct ItemNames {
    char *fallback;
    char *message;
} ItemNames;

const char *fn_8010F5E0(const ItemNames *item) {
    if (fn_80076F54(item->message) != NULL) {
        return fn_800D0864(item->message);
    }
    return item->fallback;
}''')
    edit(UI / 'fn_80231090.cpp', 'FE10_PROTO int * fn_8010F5E0(void* p);',
         'FE10_PROTO const char *fn_8010F5E0(void* p);')


def audio_dma_buffer(edit: Edit) -> None:
    source = automatic('80237428')
    for symbol in ('lbl_804CBF64', 'lbl_804CBF68'):
        edit(source, f'extern s32 {symbol};', f'extern u32 {symbol};')
    for name in ('80237B78', '80236218', '802355D4'):
        edit(UI / f'fn_{name}.cpp',
             'extern int lbl_804CBF50, lbl_804CBF5C, lbl_804CBF64, lbl_804CBF68, lbl_804CBF6C;',
             'extern int lbl_804CBF50, lbl_804CBF5C, lbl_804CBF6C;\nextern u32 lbl_804CBF64, lbl_804CBF68;')
    edit(source, 's32 fn_802BCE44();', 'u32 fn_802BCE44(void);')
    edit(source, 'fn_802BCE44() + 0x80000000', 'fn_802BCE44() + 0x80000000u')
    edit(source, '    if ((s32) lbl_804CBF68 != 0) {\n'
         '        DCInvalidateRange(lbl_804CBF68, 0x180);\n'
         '    }\n'
         '    fn_80237590(lbl_804206C0 + (lbl_804CBF5C * 0x180), lbl_804CBF68, 0x60);',
         '    s16 *dma = fe10_native_archive_decode(lbl_804CBF68);\n'
         '    if (dma != NULL) {\n'
         '        DCInvalidateRange(dma, 0x180);\n'
         '    }\n'
         '    fn_80237590((s16 *)(lbl_804206C0 + (lbl_804CBF5C * 0x180)), dma, 0x60);')
    edit(source, 'fn_80237590(lbl_804206C0 + (lbl_804CBF5C * 0x180), 0, 0x60);',
         'fn_80237590((s16 *)(lbl_804206C0 + (lbl_804CBF5C * 0x180)), NULL, 0x60);')


def by_value_color(edit: Edit) -> None:
    for directory, name, suffix, include in (
        ('rE_800E5DE4', '800F3360', 'c', 'mapunit.h'),
        ('rF_8017F400', '80183944', 'cpp', 'types.h'),
        ('rF_8017F400', '801CA138', 'cpp', 'types.h'),
        ('rI_801DD7D4', '802355D4', 'cpp', 'fn_thp.h'),
        ('rI_801DD7D4', '80235B18', 'cpp', 'fn_thp.h'),
        ('rJ_800799AC', '8007DEE4', 'cpp', 'proc.h'),
        ('rL_80133EB4', '8013F13C', 'cpp', 'map3d.h'),
        ('rR_80175E5C', '80175E7C_b', 'cpp', 'types.h'),
    ):
        line = f'#include "game/{directory}/{include}"'
        edit(GAME / directory / f'fn_{name}.{suffix}', line, f'{line}\n#include "native_render_color.h"')


def shop_item_widget(edit: Edit) -> None:
    source = SHOP_ITEM_WIDGET_SOURCE
    header = '#include "shop_selected_item_widget.h"'
    edit(source, '#include "game/rI_801DD7D4/fn_shop.h"',
         '#include "game/rI_801DD7D4/fn_shop.h"\n' + header)
    edit(source, '*(int*)((u8*)h + 0x40) = p != NULL ? (int)*p : 0;',
         '((ShopSelectedItemWidget*)h)->item = p != NULL ? *p : NULL;')
    edit(UI / 'fn_80200E50.cpp', 'FE10_PROTO int fn_8011B77C(void*, p32arg);',
         'FE10_PROTO int fn_8011B77C(void*, void*);')
    edit(UI / 'fn_80200E50.cpp', 'RINIT(fn_80202034)',
         header + '\n'
         'void fn_80202034(ShopSelectedItemWidget* widget) {\n'
         '    WF& window = widget->w;\n'
         '    window.ix0 = 0;\n'
         '    window.iy0 = 0;\n'
         '    window.ix1 = window.x1 - window.x0;\n'
         '    window.iy1 = window.y1 - window.y0;\n'
         '    window.tx = 0;\n'
         '    window.ty = 0;\n'
         '}')


def shop_item_widget_fallback_source(name: str, source: str) -> str:
    if name == 'fn_802007E4':
        changes = (
            ('class WU { public: virtual void v08(); virtual void v0C(); virtual void v10(); '
             'virtual void v14(); virtual void v18(); u32 x4; u8 p8[0x16]; s16 x1e, x20; '
             'u8 p22[0x16]; u32 x38; u8 p3c[0x4]; void* x40; };',
             '#include "shop_selected_item_widget.h"\n'
             'class WU { public: virtual void v08(); virtual void v0C(); virtual void v10(); '
             'virtual void v14(); virtual void v18(); };'),
            ('void fn_802007E4(WU* o) {',
             'void fn_802007E4(WU* o) {\n    ShopSelectedItemWidget* widget = reinterpret_cast<ShopSelectedItemWidget*>(o);'),
            ('o->x1e', 'widget->w.tx'),
            ('o->x20', 'widget->w.ty'),
            ('o->x38', 'widget->w.flags'),
            ('o->x40', 'widget->item'),
        )
    else:
        lookup = {'fn_80206310': 'atA', 'fn_8020B8C8': 'atB'}[name]
        changes = (
            ('struct L44 { WF w; int a40; };',
             '#include "shop_selected_item_widget.h"\ntypedef ShopSelectedItemWidget L44;'),
            ('(L44*)fn_80079150(0x44)', '(L44*)fn_80079150(sizeof(L44))'),
            ('o->w.vt = lbl_8038E198;\n        o->a40 = 0;', 'o->w.vt = lbl_8038E198;\n        o->item = NULL;'),
            (f'''            int v;
            w = *(VL**)&o->x4c;
            v = *(int*){lookup}(w, w->v34());
            X54->a40 = v;''',
             f'''            w = *(VL**)&o->x4c;
            X54->item = *{lookup}(w, w->v34());'''),
        )
    for old, new in changes:
        if old not in source:
            raise ValueError(f'{name}: native shop widget edit no longer applies to {old!r}')
        source = source.replace(old, new)
    return source


def catalog_dialogue(edit: Edit) -> None:
    directory = '#include "ui_resource_reference.h"'
    edit(GAME / 'helpbar.h', 'void* operator new(unsigned long);', 'void* operator new(__SIZE_TYPE__);')
    source = UI / 'fn_80204348.cpp'
    edit(source, '''static u8 s_t0[0x13c];
static u8 s_t1[0x44];
static u8 s_t2[0x44];
static u8 s_t3[0x44];
static u8 s_t4[0x44];
static u8 s_t5[0x44];
static u8 s_t6[0x44];''', 'extern u8 lbl_8038E1D0[0x2d4];')
    edit(source, 'fn_80081194(s_t0, p)', 'fn_80081194(lbl_8038E1D0, p)')
    edit(source, 'fn_80081050(s_t0, p)', 'fn_80081050(lbl_8038E1D0, p)')
    edit(source, '''    static const u8* const tables[] = { NULL, s_t1, s_t2, s_t3, s_t4, s_t5, s_t6 };
    unsigned int index = ((const O4*)process)->tableIndex;
    return index < sizeof(tables) / sizeof(tables[0]) ? tables[index] : NULL;''',
         '''    unsigned int index = ((const O4*)process)->tableIndex;
    if (index == 0 || index > 6) return NULL;
    return lbl_8038E1D0 + 0x13c + (index - 1) * 0x44;''')

    source = UI / 'fn_802020AC.cpp'
    edit(source, '#include "game/helpbar.h"', '#include "game/helpbar.h"\n' + directory)
    edit(source, 'struct Ctx { u8 p[0x30]; const char* x30; };\n'
         'struct Sc { u8 p[0x44]; u8 x44; u8 p45[3]; Ctx* x48; };',
         'struct Sc { u8 p[0x44]; u8 x44; };')
    edit(source, 'extern "C" void fn_802020AC(Sc* o) {',
         'extern "C" const u8* fe10_native_catalog_table(const void*);\n'
         'extern "C" void fe10_native_ui_set_help(void* scene, const char* text) {\n'
         '    HbHelpBar* widget = (HbHelpBar*)fn_801E5640(scene, -0x1000, 0);\n'
         '    if (widget != NULL) widget->a64 = text;\n'
         '}\n\n'
         'extern "C" void fn_802020AC(Sc* o) {')
    edit(source, '''    {
        const char* m = o->x48->x30;
        HbHelpBar* w = (HbHelpBar*)fn_801E5640(o, -0x1000, 0);
        if (w) w->a64 = m;
    }''', '''    const u8* table = fe10_native_catalog_table(o);
    if (table != NULL) fe10_native_ui_set_help(o, fe10_native_ui_resource_reference(table, 0x30));''')

    source = automatic('8020411C')
    edit(source, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n' + directory)
    edit(source, 'FE10_PROTO void fn_8014C2AC(void *, ...);', 'FE10_PROTO void fn_8014C2AC(void *);')
    edit(source, 'FE10_PROTO void * fn_801E5640(void *, int, int, ...);',
         'FE10_PROTO void fe10_native_ui_set_help(void *, const char *);')
    edit(source, '''    s32 temp_r31;
    s8 *temp_r3;
    const u8 *temp_r4;
    const u8 *temp_r6;

    temp_r4 = fe10_native_catalog_table(arg0);
    if (temp_r4 == NULL) return;
    fn_8014C2AC(M2C_FIELD(temp_r4, s32 *, 0x20), temp_r4);
    temp_r6 = fe10_native_catalog_table(arg0);
    if (temp_r6 == NULL) return;
    temp_r31 = M2C_FIELD(temp_r6, s32 *, 0x38);
    temp_r3 = fn_801E5640(arg0, -0x1000, 0, temp_r6);
    if (temp_r3 != NULL) {
        M2C_FIELD(temp_r3, s32 *, 0x64) = temp_r31;
    }''', '''    const u8 *table = fe10_native_catalog_table(arg0);
    if (table == NULL) return;
    fn_8014C2AC(fe10_native_ui_resource_reference(table, 0x20));

    table = fe10_native_catalog_table(arg0);
    if (table != NULL) {
        fe10_native_ui_set_help(arg0, fe10_native_ui_resource_reference(table, 0x38));
    }''')


def nameplate_textures(edit: Edit) -> None:
    directory = GAME / 'rF_8017F400'
    header = '#include "nameplate_texture_slot.h"'
    include = '#include "game/rF_8017F400/types.h"'
    source = directory / 'fn_801CAE88.cpp'
    edit(source, include, include + '\n' + header)
    edit(source, '    p->x60 = fn_80078D9C(sz, lbl_8036EA00 + 0x24, 0);\n'
         '    memset(p->x60, 0, sz);\n'
         '    DCFlushRange(p->x60, sz);',
         '    void* texture = fn_80078D9C(sz, lbl_8036EA00 + 0x24, 0);\n'
         '    fe10_native_nameplate_set_texture(p, texture);\n'
         '    memset(texture, 0, sz);\n'
         '    DCFlushRange(texture, sz);')
    source = directory / 'fn_801CDAF8.cpp'
    edit(source, include, include + '\n' + header)
    edit(source, '    if (p->x60) {', '    void* texture = fe10_native_nameplate_texture(p);\n    if (texture) {')
    edit(source, 'fn_80305A40(obj, p->x60,', 'fn_80305A40(obj, texture,')
    source = automatic('801CE130')
    include = '#include "game/auto/m2c_prelude.h"'
    edit(source, include, include + '\n' + header)
    edit(source, '''    s32 temp_r0;

    temp_r0 = M2C_FIELD(arg0, s32 *, 0x60);
    if (temp_r0 != 0) {
        fn_80078E24(temp_r0);
        M2C_FIELD(arg0, s32 *, 0x60) = 0;
    }''', '''    void *texture = fe10_native_nameplate_texture(arg0);
    if (texture != NULL) {
        fn_80078E24(texture);
        fe10_native_nameplate_set_texture(arg0, NULL);
    }''')
    source = automatic('801CE474')
    edit(source, 's32 var_r31;', 's8 *var_r31;')
    edit(source, 'M2C_FIELD(temp_r4, s32 *, 0x3F0)', 'M2C_FIELD(temp_r4, s8 **, 0x3F0)')
    source = automatic('801C9FC4')
    edit(source, 'temp_r3 = fn_80109A88(&sp8);', 'temp_r3 = fe10_p32(fn_80109A88(&sp8));')
    edit(source, 'M2C_FIELD(arg0, s8 **, 0) = temp_r3;', 'fe10_native_ptr32_store(arg0, temp_r3);')
