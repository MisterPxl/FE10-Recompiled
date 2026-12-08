"""Adapt native script, army traversal, and resource calls."""

from native_call_overlay import Edit, GAME, automatic


SCRIPT = GAME / 'rD_8008E3B4'
RESOURCE = GAME / 'rG_800A3D88'
TITLE = GAME / 'rR_80175E5C'
ARMY = GAME / 'rH_80112B48/fn_8012D280.cpp'


def remaining_scripts_edits(edit: Edit) -> None:
    event_edits(edit)
    army_edits(edit)
    title_edits(edit)
    rendering_edits(edit)
    stream_edits(edit)
    scene_edits(edit)


def event_edits(edit: Edit) -> None:
    # These are process callbacks. Their first argument is passed by the process engine.
    for name in ('8009C52C', '800A307C', '800A3A1C', '800CD888'):
        edit(automatic(name), f'fn_{name}(s32 arg0)', f'fn_{name}(void *arg0)')
    edit(automatic('800A3B1C'), 'fn_800A3B1C(s32 arg0)', 'fn_800A3B1C(char *arg0)')
    edit(automatic('800A3CA8'), 'fn_800A3CA8(int a)', 'fn_800A3CA8(void *a)')
    edit(automatic('801D3E20'), 's32 temp_r3;', 'void *temp_r3;')

    edit(automatic('8009E8CC'), '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n#include "event_proc.h"')
    edit(automatic('8009E8CC'), 'fn_8009E8CC(s8 *arg0)', 'fn_8009E8CC(EvProc *arg0)')
    edit(automatic('8009E8CC'), 'M2C_FIELD(arg0, s32 *, 0x30) = fn_800C3BC8(0);',
         'arg0->cur = fn_800C3BC8(NULL);')

    edit(SCRIPT / 'fn_80091BAC.c', 'fn_8012EDA0(void* a, int v);', 'fn_8012EDA0(void* a, void* v);')
    compare = automatic('800A0B1C')
    edit(compare, 'int * fn_8009D948(char *, int);', 'char * fn_8009D948(void *, int);')
    edit(compare, 'int * fn_8010B1B4(int);', 'void * fn_8010B1B4(int);')
    for name in ('temp_r28', 'temp_r29', 'temp_r31', 'temp_r3'):
        edit(compare, f'u32 {name};', f'void *{name};')

    # Script status is an integer; use the existing VM register signature.
    for name in ('801D0B20', '801D0BAC', '801D0E68'):
        edit(automatic(name), 'fn_800C3584(void *);', 'fn_800C3584(p32arg);')
    status = RESOURCE / 'fn_800C1220.cpp'
    edit(status, 'extern void* lbl_804CB6B8;', 'extern u32 lbl_804CB6B8;')
    edit(status, 'void* fn_800C357C()', 'int fn_800C357C()')
    edit(status, 'fn_800C3584(void* v)', 'fn_800C3584(p32arg v)')
    edit(status, 'lbl_804CB6B8 = v;', 'lbl_804CB6B8 = (u32)v;')
    for name in ('800A1848', '800A15F4', '800A04C8', '8009E900', '8009CF6C', '80098AB8'):
        edit(SCRIPT / f'fn_{name}.cpp', 'void * fn_800C357C(void);', 'int fn_800C357C(void);')
    for name in ('800A22A8', '8009E328'):
        edit(automatic(name), 'void * fn_800C357C(void);', 'int fn_800C357C(void);')
    edit(automatic('800A22A8'), 'FE10_PTRINT(fn_800C357C())', 'fn_800C357C()')


def army_edits(edit: Edit) -> None:
    # The canonical Unit and Team types account for native pointer widths.
    edit(ARMY, 'Unit* fn_8012D290(int i) {',
         'extern int fn_80291188(const char*, const char*);\n'
         'Unit* fe10_native_army_tail(int army) { return lbl_804CB814[army].tail; }\n'
         'int fe10_native_count_army_names(int army, int useJob, const char* const* names, unsigned count) {\n'
         '    int matches = 0;\n'
         '    for (Unit* unit = fn_8012D280(army); unit; unit = unit->next) {\n'
         '        const char* name = useJob ? (unit->job ? unit->job->name : NULL)\n'
         '                                  : (unit->person ? unit->person->name : NULL);\n'
         '        if (name == NULL) continue;\n'
         '        for (unsigned index = 0; index < count; ++index) {\n'
         '            if (fn_80291188(name, names[index]) == 0) {\n'
         '                ++matches;\n'
         '                break;\n'
         '            }\n'
         '        }\n'
         '    }\n'
         '    return matches;\n'
         '}\n\n'
         'Unit* fn_8012D290(int i) {')
    for name, offsets, use_job in (
        ('8008DDB0', ('D', '18', '23'), 1),
        ('8008DE5C', ('30',), 0),
        ('8008DED4', ('43',), 1),
    ):
        path = automatic(name)
        edit(path, 'extern u8 lbl_803631E0[0x110];\nextern s8 *lbl_804CB814;',
             'extern char lbl_803631E0[0x110];\n'
             'int fe10_native_count_army_names(int, int, const char* const*, unsigned);')
        # Keep the original Wii cursor implementation in the other preprocessing branch.
        signature = f's32 fn_{name}(void) {{'
        keys = ', '.join(f'lbl_803631E0 + 0x{offset}' for offset in offsets)
        edit(path, signature,
             '#if TARGET_PC\n' + signature + '\n'
             f'    const char* names[] = {{ {keys} }};\n'
             f'    return fe10_native_count_army_names(1, {use_job}, names, sizeof(names) / sizeof(*names));\n'
             '}\n#else\nextern s8 *lbl_804CB814;\n' + signature)
        return_counter = 'var_r29' if name == '8008DDB0' else 'var_r30'
        edit(path, f'    return {return_counter};\n}}',
             f'    return {return_counter};\n}}\n#endif')

    title = TITLE / 'fn_801D0A40.cpp'
    edit(title, '#include "game/rR_80175E5C/types.h"',
         '#include "game/rR_80175E5C/types.h"\n#include "game/rH_80112B48/unit.h"')
    edit(title, 'extern void* lbl_804CB814;', 'Unit* fn_8012D280(int);\nUnit* fe10_native_army_tail(int);')
    edit(title, '            u8* next;\n            u32 last = F(lbl_804CB814, u32, 0x3C);\n'
         '            u8* u = F(lbl_804CB814, u8*, 0x40);',
         '            Unit* next;\n            Unit* last = fn_8012D280(5);\n'
         '            Unit* u = fe10_native_army_tail(5);')
    edit(title, '            u32 last;\n            u8* u;\n            u8* next;\n'
         '            last = F(lbl_804CB814, u32, 0x3C);\n'
         '            u = F(lbl_804CB814, u8*, 0x40);',
         '            Unit* next;\n            Unit* last = fn_8012D280(5);\n'
         '            Unit* u = fe10_native_army_tail(5);')
    edit(title, 'next = F(u, u8*, 0xE4);', 'next = u->prev;')
    edit(title, 'fn_8011B77C(u + 0x12C,', 'fn_8011B77C(u->skills,')
    edit(title, 'F(u, int, 0x10C) & 0x100', 'u->flags10C & 0x100')
    edit(title, 'if ((u32)u == last)', 'if (u == last)')


def title_edits(edit: Edit) -> None:
    # These adjacent fields already use four-byte pointer offsets in the title writers.
    for callback, callee in (('801D2C54', '800893AC'), ('801D2D80', '8008939C')):
        edit(automatic(callback), f'fn_{callee}(M2C_FIELD(arg0, s32 *, 0x50));',
             f'fn_{callee}(fe10_native_ptr32_load(arg0 + 0x50));')
    interface = GAME / 'rI_801DD7D4'
    for filename, names in (
        ('fn_802135E0.cpp', ('fn_80216744',)),
        ('fn_8021D0BC.cpp', ('mk5C', 'fn_80221EBC', 'fn_80221F44')),
        ('fn_8021D17C.cpp', ('mk5C', 'fn_80221EBC', 'fn_80221F44')),
    ):
        for name in names:
            edit(interface / filename, f'{name}(int x)', f'{name}(p32arg x)')
    for callback, callee in (('801D3330', '80216744'), ('801D33EC', '80221F44'), ('801D346C', '80221EBC')):
        path = automatic(callback)
        edit(path, f'fn_{callee}(int);' if callback != '801D346C' else f'fn_{callee}(s32);',
             f'fn_{callee}(p32arg);')
        edit(path, f'fn_{callee}(arg0);', f'fn_{callee}(FE10_PTRINT(arg0));')
    edit(automatic('801D346C'), 'fn_801D346C(s32 arg0)', 'fn_801D346C(void *arg0)')
    declarations = GAME / 'rC2_8005259C/decls.h'
    for name in ('80216744', '80221EBC'):
        edit(declarations, f'void fn_{name}(ptr32<const void>);', f'void *fn_{name}(void*);')


def rendering_edits(edit: Edit) -> None:
    anim = RESOURCE / 'fn_800B1B48.cpp'
    edit(anim, 'FE10_PROTO ptr32<void> fn_800A7324(p32arg, int, int);',
         'FE10_PROTO int fn_800A7324(void*, int, int);')
    edit(anim, '        void* r;\n        s = k;', '        int r;\n        s = k;')
    edit(anim, 'if (c->data == NULL) r = NULL;', 'if (c->data == NULL) r = 0;')
    edit(anim, 'else if (id < 0) r = NULL;', 'else if (id < 0) r = 0;')
    edit(anim, 'if (r == NULL) return 0;', 'if (!r) return 0;')
    edit(anim, 'fn_800A7324((int)c->data, s, id)', 'fn_800A7324(c->data, s, id)')
    edit(anim, 'fn_800A7324((int)c->data, k, id) == NULL', '!fn_800A7324(c->data, k, id)')
    edit(anim, 'void fn_800088B0(MdlB*, p32arg);', 'void fn_800088B0(MdlB*, GAnim*);')

    effect = RESOURCE / 'fn_800BA2C8.cpp'
    edit(effect, '        void* cb = NULL;', '        void* cb = NULL;\n        u16 percent = 0;')
    for tag in ('2B', '2C', '2D', '2E'):
        edit(effect, f'bd = (void*)(u16)Val(c, 0x{tag});', f'percent = (u16)Val(c, 0x{tag});')
    edit(effect, 'if (bd == NULL) pct = 1.0f;\n                else pct = (f32)(u32)bd / 100.0f;',
         'pct = percent == 0 ? 1.0f : (f32)percent / 100.0f;')
    effect_slots = RESOURCE / 'fn_800B4744.cpp'
    edit(effect_slots, '#define ADV(q) (q = (ChrE*)((u8*)q + 4))',
         '#define ADV(q) (q = (ChrE*)((u8*)q + sizeof(Eff*)))')
    edit(effect_slots, 'o5 = a << 2; c5 = *(const char**)((u8*)t + o5);',
         'o5 = a * (int)sizeof(Eff*); c5 = t[a];')
    edit(effect_slots, '                    a = (int)((u8*)c + o5);\n'
         '                    if (*(Eff**)(a + 0x3C) != NULL) fn_80081A90(*(Eff**)(a + 0x3C));\n'
         '                    *(Eff**)(a + 0x3C) = NULL;',
         '                    if (c->e[a] != NULL) fn_80081A90(c->e[a]);\n'
         '                    c->e[a] = NULL;')
    edit(effect_slots, '*(Eff**)((u8*)c + o5 + 0x3C) = x5;',
         '*(Eff**)((u8*)c + __builtin_offsetof(ChrE, e) + o5) = x5;')
    edit(effect_slots, 'int s2;', 'p32ret s2;')

    face = RESOURCE / 'fn_800C4EDC.cpp'
    edit(face, 'w = (int)((u8*)cb + (l + ca));', 'w = cb + l + ca;')
    edit(face, '        x = (int)&k;\n        if (f->m48 & 0x4000) { pc = &n; x = (int)pc; }',
         '        const GXC* pa = &k;\n        if (f->m48 & 0x4000) { pc = &n; pa = &n; }')
    edit(face, 'Col(*(const GXC*)x, *pb, *pc, *pd);', 'Col(*pa, *pb, *pc, *pd);')

    # Both process creation sites in the portrait constructor accept a native parent.
    portrait = RESOURCE / 'fn_800C5EA4.cpp'
    edit(portrait, 'Fc* fn_80081050(void*, int);', 'Fc* fn_80081050(void*, p32arg);')
    for context in ('803827F8', '80382814'):
        edit(portrait, f'fn_80081050(lbl_{context}, (int)f)', f'fn_80081050(lbl_{context}, FE10_PTRINT(f))')

    # Match the native C++ fade payload, where the texture object follows a full-width buffer.
    grab = automatic('800C92CC')
    edit(grab, 'M2C_UNK DCInvalidateRange();', 'void DCInvalidateRange(void *, u32);')
    edit(grab, 'void fn_800C92CC(s8 *arg0) {',
         'typedef struct ScreenCapture {\n'
         '    unsigned char pad[0x30], mode, pad31[3];\n'
         '    short tick;\n'
         '    unsigned char pad36[2];\n'
         '    float from, to;\n'
         '    unsigned char pad40[8];\n'
         '    void *buffer;\n'
         '    unsigned int texture[8];\n'
         '} ScreenCapture;\n'
         'typedef struct ScreenCaptureLink { unsigned char pad[0x54]; ScreenCapture *capture; } ScreenCaptureLink;\n\n'
         'void fn_800C92CC(ScreenCapture *arg0) {')
    edit(grab, 'M2C_FIELD(arg0, s32 *, 0x48)', 'arg0->buffer')
    edit(grab, '(s32) arg0->buffer == 0', 'arg0->buffer == NULL')
    edit(grab, 'arg0 + 0x4C', 'arg0->texture')
    edit(grab, 'arg0->texture, 0, 0, 0, 0, 0, lbl_804CD5A0, lbl_804CD5A0, lbl_804CD5A0',
         'arg0->texture, 0, 0, lbl_804CD5A0, lbl_804CD5A0, lbl_804CD5A0, 0, 0, 0')
    edit(grab, 'M2C_FIELD(fn_80081050(lbl_803829A0, (void *)FE10_PTRINT(6)), s8 **, 0x54) = arg0;',
         'ScreenCaptureLink *link = fn_80081050(lbl_803829A0, (void *)FE10_PTRINT(6));\n'
         '    link->capture = arg0;')
    for field, offset in (('from', '38'), ('to', '3C')):
        edit(grab, f'M2C_FIELD(arg0, f32 *, 0x{offset})', f'arg0->{field}')
    edit(grab, 'M2C_FIELD(arg0, s16 *, 0x34)', 'arg0->tick')
    edit(grab, 'M2C_FIELD(arg0, s8 *, 0x30)', 'arg0->mode')


def stream_edits(edit: Edit) -> None:
    # The stream owner stores the cursor directly after the base pointer.
    read = automatic('8008A3D8')
    edit(read, 's32 strlen();', '__SIZE_TYPE__ strlen(const char*);')
    edit(read, 's32\n#if TARGET_PC\n*\n#endif\nfn_8008A3D8(',
         '#if TARGET_PC\nchar *\n#else\ns32\n#endif\nfn_8008A3D8(')
    edit(read, 's8 *arg0, s8 *arg1, s32 arg2', 's8 *arg0, char *arg1, s32 arg2')
    edit(read, 'u8 *temp_r30;', 'const char *temp_r30;')
    edit(read, '    temp_r30 = M2C_FIELD(arg0, s32 *, 4);',
         '#if TARGET_PC\n'
         '    char **cursor = (char **)(arg0 + sizeof(void *));\n'
         '    temp_r30 = *cursor;\n#else\n'
         '    temp_r30 = M2C_FIELD(arg0, s32 *, 4);\n#endif')
    edit(read, '    M2C_FIELD(arg0, s32 *, 4) = (s32) (temp_r31 + M2C_FIELD(arg0, s32 *, 4) + 1);',
         '#if TARGET_PC\n    *cursor += temp_r31 + 1;\n#else\n'
         '    M2C_FIELD(arg0, s32 *, 4) = (s32) (temp_r31 + M2C_FIELD(arg0, s32 *, 4) + 1);\n#endif')
    write = automatic('8008A6CC')
    edit(write, 'void fn_8008A6CC(s8 *arg0, s32 arg1, s32 arg2) {',
         '#if TARGET_PC\n'
         'void fn_8008A6CC(s8 *arg0, s32 arg1, const void* arg2) {\n'
         '    char **cursor = (char **)(arg0 + sizeof(void *));\n'
         '    fn_802910CC(*cursor, arg2, arg1);\n'
         '    *cursor += arg1;\n'
         '}\n#else\nvoid fn_8008A6CC(s8 *arg0, s32 arg1, s32 arg2) {')
    edit(write, ' + arg1);\n}', ' + arg1);\n}\n#endif')
    for path in (read, write):
        edit(path, 'fn_802910CC(char *, char *, unsigned int);', 'fn_802910CC(char *, const char *, unsigned int);')
    edit(GAME / 'rC2_8005259C/fn_80062AE8.cpp',
         'fn_8008A6CC(void* s, int n, ptr32<const void>);', 'fn_8008A6CC(void* s, int n, const void* p);')


def scene_edits(edit: Edit) -> None:
    # Mirror the scene prefix used by the typed C++ implementation of this callback.
    scene = automatic('800AE774')
    edit(scene, '#pragma use_lmw_stmw on', '#pragma use_lmw_stmw on\ntypedef struct ScenePrefix ScenePrefix;')
    edit(scene, 'extern u8 lbl_803C8E80[0x1648];',
         'struct ScenePrefix {\n'
         '    u8 pad[0x3F0];\n'
         '    void *firstUnit;\n'
         '    u8 firstUnitTail[0x890 - 0x3F4];\n'
         '    void *secondUnit;\n'
         '    u8 secondUnitTail[0x15EC - 0x894];\n'
         '    u32 flags;\n'
         '};\n'
         'extern ScenePrefix lbl_803C8E80;')
    edit(scene, 'char * fn_8002C590(char *);', 'u8 *fn_8002C590(ScenePrefix *);')
    edit(scene, 'char * fn_8002C738(char *);', 'u8 *fn_8002C738(ScenePrefix *);')
    edit(scene, 'u32 *temp_r3;', 'u8 *temp_r3;')
    edit(scene, 's32 *temp_r3_2;', 'u8 *temp_r3_2;')
    for local in ('temp_r31', 'temp_r30_2', 'temp_r30_3'):
        edit(scene, f's32 {local};' if local != 'temp_r30_3' else f'u32 {local};', f'void *{local};')
    edit(scene, 'fn_8010301C(void *, void *, int, int, void *);',
         'fn_8010301C(void *, void *, int, int, p32arg);')
    for name in ('8002BCC4', '8002C590', '8002C738'):
        edit(scene, f'fn_{name}(lbl_803C8E80)', f'fn_{name}(&lbl_803C8E80)')
    edit(scene, 'M2C_FIELD(lbl_803C8E80, s32 *, 0x3F0)', 'lbl_803C8E80.firstUnit')
    edit(scene, 'M2C_FIELD(lbl_803C8E80, s32 *, 0x890)', 'lbl_803C8E80.secondUnit')
    edit(scene, 'M2C_FIELD(lbl_803C8E80, s32 *, 0x15EC)', 'lbl_803C8E80.flags')
    edit(scene, 'M2C_FIELD(temp_r3_2, s32 *, 0x3F0)', 'M2C_FIELD(temp_r3_2, void **, 0x3F0)')

    # The effect name returned by fn_800B7468 travels as a native string to fn_800AE8F4.
    scene_setup = automatic('800AA1E4')
    edit(scene_setup, 'int * fn_8017C218(int, void *);', 's8 * fn_8017C218(int, void *);')
    edit(scene_setup, 'fn_800AA1E4(s8 *arg0, s32 arg1)', 'fn_800AA1E4(s8 *arg0, char *arg1)')
    edit(RESOURCE / 'fn_800AB1D0.cpp', 'fn_800AA1E4(Battle*, ptr32<const void>);',
         'fn_800AA1E4(Battle*, void*);')
    edit(RESOURCE / 'fn_800ABAE4.cpp', 'fn_800AA1E4(Bat*, int);', 'fn_800AA1E4(Bat*, void*);')
