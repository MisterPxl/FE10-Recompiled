"""Bind the remaining battle rules to the shared participants and terrain records."""

from native_call_overlay import Edit, GAME, automatic


def battle_terrain_edits(edit: Edit) -> None:
    strike_count_edits(edit)
    terrain_edits(edit)


def strike_count_edits(edit: Edit) -> None:
    source = automatic('8002C774')
    header = '#include "game/auto/m2c_prelude.h"'
    edit(source, header, header + '\n#include "battle_scene_state.h"\n'
         '#include "game/rB_8002E1C4/types.h"')
    edit(source, 's32 * fn_80030CB4();', 'Item *fn_80030CB4(BUnit *);')
    edit(source, 'FE10_PROTO int fn_8010931C(void *);', 'FE10_PROTO int fn_8010931C(const void *);')
    edit(source, 's8 * fn_801116B8(s32 *);', 's8 *fn_801116B8(Item *);')
    edit(source, 's32 fn_8002C774(s8 *arg0, s8 *arg1, s8 *arg2) {\n    s32 temp_r3;',
         's32 fn_8002C774(const BattleState *arg0, BUnit *arg1, const BUnit *arg2) {\n'
         '    const void *status;\n    Item *weapon = fn_80030CB4(arg1);')
    edit(source, 'if ((s32) *fn_80030CB4(arg1) == 0)', 'if (weapon->data == NULL)')
    edit(source, '''    temp_r3 = M2C_FIELD(arg1, s32 *, 0x3F0);
    if ((temp_r3 != 0) && (fn_8010931C(temp_r3 + 0x110) != 0)) {''',
         '''    status = fe10_battle_actor_status(arg1);
    if (status != NULL && fn_8010931C(status) != 0) {''')
    edit(source, 'fn_801116B8(fn_80030CB4(arg1))', 'fn_801116B8(weapon)')
    edit(source, 'M2C_FIELD(arg0, s32 *, 0x15EC)', 'fe10_battle_flags(arg0)')
    edit(source, '((s16) M2C_FIELD(arg1, s16 *, 0x44C) >= (s32) (M2C_FIELD(arg2, s16 *, 0x44C) + 4))',
         '(fe10_battle_attack_speed(arg1) >= fe10_battle_attack_speed(arg2) + 4)')


def terrain_edits(edit: Edit) -> None:
    source = GAME / 'rB_8002E1C4/fn_8002CEB0.cpp'
    edit(source, '#include "game/rB_8002E1C4/battle.h"',
         '#include "game/rB_8002E1C4/types.h"\n\n'
         'typedef BUnit BU;\ntypedef BattleState Battle;\ntypedef Item Slot;\n'
         'typedef int BOOL;')
    edit(source, 'struct Terr { u8 pad[8]; u8* x8; };', '')
    edit(source, 'Terr* fn_801181E8(MapS* m, s8 x, s8 y);', 'u8* fn_801181E8(MapS* m, s8 x, s8 y);')
    edit(source, '''#if TARGET_PC
FE10_PROTO const char* fn_8011D3A4(p32arg, char* s);
#else
const char* fn_8011D3A4(u32 k, char* s);
#endif''', 'const char* fn_8011D3A4(const void* terrain, const char* variant);')
    edit(source, '''    if (b->f15ec & 1) b->f15f8 = *(u32*)((u8*)&b->a + 0x460);
    else b->f15f8 = *(u32*)((u8*)&b->b + 0x460);''',
         '    b->f15f8 = b->u[(b->f15ec & 1) ? 0 : 1].x460;')
    for old, new in (('b->a.u.', 'b->u[0].'), ('b->b.u.', 'b->u[1].'),
                     ('&b->a', '&b->u[0]'), ('&b->b', '&b->u[1]')):
        edit(source, old, new)
    edit(source, '''                Terr* t = fn_801181E8(M, x, y);
                if (t->x8[7] & 0x20) {
                    b->f15f8 = (u32)t;''', '''                u8* t = fn_801181E8(M, x, y);
                const u8* properties = (const u8*)fe10_p32(fe10_ld32(t + 8));
                if (properties[7] & 0x20) {
                    b->f15f8 = t;''')
    edit(source, 'b->f1600 = fn_800689D4(&b->u[0], &b->u[1]);',
         'b->f1600 = (const char*)fe10_p32(fn_800689D4(&b->u[0], &b->u[1]));')

    lookup = GAME / 'rH_80112B48/fn_8011D3A4.cpp'
    edit(lookup, '''#if TARGET_PC
extern FE10_PROTO ptr32<char> fn_80109A88(u8**);
#else
extern char* fn_80109A88(u8**);
#endif''', 'extern u32 fn_80109A88(u8**);')
    edit(lookup, 'char* fn_8011D3A4(char** t, const char* s)', 'const char* fn_8011D3A4(const void* t, const char* s)')
    edit(lookup, 'SH((const u8*)*t)', 'SH((const u8*)fe10_p32(fe10_ld32(t)))')
    edit(lookup, 'fn_80291188(fn_80109A88(&q1), s)', 'fn_80291188((const char*)fe10_p32(fn_80109A88(&q1)), s)')
    edit(lookup, 'return fn_80109A88(&p);', 'return (const char*)fe10_p32(fn_80109A88(&p));')

    music = GAME / 'rO_80065D64/fn_800677E4.cpp'
    edit(music, '''    u32* t = fn_80077064(lbl_803621D0 + 0x3C);
    BattleBgmEnt* e = (BattleBgmEnt*)(t + 1);
    u32 n = *t;
    u32 i;
    for (i = 0; i < n; i++, e++) {
        if (fn_80068638(e, a, b)) {
            break;
        }
    }
    return e->result;''', '''    const u8* table = (const u8*)fn_80077064(lbl_803621D0 + 0x3C);
    const u8* row = table + 4;
    u32 n = fe10_ld32(table);
    for (u32 i = 0; i < n; i++, row += 0x1C) {
        BattleBgmEnt entry = {
            fe10_ld32(row),
            (char*)fe10_p32(fe10_ld32(row + 4)),
            (char*)fe10_p32(fe10_ld32(row + 8)),
            (char*)fe10_p32(fe10_ld32(row + 0xC)),
            (char*)fe10_p32(fe10_ld32(row + 0x10)),
            row[0x14], row[0x15], row[0x16], row[0x17], row[0x18], row[0x19]
        };
        if (fn_80068638(&entry, a, b)) return entry.result;
    }
    return fe10_ld32(row);''')
