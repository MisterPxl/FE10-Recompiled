"""Use the verified native argument types in engine commands and rendering."""

from native_call_overlay import Edit, GAME


REGION = GAME / 'rF_8017F400'
ACTOR_REGION = GAME / 'rA_800068A0'
REGION_TYPES = '#include "game/rF_8017F400/types.h"'
UNIT_TYPES = '#include "game/rH_80112B48/unit.h"'
BATTLE_TYPES = '#include "game/rB_8002E1C4/types.h"'
ACTION_STATE = '#include "combat_action_state.h"'
GQR = '#include "gekko_quantization.h"'


def results_screen_edits(edit: Edit) -> None:
    source = REGION / 'fn_801AF2A8.cpp'
    # Replace the whole suffix starting with the longest numbers. No runtime
    # value or coordinate type changes.
    for value in (406, 342, 294, 254, 248, 216, 184, 182, 144, 140, 112, 108, 96, 94, 80, 48, 44):
        edit(source, f'{value}f +', f'{value}.0f +')


def battle_item_edits(edit: Edit) -> None:
    source = REGION / 'fn_801C7A70.cpp'
    edit(source, REGION_TYPES, UNIT_TYPES + '\n' + BATTLE_TYPES + '\n' + ACTION_STATE)
    edit(source, 'return FALSE;', 'return 0;')
    edit(source, 'if (Check12() == FALSE)', 'if (!Check12())')
    edit(source, '''/* current actor state for event commands */
typedef struct ActState {
    u8* unit;  /* 0x00 */
    u8 pad4[0xC - 4];
    u8 xC;
    u8 xD;
    u8 xE;
    u8 padF[0x13 - 0xF];
    u8 x13;
    u8 x14;
} ActState;

typedef struct BattleSys {
    u8 pad[0x110];
    u8 x110[0x15EC - 0x110];
    u32 flags; /* 0x15EC */
} BattleSys;

extern ActState lbl_803CA870;
extern BattleSys lbl_803C8E80;''', '''extern CombatActionState lbl_803CA870;
extern BattleState lbl_803C8E80;''')
    edit(source, 'BattleSys*', 'BattleState*')
    for name in ('fn_8012A7B8', 'fn_801237EC', 'fn_801284C4', 'fn_801288D4'):
        edit(source, f'{name}(u8* u', f'{name}(Unit* u')
    edit(source, 'fn_80026CD8(BattleState* b, u8* u, int a)', 'fn_80026CD8(BattleState* b, Unit* u, int a)')
    edit(source, '''#if TARGET_PC
extern FE10_PROTO s8 fn_801C8858(p32arg);
#else
extern s8 fn_801C8858(int a);
#endif''', 'extern s32 fn_801C8858(void* item);')
    edit(source, '''#if TARGET_PC
extern FE10_PROTO int fn_8011B77C(u8* a, p32arg);
#else
extern int fn_8011B77C(u8* a, int b);
#endif''', 'extern BOOL fn_8011B77C(void* skills, void* id);')
    edit(source, '''#if TARGET_PC
extern FE10_PROTO p32ret fn_801038D0(u8* u, p32arg);
#else
extern u8 fn_801038D0(u8* u, int a);
#endif''', 'extern void* fn_801038D0(Unit* u, void* parent);')
    edit(source, 'u8 fn_801C827C(int a)', 'void* fn_801C827C(void* a)')
    for field, replacement in (('xC', 'action'), ('xE', 'itemIdx'), ('x13', 'x'), ('x14', 'y')):
        edit(source, f'lbl_803CA870.{field}', f'lbl_803CA870.{replacement}')
    edit(source, '(s8)lbl_803CA870.itemIdx', 'lbl_803CA870.itemIdx')
    edit(source, '*(s8*)&lbl_803CA870.itemIdx', 'lbl_803CA870.itemIdx')
    edit(source, '    u8 e;', '    s8 e;')
    edit(source, ', (s8)e,', ', e,')
    edit(source, 'lbl_803C8E80.x110', '&lbl_803C8E80.u[0].x110')
    edit(source, 'lbl_803CA870.unit + 0x110', 'lbl_803CA870.unit->skills110')
    for name in ('IsAbove', 'fn_801C7B4C', 'fn_801C7C1C', 'fn_801C7CF0', 'fn_801C7DC4',
                 'fn_801C7E98', 'fn_801C8028', 'fn_801C8208'):
        edit(source, f'{name}(u8* u)', f'{name}(Unit* u)')
    edit(source, '*(s8*)(u + 0x114)', 'u->hp')
    edit(source, 'u + 0x12C', 'u->skills')
    edit(source, 'u + 0x110', 'u->skills110')
    edit(source, '''typedef struct UBits {
    u8 pad[0x110];
    u16 x : 3;
} UBits;

BOOL fn_801C7F90(UBits* u) {
    return u->x != 0;
}''', '''BOOL fn_801C7F90(Unit* u) {
    u16 status;
    __builtin_memcpy(&status, u->skills110, sizeof(status));
    return (status & 0xE000) != 0;
}''')


def battle_item_effect_edits(edit: Edit) -> None:
    source = REGION / 'fn_801C6830.cpp'
    edit(source, REGION_TYPES, UNIT_TYPES + '\n' + BATTLE_TYPES + '\n' + ACTION_STATE)
    edit(source, 'extern "C" {', '''extern "C" {
void fe10_combat_unit_position(const Unit* unit, s8* x, s8* y) {
    *x = unit->x;
    *y = unit->y;
}''')
    edit(source, '''typedef struct ActState {
    u8* unit;  /* 0x00 */
    u8* x4;
    u8 pad8[0xC - 8];
    u8 xC;
    u8 xD;
    u8 xE;
    u8 padF[0x13 - 0xF];
    u8 x13;
    u8 x14;
    u8 x15, x16, x17;
    int x18;
} ActState;
extern ActState lbl_803CA870;
extern u8 lbl_803C8E80[0x1648];''', '''extern CombatActionState lbl_803CA870;
extern BattleState lbl_803C8E80;''')
    edit(source, 'extern u8* lbl_804CB810;\n', '')
    edit(source, '''#if TARGET_PC
extern FE10_PROTO BOOL fn_8011B77C(void*, p32arg);
#else
extern BOOL fn_8011B77C(void*, u32);
#endif''', 'extern BOOL fn_8011B77C(void* skills, void* id);')
    edit(source, 'extern void** fn_80044FD0(void*);', 'extern Inv* fn_80044FD0(CombatActionState*);')
    edit(source, '*fn_80044FD0(&lbl_803CA870)', 'fe10_combat_item_data(fn_80044FD0(&lbl_803CA870))')
    edit(source, 'extern int fn_801C8858(void*);', 'extern s32 fn_801C8858(void* item);')
    edit(source, '*(u32*)lbl_804CA504', 'lbl_804CA504')
    edit(source, 'lbl_803CA870.x4', 'lbl_803CA870.unit2')
    edit(source, 'lbl_803CA870.xE', 'lbl_803CA870.itemIdx')
    edit(source, '(s8)lbl_803CA870.itemIdx', 'lbl_803CA870.itemIdx')
    edit(source, '*(s8*)&lbl_803CA870.itemIdx', 'lbl_803CA870.itemIdx')
    edit(source, 'lbl_803CA870.x17', 'lbl_803CA870.pad17')
    edit(source, '''    u8* s = lbl_803CA870.unit2 + lbl_803CA870.x18 * 0x28;
    u8* it = *(u8**)(s + 0x1BC);
    u8 v;
    if (it) v = it[0x1B]; else v = 0;
    s[0x1C0] = v;''', '''    Inv* slot = fe10_combat_inventory_slot(lbl_803CA870.unit2, lbl_803CA870.f18);
    slot->uses = slot->item ? slot->item[0x1B] : 0;''')
    edit(source, 'lbl_803CA870.unit + 0x110', 'lbl_803CA870.unit->skills110')
    edit(source, '''static inline u8* UnitAt(int id) {
    u8 i = id;
    if (i) return lbl_804CB810 + (i - 1) * 0x3F0;
    return 0;
}
''', '')
    edit(source, 'UnitAt(i)', 'UnitGet(i)')
    edit(source, '    u8* u;', '    Unit* u;')
    edit(source, 'u8* u = lbl_803CA870.unit', 'Unit* u = lbl_803CA870.unit')
    edit(source, 'u8* a = lbl_803CA870.unit', 'Unit* a = lbl_803CA870.unit')
    edit(source, 'u8* u = UnitGet(i)', 'Unit* u = UnitGet(i)')
    edit(source, 'extern u8* fn_800CFB0C(void*);', 'extern Unit* fn_800CFB0C(void*);')
    edit(source, 'u8* t = fn_800CFB0C(', 'Unit* t = fn_800CFB0C(')
    edit(source, '*(s8*)(t + 0x114)', 't->hp')
    edit(source, '*(s8*)(u + 0x114)', 'u->hp')
    edit(source, '*(int*)(u + 0xEC) && m[*(u8*)(*(u8**)(u + 0xF4) + 8)]', 'u->person && m[u->team[8]]')
    edit(source, 'u + 0x110', 'u->skills110')
    for name in ('fn_801C8380', 'fn_801C7558', 'fn_801C7988', 'fn_801C7404'):
        edit(source, f'{name}(u8* u', f'{name}(Unit* u')
    edit(source, 'u[0x115]', 'u->exp115')
    edit(source, 'u[0x116]', 'u->u116')
    edit(source, 'u + 0x12C', 'u->skills')
    edit(source, '    *(s16*)(lbl_803CA870.unit2 + 0x37C) = fn_801072E4(lbl_803CA870.unit2);',
         '    s16 result = fn_801072E4(lbl_803CA870.unit2);\n'
         '    __builtin_memcpy(lbl_803CA870.unit2->pad348 + (0x37C - 0x348), &result, sizeof(result));')
    edit(source, 'lbl_803C8E80 + 0x5B0, lbl_803C8E80 + 0x4A0', '&lbl_803C8E80.u[1].x110, &lbl_803C8E80.u[1]')
    edit(source, 'lbl_803C8E80 + 0x110', '&lbl_803C8E80.u[0].x110')
    edit(source, '*(u32*)(lbl_803C8E80 + 0x15EC)', 'lbl_803C8E80.flags')
    edit(source, '(lbl_803C8E80,', '(&lbl_803C8E80,')
    edit(source, 'fn_8006C794(lbl_803C8E80)', 'fn_8006C794(&lbl_803C8E80)')
    edit(source, 'fn_801237EC(lbl_803C8E80)', 'fn_801237EC(&lbl_803C8E80.u[0])')


def status_history_edits(edit: Edit) -> None:
    source = GAME / 'rP_80105B04/fn_8010889C.cpp'
    edit(source, '#include "game/rP_80105B04/rp.h"', UNIT_TYPES)
    edit(source, '''    u16 f4 : 3;
    u16 f3 : 3;
    u16 f2 : 3;
    u16 f1 : 3;
    u16 f0 : 3;
    u16 lock : 1;
    u16 g3 : 2;
    u16 g2 : 2;
    u16 g1 : 2;
    u16 g0 : 2;
    u16 h1 : 3;
    u16 h0 : 3;
    u16 lo : 2;''', '''    // Retain the numeric masks used in the original explicit halfword readers.
    u16 lock : 1;
    u16 f0 : 3;
    u16 f1 : 3;
    u16 f2 : 3;
    u16 f3 : 3;
    u16 f4 : 3;
    u16 lo : 2;
    u16 h0 : 3;
    u16 h1 : 3;
    u16 g0 : 2;
    u16 g1 : 2;
    u16 g2 : 2;
    u16 g3 : 2;''')
    edit(source, '''struct Side { u8 pad[8]; u8 idx; };
struct UnitA { u8 pad[0xF4]; Side* side; };''', 'typedef Unit UnitA;')
    edit(source, 'u->side->idx', 'u->team[8]')


def exported_action_edits(edit: Edit) -> None:
    source = REGION / 'fn_801C93A0.c'
    edit(source, 'extern unsigned char lbl_803C8E80[5704];',
         ACTION_STATE + '\n'
         'extern struct BattleState lbl_803C8E80;\n'
         'extern void fn_80026C44(struct BattleState*, struct Unit*, struct Unit*);\n'
         'extern void fn_8002C0EC(struct BattleState*, signed char);\n'
         'extern void fn_8006C794(struct BattleState*);\n'
         'extern void fe10_combat_unit_position(const struct Unit*, signed char*, signed char*);')
    edit(source, 'extern unsigned char lbl_803CA870[304];', 'extern CombatActionState lbl_803CA870;')
    edit(source, 'extern unsigned char lbl_803CA870[];\n', '')
    edit(source, '''    unsigned char *a = lbl_803CA870;
    unsigned char *unit = *(unsigned char **)a;
    void *other = *(void **)(a + 4);
    signed char x = unit[0x102], y = unit[0x103];''', '''    struct Unit *unit = lbl_803CA870.unit;
    struct Unit *other = lbl_803CA870.unit2;
    signed char x, y;
    fe10_combat_unit_position(unit, &x, &y);''')
    edit(source, 'fn_80026C44(lbl_803C8E80, *(void **)a, *(void **)(a + 4))',
         'fn_80026C44(&lbl_803C8E80, unit, other)')
    edit(source, 'fn_8002C0EC(lbl_803C8E80, (signed char)a[0xe])',
         'fn_8002C0EC(&lbl_803C8E80, lbl_803CA870.itemIdx)')
    edit(source, 'fn_8006C794(lbl_803C8E80)', 'fn_8006C794(&lbl_803C8E80)')


def quantization_edits(edit: Edit) -> None:
    for name in ('fn_8000E974.c', 'fn_800158FC.cpp', 'fn_80017D6C.c', 'fn_80018888.cpp', 'fn_8001C904.cpp'):
        source = ACTOR_REGION / name
        header = '#include "game/rA_800068A0/types.h"'
        include = '#include "gekko_quantization.inc"' if name == 'fn_8000E974.c' else GQR
        edit(source, header, header + '\n' + include)
    for path, header in (
        ('rL_80133EB4/fn_80146BAC.cpp', '#include "game/rL_80133EB4/map3d.h"'),
        ('rN_8025EEF0/fn_8028A88C.cpp', '#include "game/rN_8025EEF0/calls.h"'),
    ):
        edit(GAME / path, header, header + '\n' + GQR)
    edit(GAME / 'rN_8025EEF0/fn_8028A88C.cpp', '__fabs(', '__builtin_fabsf(')


def engine_render_edits(edit: Edit) -> None:
    edit(REGION / 'fn_801846D0.cpp', 'const char* fn_8008DB4C(p32arg, int);',
         'const char* fn_8008DB4C(const BD*, int);')
    edit(REGION / 'fn_801CABAC.cpp', 'return (f32)__fabs(x);', 'return __builtin_fabsf(x);')
    for name, callback, rectangle in (
        ('fn_8018732C.cpp', 'fn_80186F8C', '&lbl_804CB920'),
        ('fn_801A88A4.cpp', 'fn_801A7D34', 'lbl_804CB970'),
        ('fn_801AA1CC.cpp', 'fn_801AA1B4', 'lbl_804CB998'),
    ):
        source = REGION / name
        edit(source, REGION_TYPES, REGION_TYPES + '\n#include "prim2d_node_scissor.h"')
        edit(source, 'extern FE10_PROTO void fn_8007E74C(ptr32<const void>, ptr32<const void>);\n', '')
        edit(source, f'fn_8007E74C({callback}, {rectangle});', f'fe10_prim2d_set_scissor_rect({rectangle});')


def engine_types_edits(edit: Edit) -> None:
    results_screen_edits(edit)
    battle_item_edits(edit)
    battle_item_effect_edits(edit)
    status_history_edits(edit)
    exported_action_edits(edit)
    quantization_edits(edit)
    engine_render_edits(edit)
