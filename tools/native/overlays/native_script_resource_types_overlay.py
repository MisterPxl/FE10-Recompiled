"""Match script callbacks and packed resource cursors to their native APIs."""

from native_call_overlay import Edit, GAME, automatic


EVENT = GAME / 'rE_800E5DE4'
TABLES = GAME / 'rP_80105B04'
LOOKUP_HEADER = '#include "unit_animation_lookup.h"'


def script_resource_types_edits(edit: Edit) -> None:
    event_declarations(edit)
    animation_calls(edit)
    resource_tables(edit)
    unit_event_calls(edit)


def event_declarations(edit: Edit) -> None:
    edit(EVENT / 'evproc.h', 'extern EvCmd* fn_800E3810(char*, void*);',
         'extern void fn_800E5DE4(EvProc*, void (*)(EvProc*), const char*);\n'
         'extern EvCmd* fn_800E3810(char*, void*);')


def animation_calls(edit: Edit) -> None:
    calls = EVENT / 'fn_80100760.cpp'
    old = '''typedef union PSlot {
    s32 i;
    u32 u;
    f32 f;
    u16 h;
    GXColor c;
    void* p;
    MapUnit* m;
} PSlot;

typedef struct UProc {
    u8 pad0[0x30];
    MapUnit* unit; /* 0x30 */
    PSlot s34;     /* 0x34 */
    PSlot s38;     /* 0x38 */
    PSlot s3C;     /* 0x3C */
    PSlot s40;     /* 0x40 */
} UProc;

typedef struct Probe { u8 pad[0x30]; void* a; } Probe;'''
    edit(calls, old, '#include "unit_animation_proc.h"\n' + LOOKUP_HEADER)
    edit(calls, '''extern void* fn_800893E4(void*, void*, Probe*);
#if TARGET_PC
extern FE10_PROTO UProc* fn_80081050(void*, p32arg);
#else
extern UProc* fn_80081050(void*, int);
#endif
extern void fn_80104A70(void* a, void* b);
#if TARGET_PC
extern FE10_PROTO ptr32<void> fn_800F0994(char*);
#else
extern void* fn_800F0994(char*);
#endif
#if TARGET_PC
extern FE10_PROTO void fn_80102928(MapUnit*, i32arg, int, int, p32arg);
#else
extern void fn_80102928(MapUnit*, void*, int, int, int);
#endif''', '''extern Proc* fn_80081050(void*, Proc*);
extern int fn_800F0994(char*);
extern void* fn_80102928(MapUnit*, int, int, u16, void*);''')
    edit(calls, 'static inline UProc* Fade2(MapUnit* u, int i, int n, int pri)',
         'static inline UProc* Fade2(MapUnit* u, int i, int n, Proc* parent)')
    edit(calls, '    q = fn_80081050(lbl_80385120, pri);\n',
         '    q = reinterpret_cast<UProc*>(fn_80081050(lbl_80385120, parent));\n')
    edit(calls, '    Fade2(p->unit, 1, 2, 3);', '    Fade2(p->unit, 1, 2, reinterpret_cast<Proc*>(3));')
    edit(calls, '''    Probe s;
    UProc* q;
    s.a = u;
    fn_800893E4(lbl_80385120, fn_80104A70, &s);
#if TARGET_PC
    if (pri == 0) pri = (void*)3;
#else
    if (pri == 0) pri = 3;
#endif
    q = reinterpret_cast<UProc*>(fn_80081050(lbl_80385120, parent));
    q->unit = u;
    q->s40.i = n;
    q->s38.c = fn_800F201C(i);
    return q;''', '    return Fade2(u, i, n, pri ? static_cast<Proc*>(pri) : reinterpret_cast<Proc*>(3));')
    edit(calls, 'extern void fn_80104AA4(void* a, void* b);', '')
    for symbol in ('80104A70', '80104AA4'):
        path = automatic(symbol)
        edit(path, '#include "game/auto/m2c_prelude.h"', LOOKUP_HEADER)
    edit(automatic('80104A70'), '''void fn_80081A90(void*, void*);
s32 fn_80104A70(u8 *arg0, u8 *arg1) {
    if (*(u32*)(arg0 + 0x30) == *(u32*)(arg1 + 0x30)) {
        fn_80081A90(arg0, arg1);
    }
    return 0;
}''', '''void fn_80081A90(Proc*);

Proc* fn_80104A70(Proc* candidate, void* context) {
    if (fe10_animation_probe_matches(candidate, context)) {
        fn_80081A90(candidate);
    }
    return 0;
}''')
    edit(automatic('80104AA4'), '''s8 *fn_80104AA4(s8 *arg0, s8 *arg1) {
    if ((u32) M2C_FIELD(arg0, u32 *, 0x30) != (u32) M2C_FIELD(arg1, u32 *, 0x30)) {
        return NULL;
    }
    return arg0;
}''', '''Proc* fn_80104AA4(Proc* candidate, void* context) {
    return fe10_animation_probe_matches(candidate, context) ? candidate : 0;
}''')


def resource_tables(edit: Edit) -> None:
    source = TABLES / 'fn_80109B18.cpp'
    edit(source, '#include "game/rP_80105B04/rp.h"',
         '#include "game/rP_80105B04/rp.h"\n#include "native_resource_table.h"')
    # Neither startup view owns its data. Access the packed words in place, as the
    # other readers do, rather than calling a shared Metrowerks data vtable.
    edit(source, '''#if TARGET_PC
/* Host: stream object as MemStream/Block (rD/rJ, TARGET_PC): vt at +0x20 */
struct RdS {
    void* buf;
    u8 a[0x10];
    u8 own;
    void* vt;
    u8 b[4];
};
#else''', '#if !TARGET_PC')
    edit(source, '''#if TARGET_PC
/* MWCC places the vptr after the base data (+0x10), clang at +0; call vtable slot 2
   (at(), fn_8007A4DC) of the data vtable directly. It returns the stream cursor, which
   points at big-endian 32-bit pointer fields in the file. */
#define AT(r) ((bptr32<void>*)((void* (*)(RdS*))((void**)(r).vt)[2])(&(r)))
#else
#define AT(r) (((RdV*)&(r))->at())
#endif
void fn_8010AF44(void) {''', '''#if TARGET_PC
void fn_8010AF44(void) {
    u8* cursor = static_cast<u8*>(fn_80077064(lbl_80367F68 + 0xAF));
    if (!cursor) return;
    const u32 count = fe10_ld32(cursor);
    cursor += 4;
    for (u32 i = 0; i < count; ++i) {
        fe10_relocate_resource_name(cursor, fn_80076F54);
        cursor += 4;
        while (fe10_ld32(cursor)) {
            fe10_relocate_resource_name(cursor, fn_80076F54);
            cursor += 8;
        }
        cursor += 4;
    }
}
#else
#define AT(r) (((RdV*)&(r))->at())
void fn_8010AF44(void) {''')
    edit(source, '''}

void* fn_80075FB4''', '''}
#endif

void* fn_80075FB4''')
    edit(source, 'void* fn_80076F54(void*);', 'void* fn_80076F54(const char*);')
    edit(source, 'void fn_80076D48(p32arg, void*);', 'void fn_80076D48(const char*, void*);')
    edit(source, 'fn_80076D48(fe10_ld32(p), p);', 'fn_80076D48(fe10_resource_name(p), p);')
    edit(source, 'fn_80076D48(FE10_PTRINT(fe10_p32(fe10_ld32(q + 4))), q);',
         'fn_80076D48(fe10_resource_name(q + 4), q);')
    edit(source, 'extern u8* lbl_804CB7CC; extern int lbl_804CB7C8; extern u32 lbl_804CB7D0; extern void** lbl_804CB7D4;',
         'extern u8* lbl_804CB7CC; extern int lbl_804CB7C8; extern u32 lbl_804CB7D0; extern ItemRec* lbl_804CB7D4;')
    edit(source, '    RdS r;\n    int i;', '#if !TARGET_PC\n    RdS r;\n#endif\n    int i;')
    edit(source, '''    fn_8008A48C(&r, fn_80077064(lbl_80367F68 + 0x73));
    lbl_804CB7D0 = fn_8008A1DC(&r);
#if TARGET_PC
    lbl_804CB7D4 = (void**)AT(r);
#else
    lbl_804CB7D4 = AT(r);
#endif
    r.vt = lbl_80380940;
    if (r.own) {
        fn_80078E24(r.buf);
        r.buf = 0;
        r.own = 0;
    }''', '''#if TARGET_PC
    e = static_cast<u8*>(fn_80077064(lbl_80367F68 + 0x73));
    lbl_804CB7D0 = e ? fe10_ld32(e) : 0;
    lbl_804CB7D4 = e ? reinterpret_cast<ItemRec*>(e + 4) : 0;
#else
    fn_8008A48C(&r, fn_80077064(lbl_80367F68 + 0x73));
    lbl_804CB7D0 = fn_8008A1DC(&r);
    lbl_804CB7D4 = reinterpret_cast<ItemRec*>(AT(r));
    r.vt = lbl_80380940;
    if (r.own) {
        fn_80078E24(r.buf);
        r.buf = 0;
        r.own = 0;
    }
#endif''')

    # The table loaders decode 32-bit big-endian window offsets via Rd() / fn_80109A88(),
    # but their callees expect host pointers.
    job_loader = TABLES / 'fn_8010A2FC.cpp'
    edit(job_loader, 'void fn_801115A8(void* p, p32arg v);', 'void fn_801115A8(void* p, const char* v);')
    edit(job_loader, 'void fn_8011AEA0(void* p, p32arg id, int a, int b);', 'void fn_8011AEA0(void* p, void* id, int a, int b);')
    edit(job_loader, 'void fn_8011097C(void* p, p32arg v);', 'void fn_8011097C(void* p, const char* v);')
    edit(job_loader, 'void fn_80076D48(p32arg v, void* p);', 'void fn_80076D48(const char* v, void* p);')
    edit(job_loader, 'fn_801115A8(j + 0xB8, W(j, 0xE8));',
         'fn_801115A8(j + 0xB8, (const char*)fe10_p32(W(j, 0xE8)));')
    edit(job_loader, 'fn_801115A8(j + 0xD0, Rd(q));',
         'fn_801115A8(j + 0xD0, (const char*)fe10_p32(Rd(q)));')
    edit(job_loader, 'fn_8011AEA0(j + 0x24, Rd(q), 1, 0);',
         'fn_8011AEA0(j + 0x24, fe10_p32(Rd(q)), 1, 0);')
    edit(job_loader, 'fn_8011097C(j + 0xEE, Rd(q));',
         'fn_8011097C(j + 0xEE, (const char*)fe10_p32(Rd(q)));')
    edit(job_loader, 'fn_80076D48(W(j, 0), j);',
         'fn_80076D48((const char*)fe10_p32(W(j, 0)), j);')

    item_loader = TABLES / 'fn_8010A958.cpp'
    edit(item_loader, 'void fn_8011097C(void* p, p32arg v);', 'void fn_8011097C(void* p, const char* v);')
    edit(item_loader, 'void fn_80076D48(p32arg v, void* p);', 'void fn_80076D48(const char* v, void* p);')
    edit(item_loader, 'u8 fn_8010F73C(p32arg);', 'u8 fn_8010F73C(const char*);')
    edit(item_loader, 'u16 fn_801112A8(p32arg);', 'u16 fn_801112A8(const char*);')
    edit(item_loader, 'void fn_8010FFFC(void*, p32arg);', 'void fn_8010FFFC(void*, const char*);')
    edit(item_loader, 'u8 fn_8010F988(p32arg);', 'u8 fn_8010F988(const char*);')
    edit(item_loader, 'B(j, 0x12) = fn_8010F73C(Rd(s));',
         'B(j, 0x12) = fn_8010F73C((const char*)fe10_p32(Rd(s)));')
    edit(item_loader, 'B(j, 0x13) = fn_8010F73C(Rd(s));',
         'B(j, 0x13) = fn_8010F73C((const char*)fe10_p32(Rd(s)));')
    edit(item_loader, 'H(j, 0x18) = fn_801112A8(Rd(s));',
         'H(j, 0x18) = fn_801112A8((const char*)fe10_p32(Rd(s)));')
    edit(item_loader, 'for (k = 0; k < nA; k++) fn_8010FFFC(j, Rd(q));',
         'for (k = 0; k < nA; k++) fn_8010FFFC(j, (const char*)fe10_p32(Rd(q)));')
    edit(item_loader, 'for (nA = 0; nA < nB; nA++) fn_8011097C(j + 0xC, Rd(q));',
         'for (nA = 0; nA < nB; nA++) fn_8011097C(j + 0xC, (const char*)fe10_p32(Rd(q)));')
    edit(item_loader, 'B(j, 0x14) = fn_8010F988(W(j, 0));',
         'B(j, 0x14) = fn_8010F988((const char*)fe10_p32(W(j, 0)));')
    edit(item_loader, 'fn_80076D48(W(j, 0), j);',
         'fn_80076D48((const char*)fe10_p32(W(j, 0)), j);')

    triangle_loader = TABLES / 'fn_80108660.cpp'
    edit(triangle_loader, 'u8 fn_8010F73C(p32arg s); /* host: s is a 32-bit window offset */',
         'u8 fn_8010F73C(const char* s);')
    edit(triangle_loader, 't->a = fn_8010F73C(fn_80109A88(&s));',
         't->a = fn_8010F73C((const char*)fe10_p32(fn_80109A88(&s)));')
    edit(triangle_loader, 't->b = fn_8010F73C(fn_80109A88(&s));',
         't->b = fn_8010F73C((const char*)fe10_p32(fn_80109A88(&s)));')

    # dictionary.bin and dictionaryF.bin store big-endian counts and Wii-sized records (0x8, 0x14, 0x18, 0x10).
    dict_loader = TABLES.parent / 'rN_8025EEF0/fn_802639D0.cpp'
    edit(dict_loader, '''        c1 = (int*)(t0 + *raw);
        t1 = (Dict14*)(c1 + 1);
        lbl_804306E8.cnt1 = c1;
        lbl_804306E8.t1 = t1;
        c2 = (int*)(t1 + *c1);
        t2 = (Dict18*)(c2 + 1);
        lbl_804306E8.cnt2 = c2;
        lbl_804306E8.t2 = t2;
        c3 = (int*)(t2 + *c2);
        t3 = (Dict10*)(c3 + 1);
        lbl_804306E8.cnt3 = c3;
        lbl_804306E8.t3 = t3;
        c4 = (int*)(t3 + *c3);''', '''        c1 = (int*)((u8*)t0 + fe10_ld32(raw) * 0x8);
        t1 = (Dict14*)(c1 + 1);
        lbl_804306E8.cnt1 = c1;
        lbl_804306E8.t1 = t1;
        c2 = (int*)((u8*)t1 + fe10_ld32(c1) * 0x14);
        t2 = (Dict18*)(c2 + 1);
        lbl_804306E8.cnt2 = c2;
        lbl_804306E8.t2 = t2;
        c3 = (int*)((u8*)t2 + fe10_ld32(c2) * 0x18);
        t3 = (Dict10*)(c3 + 1);
        lbl_804306E8.cnt3 = c3;
        lbl_804306E8.t3 = t3;
        c4 = (int*)((u8*)t3 + fe10_ld32(c3) * 0x10);''')
    edit(dict_loader, '''        c1 = (int*)(t0 + *raw);
        t1 = (DictF8*)(c1 + 1);
        lbl_80430710.cnt2 = c1;
        lbl_80430710.tbl2 = t1;
        c2 = (int*)(t1 + *c1);
        t2 = (DictF8*)(c2 + 1);
        lbl_80430710.cnt3 = c2;
        lbl_80430710.tbl3 = t2;
        c3 = (int*)(t2 + *c2);''', '''        c1 = (int*)((u8*)t0 + fe10_ld32(raw) * 0x8);
        t1 = (DictF8*)(c1 + 1);
        lbl_80430710.cnt2 = c1;
        lbl_80430710.tbl2 = t1;
        c2 = (int*)((u8*)t1 + fe10_ld32(c1) * 0x8);
        t2 = (DictF8*)(c2 + 1);
        lbl_80430710.cnt3 = c2;
        lbl_80430710.tbl3 = t2;
        c3 = (int*)((u8*)t2 + fe10_ld32(c2) * 0x8);''')

    # Title screen procs access ModelProc::d at +0x30 (x64 FE10_PROC_PAYLOAD_OFFSET) and ModelData
    # fields shifted by +4 because ModelData::h is an 8-byte pointer.
    for name in ('fn_8026B96C.cpp', 'fn_8026BBE8.cpp'):
        title_file = GAME / 'rN_8025EEF0' / name
        edit(title_file,
             'struct Wf { u8 pad0[8]; s16 m8; u8 padA[6]; u8 m10; u8 pad11[7]; u32 m18; };\n'
             'struct Obj { u8 pad[0x30]; Wf* m30; };',
             'struct Wf { u8 pad0[0xC]; s16 m8; u8 padA[6]; u8 m10; u8 pad11[7]; u32 m18; };\n'
             'struct Obj { u8 pad[FE10_PROC_PAYLOAD_OFFSET]; Wf* m30; };')


def unit_event_calls(edit: Edit) -> None:
    region = GAME / 'rK_800CF8BC'
    delay_header = '#include "native_delay_proc.h"'
    dispatcher = region / 'fn_800D7D74.cpp'
    edit(dispatcher, '#include "game/rK_800CF8BC/types.h"',
         '#include "game/rK_800CF8BC/types.h"\n' + delay_header)
    edit(dispatcher, 'FE10_PROTO int fn_8011B77C(void*, p32arg);',
         'FE10_PROTO int fn_8011B77C(void*, void*);')
    edit(dispatcher, 'FE10_PROTO void fn_8011AEA0(void*, p32arg, int, int);',
         'FE10_PROTO void fn_8011AEA0(void*, void*, u8, u8);')
    edit(dispatcher, 'FE10_PROTO void fn_8011B430(void*, p32arg);',
         'FE10_PROTO void fn_8011B430(void*, void*);')
    edit(dispatcher, '''#if TARGET_PC
FE10_PROTO void* fn_801772EC(ptr32<const void>, ptr32<const void>, int, void*);
#else
void* fn_801772EC(void*, Unit*, int, void*);
#endif''', '')
    edit(dispatcher, 'void fn_800DB6E0(Unit* u) { fn_801288D4(u); }', '''void fn_800DB6E0(Unit* u) { fn_801288D4(u); }

static void delayed_update_unit(void* context, NativeDelayProc*) {
    fn_800DB6E0(static_cast<Unit*>(context));
}''')
    edit(dispatcher, 'fn_801772EC(fn_800DB6E0, u, 1, q)', 'fn_801772EC(delayed_update_unit, u, 1, q)')
    edit(dispatcher, 'void fn_800DF250(void*);', 'void fe10_native_follow_camera(void*);')
    edit(dispatcher, 'o->d->o9C = fn_800DF250;', 'fe10_native_follow_camera(o);')

    scheduler = GAME / 'rR_80175E5C/fn_80175E7C.cpp'
    edit(scheduler, '#include "native_text_draw_proc.h"', '#include "native_text_draw_proc.h"\n' + delay_header)
    edit(scheduler, '''void
#if TARGET_PC
*
#endif
fn_801772EC(int a, int b, int c, void* parent) {
    u8* p = (u8*)fn_80081194(lbl_80387A10, parent);
    F(p, int, 0x30) = a;
    F(p, int, 0x34) = b;
    F(p, int, 0x38) = c;
#if TARGET_PC
    return p;
#endif
}''', '''NativeDelayProc* fn_801772EC(Fe10DelayCallback callback, void* context, int count, void* parent) {
    NativeDelayProc* proc = static_cast<NativeDelayProc*>(fn_80081194(lbl_80387A10, parent));
    if (proc) {
        proc->callback = callback;
        proc->context = context;
        proc->remaining = count;
    }
    return proc;
}''')
    edit(scheduler, '''void fn_801772BC(u8* p) {
    int v = F(p, int, 0x38)--;
    if (v - 1 > 0) return;
    fn_80083DC4(p, 0x63);
}''', '''void fn_801772BC(NativeDelayProc* proc) {
    if (proc->remaining-- > 1) return;
    fn_80083DC4(proc, 0x63);
}''')
    runner = GAME / 'rR_80175E5C/fn_80177270.cpp'
    edit(runner, '#include "native_text_draw_proc.h"', '#include "native_text_draw_proc.h"\n' + delay_header)
    edit(runner, '''void fn_801772D8(u8* o) {
    (*F(o, Fn2, 0x30))(F(o, void*, 0x34), o);
}''', '''void fn_801772D8(NativeDelayProc* proc) {
    if (proc->callback) proc->callback(proc->context, proc);
}''')

    model = region / 'fn_800E1E00.cpp'
    edit(model, 's16 fe10_native_model_priority(ModelProc* proc) {', '''const u8* fn_8000F470(void);

static void follow_camera_xy(ModelProc* model) {
    const u8* camera = fn_8000F470();
    if (camera) {
        // GCamera's position precedes its first pointer, at +0xD4 on both targets.
        f32 xy[2];
        __builtin_memcpy(xy, camera + 0xD4, sizeof(xy));
        model->d->pos.x = xy[0];
        model->d->pos.y = xy[1];
    }
}

void fe10_native_follow_camera(void* proc) {
    static_cast<ModelProc*>(proc)->d->cb9C = follow_camera_xy;
}

s16 fe10_native_model_priority(ModelProc* proc) {''')
