"""Decode the packed battle effect rows at their native consumers."""

from native_call_overlay import Edit, GAME


CHARACTERS = GAME / 'rG_800A3D88'
SKILL_EFFECT = '#include "native_battle_skill_effect.h"'


def combat_effect_tail_edits(edit: Edit) -> None:
    skill_selection_edits(edit)
    skill_rows_edits(edit)
    skill_effect_spawn_edits(edit)


def skill_selection_edits(edit: Edit) -> None:
    path = GAME / 'rF_8017F400/fn_801CFA90.cpp'
    edit(path, '#if TARGET_PC\nextern FE10_PROTO void* fn_8010B23C(p32arg);\n'
         '#else\nextern void* fn_8010B23C(u32);\n#endif',
         'extern "C" void* fn_8010B23C(const char*);')
    edit(path, 'void* fn_801CFF0C(SK* self, int k) {\n    u32 s = 0;',
         'void* fn_801CFF0C(SK* self, int k) {\n    const char* s = 0;')

    # These are the direct string labels loaded through the RFEE01 .sdata words.
    for word, label in (
        ('5DC', '80368BD0'), ('5E4', '80368BE8'), ('5E8', '80368BF4'), ('5EC', '80368C00'),
        ('5F0', '80368C0C'), ('5F4', '80368C1C'), ('5F8', '80368C28'), ('5FC', '80368C34'),
        ('600', '80368C40'), ('604', '80368C50'), ('608', '80368C5C'), ('60C', '80368C68'),
        ('610', '804CDCD0'), ('614', '80368C74'), ('618', '80368C80'), ('61C', '80368C8C'),
        ('620', '80368C98'), ('624', '80368CA8'), ('628', '80368CB8'), ('63C', '80368D00'),
        ('640', '80368D0C'), ('644', '80368D18'), ('648', '80368D24'), ('64C', '80368D30'),
        ('670', '80368DAC'), ('674', '80368DBC'), ('680', '80368DE4'), ('684', '80368DF0'),
        ('688', '80368DFC'), ('68C', '80368E08'), ('690', '80368E14'), ('694', '80368E20'),
        ('698', '80368E2C'), ('69C', '80368E38'), ('6A0', '80368E44'), ('6A8', '80368E5C'),
        ('6E0', '80368F0C'), ('6F0', '80368F4C'), ('6F4', '80368F58'),
    ):
        edit(path, f'FE10_PROTO extern p32ret lbl_804CA{word};', f'extern const char lbl_{label}[];')
        edit(path, f's = lbl_804CA{word};', f's = lbl_{label};')


def skill_rows_edits(edit: Edit) -> None:
    path = CHARACTERS / 'fn_800A7528.cpp'
    edit(path, '#include "game/rG_800A3D88/types.h"', '#include "game/rG_800A3D88/types.h"\n' + SKILL_EFFECT)
    edit(path, 'struct Entry14 {\n    const char* name;\n    const char* name2;\n    u8 pad[0xC];\n};',
         'typedef BattleSkillEffect Entry14;')
    edit(path, 'TBL_DATA(e, Entry14, lbl_804CB670);\n    for (i = 0; i < n; i++, e++) {\n'
         '        if (fn_80291188(name, e->name) == 0)',
         'TBL_DATA(e, Entry14, lbl_804CB670);\n    for (i = 0; i < n; i++, e++) {\n'
         '        const char* effect = fe10_resource_name(e->effect);\n'
         '        if (effect && fn_80291188(name, effect) == 0)')
    edit(path, '''Entry14* fn_800A7E34(const char** name) {
    if (name != NULL) {
        int n = Count(lbl_804CB670);
        Entry14* e = (Entry14*)Data(lbl_804CB670);
        for (int i = 0; i < n; i++, e++) {
            if (fn_80291188(e->name2, *name) == 0) {
                return e;
            }
        }
    }
    return NULL;
}''', '''Entry14* fn_800A7E34(const void* skill) {
    if (!skill || !lbl_804CB670) return NULL;
    const char* name = fe10_resource_name(skill);
    if (!name) return NULL;
    const int count = Count(lbl_804CB670);
    Entry14* rows = reinterpret_cast<Entry14*>(Data(lbl_804CB670));
    for (int i = 0; i < count; ++i) {
        const char* candidate = fe10_resource_name(rows[i].skill);
        if (candidate && fn_80291188(candidate, name) == 0) return &rows[i];
    }
    return NULL;
}''')
    edit(path, 'void fn_800A6790(Slot4* s) {\n    if (s->s8 != NULL) {\n'
         '        fn_800E24F8(s->s8);\n    }\n    if (s->sc != NULL) {\n'
         '        fn_800E24F8(s->sc);\n    }\n    if (s->s10 != NULL) {\n'
         '        fn_800E24F8(s->s10);\n    }\n}',
         'void fn_800A6790(const BattleSkillEffect* s) {\n'
         '    const char* const names[] = {fe10_resource_name(s->attack),\n'
         '                                 fe10_resource_name(s->reaction),\n'
         '                                 fe10_resource_name(s->finish)};\n'
         '    for (unsigned i = 0; i < sizeof(names) / sizeof(names[0]); ++i) {\n'
         '        if (names[i]) fn_800E24F8(names[i]);\n    }\n}')
    edit(path, 'void fn_800E24F8(void*);', 'void fn_800E24F8(const char*);')
    edit(path, 'struct Ent18 {\n    u8 pad[4];\n    void* s[5];\n};',
         'struct Ent18 {\n    u8 pad[4];\n    u8 s[5][4];\n};')
    edit(path, 'if (e->s[i] != NULL) {\n                fn_800E24F8(e->s[i]);',
         'if (const char* name = fe10_resource_name(e->s[i])) {\n                fn_800E24F8(name);')

    for name in ('800A6DE4', '800A84A4'):
        path = CHARACTERS / f'fn_{name}.cpp'
        edit(path, 'struct Entry14 {\n    const char* name;\n    const char* name2;\n    u8 pad[0xC];\n};',
             SKILL_EFFECT + '\ntypedef BattleSkillEffect Entry14;')
        edit(path, 'Entry14* fn_800A7E34(const char** name);\n', '')
        edit(path, 'void fn_800A6790(Slot4* s);\n', '')
        edit(path, 'TBL_DATA(e, Entry14, lbl_804CB670);\n    for (i = 0; i < n; i++, e++) {\n'
             '        if (fn_80291188(name, e->name) == 0)',
             'TBL_DATA(e, Entry14, lbl_804CB670);\n    for (i = 0; i < n; i++, e++) {\n'
             '        const char* effect = fe10_resource_name(e->effect);\n'
             '        if (effect && fn_80291188(name, effect) == 0)')

    path = CHARACTERS / 'fn_800AAFAC.cpp'
    edit(path, '''void* fn_800A7D44(const char*);
void* fn_800A7E34(const char*);
const char* fn_801CFF0C(Sc*, int);
struct Fx { u8 p[8]; void* m8; };
void fn_800A6790(Fx*);''', SKILL_EFFECT + '\nvoid* fn_801CFF0C(Sc*, int);')
    edit(path, 'static inline Fx* FindFx', 'static inline BattleSkillEffect* FindFx')
    edit(path, '(Fx*)fn_800A7D44', 'fn_800A7D44')
    edit(path, '(Fx*)fn_800A7E34', 'fn_800A7E34')
    edit(path, 'Fx* f = FindFx', 'BattleSkillEffect* f = FindFx')
    edit(path, 'void* r = f->m8;', 'const char* r = fe10_resource_name(f->attack);')
    edit(path, '''struct ExI { u8 p[0xC]; u8 mC; u8 p0d[0x98-0xD]; void* m98; void* m9c; };
struct Ex { u8 p[0x30]; ExI* m30; };
Ex* fn_800E3A10(void*, Bat*);
Ex* fn_800E3810(void*, Bat*);
f32 fn_800A84A4(const char*);
void fn_800AAE94(Ex*);
void fn_800AAF20(Ex*);
void fn_800E4904(Ex*, int, Ch*);''',
         '''#include "native_model_parameters.h"
ModelProc* fn_800E3A10(const char*, void*);
ModelProc* fn_800E3810(const char*, void*);
f32 fn_800A84A4(const char*);
void fn_800AAE94(ModelProc*);
void fn_800AAF20(ModelProc*);''')
    edit(path, 'Ex* e = NULL;', 'ModelProc* e = NULL;')
    edit(path, '''            e->m30->m98 = (void*)fn_800AAE94;
            e->m30->m9c = (void*)fn_800AAF20;
            fn_800E4904(e, 0, c);
            e->m30->mC = t;''', '''            fe10_native_model_set_pointer(e, 0, c);
            fe10_native_set_battle_effect_callbacks(e, t, fn_800AAE94, fn_800AAF20);''')

    path = CHARACTERS / 'fn_800AADBC.cpp'
    edit(path, '''void fn_800E48C8(PA*, Vec*);
f32 fn_8001E064(s16);
void fn_800E49AC(PA*, f32);
void fn_800AAE94(PA* p) {
    Chr* c = (Chr*)fe10_native_model_pointer(p, 0);
    if (p->m30->c4->m8 & 0x80)''', '''struct ModelProc;
u16 fe10_native_model_definition_flags(ModelProc*);
void fn_800E48C8(ModelProc*, const Vec*);
f32 fn_8001E064(s16);
void fn_800E49AC(ModelProc*, f32);
void fn_800AAE94(ModelProc* p) {
    Chr* c = static_cast<Chr*>(fe10_native_model_pointer(p, 0));
    if (c && (fe10_native_model_definition_flags(p) & 0x80))''')
    edit(path, '''void fn_800AAF20(PA* p) {
    Chr* c = (Chr*)fe10_native_model_pointer(p, 0);
    if (!(p->m30->c4->m8 & 0x80))''', '''void fn_800AAF20(ModelProc* p) {
    Chr* c = static_cast<Chr*>(fe10_native_model_pointer(p, 0));
    if (c && !(fe10_native_model_definition_flags(p) & 0x80))''')

    path = CHARACTERS / 'fn_800B8810.cpp'
    edit(path, 'struct Fxc { u8 p[0xC]; const char* mC; };', SKILL_EFFECT)
    edit(path, 'const char* fn_801CFF0C(Sb*, int);\nFxc* fn_800A7E34(const char*);',
         'void* fn_801CFF0C(Sb*, int);')
    edit(path, 'Fxc* f = fn_800A7E34(', 'BattleSkillEffect* f = fn_800A7E34(')
    edit(path, 'if (f != NULL && f->mC != NULL) return f->mC;',
         'const char* reaction = f ? fe10_resource_name(f->reaction) : NULL;\n'
         '        if (reaction) return reaction;')

    path = CHARACTERS / 'fn_800B33F4.cpp'
    edit(path, 'const char* fn_801CFF0C(void*, int);\n'
         'struct Fx10 { u8 p[0x10]; int m10; };\nFx10* fn_800A7E34(const char*);',
         SKILL_EFFECT + '\nvoid* fn_801CFF0C(void*, int);')
    edit(path, '#if TARGET_PC\nFE10_PROTO p32ret fn_800C0A50(Eff*);\n'
         '#else\nint fn_800C0A50(Eff*);\n#endif\nint fn_800BBB1C(ChrE* c, void* s)',
         'void* fn_800C0A50(Eff*);\nvoid* fn_800BBB1C(ChrE* c, void* s)')
    edit(path, 'Fx10* f = fn_800A7E34(fn_801CFF0C(s, fn_801CFA90(s)));\n'
         '        if (f != NULL && f->m10 != 0) return f->m10;',
         'BattleSkillEffect* f = fn_800A7E34(fn_801CFF0C(s, fn_801CFA90(s)));\n'
         '        const char* finish = f ? fe10_resource_name(f->finish) : NULL;\n'
         '        if (finish) return const_cast<char*>(finish);')


def skill_effect_spawn_edits(edit: Edit) -> None:
    path = CHARACTERS / 'fn_800BB3DC.cpp'
    types = '#include "game/rG_800A3D88/types.h"'
    edit(path, types, types + '\n#include "battle_animation.h"\n' + SKILL_EFFECT)
    edit(path, 'struct ChrU { u8 p[0x30]; void* mdl; u8 p34[0x58 - 0x34]; s16 m58; };\n'
         'struct Ct { u8 p[0xE]; u8 me; };\nstruct Eo { u8 p[0x30]; Ct* m30; };\n'
         'struct EfE { u8 p[8]; void* m8; };', 'typedef BattleAnimationCharacter ChrU;')
    edit(path, '''#if TARGET_PC
FE10_PROTO void * fn_801CFF0C(void*, int);
FE10_PROTO EfE* fn_800A7E34(p32arg);
#else
int fn_801CFF0C(void*, int);
EfE* fn_800A7E34(int);
#endif
Eo* fn_800E3810(void*, ChrU*);''',
         'void* fn_801CFF0C(void*, int);\nModelProc* fn_800E3810(const char*, void*);')
    edit(path, 'void fn_800E48C8(Eo*, Vec*);\nf32 fn_8001E064(int);\nvoid fn_800E49AC(Eo*, f32);',
         'void fn_800E48C8(ModelProc*, const Vec*);\nf32 fn_8001E064(s16);\nvoid fn_800E49AC(ModelProc*, f32);')
    edit(path, '''static inline void* Find(void* ev) {
    if (ev == NULL) return NULL;
    if (fn_801CFB10(ev)) {
        EfE* e = fn_800A7E34(fn_801CFF0C(ev, fn_801CFB10(ev)));
        if (e != NULL && e->m8 != NULL) return e->m8;
    }
    return NULL;
}''', '''static const char* Find(void* ev) {
    if (!ev) return NULL;
    int skill = fn_801CFB10(ev);
    if (!skill) return NULL;
    const BattleSkillEffect* effect = fn_800A7E34(fn_801CFF0C(ev, skill));
    return effect ? fe10_resource_name(effect->attack) : NULL;
}''')
    edit(path, 'void* s = Find(ev);', 'const char* s = Find(ev);')
    edit(path, 'Eo* o = fn_800E3810(s, c);', 'ModelProc* o = fn_800E3810(s, c);')
    edit(path, '        o->m30->me = 3;', '        fe10_native_set_effect_rotation_order(o, 3);')

    path = CHARACTERS / 'fn_800B4000.cpp'
    edit(path, 'struct ChP { u8 p[0x30]; Mdl* mdl; };', 'struct ChP { u8 p[FE10_PROC_PAYLOAD_OFFSET]; Mdl* mdl; };')
    path = GAME / 'rK_800CF8BC/fn_800E1E00.cpp'
    edit(path, 'void fn_800E49AC(ModelProc* p, f32 v) {',
         'void fe10_native_set_effect_rotation_order(ModelProc* p, u8 order) {\n'
         '    p->d->xE = order;\n}\n\n'
         'void fe10_native_set_battle_effect_callbacks(ModelProc* p, u8 variant,\n'
         '                                             void (*spawn)(ModelProc*), void (*update)(ModelProc*)) {\n'
         '    p->d->cb98 = spawn;\n    p->d->cb9C = update;\n    p->d->xC = variant;\n}\n\n'
         'void fn_800E49AC(ModelProc* p, f32 v) {')
