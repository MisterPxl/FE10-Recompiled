"""Preserve host addresses in late media, controller and animation calls."""

from native_call_overlay import Edit, GAME, automatic


UI = GAME / 'rI_801DD7D4'
INPUT = GAME / 'rJ_800799AC'
SOUND = GAME / 'rS_8023FD30'


def engine_tail_types_edits(edit: Edit) -> None:
    thp_media_edits(edit)
    controller_allocator_edits(edit)
    sound_player_callback_edits(edit)
    portrait_animation_edits(edit)


def thp_media_edits(edit: Edit) -> None:
    path = UI / 'fn_80234F1C.cpp'
    edit(path, '#if TARGET_PC\nFE10_PROTO void fn_80304EE4(p32arg, int);\n'
         '#else\nvoid fn_80304EE4(u32,int);\n#endif',
         'void fn_80304EE4(void*, u8);')  # GXCopyDisp
    edit(path, '#if TARGET_PC\nFE10_PROTO void fn_803310B0(p32arg);\n'
         '#else\nvoid fn_803310B0(u32);\n#endif',
         'void fn_803310B0(void*);')  # VISetNextFrameBuffer
    for path in (UI / 'fn_802355D4.cpp', UI / 'fn_80236218.cpp', UI / 'fn_80237B78.cpp',
                 INPUT / 'fn_8008BDDC.cpp', *(GAME / f'rQ_80163178/fn_{name}.cpp'
                 for name in ('801658E4', '801729C0', '80175C3C'))):
        edit(path, 'void fn_80304EE4(void*, int);', 'void fn_80304EE4(void*, u8);')

    header = '#include "native_thp_dma_callback.h"'
    for name in ('802355D4', '80236218', '80237B78'):
        path = UI / f'fn_{name}.cpp'
        edit(path, '#include "game/rI_801DD7D4/fn_thp.h"',
             '#include "game/rI_801DD7D4/fn_thp.h"\n' + header)
        edit(path, 'void* fn_802BCD60(void*);\n', '')
        edit(path, 'extern void* lbl_804CBF60;',
             'Fe10ThpDmaCallback lbl_804CBF60;' if name == '80236218' else '')

    path = UI / 'fn_80236218.cpp'
    # Init and the interrupt callback both use the same DMA ping-pong buffer in the DOL.
    edit(path, 'extern u8 lbl_80420680[], lbl_804206A0[], lbl_804206C0[];',
         'extern u8 lbl_80420680[], lbl_804206A0[];\n'
         'u8 lbl_804206C0[0x300] __attribute__((aligned(32)));')
    edit(path, 'static u8 sAud[0x300];\n', '')
    edit(path, 'sAud', 'lbl_804206C0')

    path = automatic('80236334')
    edit(path, '#if TARGET_PC\nFE10_PROTO void * fn_802BCD60(void *);\n'
         '#else\nM2C_UNK fn_802BCD60();\n#endif', header)
    edit(path, '#if TARGET_PC\nFE10_PROTO extern void *lbl_804CBF60;\n'
         '#else\nextern s32 lbl_804CBF60;\n#endif\n', '')
    edit(path, '(s32) lbl_804CBF60 != 0', 'lbl_804CBF60 != NULL')

    path = automatic('80237428')
    edit(path, 'extern M2C_UNK (*lbl_804CBF60)();', header)


def controller_allocator_edits(edit: Edit) -> None:
    for name in ('800799AC', '80079D90', '8007A528', '8007A868'):
        edit(INPUT / f'fn_{name}.cpp', 'fn_8007A4FC(int size)', 'fn_8007A4FC(u32 size)')
    for name in ('8007A528', '8007A868'):
        edit(INPUT / f'fn_{name}.cpp', 'void fn_80335A94(void* a, void* b);',
             'void fn_80335A94(void* (*allocate)(u32), int (*release)(void*));')
    edit(INPUT / 'fn_800799AC.cpp', 'return fn_80079940(size, 0x40);',
         '// The heap rounds allocations up by 31 before forwarding the size.\n'
         '    return size <= __INT_MAX__ - 31 ? fn_80079940(static_cast<int>(size), 0x40) : NULL;')


def sound_player_callback_edits(edit: Edit) -> None:
    header = '#include "native_sound_player_callback.h"'
    for name in ('80257A14', '80259718', '8025D218', '8024CF54'):
        path = SOUND / f'fn_{name}.cpp'
        if name in ('80257A14', '8024CF54'):
            edit(path, 'extern void* lbl_804CBFF4;',
                 header + ('\nFe10SoundPlayerCallback lbl_804CBFF4;' if name == '80257A14' else ''))
        else:
            alias, owner = ('UCb', 'UP') if name == '80259718' else ('PlayerCb', 'PlayerBase')
            edit(path, f'typedef void (*{alias})({owner}*);',
                 f'{header}\ntypedef Fe10SoundPlayerCallback {alias};')
            edit(path, f'extern {alias} lbl_804CBFF4;\n', '')
    path = SOUND / 'fn_80257A14.cpp'
    edit(path, 'void* fn_80257C18(void* cb)',
         'Fe10SoundPlayerCallback fn_80257C18(Fe10SoundPlayerCallback cb)')
    edit(path, '    void* old;\n', '    Fe10SoundPlayerCallback old;\n')

    for name in ('800CCF84', '800CD5F4'):
        path = GAME / f'rK_800CF8BC/fn_{name}.cpp'
        edit(path, 'void fn_80257C18(void*);\nint fn_800CD7F4(void*);', header)

    path = GAME / 'auto/800C0000/fn_800CD7F4.cpp'
    edit(path, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n' + header)
    edit(path, '    virtual void v5();\n};',
         '    virtual void v5();\n    void *groups;\n    void *manager;\n    s8 *config;\n};')
    edit(path, 'FE10_PROTO p32ret fn_8024BC94(void);', 'u8 *fn_8024BC94(void);')
    edit(path, 'FE10_PROTO s32 fn_802454C8(p32arg, s32);\nFE10_PROTO void fn_8024542C(p32arg, s32);',
         's32 fn_802454C8(void*, s32);\nvoid fn_8024542C(void*, s32);')
    edit(path, 's32 fn_800CD7F4(VObj *arg0) {\n    s8 *temp_r31;\n    s32 x;',
         's32 fn_800CD7F4(void *player) {\n    VObj *arg0 = static_cast<VObj*>(player);\n'
         '    s8 *temp_r31;\n    u8 *x;')
    edit(path, 'temp_r31 = M2C_FIELD(arg0, s8 **, 0xC)', 'temp_r31 = arg0->config')


def portrait_animation_edits(edit: Edit) -> None:
    path = UI / 'fn_801E9270.cpp'
    edit(path, '#include "game/rI_801DD7D4/rlist.h"',
         '#include "game/rI_801DD7D4/rlist.h"\n#include "actor_layout.h"')
    edit(path, 'void* fn_80006E1C(void);\nvoid fn_80006F20(void*);',
         'GActor* fn_80006E1C(void);\nvoid fn_80006F20(GActor*);')
    edit(path, '#if TARGET_PC\nFE10_PROTO p32ret fn_8000BD3C(p32arg);\n'
         '#else\nint fn_8000BD3C(int);\n#endif', 'struct GAnim* fn_8000BD3C(void*);')
    edit(path, 'typedef struct TexH { u32 flags; u8* x4; u8 pad8[0x44 - 8]; int x44; } TexH;\n\n', '')
    edit(path, '        o->x4c = fn_80006E1C();\n'
         '        ((TexH*)o->x4c)->x4 = a + 0x28;\n'
         '        ((TexH*)o->x4c)->flags |= 0xE021A000;\n'
         '        ((TexH*)o->x4c)->x44 = fn_8000BD3C(fn_800F4544(a, lbl_8036EF28));\n'
         '        fn_80006F20(o->x4c);',
         '        GActor* actor = fn_80006E1C();\n'
         '        o->x4c = actor;\n'
         '        actor->parent = reinterpret_cast<GActor*>(a + 0x28);\n'
         '        actor->flags |= 0xE021A000;\n'
         '        actor->x44 = reinterpret_cast<GRes44*>(fn_8000BD3C(fn_800F4544(a, lbl_8036EF28)));\n'
         '        fn_80006F20(actor);')
