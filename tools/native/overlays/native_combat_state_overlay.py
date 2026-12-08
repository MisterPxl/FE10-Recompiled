"""Use the documented map-command fields in the native combat consumers."""

from native_call_overlay import Edit, GAME, automatic


STATE_HEADER = '#include "combat_action_state.h"'
BYTE_STATE = 'extern u8 lbl_803CA870[0x130];'
NATIVE_STATE = 'extern CombatActionState lbl_803CA870;'
ITEM_STATE = 'struct S870 { s32 a; u8 pad[10]; s8 b; u8 pad2[0x121]; };'
TWO_UNIT_STATE = 'struct S870 { s32 a; s32 b; u8 pad[6]; u8 c; u8 pad1[4]; s8 d; s8 e; u8 pad2[0x11a]; };'
STRUCT_STATE_DECL = 'extern struct S870 lbl_803CA870;'
PRELUDE = '#include "game/auto/m2c_prelude.h"'


def action_headers(edit: Edit) -> None:
    combat = GAME / 'rT_80026898/types.h'
    edit(combat, '''typedef struct CmdState {
    union {
        struct {
            struct Unit* unit;  /* 0x00 */
            struct Unit* unit2; /* 0x04 */
        };
        struct {
            struct Unit* unit;
            struct Unit* unit2;
        } pair;
    };
    u8 pad8[4];
    u8 action; /* 0x0C */
    u8 fd;     /* 0x0D */
    u8 item; /* 0x0E */
    u8 x0;   /* 0x0F */
    u8 y0;   /* 0x10 */
    u8 cx; /* 0x11 */
    u8 cy; /* 0x12 */
    u8 x;  /* 0x13 */
    u8 y;  /* 0x14 */
    u8 f15;  /* 0x15 */
    u8 f16;  /* 0x16 */
    u8 pad17;
    int f18; /* 0x18 */
    u8 pad1c[0x28 - 0x1c];
    u8 f28;  /* 0x28 */
    u8 pad29[0x30 - 0x29];
    char buf30[0x80]; /* 0x30 */
    char bufB0[0x80]; /* 0xB0 */
} CmdState;''', STATE_HEADER + '\ntypedef CombatActionState CmdState;')
    menus = GAME / 'rC_8004BE18/types.h'
    edit(menus, '''typedef struct Pos8 {
    u8 x;
    u8 y;
} Pos8;

/* Main battle-map unit-command state (lbl_803CA870, size 0x130). */
typedef struct UnitCmdState {
    Unit* unit;     /* 0x00 active unit */
    Unit* unit2;    /* 0x04 */
    u8 pad8[0xc - 0x8];
    u8 b0c;         /* 0x0C */
    u8 padd;
    s8 itemIdx;     /* 0x0E */
    u8 padf[0x11 - 0xf];
    s8 x11;         /* 0x11 */
    s8 y12;         /* 0x12 */
    struct Pos8 pos13; /* 0x13 */
    u8 pad15;
    s8 b16;         /* 0x16 */
    u8 pad17;
    int i18;        /* 0x18 */
    u8 pad1c[0x28 - 0x1c];
    u8 b28;         /* 0x28 */
    u8 pad29[0x130 - 0x29];
} UnitCmdState;''', STATE_HEADER + '\ntypedef CombatActionState UnitCmdState;')


def state(edit: Edit, address: str, original: str = BYTE_STATE):
    source = automatic(address)
    edit(source, PRELUDE, PRELUDE + '\n' + STATE_HEADER)
    edit(source, original, NATIVE_STATE)
    return source


def unit_access_edits(edit: Edit) -> None:
    inventory = GAME / 'rH_80112B48/fn_8012A7B8.cpp'
    edit(inventory, '#include "game/rH_80112B48/unit.h"',
         '#include "game/rH_80112B48/unit.h"\n' + STATE_HEADER)
    edit(inventory, 'BOOL fn_8012A7B8(Unit* u, int i) {',
         'extern "C" void* fn_800CFC50(void* layer, signed char x, signed char y, unsigned char unit, void* entry);\n'
         'Inv* fe10_combat_inventory_slot(Unit* unit, int item) { return &unit->inv[item]; }\n'
         'void* fe10_combat_item_data(Inv* slot) { return slot->item; }\n'
         'void* fe10_combat_unit_person(Unit* unit) { return unit->person; }\n'
         'Unit* fe10_combat_unit_partner(Unit* unit) { return (Unit*)unit->actor; }\n'
         'void fe10_combat_mark_target(void* layer, Unit* unit) {\n'
         '    fn_800CFC50(layer, unit->x, unit->y, unit->padFC, 0);\n'
         '}\n\n'
         'BOOL fn_8012A7B8(Unit* u, int i) {')
    choose = automatic('80044FD0')
    edit(choose, '#pragma use_lmw_stmw on', STATE_HEADER + '\n#pragma use_lmw_stmw on')
    edit(choose, 'u8 *fn_80044FD0(s8 *arg0) {\n'
         '    return M2C_FIELD(arg0, u8 **, 0) + M2C_FIELD(arg0, s8 *, 0xE) * 0x28 + 0x1BC;',
         'struct Inv *fn_80044FD0(CombatActionState *arg0) {\n'
         '    return fe10_combat_inventory_slot(arg0->unit, arg0->itemIdx);')

    action = automatic('800453B4')
    edit(action, PRELUDE, PRELUDE + '\n' + STATE_HEADER)
    edit(action, 'void fn_800453B4(s8 *arg0, s8 arg1)', 'void fn_800453B4(CombatActionState *arg0, int arg1)')
    edit(action, 'M2C_FIELD(arg0, s8 *, 0xC) = arg1;', 'arg0->action = (u8)arg1;')
    edit(action, '(s8) M2C_FIELD(arg0, u8 *, 0x16)', 'arg0->f16')
    edit(action, 'M2C_FIELD(arg0, s8 *, 0xD) = arg1;', 'arg0->fd = (u8)arg1;')


def action_reader_edits(edit: Edit) -> None:
    choice = state(edit, '80047A80')
    edit(choice, 'void fn_80047A80(s32 arg0)', 'void fn_80047A80(void *arg0)')
    edit(choice, '    fn_80111A0C(M2C_FIELD(lbl_803CA870, s32 *, 0), M2C_FIELD((M2C_FIELD(lbl_803CA870, s32 *, 0) + ((s8) M2C_FIELD(lbl_803CA870, u8 *, 0xE) * 0x28)), s32 *, 0x1BC), arg0);',
         '    struct Inv *slot = fe10_combat_inventory_slot(lbl_803CA870.unit, lbl_803CA870.itemIdx);\n'
         '    fn_80111A0C(lbl_803CA870.unit, fe10_combat_item_data(slot), arg0);')

    tile = state(edit, '80044C64')
    edit(tile, '(s8 *) M2C_FIELD(lbl_803CA870, s8 **, 4) != NULL', 'lbl_803CA870.unit2 != NULL')
    edit(tile, 'M2C_FIELD(M2C_FIELD(lbl_803CA870, s8 **, 4), s32 *, 0xEC)',
         'fe10_combat_unit_person(lbl_803CA870.unit2)')
    for offset, field in (('13', 'x'), ('14', 'y')):
        edit(tile, f'M2C_FIELD(lbl_803CA870, u8 *, 0x{offset})', f'lbl_803CA870.{field}')

    rewind = automatic('80045548')
    edit(rewind, PRELUDE, PRELUDE + '\n' + STATE_HEADER)
    edit(rewind, 'void fn_80045548(s8 *arg0)', 'void fn_80045548(CombatActionState *arg0)')
    edit(rewind, 'M2C_FIELD(arg0, s32 *, 0)', 'arg0->unit')
    edit(rewind, 'M2C_FIELD(arg0, u8 *, 0xF)', 'arg0->x0')
    edit(rewind, 'M2C_FIELD(arg0, u8 *, 0x10)', 'arg0->y0')

    shove = state(edit, '800472BC')
    edit(shove, 'void fn_800472BC(s32 arg0)', 'void fn_800472BC(void *arg0)')
    edit(shove, 's32 temp_r29;', 'struct Unit *temp_r29;')
    edit(shove, 'M2C_FIELD(M2C_FIELD(lbl_803CA870, s8 **, 0), s32 *, 0xF8)',
         'fe10_combat_unit_partner(lbl_803CA870.unit)')
    edit(shove, 'M2C_FIELD(lbl_803CA870, s32 *, 4) = temp_r29;', 'lbl_803CA870.unit2 = temp_r29;')
    edit(shove, 'M2C_FIELD(lbl_803CA870, s8 **, 0)', 'lbl_803CA870.unit')
    edit(shove, 'fn_801036D0(s8*, void *, s32, s32, void *);',
         'fn_801036D0(void*, void *, s32, s32, void *);')
    for offset, field in (('13', 'x'), ('14', 'y')):
        edit(shove, f'M2C_FIELD(lbl_803CA870, u8 *, 0x{offset})', f'lbl_803CA870.{field}')
        edit(shove, f'M2C_FIELD(lbl_803CA870, s8 *, 0x{offset})', f'(s8)lbl_803CA870.{field}')

    for name in ('80049EEC', '801C7068', '801C85D0', '801C92D0', '801C971C', '801C9980', '801C9E0C'):
        source = state(edit, name)
        edit(source, 'M2C_FIELD(lbl_803CA870, s32 *, 0)', 'lbl_803CA870.unit')
        index_type = 's8' if name == '801C7068' else 'u8'
        edit(source, f'M2C_FIELD(lbl_803CA870, {index_type} *, 0xE)', 'lbl_803CA870.itemIdx')
        if name in ('80049EEC', '801C92D0'):
            edit(source, 'M2C_FIELD(lbl_803CA870, s32 *, 4)', 'lbl_803CA870.unit2')
        if name in ('801C85D0', '801C971C'):
            for offset, field in (('13', 'x'), ('14', 'y')):
                edit(source, f'M2C_FIELD(lbl_803CA870, u8 *, 0x{offset})', f'lbl_803CA870.{field}')
                if name == '801C971C':
                    edit(source, f'M2C_FIELD(lbl_803CA870, s8 *, 0x{offset})', f'(s8)lbl_803CA870.{field}')

    start = automatic('80049EEC')
    edit(start, 'void fn_80049EEC(s32 arg0, s32 arg1) {',
         'void fn_80049EEC(void *unused, void *parent) {\n    (void)unused;')
    edit(start, 'fn_80081194(lbl_8037AF80, arg1);', 'fn_80081194(lbl_8037AF80, parent);')
    transition = state(edit, '801C83F0')
    edit(transition, 'fn_80049EEC(int, int);', 'fn_80049EEC(void*, void*);')
    edit(transition, 'fn_800453B4(char *, char);', 'fn_800453B4(void *, int);')
    edit(transition, 's32 fn_801C83F0(s32 arg0)', 's32 fn_801C83F0(void *arg0)')
    edit(transition, '(lbl_803CA870,', '(&lbl_803CA870,')
    edit(automatic('801C7068'), 's32 temp_r31;\n    s32 a;', 'struct Unit *temp_r31;\n    s32 a;')

    for name in ('801C7378', '801C74B4'):
        source = state(edit, name, ITEM_STATE + '\n' + STRUCT_STATE_DECL)
        edit(source, 'lbl_803CA870.b', 'lbl_803CA870.itemIdx')
        edit(source, 'lbl_803CA870.a', 'lbl_803CA870.unit')
    edit(automatic('801C74B4'), 's32 temp_r30;', 'struct Unit *temp_r30;')

    for name in ('801C94C8', '801C9BC8'):
        source = state(edit, name, TWO_UNIT_STATE + '\n' + STRUCT_STATE_DECL)
        for field, replacement in (('a', 'lbl_803CA870.unit'), ('c', 'lbl_803CA870.itemIdx'),
                                   ('d', '(s8)lbl_803CA870.x'), ('e', '(s8)lbl_803CA870.y')):
            edit(source, f'lbl_803CA870.{field}', replacement)
        if name == '801C94C8':
            edit(source, 'lbl_803CA870.b', 'lbl_803CA870.unit2')
            edit(source, 'M2C_FIELD(&lbl_803CA870, u8 *, 0x14)', 'lbl_803CA870.y')

    for name in ('801C92D0', '801C9980', '801C7378', '801C74B4'):
        source = automatic(name)
        edit(source, 'unsigned char **fn_80044FD0(void *);',
             'struct Inv *fn_80044FD0(CombatActionState *);')
        if name in ('801C92D0', '801C9980'):
            edit(source, '*fn_80044FD0(lbl_803CA870)',
                 'fe10_combat_item_data(fn_80044FD0(&lbl_803CA870))')
        else:
            edit(source, '*fn_80044FD0(&lbl_803CA870)',
                 'fe10_combat_item_data(fn_80044FD0(&lbl_803CA870))')

    target = state(edit, '80204334')
    edit(target, 'M2C_FIELD(lbl_803CA870, s32 *, 4)', 'lbl_803CA870.unit2')
    trade = state(edit, '801FD518', 'struct S870 { s32 a; u8 pad[0x12c]; };\n' + STRUCT_STATE_DECL)
    edit(trade, 's32 temp_r31;', 'struct Unit *temp_r31;')
    edit(trade, 'lbl_803CA870.a', 'lbl_803CA870.unit')
    sale = state(edit, '801FD690', 'extern s32 lbl_803CA870[0x40];')
    edit(sale, 'lbl_803CA870[0]', 'lbl_803CA870.unit')


def action_region_edits(edit: Edit) -> None:
    # The AI names the cursor x/y and the target x2/y2.
    ai = GAME / 'rM_8014C9F8/ai.h'
    edit(ai, 'struct AiAct {\n    Unit* unit;  /* 0x00 */\n    u8 pad4[8];',
         'struct AiAct {\n    Unit* unit;\n    Unit* unit2;\n    u8 pad8[4];')

    for address in ('800677E4', '800679EC', '80067EE8', '80067FE8'):
        source = GAME / f'rO_80065D64/fn_{address}.cpp'
        edit(source, 'struct MoveState { Unit* unit; u8 pad4[0x11]; u8 f15; s8 f16; };',
             STATE_HEADER + '\ntypedef CombatActionState MoveState;')

    for address, original, members in (
        ('800532F8', 'MU* p0; u8 pad4[8]; u8 bc; u8 p[8]; s8 b15; u8 p16[0x12]; u8 b28;',
         (('p0', '(MU*)lbl_803CA870.unit'), ('bc', 'lbl_803CA870.action'), ('b28', 'lbl_803CA870.f28'))),
        ('80053578', 'MU* p0; u8 pad4[8]; u8 bc; u8 p[8]; u8 b15; u8 p16[0x12]; u8 b28;',
         (('p0', '(MU*)lbl_803CA870.unit'), ('bc', 'lbl_803CA870.action'), ('b15', 'lbl_803CA870.f15'))),
        ('80053704', 'MU* p0; u8 pad4[0xd]; s8 b11; s8 b12;',
         (('p0', '(MU*)lbl_803CA870.unit'), ('b11', 'lbl_803CA870.x11'), ('b12', 'lbl_803CA870.y12'))),
        ('80052FC8', 'MU* p0; u8 pad4[0x12]; s8 b16;',
         (('p0', '(MU*)lbl_803CA870.unit'), ('b16', 'lbl_803CA870.b16'))),
        ('80055FB8', 'AUnit* p0; u8 pad4[8]; u8 bc; u8 pad[4]; s8 b11; s8 b12; u8 p13[3]; s8 b16; u8 p17; int x18; int x1c; int x20;',
         (('p0', '(AUnit*)lbl_803CA870.unit'), ('b11', 'lbl_803CA870.x11'), ('b12', 'lbl_803CA870.y12'),
          ('x18', 'lbl_803CA870.f18'), ('bc', 'lbl_803CA870.action'))),
    ):
        source = GAME / f'rC2_8005259C/fn_{address}.cpp'
        edit(source, f'struct Ctx {{ {original} }};', STATE_HEADER + '\ntypedef CombatActionState Ctx;')
        for field, replacement in members:
            edit(source, f'lbl_803CA870.{field}', replacement)

    scene = GAME / 'rE_800E5DE4/fn_800ECCCC.c'
    edit(scene, 'typedef struct Cfg { u8 pad[0x13]; s8 x; s8 y; } Cfg;\nextern Cfg lbl_803CA870;',
         STATE_HEADER + '\n' + NATIVE_STATE)
    edit(scene, 'Cfg* c = &lbl_803CA870;\n            p->v3C = fn_80135800(g, c->x, c->y, 0x1000, 0x10);',
         'p->v3C = fn_80135800(g, (s8)lbl_803CA870.x, (s8)lbl_803CA870.y, 0x1000, 0x10);')

    mark_range = GAME / 'rB_8002E1C4/fn_8003B8EC.c'
    edit(mark_range, 'typedef struct RangeState { MapUnit* unit; u32 x4; u8 pad[0x130 - 8]; } RangeState;\n'
         'extern RangeState lbl_803CA870;\nint fn_8009FF74(RangeState* s);',
         STATE_HEADER + '\n' + NATIVE_STATE + '\nint fn_8009FF74(void);')
    edit(mark_range, 'lbl_803CA870.x4 = (u32)t;', 'lbl_803CA870.unit2 = (struct Unit*)t;')
    edit(mark_range, 'fn_8009FF74(&lbl_803CA870)', 'fn_8009FF74()')
    edit(mark_range, 'if (fn_8009FF74() == 0) return;\n    markT(t, 0);',
         'if (fn_8009FF74() == 0) return;\n    fe10_combat_mark_target(lbl_803E7320, (struct Unit*)t);')

    read_range = GAME / 'rB_8002E1C4/fn_8003D5D8.c'
    edit(read_range, 'typedef struct RangeState { MapUnit* unit; u32 x4; u8 pad[0x130 - 8]; } RangeState;',
         'typedef struct RangeState { MapUnit* unit; MapUnit* unit2; } RangeState;')
    edit(read_range, '(void*)lbl_803CA870.x4', 'lbl_803CA870.unit2')
    clear_range = GAME / 'rB_8002E1C4/fn_8003A1FC.c'
    edit(clear_range, 'typedef struct RangeState { u32 x0; u32 x4; u8 pad[0x130 - 8]; } RangeState;\n'
         'extern RangeState lbl_803CA870;', STATE_HEADER + '\n' + NATIVE_STATE)
    edit(clear_range, 'lbl_803CA870.x4 = 0;', 'lbl_803CA870.unit2 = 0;')

    ai_mark_range = state(edit, '801728C8')
    edit(ai_mark_range, 'FE10_PROTO void * fn_800CFC50(void *, char, char, unsigned char, void *);\n', '')
    edit(ai_mark_range, 'FE10_PROTO s32 fn_8011EF14(void *, void *);',
         'FE10_PROTO s32 fn_8011EF14(struct Unit *, struct Unit *);')
    edit(ai_mark_range, 'void fn_801728C8(s8 *arg0, s8 *arg1)', 'void fn_801728C8(CombatUnitVisitor *arg0, struct Unit *arg1)')
    edit(ai_mark_range, 'fn_8011EF14(M2C_FIELD(arg0, s32 *, 4), arg1)', 'fn_8011EF14(arg0->unit, arg1)')
    edit(ai_mark_range, 'M2C_FIELD(lbl_803CA870, s8 **, 4) = arg1;', 'lbl_803CA870.unit2 = arg1;')
    edit(ai_mark_range, 's32 fn_8009FF74();', 's32 fn_8009FF74(void);')
    edit(ai_mark_range, 'fn_8009FF74(lbl_803CA870)', 'fn_8009FF74()')
    edit(ai_mark_range, 'fn_800CFC50(lbl_803E7320, (s8) M2C_FIELD(arg1, u8 *, 0x102), (s8) M2C_FIELD(arg1, u8 *, 0x103), M2C_FIELD(arg1, u8 *, 0xFC), 0);',
         'fe10_combat_mark_target(lbl_803E7320, arg1);')

    # The Wii vtables of the callbacks identify the matching visitor creators.
    visit_unit = GAME / 'rQ_80163178/fn_8016CF78.cpp'
    common = '#include "game/rQ_80163178/common.h"'
    edit(visit_unit, common, common + '\n' + STATE_HEADER)
    edit(visit_unit, 'struct G { void* vt; Unit* u; };\n    G f;\n    G* pf = &f;',
         'CombatUnitVisitor f;\n    CombatUnitVisitor* pf = &f;')
    edit(visit_unit, 'pf->u = u;', 'pf->unit = u;')
    visit_tile = automatic('80172B18')
    edit(visit_tile, PRELUDE, PRELUDE + '\n' + STATE_HEADER)
    edit(visit_tile, 'FE10_PROTO int fn_80129A8C(void *);', 'FE10_PROTO int fn_80129A8C(struct Unit *);')
    edit(visit_tile, 'void fn_80172B18(s8 *arg0, s8 arg1, s8 arg2)',
         'void fn_80172B18(CombatTileVisitor *arg0, s8 arg1, s8 arg2)')
    edit(visit_tile, 's32 temp_r31;\n    s32 var_r0;', 'struct Unit *temp_r31;\n    s32 var_r0;')
    edit(visit_tile, 'M2C_FIELD(arg0, u8 *, 8)', 'arg0->flags')
    edit(visit_tile, 'M2C_FIELD(arg0, s32 *, 4)', 'arg0->unit')
    edit(visit_tile, 'fn_80129A8C(temp_r31) >> 0x1FU', '(u32)fn_80129A8C(temp_r31) >> 0x1FU')

    # Range menus use the same cursor coordinates and item byte as map commands.
    range_menu = GAME / 'rB_8002E1C4/statefn.h'
    edit(range_menu, '    u32 x4;\n    u8 pad8[6];',
         '    MapUnit* unit2;\n    u8 pad8[4];\n    u8 action;\n    u8 padd;')
    drawer = GAME / 'rB_8002E1C4/fn_800418C8.c'
    edit(drawer, 'void* unit; u32 x4;', 'void* unit; void* unit2;')
    read_action = GAME / 'rB_8002E1C4/fn_8003F6BC.c'
    edit(read_action, '((u8*)&lbl_803CA870)[0xc]', 'lbl_803CA870.action')


def combat_state_edits(edit: Edit) -> None:
    action_headers(edit)
    unit_access_edits(edit)
    action_reader_edits(edit)
    action_region_edits(edit)
