"""Use native call contracts for the glyph wrapper and combat item mask."""

from native_call_overlay import Edit, GAME, automatic


def small_call_types_edits(edit: Edit) -> None:
    source = automatic('80077D18')
    edit(source, 'FE10_PROTO unsigned char * fn_80077524(void *, unsigned char *, void **, unsigned int *, unsigned int *, int *, ...);',
         'FE10_PROTO u8 *fn_80077524(void *, const u8 *, void **, u32 *, u32 *, int *);')
    edit(source, 's8 *arg0, s32 *arg1, s32 *arg2, s32 *arg3, s32 *arg4',
         'const u8 *arg0, void **arg1, u32 *arg2, u32 *arg3, int *arg4')
    edit(source, 'return fn_80077524(lbl_804CB598, arg0, arg1, arg2, arg3, arg4, arg2, arg1);',
         'return fn_80077524(lbl_804CB598, arg0, arg1, arg2, arg3, arg4);')

    source = automatic('800482F8')
    edit(source, '#include "game/auto/m2c_prelude.h"\n', '#include "game/auto/m2c_prelude.h"\n'
         '#include "combat_action_state.h"\n')
    edit(source, 'FE10_PROTO void fn_8010F598(unsigned char *);',
         'FE10_PROTO void fn_8010F598(volatile u8 *);')
    edit(source, '''void fn_800482F8(s8 *arg0, u8 *arg1) {
    M2C_FIELD(arg0, u8 *, 0x17) = (u8) *arg1;
    fn_8010F598(arg0 + 0x17);
}''', '''void fn_800482F8(CombatActionState *state, const u8 *mask) {
    state->pad17 = *mask;
    fn_8010F598(&state->pad17);
}''')

    source = automatic('801C7A04')
    edit(source, '''#if TARGET_PC
FE10_PROTO void fn_8003D234(void *);
FE10_PROTO unsigned char **fn_80044FD0(void *);
FE10_PROTO void fn_800453B4(char *, char);
FE10_PROTO void fn_800482F8(char *, unsigned char *);
FE10_PROTO void fn_8010F4F0(unsigned char *, void *);
#else
M2C_UNK fn_8003D234();
s32 * fn_80044FD0();
M2C_UNK fn_800453B4();
M2C_UNK fn_800482F8();
M2C_UNK fn_8010F4F0();
#endif
extern u8 lbl_803CA870[0x130];

void fn_801C7A04(void *arg0) {
    M2C_UNK sp8;

    fn_800453B4(lbl_803CA870, 0xA);
    fn_8010F4F0(&sp8, *fn_80044FD0(lbl_803CA870));
    fn_800482F8(lbl_803CA870, &sp8);
    fn_8003D234(arg0);
}''', '''#include "combat_action_state.h"

void fn_8003D234(void *);
struct Inv *fn_80044FD0(CombatActionState *);
void fn_800453B4(CombatActionState *, int);
void fn_8010F4F0(u8 *, void *);
extern CombatActionState lbl_803CA870;

void fn_801C7A04(void *proc) {
    u8 mask;
    CombatActionState *state = &lbl_803CA870;
    fn_800453B4(state, 0xA);
    fn_8010F4F0(&mask, fe10_combat_item_data(fn_80044FD0(state)));
    fn_800482F8(state, &mask);
    fn_8003D234(proc);
}''')
    source = automatic('801C9B80')
    edit(source, '#include "game/auto/m2c_prelude.h"\n', '#include "game/auto/m2c_prelude.h"\n'
         '#include "combat_action_state.h"\n')
    edit(source, 'FE10_PROTO void fn_800482F8(char *, unsigned char *);\n', '')
    edit(source, 'M2C_UNK fn_800482F8();\n', '')
    edit(source, 'extern u8 lbl_803CA870[0x130];', 'extern CombatActionState lbl_803CA870;')
    edit(source, '    s8 sp8;\n\n    sp8 = 0x43;\n    fn_800482F8(lbl_803CA870, &sp8);',
         '    const u8 mask = 0x43;\n    fn_800482F8(&lbl_803CA870, &mask);')

    source = GAME / 'rC_8004BE18/fn_800512D8.cpp'
    edit(source, 'extern "C" void fn_800482F8(UnitCmdState* st, Mask m);\n', '')
    edit(source, 'fn_800482F8(&lbl_803CA870, m);', 'fn_800482F8(&lbl_803CA870, &m.v);')
    edit(GAME / 'rF_8017F400/fn_801C6830.cpp', 'extern void fn_800482F8(void*, void*);\n', '')
