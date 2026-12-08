"""Share the card selector's native layout across its scene and callbacks."""

from pathlib import Path


UI = Path('src/game/rI_801DD7D4')
SELECTOR_SOURCE = UI / 'fn_8021C278.cpp'
CARD_FALLBACKS = ('fn_801E2F40', 'fn_8021C31C', 'fn_8021BB04')
CARD_HEADER = '#include "native_card_selector.h"'
WIDGET_FIELDS = '''struct WF {
    void* vt; int rc; s16 id; s16 x0, y0, x1, y1; s16 ix0, iy0, ix1, iy1;
    s16 a1a, a1c, tx, ty; u8 c[4]; s16 a26, a28; f32 sx, sy, sz; u32 flags; void* a3c;
};'''


def card_selector_edits(edit):
    edit(UI / 'fn_wf.h', WIDGET_FIELDS, '#include "native_widget_group_layout.h"')
    edit(UI / 'fn_wf.h', 'struct LN { void* prev; void* next; };\nstruct G40 { WF w; int a40; LN l44; };\n', '')
    edit(UI / 'rlist.h', 'LNode* n = (LNode*)fn_80079150(0xc);', 'LNode* n = (LNode*)fn_80079150(sizeof(LNode));')
    edit(Path('src/game/auto/80230000/fn_80231BE0.c'), '''#pragma use_lmw_stmw on
#if TARGET_PC
FE10_PROTO void * fn_801E5640(void *, int, int);
FE10_PROTO void fn_8021C278(unsigned char *, char, int, void *, int);
FE10_PROTO int fn_80253EE4(char *, float);
#else
s8 * fn_801E5640();
M2C_UNK fn_8021C278();
M2C_UNK fn_80253EE4();
#endif
extern u8 lbl_80372600[0xa8];
extern f32 lbl_804CFF58;

void fn_80231BE0(s32 arg0) {
    s8 *temp_r3;

    temp_r3 = fn_801E5640(arg0, 0xC, 0);
    fn_8021C278(M2C_FIELD((temp_r3 + (M2C_FIELD(temp_r3, s16 *, 0x6A) * 4)), s32 *, 0x4C), 2, 0x78, arg0, 1);
    fn_80253EE4(lbl_80372600 + 0x8F, lbl_804CFF58);
}''', '''void fe10_native_turn_selected_card(void *scene);
void fn_80253EE4(const char *, float);
extern char lbl_80372600[0xa8];
extern f32 lbl_804CFF58;

void fn_80231BE0(void *scene) {
    fe10_native_turn_selected_card(scene);
    fn_80253EE4(lbl_80372600 + 0x8F, lbl_804CFF58);
}''')
    edit(SELECTOR_SOURCE, '''#pragma auto_inline off
extern "C" {
#if TARGET_PC
FE10_PROTO void* fn_80081194(void*, p32arg);
FE10_PROTO void* fn_80081050(void*, p32arg);
#else
void* fn_80081194(void*, int);
void* fn_80081050(void*, int);
#endif
struct A44 { u8 p[0x44]; f32 a44; };
struct S44 { u8 p[0x28]; s16 a28; u8 p2a[6]; s8 a30; int a34; f32 a38, a3c; A44* a40; };
extern void* lbl_8038F7BC[];
void fn_8021C278(u8* t, s8 k, int n, void* par, int mode) {
    S44* o;
    if (mode != 0) {
        o = (S44*)fn_80081194(lbl_8038F7BC, FE10_PTRINT(par));
    } else {
        o = (S44*)fn_80081050(lbl_8038F7BC, FE10_PTRINT(par));
    }
    o->a30 = k;
    n = n > 0 ? n : *(s16*)(t + 0x28);
    o->a34 = n;
    f32 v; v=*(f32*)(t + 0x44); o->a38=v; v=*(f32*)(t + 0x44); o->a3c=180.0f+v;
    *(u8**)&o->a40 = t;
    o->a28 = n;
}
}''', CARD_HEADER + '''

extern "C" {
void* fn_80081194(void*, void*);
void* fn_80081050(void*, void*);
void* fn_801E5640(void*, int, int);
extern void* lbl_8038F7BC[];

void fn_8021C278(NativeCard* card, s8 mode, int duration, void* scene, int blocking) {
    if (!card) return;
    NativeCardTurnProc* proc = static_cast<NativeCardTurnProc*>(blocking
        ? fn_80081194(lbl_8038F7BC, scene) : fn_80081050(lbl_8038F7BC, scene));
    if (!proc) return;
    duration = duration > 0 ? duration : card->widget.a28;
    proc->mode = mode;
    proc->duration = duration;
    proc->begin = card->angle;
    proc->end = 180.0f + card->angle;
    proc->card = card;
    proc->proc.sleep = duration;
}

void fe10_native_turn_selected_card(void* scene) {
    NativeCardSelector* selector = static_cast<NativeCardSelector*>(fn_801E5640(scene, 0xc, 0));
    if (selector) fn_8021C278(selector->selected_card(), 2, 0x78, scene, 1);
}
}''')
    turn_callbacks(edit)
    selector_construction(edit)
    selector_callbacks(edit)
    roll_callbacks(edit)
    card_drawing(edit)
    widget_coordinates(edit)


def widget_coordinates(edit):
    source = UI / 'fn_801E2204.cpp'
    edit(source, 'struct Pt { s16 x, y; };', '#include "native_widget_layout.h"\nstruct Pt { s16 x, y; };')
    edit(source, 'struct W;\n', '')
    edit(source, '''struct W { u8 p[0xa]; Pu pos; u8 pe[4]; Pt ofs; u8 p16[0x3c-0x16]; W* parent; };
static inline Pu gp(const W* o) { Pu p; p.x = o->pos.x; p.y = o->pos.y; return p; }
static inline void gp2(Pu& p, const W* o) { p.x = o->pos.x; p.y = o->pos.y; }
''', '')
    edit(source, '''extern "C" Pu* fn_801E2204(const W* o, Pu* out, const Pu* in) {
    Pu p;
    p.x = o->pos.x;
    p.y = o->pos.y;
    W* w = o->parent;
    if (w) fn_801E2204(w, &p, &p);
    Pu t = fn_801E32C8(fn_801E32C8(p, o->ofs), *(Pt*)in);''',
         '''extern "C" Pu* fn_801E2204(const WF* o, Pu* out, const Pu* in) {
    Pu p = {static_cast<u16>(o->x0), static_cast<u16>(o->y0)};
    const WF* parent = static_cast<const WF*>(o->a3c);
    if (parent) fn_801E2204(parent, &p, &p);
    const Pt offset = {o->ix0, o->iy0};
    const Pt relative = {static_cast<s16>(in->x), static_cast<s16>(in->y)};
    Pu t = fn_801E32C8(fn_801E32C8(p, offset), relative);''')


def turn_callbacks(edit):
    source = UI / 'fn_8022B620.cpp'
    edit(source, '#pragma auto_inline off', CARD_HEADER + '\n#pragma auto_inline off')
    edit(source, '''struct K3 { u8 p[0x44]; f32 x44; };
struct K2 { u8 p[0x28]; s16 x28; u8 p2a[6]; s8 x30; u8 p31[3]; int x34; f32 x38, x3c; K3* x40; };
void fn_8021C1EC(K2* p) {
    f32 v = fn_8017F68C(p->x30, p->x38, p->x3c, p->x34 - p->x28, p->x34);
    K3* k = p->x40;
    k->x44 = fn_80295A9C(v, 360.0);
}''', '''void fn_8021C1EC(NativeCardTurnProc* proc) {
    f32 angle = fn_8017F68C(proc->mode, proc->begin, proc->end,
                            proc->duration - proc->proc.sleep, proc->duration);
    proc->card->angle = fn_80295A9C(angle, 360.0);
}''')

    source = UI / 'fn_802135E0.cpp'
    edit(source, WIDGET_FIELDS, '')
    edit(source, '#pragma auto_inline off', CARD_HEADER + '\n#pragma auto_inline off')
    edit(source, '''struct A44 { u8 p[0x44]; f32 a44; };
struct S44 { u8 p[0x28]; s16 a28; u8 p2a[6]; s8 a30; int a34; f32 a38, a3c; A44* a40; };
void fn_8021C1B0(S44* o) {
    f32 v = o->a3c;
    A44* t = o->a40;
    t->a44 = fn_80295A9C(v, MODK);
}
f32 fn_8017F68C(f32, f32, f32, f32, int);
/* fn_8021C1EC: near miss, see wip/fn_802135E0.cpp */
void fn_8021C1EC(S44* o);

extern void* lbl_8038F7BC[];
/* fn_8021C278: near miss, see wip/fn_802135E0.cpp */
void fn_8021C278(u8* t, s8 k, int n, void* par, int mode);''', '''void fn_8021C1B0(NativeCardTurnProc* proc) {
    proc->card->angle = fn_80295A9C(proc->end, MODK);
}''')


def selector_construction(edit):
    wr = 'struct WR { WF w; int a40; LN l44; int a4c, a50, a54, a58, a5c; u8 a60; s8 a61; u8 p62[6]; u8 a68; u8 p69; s16 a6a, a6c, a6e; };'
    wr2 = 'struct WR2 { void* vt; u8 p4[0x48]; int a4c[5]; u8 a60; u8 p61[7]; u8 a68; u8 p69; s16 a6a; };'
    for symbol in ('80225DB4', '802307F4'):
        source = UI / f'fn_{symbol}.cpp'
        edit(source, '#pragma auto_inline off', CARD_HEADER + '\n#pragma auto_inline off')
        edit(source, wr, 'typedef NativeCardSelector WR;')
        edit(source, 'WR* o = (WR*)fn_80079150(0x70);', 'WR* o = (WR*)fn_80079150(sizeof(WR));')
        edit(source, '''        gInit((G40*)o, 4, 0x74, 0x25c, 0x12a, 0x258, 0xb6, 0x244, 0x10);
        o->w.vt = lbl_8038F828;
        o->a60 = 0;
        o->a61 = -1;
        o->a68 = 0;
        o->a6a = 0;
        o->a6c = -0x8000;
        o->a6e = -0x8000;
        o->a4c = 0; o->a50 = 0; o->a54 = 0; o->a58 = 0; o->a5c = 0;''', '''        gInit(&o->group, 4, 0x74, 0x25c, 0x12a, 0x258, 0xb6, 0x244, 0x10);
        o->group.w.vt = lbl_8038F828;
        o->active = 0;
        o->reward = -1;
        o->show_cursor = 0;
        o->selected = 0;
        o->cursor_x = o->cursor_y = -0x8000;
        for (int i = 0; i < NativeCardSelector::count; i++) o->cards[i] = 0;''')
        edit(source, wr2, 'typedef NativeCardSelector WR2;')
        edit(source, 'static inline int rSel(WR2* a) { return a->a4c[a->a6a]; }',
             'static inline NativeCard* rSel(WR2* a) { return a->selected_card(); }')

    source = UI / 'fn_80225DB4.cpp'
    edit(source, 'a->a7c = fn_80232864;', 'a->a7c = reinterpret_cast<void*>(fn_80232864);')
    edit(source, 'l->a7c = fn_8021FEC8;', 'l->a7c = reinterpret_cast<void*>(fn_8021FEC8);')
    edit(source, 'struct PR { u8 p[0x30]; u8 a30; s8 a31; s8 a32; u8 p33[5]; void* a38; };', '')
    edit(source, '''    o->w.id = 0xc;
    o->w.a28 = 8;
    o->a68 = 0;
    o->a60 = 0;''', '''    if (!o) return;
    o->group.w.id = 0xc;
    o->group.w.a28 = 8;
    o->show_cursor = 0;
    o->active = 0;''')
    edit(source, '''        PR* p = (PR*)fn_80081194(lbl_80390A38, s);
        p->a30 = 0;
        p->a31 = 0;
        p->a32 = -1;
        p->a38 = o;
        if (p->a31 == -1) p->a31 = p->a32;''', '''        NativeCardRollProc* p = static_cast<NativeCardRollProc*>(fn_80081194(lbl_80390A38, s));
        if (p) {
            p->mode = 0;
            p->cursor = 0;
            p->skip = -1;
            p->selector = o;
        }''')
    edit(source, '''    WR2* a;
    u32 cur;''', '''    WR2* a;
    NativeCard* cur;''')
    edit(source, '''    a->a68 = 1;
    a->a60 = 1;
    cur = rSel(a);''', '''    if (!a) return;
    a->show_cursor = 1;
    a->active = 1;
    cur = rSel(a);''')
    edit(source, '''        a->a68 = 0;
        {
            PR2* p = (PR2*)fn_80081050(lbl_80390A38, s);
            p->a30 = 1;
            p->a31 = 0;
            p->a32 = -1;
            p->a34 = s;
            p->a38 = a;
            if (p->a31 == -1) p->a31++;
        }''', '''        a->show_cursor = 0;
        NativeCardRollProc* p = static_cast<NativeCardRollProc*>(fn_80081050(lbl_80390A38, s));
        if (p) {
            p->mode = 1;
            p->cursor = 0;
            p->skip = -1;
            p->scene = s;
            p->selector = a;
        }''')


def selector_callbacks(edit):
    source = UI / 'fn_802135E0.cpp'
    edit(source, 'void fn_80011CBC(void*, void*);', 'void fn_80011CBC(void (*)(void*), void*);')
    edit(source, 'void fn_801E2E00(void*, int);',
         'static void release_scene_asset(void* asset) { fn_8023F1A8(asset); }\nvoid fn_801E2E00(void*, int);')
    edit(source, 'fn_80011CBC(fn_8023F1A8, o->a68)', 'fn_80011CBC(release_scene_asset, o->a68)')
    edit(source, 'void fn_8021C6DC(u8* o) { memcpy((u8*)lbl_803CAB38 + 0x94, o + 0x62, 6); }',
         'void fn_8021C6DC(NativeCardSelector* selector) {\n'
         '    memcpy((u8*)lbl_803CAB38 + 0x94, selector->rng_state, sizeof(selector->rng_state));\n}')
    edit(source, '''void fn_8021C638(V3C* o, int i) {
    void** s = (void**)o + 0x13 + i;
    if (*s != NULL) {
        o->v0C(*s, 0);
        *s = NULL;
    }
}''', '''void fn_8021C638(NativeCardSelector* selector, int index) {
    NativeCard*& card = selector->cards[index];
    if (card) {
        reinterpret_cast<V3C*>(selector)->v0C(card, 0);
        card = 0;
    }
}''')
    edit(source, '''u32 fn_8021C68C(const u8* o) {
    u32 r; XY p;
    p.y = *(s16*)(o + 0x20) + 0x5b;
    p.x = *(s16*)(o + 0x1e) + *(s16*)(o + 0x6a) * 0x78 + 0x3c;
    return *(u32*)fn_801E2204((void*)o, &r, &p);
}''', '''u32 fn_8021C68C(NativeCardSelector* selector) {
    u32 r; XY p;
    p.y = selector->group.w.ty + 0x5b;
    p.x = selector->group.w.tx + selector->selected * 0x78 + 0x3c;
    return *(u32*)fn_801E2204(selector, &r, &p);
}''')
    edit(source, 'void fn_8021CBC8(u8* o) {\n    if (!inputBlocked() && o[0x60] == 1) {',
         'void fn_8021CBC8(NativeCardSelector* o) {\n    if (!inputBlocked() && o->active == 1) {')
    edit(source, '*(s16*)(o + 0x6a)', 'o->selected')

    source = UI / 'fn_8021C6FC.cpp'
    edit(source, '#pragma auto_inline off', CARD_HEADER + '\n#pragma auto_inline off')
    edit(source, '''struct N3 { u8 p[0x2c]; f32 sx, sy, sz; u8 p38[4]; N3* parent; };
class SO { public:
    virtual int v08(); virtual int v0C(); virtual int v10(); virtual int v14(); virtual int v18(void*);
    u8 p4[0x3c]; int a40; LNode* a44; LNode* a48; N3* a4c[5]; u8 a60; u8 p61[9]; s16 a6a;
};''', '''class CardSelectorMethods { public:
    virtual int v08(); virtual int v0C(); virtual int v10(); virtual int v14(); virtual int v18(void*);
};''')
    edit(source, 'N3*', 'WF*')
    edit(source, '->parent', '->a3c')
    for node in ('o', 'p', 'q', 'r'):
        anchor = f'({node})->a3c' if node == 'o' else f'{node}->a3c'
        edit(source, anchor, f'static_cast<WF*>({anchor})')
    edit(source, 'void fn_8021C6FC(SO* o, void* c) {', 'void fn_8021C6FC(NativeCardSelector* o, void* c) {')
    edit(source, '    SO* it;\n', '')
    edit(source, '''    o->v18(c);
    for (it = o, i = 0; i < 5; i++, it = (SO*)((u8*)it + 4)) {
        w = it->a4c[0];
        if (w == NULL) continue;
        if (!o->a60 || i == o->a6a) {''', '''    reinterpret_cast<CardSelectorMethods*>(o)->v18(c);
    for (i = 0; i < NativeCardSelector::count; i++) {
        if (!o->cards[i]) continue;
        w = &o->cards[i]->widget;
        if (!o->active || i == o->selected) {''')
    edit(source, 'sent = (LNode*)&o->a44;', 'sent = reinterpret_cast<LNode*>(&o->group.l44);')
    edit(source, 'forEach(n = o->a48, sent, g);', 'forEach(n = static_cast<LNode*>(o->group.l44.next), sent, g);')


def roll_callbacks(edit):
    for symbol in ('80230EDC', '80231090'):
        source = UI / f'fn_{symbol}.cpp'
        edit(source, '#pragma auto_inline off', CARD_HEADER + '\n#pragma auto_inline off')
        edit(source, 'struct RW { u8 p[0xa]; s16 x0, y0, x1, y1; u8 p12[0x16]; s16 a28; };\n'
             'struct Roll { u8 p[0x28]; s16 a28; u8 p2a[6]; u8 a30; s8 a31; s8 a32; u8 p33[5]; u8* a38; };',
             'typedef NativeCardRollProc Roll;')
        edit(source, '    u8* t = o->a38;\n', '')
        edit(source, 'RW* w = *(RW**)(t + 0x4c);\n        if (i != o->a32) {',
             'NativeCard* card = o->selector->cards[i];\n        if (card && i != o->skip) {')
        edit(source, 'w->a28 = 0x1e;', 'card->widget.a28 = 0x1e;')
        edit(source, 'fn_801E59A8(o, w, &p, 0);', 'fn_801E59A8(o, card, &p, 0);')
        edit(source, 'o->a28 = 0x1e;', 'o->proc.sleep = 0x1e;')
    source = UI / 'fn_80230EDC.cpp'
    edit(source, 'struct WF { u8 p[0xa]; s16 x, y; u8 pe[0x1a]; s16 a28; };',
         'struct SceneWidget { u8 p[0xa]; s16 x, y; u8 pe[0x1a]; s16 a28; };')
    edit(source, 'WF* ', 'SceneWidget* ')
    edit(source, '(WF*)fn_801E5640', '(SceneWidget*)fn_801E5640')
    edit(source, 'i < 5; i++, t += 4', 'i < NativeCardSelector::count; i++')
    edit(source, 'void fn_8021C278(void*, int, int, void*, int);\n', '')
    edit(source, 'fn_8021C278(w, 0, 0x1e, o, 0);', 'fn_8021C278(card, 0, 0x1e, o, 0);')
    source = UI / 'fn_80231090.cpp'
    edit(source, '        t += 4;\n        i++;', '        i++;')
    edit(source, '} while (i < 5);', '} while (i < NativeCardSelector::count);')
    edit(source, '''    u8* w = (u8*)fn_801E5640(s, 0xc, 0);
    u8* t = *(u8**)(w + *(s16*)(w + 0x6a) * 4 + 0x4c);''',
         '''    NativeCardSelector* w = static_cast<NativeCardSelector*>(fn_801E5640(s, 0xc, 0));
    if (!w) return;
    NativeCard* t = w->selected_card();''')
    edit(source, '        w[0x68] = 0;\n        t[0x40] = w[0x61];',
         '        if (!t) return;\n        w->show_cursor = 0;\n        t->reward = w->reward;')

    source = UI / 'fn_8022EF60.cpp'
    edit(source, 'extern "C" {', CARD_HEADER + '\nextern "C" {')
    edit(source, '''struct W2 { u8 p[0x8]; s16 x8; s16 xa, xc, xe, x10; u8 p2[0x16]; s16 x28; };
struct P2 { u8 p[0x28]; s16 x28; u8 p2[6]; u8 x30; u8 x31; u8 x32; u8 p3[5]; struct { u8 p[0x4c]; W2* x4c[1]; }* x38; };
void fn_801E5D60(void*, W2*, s16*, int);
void fn_801E6120(void*, W2*, s16*, int);
void fn_8023126C(P2* o) {
    W2* c = o->x38->x4c[(s8)o->x31];
    switch ((s8)o->x30) {''', '''void fn_801E5D60(void*, NativeCard*, s16*, int);
void fn_801E6120(void*, NativeCard*, s16*, int);
void fn_8023126C(NativeCardRollProc* o) {
    NativeCard* c = o->selector->cards[o->cursor];
    switch (o->mode) {''')
    for old, new in (('xc', 'y0'), ('xa', 'x0'), ('xe', 'x1'), ('x10', 'y1')):
        edit(source, 'c->' + old, 'c->widget.' + new)
    edit(source, '''    o->x28 = 4;
    if (++*(s8*)&o->x31 == (s8)o->x32) {
        ++*(s8*)&o->x31;
    }
    if ((s8)o->x31 >= 5) {
        o->x28 = c->x28;
        int m = o->x30;''', '''    o->proc.sleep = 4;
    if (++o->cursor == o->skip) ++o->cursor;
    if (o->cursor >= NativeCardSelector::count) {
        o->proc.sleep = c->widget.a28;
        int m = o->mode;''')

    source = UI / 'fn_80231C4C.cpp'
    edit(source, '#pragma auto_inline off', CARD_HEADER + '\n#pragma auto_inline off')
    edit(source, 'struct WF { void* vt; int rc; s16 id; s16 x0, y0, x1, y1; s16 ix0, iy0, ix1, iy1; '
         's16 a1a, a1c, tx, ty; u8 c[4]; s16 a26; s16 a28; u8 p2a[2]; f32 sx, sy, sz; int flags; int a3c; };', '')
    edit(source, 'void fn_8021C638(void*, int);', 'void fn_8021C638(NativeCardSelector*, int);')
    edit(source, '''struct LC { u8 p[0x4c]; WF* s[7]; s16 a6a_; };
struct RL { u8 p[0x30]; u8 a30; u8 a31; s8 a32; u8 p33; void* a34; void* a38; };
void fn_80231C4C(void* s) {
    WF* w;
    u8* l = (u8*)fn_801E5640(s, 0xc, 0);
    XY p;
    w = *(WF**)(l + *(s16*)(l + 0x6a) * 4 + 0x4c);''', '''void fn_80231C4C(void* s) {
    NativeCardSelector* l = static_cast<NativeCardSelector*>(fn_801E5640(s, 0xc, 0));
    NativeCard* card = l ? l->selected_card() : 0;
    if (!card) return;
    WF* w = &card->widget;
    XY p;''')
    edit(source, 'fn_8021C638(l, *(s16*)(l + 0x6a));', 'fn_8021C638(l, l->selected);')
    edit(source, '''        s8 k = *(s16*)(l + 0x6a);
        RL* r = (RL*)fn_80081050(lbl_80390A38, s);
        r->a30 = 1;
        r->a31 = 0;
        r->a32 = k;
        r->a34 = s;
        r->a38 = l;
        if (r->a31 == k) r->a31++;''', '''        NativeCardRollProc* r = static_cast<NativeCardRollProc*>(fn_80081050(lbl_80390A38, s));
        if (r) {
            r->mode = 1;
            r->cursor = l->selected == 0 ? 1 : 0;
            r->skip = l->selected;
            r->scene = s;
            r->selector = l;
        }''')


def card_drawing(edit):
    source = UI / 'fn_802135E0.cpp'
    edit(source, '''struct S4C { void* vt; u8 p[0x44]; void** a48; };
S4C* fn_8021BA84(S4C* o, int del) {
    if (o != NULL) {
        o->vt = lbl_8038F868;
        if (o->a48 != NULL) {
            *o->a48 = NULL;
            fn_80011CBC(fn_8021BFBC, o->a48);''', '''NativeCard* fn_8021BA84(NativeCard* o, int del) {
    if (o != NULL) {
        o->widget.vt = lbl_8038F868;
        if (o->draw_request) {
            o->draw_request->card = 0;
            fn_80011CBC(fn_8021BFBC, o->draw_request);''')

    source = UI / 'fn_8021CA54.cpp'
    edit(source, '#pragma auto_inline off', CARD_HEADER + '\n#pragma auto_inline off')
    edit(source, 'struct C1 { u8 p[0x1e]; s16 x1e, x20; u8 p2[0x3e]; u8 x60; u8 p61[7]; '
         'u8 x68; u8 p69; s16 x6a, x6c, x6e; };', 'typedef NativeCardSelector C1;')
    for old, new in (('x6a', 'selected'), ('x6c', 'cursor_x'), ('x6e', 'cursor_y'),
                     ('x1e', 'group.w.tx'), ('x20', 'group.w.ty'), ('x60', 'active'), ('x68', 'show_cursor')):
        edit(source, 'o->' + old, 'o->' + new)

    source = UI / 'fn_8021B14C.cpp'
    edit(source, '#pragma auto_inline off', CARD_HEADER + '\n#pragma auto_inline off')
    edit(source, '''struct N3 { u8 p[0x30]; f32 sy, sz; u8 p38[4]; N3* parent; };
struct LY { void* o; f32 a4; };
class FX { public: virtual int v08(); virtual int v0C(); virtual int v10(); virtual int v14(); virtual int v18();
    int rc; s16 id; s16 x0, y0, x1, y1; s16 ix0, iy0, ix1, iy1; s16 a1a, a1c, tx, ty; u8 c[4]; s16 a26, a28; u8 p2a[2]; f32 sx, sy, sz; u32 flags; N3* parent; u8 a40; u8 p41[3]; f32 a44; LY* a48; };''',
         '''class CardDrawMethods { public: virtual int v08(); virtual int v0C(); virtual int v10(); virtual int v14(); virtual int v18(); };''')
    edit(source, '''    N3* p; N3* q; N3* r; N3* t; \\
    v0 = (o)->fld; p = (o)->parent; \\
    if (p) { v1 = p->fld; q = p->parent; if (q) { v2 = q->fld; r = q->parent; if (r) { v3 = r->fld; t = r->parent; if (t) { v3 *= fn(t); } v2 *= v3; } v1 *= v2; } v0 *= v1; } \\''',
         '''    WF* p; WF* q; WF* r; WF* t; \\
    v0 = (o)->fld; p = static_cast<WF*>((o)->a3c); \\
    if (p) { v1 = p->fld; q = static_cast<WF*>(p->a3c); if (q) { v2 = q->fld; r = static_cast<WF*>(q->a3c); if (r) { v3 = r->fld; t = static_cast<WF*>(r->a3c); if (t) { v3 *= fn(t); } v2 *= v3; } v1 *= v2; } v0 *= v1; } \\''')
    edit(source, '''void fn_8021BFC0(FX* o) {
    f32 e, d, b, a;
    u8 buf[0x20];
    LY* l;
    o->v18();
    l = o->a48;
    l->o = o;
    l->a4 = o->a44;''', '''void fn_8021BFC0(NativeCard* o) {
    f32 e, d, b, a;
    u8 buf[0x20];
    reinterpret_cast<CardDrawMethods*>(o)->v18();
    NativeCardDrawRequest* l = o->draw_request;
    if (!l) return;
    l->card = o;
    l->angle = o->angle;''')
    edit(source, '90.0f <= l->a4 && l->a4 < 270.0f', '90.0f <= l->angle && l->angle < 270.0f')
    edit(source, 'fn_801DAEDC(buf, (s8)o->a40);', 'fn_801DAEDC(buf, o->reward);')
    edit(source, 'o->flags | 0x411', 'o->widget.flags | 0x411')
    edit(source, 'CHAIN(o, sy, fn_801E33B4, a, b, d, e)', 'CHAIN(&o->widget, sy, fn_801E33B4, a, b, d, e)')
    edit(source, 'CHAIN(o, sz, fn_801E3468, e, d, b, a)', 'CHAIN(&o->widget, sz, fn_801E3468, e, d, b, a)')


def card_fallback_source(name, source):
    def replace(old, new):
        nonlocal source
        if old not in source:
            raise ValueError(f'{name}: card layout anchor missing: {old}')
        source = source.replace(old, new)

    source = CARD_HEADER + '\n' + source
    if name == 'fn_8021C31C':
        replace('struct W4C { WF w; s8 a40; f32 a44; void* a48; };', 'using W4C = NativeCard;')
        replace('struct SO { WF w; u8 p40[0xc]; W4C* a4c[5]; u8 p60; s8 a61; u8 a62[1]; };',
                'using SO = NativeCardSelector;')
        replace('fn_80079150(0x4c)', 'fn_80079150(sizeof(W4C))')
        replace('u8 st[4];', 'u16 saved_rng[3];')
        replace('fn_80089BFC(st);', 'fn_80089BFC(saved_rng);')
        replace('fn_80089BDC(st);', 'fn_80089BDC(saved_rng);')
        replace('c->a48 = fn_80079150(0xc);',
                'c->draw_request = static_cast<NativeCardDrawRequest*>(fn_80079150(sizeof(NativeCardDrawRequest)));\n'
                '        if (c->draw_request) *c->draw_request = {};')
        for old, new in (('c->w', 'c->widget'), ('c->a40', 'c->reward'), ('c->a44', 'c->angle'),
                         ('o->w', 'o->group.w'), ('o->a4c', 'o->cards'), ('o->a61', 'o->reward'),
                         ('o->a62', 'o->rng_state'), (']->w.', ']->widget.'), (']->a40', ']->reward')):
            replace(old, new)
        replace('        c->widget.a28 = 8;', '        if (!c) return;\n        c->widget.a28 = 8;')
    elif name == 'fn_801E2F40':
        replace('typedef struct WC { void* vt; int rc; u8 p8[2]; Pu pos; u8 pe[0x1a - 0xe]; '
                'Pt ofs; u8 p1e[0x3c - 0x1e]; struct WC* parent; RList l40; } WC;',
                'struct WC { WF widget; RList l40; };')
        replace('c->parent = o;', 'c->widget.a3c = o;')
        replace('c->rc++;', 'c->widget.rc++;')
        replace('''            WC* p = c->parent;
            if (p != NULL) {
                Pu t = ptSub(ptAdd(p->pos, p->ofs), *(Pt*)&c->pos);
                c->ofs.x = (s16)t.x; c->ofs.y = (s16)t.y;
            }''', '''            const WF& parent = o->widget;
            WF& child = c->widget;
            const Pu position = {static_cast<u16>(parent.x0), static_cast<u16>(parent.y0)};
            const Pt offset = {parent.a1a, parent.a1c};
            const Pt child_position = {child.x0, child.y0};
            const Pu delta = ptSub(ptAdd(position, offset), child_position);
            child.a1a = (s16)delta.x;
            child.a1c = (s16)delta.y;''')
    else:
        replace('struct FE10RotatingPanel;', 'using FE10Node801E215C = WF;')
        replace('struct FE10RotatingPanel *,', 'NativeCardDrawRequest *,')
        replace('''typedef struct FE10Node801E215C {
    char pad0[0xa];
    unsigned short ox, oy;
    short pad10[2];
    short dx, dy;
    char pad16[0x26];
    struct FE10Node801E215C *parent;
} FE10Node801E215C;
typedef struct FE10RotatingPanel {
    FE10Node801E215C *node;
    float angle;
} FE10RotatingPanel;''', '')
        replace('FE10RotatingPanel *panel', 'NativeCardDrawRequest *panel')
        replace('FE10Node801E215C *node = panel->node;',
                'if (!panel->card) return;\n    WF *node = &panel->card->widget;')
        replace('&node->ox', 'reinterpret_cast<unsigned short*>(&node->x0)')
        for old, new in (('node->ox', 'node->x0'), ('node->oy', 'node->y0'),
                         ('node->pad10[0]', 'node->x1'), ('node->pad10[1]', 'node->y1')):
            replace(old, new)
        for node in ('node', 'p', 'p2', 'p3', 'p4'):
            old = node + '->parent'
            if old in source:
                replace(old, 'static_cast<WF*>(' + node + '->a3c)')
        for node in ('node', 'p', 'p2', 'p3'):
            replace(f'*(float*)((char*){node}+0x2c)', f'{node}->sx')
    return source
