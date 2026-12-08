"""Keep the recovered menu objects consistent between C and C++ on Windows."""

from native_call_overlay import Edit, GAME, automatic


PRELUDE = '#include "game/auto/m2c_prelude.h"'


def menu_storage_edits(edit: Edit) -> None:
    subtitle_edits(edit)
    side_list_edits(edit)
    incarnation_edits(edit)
    arrow_edits(edit)


def subtitle_edits(edit: Edit) -> None:
    source = GAME / 'rR_80175E5C/fn_8017A188.cpp'
    header = '#include "subtitle_panel.h"'
    edit(source, '''struct C4 { u8 r, g, b, a; };

/* Small-string layout: top bit of the first byte means heap. */
struct Str {
    union {
        u32 w;
        struct {
            u8 l;
            char d[11];
        } s;
        struct {
            u32 cap;
            u32 len;
            char* ptr;
        } h;
    };
};

struct Panel {
    u8 kind;
    u8 x1;
    u8 x2;
    u8 x3;
    s16 h;
    u8 pad6[2];
    f32 r, g, b;
    C4 col;
    Str s0;
    Str s1;
};

struct Tag { Tag() {} char c; };''', header + '\ntypedef SubtitleColor C4;\ntypedef SubtitlePanel Panel;')
    edit(source, 'int strlen(const char*);\nvoid fn_800250B0(Str*, int, u32, const char*, const char*, Tag);',
         'void* fn_80079150(u32);\nvoid fn_80079210(void*);')
    edit(source, '''    const char* txt = 0;
    int sm = !(p->s0.w >> 31);
    u32 n = sm ? p->s0.s.l & 0x7F : p->s0.h.len;
    if (n != 0) {
        txt = sm ? p->s0.s.d : p->s0.h.ptr;
    }
    sm = !(p->s1.w >> 31);
    n = sm ? p->s1.s.l & 0x7F : p->s1.h.len;
    if (n != 0) {
        txt = fn_800D0864(sm ? p->s1.s.d : p->s1.h.ptr);
    }''', '''    const char* txt = fe10_subtitle_text(&p->s0);
    if (const char* key = fe10_subtitle_text(&p->s1)) {
        txt = fn_800D0864(key);
    }''')
    edit(source, '''static inline bool Small(const Str* s) { return !(s->w >> 31); }
static inline u32 Size(const Str* s) { if (Small(s)) return s->s.l & 0x7F; return s->h.len; }
static inline void Assign(Str* s, const char* p) {
    u32 n = Size(s);
    fn_800250B0(s, 0, n, p, p + strlen(p), Tag());
}''', '''static void Assign(SubtitleString* string, const char* text) {
    __SIZE_TYPE__ length = __builtin_strlen(text);
    SubtitleString next = {};
    if (length < sizeof(next.small.text)) {
        next.small.length = (u8)length;
        __builtin_memcpy(next.small.text, text, length + 1);
    } else {
        if (length >= 0xffffffffu) return;
        char* buffer = (char*)fn_80079150((u32)length + 1);
        if (!buffer) return;
        __builtin_memcpy(buffer, text, length + 1);
        next.heap.tag = 0x80;
        next.heap.length = (u32)length;
        fe10_native_ptr32_store(&next.heap.offset, buffer);
    }
    if (void* previous = fe10_subtitle_heap(string)) fn_80079210(previous);
    *string = next;
}''')
    edit(source, '''    p->s0.h.cap = 0;
    p->s0.h.len = 0;
    p->s0.h.ptr = 0;
    p->s1.h.cap = 0;
    p->s1.h.len = 0;
    p->s1.h.ptr = 0;''', '''    p->s0 = SubtitleString();
    p->s1 = SubtitleString();''')
    edit(source, '    Assign(&p->s0, "");\n    Assign(&p->s1, "");\n', '')

    release = automatic('8017AB5C')
    edit(release, PRELUDE, PRELUDE + '\n' + header)
    edit(release, '''s8 *fn_8017AB5C(s8 *arg0, s32 arg1) {
    if (arg0 != NULL) {
        if (((arg0 + 0x24) != 0) && (((u32) M2C_FIELD(arg0, u32 *, 0x24) >> 0x1FU) != 0)) {
            fn_80079210(M2C_FIELD(arg0, s32 *, 0x2C));
        }
        if (((arg0 + 0x18) != NULL) && (((u32) M2C_FIELD(arg0, u32 *, 0x18) >> 0x1FU) != 0)) {
            fn_80079210(M2C_FIELD(arg0, s32 *, 0x20));
        }
        if (arg1 > 0) {
            fn_80078E24(arg0);
        }
    }
    return arg0;
}''', '''SubtitlePanel *fn_8017AB5C(SubtitlePanel *panel, s32 deleting) {
    if (panel != NULL) {
        void *first = fe10_subtitle_heap(&panel->s0);
        void *second = fe10_subtitle_heap(&panel->s1);
        if (second != NULL) fn_80079210(second);
        if (first != NULL) fn_80079210(first);
        panel->s0 = (SubtitleString){0};
        panel->s1 = (SubtitleString){0};
        if (deleting > 0) fn_80078E24(panel);
    }
    return panel;
}''')


def side_list_edits(edit: Edit) -> None:
    side_header = '#include "unit_side_list.h"'
    unit_header = '#include "game/rH_80112B48/unit.h"'
    unit_dir = GAME / 'rH_80112B48'
    side_dir = GAME / 'rP_80105B04'

    # The original team stride is twelve bytes. The two native list pointers
    # grow together, and the index keeps its own slot after them.
    init = automatic('8010DF10')
    edit(init, PRELUDE, PRELUDE + '\n' + side_header)
    edit(init, '''void fn_8010DF10(s8 *arg0, s8 arg1) {
    M2C_FIELD(arg0, s8 *, 8) = arg1;
    M2C_FIELD(arg0, s32 *, 0) = 0;
    M2C_FIELD(arg0, s32 *, 4) = 0;
}''', '''void fn_8010DF10(Fe10UnitSide *list, int side) {
    list->head = NULL;
    list->tail = NULL;
    list->idx = (u8)side;
}''')
    attach = unit_dir / 'fn_801223E0.cpp'
    edit(attach, unit_header, unit_header + '\n' + side_header)
    edit(attach, 'switch (t[8])', 'switch (fe10_unit_side_index(t))')
    compare = automatic('8010E398')
    edit(compare, PRELUDE, PRELUDE + '\n' + side_header)
    for arg in ('arg0', 'arg1'):
        edit(compare, f'M2C_FIELD({arg}, u8 *, 8)', f'fe10_unit_side_index({arg})')

    removal = side_dir / 'fn_8010E27C.cpp'
    edit(removal, '''#include "game/rP_80105B04/rp.h"
struct LUnit {
    u8 pad[0xE4];
    LUnit* prev;
    LUnit* next;
    u8 padEC[0x380 - 0xEC];
    s8 sideSlot;
};
struct SideList { LUnit* head; LUnit* tail; };''', unit_header + '\n' + side_header)
    edit(removal, 'fn_8010E27C(SideList* l, LUnit* u)', 'fn_8010E27C(Fe10UnitSide* l, Unit* u)')
    edit(removal, 'u->sideSlot = -1;', 'u->b380 = -1;')
    edit(removal, 'fn_8010E2F4(SideList* l)', 'fn_8010E2F4(Fe10UnitSide* l)')
    edit(removal, 'LUnit* u = l->head;', 'Unit* u = l->head;')

    list_source = side_dir / 'fn_8010DB48.cpp'
    edit(list_source, '''#include "game/rP_80105B04/rp.h"
/* Unit-side lists (lbl_804CB814): 11 {head, tail, n} with +8 the side index. */
struct LUnit {
    u8 pad[0xE4];
    LUnit* prev;
    LUnit* next;
    void* person;
    u8 padF0[4];
    struct SideL* side;
    u8 padF8[0x108 - 0xF8];
    u64 flags;
    u8 pad110[0x3F0 - 0x110];
};
struct SideL { LUnit* head; LUnit* tail; u8 idx; };''', unit_header + '\n' + side_header + '\n'
         'typedef Unit LUnit;\ntypedef Fe10UnitSide SideL;')
    edit(list_source, 'extern LUnit* lbl_804CB810;', 'extern SideL* lbl_804CB814;')
    edit(list_source, '''static inline LUnit* UnitGet(int id) {
    u8 k = id;
    if (k) return lbl_804CB810 + (k - 1);
    return 0;
}
''', '')
    edit(list_source, 'void fn_801223E0(LUnit* u, SideL* l);', 'void fn_801223E0(Unit* u, void* l);')
    edit(list_source, 'u->flags ', 'u->flags10C ')
    edit(list_source, 'u->side->idx', 'fe10_unit_side_index(u->team)')
    edit(list_source, 'void fn_8010DF24(SideL* l) {', '''void fe10_native_reorder_side_units(void) {
    const unsigned int group_flag = 0x400000;
    SideL pending;
    SideL* side = &lbl_804CB814[5];
    fn_8010DF10(&pending, side->idx);

    for (Unit* unit = side->head; unit;) {
        Unit* next = unit->next;
        if (unit->flags10C & group_flag) {
            fn_8010E27C((SideL*)unit->team, unit);
            fn_8010E168(&pending, unit);
        }
        unit = next;
    }
    for (Unit* unit = side->head; unit && !(unit->flags10C & group_flag);) {
        Unit* next = unit->next;
        fn_8010E27C((SideL*)unit->team, unit);
        fn_8010E168(&pending, unit);
        unit = next;
    }
    while (pending.head) {
        Unit* unit = pending.head;
        fn_8010E27C((SideL*)unit->team, unit);
        fn_8010E168(side, unit);
    }
}

void fn_8010DF24(SideL* l) {''')
    reorder = automatic('800231E4')
    edit(reorder, PRELUDE + '''
#if TARGET_PC
FE10_PROTO void fn_8010DF10(char *, char);
FE10_PROTO void fn_8010E168(void *, void *);
FE10_PROTO void fn_8010E27C(void *, void *);
#else
M2C_UNK fn_8010DF10();
M2C_UNK fn_8010E168();
M2C_UNK fn_8010E27C();
#endif
extern s8 *lbl_804CB814;

void fn_800231E4(void) {''', '#if TARGET_PC\n' + side_header + '''

void fn_800231E4(void) {
    fe10_native_reorder_side_units();
}
#else
#include "game/auto/m2c_prelude.h"
M2C_UNK fn_8010DF10();
M2C_UNK fn_8010E168();
M2C_UNK fn_8010E27C();
extern s8 *lbl_804CB814;
void fn_800231E4(void) {''')
    edit(reorder, '    return;\n}', '    return;\n}\n#endif')

    battle = GAME / 'rB_8002E1C4/fn_8002E1C4.c'
    edit(battle, '#include "battle_scene_state.h"', '#include "battle_scene_state.h"\n' + side_header)
    edit(battle, 'return ((const BUnit*)slot)->xf4[8];',
         'return fe10_unit_side_index(((const BUnit*)slot)->xf4);')

    # Keep side construction, map reset and saved team IDs on the same stride.
    init = unit_dir / 'fn_8012C5D8.cpp'
    edit(init, unit_header, unit_header + '\n' + side_header)
    edit(init, 'extern void fn_8010DF10(void*, int);\n', '')
    edit(init, 'extern void fn_8010E168(void*, Unit*);\n', '')
    edit(init, 'struct Team {\n    Unit* head;\n    Unit* tail;\n    int n;\n};', 'typedef Fe10UnitSide Team;')
    edit(init, '        lbl_804CB810 = (Unit*)fn_8028BE18(fn_800791B0(0x3E830), fn_8012E264, fn_8002E1EC, 0x3f0, 0xfe);',
         '''        lbl_804CB810 = (Unit*)fn_8028BE18(fn_800791B0(sizeof(Unit) * 0xfe + 0x10),
                                              (void*)fn_8012E264, (void*)fn_8002E1EC, sizeof(Unit), 0xfe);''')
    edit(init, '        lbl_804CB814 = (Team*)fn_8028BE18(fn_800791B0(0x94), 0, 0, 0xc, 0xb);',
         '''        lbl_804CB814 = (Team*)fn_8028BE18(fn_800791B0(sizeof(Team) * 0xb + 0x10),
                                              0, 0, sizeof(Team), 0xb);''')
    edit(init, '''    int i;
    int off;
    off = 0;
    for (i = 0; i < 0xb; i++) {
        fn_8010DF10((u8*)lbl_804CB814 + off, (u8)i);
        off += 0xc;
    }
    i = 0;
    off = 0;
    for (; i < 0xfe; i++) {
        fn_801221E8((Unit*)((u8*)lbl_804CB810 + off), i + 1);
        fn_8010E168((u8*)lbl_804CB814 + 0x30, (Unit*)((u8*)lbl_804CB810 + off));
        off += 0x3f0;
    }''', '''    for (int i = 0; i < 0xb; ++i) fn_8010DF10(&lbl_804CB814[i], i);
    for (int i = 0; i < 0xfe; ++i) {
        Unit* unit = &lbl_804CB810[i];
        fn_801221E8(unit, i + 1);
        fn_8010E168(&lbl_804CB814[4], unit);
    }''')

    restore = unit_dir / 'fn_8012D3EC.cpp'
    edit(restore, '#pragma auto_inline off', side_header + '\n#pragma auto_inline off')
    for declaration in ('void fn_8010E27C(void*, Unit*);', 'void fn_8010E168(void*, Unit*);',
                        'void fn_8010DF10(void*, int);'):
        edit(restore, 'extern ' + declaration + '\n', '')
    edit(restore, 'struct Team {\n    Unit* head;\n    Unit* tail;\n    int n;\n};', 'typedef Fe10UnitSide Team;')
    for i in (1, 2, 4, 5):
        edit(restore, f'    int o{i};\n', '')
    edit(restore, '''    for (i1 = 0, o1 = 0; i1 < 0xb; i1++) {
        fn_8010DF10((u8*)lbl_804CB814 + o1, (u8)i1);
        o1 += 0xc;
    }
    for (i2 = 0, o2 = 0; i2 < 0xfe; i2++) {
        fn_801221E8((Unit*)((u8*)lbl_804CB810 + o2), i2 + 1);
        fn_8010E168(&lbl_804CB814[4], (Unit*)((u8*)lbl_804CB810 + o2));
        o2 += 0x3f0;
    }''', '''    for (i1 = 0; i1 < 0xb; ++i1) fn_8010DF10(&lbl_804CB814[i1], i1);
    for (i2 = 0; i2 < 0xfe; ++i2) {
        fn_801221E8(&lbl_804CB810[i2], i2 + 1);
        fn_8010E168(&lbl_804CB814[4], &lbl_804CB810[i2]);
    }''')
    edit(restore, 'i4 = 0, o4 = 0; i4 < 0xb; i4++, o4 += 0xc', 'i4 = 0; i4 < 0xb; ++i4')
    edit(restore, '(u8*)lbl_804CB814 + o4', '&lbl_804CB814[i4]')
    edit(restore, 'i5 = 0, o5 = 0; i5 < n; o5 += 0x3f0, i5++', 'i5 = 0; i5 < n; ++i5')
    edit(restore, 'u = (Unit*)((u8*)lbl_804CB810 + o5);', 'u = &lbl_804CB810[i5];')
    edit(restore, 'u->team[8]', 'fe10_unit_side_index(u->team)')

    save = unit_dir / 'fn_801213D0.cpp'
    edit(save, 'struct Side { u8 v[0xc]; };', side_header + '\ntypedef Fe10UnitSide Side;')
    edit(save, 'u->team[8]', 'fe10_unit_side_index(u->team)')


def incarnation_edits(edit: Edit) -> None:
    header = '#include "incarnation_proc.h"'
    model_header = '#include "native_model_parameters.h"'
    model = GAME / 'rK_800CF8BC/fn_800E1E00.cpp'
    edit(model, '#include "proc_layout.h"', '#include "proc_layout.h"\n' + header)
    edit(model, 'int fn_800E4674(ModelProc* p) {', '''void fe10_native_set_incarnation_callbacks(ModelProc* model) {
    model->d->cb98 = fn_80101EEC;
    model->d->cb9C = fn_80102030;
}

int fn_800E4674(ModelProc* p) {''')

    source = automatic('801024F4')
    edit(source, PRELUDE + '''
#if TARGET_PC
FE10_PROTO void * fn_800E3A10(char *, void *, ...);
FE10_PROTO void fn_800E4904(char *, int, void *, ...);
FE10_PROTO void fn_800E5878(void *, void *);
#else
s8 * fn_800E3A10();
M2C_UNK fn_800E4904();
M2C_UNK fn_800E5878();
#endif
M2C_UNK fn_800F7790();
extern u8 fn_80101EEC[0x144];
extern u8 fn_80102030[0x1a8];
extern u8 lbl_80367D50[0x140];

void fn_801024F4(s8 *arg0) {
    M2C_UNK sp8;
    s8 *temp_r3;
    s8 *temp_r6;

    temp_r3 = fn_800E3A10(lbl_80367D50 + 0x10C, arg0, lbl_80367D50);
    if (temp_r3 != NULL) {
        fn_800F7790(&sp8, M2C_FIELD(arg0, s32 *, 0x30));
        fn_800E5878(temp_r3, M2C_FIELD(arg0, s32 *, 0x30));
        M2C_FIELD(M2C_FIELD(temp_r3, s8 **, 0x30), M2C_UNK **, 0x98) = fn_80101EEC;
        temp_r6 = M2C_FIELD(temp_r3, s8 **, 0x30);
        M2C_FIELD(temp_r6, M2C_UNK **, 0x9C) = fn_80102030;
        fn_800E4904(temp_r3, 0, arg0, temp_r6, fn_80102030);
    }
}''', PRELUDE + '\n' + header + '\n' + model_header + '''

typedef struct Position3 { f32 x, y, z; } Position3;
struct ModelProc *fn_800E3A10(const char *name, void *parent);
void fn_800E5878(void *model, void *unit);
Position3 fn_800F7790(struct MapUnit *unit);
extern const char lbl_80367D50[0x140];

void fn_801024F4(IncarnationProc *proc) {
    struct ModelProc *model = fn_800E3A10(lbl_80367D50 + 0x10C, proc);
    if (model == NULL) return;
    (void)fn_800F7790(proc->u);
    fn_800E5878(model, proc->u);
    fe10_native_set_incarnation_callbacks(model);
    fe10_native_model_set_pointer(model, 0, proc);
}''')

    directory = GAME / 'rE_800E5DE4'
    map_header = '#include "game/rE_800E5DE4/mapunit.h"'
    legacy_owner = 'typedef struct R2438 { u8 pad[0x30]; MapUnit* u; u8 b34; u8 b35; u8 b36; } R2438;'
    create = directory / 'fn_80103638.c'
    edit(create, 'typedef struct P38D0 { u8 pad[0x30]; void* a; u8 b34; u8 b35; u8 b36; } P38D0;',
         header + '\ntypedef IncarnationProc P38D0;')
    edit(create, 'P38D0* p = fn_800811E4(lbl_803854D0, parent);\n    p->a = a;',
         'P38D0* p = fn_800811E4(lbl_803854D0, parent);\n    p->u = a;')
    owner = directory / 'fn_80101E38.cpp'
    edit(owner, map_header, map_header + '\n' + header)
    edit(owner, legacy_owner, 'typedef IncarnationProc R2438;')
    edit(owner, 'fn_800893E4(lbl_80385070, fn_80104A70, &s)',
         'fn_800893E4(lbl_80385070, (void*)fn_80104A70, &s)')

    for symbol in ('80101EEC', '80102030'):
        source = directory / f'fn_{symbol}.cpp'
        edit(source, map_header, map_header + '\n' + header + '\n' + model_header)
        edit(source, legacy_owner + '''
typedef struct Task2 { u8 pad[0x30]; MapUnit* ctl; } Task2;
typedef struct Ctl { MapUnit* m; u8 pad[0xA0]; R2438* owner; } Ctl;''', 'typedef IncarnationProc R2438;')
        edit(source, 'extern void fn_800088A0(void*, f32);', 'extern void fn_800088A0(void*, f32);\n'
             'extern void* fe10_native_model_host(void*);')
        edit(source, 'FE10_PROTO void fn_80102928(MapUnit*, i32arg, int, int, p32arg);',
             'FE10_PROTO void* fn_80102928(MapUnit*, int, int, u16, void*);')
        edit(source, 'FE10_PROTO ptr32<void> fn_800F0994(char*);', 'FE10_PROTO int fn_800F0994(char*);')
        for script in ('80385148', '80385120'):
            edit(source, f'fn_800893E4(lbl_{script}, fn_80104A70, &s)',
                 f'fn_800893E4(lbl_{script}, (void*)fn_80104A70, &s)')
    edit(directory / 'fn_80101EEC.cpp', '''void fn_80101EEC(Task2* t) {
    R2438* o = ((Ctl*)t->ctl)->owner;''', '''void fn_80101EEC(ModelProc* model) {
    R2438* o = static_cast<R2438*>(fe10_native_model_pointer(model, 0));''')
    edit(directory / 'fn_80102030.cpp', '''void fn_80102030(Task2* t) {
    Ctl* c = (Ctl*)t->ctl;
    R2438* o = c->owner;
    MapUnit* m = c->m;''', '''void fn_80102030(ModelProc* model) {
    R2438* o = static_cast<R2438*>(fe10_native_model_pointer(model, 0));
    void* m = fe10_native_model_host(model);''')


def arrow_edits(edit: Edit) -> None:
    header = '#include "menu_arrow_storage.h"'
    renderer = GAME / 'rR_80175E5C/fn_80179214.cpp'
    edit(renderer, '#include "game/rR_80175E5C/strpool.h"',
         '#include "game/rR_80175E5C/strpool.h"\n' + header + '\n#include "native_model_parameters.h"')
    edit(renderer, '    u8* obj;', '    u32 model_slot;')
    edit(renderer, 'void fn_800E4AD4(f32, void*);\nvoid fn_800E48AC(f32, f32, f32, void*);\nvoid fn_800E4A40(f32, void*);',
         'void fn_800E4A40(void*, f32);')
    edit(renderer, 'FE10_PROTO void* fn_800E4060(const char*, p32arg);',
         'FE10_PROTO void* fn_800E4060(const char*, void*);')
    edit(renderer, '''        o = F(p, u8*, 0x30);
        if (o != 0) {
            fn_800E4AD4(0.05f, o);
            fn_800E48AC(F(p, f32, 0x3C) + dx, F(p, f32, 0x40) + dy, 0.0f, o);
            F(F(o, u8*, 0x30), s16, 8) = F(p, f32, 0x44);
            fn_800E4AD4(F(p, f32, 0x48), o);
            C4 c = *(C4*)(p + 0x5E);
            SetC(F(o, u8*, 0x30) + 0x64, c);
            F(o, u8*, 0x30)[0x10] = p[0x39];''', '''        o = (u8*)fe10_native_ptr32_load(p + FE10_ARROW_MODEL);
        if (o != 0) {
            fe10_native_arrow_display(o, F(p, f32, 0x3C) + dx, F(p, f32, 0x40) + dy,
                                       (s16)F(p, f32, 0x44), F(p, f32, 0x48), p[0x39], p + 0x5e);''')
    for angle in ('0.0', '90.0', '180.0', '270.0'):
        edit(renderer, f'fn_800E4A40({angle}f, o)', f'fn_800E4A40(o, {angle}f)')
    edit(renderer, '    F(p, int, 0x34) = 0;', '    fe10_native_ptr32_store((u8*)p + FE10_ARROW_TEXTURE, 0);')
    edit(renderer, '    switch (kind) {', '    void* model;\n    switch (kind) {')
    edit(renderer, 'p->obj = (u8*)fn_800E4060("EID_ARROW1", 4);', 'model = fn_800E4060("EID_ARROW1", (void*)4);')
    edit(renderer, 'p->obj = (u8*)fn_800E4060("EID_ARROW3", 4);', 'model = fn_800E4060("EID_ARROW3", (void*)4);')
    edit(renderer, 'p->obj = NULL;', 'model = NULL;')
    edit(renderer, '''    u8* o = p->obj;
    if (o != NULL) {
        u8* q = F(o, u8*, 0x30);
        F(q, int, 0x18) |= 0x101C;
    }''', '''    fe10_native_ptr32_store(&p->model_slot, model);
    if (model) fe10_native_model_add_flags(model, 0x101c);''')
    edit(renderer, '''static inline void Free(u8* e) {
    if (F(e, void*, 0x34) != 0) {
        fn_8001D424(F(e, void*, 0x34));
    }
    if (F(e, void*, 0x30) != 0) {
        fn_80081A90(F(e, void*, 0x30));
        F(e, void*, 0x30) = 0;
    }
    fn_80078E24(e);
}

''', '')
    edit(renderer, 'if (e != 0) Free(e);', 'fn_801795E8(e, 1);')

    other_owner = GAME / 'rR_80175E5C/fn_80175E7C.cpp'
    edit(other_owner, '#include "widget_counter_proc.h"', '#include "widget_counter_proc.h"\n' + header)
    edit(other_owner, '''static inline void FreeTex(u8* t) {
    if (t != NULL) {
        if (F(t, int, 0x34) != 0) fn_8001D424(F(t, void*, 0x34));
        if (F(t, int, 0x30) != 0) {
            fn_80081A90(F(t, void*, 0x30));
            F(t, int, 0x30) = 0;
        }
        fn_80078E24(t);
    }
}

''', '')
    for offset in ('0x20', '0x24'):
        edit(other_owner, f'FreeTex(F(p, u8*, {offset}));', f'fn_801795E8(F(p, u8*, {offset}), 1);')

    cleanup = automatic('801795E8')
    edit(cleanup, PRELUDE, PRELUDE + '\n' + header)
    edit(cleanup, '''s8 *fn_801795E8(s8 *arg0, s32 arg1) {
    if (arg0 != NULL) {
        if ((s32) M2C_FIELD(arg0, s32 *, 0x34) != 0) {
            fn_8001D424(M2C_FIELD(arg0, s32 *, 0x34));
        }
        if ((s32) M2C_FIELD(arg0, s32 *, 0x30) != 0) {
            fn_80081A90(M2C_FIELD(arg0, s32 *, 0x30));
            M2C_FIELD(arg0, s32 *, 0x30) = 0;
        }
        if (arg1 > 0) {
            fn_80078E24(arg0);
        }
    }
    return arg0;
}''', '''void *fn_801795E8(void *object, int deleting) {
    if (object != NULL) {
        u8 *arrow = object;
        void *texture = fe10_native_ptr32_load(arrow + FE10_ARROW_TEXTURE);
        void *model = fe10_native_ptr32_load(arrow + FE10_ARROW_MODEL);
        if (texture != NULL) {
            fn_8001D424(texture);
            fe10_native_ptr32_store(arrow + FE10_ARROW_TEXTURE, NULL);
        }
        if (model != NULL) {
            fn_80081A90(model);
            fe10_native_ptr32_store(arrow + FE10_ARROW_MODEL, NULL);
        }
        if (deleting > 0) fn_80078E24(arrow);
    }
    return object;
}''')

    model = GAME / 'rK_800CF8BC/fn_800E1E00.cpp'
    edit(model, '#include "incarnation_proc.h"', '#include "incarnation_proc.h"\n' + header)
    edit(model, 'int fn_800E4674(ModelProc* p) {', '''void fe10_native_arrow_display(void* model, f32 x, f32 y, s16 priority,
                               f32 scale, u8 alpha, const u8 color[4]) {
    ModelData* data = static_cast<ModelProc*>(model)->d;
    data->pos.x = x;
    data->pos.y = y;
    data->pos.z = 0.0f;
    data->scale.x = data->scale.y = data->scale.z = scale;
    data->x8 = priority;
    data->x10 = alpha;
    data->col.r = color[0];
    data->col.g = color[1];
    data->col.b = color[2];
    data->col.a = color[3];
}

int fn_800E4674(ModelProc* p) {''')
