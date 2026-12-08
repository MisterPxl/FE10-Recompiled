"""Bind selected model, gauge and mesh callbacks to the native Proc ABI."""

from native_call_overlay import Edit, GAME, automatic


PRELUDE = '#include "game/auto/m2c_prelude.h"'
LOOKUP = '#include "unit_animation_lookup.h"'
MODEL = '#include "native_script_model_callbacks.h"'
MODEL_PARAMS = '#include "native_model_parameters.h"'
GAUGE = '#include "native_gauge_fade_proc.h"'
MESH_FADE = '#include "native_mesh_fade_proc.h"'
MAP_MESH = '#include "map_mesh.h"'
EVENT = GAME / 'rE_800E5DE4'
EFFECTS = GAME / 'rF_8017F400'
MODEL_IMPL = GAME / 'rK_800CF8BC/fn_800E1E00.cpp'


def script_tail_types_edits(edit: Edit) -> None:
    model_lookup(edit)
    gauge_lookup(edit)
    gauge_payload(edit)
    mesh_lookup(edit)
    model_callback_writers(edit)
    marked_model_lookup(edit)


def lookup_declaration(edit: Edit, source, additional='') -> None:
    edit(source, PRELUDE, PRELUDE + '\n' + LOOKUP + additional)
    edit(source, 'FE10_PROTO void * fn_800893E4(void *, void *(*)(void *, void *), void *);\n', '')


def model_lookup(edit: Edit) -> None:
    for symbol, callback, size in (('800E44CC', '800E44B4', '18'), ('800E4548', '800E450C', '3c')):
        caller = automatic(symbol)
        lookup_declaration(edit, caller)
        edit(caller, f'extern u8 fn_{callback}[0x{size}];', f'Proc* fn_{callback}(Proc*, void*);')

    candidate = automatic('800E44B4')
    edit(candidate, PRELUDE, PRELUDE + '\n' + LOOKUP + '\n' + MODEL)
    edit(candidate, 's8 *fn_800E44B4(s8 *arg0) {\n'
         '    if (M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), s32 *, 0x18) & 0x08000000) {\n'
         '        return NULL;\n'
         '    }\n'
         '    return arg0;\n'
         '}', '''Proc* fn_800E44B4(Proc* model, void* context) {
    (void)context;
    return (fe10_native_model_flags((ModelProc*)model) & 0x08000000) ? NULL : model;
}''')
    destroy = automatic('800E450C')
    edit(destroy, '''void fn_80081A90(void*);
s32 fn_800E450C(u8 *arg0) {
    if (*(s32*)(*(u8**)(arg0 + 0x30) + 0x18) & 0x08000000) {
        return 0;
    }
    fn_80081A90(arg0);
    return 0;
}''', LOOKUP + '''

Proc* fn_800E44B4(Proc*, void*);
void fn_80081A90(Proc*);

Proc* fn_800E450C(Proc* model, void* context) {
    if (fn_800E44B4(model, context)) {
        fn_80081A90(model);
    }
    return NULL;
}''')


def mesh_lookup(edit: Edit) -> None:
    for symbol, endpoint, direction in (('801CB2CC', '0', '0'), ('801CB3B4', '0xFF', '0xFF')):
        source = automatic(symbol)
        lookup_declaration(edit, source, '\n' + MAP_MESH + '\n' + MESH_FADE)
        edit(source, 'FE10_PROTO void fn_80008F20(void *, unsigned char);',
             'FE10_PROTO void fn_80008F20(GActor *, unsigned char);')
        edit(source, 'FE10_PROTO void * fn_800811E4(void *, void *);',
             'FE10_PROTO Proc *fn_800811E4(void *, Proc *);')
        edit(source, '''M2C_UNK fn_80081A90(void *);
#if TARGET_PC
#else
s8 * fn_800893E4();
#endif
extern u8 fn_801CA674[0x14];''', '''void fn_80081A90(Proc*);
Proc* fn_801CA674(Proc*, void*);''')
        edit(source, '''#if TARGET_PC
s8 *arg0, void *arg1, s32 arg2
#else
s8 *arg0, s32 arg1, s32 arg2
#endif''', 'Mesh* mesh, void* parent, int duration')
        edit(source, '    s8 *var_r3;','    MeshFadeProc* fade;')
        edit(source, 'arg2 == 0', 'duration == 0')
        edit(source, 'var_r3 = fn_800893E4(lbl_8038AD88, fn_801CA674, arg0);',
             'fade = (MeshFadeProc*)fn_800893E4(lbl_8038AD88, fn_801CA674, mesh);')
        edit(source, 'var_r3 != NULL', 'fade != NULL')
        edit(source, 'fn_80081A90(var_r3);', 'fn_80081A90((Proc*)fade);')
        edit(source, f'fn_80008F20(arg0 + 0x14, {endpoint});', f'fn_80008F20(&mesh->actor, {endpoint});')
        edit(source, f'(s32) M2C_FIELD(arg0, u8 *, 0x1F) != {endpoint}', f'mesh->actor.color.a != {endpoint}')
        test = '(s32)' if direction == '0' else '(u8)'
        edit(source, f'{test} M2C_FIELD(var_r3, u8 *, 0x3D) == {direction}', f'fade->to == {direction}')
        edit(source, 'var_r3 = fn_800811E4(lbl_8038AD88, arg1);',
             'fade = (MeshFadeProc*)fn_800811E4(lbl_8038AD88, (Proc*)parent);\n        if (!fade) return;')
        edit(source, 'M2C_FIELD(var_r3, u8 *, 0x3C) = (u8) M2C_FIELD(arg0, u8 *, 0x1F);',
             'fade->from = mesh->actor.color.a;')
        alpha_type = 's8' if direction == '0' else 'u8'
        edit(source, f'M2C_FIELD(var_r3, {alpha_type} *, 0x3D) = {direction};', f'fade->to = {direction};')
        edit(source, 'M2C_FIELD(var_r3, s32 *, 0x34) = 0;', 'fade->elapsed = 0;')
        edit(source, 'M2C_FIELD(var_r3, s32 *, 0x38) = arg2;', 'fade->duration = duration;')
        edit(source, 'fe10_native_ptr32_store(var_r3 + 0x30, arg0);', 'fe10_native_ptr32_store(&fade->mesh_slot, mesh);')

    candidate = automatic('801CA674')
    edit(candidate, PRELUDE, PRELUDE + '\n' + LOOKUP)
    edit(candidate, '''s8 *fn_801CA674(
#if TARGET_PC
s8 *arg0, void *arg1
#else
s8 *arg0, u32 arg1
#endif
) {
#if TARGET_PC
    if (fe10_native_ptr32_load(arg0 + 0x30) != arg1) {
        return NULL;
    }
#else
    if ((u32) M2C_FIELD(arg0, u32 *, 0x30) != arg1) {
        return NULL;
    }
#endif
    return arg0;
}''', '''Proc* fn_801CA674(Proc* candidate, void* mesh) {
    const u8* payload = (const u8*)candidate + FE10_PROC_PAYLOAD_OFFSET;
    return fe10_native_ptr32_load(payload) == mesh ? candidate : NULL;
}''')

    for symbol, structures in (('801CA4FC', ('PX', 'PY', 'PZ')), ('801CA688', ('PX',)),
                               ('801CAE88', ('PZ', 'PQ')), ('801CB1A0', ('PZ', 'PQ'))):
        source = EFFECTS / f'fn_{symbol}.cpp'
        header = '#include "game/rF_8017F400/types.h"'
        edit(source, header, header + '\n' + LOOKUP)
        edit(source, 'extern void* fn_800893E4(void*, void*, void*);\n', '')
        edit(source, 'extern void fn_801CA674(void* p, void* arg);', 'extern Proc* fn_801CA674(Proc*, void*);')
        if symbol != '801CA688':
            edit(source, '(void*)fn_801CA674,', 'fn_801CA674,')
        for struct in structures:
            sep = '\n    ' if struct in ('PX', 'PY') else ' '
            edit(source, f'typedef struct {struct} {{{sep}u8 pad[0x30];',
                 f'typedef struct {struct} {{{sep}u8 pad[FE10_PROC_PAYLOAD_OFFSET];')

    tick = EFFECTS / 'fn_801CB1A0.cpp'
    edit(tick, LOOKUP, LOOKUP + '\n' + MAP_MESH + '\n' + MESH_FADE)
    edit(tick, 'typedef struct PZ2 { u8 pad[0x30]; ptr32<MObj> m; int x34; int x38; u8 x3C, x3D; u8 pad3E[2]; } PZ2;\n', '')
    edit(tick, '''void fn_801CB1A0(PZ2* p) {
    int v;
    p->x34++;
    if (p->x3C > p->x3D) {
        v = fn_8001EBC8(p->x3C, p->x3D, p->x38, p->x34, 2);
    } else {
        v = fn_8001ECE4(p->x3C, p->x3D, p->x38, p->x34, 2);
    }
    fn_80008F20(p->m->x14, (u8)v);
    if (p->x38 == p->x34) fn_80083B78(p);
}''', '''void fn_801CB1A0(MeshFadeProc* fade) {
    Mesh* mesh = static_cast<Mesh*>(fe10_native_ptr32_load(&fade->mesh_slot));
    ++fade->elapsed;
    const int alpha = fade->from > fade->to
        ? fn_8001EBC8(fade->from, fade->to, fade->duration, fade->elapsed, 2)
        : fn_8001ECE4(fade->from, fade->to, fade->duration, fade->elapsed, 2);
    fn_80008F20(&mesh->actor, static_cast<u8>(alpha));
    if (fade->duration == fade->elapsed) fn_80083B78(fade);
}''')

    finish = automatic('801CB190')
    edit(finish, '''#if TARGET_PC
FE10_PROTO void fn_80008F20(void *, unsigned char, ...);
#else
M2C_UNK fn_80008F20();
#endif

void fn_801CB190(s8 *arg0) {
    s8 *temp_r5;

    temp_r5 = fe10_native_ptr32_load(arg0 + 0x30);
    fn_80008F20(temp_r5 + 0x14, M2C_FIELD(arg0, u8 *, 0x3D), temp_r5);
}''', MAP_MESH + '\n' + MESH_FADE + '''

void fn_80008F20(GActor*, unsigned char);

void fn_801CB190(MeshFadeProc* fade) {
    Mesh* mesh = fe10_native_ptr32_load(&fade->mesh_slot);
    fn_80008F20(&mesh->actor, fade->to);
}''')

    for symbol in ('801CB4A0', '801CB6A4'):
        source = automatic(symbol)
        edit(source, PRELUDE, PRELUDE + '\n' + MAP_MESH + '\n#include "proc_layout.h"')
        edit(source, 's8 *arg0) {', 's8 *proc) {\n    s8* payload = proc + FE10_PROC_PAYLOAD_OFFSET;')
        edit(source, 'M2C_FIELD(arg0, s32 *, 0x34)', 'M2C_FIELD(payload, s32 *, 4)')
        edit(source, 'fe10_native_ptr32_load(arg0 + 0x30)', 'fe10_native_ptr32_load(payload)')
    edit(automatic('801CB4A0'), 'M2C_FIELD(arg0, s32 *, 0x3C) = (s32) M2C_FIELD((s8 *)fe10_native_ptr32_load(payload), u8 *, 0xCD);',
         'Mesh* mesh = fe10_native_ptr32_load(payload);\n    M2C_FIELD(payload, s32 *, 12) = mesh->xCD;')
    start = automatic('801CB6A4')
    edit(start, 's8 *temp_r5;', 'Mesh *mesh;')
    edit(start, 'temp_r5 = (s8 *)fe10_native_ptr32_load(payload);', 'mesh = fe10_native_ptr32_load(payload);')
    for index, channel in enumerate('rgba'):
        edit(start, f'M2C_FIELD(arg0, u8 *, 0x{0x3c + index:X}) = (u8) M2C_FIELD(temp_r5, u8 *, 0x{0x1c + index:X});',
             f'M2C_FIELD(payload, u8 *, {12 + index}) = mesh->actor.color.{channel};')
def gauge_lookup(edit: Edit) -> None:
    owner = EVENT / 'evproc.h'
    edit(owner, '''typedef struct GaugeProc {
    u8 pad0[0x30];
    Handle* h;  /* 0x30 */
    u8 pad34[0x10];
    f32 value;  /* 0x44 */
} GaugeProc;''', GAUGE)
    edit(owner, 'int fn_800EFE88(GaugeProc* g, Handle* key);',
         'struct Proc;\nstruct Proc* fn_800EFE88(struct Proc*, void*);')

    updater = EVENT / 'fn_800EF6F0.c'
    edit(updater, '    g->h->unk6 = g->value;\n    fn_800D5AF0(g->h);',
         '    g->handle->unk6 = g->to;\n    fn_800D5AF0(g->handle);')
    edit(updater, '''int fn_800EFE88(GaugeProc* g, Handle* key) {
    if (g->h == key) {
        fn_80081A90(g);
    }
    return 0;
}''', '''struct Proc* fn_800EFE88(struct Proc* candidate, void* key) {
    GaugeProc* gauge = (GaugeProc*)candidate;
    if (gauge->handle == key) {
        fn_80081A90(gauge);
    }
    return NULL;
}''')


def model_callback_writers(edit: Edit) -> None:
    edit(MODEL_IMPL, '#include "proc_layout.h"', '#include "proc_layout.h"\n' + MODEL)
    edit(MODEL_IMPL, 'int fn_800E4674(ModelProc* p) {', '''void* fe10_native_model_parent(ModelProc* model) {
    return model->parent;
}

void fe10_native_model_set_frame_callback(ModelProc* model, void (*callback)(ModelProc*)) {
    model->d->cb9C = callback;
}

void fe10_native_model_set_position(ModelProc* model, float x, float y, float z) {
    model->d->pos.x = x;
    model->d->pos.y = y;
    model->d->pos.z = z;
}

void fe10_native_model_set_frame_duration(ModelProc* model, int frames) {
    model->d->x12 = frames < 0 ? 0x3C : frames;
    model->d->x11 = 0;
    model->d->x13 = 1;
}

int fn_800E4674(ModelProc* p) {''')

    position = automatic('800E48AC')
    edit(position, PRELUDE + '''
void fn_800E48AC(s8 *arg0, f32 farg0, f32 farg1, f32 farg2) {
    M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), f32 *, 0x1C) = farg0;
    M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), f32 *, 0x20) = farg1;
    M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), f32 *, 0x24) = farg2;
}''', MODEL + '''

void fn_800E48AC(ModelProc* model, float x, float y, float z) {
    fe10_native_model_set_position(model, x, y, z);
}''')
    timer = automatic('800E4AF0')
    edit(timer, '''void fn_800E4AF0(u8 *arg0, int arg1) {
    if (arg1 < 0) {
        arg1 = 0x3C;
    }
    (*(u8 **)(arg0 + 0x30))[0x12] = arg1;
    (*(u8 **)(arg0 + 0x30))[0x11] = 0;
    (*(u8 **)(arg0 + 0x30))[0x13] = 1;
}''', MODEL + '''

void fn_800E4AF0(ModelProc* model, int frames) {
    fe10_native_model_set_frame_duration(model, frames);
}''')

    map_model = automatic('801CDA08')
    edit(map_model, '''#if TARGET_PC
FE10_PROTO void * fn_800E3810(char *, void *, ...);
FE10_PROTO void fn_800E4904(char *, int, void *);
FE10_PROTO void fn_800E4AF0(unsigned char *, int, ...);
#else
s8 * fn_800E3810();
M2C_UNK fn_800E4904();
M2C_UNK fn_800E4AF0();
#endif
extern u8 fn_801CD994[0x74];
extern u8 lbl_8036EA00[0x40];

void fn_801CDA08(void *arg0) {
    s8 *temp_r3;
    s8 *temp_r5;
    s8 *temp_r6;

    temp_r3 = fn_800E3810(lbl_8036EA00 + 7, arg0, lbl_8036EA00);
    if (temp_r3 != NULL) {
        fn_800E4904(temp_r3, 0, arg0);
        M2C_FIELD(M2C_FIELD(temp_r3, s8 **, 0x30), M2C_UNK **, 0x9C) = fn_801CD994;
        temp_r6 = M2C_FIELD(temp_r3, s8 **, 0x30);
        M2C_FIELD(temp_r6, s32 *, 0x18) = (s32) (M2C_FIELD(temp_r6, s32 *, 0x18) | 4);
        temp_r5 = M2C_FIELD(temp_r3, s8 **, 0x30);
        M2C_FIELD(temp_r5, s16 *, 4) = 3;
        fn_800E4AF0(temp_r3, -1, temp_r5, temp_r6);
    }
}''', MODEL + '\n' + MODEL_PARAMS + '''

ModelProc* fn_800E3810(const char*, void*);
extern const char lbl_8036EA00[];

void fn_801CDA08(void* parent) {
    ModelProc* model = fn_800E3810(lbl_8036EA00 + 7, parent);
    if (!model) return;
    fe10_native_model_set_pointer(model, 0, parent);
    fe10_native_model_set_frame_callback(model, fn_801CD994);
    fe10_native_model_add_flags(model, 4);
    fe10_native_model_set_mark(model, 3);
    fe10_native_model_set_frame_duration(model, -1);
}''')

    map_callback = EFFECTS / 'fn_801CAE88.cpp'
    edit(map_callback, MODEL_PARAMS, MODEL_PARAMS + '\n' + MODEL)
    edit(map_callback, 'void fn_801CD994(PV* p) {', 'void fn_801CD994(ModelProc* p) {')

    unit_model_callbacks(edit)


def gauge_payload(edit: Edit) -> None:
    frame = EVENT / 'fn_800ECCCC.c'
    edit(frame, '''typedef struct Fade {
    u8 pad[0x30];
    Handle* h;    /* 0x30 */
    s32 t;        /* 0x34 */
    s32 n;        /* 0x38 */
    u8 pad3C[4];
    f32 from;     /* 0x40 */
    f32 to;       /* 0x44 */
} Fade;''', GAUGE)
    edit(frame, '''void fn_800EFDB0(Fade* p) {
    p->t++;
    p->h->unk6 = fn_8001EF30(p->from, p->to, (f32)p->n, (f32)p->t);
    fn_800D5AF0(p->h);
    if (p->to > p->from && (p->t & 1)) {''', '''void fn_800EFDB0(GaugeProc* p) {
    ++p->elapsed;
    p->handle->unk6 = fn_8001EF30(p->from, p->to, (f32)p->duration, (f32)p->elapsed);
    fn_800D5AF0(p->handle);
    if (p->to > p->from && (p->elapsed & 1)) {''')
    edit(frame, '    if (p->t >= p->n) {\n        fn_80083B78(p);\n    }',
         '    if (p->elapsed >= p->duration) {\n        fn_80083B78(p);\n    }')

    init = automatic('800EFEB8')
    edit(init, PRELUDE + '\n#pragma use_lmw_stmw on', LOOKUP + '\n' + GAUGE
         + '\n#include "game/rE_800E5DE4/types.h"\n#pragma use_lmw_stmw on')
    edit(init, '''#if TARGET_PC
FE10_PROTO void * fn_80081050(void *, void *);
FE10_PROTO void fn_80083DC4(void *, int);
FE10_PROTO void * fn_800893E4(void *, void *(*)(void *, void *), void *);
#else
s8 * fn_80081050();
M2C_UNK fn_80083DC4();
M2C_UNK fn_800893E4();
#endif
extern u8 fn_800EFE88[0x30];''', '''Proc* fn_80081050(void*, Proc*);
void fn_80083DC4(Proc*, int);
Proc* fn_800EFE88(Proc*, void*);''')
    edit(init, '''void fn_800EFEB8(
#if TARGET_PC
s8 *arg0, s32 arg1, void *arg2
#else
s8 *arg0, s32 arg1, s32 arg2
#endif
) {
    s32 temp_r3_2;
    s32 temp_r4;
    s8 *temp_r3;

    if (arg0 != NULL) {
        fn_800893E4(lbl_80384F18, fn_800EFE88, arg0);
        temp_r3 = fn_80081050(lbl_80384F18, arg2);
        M2C_FIELD(temp_r3, s8 **, 0x30) = arg0;
        M2C_FIELD(temp_r3, f32 *, 0x40) = (f32) M2C_FIELD(arg0, s16 *, 6);
        M2C_FIELD(temp_r3, f32 *, 0x44) = (f32) (arg1 + M2C_FIELD(M2C_FIELD(temp_r3, s8 **, 0x30), s16 *, 6));
        M2C_FIELD(temp_r3, s32 *, 0x34) = 0;
        M2C_FIELD(temp_r3, s32 *, 0x38) = arg1;
        if (arg1 > 0) {
            M2C_FIELD(temp_r3, s32 *, 0x38) = (s32) (M2C_FIELD(temp_r3, s32 *, 0x38) * 4);
        }
        temp_r4 = M2C_FIELD(temp_r3, s32 *, 0x38);
        if (temp_r4 > 0x32) {
            M2C_FIELD(temp_r3, s32 *, 0x38) = temp_r4 / 2;
        }
        if ((s32) M2C_FIELD(temp_r3, s32 *, 0x38) == 0) {
            fn_80083DC4(temp_r3, 0x63);
        }
        temp_r3_2 = M2C_FIELD(temp_r3, s32 *, 0x38);
        if (temp_r3_2 < 0) {
            M2C_FIELD(temp_r3, s32 *, 0x38) = (s32) (temp_r3_2 - (temp_r3_2 * 2));
        }
    }
}''', '''void fn_800EFEB8(Handle* handle, int delta, void* parent) {
    if (!handle) return;
    fn_800893E4(lbl_80384F18, fn_800EFE88, handle);
    Proc* proc = fn_80081050(lbl_80384F18, (Proc*)parent);
    if (!proc) return;
    GaugeProc* gauge = (GaugeProc*)proc;
    gauge->handle = handle;
    gauge->from = handle->unk6;
    gauge->to = (float)handle->unk6 + delta;
    gauge->elapsed = 0;
    int duration = delta > 0 ? delta * 4 : delta;
    if (duration > 0x32) duration /= 2;
    gauge->duration = duration < 0 ? -duration : duration;
    if (duration == 0) fn_80083DC4(proc, 0x63);
}''')


def unit_model_callbacks(edit: Edit) -> None:
    unit_types = GAME / 'rH_80112B48/fn_8011B32C.cpp'
    skill = '#include "native_skill_lookup.h"'
    edit(unit_types, skill, skill + '\n' + MODEL)
    edit(unit_types, 'int fn_8011B8A4(Slot* s) {', '''int fe10_native_rewarp_variant(void* unit, void* skill) {
    Unit* target = static_cast<Unit*>(unit);
    if (!fe10_native_unit_has_skill(target, skill)) return FE10_REWARP_NO_SKILL;
    const signed char variant = static_cast<signed char>(target->u118);
    if (variant != -1) return variant;
    const unsigned char* person = reinterpret_cast<const unsigned char*>(target->person);
    return person ? static_cast<signed char>(person[0xe1]) : -1;
}

int fn_8011B8A4(Slot* s) {''')

    animations = '#include "unit_animation_proc.h"'
    writer = automatic('801019D8')
    edit(writer, PRELUDE + '''
#pragma use_lmw_stmw on
#if TARGET_PC
FE10_PROTO void * fn_800E3A10(char *, void *);
#else
s8 * fn_800E3A10();
#endif
#if TARGET_PC
FE10_PROTO void fn_800E48AC(void *, float, float, float);
#else
M2C_UNK fn_800E48AC();
#endif
#if TARGET_PC
FE10_PROTO int fn_8011B77C(void *, void *);
FE10_PROTO void fn_8017DB90(int, int, char, int, void *);
#else
s32 fn_8011B77C();
M2C_UNK fn_8017DB90();
#endif
extern u8 fn_801018F8[0xe0];
extern u8 lbl_80367D50[0x140];
#if TARGET_PC
FE10_PROTO extern void *lbl_804CA524;
#else
extern s32 lbl_804CA524;
#endif''', animations + '\n' + MODEL + '''

ModelProc* fn_800E3A10(const char*, void*);
void fn_8017DB90(int, int, signed char, int, void*);
extern const char lbl_80367D50[0x140];
extern void* lbl_804CA524;''')
    edit(writer, '''void fn_801019D8(s8 *arg0) {
    f32 temp_f31;
    f32 temp_f30;
    f32 temp_f29;
    u8 var_r3;
    s8 *temp_r31;
    s8 *temp_r3;
    s8 *var_r3_2;

    temp_r31 = M2C_FIELD(arg0, s8 **, 0x30);
    temp_f31 = M2C_FIELD(temp_r31, f32 *, 4);
    temp_f30 = M2C_FIELD(temp_r31, f32 *, 8);
    temp_f29 = M2C_FIELD(temp_r31, f32 *, 0xC);
    if (fn_8011B77C(temp_r31 + 0x12C, lbl_804CA524) != 0) {
        var_r3 = M2C_FIELD(temp_r31, u8 *, 0x118);
        if ((s8) var_r3 == -1) {
            var_r3 = M2C_FIELD(M2C_FIELD(temp_r31, s8 **, 0xEC), u8 *, 0xE1);
        }
        switch ((s8) var_r3) {                      /* irregular */''', '''void fn_801019D8(UProc* proc) {
    MapUnit* unit = proc->unit;
    float x = unit->x, y = unit->y, z = unit->z;
    const char* name;
    switch (fe10_native_rewarp_variant(unit, lbl_804CA524)) {''')
    edit(writer, '''        default:
            var_r3_2 = lbl_80367D50 + 0x8F;
            break;
        }
    } else {
        var_r3_2 = lbl_80367D50 + 0xA1;
    }
    temp_r3 = fn_800E3A10(var_r3_2, arg0);
    if (temp_r3 != NULL) {
#if TARGET_PC
        fn_800E48AC(temp_r3, temp_f31, temp_f30, temp_f29);
#else
        fn_800E48AC(temp_f31, temp_f30, temp_f29);
#endif
        M2C_FIELD(M2C_FIELD(temp_r3, s8 **, 0x30), M2C_UNK **, 0x9C) = fn_801018F8;
        if (M2C_FIELD(arg0, u16 *, 0x34) & 0x10) {
            fn_8017DB90((s32) temp_f31, (s32) temp_f30, 0, 0, temp_r3);
        }
    }
}''', '''    default:
        name = lbl_80367D50 + 0x8F;
        break;
    }
    ModelProc* model = fn_800E3A10(name, proc);
    if (!model) return;
    fe10_native_model_set_position(model, x, y, z);
    fe10_native_model_set_frame_callback(model, fn_801018F8);
    if (proc->s34.h & 0x10) fn_8017DB90((int)x, (int)y, 0, 0, model);
}''')
    edit(writer, '''        case 1:
            var_r3_2 = lbl_80367D50 + 0x53;
            break;
        case 2:
            var_r3_2 = lbl_80367D50 + 0x67;
            break;
        case 3:
            var_r3_2 = lbl_80367D50 + 0x7B;
            break;''', '''    case FE10_REWARP_NO_SKILL:
        name = lbl_80367D50 + 0xA1;
        break;
    case 1:
        name = lbl_80367D50 + 0x53;
        break;
    case 2:
        name = lbl_80367D50 + 0x67;
        break;
    case 3:
        name = lbl_80367D50 + 0x7B;
        break;''')

    callback = EVENT / 'fn_80100760.cpp'
    edit(callback, animations, animations + '\n' + MODEL)
    edit(callback, '''typedef struct Task { u8 pad[0x18]; UProc* owner; u8 pad1c[0x14]; MapUnit** ctl; } Task;

void fn_801018F8(Task* t) {
    UProc* o = t->owner;
    if (fn_80008C98(*t->ctl, 0)) {
        Fade(o->unit, 3, 0x10, 0);
    }
}
void fn_80101B80(Task* t) {
    UProc* o = t->owner;
    if (fn_80008C98(*t->ctl, 0)) {
        Fade(o->unit, 0, 0x10, 0);
    }
}''', '''void fn_801018F8(ModelProc* model) {
    UProc* owner = static_cast<UProc*>(fe10_native_model_parent(model));
    if (fn_80008C98(fe10_native_model_host(model), 0)) {
        Fade(owner->unit, 3, 0x10, 0);
    }
}
void fn_80101B80(ModelProc* model) {
    UProc* owner = static_cast<UProc*>(fe10_native_model_parent(model));
    if (fn_80008C98(fe10_native_model_host(model), 0)) {
        Fade(owner->unit, 0, 0x10, 0);
    }
}''')

    companion = EVENT / 'fn_801006F0.c'
    edit(companion, animations, animations + '\n' + MODEL)
    edit(companion, 'FE10_PROTO void fn_80101B80(void *);\n', '')
    edit(companion, 'typedef struct EvC { u8 pad[0x30]; struct { u8 pad[0x9C]; void* cb; }* ctl; } EvC;\n', '')
    edit(companion, '    EvC* c;','    ModelProc* c;')
    edit(companion, '    if (fn_8011B77C((u8*)u + 0x12C, lbl_804CA524)) {\n'
         '        u8 k = *((u8*)u + 0x118);\n'
         '        if ((s8)k == -1) k = *(*(u8**)((u8*)u + 0xEC) + 0xE1);\n'
         '        switch ((s8)k) {',
         '    int variant = fe10_native_rewarp_variant(u, lbl_804CA524);\n'
         '    if (variant != FE10_REWARP_NO_SKILL) {\n'
         '        switch (variant) {')
    edit(companion, '        c->ctl->cb = fn_80101B80;', '        fe10_native_model_set_frame_callback(c, fn_80101B80);')


def marked_model_lookup(edit: Edit) -> None:
    caller = automatic('800E45B0')
    edit(caller, '''#if TARGET_PC
FE10_PROTO void * fn_800893E4(void*, void*, void*); extern u8 fn_800E4594[0x1c]; extern u8 lbl_80384278[0x50];
#else
s32 fn_800893E4(void*, void*, void*); extern u8 fn_800E4594[0x1c]; extern u8 lbl_80384278[0x50];
#endif
s32
#if TARGET_PC
*
#endif
fn_800E45B0(s32 a){ u16 sp8 = a; if ((u16)a == 0) return 0; return fn_800893E4(lbl_80384278, fn_800E4594, &sp8); }''',
         LOOKUP + '\n' + MODEL + '''

Proc* fn_800E4594(Proc*, void*);
extern u8 lbl_80384278[0x50];

ModelProc* fn_800E45B0(int mark) {
    u16 wanted = mark;
    return wanted ? (ModelProc*)fn_800893E4(lbl_80384278, fn_800E4594, &wanted) : NULL;
}''')
    lookup = automatic('800E4594')
    edit(lookup, '''s8 *fn_800E4594(s8 *arg0, u16 *arg1) {
    if ((u16) *arg1 != (u16) M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x30), u16 *, 4)) {
        return NULL;
    }
    return arg0;
}''', LOOKUP + '\n' + MODEL_PARAMS + '''

Proc* fn_800E4594(Proc* model, void* context) {
    return fe10_native_model_mark(model) == *(const u16*)context ? model : NULL;
}''')
    edit(MODEL_IMPL, 'void fe10_native_model_set_frame_duration(ModelProc* model, int frames) {', '''void fe10_native_model_set_visibility(ModelProc* model, int visible) {
    ModelData* data = model->d;
    if (visible) {
        data->flags |= 4;
        if (data->h) data->h->f0 |= 0x18;
    } else {
        data->flags &= ~4u;
        if (data->h) data->h->f0 &= ~0x18u;
    }
}

void fe10_native_model_set_frame_duration(ModelProc* model, int frames) {''')
    visibility = automatic('800DF368')
    edit(visibility, '''#if TARGET_PC
FE10_PROTO int * fn_800E45B0(int);
#else
s8 * fn_800E45B0();
#endif

s32 fn_800DF368(s32 arg0, s32 arg1) {
    s32 *temp_r3;
    s8 *temp_r4;
    s8 *temp_r4_2;
    s8 *var_r3;

    if (arg0 == 0) {
        var_r3 = NULL;
    } else if ((u32) arg0 >= 0x10000U) {
        var_r3 = NULL;
    } else {
        var_r3 = fn_800E45B0((u16) arg0);
    }
    if (var_r3 == NULL) {
        return 0;
    }
    temp_r4 = M2C_FIELD(var_r3, s8 **, 0x30);
    temp_r3 = M2C_FIELD(temp_r4, s32 **, 0);
    temp_r4_2 = temp_r4 + 0x18;
    if (arg1 != 0) {
        if (temp_r4_2 != NULL) {
            M2C_FIELD(temp_r4, s32 *, 0x18) = (s32) (M2C_FIELD(temp_r4, s32 *, 0x18) | 4);
        }
        if (temp_r3 != NULL) {
            *temp_r3 |= 0x18;
        }
    } else {
        if (temp_r4_2 != NULL) {
            M2C_FIELD(temp_r4, s32 *, 0x18) = (s32) (M2C_FIELD(temp_r4, s32 *, 0x18) & 0xFFFFFFFB);
        }
        if (temp_r3 != NULL) {
            *temp_r3 &= 0xFFFFFFE7;
        }
    }
    return 1;
}''', MODEL + '''

ModelProc* fn_800E45B0(int);

int fn_800DF368(int mark, int visible) {
    if ((unsigned int)mark - 1 >= 0xFFFF) return 0;
    ModelProc* model = fn_800E45B0(mark);
    if (!model) return 0;
    fe10_native_model_set_visibility(model, visible);
    return 1;
}''')
