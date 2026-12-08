"""Read and update compact relationship tables with full-width native pointers."""

import re

from native_call_overlay import Edit, GAME


RH = GAME / 'rH_80112B48'
SUPPORT_SOURCE = RH / 'fn_80112C84.cpp'
SUPPORT_FALLBACKS = ('fn_80112CD4', 'fn_801197F4')
HEADER = '#include "native_support_tables.h"'
UNIT_HEADER = '#include "game/rH_80112B48/unit.h"'
PERSON_LOOKUP = 'void* fn_8010B1D8(const char*);'


def support_table_edits(edit: Edit) -> None:
    pair_loader(edit)
    support_loader(edit)
    support_readers(edit)
    for symbol in ('8012F558', '8012FD80'):
        edit(RH / f'fn_{symbol}.cpp', '__fabs(', '__builtin_fabs(')
    edit(RH / 'fn_8011ABCC.cpp', 'static_assert(sizeof(Slot) == 8, "Slot");',
         'typedef char CompactItemSlotSize[sizeof(Slot) == 8 ? 1 : -1];')


def pair_loader(edit: Edit) -> None:
    source = SUPPORT_SOURCE
    edit(source, '#pragma auto_inline off', HEADER + '\n#pragma auto_inline off')
    edit(source, 'extern u8* fn_8010B1D8(void*);', PERSON_LOOKUP)
    edit(source, 'extern void* fn_80244470(void*, int);', 'extern const char* fn_80244470(void*, int);')
    edit(source, '''#if TARGET_PC
/* host: KiznaData records used in place in the file: big-endian pointer fields */
struct PairEnt {
    FE10_BP32(void) a;
    FE10_BP32(void) b;
    u8 c;
    u8 d;
};
#else
struct PairEnt {
    void* a;
    void* b;
    u8 c;
    u8 d;
};
#endif''', 'typedef NativeCharacterPair PairEnt;')
    edit(source, '''struct UnitH {
    u8 pad0[0xEC];
    void* ec;
};

''', '')
    edit(source, '''    for (e = lbl_804CB7E4; e->a; e++) {
        e->a = fn_8010B1D8(e->a);
        e->b = fn_8010B1D8(e->b);
    }''', '''    for (e = lbl_804CB7E4; e && e->a.get(); e++) {
        const char* second = e->b.text();
        e->a.set(fn_8010B1D8(e->a.text()));
        e->b.set(second ? fn_8010B1D8(second) : 0);
    }''')
    # The current map also moved the name and model pointers to native fields.
    edit(source, 'extern u8* fn_8013B9A8(void);', 'struct MapModel;\nextern MapModel* fn_8013B9A8(void);\n'
         'extern void fe10_native_map_model_size(const MapModel*, unsigned char*, unsigned char*);')
    edit(source, 'extern int fn_8013554C(u8*);', 'extern int fn_8013554C(MapModel*);')
    edit(source, 'extern void fn_801379F8(u8*, int);', 'extern void fn_801379F8(MapModel*, int);')
    edit(source, '''    u8* g = fn_8013B9A8();
    m->w = g[0x4c];
    m->h = g[0x4d];''', '''    MapModel* g = fn_8013B9A8();
    unsigned char width, height;
    fe10_native_map_model_size(g, &width, &height);
    m->w = width;
    m->h = height;''')
    edit(GAME / 'rL_80133EB4/fn_8013608C.cpp', '#include "game/rL_80133EB4/map3d.h"',
         '#include "game/rL_80133EB4/map3d.h"\n\n'
         'extern "C" void fe10_native_map_model_size(const MapModel* map, u8* width, u8* height) {\n'
         '    *width = map->x4c;\n    *height = map->x4d;\n}\n')
    pair_codec(edit, source)

    source = RH / 'fn_80112F64.cpp'
    edit(source, '#pragma auto_inline off', UNIT_HEADER + '\n' + HEADER + '\n#pragma auto_inline off')
    edit(source, 'struct PairEnt { void* a; void* b; u8 c; u8 d; };', 'typedef NativeCharacterPair PairEnt;')
    edit(source, 'struct UnitH { u8 pad0[0xEC]; void* ec; };', 'typedef Unit UnitH;')
    edit(source, 'u->ec', 'u->person')
    edit(source, 'e = lbl_804CB7E4; e->a;', 'e = lbl_804CB7E4; e && e->a.get();')
    for pair in ('e', 'h'):
        edit(source, f'(a == {pair}->a && b == {pair}->b) || (a == {pair}->b && b == {pair}->a)',
             f'(a == {pair}->a.get() && b == {pair}->b.get()) || (a == {pair}->b.get() && b == {pair}->a.get())')
    for pair, field, ending in PAIR_QUERY_READS:
        edit(source, f'{pair}->{field}{ending}', f'{pair}->{field}.get(){ending}')
    edit(source, 'lbl_803EC418[i].a ||', 'lbl_803EC418[i].a.get() ||')
    edit(source, 'lbl_803EC418[i].b))', 'lbl_803EC418[i].b.get()))')
    edit(source, 'u->person == e->a)', 'u->person == e->a.get())')
    edit(source, 'p == g->b)', 'p == g->b.get())')
    for field in ('a', 'b'):
        edit(source, f'e->{field} = {field};', f'e->{field}.set({field});')


PAIR_QUERY_READS = (
    ('e', 'a', ' ||'), ('e', 'a', ';'), ('e', 'b', '))'), ('e', 'b', ';'),
    ('g', 'a', ';'), ('g', 'b', ';'),
)


def pair_codec(edit: Edit, source):
    for field in ('a', 'b'):
        edit(source, f'*(u16*)((u8*)e->{field} + 0x1c)', f'fe10_native_support_person_id(e->{field}.get())')


def support_loader(edit: Edit) -> None:
    source = RH / 'fn_80118F48.cpp'
    edit(source, '#pragma auto_inline off', HEADER + '\n#pragma auto_inline off')
    edit(source, 'extern void* fn_80244470(void*, int);', 'extern const char* fn_80244470(void*, int);')
    edit(source, '''struct SupEnt {
    void* a;
    void* b;
    u8 c;
};''', 'typedef NativeCharacterPair SupEnt;')
    edit(source, '(a == e->a && b == e->b) || (a == e->b && b == e->a)',
         '(a == e->a.get() && b == e->b.get()) || (a == e->b.get() && b == e->a.get())')
    edit(source, '''#if TARGET_PC
/* host: RelianceData is used in place in the file: big-endian fields */
struct SupItem {
    FE10_BP32(void) pid;
    u8 flag;
    u8 val;
};

struct SupData {
    FE10_BP32(void) pid;
    FE10_BE32 count;
    SupItem e[1];
};
#else
struct SupItem {
    void* pid;
    u8 flag;
    u8 val;
};

struct SupData {
    void* pid;
    int count;
    SupItem e[1];
};
#endif

extern u8* fn_8010B1D8(void*);

void fn_801198C8(SupData* p, int n) {
    int j;
    SupData* q;
    int i;
    lbl_804CB808 = fn_80077064(lbl_803687C8 + 0x86);
    for (i = 0; i < n; i++) {
        q = p;
        for (j = 0; j < p->count; j++) {
            if (q->e[0].pid) {
                q->e[0].pid = fn_8010B1D8(q->e[0].pid);
            }
            q = (SupData*)((u8*)q + 8);
        }
#if TARGET_PC
        /* person struct +0xdc is a 32-bit pointer slot */
        *(FE10_P32(SupData)*)(fn_8010B1D8(p->pid) + 0xdc) = p;
#else
        *(SupData**)(fn_8010B1D8(p->pid) + 0xdc) = p;
#endif
        p = (SupData*)&p->e[p->count];
    }
}''', PERSON_LOOKUP + '''

void fn_801198C8(SupData* p, unsigned int n) {
    lbl_804CB808 = fn_80077064(lbl_803687C8 + 0x86);
    for (unsigned int i = 0; i < n; i++) {
        const unsigned int count = p->count();
        SupItem* entries = p->items();
        for (unsigned int j = 0; j < count; j++) {
            const char* name = entries[j].pid.text();
            if (name) entries[j].pid.set(fn_8010B1D8(name));
        }
        unsigned char* person = static_cast<unsigned char*>(fn_8010B1D8(p->pid.text()));
        if (person) fe10_native_ptr32_store(person + 0xdc, p);
        p = reinterpret_cast<SupData*>(entries + count);
    }
}''')
    edit(source, '''struct UnitH {
    u8 pad0[0xEC];
    u8* ec;
};''', 'struct UnitH;\nstruct Unit;\nvoid* fe10_combat_unit_person(Unit*);')
    edit(source, '*(void**)(a->ec + 0xdc) && *(void**)(b->ec + 0xdc)',
         'fe10_native_person_support(fe10_combat_unit_person(reinterpret_cast<Unit*>(a))) &&\n'
         '        fe10_native_person_support(fe10_combat_unit_person(reinterpret_cast<Unit*>(b)))')
    pair_codec(edit, source)

    for symbol in ('80112C84', '80118F48'):
        source = RH / f'fn_{symbol}.cpp'
        map_function = 'PairMap' if symbol == '80112C84' else 'SupMap'
        for field in ('a', 'b'):
            edit(source, f'e->{field} = {map_function}(map, fn_8008A1B4(r));',
                 f'e->{field}.set({map_function}(map, fn_8008A1B4(r)));')
            edit(source, f'e->{field} = fn_8010B1B4((u16)fn_8008A1B4(r));',
                 f'e->{field}.set(fn_8010B1B4((u16)fn_8008A1B4(r)));')

    source = RH / 'fn_80119BB4.cpp'
    edit(source, 'extern "C" {', HEADER + '\nextern "C" {')
    edit(source, 'struct Pr { void* a; void* b; u8 c; };', 'typedef NativeCharacterPair Pr;')
    edit(source, 't = e->a;', 't = e->a.get();')
    edit(source, 'b == e->b) || (a == e->b && b == t)', 'b == e->b.get()) || (a == e->b.get() && b == t)')
    edit(source, 'e->a = a;\n        e->b = b;', 'e->a.set(a);\n        e->b.set(b);')


def support_readers(edit: Edit) -> None:
    for symbol in ('8012E830', '8012E854', '8012EA2C'):
        source = RH / f'fn_{symbol}.cpp'
        edit(source, UNIT_HEADER, UNIT_HEADER + '\n' + HEADER)
        if symbol == '8012EA2C':
            edit(source, '''struct SupItem { void* a; void* b; };
struct SupData { u8 pad0[8]; SupItem e[1]; };''', '')
            edit(source, '*(SupData**)((u8*)u->person + 0xdc)', 'fe10_native_person_support(u->person)')
            edit(source, '&d->e[i]', '&d->items()[i]')
            edit(source, 'extern s8 fn_801197F4(SupData*, int);', 'extern int fn_801197F4(SupData*, int);')
        else:
            edit(source, '''struct SupItem {
    void* pid;
    u8 flag;
    u8 val;
};

struct SupData {
    void* pid;
    int count;
    SupItem e[1];
};''', '')
            edit(source, 'return d->count;', 'return d->count();')
            edit(source, 'return SupOf(u->person)->e[i].pid;',
                 'SupData* d = SupOf(u->person);\n    return d && (unsigned int)i < d->count() ? d->items()[i].pid.get() : 0;')
            edit(source, 'return SupOf(p)->e[i].pid;',
                 'SupData* d = SupOf(p);\n    return d && (unsigned int)i < d->count() ? d->items()[i].pid.get() : 0;')
            if symbol == '8012E830':
                edit(source, '''    e = &SupOf(u->person)->e[i];
    if (e == 0) {''', '''    SupData* d = SupOf(u->person);
    if (!d || (unsigned int)i >= d->count()) {''')
                edit(source, '    SupItem* e;\n', '')
        edit(source, '*(SupData**)((u8*)p + 0xdc)', 'fe10_native_person_support(p)')


def support_fallback_source(name: str, source: str) -> str:
    def replace(old: str, new: str) -> None:
        nonlocal source
        if old not in source:
            raise ValueError(f'{name}: missing support data anchor {old!r}')
        source = source.replace(old, new)

    if name == 'fn_80112CD4':
        replace('struct PairEnt { void* a; void* b; u8 c; s8 d; };', 'typedef NativeCharacterPair PairEnt;')
        replace('e = lbl_804CB7E4; e->a;', 'e = lbl_804CB7E4; e && e->a;')
        replace('n += e->d;', 'n += static_cast<s8>(e->d);')
        replace('n += e2->d;', 'n += static_cast<s8>(e2->d);')
        source = re.sub(r'\b(e2?)->([ab])\b', r'\1->\2.get()', source)
    else:
        replace('struct Pr { void* a; void* b; u8 c; };', 'typedef NativeCharacterPair Pr;')
        replace('struct SEnt { void* pid; u8 pad4; u8 val; u8 pad6[2]; };\n'
                'struct SData { void* pid; u32 n; SEnt e[1]; };', 'typedef SupData SData;')
        replace('extern void* fn_8010B1D8(void*);', PERSON_LOOKUP)
        replace('p->e[i]', 'p->items()[i]')
        replace('*(s8*)&p->items()[i].val', 'static_cast<s8>(p->items()[i].val)')
        replace('fn_8010B1D8(p->pid)', 'fn_8010B1D8(p->pid.text())')
        replace('PairGet(a, p->items()[i].pid)', 'PairGet(a, p->items()[i].pid.get())')
        source = re.sub(r'\be->([ab])\b', r'e->\1.get()', source)
    return HEADER + '\n' + source
