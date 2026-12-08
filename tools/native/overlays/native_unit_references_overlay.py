"""Keep the recovered unit and procedure references at their native width."""

from native_call_overlay import Edit, GAME, automatic


AUTO_HEADER = '#include "game/auto/m2c_prelude.h"'
WIDGET_HEADER = '#include "widget_counter_proc.h"'


def unit_reference_edits(edit: Edit) -> None:
    ai_unit_edits(edit)
    widget_counter_edits(edit)
    screen_filter_edits(edit)
    chapter_record_edits(edit)


def ai_unit_edits(edit: Edit) -> None:
    # These AI commands carry the encoded person-name field from the resource.
    source = automatic('80170BF8')
    edit(source, 'FE10_PROTO s8 * fn_8012CE54(void *);',
         'FE10_PROTO void *fn_8012CE54(void *);\n'
         'FE10_PROTO u32 fe10_native_unit_flags_low(const void *);')
    edit(source, 's32 fn_80170BF8(s32 arg0)', 's32 fn_80170BF8(u32 person_name)')
    edit(source, '    s32 temp_r3;\n    s8 *temp_r3_2;', '    u32 flags;\n    void *unit;')
    edit(source, '    temp_r3_2 = fn_8012CE54(arg0);\n    if (temp_r3_2 == NULL)',
         '    unit = fn_8012CE54(fe10_p32(person_name));\n    if (unit == NULL)')
    edit(source, '    temp_r3 = M2C_FIELD(temp_r3_2, s32 *, 0x10C);\n'
         '    if (temp_r3 & 4)', '    flags = fe10_native_unit_flags_low(unit);\n    if (flags & 4)')
    edit(source, '    return (temp_r3 & 0x98) == 0;', '    return (flags & 0x98) == 0;')
    caller = GAME / 'rM_8014C9F8/fn_80158C8C.cpp'
    edit(caller, 'extern u32 fn_80170BF8(u32);', 'extern int fn_80170BF8(u32);')
    edit(caller, 'extern FE10_PROTO u8* fn_8012CE54(p32arg);',
         'extern FE10_PROTO u8* fn_8012CE54(void*);\n'
         'extern FE10_PROTO u32 fe10_native_unit_flags_low(const void*);')
    edit(caller, '*(u32*)(fn_8012CE54(c->x) + 0x10C)',
         'fe10_native_unit_flags_low(fn_8012CE54(fe10_p32(c->x)))')
    edit(caller, 'fn_8012CE54(c->x)', 'fn_8012CE54(fe10_p32(c->x))')

    # The canonical unit writer assigns ptr[3]. The rendered AI records and
    # the assembly for the resource check both use it as a resource name.
    selection = GAME / 'rH_80112B48/fn_801282F0.cpp'
    edit(selection, 'void fn_801294C8(Unit* u, void* id) {',
         'u32 fe10_native_unit_flags_low(const Unit* unit) {\n'
         '    return unit->flags10C;\n'
         '}\n\n'
         'const char* fe10_native_unit_retreat_rule(const Unit* unit) {\n'
         '    return static_cast<const char*>(unit->ptr[3]);\n'
         '}\n\nvoid fn_801294C8(Unit* u, void* id) {')
    source = automatic('8016335C')
    edit(source, 'FE10_PROTO void * fn_80076F54(char *);',
         'FE10_PROTO void *fn_80076F54(const char *);\n'
         'FE10_PROTO const char *fe10_native_unit_retreat_rule(const void *);')
    edit(source, 'fn_80076F54(M2C_FIELD(arg0, s32 *, 0x3A0))',
         'fn_80076F54(fe10_native_unit_retreat_rule(arg0))')
    source = GAME / 'rQ_80163178/fn_80163178.cpp'
    edit(source, '#if TARGET_PC\nFE10_PROTO u8* fn_80076F54(p32arg);\n'
         '#else\nu8* fn_80076F54(u32);\n#endif',
         'u8* fn_80076F54(const char*);\n'
         'const char* fe10_native_unit_retreat_rule(const Unit*);')
    edit(source, 'fn_80076F54(u->w3A0)', 'fn_80076F54(fe10_native_unit_retreat_rule(u))')

    # All references to the original .sbss word are covered by this loader.
    edit(automatic('80165728'), 'extern s32 lbl_804CB8C0;', 'void *lbl_804CB8C0;')
    search = GAME / 'rQ_80163178'
    edit(search / 'common.h', 'virtual int at(int, int, int);', 'virtual int at(Unit*, int, int);')
    edit(search / 'fn_8016A280.cpp', 'f->at((int)t, (s16)x, (s16)y)', 'f->at(t, (s16)x, (s16)y)')


def widget_counter_edits(edit: Edit) -> None:
    for symbol in ('80177348', '8017735C', '801773BC'):
        edit(automatic(symbol), AUTO_HEADER, AUTO_HEADER + '\n' + WIDGET_HEADER)
    source = automatic('80177348')
    edit(source, '''    s8 *temp_r4;

    temp_r4 = M2C_FIELD(arg0, s8 **, 0x30);
    M2C_FIELD(temp_r4, s32 *, 0x30) = (s32) (M2C_FIELD(temp_r4, s32 *, 0x30) - 1);''',
         '    WidgetCounterChild *child = (WidgetCounterChild *)arg0;\n    --child->owner->count;')
    source = automatic('8017735C')
    edit(source, 'FE10_PROTO void fn_80081A90(void *);',
         'FE10_PROTO void fn_80081A90(struct Proc *);')
    edit(source, '''s32 fn_8017735C(s8 *arg0, u32 arg1) {
    if ((u32) M2C_FIELD(arg0, u32 *, 0x30) == arg1) {
        fn_80081A90(M2C_FIELD(arg0, s32 *, 0x18));
    }
    return 0;
}''', '''struct Proc *fn_8017735C(struct Proc *proc, void *owner) {
    WidgetCounterChild *child = (WidgetCounterChild *)proc;
    if (child->owner == owner) {
        fn_80081A90(*(struct Proc **)((u8 *)proc + FE10_PROC_PARENT_OFFSET));
    }
    return NULL;
}''')
    source = automatic('801773BC')
    edit(source, '        M2C_FIELD(t, s32 *, 0x30) = 0;', '        ((WidgetCounter *)t)->count = 0;')

    effects = GAME / 'rR_80175E5C'
    source = effects / 'fn_80176B0C.cpp'
    header = '#include "game/rR_80175E5C/types.h"'
    edit(source, header, header + '\n' + WIDGET_HEADER)
    edit(source, 'FE10_PROTO void fn_801C6D98(f32, f32, i32arg, int);',
         'FE10_PROTO void fn_801C6D98(int value, int plus, f32 x, f32 y);')
    edit(source, 'void fn_801DBD98(int x, int y, void* p) {\n    fn_801C6D98(x, y, p, 0);',
         'void fn_801DBD98(int x, int y, int value, int unused) {\n    fn_801C6D98(value, 0, x, y);')
    edit(source, '''    void* p = fn_80081050(lbl_80387A40, parent);
    F(p, u8*, 0x30) = o;
    F(o, int, 0x30)++;
    return p;''', '''    WidgetCounterChild* child = (WidgetCounterChild*)fn_80081050(lbl_80387A40, parent);
    child->owner = (WidgetCounter*)o;
    ++child->owner->count;
    return child;''')
    source = effects / 'fn_80175E7C.cpp'
    edit(source, header, header + '\n' + WIDGET_HEADER)
    edit(source, 'FE10_PROTO void fn_800893E4(void*, void*, p32arg);',
         'FE10_PROTO Proc* fn_800893E4(void*, Proc* (*)(Proc*, void*), void*);')
    edit(source, 'FE10_PROTO void fn_8017735C(void* p, ptr32<const void>);',
         'FE10_PROTO Proc* fn_8017735C(Proc*, void*);')
    edit(source, 'void fn_80177390(int a) {\n    fn_800893E4(lbl_80387A40, fn_8017735C, a);',
         'void fn_80177390(void* owner) {\n    fn_800893E4(lbl_80387A40, fn_8017735C, owner);')
    edit(source, 'void fn_801773A8(u8* p) {\n    if (F(p, int, 0x30) != 0) return;',
         'void fn_801773A8(u8* p) {\n    if (((WidgetCounter*)p)->count != 0) return;')


def screen_filter_edits(edit: Edit) -> None:
    directory = GAME / 'rR_80175E5C'
    header = '#include "screen_filter_proc.h"'
    setup = directory / 'fn_8017ABE4.cpp'
    edit(setup, '''struct C4 { u8 r, g, b, a; };
struct Filter {
    u8* base;
    int a;
    int b;
    int c;
    int d;
    int w14, w18, w1C, w20;
    u8 mode;
    u8 a1;
    u8 a2;
    u8 n;
    s16 x28;
    u8 x2a;
    C4 col;
};
struct Panel {
    u8 pad[0x30];
    Filter* f;
    s16 h34, h36, h38, h3A, h3C, h3E;
    u8 b40;
};''', header + '\ntypedef ScreenFilterColor C4;\n'
         'typedef ScreenFilter Filter;\ntypedef ScreenFilterProc Panel;')
    edit(setup, 'fn_80078CCC(0x30, lbl_804CA7C8, 0)', 'fn_80078CCC(sizeof(Filter), lbl_804CA7C8, 0)')
    for old, new in (('h34', 't'), ('h36', 'dur'), ('h38', 'from'), ('h3A', 'to'),
                     ('h3C', 'mode'), ('h3E', 'wait'), ('b40', 'owns_display')):
        edit(setup, 'p->' + old, 'p->' + new)

    fade = directory / 'fn_8017B040.cpp'
    prefix = '#include "game/rR_80175E5C/types.h"'
    edit(fade, prefix, prefix + '\n' + header)
    edit(fade, '''struct Filter { u8 pad[0x26]; u8 a2; };
struct FadeIn {
    u8 pad0[0x30];
    Filter* f;  /* 0x30 */
    u16 t;      /* 0x34 */
    u16 dur;    /* 0x36 */
    u16 from;   /* 0x38 */
    u16 to;     /* 0x3A */
    u8 pad3C[2];
    s16 wait;   /* 0x3E */
};''', 'typedef ScreenFilter Filter;\ntypedef ScreenFilterProc FadeIn;')
    edit(fade, 'void fn_8017B638(Filter* o);\nvoid fn_80010788(int, int, void*, void*);',
         'void fn_8017B638(void* o);\nvoid fn_80010788(int, u8, void*, void*);')
    edit(fade, 'fn_80010788(3, 0x9C, fn_8017B638, o->f);',
         'fn_80010788(3, 0x9C, (void*)fn_8017B638, o->f);')

    draw = directory / 'fn_8017B638.cpp'
    edit(draw, '''struct C4 { u8 r, g, b, a; };

struct Filter {
    u8* base;
    int a;
    int b;
    int c;
    int d;
    u8 pad14[0x24 - 0x14];
    u8 mode;
    u8 a1;
    u8 a2;
    u8 n;
    s16 x28;
    u8 x2a;
    C4 col;
};''', header + '\ntypedef ScreenFilterColor C4;\ntypedef ScreenFilter Filter;')
    edit(draw, 'void fn_8017B638(Filter* o) {',
         'void fn_8017B638(void* context) {\n    Filter* o = (Filter*)context;')

    for address in ('8017C150', '8017C1AC', '8017C1E0', '8017C298'):
        edit(automatic(address), AUTO_HEADER, AUTO_HEADER + '\n' + header)
    end = automatic('8017C150')
    edit(end, 'FE10_PROTO void fn_80011CBC(void*, void *);',
         'FE10_PROTO void fn_80011CBC(void (*)(void *), void *);')
    edit(end, '''extern u8 fn_8017AFF4[0x4c];
void fn_8017C150(u8 *arg0) {
    s32 *p = (s32*)(arg0 + 0x30);
    if (*p != 0) {
        fn_80011CBC(fn_8017AFF4, *p);
        *p = 0;
    }
    if (arg0[0x40] != 0) {''', '''void fn_8017AFF4(void *);
void fn_8017C150(ScreenFilterProc *proc) {
    if (proc->f != NULL) {
        fn_80011CBC(fn_8017AFF4, proc->f);
        proc->f = NULL;
    }
    if (proc->owns_display != 0) {''')
    release = directory / 'fn_80175E7C.cpp'
    edit(release, '#define F(p, t, o)', header + '\n#define F(p, t, o)')
    edit(release, '''void fn_8017AFF4(void** p) {
    if (p != NULL && p != NULL) {
        if (*p != NULL) fn_80079978(*p);
        fn_80078E24(p);
    }
}''', '''void fn_8017AFF4(void* context) {
    ScreenFilter* filter = (ScreenFilter*)context;
    if (filter != NULL) {
        if (filter->base != NULL) fn_80079978(filter->base);
        fn_80078E24(filter);
    }
}''')
    for address in ('8017C1AC', '8017C1E0'):
        source = automatic(address)
        edit(source, 's8 *arg0, s16 arg1', 'ScreenFilterProc *proc, s16 arg1')
        edit(source, '(s16) M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), u8 *, 0x26)', 'proc->f->a2')
        for offset, field in (('38', 'from'), ('3A', 'to'), ('34', 't'), ('36', 'dur')):
            edit(source, f'M2C_FIELD(arg0, s16 *, 0x{offset})', 'proc->' + field)
    visitor = automatic('8017C298')
    edit(visitor, 's8 *fn_8017C298(s8 *arg0, u16 *arg1) {\n'
         '    if ((u16) *arg1 != (u16) M2C_FIELD(arg0, u16 *, 0x3C)) {',
         'void *fn_8017C298(void *arg0, void *arg1) {\n'
         '    if (*(const u16 *)arg1 != ((ScreenFilterProc *)arg0)->mode) {')
    edit(automatic('8017C2B0'), 'extern u8 fn_8017C298[0x18];', 'void *fn_8017C298(void *, void *);')


def chapter_record_edits(edit: Edit) -> None:
    table = GAME / 'rP_80105B04/fn_8010B094.cpp'
    # The loader aliases the ISBIN bytes. The original loop advances by 0xB4.
    edit(table, '    char* name;  /* 0 */', '    u8 name[4];  /* 0 */')
    for field in ('a', 'b'):
        edit(table, f'    char* {field}[3];', f'    u8 {field}[3][4];')
        edit(table, f'if (r->{field}[i]) {{',
             f'if (const char* entry = (const char*)fe10_p32(fe10_ld32(r->{field}[i]))) {{')
        edit(table, f', r->{field}[i]);', ', entry);')
    edit(table, '};\nextern "C" {',
         '};\ntypedef char ItemRecSize[sizeof(ItemRec) == 0xB4 ? 1 : -1];\nextern "C" {')
    edit(table, 'fn_80291188(p->name, name)', 'fn_80291188((const char*)fe10_p32(fe10_ld32(p->name)), name)')
    source = automatic('80062380')
    edit(source, 'u8 fn_80092E10(s8 *);', 'u8 fn_80092E10(void *);')
    edit(source, '    s8 *var_r30;', '    const char *var_r30;')
    edit(source, '    var_r30 = arg1;', '    var_r30 = (const char *)arg1;')
    edit(source, 'var_r30 = M2C_FIELD(fn_8010B094(M2C_FIELD(arg0, u8 *, 0x10)), s32 *, 8);',
         'const u8 *record = fn_8010B094((u8)arg0[0x10]);\n'
         '            var_r30 = record ? fe10_p32(fe10_ld32(record + 8)) : NULL;')
    edit(source, 'M2C_UNK strcpy();', 'char *strcpy(char *, const char *);')
    edit(source, 'strcpy(arg0 + 0x914, var_r30);',
         'if ((const char *)arg0 + 0x914 != var_r30) {\n'
         '                strcpy((char *)arg0 + 0x914, var_r30);\n'
         '            }')
