"""Use the native skill, animation-search and render callback contracts."""

from native_call_overlay import Edit, GAME


UI = GAME / 'rI_801DD7D4'
AI = GAME / 'rQ_80163178'
SKILL_HEADER = '#include "native_skill_lookup.h"'
SCISSOR_HEADER = '#include "prim2d_node_scissor.h"'
NOARG_HEADER = '#include "prim2d_node_noarg.h"'
ANIMATION_LOOKUP_HEADER = '#include "unit_animation_lookup.h"'
ANIMATION_PROC_LAYOUT = '#include "proc_layout.h"'
EVENT = GAME / 'rE_800E5DE4'


def callback_types_edits(edit: Edit) -> None:
    skill_queries(edit)
    render_callbacks(edit)
    animation_lookup(edit)
    timed_text(edit)


def skill_queries(edit: Edit) -> None:
    owner = GAME / 'rH_80112B48/fn_8011B32C.cpp'
    edit(owner, '#include "game/rH_80112B48/types.h"',
         '#include "game/rH_80112B48/unit.h"\n' + SKILL_HEADER)
    edit(owner, '''BOOL fn_8011B77C(Slot* list, void* id) {
    return SlotFind(list, fn_8010B23C(id)) != 0;
}''', '''int fn_8011B77C(void* list, void* id) {
    return list && SlotFind(static_cast<Slot*>(list), fn_8010B23C(id)) != 0;
}''')

    for symbol in ('80163178', '80165240', '801658E4', '80168D88', '8016CDEC',
                   '8016D070', '80170F50', '80171188', '80175C3C'):
        path = AI / f'fn_{symbol}.cpp'
        edit(path, 'extern "C" {', SKILL_HEADER + '\n\nextern "C" {')
        # Some callers share the conditional block with other declarations.
        edit(path, 'FE10_PROTO int fn_8011B77C(void*, p32arg);\n', '')
        edit(path, 'int fn_8011B77C(void*, u32);\n', '')
    edit(AI / 'fn_80165240.cpp', 'fn_8011B77C((u8*)u + 0x12C,', 'fn_8011B77C(u->skills,')

    for symbol in ('801F15A4', '801F1688'):
        path = UI / f'fn_{symbol}.cpp'
        edit(path, 'extern "C" {', SKILL_HEADER + '\n#include "game/rH_80112B48/unit.h"\n\nextern "C" {')
        edit(path, '''#if TARGET_PC
FE10_PROTO int fn_8011B77C(void*, p32arg);
#else
int fn_8011B77C(void*, int);
#endif
''', '')
    path = UI / 'fn_801F15A4.cpp'
    edit(path, 'struct It { int x0; u8 x4, x5; u8 p6[0x22]; };\n'
         'struct U { u8 p[0x12c]; u8 x12c[0x90]; It it[7]; };\n', '')
    edit(path, 'It* it', 'Inv* it')
    edit(path, '(it->x5 >> 2) & 1', 'it->bit4')
    edit(path, 'fn_801F15A4(U* u)', 'fn_801F15A4(Unit* u)')
    edit(path, 'fn_8011B77C(u->x12c,', 'fn_8011B77C(u->skills,')
    edit(path, 'it = u->it;', 'it = u->inv;')
    edit(path, 'it->x0 != 0', 'it->item != 0')

    path = UI / 'fn_801F1688.cpp'
    edit(path, '''struct IS { int x0; u8 x4; u8 x5a : 3; u8 x5b : 1; u8 x5c : 4; u8 p[0x22]; };
static inline BOOL isOk(IS* it) {
    return 0;
}
BOOL fn_801F1688(u8* u)''', 'BOOL fn_801F1688(Unit* u)')
    edit(path, 'IS* ', 'Inv* ')
    edit(path, '(IS*)(u + 0x1bc)', 'u->inv')
    edit(path, 'fn_8011B77C(u + 0x12c,', 'fn_8011B77C(u->skills,')
    for name in ('it', 'i2'):
        edit(path, f'{name}->x0', f'{name}->item')
        edit(path, f'{name}->x5b', f'{name}->bit10')

    for symbol, field, key in (
        ('801FB194', '    st = (void*)lbl_803CA870[0];', 'lbl_804CA4EC'),
        ('801FC014', '    void* st = (void*)lbl_803CA870[0];', 'lbl_804CA4E8'),
    ):
        path = UI / f'fn_{symbol}.cpp'
        edit(path, '#pragma auto_inline off',
             '#pragma auto_inline off\n' + SKILL_HEADER + '\n#include "combat_action_state.h"')
        edit(path, 'FE10_PROTO int fn_8011B77C(void*, p32arg);\n', '')
        edit(path, 'int fn_8011B77C(void*, u32);\n', '')
        edit(path, field, field.replace('(void*)lbl_803CA870[0]',
                                        'reinterpret_cast<CombatActionState*>(lbl_803CA870)->unit'))
        edit(path, f'fn_8011B77C((u8*)st + 0x12c, {key})',
             f'fe10_native_unit_has_skill(static_cast<Unit*>(st), {key})')

    edit(owner, 'int fn_8011B8A4(Slot* s) {', '''int fe10_native_unit_has_skill(Unit* unit, void* id) {
    return unit && fn_8011B77C(unit->skills, id);
}

int fn_8011B8A4(Slot* s) {''')


def render_callbacks(edit: Edit) -> None:
    queue = GAME / 'rJ_800799AC'
    writer = queue / 'fn_8007DEE4.cpp'
    reader = queue / 'fn_8007F874.cpp'
    edit(writer, '''    __builtin_memcpy(nodeScissor.coords, coordinates, sizeof(nodeScissor.coords));''',
         '''    short values[4];
    __builtin_memcpy(values, coordinates, sizeof(values));
    for (unsigned i = 0; i < 4; ++i) nodeScissor.coords[i] = values[i];''')
    edit(writer, 'void fn_8007E780(int a, int b) {', '''void fe10_prim2d_set_scissor_area(int x, int y, int width, int height) {
    fn_8007E74C(0, 0);
    const Fe10Prim2dNodeScissor area = {FE10_PRIM2D_SCISSOR_RECT, {x, y, width, height}};
    nodeScissor = area;
}

void fn_8007E780(int a, int b) {''')
    edit(reader, '    const short* coordinates = scissor.coords;', '    const int* coordinates = scissor.coords;')

    for symbol, rect, conditional in (
        ('801E10E4', 'r0', True), ('801EAF64', 'x4e', True), ('80223CF4', 'r0', False),
    ):
        path = UI / f'fn_{symbol}.cpp'
        edit(path, 'extern "C" {', SCISSOR_HEADER + '\n\nextern "C" {')
        declaration = 'void fn_8007E74C(void*, void*);'
        if conditional:
            declaration = ('#if TARGET_PC\nFE10_PROTO void fn_8007E74C(ptr32<const void>, '
                           'ptr32<const void>);\n#else\n' + declaration + '\n#endif')
        edit(path, declaration + '\n', '')
        edit(path, 'void fn_801E2104(void* p, void* arg);\n', '')
        edit(path, f'fn_8007E74C(fn_801E2104, &o->{rect});', f'fe10_prim2d_set_clip_rect(&o->{rect});')

    region = 'rM_8014C9F8'
    for symbol in ('8014EABC', '8014FF44'):
        path = GAME / region / f'fn_{symbol}.cpp'
        edit(path, f'#include "game/{region}/types.h"', f'#include "game/{region}/types.h"\n' + NOARG_HEADER)
        edit(path, '''#if TARGET_PC
extern FE10_PROTO void fn_8007E74C(ptr32<const void>, ptr32<const void>);
#else
extern void fn_8007E74C(void (*)(void), void*);
#endif
''', '')
        edit(path, 'fn_8007E74C(fn_8014FC58, NULL);', 'fe10_prim2d_set_noarg_before_draw(fn_8014FC58);')

    region = 'rN_8025EEF0'
    generic = 'void fn_8007E74C(void* f, void* a);'
    guarded = ('#if TARGET_PC\nFE10_PROTO void fn_8007E74C(ptr32<const void>, '
               'ptr32<const void>);\n#else\n' + generic + '\n#endif')
    for symbol, callback, rect, declaration in (
        ('802644CC', '80263B4C', 'lbl_804CC018', guarded),
        ('80287B54', '80287834', 'lbl_804CC0E0', generic),
    ):
        path = GAME / region / f'fn_{symbol}.cpp'
        edit(path, 'extern "C" {', SCISSOR_HEADER + '\n\nextern "C" {')
        edit(path, declaration + '\n', '')
        edit(path, f'void fn_{callback}(void* p, void* arg);\n', '')
        edit(path, f'fn_8007E74C(fn_{callback}, &{rect});', f'fe10_prim2d_set_scissor_rect(&{rect});')

    path = GAME / region / 'fn_802845C8.cpp'
    edit(path, 'extern "C" {', NOARG_HEADER + '\n\nextern "C" {')
    edit(path, guarded + '\n', '')
    edit(path, 'void fn_802852E0(void*);', 'void fn_802852E0(void);')
    edit(path, 'fn_8007E74C(fn_802852E0, 0);', 'fe10_prim2d_set_noarg_before_draw(fn_802852E0);')

    path = GAME / 'rO_80065D64/fn_8006E278.cpp'
    edit(path, '#include "game/rO_80065D64/types.h"',
         '#include "game/rO_80065D64/types.h"\n' + SCISSOR_HEADER)
    edit(path, 'extern void fn_80071C30(int, int);\n', '')
    edit(path, '''#if TARGET_PC
extern FE10_PROTO void fn_8007E74C(ptr32<const void>, int);
#else
extern void fn_8007E74C(void (*)(int, int), int);
#endif
''', '')
    edit(path, 'fn_8007E74C(fn_80071C30, c);', 'fe10_prim2d_set_scissor_area(c - 0x5D, 0, 0xBA, 0x1E0);')
    edit(path, '''#if TARGET_PC
extern FE10_PROTO void fn_80080C24(p32arg);
#else
extern void fn_80080C24(int);
#endif''', 'extern void fn_80080C24(const char*);')
    edit(path, '''#if TARGET_PC
extern FE10_PROTO char * fn_801246A4(void*);
extern FE10_PROTO void* fn_800C6210(p32arg, int);
#else
extern int fn_801246A4(void*);
extern void* fn_800C6210(int, int);
#endif''', 'extern const char* fn_801246A4(void*);\nextern void* fn_800C6210(const char*, u32);')


def animation_lookup(edit: Edit) -> None:
    movement = ('800FD7F0', '800FDDE8', '800FDFFC', '800FE7EC', '800FF420', '800FF998',
                '800FFEB8', '800FFFDC', '80103410')
    local_probes = tuple(EVENT / f'fn_{symbol}.cpp' for symbol in (
        *movement, '80100C70', '80101E38', '80101EEC', '80102030', '8010403C',
        '80104ABC', '80104C2C',
    )) + tuple(EVENT / f'fn_{symbol}.c' for symbol in (
        '801006F0', '801010F0', '80101568', '801021D8', '80102928', '80103638',
        '80104248',
    ))
    for path in local_probes:
        edit(path, 'typedef struct Probe { u8 pad[0x30]; void* a; } Probe;', ANIMATION_LOOKUP_HEADER)
        edit(path, 'extern void* fn_800893E4(void*, void*, Probe*);\n', '')
        if path.stem != 'fn_80104C2C':
            edit(path, 'extern void fn_80104A70(void* a, void* b);\n', '')
        if path.stem in ('fn_80104C2C', 'fn_801021D8', 'fn_80102928', 'fn_80103638'):
            edit(path, 'extern void fn_80104AA4(void* a, void* b);\n', '')
        if path.stem in ('fn_80101EEC', 'fn_80102030'):
            edit(path, 'extern void fn_80104AA4(void* a, void* b);\n', '')
        if path.stem in ('fn_80101E38', 'fn_80101EEC', 'fn_80102030'):
            edit(path, '(void*)fn_80104A70, &s)', 'fn_80104A70, &s)')
    edit(EVENT / 'fn_80103410.cpp', 'void fn_80104AA4(void* a, void* b);\n', '')
    edit(EVENT / 'fn_800FE7EC.cpp', '__fabs(p->F4C - p->F48)', '__builtin_fabsf(p->F4C - p->F48)')
    edit(EVENT / 'fn_801021D8.c', 'q = fn_800893E4(lbl_803850C8,', 'q = (Turn*)fn_800893E4(lbl_803850C8,')
    edit(EVENT / 'fn_80102928.c', 'q = fn_800893E4(lbl_80385050,', 'q = (R2928*)fn_800893E4(lbl_80385050,')
    header = '#include "game/rE_800E5DE4/mapunit.h"'
    edit(EVENT / 'fn_80103638.c', header, header + '\n' + ANIMATION_PROC_LAYOUT)
    jump = EVENT / 'fn_8010403C.cpp'
    edit(jump, '''#if TARGET_PC
extern FE10_PROTO ptr32<void> fn_800F0994(const char*);
#else
extern void* fn_800F0994(const char*);
#endif
#if TARGET_PC
extern FE10_PROTO void fn_80102928(MapUnit*, i32arg, int, int, p32arg);
#else
extern void fn_80102928(MapUnit*, void*, int, int, int);
#endif''', '''extern int fn_800F0994(const char*);
extern void* fn_80102928(MapUnit*, int, int, u16, void*);''')
    edit(jump, 'void PA(MapUnit* u, const char* name, int a, int b, int c)',
         'void PA(MapUnit* u, const char* name, int a, u16 b, void* c)')

    for symbol in movement:
        path = EVENT / f'fn_{symbol}.cpp'
        edit(path, '''    u8 pad0[0x18];
    void* v18;      /* 0x18 */
    u8 pad1C[0x14];
    MapUnit* unit;''', '''    u8 beforeParent[FE10_PROC_PARENT_OFFSET];
    void* v18;
    u8 afterParent[FE10_PROC_PAYLOAD_OFFSET - FE10_PROC_PARENT_OFFSET - sizeof(void*)];
    MapUnit* unit;''')
        edit(path, 'struct Spawn {\n    u8 pad[0x30];', 'struct Spawn {\n    u8 pad[FE10_PROC_PAYLOAD_OFFSET];')
        process_view(edit, path, 'P46B0')

    for symbol in ('80100C70', '80101E38'):
        path = EVENT / f'fn_{symbol}.cpp'
        for name in ('R1E38', 'R2CD8'):
            process_view(edit, path, name)
    edit(EVENT / 'fn_80100C70.cpp', 'MapUnit* u; void* a; void* b; u8 pad3C[4]; s16 h40; } R2CD8;',
         'MapUnit* u; int a; int b; u8 pad3C[4]; s16 h40; } R2CD8;')
    edit(EVENT / 'fn_80100C70.cpp', 'Make2CD8(MapUnit* u, void* a, void* b, void* parent)',
         'Make2CD8(MapUnit* u, int a, int b, void* parent)')

    for symbol in ('80101EEC', '80102030'):
        path = EVENT / f'fn_{symbol}.cpp'
        edit(path, 'struct UProc {\n    u8 pad0[0x30];', 'struct UProc {\n    u8 pad0[FE10_PROC_PAYLOAD_OFFSET];')
    for symbol, extension in (('800FCD10', 'cpp'), ('800FCD10_m10', 'c'), ('8010436C', 'cpp')):
        path = EVENT / f'fn_{symbol}.{extension}'
        header = '#include "game/rE_800E5DE4/mapunit.h"'
        edit(path, header, header + '\n' + ANIMATION_PROC_LAYOUT)
        name = 'Mv2' if symbol == '8010436C' else 'UProc'
        edit(path, f'struct {name} {{\n    u8 pad0[0x30];', f'struct {name} {{\n    u8 pad0[FE10_PROC_PAYLOAD_OFFSET];')

    for symbol in ('801021D8.c', '8010403C.cpp'):
        path = EVENT / f'fn_{symbol}'
        process_view(edit, path, 'R21D8')
        edit(path, 'struct Jump {\n    u8 pad[0x30];', 'struct Jump {\n    u8 pad[FE10_PROC_PAYLOAD_OFFSET];')
    edit(EVENT / 'fn_801021D8.c', 'struct Turn {\n    u8 pad[0x30];', 'struct Turn {\n    u8 pad[FE10_PROC_PAYLOAD_OFFSET];')
    for symbol, name in (('80102928', 'R2928'), ('80104248', 'R4248')):
        edit(EVENT / f'fn_{symbol}.c', f'struct {name} {{\n    u8 pad[0x30];',
             f'struct {name} {{\n    u8 pad[FE10_PROC_PAYLOAD_OFFSET];')
    for name in ('P3034', 'PC', 'P354C', 'P36D0', 'P3778', 'P37D4', 'P3CE4', 'P431C', 'P45F4', 'P46B0'):
        process_view(edit, EVENT / 'fn_80103638.c', name)
    for symbol in ('801006F0', '801010F0', '80101568'):
        process_view(edit, EVENT / f'fn_{symbol}.c', 'MC')

    for symbol in ('80104ABC', '80104C2C'):
        animation_script_identity(edit, EVENT / f'fn_{symbol}.cpp')


def process_view(edit: Edit, path, name: str) -> None:
    edit(path, f'struct {name} {{ u8 pad[0x30];', f'struct {name} {{ u8 pad[FE10_PROC_PAYLOAD_OFFSET];')


def animation_script_identity(edit: Edit, path) -> None:
    classes = [
        (0x000, 0x20, 'lbl_80385050', ''), (0x020, 0x20, 'lbl_80385070', ''),
        (0x040, 0x20, 'lbl_80385090', ''), (0x060, 0x18, 'lbl_803850B0', ''),
        (0x078, 0x30, 'lbl_803850C8', ''), (0x0A8, 0x28, 'lbl_803850C8', ' + 0x30'),
        (0x0D0, 0x28, 'lbl_80385120', ''), (0x0F8, 0x28, 'lbl_80385148', ''),
        (0x120, 0x28, 'lbl_80385148', ' + 0x28'), (0x148, 0x30, 'lbl_80385198', ''),
        (0x178, 0xC8, 'lbl_803851C8', ''), (0x240, 0x158, 'lbl_80385290', ''),
        (0x398, 0x34, 'lbl_803853E8', ''), (0x3CC, 0x34, 'lbl_8038541C', ''),
        (0x400, 0xC8, 'lbl_80385450', ''), (0x4C8, 0xB4, 'lbl_80385518', ''),
        (0x57C, 0xAC, 'lbl_803855CC', ''), (0x628, 0x50, 'lbl_80385678', ''),
    ]
    finding = path.stem == 'fn_80104C2C'
    if finding:
        edit(path, '/* Same stand-in statics as fn_80104ABC.cpp: the classes live in one data block at lbl_80385050. */\n', '')
        classes.extend(((0x350, 0x48, 'lbl_803853A0', ''), (0x31C, 0x34, 'lbl_8038536C', ''),
                        (0x434, 0x4C, 'lbl_80385484', ''), (0x480, 0x48, 'lbl_803854D0', '')))
    else:
        edit(path, '''/* The map-unit process classes live in one data block at lbl_80385050. The
 * original addresses all of them off one base register (addi rN, rBase, 0x0),
 * which only file statics reproduce. Offsets match the lbl_ symbols, the block
 * base is lbl_80385050 in all three functions (read from the asm). */
''', '')
    labels = sorted({label for offset, size, label, displacement in classes})
    for offset, size, label, displacement in classes:
        old = f'c{offset:03X}'
        if finding:
            size = {0x240: 0xDC, 0x400: 0x34}.get(offset, size)
        edit(path, f'static u8 {old}[0x{size:X}];\n', '')
        if not finding or offset not in (0x040, 0x060, 0x178):
            edit(path, f'({old}', '(' + label + displacement)
    edit(path, 'extern "C" {', 'extern "C" {\n' + '\n'.join(f'extern u8 {label}[];' for label in labels))


def timed_text(edit: Edit) -> None:
    header = '#include "native_timed_text.h"'
    draw = GAME / 'rO_80065D64/fn_8006E278.cpp'
    prelude = '#include "prim2d_node_scissor.h"'
    edit(draw, prelude, prelude + '\n' + header)
    edit(draw, '''#if TARGET_PC
extern FE10_PROTO char* fn_800D0864(p32arg);
#else
extern char* fn_800D0864(int);
#endif''', 'extern const char* fn_800D0864(const char*);')
    edit(draw, 'void fn_80074718(int x, int y, int mid) {\n    char* s = fn_800D0864(mid);',
         'void fn_80074718(int x, int y, const char* mid) {\n    const char* s = fn_800D0864(mid);')
    edit(draw, 'fn_800CA3DC(1.0f, s, -1)', 'fn_800CA3DC(s, -1, 1.0f)')
    for text in ('fn_80118C44(b)', 'fn_80118F00(a)'):
        edit(draw, f'fn_800CA3DC(1.0f, {text}, -1)', f'fn_800CA3DC({text}, -1, 1.0f)')
    edit(draw, 'extern int fn_800CA3DC(f32, const char*, int);', 'extern int fn_800CA3DC(const char*, int, f32);')

    text = GAME / 'rF_8017F400/fn_801AD0D0.cpp'
    edit(text, '#include "native_text_draw_proc.h"',
         '#include "native_text_draw_proc.h"\n' + ANIMATION_LOOKUP_HEADER + '\n' + header)
    edit(text, '''typedef struct TText {
    u8 pad[0x31];
    u8 state;     /* 0x31 */
    u8 alpha;     /* 0x32 */
    u8 x33;       /* 0x33 */
    s16 t;        /* 0x34 */
    s16 fadeIn;   /* 0x36 */
    s16 wait;     /* 0x38 */
    s16 fadeOut;  /* 0x3A */
    s16 x;        /* 0x3C */
    s16 y;        /* 0x3E */
    u8 pad40[4];
    u32 text;     /* 0x44 */
} TText;''', 'typedef Fe10TimedTextProc TText;')
    edit(text, '''typedef struct TText2 {
    u8 pad[0x30];
    s8 id;        /* 0x30 */
    u8 state;     /* 0x31 */
    u8 alpha;     /* 0x32 */
    u8 x33;       /* 0x33 */
    s16 t;        /* 0x34 */
    s16 fadeIn;   /* 0x36 */
    s16 wait;     /* 0x38 */
    s16 fadeOut;  /* 0x3A */
    s16 x;        /* 0x3C */
    s16 y;        /* 0x3E */
    u8 pad40[4];
    u32 text;     /* 0x44 */
    u8 x48;       /* 0x48 */
} TText2;''', '')
    edit(text, 'extern void fn_80074718(int x, int y, u32 t);\n', '')
    edit(text, 'extern void fn_800893E4(void* cls, void* cb, void* arg);\n', '')
    edit(text, 'TText2*', 'TText*')
    edit(text, 'u32 text, int fade', 'const char* text, int fade')
    edit(text, 'fn_800D0864((const char*)p->text)', 'fn_800D0864(p->text)')
    edit(text, 'int fn_801ADCE4(TText* p, FadeArg* a) {', '''Proc* fn_801ADCE4(Proc* proc, void* context) {
    TText* p = reinterpret_cast<TText*>(proc);
    FadeArg* a = static_cast<FadeArg*>(context);''')
    edit(text, '(void*)fn_801ADCE4, &lbl_804CB9B0', 'fn_801ADCE4, &lbl_804CB9B0')

    event = GAME / 'rD_8008E3B4'
    for symbol in ('80092D04', '80092F74', '80095514'):
        path = event / f'fn_{symbol}.cpp'
        edit(path, '''#if TARGET_PC
FE10_PROTO void fn_801ADB38(s16 a, s16 b, int c, ptr32<const void>, int e, int f, int g, void* parent);
FE10_PROTO void fn_801ADC34(s8 a, s16 b, s16 c, ptr32<const void>, int e, void* parent);
#else
void fn_801ADB38(s16 a, s16 b, int c, char* d, int e, int f, int g, void* parent);
void fn_801ADC34(s8 a, s16 b, s16 c, char* d, int e, void* parent);
#endif''', header)
        old = 'i32arg name, int d, int e, ...' if symbol == '80092D04' else 'ptr32<const void>, int d, int e'
        edit(path, f'''#if TARGET_PC
FE10_PROTO void fn_801ADA54(s16 a, s16 b, {old});
#else
void fn_801ADA54(s16 a, s16 b, char* name, int d, int e, void* parent);
#endif''', '')
    edit(event / 'fn_80092D04.cpp', 'fn_801ADA54(a, b, name, d, e, fn_8009E898());',
         'fn_801ADA54(a, b, name, d, e);')
