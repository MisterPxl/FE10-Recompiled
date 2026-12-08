"""Run native and big-endian Wii Proc scripts through the same command handlers."""

from native_call_overlay import Edit, GAME, automatic


PROC = GAME / 'rJ_800799AC'
SCHEDULER_INCLUDE = '#include "game/rJ_800799AC/proc.h"'
SCRIPT_INCLUDE = '#include "proc_script.h"'
M2C_INCLUDE = '#include "game/auto/m2c_prelude.h"'

# Native command order follows lbl_80380FB0 and lbl_80381058 in the Wii DOL.
BASE = ('85FC4', '86764', '86784', '867A4', '867C0', '867DC', '867F8', '86818',
        '8707C', '87858', '87870', '878AC', '878CC', '87928', '879A0', '879C0',
        '879F8', '87AA0', '87B48', '87B60', '87B9C', '87BF4', '87C4C', '87C70',
        '87C94', '87CB0', '87CD8', '87CF4', '87D14', '87D5C', '87DCC', '87E1C',
        '87F78', '88738', '887F8', '88800', '88838', '88948', '891E4', '892F4', '89314')
GROUP1 = ('894B0', '89558', '8956C', '895D0', '8961C', '89668', '896BC',
          '89504', '896F8', '89744', '897AC', '89814', '8987C', '898B4', '898EC',
          '89924', '89970', '899BC', '899E8', '89A34', '89A58')


def proc_group_edits(edit: Edit) -> None:
    script_storage_edits(edit)
    group1_edits(edit)
    camera_display_edits(edit)
    prim2d_before_draw_edits(edit)
    battle_equipment_edits(edit)


def command_table(name: str, symbols: tuple[str, ...]) -> str:
    commands = [f'fn_800{symbol}' for symbol in symbols]
    declarations = ''.join(f'int {command}(Proc*);\n' for command in commands)
    rows = (', '.join(commands[index:index + 5]) for index in range(0, len(commands), 5))
    return declarations + f'\nstatic const Fe10ProcCommand {name}[] = {{\n    ' + ',\n    '.join(rows) + '\n};\n'


def script_storage_edits(edit: Edit) -> None:
    interpreter = PROC / 'fn_8008580C.cpp'
    edit(interpreter, SCHEDULER_INCLUDE,
         SCHEDULER_INCLUDE + '\n' + SCRIPT_INCLUDE + '\n#include "proc_script.inc"')
    edit(interpreter, 'extern void** lbl_803E4EA8[8];\n', 'static void** externalCommands[8];\n')
    edit(interpreter, 'lbl_803E4EA8[i] = table;',
         'if (i >= 2 && i < 8) externalCommands[i] = table;')
    edit(interpreter, '/* RunProcessScript */', command_table('baseCommands', BASE)
         + '\n' + command_table('group1Commands', GROUP1) + '''
static bool group1Registered;

void fe10_proc_register_group1(void) {
    group1Registered = true;
}

void fe10_proc_reset_dispatch(void) {
    group1Registered = false;
    for (unsigned int i = 0; i < 8; ++i) externalCommands[i] = 0;
}

static Fe10ProcCommand findCommand(const void* command, u32 word) {
    u32 group = (word >> 8) & 7;
    u32 opcode = word & 0xFF;
    if (group == 0 && opcode < sizeof(baseCommands) / sizeof(*baseCommands)) return baseCommands[opcode];
    if (group == 1 && group1Registered && opcode < sizeof(group1Commands) / sizeof(*group1Commands)) {
        return group1Commands[opcode];
    }
    // Group 2 is lbl_8037DD18, twelve handlers (native_proc_commands_overlay.py).
    if (group != 2 || opcode >= 12 || !externalCommands[2] || is_wii_command(command) ||
        is_wii_command(externalCommands[2])) return 0;
    return reinterpret_cast<Fe10ProcCommand>(externalCommands[2][opcode]);
}

/* RunProcessScript */''')
    edit(interpreter, '    typedef int (*Cmd)(Proc*);\n    void*** t;\n', '')
    edit(interpreter, '    t = lbl_803E4EA8;\n    do {\n        u32 w = *p->cur;\n'
         '        if (((Cmd)t[(w >> 8) & 7][w & 0xFF])(p) == 0) {',
         '''    do {
        if (!p->cur || (is_wii_command(p->cur) && wii_bytes_left(p->cur) < 4)) return;
        u32 word = fe10_proc_script_word(p->cur, 0);
        u32 length = (word >> 12) & 0xF;
        if ((word && !length) || (is_wii_command(p->cur) && length > wii_bytes_left(p->cur) / 4)) return;
        Fe10ProcCommand command = findCommand(p->cur, word);
        if (!command || command(p) == 0) {''')
    edit(interpreter, '''/* Goto: jumps to label, same search as fn_80083DC4 */
static inline void gotoLabel(Proc* p, int label) {
    u32 w;
    u32* c = p->script;
    while ((w = *c) != 0) {
        if ((w & 0xFFF) == 1 && (s16)(w >> 16) == label) {
            p->cur = c;
            p->loop = 0;
            return;
        }
        c = (u32*)((u8*)c + ((w >> 10) & 0x3C));
    }
}
''', '')
    edit(interpreter, '''    if (p->sleep >= 0) {
        if (--p->sleep == 0) {
            u32* c = p->script;
            u32 w;
            while ((w = *c) != 0) {
                if ((w & 0xFFF) == 1 && (s16)(w >> 16) == label) {
                    p->cur = c;
                    p->loop = 0;
                    goto end;
                }
                c = (u32*)((u8*)c + ((w >> 10) & 0x3C));
            }
        }
    }
end:''', '''    if (p->sleep >= 0 && --p->sleep == 0) {
        fe10_proc_jump_to_label(p, label);
    }''')
    edit(interpreter, 'gotoLabel(p,', 'fe10_proc_jump_to_label(p,')
    for old in ('p->mark = (u16)(*p->cur++ >> 16);', 'p->layer = (u16)(*p->cur++ >> 16);',
                'p->sleep = (u16)(*p->cur++ >> 16);', 'int t = (s16)(*p->cur++ >> 16);'):
        edit(interpreter, old, old.replace('*p->cur++', 'fe10_proc_script_word(p->cur, 0)')
             + '\n    fe10_proc_advance(p, 1);')
    edit(interpreter, '*p->cur >> 16', 'fe10_proc_script_word(p->cur, 0) >> 16')
    edit(interpreter, 'p->cur++;', 'fe10_proc_advance(p, 1);')
    edit(interpreter, 'p->name = (const char*)p->cur[1];',
         'const char* name = static_cast<const char*>(fe10_proc_script_reference(p->cur, 1));\n'
         '    if (!name) return 0;\n    p->name = name;')
    for member in ('onEnd', 'onIdle'):
        edit(interpreter, f'p->{member} = (ProcFunc)p->cur[1];',
             'ProcFunc callback = script_callback<ProcFunc>(p->cur, 1);\n'
             '    if (!callback && fe10_proc_script_word(p->cur, 1)) return 0;\n'
             f'    p->{member} = callback;')
    edit(interpreter, 'p->loop = (ProcFunc)p->cur[1];',
         'ProcFunc callback = script_callback<ProcFunc>(p->cur, 1);\n'
         '    if (!callback) return 0;\n    p->loop = callback;')
    edit(interpreter, 'p->script = (u32*)p->cur[1];',
         'u32* target = static_cast<u32*>(fe10_proc_script_reference(p->cur, 1));\n'
         '    if (!target) return 0;\n    p->script = target;')
    edit(interpreter, 'CmdFn f = (CmdFn)p->cur[1];',
         'CmdFn f = script_callback<CmdFn>(p->cur, 1);\n    if (!f) return 0;')
    edit(interpreter, 'if (((CmdFn)p->cur[1])(p)',
         'CmdFn f = script_callback<CmdFn>(p->cur, 1);\n    if (!f) return 0;\n    if (f(p)')
    edit(interpreter, 'u32* c = p->cur;', 'const void* c = p->cur;')
    edit(interpreter, 'c[0] >> 16', 'fe10_proc_script_word(c, 0) >> 16')
    edit(interpreter, 'int a = c[2];', 'int a = static_cast<s32>(fe10_proc_script_word(c, 2));')
    for signature in ('CmdFn1', 'CmdFn2'):
        edit(interpreter, f'{signature} f = ({signature})c[1];',
             f'{signature} f = script_callback<{signature}>(c, 1);\n    if (!f) return 0;')
    edit(interpreter, '''    u32 v = p->cur[2];
    p->cur += 3;
    return ((CmdFn2)v)(p, (s16)v, (s16)(v >> 16));''', '''    u32 v = fe10_proc_script_word(p->cur, 2);
    CmdFn2 f = script_callback<CmdFn2>(p->cur, 2);
    if (!f) return 0;
    fe10_proc_advance(p, 3);
    return f(p, (s16)v, (s16)(v >> 16));''')
    for call in ('    fn_80081050((void*)p->cur[1], p);',
                 '    Proc* q = fn_80081050((void*)p->cur[1], p);',
                 '    fn_80081050((void*)p->cur[1], (Proc*)(s16)(fe10_proc_script_word(p->cur, 0) >> 16));'):
        edit(interpreter, call, '    void* script = fe10_proc_script_reference(p->cur, 1);\n'
             '    if (!script) return 0;\n' + call.replace('(void*)p->cur[1]', 'script'))
    edit(interpreter, '(void*)p->cur[1]', 'fe10_proc_script_reference(p->cur, 1)')
    edit(interpreter, '(const char*)p->cur[1]', 'static_cast<const char*>(fe10_proc_script_reference(p->cur, 1))')
    edit(interpreter, 'if (findClass(fe10_proc_script_reference(p->cur, 1)) != 0)',
         'void* script = fe10_proc_script_reference(p->cur, 1);\n'
         '    if (!script || findClass(script) != 0)')
    edit(interpreter, '    void* script = fe10_proc_script_reference(p->cur, 1);\n    int i;',
         '    void* script = fe10_proc_script_reference(p->cur, 1);\n    if (!script) return 0;\n    int i;')
    edit(interpreter, '    if (findName(static_cast<const char*>(fe10_proc_script_reference(p->cur, 1))) != 0)',
         '    const char* name = static_cast<const char*>(fe10_proc_script_reference(p->cur, 1));\n'
         '    if (!name || findName(name) != 0)')
    edit(interpreter, '    Proc* q = findName(static_cast<const char*>(fe10_proc_script_reference(p->cur, 1)));',
         '    const char* name = static_cast<const char*>(fe10_proc_script_reference(p->cur, 1));\n'
         '    if (!name) return 0;\n    Proc* q = findName(name);')
    edit(interpreter, 'p->cur += 2;', 'fe10_proc_advance(p, 2);')
    edit(interpreter, 'p->cur += 3;', 'fe10_proc_advance(p, 3);')

    scheduler = PROC / 'fn_80081050.cpp'
    edit(scheduler, SCHEDULER_INCLUDE, SCHEDULER_INCLUDE + '\n' + SCRIPT_INCLUDE)
    edit(scheduler, 'extern void* lbl_803E4EA8[8];\nextern u8 lbl_80380FB0[];\n', '')
    old_table = ''.join(f'    lbl_803E4EA8[{i}] = 0;\n' for i in range(8))
    edit(scheduler, old_table + '    lbl_803E4EA8[0] = lbl_80380FB0;', '    fe10_proc_reset_dispatch();')

    query = PROC / 'fn_80083174.cpp'
    edit(query, SCHEDULER_INCLUDE, SCHEDULER_INCLUDE + '\n' + SCRIPT_INCLUDE)
    edit(query, 'extern void* lbl_803E4EA8[8];\n', '')
    edit(query, '''    u32 w;
    u32* c = p->script;
    while ((w = *c) != 0) {
        if ((w & 0xFFF) == 1 && (s16)(w >> 16) == label) {
            p->cur = c;
            p->loop = 0;
            return;
        }
        c = (u32*)((u8*)c + ((w >> 10) & 0x3C));
    }''', '    fe10_proc_jump_to_label(p, label);')
    for symbol in ('81A90', '87F78', '88948'):
        handler = PROC / f'fn_800{symbol}.cpp'
        include = SCHEDULER_INCLUDE.replace('proc.h', 'proc_inl.h') if symbol == '81A90' else SCHEDULER_INCLUDE
        edit(handler, include, include + '\n' + SCRIPT_INCLUDE)
        if symbol == '81A90':
            edit(handler, 'p->cur++;', 'fe10_proc_advance(p, 1);')
        elif symbol == '87F78':
            edit(handler, 'ec((void*)p->cur[1]); p->cur += 2;',
                 'void* script = fe10_proc_script_reference(p->cur, 1); '
                 'if (!script) return 0; ec(script); fe10_proc_advance(p, 2);')
        else:
            edit(handler, 'Proc* q = findName((const char*)p->cur[1]);',
                 'const char* name = static_cast<const char*>(fe10_proc_script_reference(p->cur, 1)); '
                 'if (!name) return 0; Proc* q = findName(name);')
            edit(handler, 'p->cur += 2;', 'fe10_proc_advance(p, 2);')


def group1_edits(edit: Edit) -> None:
    for opcode, symbol in enumerate(GROUP1):
        path = automatic(f'800{symbol}')
        command = f'int fn_800{symbol}(Proc *proc) {{ return fe10_proc_group1_command(proc, {opcode}); }}'
        edit(path, M2C_INCLUDE + '\n', M2C_INCLUDE + '\n#if TARGET_PC\n' + SCRIPT_INCLUDE + '\n\n'
             + command + '\n#else\n')
        if symbol == '899BC':
            ending = '*pp = *pp + 1; return 1; }'
        elif symbol == '8956C':
            ending = '    return (u32) ((7 - temp_r31) | (temp_r31 - 7)) >> 0x1FU;\n}'
        elif symbol == '89814':
            ending = '    return 0;\n}'
        else:
            ending = '    return 1;\n}'
        edit(path, ending, ending + '\n#endif')
    registration = automatic('80089A98')
    edit(registration, M2C_INCLUDE + '\n', M2C_INCLUDE + '\n#if TARGET_PC\n' + SCRIPT_INCLUDE
         + '\n\nvoid fn_80089A98(void) { fe10_proc_register_group1(); }\n#else\n')
    edit(registration, '    fn_80089388(1, lbl_80381058);\n}',
         '    fn_80089388(1, lbl_80381058);\n}\n#endif')


def camera_display_edits(edit: Edit) -> None:
    owner = GAME / 'rA_800068A0/fn_8000F48C.cpp'
    edit(owner, 'fn_80078CCC(0x150, lbl_80360BEC, 0)', 'fn_80078CCC(sizeof(GCamera), lbl_80360BEC, 0)')
    edit(owner, 'fn_80078CCC(maxDisps << 4, lbl_80360BEC, 0)', 'fn_80078CCC(maxDisps * sizeof(GDisp), lbl_80360BEC, 0)')
    edit(owner, '''    GDisp* d;
    GCamera* cl = (GCamera*)((u8*)c + layer * 4);
    d = &c->disps[c->nDisps++];
    if (c->nDisps > c->maxDisps) {
        fn_8001E008(lbl_80360BEC + 1, 0x212, lbl_80360BEC + 0xB);
    }
    d->next = NULL;
    if (cl->lists[0] == NULL) {
        cl->lists[0] = d;
    } else {
        GDisp* p;
        for (p = cl->lists[0]; p->next != NULL; p = p->next) {
        }
        p->next = d;
    }''', '''    if (!c || (unsigned int)layer >= sizeof(c->lists) / sizeof(*c->lists)) return 0;
    if (c->nDisps >= c->maxDisps) {
        fn_8001E008(lbl_80360BEC + 1, 0x212, lbl_80360BEC + 0xB);
        return 0;
    }
    GDisp* d = &c->disps[c->nDisps++];
    d->next = 0;
    GDisp** link = &c->lists[layer];
    while (*link) link = &(*link)->next;
    *link = d;''')
    edit(owner, '    GDisp* d = GCamera_DispAlloc(layer);',
         '    GDisp* d = GCamera_DispAlloc(layer);\n    if (!d) return;')


def prim2d_before_draw_edits(edit: Edit) -> None:
    header = '#include "prim2d_node_noarg.h"'
    storage = '#include "prim2d_queue_storage.h"'
    writer = PROC / 'fn_8007DEE4.cpp'
    edit(writer, storage, storage + '\n' + header + '\n\nstatic Fe10Prim2dNodeNoArg nodeNoArg;')
    edit(writer, '    return fn_8017F418(n + 0x10, &s->flags, 0x70);',
         '    if (fe10_prim2d_node_noarg(n) != nodeNoArg) return 1;\n'
         '    return fn_8017F418(n + 0x10, &s->flags, 0x70);')
    edit(writer, '    lbl_804CB5C0->v2C =', '    nodeNoArg = 0;\n    lbl_804CB5C0->v2C =')
    edit(writer, 'void fn_8007E780(int a, int b) {', '''void fe10_prim2d_set_noarg_before_draw(Fe10Prim2dNodeNoArg callback) {
    fn_8007E74C(0, 0);
    nodeNoArg = callback;
    if (!callback) lbl_804CB5C0->flags &= ~0x2000;
}

void fn_8007E780(int a, int b) {''')
    edit(writer, '            lbl_804CB5C0->cursor = n + 0x80;',
         '            lbl_804CB5C0->cursor = n + FE10_PRIM2D_NODE_BYTES;\n'
         '            fe10_prim2d_node_set_noarg(n, nodeNoArg);')
    reader = PROC / 'fn_8007F874.cpp'
    edit(reader, storage, storage + '\n' + header)
    edit(reader, '''    if (*(u16*)(n + 0x10) & 0x2000) {
        ((NodeCb) * (void**)(n + 0x1C))(*(u16*)(n + 0x10), *(u32*)(n + 0x20), n + 0x24, n + 0x44, n[0x12]);
    }''', '''    if (*(u16*)(n + 0x10) & 0x2000) {
        Fe10Prim2dNodeNoArg callback = fe10_prim2d_node_noarg(n);
        if (callback) {
            callback();
        } else {
            ((NodeCb) * (void**)(n + 0x1C))(*(u16*)(n + 0x10), *(u32*)(n + 0x20), n + 0x24, n + 0x44, n[0x12]);
        }
    }''')
    draw = automatic('801B7554')
    edit(draw, M2C_INCLUDE, M2C_INCLUDE + '\n' + header)
    edit(draw, 'FE10_PROTO void fn_8007E74C(int, int);\n', '')
    edit(draw, 'extern u8 fn_801B5E64[0x14];', 'FE10_PROTO void fn_801B5E64(void);')
    edit(draw, '    fn_8007E74C(fn_801B5E64, 0);', '    fe10_prim2d_set_noarg_before_draw(fn_801B5E64);')


def battle_equipment_edits(edit: Edit) -> None:
    sequence = '#include "battle_sequence.h"'
    scene = '#include "battle_scene_state.h"'
    types = '#include "game/rB_8002E1C4/types.h"'
    include = '#include "game/rF_8017F400/types.h"'
    battle = GAME / 'rF_8017F400'
    for symbol in ('801CE800', '801CFA90', '801CF040', '801CF270'):
        path = battle / f'fn_{symbol}.cpp'
        edit(path, include, include + '\n' + sequence + '\n' + scene)
        edit(path, 'typedef struct EQ { u8 pad[0xE]; s16 xE; } EQ;', 'typedef Fe10BattleEquipment EQ;')
        old_first = 'void* u' if symbol == '801CE800' else 'u32 x0'
        edit(path, f'typedef struct EC {{ {old_first}; u8 x4, x5; s16 x6, x8, xA, xC, xE, x10, '
             'x12, x14, x16, x18, x1A, x1C, x1E; } EC;', 'typedef Fe10BattleEquipment EC;')
        first = 's8 x0; u8 x1;' if symbol == '801CE800' else 'u8 x0, x1;'
        edit(path, f'''typedef struct SKC {{
    {first} s16 x2, x4, x6; u8 x8, x9, xA, xB, xC; u8 padD; u16 xE[32]; EC x50[3]; s16 xB0;
}} SKC;''', 'typedef Fe10BattleSequence SKC;')
        edit(path, '#define Q ((BQ*)(lbl_803C8E80 + 0xDE0))', '#define Q ((BQ*)fe10_battle_log(lbl_803C8E80))')
        if symbol != '801CE800':
            edit(path, 'return (EQ*)((u8*)s + (i << 5) + 0x50);',
                 'return fe10_battle_sequence_equipment(s, i);')
    reset = battle / 'fn_801CE800.cpp'
    edit(reset, 'typedef struct UQ { u8 pad[0x3F0]; void* x3F0; u8 pad2[0x97]; u8 x48B; } UQ;', '')
    edit(reset, 'static inline int Side(UQ* u, int i)', 'static inline int Side(void* u, int i)')
    edit(reset, 'u->x48B', 'fe10_battle_sequence_side_bit(u)')
    edit(reset, '(UQ*)', '')
    edit(reset, 'static inline void* UVal(EC* e) { return e->u ? (e->u)->x3F0 : 0; }',
         'static inline void* UVal(EC* e) { return e->u ? fe10_battle_live_unit(e->u) : 0; }')
    edit(reset, '    u8* b = lbl_803C8E80;\n    q = (BQ*)(b + 0xDE0);', '    q = Q;')
    edit(reset, 'fn_801CE6A0(&d->x50[0], b);', 'fn_801CE6A0(&d->x50[0], fe10_battle_slot(lbl_803C8E80, 0));')
    edit(reset, 'fn_801CE6A0(e1, b + 0x4A0);', 'fn_801CE6A0(e1, fe10_battle_slot(lbl_803C8E80, 1));')
    copy = battle / 'fn_801CFA90.cpp'
    edit(copy, '    d->x0 = s->x0;\n    d->x4 = s->x4;', '    d->u = s->u;\n    d->x4 = s->x4;')
    edit(copy, '''    u8* e = (u8*)s + 0x50;
    for (i = 0; i < 3; i++, e += 0x20) {
        if (k == Side(*(UQ**)At(e, i), i)) return i;
    }''', '''    for (i = 0; i < 3; i++) {
        if (k == Side(fe10_battle_sequence_equipment(s, i)->u, i)) return i;
    }''')
    edit(copy, 'typedef struct UQ { u8 pad[0x48B]; u8 x48B; } UQ;', '')
    edit(copy, 'static inline int Side(UQ* u, int i)', 'static inline int Side(void* u, int i)')
    edit(copy, 'u->x48B', 'fe10_battle_sequence_side_bit(u)')
    edit(copy, '''static inline EQ* At(u8* e, int i) {
    if (i < 0) return 0;
    return (EQ*)e;
}
''', '')
    edit(battle / 'fn_801CF040.cpp', 'void* w = s->x0 < 0 ? 0 : (void*)((u8*)s + 0x50 + (s->x0 << 5));',
         'void* w = fe10_battle_sequence_equipment(s, s->x0);')
    for symbol in ('801CFA90', '801CF040', '801CF270'):
        path = battle / f'fn_{symbol}.cpp'
        edit(path, 'typedef struct UA { u8 pad[0x3F0]; u8* x3F0; } UA;\n', '')
        edit(path, 'typedef struct EW { UA* u; } EW;', 'typedef Fe10BattleEquipment EW;')
        edit(path, 'u8* v = e->u ? e->u->x3F0 : 0;',
             'void* v = fe10_battle_live_unit(e->u);')
        edit(path, 'v + 0x12C', 'fe10_battle_actor_skills(e->u)')
        if symbol == '801CFA90':
            edit(path, 'extern FE10_PROTO BOOL fn_8011B77C(void*, p32arg);',
                 'extern FE10_PROTO BOOL fn_8011B77C(void*, void*);')
        else:
            edit(path, 'extern BOOL fn_8011B77C(void*, u32);', 'extern BOOL fn_8011B77C(void*, void*);')
            edit(path, 'extern u32 lbl_804CA4E8, lbl_804CA4EC;', 'extern void *lbl_804CA4E8, *lbl_804CA4EC;')
    actor = GAME / 'rB_8002E1C4/fn_8002E1C4.c'
    edit(actor, scene, scene + '\n' + sequence)
    edit(actor, 'void* fe10_battle_log(void* scene)', '''int fe10_battle_sequence_side_bit(const void* combatant) {
    return ((const BUnit*)combatant)->x48b;
}

void* fe10_battle_log(void* scene)''')

    setup = automatic('801CE6A0')
    edit(setup, M2C_INCLUDE, types + '\n' + sequence)
    edit(setup, 'FE10_PROTO short fn_801237EC(void *);', 'short fn_801237EC(void *);')
    edit(setup, '''void fn_801CE6A0(s8 *arg0, s8 *arg1) {
    M2C_FIELD(arg0, s8 **, 0) = arg1;
    if (arg1 != NULL) {
        if ((s32) M2C_FIELD(arg1, s32 *, 0x3F0) != 0) {
            M2C_FIELD(arg0, s16 *, 6) = (s16) (s8) M2C_FIELD(arg1, u8 *, 0x114);
            M2C_FIELD(arg0, s16 *, 8) = (s16) (s8) M2C_FIELD(arg1, u8 *, 0x114);
            M2C_FIELD(arg0, s16 *, 0xA) = (s16) (s8) M2C_FIELD(arg1, u8 *, 0x114);
            M2C_FIELD(arg0, s16 *, 0xC) = fn_801237EC(arg1);
            M2C_FIELD(arg0, s16 *, 0xE) = 0;
        } else {
            M2C_FIELD(arg0, s16 *, 6) = 0;
            M2C_FIELD(arg0, s16 *, 8) = 0;
            M2C_FIELD(arg0, s16 *, 0xA) = 0;
            M2C_FIELD(arg0, s16 *, 0xC) = 0;
            M2C_FIELD(arg0, s16 *, 0xE) = 0;
        }
        M2C_FIELD(arg0, s16 *, 0x10) = (s16) M2C_FIELD(arg1, s16 *, 0x448);
        M2C_FIELD(arg0, s16 *, 0x12) = (s16) M2C_FIELD(arg1, s16 *, 0x44A);
        M2C_FIELD(arg0, s16 *, 0x14) = (s16) M2C_FIELD(arg1, s16 *, 0x44E);
        M2C_FIELD(arg0, s16 *, 0x16) = (s16) M2C_FIELD(arg1, s16 *, 0x458);
    }
}''', '''void fn_801CE6A0(Fe10BattleEquipment *equipment, void *combatant) {
    BUnit *slot = combatant;
    equipment->u = slot;
    if (!slot) return;
    equipment->x6 = equipment->x8 = equipment->xA = slot->unit ? slot->x114 : 0;
    equipment->xC = slot->unit ? fn_801237EC(slot) : 0;
    equipment->xE = 0;
    equipment->x10 = slot->x448[0];
    equipment->x12 = slot->x448[1];
    equipment->x14 = slot->x448[3];
    equipment->x16 = slot->x448[8];
}''')
    singleton = automatic('801CE7F4')
    edit(singleton, '''extern u8 lbl_8041EC58[0xb8];

M2C_UNK *fn_801CE7F4(void) {
    return lbl_8041EC58;
}''', sequence + '''

Fe10BattleSequence *fn_801CE7F4(void) {
    static Fe10BattleSequence sequence;
    return &sequence;
}''')
    damage = automatic('801CE540')
    edit(damage, M2C_INCLUDE, M2C_INCLUDE + '\n' + sequence + '\n' + scene)
    edit(damage, 'FE10_PROTO int fn_801092C4(unsigned short *);',
         'FE10_PROTO int fn_801092C4(const unsigned short *);')
    edit(damage, '''s32 fn_801CE540(s8 *arg0) {
    s32 var_r5;
    s8 *temp_r4;

    temp_r4 = M2C_FIELD(arg0, s8 **, 0);
    if (temp_r4 != NULL) {
        var_r5 = M2C_FIELD(temp_r4, s32 *, 0x3F0);
    } else {
        var_r5 = 0;
    }
    if (var_r5 != 0) {
        if ((s32) (M2C_FIELD(arg0, s16 *, 6) * 0x64) < (s32) (M2C_FIELD(arg0, s16 *, 0xC) * 0x14)) {
            return 1;
        }
        if (fn_801092C4(var_r5 + 0x110) != 0) {
            return 1;
        }
        goto block_8;
    }
block_8:
    return 0;
}''', '''s32 fn_801CE540(const Fe10BattleEquipment *equipment) {
    if (!equipment || !equipment->u) return 0;
    const unsigned short *status = fe10_battle_actor_status(equipment->u);
    if (!status) return 0;
    return equipment->x6 * 100 < equipment->xC * 20 || fn_801092C4(status) != 0;
}''')
    hp = automatic('801CE608')
    edit(hp, M2C_INCLUDE, M2C_INCLUDE + '\n' + sequence)
    edit(hp, 's32 fn_801CE608(s8 *arg0) {\n    return M2C_FIELD(arg0, s16 *, 6) == M2C_FIELD(arg0, s16 *, 0xA);',
         's32 fn_801CE608(const Fe10BattleEquipment *equipment) {\n    return equipment->x6 == equipment->xA;')
    status = automatic('801092C4')
    edit(status, 's32 fn_801092C4(u16 *arg0)', 's32 fn_801092C4(const u16 *arg0)')

    readers = (
        ('801D07A4', 's8 *fn_801D07A4(u8 *p){ s32 v = -1; s8 c = *p; if (c >= 0) v = c; '
         'if (v < 0) return NULL; return (s8*)p + (v << 5) + 0x50; }', '''
Fe10BattleEquipment *fn_801D07A4(Fe10BattleSequence *sequence) {
    return fe10_battle_sequence_equipment(sequence, sequence->x0);
}'''),
        ('801D07D8', '''s8 *fn_801D07D8(u8 *arg0) {
    s32 var_r4;
    u8 temp_r0;

    temp_r0 = *arg0;
    var_r4 = -1;
    if ((s8) temp_r0 >= 0) {
        var_r4 = 1 - (s8) temp_r0;
    }
    if (var_r4 < 0) {
        return NULL;
    }
    return arg0 + (var_r4 << 5) + 0x50;
}''', '''Fe10BattleEquipment *fn_801D07D8(Fe10BattleSequence *sequence) {
    int index = sequence->x0;
    return index >= 0 ? fe10_battle_sequence_equipment(sequence, 1 - index) : 0;
}'''),
        ('801CFC0C', '''s32 fn_801CFC0C(s8 *arg0) {
    s32 var_r4;
    s8 t;
    s8 *var_r3;
    t = *arg0;
    var_r4 = -1;
    if (t >= 0) {
        var_r4 = t;
    }
    if (var_r4 < 0) {
        var_r3 = NULL;
    } else {
        var_r3 = arg0 + (var_r4 << 5) + 0x50;
    }
    if (*(s16*)(var_r3 + 0xE) > 0) {
        return 1;
    }
    return 0;
}''', '''s32 fn_801CFC0C(Fe10BattleSequence *sequence) {
    const Fe10BattleEquipment *equipment = fe10_battle_sequence_equipment(sequence, sequence->x0);
    return equipment && equipment->xE > 0;
}'''))
    for symbol, old, new in readers:
        path = automatic(symbol)
        edit(path, M2C_INCLUDE, M2C_INCLUDE + '\n' + sequence)
        edit(path, old, new)
    current = automatic('801D080C')
    edit(current, '#include "game/rE_800E5DE4/types.h"', sequence + '\n' + scene)
    edit(current, '''void *fn_801D080C(void *selection) {
    u8 *arg0 = selection;
    s32 var_r4;
    u8 temp_r0;
    UnitObj **var_r3;
    UnitObj *temp_r3;

    temp_r0 = *arg0;
    var_r4 = -1;
    if ((s8) temp_r0 >= 0) {
        var_r4 = (s8) temp_r0;
    }
    if (var_r4 < 0) {
        var_r3 = NULL;
    } else {
        var_r3 = (UnitObj **)(arg0 + (var_r4 << 5) + 0x50);
    }
    if (var_r3 == NULL) {
        return 0;
    }
    temp_r3 = *var_r3;
    if (temp_r3 != NULL) {
        return temp_r3->actor;
    }
    return 0;
}''', '''void *fn_801D080C(Fe10BattleSequence *sequence) {
    const Fe10BattleEquipment *equipment = fe10_battle_sequence_equipment(sequence, sequence->x0);
    return equipment && equipment->u ? fe10_battle_live_unit(equipment->u) : 0;
}''')

    camera = GAME / 'rK_800CF8BC/fn_800D5B4C.cpp'
    edit(camera, '#include "game/rK_800CF8BC/types.h"', '#include "game/rK_800CF8BC/types.h"\n' + sequence)
    edit(camera, '    u8 save[0xC0];', '    Fe10BattleSequence save;')
    edit(camera, '    fn_801D0518(save, b);', '    fn_801D0518(&save, b);')
    edit(camera, '    fn_801D0518(b, save);', '    fn_801D0518(b, &save);')
    display = GAME / 'rG_800A3D88/fn_800AD068.cpp'
    edit(display, 'struct UP { u8 p[6]; s16 m6; u8 p8[2]; s16 mA; };', 'typedef Fe10BattleEquipment UP;')
    edit(display, 'extern "C" {\nstruct Sc {', sequence + '\nextern "C" {\nstruct Sc {')
    edit(display, 'fn_801D0784(s, k)->mA', 'fn_801D0784(s, k)->xA')
    edit(display, 'u->m6 = hp;', 'u->x6 = hp;')
