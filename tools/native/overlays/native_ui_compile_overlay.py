"""Compile mixed CodeWarrior UI extracts as C++ with native declarations."""

from native_call_overlay import Edit, GAME


UI = GAME / 'rI_801DD7D4'
NATIVE_CPP_SOURCES = frozenset((UI / f'fn_{symbol}.c').as_posix() for symbol in (
    '801E163C', '801E2924', '80214C00', '8021A8F4', '802225E8', '802267D8', '8022A8A0',
))

TEXT_HEADER = '#include "native_ui_text.h"'
WIDGET_HEADER = '#include "native_widget_layout.h"'
SCISSOR_HEADER = '#include "prim2d_node_scissor.h"'


def ui_compile_edits(edit: Edit) -> None:
    node_scissor(edit)
    grid_draw(edit)
    text_label(edit)
    widget_transform(edit)
    stat_change(edit)
    panel_constructors(edit)
    skill_selection(edit)
    remaining_widget_calls(edit)


def node_scissor(edit: Edit) -> None:
    directory = GAME / 'rJ_800799AC'
    writer = directory / 'fn_8007DEE4.cpp'
    reader = directory / 'fn_8007F874.cpp'
    previous = '#include "prim2d_node_noarg.h"'
    edit(writer, previous, SCISSOR_HEADER + '\n\nstatic Fe10Prim2dNodeScissor nodeScissor;')
    edit(reader, previous, SCISSOR_HEADER)
    edit(writer, '    nodeNoArg = 0;',
         '    nodeScissor.kind = FE10_PRIM2D_NO_SCISSOR;\n    nodeNoArg = 0;')
    edit(writer, '''    if (fe10_prim2d_node_noarg(n) != nodeNoArg) return 1;''', '''    if (fe10_prim2d_node_noarg(n) != nodeNoArg) return 1;
    const Fe10Prim2dNodeScissor saved = fe10_prim2d_node_scissor(n);
    if (saved.kind != nodeScissor.kind) return 1;
    if (saved.kind != FE10_PRIM2D_NO_SCISSOR &&
        fn_8017F418(saved.coords, nodeScissor.coords, sizeof(saved.coords)) != 0) return 1;''')
    edit(writer, '''            lbl_804CB5C0->cursor = n + FE10_PRIM2D_NODE_BYTES;
            fe10_prim2d_node_set_noarg(n, nodeNoArg);''',
         '''            lbl_804CB5C0->cursor = n + FE10_PRIM2D_NODE_WITH_SCISSOR;
            fe10_prim2d_node_set_noarg(n, nodeNoArg);
            fe10_prim2d_node_set_scissor(n, nodeScissor);''')
    edit(writer, 'void fn_8007E780(int a, int b) {', '''static void setScissorRect(const void* coordinates, Fe10Prim2dScissorKind kind) {
    fn_8007E74C(0, 0);
    __builtin_memcpy(nodeScissor.coords, coordinates, sizeof(nodeScissor.coords));
    nodeScissor.kind = kind;
}

void fe10_prim2d_set_clip_rect(const void* bounds) {
    setScissorRect(bounds, FE10_PRIM2D_CLIP_BOUNDS);
}

void fe10_prim2d_set_scissor_rect(const void* rect) {
    setScissorRect(rect, FE10_PRIM2D_SCISSOR_RECT);
}

void fn_8007E780(int a, int b) {''')
    edit(reader, '/* Draw one node */', '''static u32 clampClipCoordinate(short coordinate) {
    if (coordinate < 0) return 0;
    if (coordinate > 0x7FF) return 0x7FF;
    return coordinate;
}

static void applyScissorRect(const Fe10Prim2dNodeScissor& scissor) {
    const short* coordinates = scissor.coords;
    if (scissor.kind == FE10_PRIM2D_CLIP_BOUNDS) {
        u32 x = clampClipCoordinate(coordinates[0]);
        u32 y = clampClipCoordinate(coordinates[1]);
        fn_803080DC(x, y, clampClipCoordinate(coordinates[2]) - x,
                    clampClipCoordinate(coordinates[3]) - y);
    } else {
        fn_803080DC(coordinates[0], coordinates[1], coordinates[2], coordinates[3]);
    }
}

/* Draw one node */''')
    edit(reader, '''        Fe10Prim2dNodeNoArg callback = fe10_prim2d_node_noarg(n);
        if (callback) {
            callback();
        } else {''', '''        Fe10Prim2dNodeNoArg callback = fe10_prim2d_node_noarg(n);
        const Fe10Prim2dNodeScissor scissor = fe10_prim2d_node_scissor(n);
        if (callback) {
            callback();
        } else if (scissor.kind != FE10_PRIM2D_NO_SCISSOR) {
            applyScissorRect(scissor);
        } else {''')


def grid_draw(edit: Edit) -> None:
    path = UI / 'fn_8022A8A0.c'
    old_text_call = 'void fn_800CB3A8(int, int, int, int, int, const char *, float, float, ...);'
    edit(path, 'extern "C" ' + old_text_call + '\n', '')
    edit(path, old_text_call, TEXT_HEADER + '\n' + SCISSOR_HEADER)
    for old, new in (
        ('int fn_800CB0FC(int, float);', ''),
        ('int fn_800CB0FC(int, f32);', ''),
        ('void fn_8007E154(void);', 'extern "C" void fn_8007E154(void);'),
        ('void fn_8007E164(void);', 'extern "C" void fn_8007E164(void);'),
        ('void fn_8007E720(float);', 'extern "C" void fn_8007E720(float);'),
        ('void fn_8007E7B4(void);', 'extern "C" void fn_8007E7B4(void);'),
        ('extern unsigned int lbl_804CB700;', 'extern "C" volatile unsigned int lbl_804CB700;'),
        ('extern float lbl_804CFD48, lbl_804CFD4C;', 'extern "C" const float lbl_804CFD48, lbl_804CFD4C;'),
        ('extern const char lbl_80389464[26];', 'extern "C" const char lbl_80389464[26];'),
        ('extern char lbl_80389464[];', 'extern const char lbl_80389464[];'),
        ('extern char __files[];', 'extern "C" char __files[];'),
        ('extern "C" void fn_80211B98(FE10Static801DFE84 *self, unsigned char *item);', ''),
        ('extern "C" void fn_80211EB4(FE10Static801DFE84 *self, unsigned char *item);', ''),
        ('extern "C" void* fn_800D0864(const char*);', ''),
        ('void fn_800CB3A8(s16, s16, int, int, int, const char*, f32, f32, ...);', ''),
        ('extern "C" int fn_800CABA0(void *, int, float);', ''),
        ('extern void *fn_801E2204(void *, unsigned short *, unsigned short *);', ''),
        ('void *fn_801E2204(void *self, unsigned short *out, unsigned short *pos);', ''),
        ('const unsigned char *fn_8022B6DC(void *, int, int);', ''),
        ('const unsigned char *fn_8022B6DC(void *mode, int column, int row);', ''),
        ('extern "C" const char* fn_8022B6DC(int k, int x, int y);',
         'extern "C" char* fn_8022B6DC(int k, int x, int y);'),
        ('    void *layout;', '    int layout;'),
        ('    fn_8007E74C((void *)fn_801E2104, w->clip);', '    fe10_prim2d_set_clip_rect(w->clip);'),
        ('int fn_800CA3DC(const char *, int, float);', 'extern "C" int fn_800CA3DC(const char *, int, float);'),
        ('void fn_8007E174(int, int);', 'extern "C" void fn_8007E174(void*, unsigned short);'),
        ('#if TARGET_PC\nFE10_PROTO void fn_8007E174(p32arg, u16);\n'
         '#else\nvoid fn_8007E174(int, u16);\n#endif', 'void fn_8007E174(void*, u16);'),
        ('fn_800CB0FC(-1, lbl_804CFD48)', 'fn_800CB0FC(lbl_804CFD48, -1)'),
        ('fn_800CB0FC(-1, scale)', 'fn_800CB0FC(scale, -1)'),
        ('__fmadds((short)w->cellHeight(), lbl_804CFD50, w->scroll)',
         '__builtin_fmaf((short)w->cellHeight(), lbl_804CFD50, w->scroll)'),
        ('__fnmsubs((short)w->cellHeight(), lbl_804CFD50, w->scroll)',
         '-__builtin_fmaf((short)w->cellHeight(), lbl_804CFD50, -w->scroll)'),
        ('            void *layout = w->layout;\n'
         '            label = (const char *)::fn_8022B6DC(layout, (short)col, (short)(row + w->firstRow()));',
         '            label = fn_8022B6DC(w->layout, (short)col, (short)(row + w->firstRow()));'),
        ('fn_800CABA0((void *)label, -1, lbl_804CFD48)', 'fn_800CABA0(lbl_804CFD48, label, -1)'),
        ('rd_fn_802114BC::fn_800CB3A8(x + dx, y + dy, 1, 0, 0, label, scale, lbl_804CFD4C);',
         'fn_800CB3A8(scale, lbl_804CFD4C, (int)(x + dx), (int)(y + dy), 1, 0, 0, "%s", label);'),
    ):
        edit(path, old, new)
    edit(path, 'extern extern "C" ', 'extern "C" ')


def text_label(edit: Edit) -> None:
    path = UI / 'fn_801E163C.c'
    edit(path, 'int fn_800CB0FC(int, float);',
         TEXT_HEADER + '\n' + WIDGET_HEADER + '\n' + SCISSOR_HEADER + '\n\nextern "C" {')
    edit(path, 'void fn_8007E74C(void *, void *);\n', '')
    edit(path, 'extern const float lbl_804CF8B8, lbl_804CF8BC;', 'extern const float lbl_804CF8B8, lbl_804CF8BC;\n}')
    edit(path, 'typedef struct FE10Rgba8232380 { unsigned char r, g, b, a; } FE10Rgba8232380;\n', '')
    edit(path, 'typedef struct Rect4E205C { short a, b, c, d; } Rect4E205C;\n'
         'void fn_801E2104(void *, Rect4E205C *);\nvoid fn_80080508(void *);',
         'extern "C" {')
    edit(path, 'void fn_80080C24(char *);', 'void fn_80080C24(const char *);')
    edit(path, 'void fn_8007E174(int, int);', 'void fn_8007E174(void*, unsigned short);')
    edit(path, 'extern void *fn_801E2204(void *, unsigned short *, unsigned short *);',
         'void *fn_801E2204(const WF*, short*, const short*);\n}')
    edit(path, '    unsigned char color[4];\n    unsigned char *p;\n    unsigned char *q;',
         '    const WF* widget = reinterpret_cast<const WF*>(self);')
    edit(path, '    x = *(short *)(self + 0x1e);\n    y = *(short *)(self + 0x20);',
         '    x = widget->tx;\n    y = widget->ty;')
    edit(path, 'fn_800CB0FC(-1, lbl_804CF8B8)', 'fn_800CB0FC(lbl_804CF8B8, -1)')
    edit(path, '''        short height = *(short *)(self + 0x18) - *(short *)(self + 0x14);
        short width = *(short *)(self + 0x16) - *(short *)(self + 0x12);
        *(short *)(self + 0x48) = 0;
        *(short *)(self + 0x4a) = 0;
        *(short *)(self + 0x4c) = width;
        *(short *)(self + 0x4e) = height;
        fn_801E2204(self, (unsigned short *)(self + 0x48), (unsigned short *)(self + 0x48));
        fn_801E2204(self, (unsigned short *)(self + 0x4c), (unsigned short *)(self + 0x4c));
        fn_8007E154();
        fn_8007E74C((void *)fn_801E2104, self + 0x48);''',
         '''        short width = widget->ix1 - widget->ix0;
        short height = widget->iy1 - widget->iy0;
        short clip[4] = {0, 0, width, height};
        fn_801E2204(widget, clip, clip);
        fn_801E2204(widget, clip + 2, clip + 2);
        fn_8007E154();
        fe10_prim2d_set_clip_rect(clip);''')
    edit(path, '(*(unsigned int *)(self + 0x38) | 3)', '(widget->flags | 3)')
    edit(path, '''        p = ((FE10TextLabel1594 *)self)->getColor();
        q = color;
        *q++ = *p++;
        *q++ = *p++;
        *q++ = *p++;
        *q = *p;
        fn_80080508((FE10Rgba8232380 *)color);''',
         '''        const unsigned char* color = ((FE10TextLabel1594 *)self)->getColor();
        fe10_rgba rgba = {color[0], color[1], color[2], color[3]};
        fn_80080508(rgba);''')


def widget_transform(edit: Edit) -> None:
    path = UI / 'fn_801E2924.c'
    edit(path, 'extern float lbl_804CF8E0, lbl_804CF8E4, lbl_804CF8E8;',
         WIDGET_HEADER + '\n\nextern "C" {')
    edit(path, 'float fn_801E3300(char *);\nfloat fn_801E33B4(char *);\n', '')
    edit(path, 'void fn_8007E7E8(int);', 'void fn_8007E7E8(unsigned char);')
    edit(path, 'void fn_8007E7DC(int);', 'void fn_8007E7DC(unsigned char);')
    edit(path, 'void fn_8007E174(int, int);', 'void fn_8007E174(void*, unsigned short);')
    edit(path, 'extern void *fn_801E2204(void *, unsigned short *, unsigned short *);',
         'void *fn_801E2204(const WF*, unsigned short*, const unsigned short*);\n}')
    edit(path, '''typedef struct FE10Node801E215C {
    char pad0[0xa];
    unsigned short ox, oy;
    short pad10[2];
    short dx, dy;
    char pad16[0x26];
    struct FE10Node801E215C *parent;
} FE10Node801E215C;
extern float fn_801E3468();''', '''static const WF* widgetParent(const WF* widget) {
    return static_cast<const WF*>(widget->a3c);
}''')
    edit(path, 'void *fn_801E2204(void *self, unsigned short *out, unsigned short *pos);\n', '')
    edit(path, 'extern "C" float fn_801E3300(char *);',
         'extern "C" float fn_801E3300(const WF*);')
    edit(path, 'extern "C" float fn_801E33B4(char *);',
         'extern "C" float fn_801E33B4(const WF*);\nextern "C" float fn_801E3468(const WF*);')
    edit(path, 'extern "C" void fn_801E2924(char *self)',
         'extern "C" void fn_801E2924(const WF* self)')
    edit(path, 'FE10Node801E215C *node = (FE10Node801E215C *)self;', 'const WF* node = self;')
    for index in range(1, 5):
        widget = 'node' if index == 1 else f'parent{index - 1}'
        previous = 'self' if index == 1 else f'p{index - 1}'
        edit(path, f'FE10Node801E215C *parent{index} = {widget}->parent;',
             f'const WF* parent{index} = widgetParent({widget});')
        edit(path, f'char *p{index} = *(char **)({previous} + 0x3c);',
             f'const WF* p{index} = widgetParent({previous});')
    for old, new in (('->ox', '->x0'), ('->oy', '->y0'), ('->dx', '->ix0'), ('->dy', '->iy0'),
                     ('->pad10[0]', '->x1'), ('->pad10[1]', '->y1')):
        edit(path, old, new)
    for widget in ('self', 'p1', 'p2', 'p3'):
        for offset, field in ((44, 'sx'), (48, 'sy'), (52, 'sz')):
            edit(path, f'*(float *)({widget} + {offset})', f'{widget}->{field}')
    edit(path, '*(short *)(self + 0x26)', 'self->a26')
    edit(path, '*(unsigned *)(self+0x38)', 'self->flags')

    scale = UI / 'fn_801E2E00.cpp'
    edit(scale, '#include "game/rI_801DD7D4/types.h"',
         '#include "game/rI_801DD7D4/types.h"\n' + WIDGET_HEADER)
    edit(scale, 'typedef struct Node { u8 pad[0x2c]; f32 x2c, x30, x34; u8 pad38[4]; struct Node* parent; } Node;\n', '')
    for symbol, field, legacy in (('801E3300', 'sx', 'x2c'), ('801E33B4', 'sy', 'x30'), ('801E3468', 'sz', 'x34')):
        edit(scale, f'''f32 fn_{symbol}(Node* o) {{
    f32 v = o->{legacy};
    if (o->parent != NULL) {{
        v *= fn_{symbol}(o->parent);
    }}
    return v;
}}''', f'''f32 fn_{symbol}(const WF* widget) {{
    f32 scale = widget->{field};
    if (widget->a3c != NULL) {{
        scale *= fn_{symbol}(static_cast<const WF*>(widget->a3c));
    }}
    return scale;
}}''')


def stat_change(edit: Edit) -> None:
    path = UI / 'fn_8021A8F4.c'
    edit(path, '#ifndef FE10_MESSAGES_H', TEXT_HEADER + '\nextern "C" {\n#ifndef FE10_MESSAGES_H')
    edit(path, 'const char *FE10_ResolveMessageText(const void *key);',
         'const char *FE10_ResolveMessageText(const char *key);')
    old_text_call = 'void fn_800CB3A8(int, int, int, int, int, const char *, float, float, ...);'
    edit(path, 'extern "C" ' + old_text_call + '\n', '')
    edit(path, old_text_call + '\n', '')
    edit(path, 'int fn_800CB0FC(int, float);\n', '')
    edit(path, 'void fn_80080508(void *);\n', '')
    edit(path, 'void fn_8007E174(int, int);', 'void fn_8007E174(void*, unsigned short);')
    edit(path, 'extern const float lbl_804CFB88;\n#pragma cplusplus on',
         'extern const float lbl_804CFB88;\n}\n#pragma cplusplus on')
    edit(path, 'extern "C" float lbl_804CFB94;\n', '')
    edit(path, 'extern "C" const float lbl_804CFB88, lbl_804CFBA8;',
         'extern "C" const float lbl_804CFBA8;')
    edit(path, 'extern float lbl_804CFC20;', 'extern "C" float lbl_804CFC20;')
    edit(path, 'fn_800CB0FC(-1,lbl_804CFB88)', 'fn_800CB0FC(lbl_804CFB88, -1)')
    edit(path, 'fn_800CB3A8((short)(x+8),(short)baseline,29,1,0,FE10_ResolveMessageText(label),lbl_804CFB88,lbl_804CFB94);',
         'fn_800CB3A8(lbl_804CFB88, lbl_804CFB94, (short)(x+8), (short)baseline, 29, 1, 0,\n'
         '                "%s", FE10_ResolveMessageText(static_cast<const char*>(label)));')
    edit(path, 'unsigned char color[4], glow[4], *c;', 'fe10_rgba color, glow;\n    unsigned char* c;')
    for variable in ('color', 'glow'):
        old = f'{variable}[0]=c[0]; {variable}[1]=c[1]; {variable}[2]=c[2]; {variable}[3]=c[3];'
        new = f'{variable}.r=c[0]; {variable}.g=c[1]; {variable}.b=c[2]; {variable}.a=c[3];'
        edit(path, old, new)


def panel_constructors(edit: Edit) -> None:
    # The exporter prepended duplicate prototypes with C defaults before inline dependency copies.
    for symbol in ('80214C00', '802267D8'):
        path = UI / f'fn_{symbol}.c'
        for declaration in (
            'extern void *lbl_8038F588[], *lbl_8038F548[], *lbl_8038C260[];',
            'extern unsigned int lbl_804CB700;',
            'extern char *lbl_804CB814;',
            'extern const char lbl_8036F03C[];',
            'extern unsigned char lbl_8038CEA8[], lbl_8036EF28[];',
            'extern unsigned char lbl_8038CAF0[];',
            'extern void *lbl_8038C294[];',
            'extern void *lbl_8038CB1C[];',
            'extern void *lbl_8038CB1C[], *lbl_8038CD64[], *lbl_8038C294[], *lbl_8038CD98[], *lbl_8038CA88[];',
            'extern void *lbl_8038FA04[];',
            'extern unsigned char lbl_8038CD00[], lbl_8038FE60[], lbl_8038C9C8[], lbl_8038FB10[];',
        ):
            edit(path, declaration + '\n', '')
    path = UI / 'fn_80214C00.c'
    edit(path, 'extern "C" void* lbl_8038C294[];', 'extern "C" unsigned char lbl_8038C294[];')
    edit(path, 'extern "C" unsigned char lbl_8038C294[];',
         'extern "C" unsigned char lbl_8038C294[], lbl_8038CB1C[];')

    path = UI / 'fn_802267D8.c'
    edit(path, 'extern int *fn_8011A158(void *);',
         '#include "combat_action_state.h"\nextern "C" CombatActionState lbl_803CA870;\n'
         'extern int *fn_8011A158(void *);')
    for declaration in (
        'extern int lbl_804CB7A8;',
        'extern unsigned char lbl_803CA870[304];',
        'extern void *lbl_803CA870[];',
        'extern "C" void fn_802236D8(char *self);',
        'extern "C" void *fn_80223998(char *p);',
        'extern int fn_801E5640(void *, int, int);',
        'int fn_801E5640(void *object, int id, int recursive);',
        'int fn_801E5640(void *, int, int);',
        'int fn_801E5640(void*, int, int);',
        'extern "C" void* fn_801E5640(void*, int, int);',
    ):
        edit(path, declaration + '\n', '')
    edit(path, 'extern "C" void fn_802267D8(unit_panel_26730::Screen *screen) {',
         'extern "C" int lbl_804CB7A8;\n'
         'extern "C" void fn_802267D8(unit_panel_26730::Screen *screen) {')
    edit(path, '    Unit *unit;\n    Detail *detail;', '    unit_panel_26730::Unit *unit;\n    Detail *detail;')
    edit(path, '*(void **)::lbl_803CA870', '::lbl_803CA870.unit')
    edit(path, 'unit_panel_26730::lbl_804CB7A8', 'lbl_804CB7A8')


def skill_selection(edit: Edit) -> None:
    path = UI / 'fn_802225E8.c'
    edit(path, '''static inline void *FE10FindSlot80222540(unsigned char *self, int index)
{
    unsigned char *slot;
    unsigned int i;
    for (i = 0; i < 18; ++i) {
        slot = (unsigned char *)0x12c + (int)*(unsigned char **)(self + 0x5c) + i * 8;
        if (slot && *(unsigned char **)slot && (*(unsigned char **)slot)[0x1f] && index-- == 0)
            return slot;
    }
    return 0;
}
unsigned char *fn_800CD204(int);
extern float lbl_804CF910;
void fn_801E6CF8_tmp(short x, short y, int color, const char *format, ...) {
    char buffer[256];
    struct { unsigned char gpr, fpr; unsigned short reserved; void *input_arg_area; void *reg_save_area; } args[1];
    unsigned char bytes[4];
    unsigned char *p;
    __builtin_va_info(args);
    fn_80290C84(buffer, format, args);
    fn_800800D4(5);
    fn_80080330((float)x, (float)y);
    p = fn_800CD204(color);
    bytes[0] = p[0]; bytes[1] = p[1]; bytes[2] = p[2]; bytes[3] = p[3];
    fn_80080508(bytes);
    fn_80080B00(1, fn_800CD204(0x2a), lbl_804CF910);
    fn_80080C24(buffer);
    fn_80080308();
}

int fn_802225E8(unsigned char *self, short index)''',
         '#include "native_skill_panel.h"\n\nextern "C" short fn_802225E8(NativeSkillPanel* self, int index)')
    edit(path, 'FE10FindSlot80222540(self, index)', 'native_visible_skill(self->unit, index)')
    path = UI / 'fn_8022291C.cpp'
    edit(path, '''#include "game/rI_801DD7D4/types.h"
#pragma auto_inline off
extern "C" {
struct It { u8 p[0x1f]; u8 a1f; };
struct Sl { It* it; u32 b; };
struct Inv { u8 p[0x12c]; Sl s[18]; };
struct Wy { u8 p[0x50]; s16 a50; u8 p52[0xa]; Inv* a5c; };
static inline Sl* nth(Wy* o, int n) {
    Sl* s; int i;
    for (i = 0; i < 18; i++) {
        s = &o->a5c->s[i];
        if (s != NULL && s->it != NULL && s->it->a1f != 0) {
            if (n-- == 0) return s;
        }
    }
    return NULL;
}
Sl* fn_8022291C(Wy* o) {
    if (o->a50 < 0 || o->a50 > 5) return NULL;
    return nth(o, o->a50);
}
}''', '''#include "native_skill_panel.h"

extern "C" NativeSkillSlot* fn_8022291C(const NativeSkillPanel* panel) {
    if (panel->cursor < 0 || panel->cursor > 5) return 0;
    return native_visible_skill(panel->unit, panel->cursor);
}''')


def remaining_widget_calls(edit: Edit) -> None:
    for symbol, field, legacy in (
        ('801ED290', '&q->r', 'void*, void*'),
        ('8021E734', '&o->a44', 'void (*)(void*, void*), void*'),
        ('8021ABE4', '&o->a58', 'void*, void*'),
    ):
        path = UI / f'fn_{symbol}.cpp'
        include = '#include "game/rI_801DD7D4/types.h"'
        edit(path, include, include + '\n' + SCISSOR_HEADER)
        edit(path, '#if TARGET_PC\nFE10_PROTO void fn_8007E74C(ptr32<const void>, ptr32<const void>);\n'
             f'#else\nvoid fn_8007E74C({legacy});\n#endif\n', '')
        edit(path, f'fn_8007E74C(fn_801E2104, {field})', f'fe10_prim2d_set_clip_rect({field})')
    edit(UI / 'fn_8021E734.cpp', 'unsigned long strlen(const char*);', '__SIZE_TYPE__ strlen(const char*);')
    edit(UI / 'fn_8021E734.cpp', '__alloca(strlen(src) + 1)', '__builtin_alloca(strlen(src) + 1)')

    path = UI / 'fn_801E75B0.cpp'
    edit(path, 'inline void* operator new(unsigned long, void* p) { return p; }',
         'inline void* operator new(__SIZE_TYPE__, void* p) { return p; }')
    edit(path, '(HNode*)fn_80079150(0x10)', '(HNode*)fn_80079150(sizeof(HNode))')
    edit(path, 'void fn_80011CBC(void*, void*);\nextern char fn_80006EE0[];',
         'void fn_80011CBC(void (*)(void*), void*);\nvoid fn_80006EE0(void*);')

    path = UI / 'fn_802307F4.cpp'
    for start, end in (('mvRi', 'mvR'), ('mvR1', 'mvRa')):
        # Leave the exported functions in the existing extern C block.
        edit(path, f'template <class T> static inline void {start}',
             f'extern "C++" {{\ntemplate <class T> static inline void {start}')
        suffix = 'mvRj(s, w, x); }' if end == 'mvR' else 'mvR1(s, w, x); }'
        edit(path, suffix, suffix + '\n}')

    for symbol in ('802137B8', '80216A8C', '8021D0BC', '8021D17C'):
        source = UI / f'fn_{symbol}.cpp'
        edit(source, 'void fn_80011CBC(void*, void*);', 'void fn_80011CBC(void (*)(void*), void*);')
        param = 'void* p' if symbol == '80216A8C' else 'void*'
        edit(source, '#if TARGET_PC\nFE10_PROTO void fn_8023F1A8(const void*);\n'
             f'#else\nvoid fn_8023F1A8({param});\n#endif',
             'void fn_8023F1A8(const void*);\n'
             'static void releaseWidgetAsset(void* asset) { fn_8023F1A8(asset); }')
        edit(source, 'fn_80011CBC(fn_8023F1A8, ', 'fn_80011CBC(releaseWidgetAsset, ')
        if symbol == '802137B8':
            edit(source, 'void* a60; int a64, a68;', 'void* a60; void* a64; void* a68;')
            edit(source, '(void*)o->g.a64', 'o->g.a64')
            edit(source, '(void*)o->g.a68', 'o->g.a68')
