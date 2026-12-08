"""Adapt process callbacks and rendering calls to the native Windows ABI."""

from native_call_overlay import Edit, GAME, automatic


def process_edits(edit: Edit) -> None:
    # These entry points forward an object or parent process, with no integer use of arg0.
    for name in (
        '80023FB8', '80023FEC', '80024024', '80024058', '80043418', '80044180', '800441F0',
        '80044E4C', '80044E88', '80044D38', '80047750', '800477F8', '8004AC84',
        '800496F8', '800497D8', '80089A34', '8008CE58', '8009C460', '8009E328',
        '8009F958', '8009FB28', '800A026C', '800A1140', '800A14C0', '800CDA94',
        '800FED48', '8016589C', '801658A0', '8017C1A8', '8017D7D8', '8017E3B0',
        '8017E9DC', '8017F138', '801C7A04', '801C9718', '801C9B80', '801D34E8',
        '801D3564', '801FBA8C', '80204280', '8020B404', '80234884', '80241BE8',
    ):
        edit(automatic(name), f'fn_{name}(s32 arg0)', f'fn_{name}(void *arg0)')
    edit(automatic('801774DC'), 'fn_801774DC(s32 arg0, s16 arg1)', 'fn_801774DC(void *arg0, s16 arg1)')

    callbacks = GAME / 'rT_80026898/fn_80044530.cpp'
    for name in ('80043418', '80044180', '800441F0'):
        edit(callbacks, f'fn_{name}(ptr32<const void>);', f'fn_{name}(void*);')
    ev = GAME / 'rE_800E5DE4/fn_800EB410.cpp'
    edit(ev, 'FE10_PROTO void fn_800A026C(ptr32<const void>);', 'FE10_PROTO int fn_800A026C(void*);')
    edit(ev, 'fn_801774DC(ptr32<const void>, int a);', 'fn_801774DC(void*, short a);')
    caller = GAME / 'rT_80026898/fn_80048260.cpp'
    edit(caller, 'fn_800A026C(int);', 'fn_800A026C(void*);')
    edit(caller, 'int fn_800D7D74(int);', 'u8 fn_800D7D74(void);')
    # This entry is a Proc callback. Its other callees carry the parent as an opaque token.
    edit(caller, 'fn_80049734(int a)', 'fn_80049734(void* a)')
    edit(caller, 'fn_800D7D74(a) == 0 && fn_800A026C(a)', 'fn_800D7D74() == 0 && fn_800A026C(a)')
    edit(caller, 'fn_8010301C(Unit*, Unit*, int, int, p32arg);',
         'fn_8010301C(Unit*, Unit*, int, int, void*);')

    event_process_edits(edit)

    for name, target in (('8016A278', '80169E30'), ('8016A27C', '80169E30'),
                         ('8016BE00', '8016B90C'), ('8016C604', '8016A4C8')):
        path = automatic(name)
        edit(path, f'FE10_PROTO M2C_UNK fn_{target}', f'FE10_PROTO u32 fn_{target}')
        edit(path, f'void fn_{name}(s32 arg0, s32 arg1, s32 arg2, s32 arg3)',
             f'u32 fn_{name}(void *arg0, s32 arg1, void *arg2, void *arg3)')
        edit(path, f'    fn_{target}(arg0, arg1, arg2, arg3);',
             f'    return fn_{target}(arg0, arg1, arg2, arg3);')


def event_process_edits(edit: Edit) -> None:
    # The C wrappers and C++ runner share the layout. The widened cursor shifts kind and cond.
    include = '#include "event_proc.h"'
    for name in ('8009EEEC', '800A1848', '8009E900', '800A04C8', '800A15F4', '8009F768'):
        edit(GAME / f'rD_8008E3B4/fn_{name}.cpp',
             'typedef int (*EvCond)(u8*);\n'
             'typedef struct EvProc {\n'
             '    u8 pad0[0x30];\n'
             '    u8* cur;     /* 0x30 */\n'
             '    int kind;    /* 0x34 */\n'
             '    EvCond cond; /* 0x38 */\n'
             '} EvProc;', include)
    for name, predicate in (
        ('8009F958', '8009F768'), ('8009FB28', '8009FA1C'), ('800A026C', '8009FFE4'),
        ('800A1140', '800A0F68'), ('800A14C0', '800A1274'),
    ):
        path = automatic(name)
        edit(path, '#include "game/auto/m2c_prelude.h"', '#include "game/auto/m2c_prelude.h"\n' + include)
        edit(path, 's8 *temp_r3;', 'EvProc *temp_r3;')
        edit(path, 'M2C_FIELD(temp_r3, s32 *, 0x34)', 'temp_r3->kind')
        edit(path, 'M2C_FIELD(temp_r3, s32 (**)(s8 *), 0x38)', 'temp_r3->cond')
        if name == '8009FB28':
            edit(path, 's32 fn_8009FA1C();',
                 's32 fn_8009FA1C(void);\n\n'
                 'static int check_event(u8 *event) {\n    (void)event;\n    return fn_8009FA1C();\n}')
            edit(path, 'fn_8009FA1C(var_r31)', 'check_event((u8 *)var_r31)')
            edit(path, 'temp_r3->cond = fn_8009FA1C;', 'temp_r3->cond = check_event;')
        else:
            edit(path, f'fn_{predicate}(var_r31)', f'fn_{predicate}((u8 *)var_r31)')


def rendering_edits(edit: Edit) -> None:
    # fn_80006A64 indexes the texture table with an unsigned integer.
    render = GAME / 'rJ_800799AC/fn_8007DEE4.cpp'
    edit(render, 'fn_80006A64(void* a, void* out, ptr32<const void>);',
         'fn_80006A64(void* a, void* out, u32 index);')
    edit(render, 'fn_8007E374(void* a, void* b, u16 f)', 'fn_8007E374(void* a, u32 index, u16 f)')
    edit(render, 'fn_80006A64(a, &m, b);', 'fn_80006A64(a, &m, index);')
    ev = GAME / 'rE_800E5DE4'
    for name in ('evproc.h', 'fn_800EAD10.c', 'fn_800EAEA4.c', 'fn_800EC0C8.c', 'fn_800ECCCC.c'):
        edit(ev / name, 'fn_8007E374(void*, void *, int);', 'fn_8007E374(void*, u32, u16);')
    for name in ('800C308C', '801AC7AC', '801B6DD0', '801B7554'):
        edit(automatic(name), 'fn_8007E374(void *, void *, unsigned short);',
             'fn_8007E374(void *, unsigned int, unsigned short);')
    for name in ('801B6DD0', '801B7554'):
        edit(automatic(name), f'fn_{name}(s8 *arg0, s32 arg1,', f'fn_{name}(s8 *arg0, void *arg1,')
    # The two pointers at the tail of Title3 are naturally aligned by the C++ writers.
    title = automatic('800C308C')
    edit(title, 'fn_8007E374(M2C_FIELD(arg0, s32 *, 0x40),',
         'fn_8007E374(M2C_FIELD(arg0, void **, 0x48),')
    edit(title, 'M2C_FIELD(arg0, s32 *, 0x3C)', 'M2C_FIELD(arg0, char **, 0x40)')
    edit(title, '(s32) M2C_FIELD(arg0, char **, 0x40) != 0',
         'M2C_FIELD(arg0, char **, 0x40) != NULL')
    owner = GAME / 'rG_800A3D88/fn_800C1220.cpp'
    edit(owner, 'void fn_800C2E84(Title3* t)', 'typedef char Title3TextOffset[__builtin_offsetof(Title3, m3c) == 0x40 ? 1 : -1];\n'
         'typedef char Title3TextureOffset[__builtin_offsetof(Title3, m40) == 0x48 ? 1 : -1];\n\n'
         'void fn_800C2E84(Title3* t)')

    # The camera registration takes layer numbers; these call sites had pointer spellings for them.
    camera = ev / 'fn_800F3360.c'
    edit(camera, 'fn_80010788(int, int, void*, void *);', 'fn_80010788(int, u8, void*, void *);')
    edit(camera, 'fn_800F8030(void* a)', 'fn_800F8030(int layer)')
    edit(camera, 'fn_80010788(a, 0x8F', 'fn_80010788(layer, 0x8F')
    edit(camera, 'fn_80010788(NULL, 0x43', 'fn_80010788(0, 0x43')
    edit(camera, 'fn_80010788((void*)3,', 'fn_80010788(3,')
    for name in ('8012CF28', '8012D280', '8012D3EC'):
        edit(GAME / f'rH_80112B48/fn_{name}.cpp', 'fn_800F8030(p32arg);', 'fn_800F8030(int);')


def animation_call_edits(edit: Edit) -> None:
    ev = GAME / 'rE_800E5DE4'
    # The animation selector is a signed ID, including -1 for the current animation.
    edit(ev / 'fn_801006F0.c', 'fn_80102928(p->unit, (void*)-1,', 'fn_80102928(p->unit, -1,')
    edit(ev / 'fn_80104248.c', 'fn_80102928(p->u, (void*)p->a,', 'fn_80102928(p->u, p->a,')
    edit(ev / 'fn_801021D8.c', 'char* name, int a, int b, int c)', 'char* name, int a, int b, void* c)')
    adapter = automatic('80102C6C')
    edit(adapter, 's8 *arg1, s32 arg2, s32 arg3, s32 arg4', 'char *arg1, s32 arg2, s32 arg3, void *arg4')
    for name in ('fn_800EC0C8.c', 'fn_800EAEA4.c', 'fn_800EAD10.c', 'evproc.h'):
        edit(ev / name, 'fn_80102C6C(void*, char*, int, int, int);',
             'fn_80102C6C(void*, char*, int, int, void*);')
    for folder, name, second in (
        ('rE_800E5DE4', '800EA408', 'const char*'), ('rE_800E5DE4', '800E8F10', 'const char*'),
        ('rL_80133EB4', '8013CCA4', 'const char*'), ('rI_801DD7D4', '801F4148', 'const char*'),
        ('rI_801DD7D4', '801F5A44', 'void*'), ('rI_801DD7D4', '801F7110', 'const char*'),
        ('rI_801DD7D4', '801FAD10', 'char*'),
    ):
        first = 'p32arg' if name == '801FAD10' else 'void*'
        edit(GAME / f'{folder}/fn_{name}.cpp', f'fn_80102C6C({first}, {second}, int, int, int);',
             f'fn_80102C6C({first}, {second}, int, int, void*);')


def callback_edits(edit: Edit) -> None:
    process_edits(edit)
    rendering_edits(edit)
    animation_call_edits(edit)
    # The configuration record starts with a native string pointer.
    settings = automatic('8009C47C')
    edit(settings, 's32 * fn_8006074C();', 'const char *const *fn_8006074C(void *);')
    edit(settings, 'fn_80291188(char *, char *);', 'fn_80291188(const char *, const char *);')
    edit(settings, 'fn_80291188(lbl_804CA0A4,', 'fn_80291188((const char *)lbl_804CA0A4,')

    # The VM context exchanged with the event dispatcher lives at host width.
    vm = GAME / 'rR_80175E5C/fn_801D0EC0.cpp'
    edit(vm, 'p32ret fn_800C3558(void);', 'void* fn_800C3558(void);')
    edit(vm, 'fn_800C3560(p32arg);', 'fn_800C3560(void*);')
    edit(vm, 'int saved = fn_800C3558();', 'void* saved = fn_800C3558();')
    edit(vm, 'fn_800C3560((int)vm);', 'fn_800C3560(vm);')
    edit(vm, 'fn_80076F54((int)name)', 'fn_80076F54(FE10_PTRINT(name))')
