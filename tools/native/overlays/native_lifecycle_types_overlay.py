"""Use typed graphics calls and native storage for static cleanup records."""

from pathlib import Path


def lifecycle_types_edits(edit):
    game = Path('src/game')
    lifecycle = '#include "native_global_lifecycle.h"'
    item_header = '#include "native_item_slot_storage.h"'

    graphics = game / 'rA_800068A0'
    renderer = graphics / 'fn_80018888.cpp'
    edit(renderer, 'void fn_80018888(u32* a, int k) {',
         'void fn_80018888(void* actor, int k) {\n    u32* a = static_cast<u32*>(actor);')
    for name in ('80017D6C', '80018208'):
        edit(graphics / f'fn_{name}.c', 'extern void fn_80018888(GA*, int);',
             'extern void fn_80018888(void*, int);')
    for name in ('800183F0', '80018434', '80018478', '8001A218', '8001AEEC', '8001B040'):
        edit(game / f'auto/80010000/fn_{name}.c',
             'FE10_PROTO void fn_80018888(unsigned int *, int);',
             'FE10_PROTO void fn_80018888(void *, int);')
    edit(game / 'auto/80040000/fn_800450A4.c',
         'FE10_PROTO void fn_8017F44C(unsigned int *, unsigned int, unsigned int);',
         'FE10_PROTO void fn_8017F44C(void *, int, unsigned int);')

    path = game / 'rB_8002E1C4/fn_8004288C.cpp'
    edit(path, 'struct SItem { u8 b[0x28]; };', f'{lifecycle}\n{item_header}')
    edit(path, 'void __register_global_object(void* o, void* dtor, void* chain);\n', '')
    edit(path, 'void fn_80111B34(void*);\nvoid fn_80111C24(void*, int);',
         's32* fn_80111B34(void*);\ns32* fn_80111C24(void*, int);')
    edit(path, 'static u32 sChain[4];       /* +0xd0 */\nstatic SItem sItem;          /* +0xe0 */',
         'static NativeGlobalDestructor sChain;\nstatic NativeItemSlot sItem;')
    edit(path, '__register_global_object(&sItem, fn_80111C24, sChain);',
         'fe10_register_global(&sItem, fe10_global_destructor<void, s32*, fn_80111C24>, sChain);')

    path = game / 'rG_800A3D88/fn_800CCEEC.cpp'
    edit(path, 'extern "C" {\nstruct GBase { void* vt; int x; };\n'
         'extern GBase lbl_804CB6E0;\nextern GBase lbl_804CB6E8;',
         f'{lifecycle}\nextern "C" {{\nstruct Sub {{ void* vt; void* p4; }};\n'
         'extern Sub lbl_804CB6E0;\nextern Sub lbl_804CB6E8;')
    edit(path, 'extern u8 lbl_803E7278[];\nextern u8 lbl_803E7284[];\n'
         'void fn_800CCF84(void*, int);\nvoid fn_800CCFF8(void*, int);\n'
         'void __register_global_object(void*, void*, void*);',
         'static NativeGlobalDestructor chainA, chainB;\n'
         'Sub* fn_800CCF84(Sub*, int);\nSub* fn_800CCFF8(Sub*, int);')
    edit(path, 'BaseCtor(GBase* o) { o->vt = lbl_80383024; o->x = 0; }',
         'BaseCtor(Sub* o) { o->vt = lbl_80383024; o->p4 = 0; }')
    for obj, func, chain, name in (('804CB6E0', '800CCF84', '803E7278', 'chainA'),
                                   ('804CB6E8', '800CCFF8', '803E7284', 'chainB')):
        edit(path, f'__register_global_object(&lbl_{obj}, fn_{func}, lbl_{chain});',
             f'fe10_register_global(&lbl_{obj}, fe10_global_destructor<Sub, Sub*, fn_{func}>, {name});')

    path = game / 'rJ_800799AC/fn_80077360.cpp'
    edit(path, 'struct Glyph {', f'{lifecycle}\n\nstruct Glyph {{')
    edit(path, 'extern u8 lbl_803CD848[];\nvoid __register_global_object(void* o, void* dtor, void* chain);',
         'static NativeGlobalDestructor fontDestructor;')
    edit(path, '__register_global_object(&lbl_803CD858, fn_80077360, lbl_803CD848);',
         'fe10_register_global(&lbl_803CD858, fe10_global_destructor<Font, void*, fn_80077360>, fontDestructor);')

    saves = game / 'rF_8017F400'
    path = saves / 'fm_bss.h'
    edit(path, '#if TARGET_PC /* the port takes the data objects from the dtk split */\n'
         'extern "C" { extern u8 lbl_8041C9F8[0x10]; extern u8 lbl_8041CA08[0x1070]; extern u8 lbl_8041DA78[0x10]; extern u8 lbl_8041DA88[0x1098]; }\n'
         '#else\nextern "C" { u8 lbl_8041C9F8[0x10]; u8 lbl_8041CA08[0x1070]; u8 lbl_8041DA78[0x10]; u8 lbl_8041DA88[0x1098]; }\n'
         '#endif\n#define s_c1 lbl_8041C9F8\n#define s_b1 lbl_8041CA08\n#define s_c2 lbl_8041DA78',
         f'{lifecycle}\n'
         'extern "C" { extern u8 lbl_8041CA08[0x1070]; extern u8 lbl_8041DA88[0x1098]; }\n'
         'extern NativeGlobalDestructor saveDestructorA, saveDestructorB;\n#define s_b1 lbl_8041CA08')
    for name in ('801945C0', '801959A0', '80196E14', '80198CC0'):
        path = saves / f'fn_{name}.cpp'
        if name == '801945C0':
            edit(path, 'extern void fn_8019FAC8(void* p, int del);',
                 'extern void* fn_8019FAC8(void* p, int del);')
            registration = 'extern void* __register_global_object(void* obj, void* dtor, void* chain);'
            pairs = (('lbl_8041CA08', 'lbl_8041C9F8'), ('lbl_8041DA88', 'lbl_8041DA78'))
        else:
            edit(path, 'extern void fn_8019FAC8(void*, int);',
                 'extern void* fn_8019FAC8(void*, int);')
            registration = 'extern void __register_global_object(void*, void*, void*);'
            pairs = (('s_b1', 's_c1'), ('s_b2', 's_c2'))
        edit(path, registration + '\n', '')
        if name == '801945C0':
            edit(path, '#include "game/rF_8017F400/fm_bss.h"',
                 '#include "game/rF_8017F400/fm_bss.h"\n'
                 'NativeGlobalDestructor saveDestructorA, saveDestructorB;')
        for (obj, chain), entry in zip(pairs, ('saveDestructorA', 'saveDestructorB')):
            edit(path, f'__register_global_object({obj}, fn_8019FAC8, {chain});',
                 f'fe10_register_global({obj}, fe10_global_destructor<void, void*, fn_8019FAC8>, {entry});')

    sound = game / 'rS_8023FD30/fn_8025EBF0.cpp'
    edit(sound, 'void fn_8028BFD8(void*, void*, void*, u32, u32);   /* __construct_array */\n', '')
    edit(sound, 'void fn_8025F398(void*);\n', '')
    for channel in 'ABCD':
        edit(sound, f'fn_8028BFD8(sChan{channel}, fn_8025F398, 0, 0x14, 8);',
             f'for (unsigned i = 0; i < sizeof(sChan{channel}) / sizeof(sChan{channel}[0]); ++i) {{\n'
             f'        finit(sChan{channel}[i], 0.0f);\n    }}')

    item_pool_edits(game, edit)


def item_pool_edits(game, edit):
    pool_header = '#include "native_item_pool.h"'
    lifecycle = '#include "native_global_lifecycle.h"'
    items = game / 'rE_800E5DE4'
    path = items / 'fn_801059EC.cpp'
    edit(path, 'struct Item { u8 b[0x28]; };\nstruct Arr16 { int n; Item* p; Item a[16]; };\n'
         'struct Span { int n; Item* p; };', f'{pool_header}\n{lifecycle}')
    edit(path, 'void fn_8028BFD8(void*, void*, void*, u32, u32);   /* __construct_array */\n'
         'void __register_global_object(void* o, void* dtor, void* chain);\n'
         'void* memset(void*, int, u32);\nvoid fn_80111B34(void*);\nvoid fn_80111C24(void*, int);\n'
         'void fn_80105B04(void*, int);\nvoid fn_80105B6C(void*, int);',
         'void* fn_80105B04(NativeItemArray16*, int);\nvoid fn_80105B6C(void);')
    edit(path, 'static u32 sChainA[4];      /* +0x000 */\nstatic Arr16 sObj;          /* +0x010 */\n'
         'static u32 sObj2[3];        /* +0x298 */\nstatic u32 sChainB[3];      /* +0x2a4 */\n'
         'static Item sPool[300];     /* +0x2b0 */',
         'static NativeGlobalDestructor fixedDestructor, poolDestructor;\n'
         'NativeItemArray16 lbl_803E9000;\nNativeItemSlot lbl_803E92A0[300];\n\n'
         'static void destroyItemPool(void*, int) {\n    fn_80105B6C();\n}')
    edit(path, '    void* ca = sChainA;\n    sObj.n = 0x10;\n    sObj.p = sObj.a;\n'
         '    fn_8028BFD8(sObj.a, fn_80111B34, fn_80111C24, 0x28, 0x10);\n'
         '    __register_global_object(&sObj, fn_80105B04, ca);\n    memset(sObj2, 0, 0xc);\n'
         '    fn_8028BFD8(sPool, fn_80111B34, fn_80111C24, 0x28, 300);\n'
         '    __register_global_object(0, fn_80105B6C, sChainB);',
         '    NativeItemArray16 &fixed = lbl_803E9000;\n'
         '    fixed.span.count = 16;\n    fixed.span.slots = fixed.slots;\n'
         '    for (unsigned i = 0; i < 16; ++i) {\n        fn_80111B34(&fixed.slots[i]);\n    }\n'
         '    fe10_register_global(&fixed, fe10_global_destructor<NativeItemArray16, void*, fn_80105B04>, fixedDestructor);\n'
         '    for (unsigned i = 0; i < 300; ++i) {\n        fn_80111B34(&lbl_803E92A0[i]);\n    }\n'
         '    fe10_register_global(0, destroyItemPool, poolDestructor);')
    for label, count, start in (('750', 300, 0), ('758', 100, 0), ('760', 100, 100),
                                ('768', 100, 200), ('770', 200, 100)):
        base = f'lbl_804CB{label}'
        previous = f'sPool + {start}' if start else 'sPool'
        edit(path, f'extern Span {base};', f'NativeItemSpan {base};')
        edit(path, f'{base}.n = {count};\n    {base}.p = {previous};',
             f'{base}.count = {count};\n    {base}.slots = &lbl_803E92A0[{start}];')

    auto = game / 'auto/80100000'
    path = auto / 'fn_80105B04.c'
    edit(path, 'extern u8 fn_80111C24[0x54];', pool_header)
    edit(path, 's32\n#if TARGET_PC\n*\n#endif\nfn_80105B04(',
         'void *fn_80105B04(')
    edit(path, 's8 *arg0, s32 arg1', 'NativeItemArray16 *arg0, s32 arg1')
    edit(path, 'fn_8028C0D0(arg0 + 8, fn_80111C24, 0x28, 0x10);',
         'fe10_destroy_item_slots(arg0->slots, 16);')
    path = auto / 'fn_80105B6C.c'
    edit(path, 'extern u8 fn_80111C24[0x54];\nextern u8 lbl_803E92A0[0x2ee0];',
         pool_header + '\nextern NativeItemSlot lbl_803E92A0[300];')
    edit(path, 'fn_8028C0D0(lbl_803E92A0, fn_80111C24, 0x28, 0x12C);',
         'fe10_destroy_item_slots(lbl_803E92A0, 300);')
    path = items / 'fn_80103638.c'
    edit(path, 'int i, off;\n    for (i = 0, off = 0; i < lbl_804CB750.count; off += 0x28, i++) {',
         'int i;\n    for (i = 0; i < lbl_804CB750.count; i++) {')
    edit(path, '(SlotEnt*)((u8*)lbl_804CB750.ents + off)', '&lbl_804CB750.ents[i]')
    path = game / 'rT_80026898/fn_80042914.cpp'
    edit(path, 'extern u8 lbl_803E9000[];', 'extern NativeItemArray16 lbl_803E9000;')
    edit(path, 'extern "C" {', pool_header + '\nextern "C" {')
    for name in ('80105158', '80105704'):
        edit(path, f'fn_{name}(lbl_803E9000)', f'fn_{name}(&lbl_803E9000.span)')
    edit(path, '        int o;\n        int i;\n        for (i = 0, o = 0; i < fn_80105158(&lbl_803E9000.span); i++) {\n'
         '            fn_801053EC(fn_801059B0(), *(u8**)(lbl_803E9000 + 4) + o);\n            o += 0x28;',
         '        int i;\n        for (i = 0; i < fn_80105158(&lbl_803E9000.span); i++) {\n'
         '            fn_801053EC(fn_801059B0(), (u8*)&lbl_803E9000.slots[i]);')
