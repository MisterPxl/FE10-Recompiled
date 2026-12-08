"""Share the native process payloads used by battle animation."""

from native_call_overlay import Edit, GAME, automatic


REGION = GAME / 'rG_800A3D88'
PRELUDE = '#include "game/auto/m2c_prelude.h"'
LAYOUT = '#include "battle_animation.h"'
CHARACTER = '#include "game/rG_800A3D88/chr.h"'
LOCAL_TYPES = '#include "game/rG_800A3D88/types.h"'
FILTER = '#include "screen_filter_proc.h"'
BODY_FIELDS = 'FE10_BATTLE_CONTROLLER_FIELDS'
CHARACTER_FIELDS = 'FE10_BATTLE_CHARACTER_FIELDS'


def battle_views(edit: Edit) -> None:
    shared = REGION / 'battle.h'
    edit(shared, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT + '\n' + CHARACTER +
         '\n#include "game/rB_8002E1C4/types.h"')
    edit(shared, '''struct SceneGlobal {
    u8 pad[0x3F0];
    void* m3f0;
    u8 pad3f4[0x890 - 0x3F4];
    void* m890;
    u8 pad894[0x15EC - 0x894];
    u32 flags;
    u8 pad15f0[0x15FC - 0x15F0];
    s8 fc;
    u8 fd;
    u8 pad15fe[0x1600 - 0x15FE];
    const char* m1600;
    u8 pad1604[0x1624 - 0x1604];
    char x1624[1];
};''', 'typedef BattleState SceneGlobal;')
    edit(shared, '''struct Ev {
    u8 pad[0x54];
    Res54* m54;
};

struct Chan {
    u8 pad[0x30];
    void* m30;
    void* m34;
    void* m38;
    u8 pad3c[0x50 - 0x3C];
    u32 flags;
    s8 m54;
    s8 m55;
    u8 pad56[0x78 - 0x56];
    void* m78;
};''', '''struct Ev {
    FE10_BATTLE_EVENT_FIELDS(Mdl, Res54, Vec);
};

typedef Chr Chan;''')
    edit(shared, '''struct Queue {
    u8 pad[0x54];
    u32 head, tail;
};

/* Battle scene controller process (0x98 bytes or more). */
struct Battle {
    u8 pad[0x30];
    Ev* m30;
    void* m34;
    u8 pad38[4];
    Chan* ch[2];
    u8 pad40[0x44 - 0x44];
    Body* m44;
    u8 pad48[0x4C - 0x48];
    u8 m4c;
    u8 pad4d[0x5C - 0x4D];
    struct Queue* q[2];
    u8 pad64[0x68 - 0x64];
    s8 m68;
    u8 pad69;
    u8 m6a, m6b;
    u8 pad6c[0x70 - 0x6C];
    Chan* m70;
    Chan* m74;
    s8 m78;
    u8 m79;
    u8 m7a;
    u8 pad7b;
    u16 m7c;
    s16 m7e;
    u8 m80, m81, m82;
    u8 pad83[0x88 - 0x83];
    Scr* m88;
    u8 pad8c[0x94 - 0x8C];
    u32 m94;
};''', '''typedef BattleAnimationTitle Queue;

struct Battle {
    FE10_BATTLE_CONTROLLER_FIELDS(Ev, void, Chan, Body, void, Queue, void, Scr);
};''')

    chr_header = REGION / 'chr.h'
    edit(chr_header, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
    edit(chr_header, '''struct Chr {
    u8 pad[0x30];
    Mdl* mdl;
    void* m34;
    void* m38;
    void* m3c[2];
    Vec m44;
    u32 flags;
    u16 m54;
    u8 pad56;
    u8 m57;
    s16 m58, m5a;
    u8 pad5c[2];
    s8 m5e;
    u8 pad5f[0x78 - 0x5F];
    ChrData* data;
    AnimState* m7c;
    u8 pad80[0x98 - 0x80];
    void* m98;
};''', 'struct Chr {\n    FE10_BATTLE_CHARACTER_FIELDS(Mdl, void, ChrData, AnimState, Chr, void, Vec);\n};')

    for file in ('fn_800BEC84.cpp', 'fn_800BA1C0.cpp'):
        source = REGION / file
        edit(source, '''struct ChrB {
    u8 pad[0x30];
    void* m30;
    void* m34;
    void* m38;
    void* m3c;
    void* m40;
    u8 pad44[0x50 - 0x44];
    u32 flags;
    s8 m54, m55;
    u8 pad56;
    s8 m57;
    u8 pad58[0x78 - 0x58];
    void* m78;
    void* m7c;
    void* m80;
    u8 pad84[0x8C - 0x84];
    Blend* m8c;
    Blend* m90;
    Blend* m94;
    void* m98;
};''', f'struct ChrB {{ {CHARACTER_FIELDS}(Mdl, void, ChrData, AnimState, ChrB, Blend, Vec); }};')
    reset = REGION / 'fn_800BEC84.cpp'
    edit(reset, 'c->m3c = NULL;', 'c->m3c[0] = NULL;')
    edit(reset, 'c->m40 = NULL;', 'c->m3c[1] = NULL;')

    for source_name in ('fn_800AE4AC.cpp', 'fn_800AEE68.cpp'):
        source = REGION / source_name
        if source_name == 'fn_800AEE68.cpp':
            edit(source, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
        else:
            edit(source, 'struct Vec {\n    f32 x, y, z;\n};\n\n', '')
            edit(source, 'struct UnitH { u8 pad[0x3F0]; struct UnitD* m3f0; };', 'typedef BUnit UnitH;')
            edit(source, 'u->m3f0', '(UnitD*)u->unit')
            edit(source, 'lbl_803C8E80.m1600', 'lbl_803C8E80.f1600')
        model = 'void' if source_name == 'fn_800AE4AC.cpp' else 'u8'
        edit(source, '''struct Sub40 {
    u8 pad[0x30];
    u8 m30;
    u8 pad31[3];
    Vec m34;
};''', '''struct Sub40 {
    u8 pad[FE10_PROC_PAYLOAD_OFFSET];
    u8 m30;
    u8 pad31[3];
    Vec m34;
};''')
        edit(source, f'''struct PicP {{
    u8 pad[0x30];
    u8 m30;
    u8 pad31[3];
    f32 m34;
    void* m38;
    {model}* m3c;
    Sub40* m40;
    void* m44;
}};''', f'struct PicP {{ FE10_BATTLE_PICTURE_FIELDS({model}, Sub40); }};')
    photo = REGION / 'fn_800AE940.cpp'
    edit(photo, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
    edit(photo, 'struct Bg { u8 p[0x34]; f32 m34; void* m38; BgM* m3c; void* m40; };',
         'struct Bg { FE10_BATTLE_PICTURE_FIELDS(BgM, void); };')

    event = REGION / 'fn_800AA848.cpp'
    edit(event, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
    edit(event, '''struct Ev {
    u8 pad[0x30];
    u8 m30, m31, m32, m33, m34;
    u8 pad35[3];
    Vec m38;
    f32 m44, m48;
    u8 m4c, m4d, m4e;
    u8 pad4f;
    Mdl* m50;
    Res54* m54;
    void* m58;
};''', 'struct Ev { FE10_BATTLE_EVENT_FIELDS(Mdl, Res54, Vec); };')

    battle_title_views(edit)


def battle_title_views(edit: Edit) -> None:
    for name in ('fn_800C1220.cpp', 'fn_800C219C.cpp'):
        title = REGION / name
        edit(title, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
        edit(title, '''struct Title {
    u8 pad[0x30];
    s16 x, y, m34;
    u8 m36, m37, m38, m39;
    s16 m3a, m3c;
    u8 pad3e[2];
    f32 m40;
    u8 m44;
    u8 pad45[3];
    void* m48;
    u8 m4c;
    u8 pad4d[3];
    s16 m50, m52;
    void* m54;
    void* m58;
    s16 m5c;
    u8 pad5e[2];
    void* m60;
    void* m64;
};''', 'typedef BattleAnimationTitle Title;')
        edit(title, '''struct Title3 {
    u8 pad[0x30];
    s16 x, y, m34;
    u8 m36, m37, m38;
    u8 pad39[3];
    void* m3c;
    void* m40;
};''', 'typedef BattleAnimationStatusTitle Title3;')
        for kind in ('Title2', 'TweenB', 'TweenS'):
            edit(title, f'struct {kind} {{\n    u8 pad[0x30];',
                 f'struct {kind} {{\n    u8 pad[FE10_PROC_PAYLOAD_OFFSET];')
    writer = REGION / 'fn_800C1220.cpp'
    edit(writer, 't->m58 = NULL;', 't->duration = 0;')
    edit(writer, 't->m54 = NULL;', 't->elapsed = 0;')
    edit(writer, 'typedef char Title3TextOffset[__builtin_offsetof(Title3, m3c) == 0x40 ? 1 : -1];\n'
         'typedef char Title3TextureOffset[__builtin_offsetof(Title3, m40) == 0x48 ? 1 : -1];\n\n', '')
    for name in ('fn_800C242C.cpp', 'fn_800C283C.cpp'):
        reader = REGION / name
        edit(reader, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
        edit(reader, 'struct Title2 {\n    u8 pad[0x30];',
             'struct Title2 {\n    u8 pad[FE10_PROC_PAYLOAD_OFFSET];')
    display = automatic('800C308C')
    edit(display, PRELUDE, PRELUDE + '\n' + LAYOUT)
    edit(display, 'void fn_800C308C(s8 *arg0)', 'void fn_800C308C(BattleAnimationStatusTitle *arg0)')
    for type_, offset, field in (
        ('u8 *', '0x38', 'm38'), ('s16 *', '0x30', 'x'), ('s16 *', '0x32', 'y'),
        ('s16 *', '0x34', 'm34'), ('void **', '0x48', 'm40'), ('u8 *', '0x36', 'm36'),
        ('u8 *', '0x37', 'm37'), ('char **', '0x40', 'm3c'),
    ):
        edit(display, f'M2C_FIELD(arg0, {type_}, {offset})', f'arg0->{field}')


def battle_controller_writers(edit: Edit) -> None:
    factory = REGION / 'fn_800A59A4.cpp'
    edit(factory, 'struct ES { u8 p[0x30]; u8 m30; };', 'typedef BattleAnimationEvent ES;')
    for file in ('fn_800A59A4.cpp', 'fn_800A91C4.cpp'):
        source = REGION / file
        if file == 'fn_800A91C4.cpp':
            edit(source, 'struct ES { u8 p[0x30]; u8 m30; };', 'typedef BattleAnimationEvent ES;')
        edit(source, 'struct BC { u8 p[0x30]; ES* m30; u8 p34[8]; Chr* e[2]; u8 p44[9]; u8 m4d; u8 m4e; u8 m4f; int m50; };',
             f'struct BC {{ {BODY_FIELDS}(ES, void, Chr, void, void, void, void, void); }};')
        edit(source, 'struct GS { u8 p[0x30]; BC* m30; };', 'struct GS { u8 p[FE10_PROC_PAYLOAD_OFFSET]; BC* m30; };')
        if file == 'fn_800A91C4.cpp':
            edit(source, 'return q->e[0];', 'return q->e[i];')
            edit(source, '#define ADV(q) (q = (BC*)((u8*)q + 4))\n', '')
            for variable in ('b1', 'q2', 'b2', 'q4', 'b3'):
                edit(source, f', ADV({variable})', '')
    edit(factory, 'struct EA { u8 p[0x54]; s8 m54, m55; };', 'typedef Chr EA;')
    edit(factory, 'struct B9 { u8 p[0x30]; void* m30; void* m34; void* m38; EA* e[2]; void* m44; int m48; u8 m4c, m4d, m4e, m4f; int m50; };',
         f'struct B9 {{ {BODY_FIELDS}(void, void, EA, void, void, void, void, void); }};')
    edit(factory, 'struct PE { u8 p[0x30]; B9* m30; };', 'struct PE { u8 p[FE10_PROC_PAYLOAD_OFFSET]; B9* m30; };')

    main = REGION / 'fn_800AAFAC.cpp'
    edit(main, 'struct Ch { u8 pad[0x30]; Mdl* mdl; u8 p34[0x78-0x34]; void* data; };', 'typedef Chr Ch;')
    edit(main, '''struct Bat {
    u8 p[0x3C];
    Ch* e[2];
    void* m44;
    u8 p48[7];
    u8 m4f;
    u8 p50[0x68-0x50];
    s8 m68, m69; u8 m6a, m6b;
    u8 p6c[4];
    Ch* m70;
    Ch* m74;
    s8 m78;
    u8 m79;
    s8 m7a;
    u8 p7b;
    u16 m7c;
    s16 m7e;
    u8 m80, m81, m82, m83, m84, m85;
    Sc* m88;
    u8 p8c[8];
    int m94;
};''', f'struct Bat {{ {BODY_FIELDS}(void, void, Ch, void, void, void, void, Sc); }};')

    title = REGION / 'fn_800AB734.cpp'
    edit(title, CHARACTER, CHARACTER + '\n#include "game/rB_8002E1C4/types.h"')
    edit(title, '#define SceneGlobal SceneGlobalX\nstruct SceneGlobal { u8 p[0x15EC]; u32 flags; };',
         'typedef BattleState SceneGlobal;')
    edit(title, 'struct Un { u8 p[0xEC]; int ec; u8 pf0[4]; struct { u8 p[8]; u8 m8; }* f4; };',
         'typedef BUnit Un;')
    edit(title, 'struct G3 { u8 p[0x38]; u8 m38; u8 p39[3]; int m3c; };',
         'typedef BattleAnimationStatusTitle G3;')
    edit(title, 'struct Gg { u8 p[0x33]; u8 m33;', 'struct Gg { u8 p[FE10_PROC_PAYLOAD_OFFSET + 3]; u8 m33;')
    edit(title, 'FE10_PROTO p32ret fn_80118C44(p32arg);', 'FE10_PROTO char* fn_80118C44(struct JobData*);')
    edit(title, 'int* fn_80030CB4(Un*);', 'Item* fn_80030CB4(Un*);')
    edit(title, '*fn_80030CB4(u) != 0', 'fn_80030CB4(u)->data != 0')
    edit(title, 'u->f4->m8', 'u->xf4[8]')
    edit(title, 'fn_80118C44(u->ec)', 'fn_80118C44(u->xec)')
    edit(title, 'struct G5x { u8 p[0x38]; u8 m38, m39; u8 p3a[0xE]; Un* m48; u8 m4c; u8 p4d[3]; s16 m50, m52; int m54, m58; s16 m5c; u8 p5e[2]; int m60; };',
         'typedef BattleAnimationTitle G5x;')
    edit(title, '''struct Bat {
    u8 p[0x54];
    G3* m54[2];
    G5x* m5c[2];
    Gg* m64;
    u8 p68[0x83-0x68];
    u8 m83;
    u8 p84[4];
    Sc* m88;
};''', f'struct Bat {{ {BODY_FIELDS}(void, void, Chr, void, G3, G5x, Gg, Sc); }};')
    edit(title, 'FE10_PROTO p32ret fn_80030CF4(Un*);', 'FE10_PROTO void* fn_80030CF4(Un*);')

    progress = REGION / 'fn_800AD068.cpp'
    edit(progress, 'struct Ch { u8 pad[0x50]; u32 m50; s8 m54; s8 m55; };', 'typedef Chr Ch;')
    edit(progress, 'struct Gg { u8 pad[0x3A]; s16 m3a; s16 m3c; u8 p3e[2]; f32 m40; u8 m44; u8 p45[0x50 - 0x45]; s16 from; s16 to; u32 t; u32 n; s16 m5c; };',
         'typedef BattleAnimationTitle Gg;')
    edit(progress, '''struct Bat {
    u8 p[0x44];
    void* m44;
    u8 p48[0x5C - 0x48];
    Gg* m5c[2];
    u8 p64[0x69 - 0x64];
    s8 m69;
    u8 m6a, m6b, m6c;
    u8 p6d[0x83 - 0x6D];
    u8 m83; u8 m84; u8 m85;
    Sc* m88;
};''', f'struct Bat {{ {BODY_FIELDS}(void, void, Ch, void, void, Gg, void, Sc); }};')
    for old, new in (('t', 'elapsed'), ('n', 'duration')):
        # Include the following token so m50/from and m52/to retain their names.
        for token in {'t': (' ==', ',', ' ='), 'n': (')', ' =')}[old]:
            edit(progress, f'g->{old}{token}', f'g->{new}{token}')


def battle_controller_consumers(edit: Edit) -> None:
    dispatch = REGION / 'fn_800AB1D0.cpp'
    edit(dispatch, 'struct UnitH { u8 pad[0x3F0]; void* m3f0; };', 'typedef BUnit UnitH;')
    edit(dispatch, 'u->m3f0', 'u->unit')
    edit(dispatch, '    struct Sub { u8 pad[0xF4]; Res54* f4; };\n', '')
    edit(dispatch, 'Sub* r = (Sub*)(u != NULL ? u->unit : NULL);', 'BUnit* r = u != NULL ? u->unit : NULL;')
    edit(dispatch, 'switch (r->f4->m8)', 'switch (r->xf4[8])')
    for old, new in (('x1624', 's1624'), ('fc', 'f15fc'), ('fd', 'f15fd')):
        edit(dispatch, f'lbl_803C8E80.{old}', f'lbl_803C8E80.{new}')
    edit(dispatch, 'FE10_PROTO void fn_800AA1E4(Battle*, void*);',
         'FE10_PROTO void fn_800AA1E4(Battle*, const char*);')
    edit(dispatch, 'void* fn_800B7468(Chan*);', 'const char* fn_800B7468(Chan*);')

    for file in ('fn_800AB41C.cpp', 'fn_800ABFB8.cpp'):
        source = REGION / file
        edit(source, 'struct Ch { u8 pad[0x30]; Mdl* mdl; u8 p34[0x50-0x34]; u32 m50; u8 p54; s8 m55; u8 m56; s8 m57; u8 p58[0x78-0x58]; void* data; };',
             f'struct Ch {{ {CHARACTER_FIELDS}(Mdl, void, void, AnimState, Ch, void, Vec); }};')
        edit(source, '''struct Bat {
    u8 p[0x34];
    void* m34;
    u8 p38[4];
    Ch* e[2];
    void* m44;
    u8 p48[0x54 - 0x48];
    void* m54[2];
    void* m5c[2];
    struct Gg* m64;
    s8 m68, m69;
    u8 m6a, m6b, m6c;
    u8 p6d[3];
    Ch* m70;
    Ch* m74;
    s8 m78;
    u8 m79;
    s8 m7a;
    u8 p7b;
    u16 m7c;
    s16 m7e;
    u8 m80; u8 m81; u8 m82; u8 m83; u8 m84; u8 m85;
    Sc* m88;
    void* m8c[2];
    int m94;
};''', f'struct Bat {{ {BODY_FIELDS}(void, void, Ch, void, void, void, struct Gg, Sc); }};')
    loader = REGION / 'fn_800AB41C.cpp'
    for variable, index in (('q', 'i'), ('q2', 'i2'), ('qj', 'j')):
        edit(loader, f'Bat* {variable};\n', '')
        edit(loader, f'for ({variable} = b, {index} = 0; {index} < 2; {index}++, {variable} = (Bat*)((u8*){variable} + 4))',
             f'for ({index} = 0; {index} < 2; ++{index})')
    edit(loader, 'if (i < 0) c = NULL; else c = q->e[0];', 'c = b->e[i];')
    edit(loader, 'if (i2 < 0) c2 = NULL; else c2 = q2->e[0];', 'c2 = b->e[i2];')
    edit(loader, 'qj->m8c[0]', 'b->m8c[j]')

    actor = REGION / 'fn_800ABAE4.cpp'
    edit(actor, 'struct Ch { u8 pad[0x30]; Mdl* mdl; u8 p34[0x50-0x34]; u32 m50; u8 p54; s8 m55; u8 m56; };', 'typedef Chr Ch;')
    edit(actor, '''struct Bat {
    u8 p[0x34];
    void* m34;
    u8 p38[4];
    Ch* e[2];
    void* m44;
    u8 p48[0x70 - 0x48];
    Ch* m70;
    Ch* m74;
    u8 p78[4];
    u16 m7c;
    s16 m7e;
    u8 m80; u8 m81; u8 p82[3]; u8 m85;
    Sc* m88;
};''', f'struct Bat {{ {BODY_FIELDS}(void, void, Ch, void, void, void, void, Sc); }};')
    edit(actor, 'void fn_800AA1E4(Bat*, void*);', 'void fn_800AA1E4(Bat*, const char*);')

    mechanics = REGION / 'fn_800A5DE8.cpp'
    edit(mechanics, '''struct Bat {
    u8 p[0x3C];
    Chr* e[2];
    void* m44;
    u8 p48[0x70 - 0x48];
    Chr* m70;
    Chr* m74;
    s8 p78; u8 p79[5];
    s16 m7e;
    u8 m80; u8 m81; u8 p82[3]; u8 m85;
    void* m88;
};''', f'struct Bat {{ {BODY_FIELDS}(void, void, Chr, void, void, void, void, void); }};')
    edit(mechanics, '*(s8*)((u8*)b + 0x68)', 'b->m68')

    count = REGION / 'fn_800A9110.cpp'
    edit(count, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
    edit(count, '''struct Chan {
    u8 pad[0x30];
    void* m30;
    void* m34;
    u8 pad38[0x50 - 0x38];
    u32 flags;
    u8 m54;
    s8 m55;
};''', 'typedef BattleAnimationCharacter Chan;')
    edit(count, '''struct Duo {
    u8 pad[0x30];
    Chan* a;
    Chan* b;
    u8 pad38[4];
    Chan* ch[2];
};''', 'typedef BattleAnimation Duo;')
    edit(count, '''struct Owner50 {
    u8 pad[0x50];
    void* m50;
};

struct Duo2 {
    u8 pad[0x30];
    Owner50* o;
    Chan* c;
    u8 pad38[4];
    Chan* ch[2];
};''', 'typedef BattleAnimation Duo2;')
    edit(count, 'd->o->m50', 'd->m30->m50')
    edit(count, '*(void**)((u8*)d->c + 0x3C)', 'd->m34->m3c')

    resource = REGION / 'fn_800AADBC.cpp'
    edit(resource, 'struct SA { u8 pad[0x88]; void* m88; };', 'typedef BattleAnimation SA;')
    edit(resource, 'struct R54 { u8 pad[0x54]; s8 m54; };', 'typedef Chr R54;')

    for file in ('fn_800A95F4.cpp', 'fn_800A9A74.cpp'):
        source = REGION / file
        edit(source, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
        edit(source, '#define ADV(q) (q = (Bat*)((u8*)q + 4))\n', '')
        edit(source, 'return q->e[0];', 'return q->e[i];')
        edit(source, ', ADV(q)', '')
    staging = REGION / 'fn_800A95F4.cpp'
    edit(staging, 'struct Ev { u8 p[0x32]; u8 m32; u8 p33[0x54 - 0x33]; struct Res* m54; };',
         'struct Ev { FE10_BATTLE_EVENT_FIELDS(void, struct Res, BattleAnimationVec); };')
    edit(staging, 'struct ChI { u8 p[0x50]; u32 m50; u8 p54[0x78 - 0x54]; void* m78; void* m7c; ChI* m80; };',
         'typedef BattleAnimationCharacter ChI;')
    edit(staging, '''struct Bat {
    u8 p[0x30];
    Ev* m30;
    void* m34;
    void* m38;
    ChI* e[2];
    struct { u8 p[0x80]; void* m80; }* m44;
};''', f'''struct CameraBody {{ u8 p[0x80]; void* m80; }};
struct Bat {{ {BODY_FIELDS}(Ev, void, ChI, CameraBody, void, void, void, void); }};''')
    frame = REGION / 'fn_800A9A74.cpp'
    edit(frame, 'struct ChI { u8 p[0x50]; u32 m50; };', 'typedef BattleAnimationCharacter ChI;')
    edit(frame, 'struct Ev { u8 p[0x33]; u8 m33; };', 'typedef BattleAnimationEvent Ev;')
    edit(frame, '''struct Bat {
    u8 p[0x30];
    Ev* m30;
    void* m34;
    void* m38;
    ChI* e[2];
    u8 p44[8];
    u8 m4c;
};''', f'struct Bat {{ {BODY_FIELDS}(Ev, void, ChI, void, void, void, void, void); }};')
    edit(frame, ', ADV(q3)', '')
    edit(frame, ', ADV(q4)', '')

def battle_pool_edits(edit: Edit) -> None:
    scheduler = GAME / 'rJ_800799AC/fn_80081050.cpp'
    edit(scheduler, 'extern Proc lbl_803D9A58[0x100];', '''Proc lbl_803D9A58[0x100];

typedef char BattleControllerCapacity[sizeof(Proc) >= sizeof(BattleAnimation) ? 1 : -1];
typedef char BattleCharacterCapacity[sizeof(Proc) >= sizeof(BattleAnimationCharacter) ? 1 : -1];
typedef char BattleTitleCapacity[sizeof(Proc) >= sizeof(BattleAnimationTitle) ? 1 : -1];''')
    edit(scheduler, '#include "game/rJ_800799AC/proc.h"', '#include "game/rJ_800799AC/proc.h"\n' + LAYOUT)
    proc = GAME / 'rJ_800799AC/proc.h'
    edit(proc, 'u8 pad2F[0xB0 - 0x2F];', '''/* The Wii reserves 128 bytes per payload. Widen that many pointer slots. */
    u8 pad2F[1 + (0xB0 - 0x30) / 4 * sizeof(void*)];''')


def battle_character_edits(edit: Edit) -> None:
    reset = REGION / 'fn_800B29D0.cpp'
    edit(reset, '''struct ChrE {
    u8 pad[0x30];
    Mdl* mdl;
    u8 p34[4];
    void* m38;
    Eff* e[2];
    u8 p44[0x50-0x44];
    u32 m50;
    u8 p54[3];
    s8 m57;
    u8 p58[6];
    s8 m5e;
    u8 p5f[0x19];
    int data;
    void* m7c;
    u8 p80[0x98-0x80];
    void* m98;
};''', f'struct ChrE {{ {CHARACTER_FIELDS}(Mdl, Eff, void, void, ChrE, void, Vec); }};')
    edit(reset, 'struct ChrY { u8 p[0x44]; Vec m44; u32 m50; u8 p54[2]; u8 m56; u8 p57; s16 m58, m5a, m5c; s8 m5e; u8 m5f; u8 p60; u8 m61; u8 p62[6]; Q4 m68; u8 p78[0x8C-0x78]; Arc* m8c; Arc* m90; Arc* m94; OwnZ* m98; };',
         'struct ChrY { FE10_BATTLE_CHARACTER_WITH_ROTATION(Mdl, Eff, void, void, ChrY, Arc, Vec, Q4); };')
    edit(reset, 'return q->e[0];', 'return c->e[i];')
    edit(reset, '#define ADV(q) (q = (ChrE*)((u8*)q + 4))', '#define ADV(q) ((void)(q))')
    edit(reset, 'cy->m98->mdl', '((OwnZ*)cy->m98)->mdl')
    edit(reset, 'struct OwnZ { u8 p[0x30]; MdlZ* mdl; };',
         'struct OwnZ { u8 p[FE10_PROC_PAYLOAD_OFFSET]; MdlZ* mdl; };')

    creator = REGION / 'wip/fn_800B1120_b.cpp'
    edit(creator, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
    edit(creator, '''struct ChrL {
    u8 p[0x30];
    MdlB* mdl;
    void* m34;
    u8 p38[0x50 - 0x38];
    u32 m50;
    u8 p54[0x60 - 0x54];
    u8 m60;
    u8 p61[0x78 - 0x61];
    Data* data;
};''', f'struct ChrL {{ {CHARACTER_FIELDS}(MdlB, void, Data, void, ChrL, void, BattleAnimationVec); }};')

    root_motion = REGION / 'fn_800B3A1C.cpp'
    edit(root_motion, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
    edit(root_motion, 'struct ChrU { u8 p[0x30]; void* mdl; u8 p34[0x5A - 0x34]; s16 m5a; u8 p5c[0x78 - 0x5C]; void* data; Anm* m7c; };',
         f'struct ChrU {{ {CHARACTER_FIELDS}(void, void, void, Anm, ChrU, void, Vec); }};')

    frame = REGION / 'fn_800BE3B4.cpp'
    edit(frame, LOCAL_TYPES, LOCAL_TYPES + '\n' + LAYOUT)
    edit(frame, '''struct ChrU {
    u8 p[0x30];
    Mdl* mdl;
    u8 p34[0x44 - 0x34];
    Vec m44;
    u32 m50;
    u8 p54[4];
    s16 m58;
    u8 p5a[4];
    s8 m5e;
    u8 p5f[0x78 - 0x5F];
    void* data;
    Anm* m7c;
    ChrU* m80;
    u8 p84[8];
    Tw* m8c;
    Tw* m90;
};''', f'struct ChrU {{ {CHARACTER_FIELDS}(Mdl, void, void, Anm, ChrU, Tw, Vec); }};')

    flags = automatic('800B540C')
    edit(flags, PRELUDE, '#include "game/rB_8002E1C4/types.h"\n' + LAYOUT)
    edit(flags, 'void fn_800B540C(s8 *arg0, s8 *arg1)', 'void fn_800B540C(BattleAnimationCharacter *arg0, BUnit *arg1)')
    edit(flags, 's8 *temp_r31;', 'BUnit *temp_r31;')
    edit(flags, 'M2C_FIELD(arg1, s8 **, 0x3F0)', 'arg1->unit')
    edit(flags, 'temp_r31 + 0x12C', 'temp_r31->x12c')
    edit(flags, 'temp_r31 + 0x110', '&temp_r31->x110')
    edit(flags, 'M2C_FIELD(temp_r31, u8 *, 0xFE)', 'temp_r31->padfc[2]')
    edit(flags, 'M2C_FIELD(arg0, s32 *, 0x50)', 'arg0->flags')
    edit(flags, 'NULL', '0')


def callback_edits(edit: Edit) -> None:
    transition = automatic('800AA098')
    edit(transition, PRELUDE, PRELUDE + '\n' + LAYOUT + '\n' + FILTER)
    edit(transition, 'FE10_PROTO s8 * fn_8017C2B0(short);', 'FE10_PROTO ScreenFilterProc *fn_8017C2B0(short);')
    edit(transition, '''void fn_800AA098(s8 *arg0) {
    s32 var_r31;
    s32 temp_r0;
    s32 var_r31_2;
    s8 *temp_r3;
    s32 *var_r30;
    s32 *var_r30_2;
    s8 *var_r29;

    var_r29 = M2C_FIELD(arg0, s8 **, 0x18);
    temp_r3 = fn_8017C2B0(M2C_FIELD(arg0, u16 *, 0x34));
    if (temp_r3 != NULL) {
        if ((s32) M2C_FIELD(M2C_FIELD(temp_r3, s8 **, 0x30), u8 *, 0x2A) == 0) {
            temp_r0 = M2C_FIELD(arg0, s32 *, 0x30);
            switch (temp_r0) {                      /* irregular */
            case 0:
                fn_800AAC14(M2C_FIELD(var_r29, s32 *, 0x30));
                fn_800AEC70(M2C_FIELD(var_r29, s32 *, 0x34));
                fn_800AEC54(M2C_FIELD(var_r29, s32 *, 0x38));
                var_r31 = 0;
                do {
                    if (var_r31 < 0) {
                        var_r30 = NULL;
                    } else {
                        var_r30 = M2C_FIELD(var_r29, s8 **, 0x3C);
                    }
                    if (fn_800BD280(var_r30) != 0) {
                        M2C_FIELD(var_r30, s32 *, 0x50) = (s32) (M2C_FIELD(var_r30, s32 *, 0x50) | 0x8000);
                    }
                    var_r31 += 1;
                    var_r29 += 4;
                } while (var_r31 < 2);
                break;
            case 1:
                fn_800AABEC(M2C_FIELD(var_r29, s32 *, 0x30));
                fn_800AEC54(M2C_FIELD(var_r29, s32 *, 0x34));
                fn_800AEC70(M2C_FIELD(var_r29, s32 *, 0x38));
                fn_800AEBD4(M2C_FIELD(var_r29, s32 *, 0x38));
                var_r31_2 = 0;
                do {
                    if (var_r31_2 < 0) {
                        var_r30_2 = NULL;
                    } else {
                        var_r30_2 = M2C_FIELD(var_r29, s8 **, 0x3C);
                    }
                    if (fn_800BD280(var_r30_2) != 0) {
                        M2C_FIELD(var_r30_2, s32 *, 0x50) = (s32) (M2C_FIELD(var_r30_2, s32 *, 0x50) & 0xFFFF7FFF);
                    }
                    var_r31_2 += 1;
                    var_r29 += 4;
                } while (var_r31_2 < 2);
                break;
            }
            goto block_21;
        }
    } else {
block_21:
        fn_80083B78(arg0);
    }
}''', '''void fn_800AA098(BattleAnimationTransition *transition) {
    ScreenFilterProc *panel = fn_8017C2B0((short)transition->key);
    if (panel != NULL) {
        if (panel->f->x2a != 0) return;
        BattleAnimation *battle = transition->parent;
        switch (transition->mode) {
        case 0:
            fn_800AAC14(battle->m30);
            fn_800AEC70(battle->m34);
            fn_800AEC54(battle->m38);
            for (int i = 0; i < 2; ++i) {
                BattleAnimationCharacter *character = battle->ch[i];
                if (fn_800BD280(character)) character->flags |= 0x8000;
            }
            break;
        case 1:
            fn_800AABEC(battle->m30);
            fn_800AEC54(battle->m34);
            fn_800AEC70(battle->m38);
            fn_800AEBD4(battle->m38);
            for (int i = 0; i < 2; ++i) {
                BattleAnimationCharacter *character = battle->ch[i];
                if (fn_800BD280(character)) character->flags &= ~0x8000u;
            }
            break;
        }
    }
    fn_80083B78(transition);
}''')

    queue = automatic('800AE500')
    edit(queue, PRELUDE, PRELUDE + '\n' + LAYOUT)
    edit(queue, '''s32 fn_800AE500(s8 *arg0) {
    s32 var_r31;
    s32 var_r3;
    s8 *temp_r4;
    s8 *var_r30;

    var_r31 = 0;
    var_r30 = arg0;
loop_1:
    if (var_r31 < 0) {
        var_r3 = 0;
    } else {
        var_r3 = M2C_FIELD(var_r30, s32 *, 0x3C);
    }
    if (fn_800BD280(var_r3) != 0) {
        temp_r4 = M2C_FIELD(var_r30, s8 **, 0x5C);
        if ((temp_r4 != NULL) && ((u32) M2C_FIELD(temp_r4, u32 *, 0x54) != (u32) M2C_FIELD(temp_r4, u32 *, 0x58))) {
            return 1;
        }
    }
    var_r31 += 1;
    var_r30 += 4;
    if (var_r31 >= 2) {
        return 0;
    }
    goto loop_1;
}''', '''s32 fn_800AE500(BattleAnimation *battle) {
    for (int i = 0; i < 2; ++i) {
        if (fn_800BD280(battle->ch[i])) {
            BattleAnimationTitle *title = battle->q[i];
            if (title != NULL && title->elapsed != title->duration) return 1;
        }
    }
    return 0;
}''')

    start = automatic('800AA1E4')
    edit(start, PRELUDE, PRELUDE + '\n' + LAYOUT + '\n' + FILTER)
    edit(start, 'FE10_PROTO s8 * fn_8017C218(int, void *);', 'FE10_PROTO ScreenFilterProc *fn_8017C218(int, void *);')
    edit(start, 'void fn_800AA1E4(s8 *arg0, char *arg1)', 'void fn_800AA1E4(BattleAnimation *arg0, const char *arg1)')
    edit(start, 'FE10_PROTO int fn_800AE8F4(void *, char *);', 'FE10_PROTO int fn_800AE8F4(void *, const char *);')
    edit(start, 'FE10_PROTO void fn_8017C1AC(char *, short);', 'FE10_PROTO void fn_8017C1AC(ScreenFilterProc *, short);')
    edit(start, 's8 *temp_r3;', 'BattleAnimationTransition *temp_r3;')
    edit(start, 's8 *temp_r3_2;', 'ScreenFilterProc *temp_r3_2;')
    edit(start, 'M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x38), u8 *, 0x30)', 'arg0->m38->m30')
    edit(start, 'M2C_FIELD(arg0, s8 **, 0x38)', 'arg0->m38')
    edit(start, 'M2C_FIELD(temp_r3, s16 *, 0x34)', 'temp_r3->key')
    edit(start, 'M2C_FIELD(temp_r3, s32 *, 0x30)', 'temp_r3->mode')
    edit(start, 'M2C_FIELD(temp_r3_2, s16 *, 0x3C)', 'temp_r3_2->mode')

    duration = automatic('800B5AB8')
    edit(duration, PRELUDE, PRELUDE + '\n' + LAYOUT)
    edit(duration, 's32 fn_800B5AB8(s8 *arg0)', 's32 fn_800B5AB8(BattleAnimationCharacter *arg0)')
    edit(duration, 's32 temp_r4;', 'void *temp_r4;')
    edit(duration, '(s32) M2C_FIELD(arg0, s32 *, 0x78) == 0', 'arg0->data == NULL')
    edit(duration, 'M2C_FIELD(arg0, s32 *, 0x78)', 'arg0->data')
    edit(duration, 'M2C_FIELD(arg0, s32 *, 0x30)', 'arg0->mdl')
    edit(duration, '(s8 *) M2C_FIELD(arg0, s8 **, 0x7C)', 'arg0->m7c')
    edit(duration, 'M2C_FIELD(M2C_FIELD(arg0, s8 **, 0x7C), u16 *, 8)', 'arg0->m7c->flags')
    edit(duration, 'M2C_FIELD(arg0, s32 *, 0x50)', 'arg0->flags')


def battle_animation_edits(edit: Edit) -> None:
    callback_edits(edit)
    battle_views(edit)
    battle_controller_writers(edit)
    battle_controller_consumers(edit)
    battle_character_edits(edit)
    battle_pool_edits(edit)
