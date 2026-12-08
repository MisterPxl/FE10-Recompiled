"""Use a typed registration path for camera draw callbacks."""

from native_call_overlay import Edit, GAME, automatic


HEADER = '#include "camera_draw_queue.h"'
MAP = GAME / 'rL_80133EB4'
BATTLE = GAME / 'rG_800A3D88/fn_800A91C4.cpp'
RING_SOURCE = GAME / 'rK_800CF8BC/fn_800D5B4C.cpp'
RING_FALLBACK = 'fn_800D6D10'


def camera_draw_edits(edit: Edit) -> None:
    owner = GAME / 'rA_800068A0/fn_8000F48C.cpp'
    edit(owner, '#include "game/rA_800068A0/types.h"', '#include "game/rA_800068A0/types.h"\n' + HEADER)
    edit(owner, '    void* func;         /* 0x8 */', '    Fe10CameraDrawCallback func;')
    edit(owner, '''void fn_800106AC(int layer, void* func, void* arg) {
    GDisp* d = GCamera_DispAlloc(layer);
    if (!d) return;
    d->next = NULL;
    d->prio = 0x80;
    d->func = func;
    d->arg = arg;
}''', '''void fn_800106AC(int layer, void* func, void* arg) {
    fe10_native_camera_add_draw(layer, 0x80, reinterpret_cast<Fe10CameraDrawCallback>(func), arg);
}''')
    edit(owner, '''void fn_80010788(int layer, u8 prio, void* func, void* arg) {
    GDisp* d = GCamera_DispAlloc(layer);
    if (!d) return;
    d->next = NULL;
    d->prio = prio;
    d->func = func;
    d->arg = arg;
}''', '''void fe10_native_camera_add_draw(int layer, u8 priority, Fe10CameraDrawCallback callback, void* argument) {
    GDisp* draw = GCamera_DispAlloc(layer);
    if (!draw) return;
    draw->prio = priority;
    draw->func = callback;
    draw->arg = argument;
}

void fn_80010788(int layer, u8 priority, void* func, void* argument) {
    fe10_native_camera_add_draw(layer, priority, reinterpret_cast<Fe10CameraDrawCallback>(func), argument);
}''')
    edit(owner, 'typedef void (*GDispFunc)(void* arg);', 'typedef Fe10CameraDrawCallback GDispFunc;')
    edit(owner, '((GDispFunc)d->func)(d->arg);', 'd->func(d->arg);')

    edit(BATTLE, 'void fn_80010788(int, int, void*, void*);', HEADER)
    edit(BATTLE, 'void* fn_8028C1A0(f32);', 'u32 fn_8028C1A0(f32);')
    edit(BATTLE, 'void fn_800A91C4(GS* g) {', '''static void draw_battle_alpha(void* argument) {
    fn_800AA360(static_cast<u8>(reinterpret_cast<__UINTPTR_TYPE__>(argument)));
}

void fn_800A91C4(GS* g) {''')
    edit(BATTLE, '    void* p;\n', '')
    edit(BATTLE, '''        p = fn_8028C1A0(fn_800A84A4(lbl_803653B8));
        if (p != NULL) {''', '''        u32 alpha = fn_8028C1A0(fn_800A84A4(lbl_803653B8));
        if (alpha != 0) {''')
    edit(BATTLE, 'fn_80010788(2, 0x88, fn_800AA360, p);',
         'fe10_native_camera_add_draw(2, 0x88, draw_battle_alpha, reinterpret_cast<void*>(static_cast<__UINTPTR_TYPE__>(alpha)));')
    edit(BATTLE, 'fn_80010788(3, 0x87, fn_800AA400, b3);',
         'fe10_native_camera_add_draw(3, 0x87, fe10_camera_draw_without_argument<fn_800AA400>, 0);')

    for symbol in ('8013B9EC', '8013F13C', '801435E4', 'small'):
        edit(MAP / f'fn_{symbol}.cpp', 'extern void fn_80010788(int, int, void*, void*);', HEADER)
    frame = MAP / 'fn_8013B9EC.cpp'
    edit(frame, 'extern void fn_80137724(void*);', 'extern void fn_80137724(MapModel*);')
    edit(frame, 'fn_80010788(3, 0x90, fn_80137724, mm);',
         'fe10_native_camera_add_draw(3, 0x90, fe10_camera_draw_with_argument<MapModel, fn_80137724>, mm);')
    tint = MAP / 'fn_8013F13C.cpp'
    edit(tint, 'extern void fn_8013EED0(void*);', 'struct EP;\nextern void fn_8013EED0(EP*);')
    edit(tint, 'fn_80010788(3, 0x91, fn_8013EED0, p);',
         'fe10_native_camera_add_draw(3, 0x91, fe10_camera_draw_with_argument<EP, fn_8013EED0>, p);')
    edit(MAP / 'fn_801435E4.cpp', 'fn_80010788(0, 0x42, fn_80140E68, 0);',
         'fe10_native_camera_add_draw(0, 0x42, fe10_camera_draw_without_argument<fn_80140E68>, 0);')
    triggers = MAP / 'fn_small.cpp'
    edit(triggers, 'extern void fn_801402B8(void*);', 'struct Path;\nextern void fn_801402B8(Path*);')
    edit(triggers, 'fn_80010788(3, 0x91, fn_8013F3D8, 0);',
         'fe10_native_camera_add_draw(3, 0x91, fe10_camera_draw_without_argument<fn_8013F3D8>, 0);')
    edit(triggers, 'fn_80010788(3, 0x92, fn_801402B8, lbl_80413C48);',
         'fe10_native_camera_add_draw(3, 0x92, fe10_camera_draw_with_argument<Path, fn_801402B8>, lbl_80413C48);')

    camera_completion_edits(edit, owner)
    camera_texture_and_ring_edits(edit)


def camera_completion_edits(edit: Edit, owner) -> None:
    # The Wii buffer only contains 256 pairs of four-byte addresses.
    edit(owner, 'extern GDoneEntry lbl_803B7050[256];', 'static GDoneEntry doneRenderQueue[256];')
    edit(owner, '&lbl_803B7050[', '&doneRenderQueue[')
    edit(owner, 'fn_8001E008(lbl_80360BEC + 1, 0x616, lbl_80360BEC + 0xD9);',
         'fn_8001E008(lbl_80360BEC + 1, 0x616, lbl_80360BEC + 0xD9);\n        return;')

    for region, unit, legacy, parameter in (
        ('rG_800A3D88', '800AE940', 'void*, void*', ''),
        ('rG_800A3D88', '800BF148', 'void*, void*', ''),
        ('rN_8025EEF0', '8027F7DC', 'void* f, void* p', ' p'),
        ('rN_8025EEF0', '80286B44', 'void* f, void* m', ' m'),
    ):
        path = GAME / region / f'fn_{unit}.cpp'
        edit(path, f'void fn_80011CBC({legacy});', HEADER)
        edit(path, f'void fn_80006EE0(void*{parameter});', 'struct GActor;\nvoid fn_80006EE0(GActor*);')
        edit(path, 'fn_80011CBC(fn_80006EE0, ',
             'fn_80011CBC(fe10_camera_draw_with_argument<GActor, fn_80006EE0>, ')
        if region == 'rG_800A3D88':
            edit(path, 'fn_80011CBC(fn_8023F1A8, ',
                 'fn_80011CBC(fe10_camera_draw_with_argument<const void, fn_8023F1A8>, ')

    scene_draw = GAME / 'rG_800A3D88/fn_800A9110.cpp'
    edit(scene_draw, 'void fn_80011CBC(void (*)(), void*);', HEADER)
    edit(scene_draw, 'fn_80011CBC(fn_800A8B70, NULL);',
         'fn_80011CBC(fe10_camera_draw_without_argument<fn_800A8B70>, 0);')


def camera_texture_and_ring_edits(edit: Edit) -> None:
    release = automatic('80020EEC')
    edit(release, '''#if TARGET_PC
FE10_PROTO void fn_80011CBC(void (*)(void *), void *);
#else
M2C_UNK fn_80011CBC();
#endif
extern u8 fn_80020E34[0x40];''', HEADER + '''

void fn_80020E34(void);

static void release_camera_texture(void* argument) {
    (void)argument;
    fn_80020E34();
}''')
    edit(release, 'fn_80011CBC(fn_80020E34, 0);', 'fn_80011CBC(release_camera_texture, 0);')

    ring_header = '#include "camera_ring_proc.h"'
    edit(RING_SOURCE, 'void fn_800106AC(int, void*, void*);', HEADER)
    edit(RING_SOURCE, '''struct RingProc {
    u8 proc[0x30];
    int cx;
    int cy;
    int r;
    int t;
    int d;
    Color col;
};''', ring_header)
    edit(RING_SOURCE, 'RingProc* p', 'CameraRingProc* p')
    edit(RING_SOURCE, 'void fn_800D6E78(CameraRingProc* p) { p->t = 0; }',
         'void fn_800D6E78(CameraRingProc* p) { p->frame = 0; }')
    edit(RING_SOURCE, '''    p->t++;
    fn_800106AC(3, fn_800D6D10, p);
    if (p->t >= p->d) {''', '''    p->frame++;
    fe10_native_camera_add_draw(3, 0x80, fe10_camera_draw_with_argument<CameraRingProc, fn_800D6D10>, p);
    if (p->frame >= p->duration) {''')

    writer = GAME / 'rK_800CF8BC/fn_800D6EE4.cpp'
    edit(writer, 'typedef signed char s8;', ring_header + '\n#include "game/rH_80112B48/unit.h"\n'
         '#include "native_resource_table.h"')
    edit(writer, 'struct C4 { u8 r, g, b, a; };', 'typedef fe10_rgba C4;')
    edit(writer, 'struct Item { u32 w0; u8 pad4[0xC]; const char* o10; };\n'
         'struct Pop { u8 pad[0x30]; int x; int y; int k; u8 pad3C[4]; int t; C4 col; };\n'
         'struct PU { u8 pad[0x102]; s8 x; s8 y; };', 'struct Item;')
    edit(writer, 'Item* fn_8010B23C(const char*);', 'void* fn_8010B23C(const char*);')
    edit(writer, 'int fn_80124A4C(void*, u32, u32*);', 'int fn_80124A4C(Unit*, void*, Unit**);')
    edit(writer, 'int fn_80124BC0(void*, u32*);', 'int fn_80124BC0(Unit*, Unit**);')
    edit(writer, 'Pop* fn_80081194(void*, void*);', 'CameraRingProc* fn_80081194(void*, void*);')
    edit(writer, 'const char* fn_8011A054(Item*);', 'char* fn_8011A054(const Item*);')
    edit(writer, '''static inline void Eff(const char* s, u32 u, void* p) {
    if (u) {
        void* m = fn_800E3A10(s, p);
        if (m) fn_800E5878(m, u);
    }
}''', '''static inline void Eff(const char* s, Unit* u, void* p) {
    if (u) {
        void* m = fn_800E3A10(s, p);
        if (m) fn_800E5878(m, FE10_PTRINT(u));
    }
}''')
    edit(writer, 'Item* v', 'const u8* v')
    edit(writer, 'u32* buf', 'Unit** buf')
    for array in ('buf', 'b1', 'b2'):
        edit(writer, f'u32 {array}[0x40];', f'Unit* {array}[0x40];')
    edit(writer, 'u32& u', 'Unit*& u')
    for local, value in (('u1', 'v'), ('u2', 'v2')):
        edit(writer, f'    const u8* {value};\n    u32 {local};', f'    const u8* {value};\n    Unit* {local};')
    edit(writer, 'u32 u = buf[j];', 'Unit* u = buf[j];')
    edit(writer, 'Pop* o = fn_80081194(lbl_80383FF8, p);', 'CameraRingProc* o = fn_80081194(lbl_80383FF8, p);')
    for old, new in (('((PU*)u)->x', 'u->x'), ('((PU*)u)->y', 'u->y'),
                     ('o->k', 'o->radius'), ('o->t', 'o->duration'), ('o->col', 'o->color'),
                     ('Eff(v->o10,', 'Eff(fe10_resource_name(v + 0x10),'),
                     ('s = fn_8011A054(v);', 's = fn_8011A054(reinterpret_cast<const Item*>(v));'),
                     ('fn_80124A4C(a, v->w0, buf)', 'fn_80124A4C(reinterpret_cast<Unit*>(a), fe10_p32(fe10_ld32(v)), buf)'),
                     ('fn_80124BC0(a, buf)', 'fn_80124BC0(reinterpret_cast<Unit*>(a), buf)'),
                     ('= fn_8010B23C(names[i]);', '= static_cast<const u8*>(fn_8010B23C(names[i]));'),
                     ('= fn_8010B23C(lbl_804CA6B8);', '= static_cast<const u8*>(fn_8010B23C(lbl_804CA6B8));')):
        edit(writer, old, new)

    names = GAME / 'rH_80112B48/fn_80118F48.cpp'
    edit(names, 'char* fn_8011A054(const Item* p) {\n'
         '    char* def = lbl_80368F70;\n'
         '    if (p->unk4 == 0) {\n'
         '        return def;\n'
         '    }\n'
         '    {\n'
         '        char* s = fn_800D0864(p->unk4);',
         'char* fn_8011A054(const Item* p) {\n'
         '    const u8* record = reinterpret_cast<const u8*>(p);\n'
         '    char* name = static_cast<char*>(fe10_p32(fe10_ld32(record + 4)));\n'
         '    char* def = lbl_80368F70;\n'
         '    if (!name) {\n'
         '        return def;\n'
         '    }\n'
         '    {\n'
         '        char* s = fn_800D0864(name);')


def camera_ring_fallback_source(source: str) -> str:
    if 'fn_800D6D10(' not in source:
        raise ValueError('fn_800D6D10: original camera effect is missing')
    return '#include "camera_ring_draw.inc"\n'
