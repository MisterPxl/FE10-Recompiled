"""Share native map-action and battle-scene layouts at their call boundaries."""

from native_call_overlay import Edit, GAME, automatic


ACTION_HEADER = '#include "combat_action_state.h"'
PRELUDE = '#include "game/auto/m2c_prelude.h"'
STATE = 'extern CombatActionState lbl_803CA870;'
BATTLE_HEADER = '#include "battle_scene_state.h"'
RECONSTRUCTED_BATTLE = GAME / 'rB_8002E1C4/types.h'


def action_finish_edits(edit: Edit) -> None:
    finish = GAME / 'rT_80026898/fn_800466B4.cpp'
    edit(finish, '''struct Act2 {
    void* a;
    void* b;
    void* c;
    u8 kind;
    u8 padD;
    u8 bE;
    u8 padF[0x1C - 0xF];
    int x1C;
};\n''', '')
    edit(finish, 'Act2*', 'CombatActionState*')
    for field, replacement in (('kind', 'action'), ('x1C', 'f1c'), ('bE', 'itemIdx')):
        edit(finish, f'o->{field}', f'o->{replacement}')
    for token, replacement in (('a,', 'unit,'), ('a)', 'unit)'), ('b,', 'unit2,'), ('b)', 'unit2)'),
                               ('c)', 'carried)'), ('c =', 'carried =')):
        edit(finish, f'o->{token}', f'o->{replacement}')

    rescue = GAME / 'rB_8002E1C4/fn_80047164.cpp'
    edit(rescue, 'void fn_80047164(Act* q, void* proc)',
         'void fn_80047164(CombatActionState* q, void* proc)')
    edit(rescue, 'q->u1', 'q->unit')
    edit(rescue, 'q->u2', 'q->unit2')

    # The current candidate stores the carried unit at Wii +8 in cases 28 and 29.
    # The reference DOL has identical stores at 0x80045a40 and 0x80045a7c.
    start = GAME / 'rB_8002E1C4/equiv/fn_8004564C.cpp'
    edit(start, '*(Unit**)o->pad8 = f;', 'o->carried = f;')
    edit(start, 'Unit* f = o->unit->f8;', 'Unit* f = fe10_combat_unit_partner(o->unit);')
    edit(start, 'Unit* f = o->unit2->f8;', 'Unit* f = fe10_combat_unit_partner(o->unit2);')

    ai = automatic('801692E8')
    edit(ai, PRELUDE, PRELUDE + '\n' + ACTION_HEADER)
    edit(ai, 'FE10_PROTO void fn_800466B4(void *, void *);',
         'FE10_PROTO void fn_800466B4(CombatActionState *, void *);')
    edit(ai, 'M2C_UNK fn_80171188(s8 *);', 'void fn_80171188(struct Unit *);')
    edit(ai, 'extern u8 lbl_803CA870[0x130];', STATE)
    edit(ai, 'void fn_801692E8(s32 arg0)', 'void fn_801692E8(void *arg0)')
    edit(ai, 'fn_800466B4(lbl_803CA870, arg0);', 'fn_800466B4(&lbl_803CA870, arg0);')
    for offset, field in ((0, 'unit'), (4, 'unit2')):
        raw = f'M2C_FIELD(lbl_803CA870, s8 **, {offset})'
        edit(ai, f'((s8 *) {raw} != NULL)', f'(lbl_803CA870.{field} != NULL)')
        edit(ai, f'((s32) M2C_FIELD({raw}, s32 *, 0xEC) != 0)',
             f'(fe10_combat_unit_person(lbl_803CA870.{field}) != NULL)')
        edit(ai, raw, f'lbl_803CA870.{field}')

    inventory = GAME / 'rI_801DD7D4/fn_801F2228.cpp'
    include = '#include "game/rI_801DD7D4/types.h"'
    edit(inventory, include, include + '\n' + ACTION_HEADER)
    edit(inventory, 'extern u8 lbl_803CA870[];', STATE)
    edit(inventory, 'void fn_800466B4(void*, void*);', 'void fn_800466B4(CombatActionState*, void*);')
    edit(inventory, 'fn_800466B4(lbl_803CA870, o);', 'fn_800466B4(&lbl_803CA870, o);')
    edit(inventory, 'switch (lbl_803CA870[0xc])', 'switch (lbl_803CA870.action)')
    edit(inventory, '*(int*)(lbl_803CA870 + 4) = *(int*)lbl_803CA870;',
         'lbl_803CA870.unit2 = lbl_803CA870.unit;')
    edit(inventory, 'lbl_803CA870[0xe] = w->x50;', 'lbl_803CA870.item = (u8)w->x50;')
    edit(inventory, '*(int*)(lbl_803CA870 + 0x1c) = w->x50;', 'lbl_803CA870.f1c = w->x50;')
    edit(inventory, 'void* x74; int x78;', 'void* x74; p32arg x78;')
    edit(inventory, 'void (*f)(void*, void*), int k)', 'void (*f)(void*, void*), p32arg k)')
    edit(inventory, 'virtual int v34(int);', 'virtual int v34(p32arg);')
    edit(inventory, '*(int*)lbl_803CA870', 'FE10_PTRINT(lbl_803CA870.unit)')
    edit(inventory, 'int u;\n    s16 old;', 'p32arg u;\n    s16 old;')
    for name in ('fn_800453B4', 'fn_8004564C', 'fn_800451D4'):
        edit(inventory, f'{name}(lbl_803CA870,', f'{name}(&lbl_803CA870,')


def battle_layout_edits(edit: Edit) -> None:
    # Mirror the Unit prefix consumed by fn_801221E8, fn_80127134 and fn_80126EB0.
    edit(RECONSTRUCTED_BATTLE, '''    u8 pad000[0xec];
    struct JobData* xec;
    struct PersonData* xf0;
    u32 xf4;
    u8 padf8[0x108 - 0xf8];
    u32 x108;
    u32 x10c;''', '''    u8 pad000[0xe4];
    struct BUnit* prev;
    struct BUnit* next;
    struct JobData* xec;
    struct PersonData* xf0;
    u8* xf4;
    struct BUnit* xf8;
    u8 padfc[6];
    s8 x102, y103;
    u8 pad104[4];
    union {
        unsigned long long native_flags;
        struct { u32 x108, x10c; };
    };''')
    edit(RECONSTRUCTED_BATTLE, '''    s8 x118;
    u8 pad119[0x12c - 0x119];''', '''    s8 x118;
    u8 x119;
    u8 pad11a[0x12c - 0x11a];''')
    edit(RECONSTRUCTED_BATTLE, '    u8 pad2ec[0x3f0 - 0x2ec];', '''    u8 pad2ec[0x390 - 0x2ec];
    u8 u390[4];
    void* ptr[4];
    void* p3a4;
    u8 b3a8;
    void* p3ac;
    u8 tail3b0[0x3f0 - 0x3b0];''')
    edit(RECONSTRUCTED_BATTLE, '''    u8 xde0[0x15ec - 0xde0]; /* battle event/animation queue */
    u32 flags;               /* 0x15ec */''', '''    union {
        u8 xde0[0x15ec - 0xde0];
        struct {
            u8 log[0x15e4 - 0xde0];
            u8 f15e4;
            u8 pad15e5[3];
            int f15e8;
        };
    };
    union { u32 flags, f15ec; };
    u32 f15f0, f15f4;
    void* f15f8;
    s8 f15fc;
    u8 f15fd;
    u8 pad15fe[2];
    const char* f1600;
    union { u8 f1604; char s1604[0x20]; };
    char s1624[0x24];''')

    copy = GAME / 'rH_80112B48/fn_80127134.cpp'
    edit(copy, '    u32 e4, e8, ec, f0, f4, f8;', '    void *e4, *e8, *ec, *f0, *f4, *f8;')
    edit(copy, '    u32 w108, w10C;', '    union { u64 flags; struct { u32 w108, w10C; }; };')

    writers = GAME / 'rB_8002E1C4/fn_8002E1C4.c'
    edit(writers, '#include "game/rB_8002E1C4/types.h"',
         '#include "game/rB_8002E1C4/types.h"\n' + BATTLE_HEADER)
    edit(writers, '''typedef struct Holder {
    u8 pad[0xec];
    Obj4C8* xec;
    Obj5C4* xf0;
    u32 xf4;
} Holder;\n''', '')
    edit(writers, 'void fn_8002E738(Holder* h)', 'void fn_8002E738(BUnit* h)')
    edit(writers, 'h->xf0 = &lbl_803CA5C4;', 'h->xf0 = (struct PersonData*)&lbl_803CA5C4;')
    edit(writers, 'h->xec = &lbl_803CA4C8;', 'h->xec = (struct JobData*)&lbl_803CA4C8;')
    edit(writers, 'fn_8028C0D0(p->arr1bc, fn_80111C24, 0x28, 7)',
         'fn_8028C0D0(p->arr1bc, fn_80111C24, sizeof(Item), 7)')
    edit(writers, 'extern BattleState lbl_803C8E80;', '''extern BattleState lbl_803C8E80;

void* fe10_battle_slot(void* scene, unsigned int i)
{
    return &((BattleState*)scene)->u[i];
}

void* fe10_battle_live_unit(void* slot)
{
    return ((BUnit*)slot)->unit;
}

unsigned int fe10_battle_flags(const void* scene)
{
    return ((const BattleState*)scene)->flags;
}

const void* fe10_battle_actor_status(const void* slot)
{
    const BUnit* unit = ((const BUnit*)slot)->unit;
    return unit ? &unit->x110 : 0;
}

int fe10_battle_attack_speed(const void* slot)
{
    return ((const BUnit*)slot)->x448[2];
}

void* fe10_battle_actor_skills(void* slot)
{
    return ((BUnit*)slot)->unit->x12c;
}

int fe10_battle_slot_side(const void* slot)
{
    return ((const BUnit*)slot)->xf4[8];
}

int fe10_battle_slot_message(const void* slot)
{
    return ((const BUnit*)slot)->x47a;
}

int fe10_battle_slot_hp(const void* slot)
{
    return ((const BUnit*)slot)->x114;
}

void* fe10_battle_log(void* scene)
{
    return ((BattleState*)scene)->log;
}''')

    setup = GAME / 'rB_8002E1C4/fn_800269E4.cpp'
    edit(setup, '#include "game/rT_80026898/types.h"',
         '#include "game/rB_8002E1C4/types.h"\n#include "game/rH_80112B48/unit.h"')
    edit(setup, '''typedef struct BU {
    Unit u;
    u8 pad3f4[0x4a0 - 0x3f4];
} BU;
struct Battle {
    BU a;     /* 0x000 */
    BU b;     /* 0x4A0 */
    BU c;     /* 0x940 */
    u8 log[0x15e4 - 0xde0]; /* 0xDE0 */
    u8 f15e4;
    u8 pad15e5[3];
    int f15e8;
    u32 f15ec;
    u32 f15f0;
    u32 f15f4;
    u32 f15f8;
    s8 f15fc;
    u8 pad15fd[0x1604 - 0x15fd];
    u8 f1604;
};''', '''typedef BUnit BU;
typedef BattleState Battle;
typedef Item Slot;

typedef char BattleUnitPrefixSize[sizeof(Unit) == __builtin_offsetof(BUnit, unit) ? 1 : -1];
typedef char BattleSlotStride[sizeof(Inv) == sizeof(Item) ? 1 : -1];
#define CHECK_UNIT_FIELD(unit_field, battle_field) \\
    typedef char BattleField_##battle_field[ \\
        __builtin_offsetof(Unit, unit_field) == __builtin_offsetof(BUnit, battle_field) ? 1 : -1];
CHECK_UNIT_FIELD(person, xec)
CHECK_UNIT_FIELD(team, xf4)
CHECK_UNIT_FIELD(x, x102)
CHECK_UNIT_FIELD(flags108, x108)
CHECK_UNIT_FIELD(skills110, x110)
CHECK_UNIT_FIELD(hp, x114)
CHECK_UNIT_FIELD(skills, x12c)
CHECK_UNIT_FIELD(inv, arr1bc)
#undef CHECK_UNIT_FIELD''')
    edit(setup, '.u.u3f0', '.unit')
    edit(setup, '.u.x12c', '.x12c')
    edit(setup, '.u.x102', '.x102')
    edit(setup, '.u.y103', '.y103')
    edit(setup, '.u.f8', '.xf8')
    edit(setup, 'd->x102, d->y103', 'd->x, d->y')
    edit(setup, 'a->x102, a->y103', 'a->x, a->y')
    edit(setup, 'u->x102, u->y103', 'u->x, u->y')
    edit(setup, '*((u8*)&b->b + 0x119)', 'b->b.x119')
    for old, new in (('a', 0), ('b', 1), ('c', 2)):
        edit(setup, f'b->{old}', f'b->u[{new}]')

    status_window = GAME / 'rB_8002E1C4/fn_80033E9C.cpp'
    edit(status_window, '*(BUnit**)p->padf8', 'p->xf8')


def battle_lifecycle_edits(edit: Edit) -> None:
    lifecycle = GAME / 'rT_80026898/fn_80026950.cpp'
    edit(lifecycle, '#include "game/rT_80026898/types.h"', '#include "game/rB_8002E1C4/types.h"')
    edit(lifecycle, '''typedef struct BU {
    Unit u;
    u8 pad3f4[0x448 - 0x3f4];
    s16 f448;
    s16 f44a;
    u8 pad44c[0x492 - 0x44c];
    u8 f492;
    u8 pad493[0x4a0 - 0x493];
} BU;
typedef struct Battle {
    BU a;     /* 0x000 */
    BU b;     /* 0x4A0 */
    BU c;     /* 0x940 */
    u8 log[0x15e4 - 0xde0]; /* 0xDE0 */
    u8 f15e4;
    u8 pad15e5[3];
    int f15e8;
    u32 f15ec;
    u32 f15f0;
    u32 f15f4;
    u32 f15f8;
    s8 f15fc;
    u8 pad15fd[0x1604 - 0x15fd];
    u8 f1604;
} Battle;''', '''typedef BUnit BU;
typedef BattleState Battle;
typedef Item Slot;
struct Unit;''')
    edit(lifecycle, 'extern u8 lbl_803EC898[];', 'extern BattleState lbl_803C8E80;\nextern u8 lbl_803EC898[];')
    edit(lifecycle, 'int fn_8011F680(Unit*);', 'int fn_8011F680(BUnit*);')
    edit(lifecycle, 'a->f448 - d->f44a', 'a->x448[0] - d->x448[1]')
    edit(lifecycle, 'a->f492 = 1', 'a->x490[2] = 1')
    for old, new in (('s114', 'x114'), ('x102', 'x102'), ('y103', 'y103'), ('u3f0', 'unit'), ('f4', 'xf4')):
        edit(lifecycle, f'.u.{old}', f'.{new}')
    edit(lifecycle, '->u.s114', '->x114')
    for old, new in (('a', 0), ('b', 1)):
        edit(lifecycle, f'b->{old}', f'b->u[{new}]')
    edit(lifecycle, '(Battle*)lbl_803C8E80', '&lbl_803C8E80')
    edit(lifecycle, 'lbl_803C8E80[0x15ec]', 'lbl_803C8E80.flags')
    edit(lifecycle, 'lbl_803C8E80[0xc3]', 'lbl_803C8E80.u[0].pad000[0xc3]')

    first = automatic('8002C590')
    # Match the selectors to the same participants used by setup and writeback.
    edit(first, 's8 *fn_8002C590(s8 *arg0) {', '''#include "game/rB_8002E1C4/types.h"

BUnit *fn_8002C590(BattleState *arg0) {''')
    edit(first, PRELUDE + '\n', '')
    edit(first, 's32 temp_r4;', 'u32 temp_r4;')
    edit(first, '((s32) M2C_FIELD(arg0, s32 *, 0xEC) == 0) && ((s32) M2C_FIELD(arg0, s32 *, 0x58C) == 0)',
         'arg0->u[0].xec == NULL && arg0->u[1].xec == NULL')
    edit(first, 'M2C_FIELD(arg0, s32 *, 0x15EC)', 'arg0->flags')
    edit(first, 'arg0 + 0x4A0', '&arg0->u[1]')
    edit(first, 'fn_80030D84(arg0)', 'fn_80030D84(&arg0->u[0])')
    edit(first, 'return arg0;', 'return &arg0->u[0];')
    edit(first, 'NULL', '0')

    other = automatic('8002C648')
    edit(other, PRELUDE, '#include "game/rB_8002E1C4/types.h"')
    edit(other, '''#if TARGET_PC
FE10_PROTO int fn_80030D84(void *);
#else
s32 fn_80030D84();
#endif''', 'BUnit *fn_8002C590(BattleState *);')
    edit(other, '''s8 *fn_8002C648(s8 *arg0) {
    s32 temp_r4;
    s8 *var_r3;

    if (((s32) M2C_FIELD(arg0, s32 *, 0xEC) == 0) && ((s32) M2C_FIELD(arg0, s32 *, 0x58C) == 0)) {
        var_r3 = NULL;
    } else {
        temp_r4 = M2C_FIELD(arg0, s32 *, 0x15EC);
        if (temp_r4 & 0x100) {
            var_r3 = NULL;
        } else if (temp_r4 & 1) {
            if (fn_80030D84(arg0) != 0) {
                var_r3 = arg0;
            } else {
                var_r3 = NULL;
            }
        } else if (fn_80030D84(arg0 + 0x4A0) != 0) {
            var_r3 = arg0 + 0x4A0;
        } else if (fn_80030D84(arg0) != 0) {
            var_r3 = arg0;
        } else {
            var_r3 = NULL;
        }
    }
    if ((s32) var_r3 == 0) {
        return NULL;
    }
    if (var_r3 == arg0) {
        return arg0 + 0x4A0;
    }
    if (var_r3 == (s8 *) (arg0 + 0x4A0)) {
        return arg0;
    }
    return NULL;
}''', '''BUnit *fn_8002C648(BattleState *scene) {
    BUnit *slot = fn_8002C590(scene);
    if (slot == &scene->u[0]) return &scene->u[1];
    if (slot == &scene->u[1]) return &scene->u[0];
    return 0;
}''')

    transformed = automatic('8002C738')
    edit(transformed, PRELUDE, '#include "game/rB_8002E1C4/types.h"')
    edit(transformed, 'extern u8 lbl_803C8E80[0x1648];', 'extern BattleState lbl_803C8E80;')
    edit(transformed, 's8 *fn_8002C738(s8 *arg0)', 'BUnit *fn_8002C738(BattleState *arg0)')
    for index, offset in enumerate(('10C', '5AC')):
        edit(transformed, f'M2C_FIELD(arg0, s32 *, 0x{offset})', f'arg0->u[{index}].x10c')
    edit(transformed, 'M2C_FIELD(lbl_803C8E80, s32 *, 0x15EC)', 'lbl_803C8E80.flags')
    edit(transformed, 'return arg0 + 0x4A0;', 'return &arg0->u[1];')
    edit(transformed, 'return arg0;', 'return &arg0->u[0];')
    edit(transformed, 'NULL', '0')


def battle_reader_edits(edit: Edit) -> None:
    for address, index, offset in (('800477E8', 0, '3F0'), ('800478A4', 1, '890')):
        source = automatic(address)
        edit(source, PRELUDE, PRELUDE + '\n' + BATTLE_HEADER)
        edit(source, f'M2C_FIELD(lbl_803C8E80, s32 *, 0x{offset})',
             f'fe10_battle_live_unit(fe10_battle_slot(lbl_803C8E80, {index}))')

    reset_model = automatic('80049558')
    edit(reset_model, PRELUDE, PRELUDE + '\n' + BATTLE_HEADER)
    edit(reset_model, 'void fn_80049558(void) {' + '''
    M2C_UNK *var_r29;
    s32 var_r28;
    s32 t;

    fn_8002BCC4(lbl_803C8E80);
    var_r28 = 0;
    do {
        switch (var_r28) {                          /* irregular */
        case 0:
            var_r29 = lbl_803C8E80;
            break;
        case 1:
            var_r29 = lbl_803C8E80 + 0x4A0;
            break;
        case 2:
            var_r29 = lbl_803C8E80 + 0x940;
            break;
        default:
            var_r29 = NULL;
            break;
        }
        if ((fn_80030D84(var_r29) == 0) && ((t = M2C_FIELD(var_r29, s32 *, 0x3F0)) != 0)) {
            fn_80103D50(t, 0x10);
        }
        var_r28 += 1;
    } while (var_r28 < 2);
}''', '''void fn_80049558(void) {
    fn_8002BCC4(lbl_803C8E80);
    for (unsigned int i = 0; i < 2; ++i) {
        void *slot = fe10_battle_slot(lbl_803C8E80, i);
        if (fn_80030D84(slot) == 0) {
            void *unit = fe10_battle_live_unit(slot);
            if (unit != NULL) {
                fn_80103D50(unit, 0x10);
            }
        }
    }
}''')

    combat_notice = automatic('8004763C')
    edit(combat_notice, PRELUDE, PRELUDE + '\n' + BATTLE_HEADER)
    edit(combat_notice, 's8 ** fn_80030CF4();', 'void **fn_80030CF4(void *);')
    edit(combat_notice, 's32 fn_8004763C(s32 arg0)', 's32 fn_8004763C(void *arg0)')
    edit(combat_notice, 'M2C_UNK *temp_r5;', 'void *first = fe10_battle_slot(lbl_803C8E80, 0);\n    void *temp_r5;')
    edit(combat_notice, 'M2C_UNK *var_r30;', 'void *var_r30;')
    edit(combat_notice, 'lbl_803C8E80 + 0x4A0', 'fe10_battle_slot(lbl_803C8E80, 1)')
    edit(combat_notice, 'var_r30 = lbl_803C8E80;', 'var_r30 = first;')
    for raw, slot in (('lbl_803C8E80', 'first'), ('temp_r5', 'temp_r5')):
        edit(combat_notice, f'(s32) M2C_FIELD(M2C_FIELD({raw}, s8 **, 0xF4), u8 *, 8)',
             f'fe10_battle_slot_side({slot})')
        edit(combat_notice, f'(s32) M2C_FIELD({raw}, u8 *, 0x47A)', f'fe10_battle_slot_message({slot})')
    edit(combat_notice, 'M2C_FIELD(lbl_803C8E80, s32 *, 0x15EC)', 'fe10_battle_flags(lbl_803C8E80)')
    edit(combat_notice, '(s8) M2C_FIELD(var_r30, u8 *, 0x114)', 'fe10_battle_slot_hp(var_r30)')
    edit(combat_notice, 'M2C_FIELD(var_r30, s32 *, 0x3F0) + 0x12C', 'fe10_battle_actor_skills(var_r30)')
    edit(combat_notice, 'M2C_FIELD(var_r30, s32 *, 0x3F0)', 'fe10_battle_live_unit(var_r30)')

    finish = GAME / 'rT_80026898/fn_800466B4.cpp'
    edit(finish, '#include "game/rT_80026898/types.h"',
         '#include "game/rT_80026898/types.h"\n' + BATTLE_HEADER)
    edit(finish, '''static inline u8* section(int i) {
    switch (i) {
    case 0: return lbl_803C8E80;
    case 1: return lbl_803C8E80 + 0x4a0;
    case 2: return lbl_803C8E80 + 0x940;
    }
    return 0;
}''', '''static inline u8* section(int i) {
    return static_cast<u8*>(fe10_battle_slot(lbl_803C8E80, i));
}''')
    for slot in ('s', 'section(i)'):
        edit(finish, f'F({slot}, void*, 0x3F0)', f'fe10_battle_live_unit({slot})')
    edit(finish, 'F(lbl_803C8E80, u32, 0x15EC)', 'fe10_battle_flags(lbl_803C8E80)')

    scene_reset = automatic('8002697C')
    edit(scene_reset, PRELUDE + '''
#if TARGET_PC
FE10_PROTO void fn_80025FE0(char *);
#else
M2C_UNK fn_80025FE0();
#endif''', '#include "game/rB_8002E1C4/types.h"\nvoid fn_80025FE0(char *);')
    edit(scene_reset, 'M2C_UNK fn_8002E3D4(void *);', 'void fn_8002E3D4(BUnit *);')
    edit(scene_reset, 'void fn_8002697C(s8 *arg0)', 'void fn_8002697C(BattleState *arg0)')
    for original, index in (('arg0', 0), ('arg0 + 0x4A0', 1), ('arg0 + 0x940', 2)):
        edit(scene_reset, f'fn_8002E3D4({original})', f'fn_8002E3D4(&arg0->u[{index}])')
    edit(scene_reset, 'fn_80025FE0(arg0 + 0xDE0)', 'fn_80025FE0((char *)arg0->log)')
    for offset in ('15E8', '15EC', '15F0', '15F4', '15F8', '15FC', '1604'):
        typ = 's32' if offset not in ('15FC', '1604') else 's8'
        edit(scene_reset, f'M2C_FIELD(arg0, {typ} *, 0x{offset})', f'arg0->f{offset.lower()}')


def battle_startup_edits(edit: Edit) -> None:
    # lbl_8037A1B0 dispatches fn_80044A34 with the descriptor saved by fn_80044AF0.
    launcher = GAME / 'rT_80026898/fn_80044284.cpp'
    include = '#include "game/rT_80026898/types.h"'
    edit(launcher, include, include + '\n' + BATTLE_HEADER)
    edit(launcher, '*(void**)((u8*)fn_800811E4(lbl_8037A1B0, b) + 0x54) = a;',
         '((BattleStartupProc*)fn_800811E4(lbl_8037A1B0, b))->script = a;')
    edit(launcher, 'FE10_PROTO void fn_800310E4(p32arg, int, int, int);',
         'FE10_PROTO void fn_800310E4(const char*, u8, int, u32);')
    startup = automatic('80044A34')
    edit(startup, PRELUDE, PRELUDE + '\n' + BATTLE_HEADER)
    edit(startup, 's32 fn_8007857C();', 'u32 fn_8007857C(void);')
    edit(startup, 'FE10_PROTO int fn_800785FC(char *, unsigned int, ...);',
         'FE10_PROTO int fn_800785FC(const char *, unsigned int);')
    edit(startup, 'extern u8 lbl_80361684[0xbc];', 'extern char lbl_80361684[0xbc];')
    edit(startup, 'void fn_80044A34(s8 *arg0)', 'void fn_80044A34(BattleStartupProc *arg0)')
    edit(startup, 'fn_800785FC(lbl_80361684 + 0xA6, fn_8007857C(), lbl_80361684);',
         'fn_800785FC(lbl_80361684 + 0xA6, fn_8007857C());')
    edit(startup, 'M2C_FIELD(arg0, s32 *, 0x54)', 'arg0->script')


def battle_scene_edits(edit: Edit) -> None:
    action_finish_edits(edit)
    battle_layout_edits(edit)
    battle_lifecycle_edits(edit)
    battle_reader_edits(edit)
    battle_startup_edits(edit)
