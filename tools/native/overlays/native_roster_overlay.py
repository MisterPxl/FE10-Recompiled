"""Use the native sizes and pointee types when creating or drawing a unit roster."""

from native_call_overlay import Edit, GAME


ROSTER_DIR = GAME / 'rF_8017F400'
ROSTER_SOURCE = ROSTER_DIR / 'fn_801B78F0.cpp'
ROSTER_FALLBACK = 'fn_801B7004'


def roster_edits(edit: Edit) -> None:
    actor = GAME / 'rA_800068A0/fn_80006CF8.c'
    edit(actor, 'typedef struct GActor GActor;', '#include "actor_fields.h"')
    edit(actor, 'fn_80078CCC(0x9C, lbl_80360AAC + 0x24, 0)',
         'fn_80078CCC(sizeof(GActor), lbl_80360AAC + 0x24, 0)')
    edit(actor, '/* GActor_New */',
         'void fe10_native_configure_actor(GActor *actor, void *parent, void *animation, u32 flags) {\n'
         '    actor->parent = parent;\n'
         '    actor->x44 = animation;\n'
         '    actor->flags |= flags;\n'
         '}\n\n'
         'void *fe10_native_actor_transform(GActor *actor) {\n'
         '    return actor->x10;\n'
         '}\n\n'
         '/* GActor_New */')

    layout = (
        'struct W2 { u32 a, b; };\n'
        'struct LStat { W2 a; u16 hit; s8 atk; s8 avo; s8 crit; s8 cavo; u8 rmax; u8 rmin; };\n'
        'struct LEnt { u8* u; u32* h; void* w; LStat s;\n'
        ' LEnt() {}\n'
        ' LEnt(const LEnt& o) { u = o.u; h = o.h; w = o.w; s = o.s; }\n'
        ' LEnt& operator=(const LEnt& o) { u = o.u; h = o.h; w = o.w; s = o.s; return *this; }\n'
        '};'
    )
    for name in ('801B78F0', '801B6B18', '801B7644', '801B8DB4', '801B9F30'):
        edit(ROSTER_DIR / f'fn_{name}.cpp', layout, '#include "unit_roster.h"')
    edit(ROSTER_SOURCE, 'extern u32* fn_80006E1C(void);',
         '#include "actor_fields.h"\nextern GActor* fn_80006E1C(void);')
    edit(ROSTER_SOURCE, 'extern u32 fn_8000BD3C(void*);', 'extern void* fn_8000BD3C(void*);')
    edit(ROSTER_SOURCE, 'extern void fn_80006F20(u32*);', 'extern void fn_80006F20(GActor*);')
    edit(ROSTER_SOURCE, 'extern void fn_801B8B00(u32*);', 'extern void fn_801B8B00(LEnt*);')
    edit(ROSTER_SOURCE, 'fn_800791B0(0x1BD8), (void*)fn_801B8B00, 0, 0x1C, 0xFE',
         'fn_800791B0(0xFE * sizeof(LEnt) + 0x10), (void*)fn_801B8B00, 0, sizeof(LEnt), 0xFE')
    edit(ROSTER_SOURCE, 'u32* h = fn_80006E1C(); e->h = h; h[1] = (u32)(u + 0x28);',
         'GActor* h = fn_80006E1C(); e->h = h;')
    edit(ROSTER_SOURCE, 'h[0x11] = fn_8000BD3C(fn_800F4544(u, lbl_8036DEB0 + 0x9E));',
         'void* animation = fn_8000BD3C(fn_800F4544(u, lbl_8036DEB0 + 0x9E));')
    edit(ROSTER_SOURCE, 'h[0] |= fl;', 'fe10_native_configure_actor(h, u + 0x28, animation, fl);')
    edit(ROSTER_SOURCE, '} LView;\n',
         '} LView;\n\n'
         'typedef char RosterEntriesOffset[__builtin_offsetof(LView, ents) == __builtin_offsetof(RosterView, ents) ? 1 : -1];\n'
         'typedef char RosterCountOffset[__builtin_offsetof(LView, n) == __builtin_offsetof(RosterView, n) ? 1 : -1];\n'
         'typedef char RosterScrollOffset[__builtin_offsetof(LView, x6A) == __builtin_offsetof(RosterView, x6A) ? 1 : -1];\n'
         'typedef char RosterModeOffset[__builtin_offsetof(LView, x6C) == __builtin_offsetof(RosterView, x6C) ? 1 : -1];\n')

    constructor = ROSTER_DIR / 'fn_801B603C.cpp'
    edit(constructor, '/* gallery / bonus viewer */', '#include "unit_roster.h"\n\n/* gallery / bonus viewer */')
    edit(constructor, 'void* x38;     /* 0x38 */', 'LEnt* ents;    /* 0x38 */')
    edit(constructor,
         'void fn_801B8B00(u32* p) {\n    p[0] = 0;\n    p[1] = 0;\n    p[2] = 0;\n    p[3] = 0;\n    p[4] = 0;\n}',
         'void fn_801B8B00(LEnt* p) { *p = LEnt(); }')
    edit(constructor, '*(void**)((u8*)p->x38 + p->x62 * 0x1C)', 'p->ents[p->x62].u')
    columns = ROSTER_DIR / 'fn_801B7644.cpp'
    edit(columns, '    int off;\n    int i;\n    u8** q;\n    q = (u8**)p->ents;', '    int i;')
    edit(columns, '    off = 0;\n    for (; i < p->n; y += 0x20, off += 0x1C, i++, q += 7) {',
         '    for (; i < p->n; y += 0x20, i++) {\n        LEnt* entry = &p->ents[i];')
    edit(columns, 'u8* u = *q;', 'u8* u = entry->u;')
    edit(columns, 'g->cell((u8*)p->ents + off,', 'g->cell(entry,')
    renderer = ROSTER_DIR / 'fn_801B6738.cpp'
    edit(renderer, 'struct LEnt { u8* u; u8* h; u8 pad8[0x1c - 8]; };\n'
         'typedef struct LView {\n    u8 pad[0x38];\n    LEnt* ents;\n'
         '    u8 pad3C[0x61 - 0x3C];\n    u8 n;\n    u8 pad62[0x6A - 0x62];\n'
         '    s16 x6A;\n    u8 x6C;\n} LView;',
         '#include "unit_roster.h"\n#include "actor_fields.h"\ntypedef RosterView LView;')
    edit(renderer, 'u8* h = p->ents[k].h;', 'void* h = p->ents[k].h;')
    edit(renderer, 'fn_80312378(&t, &s, h + 0x10);', 'fn_80312378(&t, &s, fe10_native_actor_transform((GActor*)h));')


def roster_fallback_source(source: str) -> str:
    for old, new in (
        ('typedef struct FE10Self801B72F4 { unsigned char pad0[0x38]; unsigned char *list; void *unk3c; '
         'unsigned char pad40[0x21]; unsigned char rows; unsigned char pad62[6]; short unk68; short unk6a; '
         'signed char mode; } FE10Self801B72F4;', 'typedef RosterView FE10Self801B72F4;'),
        ('unsigned char *row;', 'LEnt *row;'),
        ('row = view->list;', 'row = view->ents;'),
        ('self->rows', 'self->n'),
        ('row += 0x1c', '++row'),
        ('self->unk6a', 'self->x6A'),
        ('*(unsigned char **)row', 'row->u'),
        ('self->mode', 'self->x6C'),
    ):
        if old not in source:
            raise ValueError(f'{ROSTER_FALLBACK}: native roster edit no longer applies to {old!r}')
        source = source.replace(old, new)
    return '#include "unit_roster.h"\n' + source
