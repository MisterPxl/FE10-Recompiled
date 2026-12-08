"""Use the same native list arrays at construction, selection and destruction."""

from native_call_overlay import Edit, GAME


UI = GAME / 'rI_801DD7D4'
MENU_LIST_SOURCE = UI / 'fn_801EC2BC.cpp'
MENU_LIST_HEADER = '#include "native_menu_lists.h"'
MENU_LIST_FALLBACKS = {
    'fn_80202344': (8, '80204454', '8020446C', '802044F4'),
    'fn_80206310': (3, '802109C0', '802109F0', '80210B00'),
    'fn_8020B8C8': (6, '802109D8', '80210A78', '80210F10'),
}
SCROLLBAR_FALLBACKS = ('fn_801EBF00', 'fn_801EC414', 'fn_801EC928')


def menu_list_edits(edit: Edit) -> None:
    for path in (UI / 'rlist.h', UI / 'fn_80200E50.cpp'):
        edit(path, 'void* fn_80079150(int);', 'void* fn_80079150(u32);')
    for path in (MENU_LIST_SOURCE, *(UI / name for name in (
            'fn_801E4D1C.cpp', 'fn_801ED290.cpp', 'fn_801EDC18.cpp', 'fn_801F0178.cpp',
            'fn_801FF6D4.cpp', 'fn_801FE5F8.cpp'))):
        edit(path, '#include "game/rI_801DD7D4/rlist.h"', MENU_LIST_HEADER)
    edit(UI / 'fn_80208844.cpp', '#pragma auto_inline off', MENU_LIST_HEADER + '\n#pragma auto_inline off')

    edit(MENU_LIST_SOURCE, 'void fn_8028C0D0(void*, void*, int, int);\n', '')
    for offset, count, destroy in ((0x88, 8, '801ECD88'), (0x74, 3, '801EDEE4'), (0x80, 6, '801EEEEC')):
        edit(MENU_LIST_SOURCE, f'fn_8028C0D0(o + {offset:#x}, fn_{destroy}, 0xc, {count});',
             f'fe10_destroy_menu_lists<{count}, fn_{destroy}>(*reinterpret_cast<NativeMenu{count}*>(o));')
    for offset, count, value in (('ac', 3, 'a8'), ('dc', 6, 'd8')):
        edit(MENU_LIST_SOURCE, f'*(void**)(*(u8**)(o + 0x{offset}) + 0x40)',
             f'reinterpret_cast<NativeMenu{count}*>(o)->title->value')
        edit(MENU_LIST_SOURCE, f'*(f32*)(o + 0x{value})', f'reinterpret_cast<NativeMenu{count}*>(o)->value')
    path = UI / 'fn_801E9270.cpp'
    edit(path, '#include "actor_layout.h"', '#include "actor_layout.h"\n' + MENU_LIST_HEADER)
    edit(path, '*(void**)(*(u8**)(o + 0xf8) + 0x40)', 'reinterpret_cast<NativeMenu8*>(o)->title->value')
    for count, value in ((3, 'a8'), (6, 'd8')):
        edit(path, f'*(f32*)(o + 0x{value})', f'reinterpret_cast<NativeMenu{count}*>(o)->value')
    edit(MENU_LIST_SOURCE, '#define MENU_CB(name, f, a)', '#define MENU_CB(name, Menu)')
    edit(MENU_LIST_SOURCE, 'u8 (*fp)(void*, void*) = *(u8 (**)(void*, void*))(o + f);',
         'Menu* menu = reinterpret_cast<Menu*>(o); \\\n    u8 (*fp)(void*, void*) = menu->filter;')
    edit(MENU_LIST_SOURCE, 'fp(x, *(void**)(o + a))', 'fp(x, menu->filterArg)')
    for name, old, count in (('801ED0E8', '0xf0, 0xf4', 8), ('801EE0F0', '0xa0, 0xa4', 3),
                             ('801EF0F8', '0xd0, 0xd4', 6)):
        edit(MENU_LIST_SOURCE, f'MENU_CB(fn_{name}, {old})', f'MENU_CB(fn_{name}, NativeMenu{count})')
    path = UI / 'fn_801E4D1C.cpp'
    for old, new in (
        ('struct LN2* next; int a, b;', 'struct LN2* next; void* a; void* b;'),
        ('struct V2 { int a, b; };', 'struct V2 { void* a; void* b; };'),
        ('fn_80079150(0x10)', 'fn_80079150(sizeof(LN2))'),
        ('void fn(LW* o, int a, int b)', 'void fn(LW* o, void* a, void* b)'),
        ('RL2* l = &((LW##fn*)o)->l[k];', 'RL2* l = reinterpret_cast<RL2*>(&fe10_menu_list<base>(o, k));'),
        ('if (k != nmax)', 'if (static_cast<unsigned>(k) < (nmax == 0xd ? 12 : nmax - 1))'),
    ):
        edit(path, old, new)

    for name, node in (('fn_801ED290.cpp', 'LN'), ('fn_801F0178.cpp', 'LN'),
                       ('fn_80208844.cpp', 'LN'), ('fn_shop.h', 'LS')):
        path = UI / name
        if name == 'fn_shop.h':
            edit(path, '#define ATS(name, SZ, CU)', MENU_LIST_HEADER + '\n#define ATS(name, SZ, CU)')
        edit(path, 'u8* c; u8* s;', 'u8* c;')
        edit(path, 'c = (u8*)w + i * 2;', 'c = fe10_menu_fields<SZ>(w) + i * 2;')
        edit(path, '    s = (u8*)w + i * 12; \\\n    if (*(int*)(s + SZ) == 0)',
             '    if (fe10_menu_size<SZ>(w, i) == 0)')
        edit(path, f'adv(*({node}**)(s + SZ + 8), n)',
             f'adv(reinterpret_cast<{node}*>(fe10_menu_first<SZ>(w, i)), n)')

    for name, old, new in (
        ('801ED290', '*(int*)((u8*)o + i * 12 + SZ)', 'fe10_menu_size<SZ>(o, i)'),
        ('801ED290', '*(LN**)((u8*)o + i * 12 + SZ + 8)', 'reinterpret_cast<LN*>(fe10_menu_first<SZ>(o, i))'),
        ('801EDC18', '*(u32*)((u8*)o + i * 12 + sz)', 'fe10_menu_size<sz>(o, i)'),
        ('801FF6D4', '*(u32*)((u8*)o + i * 12 + SZ)', 'fe10_menu_size<SZ>(o, i)'),
        ('801FE5F8', '*(u32*)((u8*)o + o->v34() * 12 + sz)', 'fe10_menu_size<sz>(o, o->v34())'),
    ):
        edit(UI / f'fn_{name}.cpp', old, new)
    for name, offset in (('801EDC18', 'sz'), ('801FF6D4', 'SZ')):
        edit(UI / f'fn_{name}.cpp', 'c = (u8*)o + i * 2;', f'c = fe10_menu_fields<{offset}>(o) + i * 2;')
    for old, new in (
        ('F16(o, rows)', 'F16(fe10_menu_fields<sz>(o), rows)'),
        ('(u8*)o + sm', 'fe10_menu_fields<sz>(o) + sm'),
        ('*(void**)((u8*)o + 0x4c)', 'fe10_menu_scrollbar<sz>(o)'),
    ):
        edit(UI / 'fn_801EDC18.cpp', old, new)
    for old, new in (
        ('P##fn* q = (P##fn*)o;', 's16* clip = fe10_menu_clip<SZ>(o, XE);'),
        ('q->r.a', 'clip[0]'), ('q->r.b', 'clip[1]'), ('q->r.c', 'clip[2]'), ('q->r.d', 'clip[3]'),
        ('&q->r', 'clip'),
        ('q->f', 'FP(fe10_menu_fields<SZ>(o), XF)'),
        ('F16(o, XR)', 'F16(fe10_menu_fields<SZ>(o), XR)'),
        ('F16(o, XP', 'F16(fe10_menu_fields<SZ>(o), XP'),
        ('(u8*)o + i * 2 + 0x58', 'fe10_menu_fields<SZ>(o) + i * 2 + 0x58'),
        ('Child* k = b->x4c;', 'Child* k = reinterpret_cast<Child*>(fe10_menu_scrollbar<SZ>(o));'),
        ('setR(k, n * 0x1c, rows * 0x1c,', 'if (k) setR(k, n * 0x1c, rows * 0x1c,'),
    ):
        edit(UI / 'fn_801ED290.cpp', old, new)
    path = UI / 'fn_801ED290.cpp'
    edit(path, 'u8 pad[0x12]; s16 x12,', 'u8 pad[0x16]; s16 x12,')
    edit(path, 'u8 p22[0x40 - 0x22]; int lsize; LNode* lprev; LNode* lnext; Child* x4c;',
         'u8 p22[sizeof(WF) - 0x26]; int lsize; LNode* lprev; LNode* lnext; Child* x4c;')
    edit(path, 'u8 pad[0x40]; s16 x40, x42, x44;', 'u8 pad[sizeof(WF)]; s16 x40, x42, x44;')
    for old, new in (
        ('q->p0', 'F16(fe10_menu_fields<SZ>(o), px0)'),
        ('q->px', 'F16(fe10_menu_fields<SZ>(o), px0 + 2)'),
        ('q->py', 'F16(fe10_menu_fields<SZ>(o), px0 + 4)'),
        ('(u8*)o + 0x51', 'fe10_menu_fields<SZ>(o) + 0x51'),
        ('(u8*)o + 0x52', 'fe10_menu_fields<SZ>(o) + 0x52'),
        ('(u8*)o + 0x54', 'fe10_menu_fields<SZ>(o) + 0x54'),
        ('u8 pad[0x3c];', 'u8 pad[sizeof(WF) - sizeof(void*)];'),
        ('u8 pad[0x12]; s16 x12,', 'u8 pad[0x16]; s16 x12,'),
    ):
        edit(UI / 'fn_801FF6D4.cpp', old, new)
    edit(UI / 'fn_801EDC18.cpp', 'u8 pad[0x3c];', 'u8 pad[sizeof(WF) - sizeof(void*)];')
    for old, new in (
        ('(u8*)o + o->v34() * 2', 'fe10_menu_fields<sz>(o) + o->v34() * 2'),
        ('(u8*)o + rows', 'fe10_menu_fields<sz>(o) + rows'),
    ):
        edit(UI / 'fn_801FE5F8.cpp', old, new)

    path = UI / 'fn_80207670.cpp'
    edit(path, 'l = (Slot*)((u8*)w + SLOT);', 'l = reinterpret_cast<Slot*>(&fe10_menu_list<SLOT>(w, 0));')
    edit(path, '((SW*)w)->cur[j]', 'reinterpret_cast<s16*>(fe10_menu_fields<SLOT>(w) + CU)[j]')
    edit(path, '(u8*)w + q * 2 + CU', 'fe10_menu_fields<SLOT>(w) + q * 2 + CU')

    path = UI / 'fn_801ECF94.cpp'
    edit(path, '#pragma auto_inline off', MENU_LIST_HEADER + '\n#pragma auto_inline off')
    edit(path, '#define POS(fn, CU)', '#define POS(fn, CU, SZ)')
    edit(path, '(u8*)o + o->v34() * 2', 'fe10_menu_fields<SZ>(o) + o->v34() * 2')
    for name, cur, base in (('801ECF94', '68', '88'), ('801EDF9C', '5e', '74'),
                            ('801EEFA4', '64', '80'), ('801FE8BC', '70', '98')):
        edit(path, f'POS(fn_{name}, 0x{cur})', f'POS(fn_{name}, 0x{cur}, 0x{base})')


def menu_list_fallback_source(name: str, source: str) -> str:
    if name in SCROLLBAR_FALLBACKS:
        old = 'struct SO { WF w; u8 p[0xc]; SB* a4c;'
        if old not in source:
            raise ValueError(f'{name}: native scrollbar layout no longer applies')
        return (MENU_LIST_HEADER + '\n' + source.replace(old, 'struct SO { WF w; RList children; SB* a4c;')
                .replace('fn_80079150(0xa4)', 'fn_80079150(sizeof(SB))')
                .replace('v0C(int, int)', 'v0C(void*, int)').replace('(int)s->a4c', 's->a4c'))
    count, init, clear, sort = MENU_LIST_FALLBACKS[name]

    def replace(old: str, new: str) -> None:
        nonlocal source
        if old not in source:
            raise ValueError(f'{name}: native menu list edit no longer applies to {old!r}')
        source = source.replace(old, new)

    if count == 8:
        first = 'struct BB {'
        marker = 'struct Nw {'
        replace(source[source.index(first):source.index(marker)], 'using BB = NativeMenu8;\n')
        replace('void fn_8028BFD8(void*, void*, void*, int, int);\n', '')
        replace('void fn_801ECD88(void* p, void* arg);', f'void fn_{clear}(RList*);')
        replace(f'void fn_{init}(void* p);', f'void fn_{init}(RList*);')
        replace('fn_80079150(0xfc)', 'fn_80079150(sizeof(BB))')
        replace('struct Nw { WF w; int a40; W3 a44; };', 'struct Nw { NativeMenuTitle title; W3 a44; };')
        replace('fn_80079150(0x50)', 'fn_80079150(sizeof(Nw))')
        replace('n->w', 'n->title.w')
        replace('n->a40', 'n->title.value')
        replace('b->xf8 = &n->title.w;', 'b->xf8 = &n->title;')
        replace('b->xf8->', 'b->xf8->w.')
        replace('WF* w = b->xf8;', 'WF* w = &b->xf8->w;')
        replace('fn_8028BFD8(b->arr, (void *)fn_80204454, (void *)fn_801ECD88, 0xc, 8);',
                f'for (RList& list : b->lists) fn_{init}(&list);')
        replace('''            FnE g;
            g.f = lbl_8038E4A4;
            forEach(&b->arr[0], &b->arr[8], g);''', f'            for (RList& list : b->lists) fn_{clear}(&list);')
        replace(f'void fn_{sort}(void*, Z8*);', f'void fn_{sort}(RList*, Z8);')
        replace('(u8*)q + i * 0xc + 0x88, (Z8*)&e', '&q->lists[i], Z8{e.c}')
        for old, new in (
            ('x4c', 'scrollbar'), ('x50', 'active'), ('x51', 'cursorVisible'), ('x52', 'highlightVisible'),
            ('x54', 'depth'), ('x58', 'top'), ('x68', 'cursor'), ('x7a', 'cursorX'), ('x7c', 'cursorY'),
            ('x7e', 'rows'), ('x80', 'scroll'), ('x84', 'rowX'), ('x86', 'rowY'), ('xf8', 'title'),
        ):
            replace(f'b->{old}', f'b->{new}')
        replace('o->x40->x51', 'o->x40->cursorVisible')
        replace('b->xf0 = 0;', 'b->filter = 0;\n        b->filterArg = 0;')
        source = MENU_LIST_HEADER + '\n' + source
    else:
        first = 'struct LSH {'
        marker = 'struct MemF {'
        replace(source[source.index(first):source.index(marker)], f'using LSH = NativeMenu{count};\n')
        destructor = '801EDEE4' if count == 3 else '801EEEEC'
        replace(f'void* fn_{destructor}(void*, int);', f'void fn_{clear}(RList*);')
        replace(f'void fn_{init}(void*);', f'void fn_{init}(RList*);')
        replace('void fn_8028BFD8(void*, void*, void*, int, int);\n', '')
        replace('fn_80079150(0xb0)' if count == 3 else 'fn_80079150(0xe0)', 'fn_80079150(sizeof(LSH))')
        replace('struct L50 { WF w; int a40; MF0 t; };', 'struct L50 { NativeMenuTitle title; MF0 t; };')
        replace('fn_80079150(0x50)', 'fn_80079150(sizeof(L50))')
        replace('b->w', 'b->title.w')
        replace('b->a40', 'b->title.value')
        replace('s44 = &o->l44;', 's44 = reinterpret_cast<LN*>(&o->children.prev);')
        replace(f'fn_8028BFD8(o->ls, (void *)fn_{init}, (void *)fn_{destructor}, 0xc, {count});',
                f'for (RList& list : o->lists) fn_{init}(&list);')
        replace(f'rb = o->ls; re = o->ls + {count}; forEachA(rb, re, memf(lbl_8038F{"428" if count == 3 else "440"}));',
                f'for (RList& list : o->lists) fn_{clear}(&list);')
        replace('newS(LN*& s44, RL0*& rb, RL0*& re)', 'newS(LN*& s44)')
        replace('    RL0* rb;\n    RL0* re;\n', '')
        replace('newS(s44, rb, re)', 'newS(s44)')
        replace('    u8* s;\n', '')
        replace(f's = (u8*)o->x4c; i = 0; while (1) {{ EC e; fn_{sort}(s + i * 0xc + {"0x74" if count == 3 else "0x80"}, &e); if (++i == {count}) break; }}',
                f'for (i = 0; i < {count}; ++i) {{ EC e; fn_{sort}(&m->lists[i], e); }}')
        replace(f'void fn_{sort}(void*, void*);', f'struct EC;\nvoid fn_{sort}(RList*, EC);')
        for old, new in (
            ('a4c', 'scrollbar'), ('a50', 'active'), ('a51', 'cursorVisible'), ('a52', 'highlightVisible'),
            ('a54', 'depth'), ('a58', 'top'), ('a5e', 'cursor'), ('a66', 'cursorX'), ('a68', 'cursorY'),
            ('a6a', 'rows'), ('a6c', 'scroll'), ('a70', 'rowX'), ('a72', 'rowY'), ('aa8', 'value'),
        ):
            replace(f'o->{old}', f'o->{new}')
        replace('o->aac', 'o->title')
        replace('o->title = b;', 'o->title = &b->title;')
        replace('o->aa0 = 0;', 'o->filter = 0;\n        o->filterArg = 0;')
        replace('X4C->a51', 'X4C->cursorVisible')
        source = MENU_LIST_HEADER + '\n' + source
    return source
