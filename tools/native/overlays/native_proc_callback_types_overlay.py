"""Use the native Proc callback signatures for window and screen visitors."""

from native_call_overlay import Edit, GAME, automatic


TRAVERSE = '#include "native_proc_traversal.h"'
WINDOW = '#include "native_window_proc.h"'
PROC = '#include "game/rJ_800799AC/proc.h"'
WINDOWS = GAME / 'rK_800CF8BC'
RENDER = GAME / 'rG_800A3D88'


def proc_callback_types_edits(edit: Edit) -> None:
    edit(GAME / 'rJ_800799AC/fn_80083174.cpp', PROC, PROC + '\n' + TRAVERSE)
    window_traversal(edit)
    window_field_users(edit)
    screen_traversal(edit)
    combat_event_callbacks(edit)


def window_traversal(edit: Edit) -> None:
    for symbol in ('800D2560', '800D306C', '800D3218'):
        path = WINDOWS / f'fn_{symbol}.cpp'
        include = '#include "game/rK_800CF8BC/types.h"'
        edit(path, include, include + '\n' + WINDOW + '\n' + TRAVERSE)
        edit(path, '''struct WinProc {
    u8 proc[0x28];
    s16 sleep;
    u8 pad2A[6];
    Layout* l;   /* 0x30 */
    f32 frames;  /* 0x34 */
    f32 rate;    /* 0x38 */
    f32 cur;     /* 0x3C */
    f32 x;       /* 0x40 */
    f32 y;       /* 0x44 */
    f32 z;       /* 0x48 */
    f32 w;       /* 0x4C */
    f32 h;       /* 0x50 */
    f32 sx;      /* 0x54 */
    f32 sy;      /* 0x58 */
    f32 rot;     /* 0x5C */
    void* fence; /* 0x60 */
    u8 alpha;    /* 0x64 */
    u8 b65;      /* 0x65 */
};

struct FadeProc {
    u8 proc[0x30];
    WinProc* win;
    int t;
    int d;
    int from;
    int to;
};

struct TweenProc {
    u8 proc[0x18];
    WinProc* parent;
    u8 pad1C[0x14];
    WinProc* win; /* 0x30 */
    u8 k;         /* 0x34 */
    u8 type;      /* 0x35 */
    u8 pad36[2];
    f32 t;        /* 0x38 */
    f32 dur;      /* 0x3C */
    f32 from;     /* 0x40 */
    f32 to;       /* 0x44 */
};''', '')
        edit(path, 'void fn_80083E90(u8*, void*);\n', '')
        if symbol != '800D2560':
            edit(path, 'void fn_800D41E4(WinProc* p);', 'void fn_800D41E4(Proc*);')
    primary = WINDOWS / 'fn_800D2560.cpp'
    edit(primary, 'void fn_800D41E4(WinProc* p) {\n    if (fn_80291188(*(char**)p->l, lbl_804CB718) == 0) {',
         '''void fn_800D41E4(Proc* proc) {
    WinProc* p = reinterpret_cast<WinProc*>(proc);
    const char* name = p->l ? static_cast<const char*>(fe10_p32(fe10_ld32(p->l))) : 0;
    if (name && fn_80291188(name, lbl_804CB718) == 0) {''')
    edit(primary, 'void fn_800D44D4(WinProc* p) {', '''void fn_800D44D4(Proc* proc) {
    WinProc* p = reinterpret_cast<WinProc*>(proc);''')
    edit(WINDOWS / 'fn_800D306C.cpp', 'void fn_800D44D4(WinProc* p);', 'void fn_800D44D4(Proc*);')

    path = WINDOWS / 'fn_800D4528.cpp'
    include = '#include "game/rK_800CF8BC/menu.h"'
    edit(path, include, include + '\n' + TRAVERSE)
    edit(path, 'void fn_80083E90(u8*, void*);\n', '')
    edit(path, 'void fn_800D5A04() {', 'void fn_800D5A04(Proc*) {')
    edit(path, 'void fn_800D5AAC(void* p) {', 'void fn_800D5AAC(Proc* p) {')
    companion = WINDOWS / 'fn_800D4864.cpp'
    edit(companion, include, include + '\n' + TRAVERSE)
    edit(companion, 'void fn_80083E90(u8*, void*);\n', '')
    edit(companion, 'void fn_800D5A04();', 'void fn_800D5A04(Proc*);')
    edit(companion, 'void fn_800D5AAC(void* p);', 'void fn_800D5AAC(Proc*);')


def window_field_users(edit: Edit) -> None:
    region = 'rN_8025EEF0'
    for symbol in ('80265574', '80265840', '8026F630', '8026D470'):
        path = GAME / region / f'fn_{symbol}.cpp'
        edit(path, 'extern "C" {', WINDOW + '\n\nextern "C" {')
        edit(path, 'u8* fn_800D4188(const char* s, void* p);',
             'WinProc* fn_800D4188(const char* s, void* p);')
        edit(path, 'u8* fn_800D4228(const char* s);', 'WinProc* fn_800D4228(const char* s);')
        if symbol in ('80265574', '80265840'):
            edit(path, 'u8* p;', 'WinProc* p;')
            for name, first, second, first_pos, second_pos in (
                ('SetPos', 'x', 'y', '40', '44'),
                ('SetV', 'w', 'h', '4C', '50'),
                ('SetS', 'sx', 'sy', '54', '58'),
            ):
                edit(path, f'static inline void {name}(u8* p, f32 x, f32 y) '
                     f'{{ *(f32*)(p + 0x{first_pos}) = x; *(f32*)(p + 0x{second_pos}) = y; }}',
                     f'static inline void {name}(WinProc* p, f32 x, f32 y) {{ p->{first} = x; p->{second} = y; }}')
        elif symbol == '8026F630':
            edit(path, 'u8* m = fn_800D4228', 'WinProc* m = fn_800D4228')
            edit(path, 'void fn_800D3990(u8* p);', 'void fn_800D3990(WinProc* p);')
            window_position(edit, path, 'm', ('x', 'y', 'z', 'sx', 'sy'))
        else:
            edit(path, 'u8* o;', 'WinProc* o;')
            edit(path, 'void fn_800D3990(u8* p);', 'void fn_800D3990(WinProc* p);')
            for callback in ('800D3C90', '800D3BCC'):
                edit(path, f'void fn_{callback}(u8* p, int a);', f'void fn_{callback}(WinProc* p, int a);')
            window_position(edit, path, 'o', ('x', 'y', 'z', 'sx', 'sy'))
    edit(GAME / region / 'fn_80265840.cpp', 'u8* p2;', 'WinProc* p2;')

    path = GAME / 'rM_8014C9F8/fn_80150AC0.cpp'
    edit(path, 'extern "C" {', WINDOW + '\n\nextern "C" {')
    edit(path, '            u8* sub;', '            WinProc* sub;')
    edit(path, 'u8* s = (u8*)fn_800D4188(o, p);', 'WinProc* s = static_cast<WinProc*>(fn_800D4188(o, p));')
    window_position(edit, path, 's', ('x', 'y'))

    path = GAME / 'rA_800068A0/fn_800235B8.cpp'
    include = '#include "game/rA_800068A0/types.h"'
    edit(path, include, include + '\n' + WINDOW)
    edit(path, 'struct X28 { u8 pad[0x28]; s16 s28; };',
         'struct X28 { u8 pad[FE10_PROC_SLEEP_OFFSET]; s16 s28; };')

    path = GAME / 'rC2_8005259C/fn_8005D0F0.cpp'
    include = '#include "game/rC2_8005259C/decls.h"'
    edit(path, include, include + '\n' + WINDOW)
    edit(path, 'Spr* r = (Spr*)fn_800D4228', 'WinProc* r = (WinProc*)fn_800D4228')
    edit(path, 'r->f28 >= 0', 'r->sleep >= 0')


def window_position(edit: Edit, path, name: str, fields: tuple[str, ...]) -> None:
    offsets = {'x': '40', 'y': '44', 'z': '48', 'sx': '54', 'sy': '58'}
    for field in fields:
        edit(path, f'*(f32*)({name} + 0x{offsets[field]})', f'{name}->{field}')


def screen_traversal(edit: Edit) -> None:
    include = '#include "game/rG_800A3D88/types.h"'
    hooks = RENDER / 'fn_800C9084.cpp'
    edit(hooks, include, include + '\n' + PROC)
    edit(hooks, '''struct P { void* script; u8 pad[0x14]; u32 m18; u8 pad1c[0xF]; u8 m2b; };
void fn_800893C4(P*);

void fn_800C91C8(P* p) {''', '''void fn_800893C4(Proc*);

void fn_800C91C8(Proc* p) {''')
    edit(hooks, 'p->m2b == 0x7B', 'p->layer == 0x7B')
    edit(hooks, 'p->script == ', 'static_cast<const void*>(p->script) == ')
    for index in (1, 7):
        edit(hooks, f'p->m18 == {index}', f'p->parent == reinterpret_cast<Proc*>({index})')

    caller = RENDER / 'fn_800C9230.cpp'
    edit(caller, include, include + '\n' + TRAVERSE + '\n#include "proc_layout.h"')
    edit(caller, '''struct P { void* vt; u8 pad[0x14]; u32 m18; u8 pad1c[0xF]; u8 m2b; };
void fn_800893C4(P*);
void fn_80083E20(void*);

struct Q { u8 pad[0x36]; s16 m36; };
void fn_800C91C8(P*);''', '''struct Q { u8 pad[FE10_PROC_PAYLOAD_OFFSET + 6]; s16 m36; };
void fn_800C91C8(Proc*);''')

    ending = RENDER / 'fn_800C8778.cpp'
    edit(ending, include, include + '\n' + TRAVERSE)
    edit(ending, 'void fn_80083E20(void (*)(void*));\n', '')
    edit(ending, 'int fn_800893BC(void*);', 'u8 fn_800893BC(Proc*);')
    edit(ending, 'void fn_800893D4(void*);', 'void fn_800893D4(Proc*);')
    edit(ending, 'void fn_800C9244(void* p) {', 'void fn_800C9244(Proc* p) {')


def combat_event_callbacks(edit: Edit) -> None:
    api = '#include "native_combat_event_callback.h"'
    events = GAME / 'rE_800E5DE4'
    types = events / 'types.h'
    edit(types, 'typedef struct EvProc {', 'typedef struct CombatEventProc {')
    edit(types, 'void (*cb)(struct EvProc*);', 'void (*cb)(struct CombatEventProc*);')
    edit(events / 'fn_800EB410.cpp', 'struct EvProc *', 'struct CombatEventProc *')
    for symbol in ('800E5DE4', '800E7E70'):
        include = '#include "game/rE_800E5DE4/evproc.h"'
        edit(events / f'fn_{symbol}.c', include, include + '\n' + api)

    battle = GAME / 'rT_80026898/fn_80048260.cpp'
    include = '#include "game/rT_80026898/types.h"'
    edit(battle, include, include + '\n' + api)
    for symbol in ('800E8188', '800E81EC', '800E8048', '800E8098', '800E8428', '800E8478',
                   '800E84C8', '800E8518', '800E8568', '800E8B20'):
        edit(battle, f'void fn_{symbol}(void*, void*);\n', '')
    edit(battle, '''#if TARGET_PC
FE10_PROTO void fn_800484AC(void*);
FE10_PROTO void fn_800485B8(void*);
#else
void fn_800484AC(void*);
void fn_800485B8(void*);
#endif
''', '')
    edit(battle, 'void fn_80049CF4(void*);', 'void fn_80049CF4(void);')
    for callback in ('800486E8', '800489B4', '80049CF4'):
        edit(battle, f'(proc, fn_{callback});', f'(proc, fe10_combat_event_noarg<fn_{callback}>);')
    edit(battle, 'tail(proc, inner);', 'tail(proc, fe10_combat_event_noarg<inner>);')

    staff = GAME / 'rB_8002E1C4/fn_800487DC.cpp'
    edit(staff, include, include + '\n' + api)
    for symbol, callback in (
        ('800E8048', '80048770'), ('800E8098', '80048A2C'), ('800E80E8', '80048CE8'),
        ('800E8138', '80048F8C'), ('800E7260', '8004924C'),
    ):
        edit(staff, f'void fn_{symbol}(void*, void (*)(void*));\n', '')
        edit(staff, f'fn_{symbol}(proc, fn_{callback});',
             f'fn_{symbol}(proc, fe10_combat_event_forward<fn_{callback}>);')

    first = automatic('800484AC')
    edit(first, '''#if TARGET_PC
FE10_PROTO void fn_800E8608(void *, void*); extern u8 fn_8004844C[0x60];
#else
void fn_800E8608(int, void*); extern u8 fn_8004844C[0x60];
#endif
void fn_800484AC(void *a){ fn_800E8608(a, fn_8004844C); }''',
         api + '\n\n' + chained_combat_event('800484AC', '800E8608', '8004844C'))
    second = automatic('800485B8')
    edit(second, '''#if TARGET_PC
FE10_PROTO void fn_800E85B8(void *, void*);
#else
void fn_800E85B8(int, void*);
#endif
extern u8 fn_80048548[0x70];
void fn_800485B8(void *a) { fn_800E85B8(a, fn_80048548); }''',
         api + '\n\n' + chained_combat_event('800485B8', '800E85B8', '80048548'))


def chained_combat_event(symbol: str, factory: str, followup: str) -> str:
    return f'''void fn_{followup}(void);

static void finish_event(struct CombatEventProc* proc) {{
    (void)proc;
    fn_{followup}();
}}

void fn_{symbol}(struct CombatEventProc* parent) {{
    fn_{factory}(parent, finish_event);
}}'''
