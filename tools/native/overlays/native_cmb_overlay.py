"""Use the Wii CMB layout for script data and native addresses for registered callbacks."""

from native_call_overlay import Edit, GAME, automatic


RESOURCE = GAME / 'rG_800A3D88'
SCRIPT = GAME / 'rD_8008E3B4'
INTERPRETER = GAME / 'rR_80175E5C/fn_801D0EC0.cpp'
FRAME = GAME / 'rF_8017F400/fn_801D0D58.cpp'
FORMAT_HEADER = '#include "cmb_format.h"'
VM_HEADER = '#include "cmb_vm.h"'


OLD_FORMAT = '''struct CmbCmd {
    const char* name;
    const char* name2;
    struct CmbFile* file;
    s8 mc;
    u8 md;
    s8 me;
    u8 pad_f;
    s16 m10;
    u16 m12;
    u16 args[1];
};

struct CmbFile {
    char magic[4];
    char title[0x18];
    CmbFile* next;
    u16 m20;
    u16 m22;
    u32 m24;
    CmbCmd** cmds;
};'''

OLD_VM = '''struct VM {
    int* stackBase;
    int s04;
    u8* fn;
    u8* pc;
    int globalsTop;
    int* locals;
    int* sp;
    s8 halt;
    s8 argc;
    u8 s1E;
    s8 s1F;

};'''

OLD_THREAD = '''typedef struct ScriptProc {
    u8 pad0[0x30];
    u8 ctx[0xc];   /* 0x30: script context */
    int running;   /* 0x3C */
    u8 pad40[0x10];
    void* self;    /* 0x50 */
    void* stack;   /* 0x54 */
} ScriptProc;'''


def cmb_edits(edit: Edit) -> None:
    loader_edits(edit)
    interpreter_edits(edit)
    event_readers(edit)
    command_arguments(edit)
    vm_contexts(edit)
    container_commands(edit)


def loader_edits(edit: Edit) -> None:
    relocator = RESOURCE / 'fn_800C358C.c'
    edit(relocator, 'void fn_800C358C(char *data, int swapped) {',
         '#if TARGET_PC\n#include "cmb_loader.inc"\n#else\nvoid fn_800C358C(char *data, int swapped) {')
    edit(relocator, 'if (*(int *)(entry + 4)) *(int *)(entry + 4) += (int)data;\n    }\n}',
         'if (*(int *)(entry + 4)) *(int *)(entry + 4) += (int)data;\n    }\n}\n#endif')

    loader = RESOURCE / 'fn_800C358C.cpp'
    unregister = RESOURCE / 'fn_800C3974.cpp'
    register = RESOURCE / 'fn_800C3C3C.cpp'
    for path in (loader, unregister, register):
        edit(path, OLD_FORMAT, FORMAT_HEADER)
        edit(path, 'extern CmbCmd* lbl_804CB6B0;', 'extern Fe10CmbNativeCommand* lbl_804CB6B0;')
        edit(path, 'extern void* lbl_804CB6A8;', 'extern int* lbl_804CB6A8;')
        edit(path, 'void fn_800C358C(CmbFile*, int);', 'int fn_800C358C(char*, int);')
    for path in (loader, unregister, register):
        edit(path, 'CmbCmd* c = f->cmds[i];', 'CmbCmd* c = fe10_cmb_command_at(f, i);')
        edit(path, 'if (c->name != NULL) {\n            fn_80077174(c->name);',
             'if (const char* name = fe10_cmb_name(c)) {\n            fn_80077174(name);')

    edit(loader, 'lbl_804CB6A8 = fn_80079940(a * 4, 0x40);',
         'lbl_804CB6A8 = (int*)fn_80079940(a * sizeof(int), 0x40);')
    edit(loader, 'BOOL fn_800C3784(u32 a, int b) {',
         'BOOL fn_800C3784(u32 a, int b) {\n'
         '    if (a > 0xffff || b < 0 || b > 0x7fff) {\n        lbl_804CB6B8 = 4;\n        return 0;\n    }')
    edit(loader, 'u32 sz = b * 16;\n    lbl_804CB6B0 = (CmbCmd*)fn_80079940(sz, 0x40);\n'
         '    fn_8017F44C(lbl_804CB6B0, 0, sz);',
         'u32 sz = b * sizeof(Fe10CmbNativeCommand);\n'
         '    lbl_804CB6B0 = (Fe10CmbNativeCommand*)fn_80079940(sz, 0x40);')
    edit(loader, '    return 1;\n}\n\nBOOL fn_800C3840',
         '    fn_8017F44C(lbl_804CB6B0, 0, sz);\n    return 1;\n}\n\nBOOL fn_800C3840')
    edit(loader, '''    u32 flag = (fn_8023F7B8(name) >> 22) & 1;
    CmbFile* f = fn_8023F1A4(name, mode);
    if (flag == 0) {
        u8* p = (u8*)f;
        Swap32(p + 0x18);
        Swap32(p + 0x1C);
        Swap16(p + 0x22);
        Swap32(p + 0x24);
        Swap32(p + 0x28);
    }
    lbl_804CB6B8 = 0;
    CmbFile* h = lbl_804CB6A0;
    if (h == NULL) {
        lbl_804CB6A0 = f;
    } else {
        CmbFile* n;
        while ((n = h->next) != NULL) {
            h = n;
        }
        h->next = f;
    }
    fn_800C358C(f, flag);''', '''    int relocated = (fn_8023F7B8(name) >> 22) & 1;
    CmbFile* f = fn_8023F1A4(name, mode);
    lbl_804CB6B8 = 0;
    if (!f) {
        lbl_804CB6B8 = 8;
        return 0;
    }
    CmbFile* tail = NULL;
    for (CmbFile* file = lbl_804CB6A0; file; file = fe10_cmb_next(file)) {
        if (file == f) {
            fn_8023F1A8(f);
            return 1;
        }
        tail = file;
    }
    if (!fn_800C358C((char*)f, relocated)) {
        fn_8023F1A8(f);
        return 0;
    }
    fe10_cmb_set_next(f, NULL);
    if (tail)
        fe10_cmb_set_next(tail, f);
    else
        lbl_804CB6A0 = f;''')
    edit(loader, 'f = f->next', 'f = fe10_cmb_next(f)')
    edit(loader, 'if (c->name != NULL) {\n                    fn_80076D48(c->name, c);',
         'if (const char* name = fe10_cmb_name(c)) {\n                    fn_80076D48(name, c);')
    edit(loader, 'f->magic[', 'f[')
    edit(loader, 'while ((n = f->next) != NULL) {', 'while (f && (n = fe10_cmb_next(f)) != NULL) {')
    edit(loader, 'fn_80291188(f->title, name)', 'fn_80291188((const char*)f + 4, name)')
    edit(loader, '''    if (c == NULL) {
        return lbl_804CB6A0->cmds[0];
    }
    CmbFile* f = c->file;
    CmbCmd* n = f->cmds[c->m10 + 1];
    if (n != NULL) {
        return n;
    }
    for (f = fe10_cmb_next(f); f != NULL; f = fe10_cmb_next(f)) {
        if (f[3] != 'S') {
            break;
        }
    }
    if (f == NULL) {
        return NULL;
    }
    return f->cmds[0];''', '''    CmbFile* file = lbl_804CB6A0;
    if (c != NULL) {
        file = fe10_cmb_owner(c);
        unsigned int next = fe10_cmb_host16(c + FE10_CMB_INDEX) + 1u;
        if (file[3] != 'S') {
            if (CmbCmd* command = fe10_cmb_command_at(file, next))
                return command;
        }
        file = fe10_cmb_next(file);
    }
    for (; file; file = fe10_cmb_next(file)) {
        if (file[3] != 'S') {
            if (CmbCmd* command = fe10_cmb_command_at(file, 0))
                return command;
        }
    }
    return NULL;''')

    edit(unregister, 'while ((n = f->next) != NULL)', 'while (f && (n = fe10_cmb_next(f)) != NULL)')
    edit(unregister, 'lbl_804CB6A6 -= f->m22;',
         'lbl_804CB6A6 -= fe10_cmb_host16(f + FE10_CMB_GLOBAL_COUNT);')
    edit(unregister, 'while ((m = h->next) != f)', 'while ((m = fe10_cmb_next(h)) != f)')
    edit(unregister, '        h->next = NULL;\n    }',
         '        fe10_cmb_set_next(h, NULL);\n    } else {\n        lbl_804CB6A0 = NULL;\n    }')

    edit(register, '''static inline CmbCmd* Find(CmbCmd* base, int n) {
    CmbCmd* t = base;
    int i;
    CmbCmd* e = NULL;
    for (i = 0; i < n; t = (CmbCmd*)((u8*)t + 16), i++) {
        if (t->name == NULL) {
            e = (CmbCmd*)((u8*)base + i * 16);
            break;
        }
    }
    return e;
}
BOOL fn_800C3C3C(const char* name, void* func, u8 nargs) {
    int n = lbl_804CB6AC;
    CmbCmd* e = Find(lbl_804CB6B0, n);
    s16 k = ++lbl_804CB6AE;
    if (e == NULL || k > n) {
        lbl_804CB6B8 = 9;
        return 0;
    }
    e->name = name;
    e->name2 = (const char*)func;
    e->file = NULL;
    e->md = nargs;
    e->mc = 0;
    fn_80076D48(name, e);
    return 1;
}''', '''BOOL fn_800C3C3C(const char* name, void* function, int arguments) {
    if (!name || !function || arguments < 0 || arguments > 9 || lbl_804CB6AE >= lbl_804CB6AC) {
        lbl_804CB6B8 = 9;
        return 0;
    }
    Fe10CmbNativeCommand* command = &lbl_804CB6B0[lbl_804CB6AE++];
    command->name = name;
    command->function = function;
    command->arguments = arguments;
    fn_80076D48(name, (CmbCmd*)command);
    return 1;
}''')


def interpreter_edits(edit: Edit) -> None:
    for path in (INTERPRETER, FRAME):
        edit(path, '#define STRBASE F(F(vm->fn, u8*, 8), int, 0x24)', FORMAT_HEADER)
        edit(path, OLD_VM, VM_HEADER)
    vm = INTERPRETER
    edit(vm, '{ int k = Fetch8(); Push(STRBASE + k); }',
         '{ int k = Fetch8(); Push(addressWord(fe10_cmb_strings(vm->fn) + k)); }')
    edit(vm, 'Push(STRBASE + Fetch16());', 'Push(addressWord(fe10_cmb_strings(vm->fn) + Fetch16()));')
    edit(vm, 'Push(STRBASE + v);', 'Push(addressWord(fe10_cmb_strings(vm->fn) + v));')
    edit(vm, 'char* b = (char*)Pop();', 'const char* b = (const char*)fe10_p32((u32)Pop());')
    edit(vm, 'char* a = (char*)Pop();', 'const char* a = (const char*)fe10_p32((u32)Pop());')
    edit(vm, 'fn_801D0D58(vm, ((u8**)F(F(vm->fn, u8*, 8), int, 0x28))[i]);',
         'fn_801D0D58(vm, fe10_cmb_command_at(fe10_cmb_owner(vm->fn), i));')
    edit(vm, 'u8* e = fn_80076F54(STRBASE + Fetch16());',
         'u8* e = fn_80076F54(FE10_PTRINT(fe10_cmb_strings(vm->fn) + Fetch16()));')
    edit(vm, 'F(e, int, 8) == 0', 'nativeCommand(e) != NULL')
    edit(vm, 'int n = F(vm->fn, s16, 0x12) * 4;',
         'int n = fe10_cmb_host16(vm->fn + FE10_CMB_LOCAL_COUNT);')
    edit(vm, 'vm->sp = (int*)((u8*)vm->locals + n) + 3;', 'vm->sp = vm->locals.get() + n + 3;')
    edit(vm, 'vm->sp = (int*)((u8*)vm->sp - n);', 'vm->sp -= n;')
    edit(vm, 'void fn_801D20D4(VM*, u8*);',
         'void fn_801D20D4(VM*, u8*);\nextern Fe10CmbNativeCommand* lbl_804CB6B0;\nextern s16 lbl_804CB6AE;\n\n'
         'static inline const Fe10CmbNativeCommand* nativeCommand(const void* address) {\n'
         '    return fe10_cmb_native_command(address, lbl_804CB6B0, lbl_804CB6AE);\n'
         '}')
    edit(vm, '((int (*) T)F(fn, void*, 4)) args', '((int (*) T)command->function) args')
    edit(vm, 'void fn_801D20D4(VM* vm, u8* fn) {\n    void* saved',
         'void fn_801D20D4(VM* vm, u8* fn) {\n'
         '    const Fe10CmbNativeCommand* command = nativeCommand(fn);\n'
         '    if (!command) return;\n    void* saved')
    edit(vm, '(s8)F(fn, u8, 0xD)', 'command->arguments')
    edit(vm, 'u8* e = fn_80076F54(FE10_PTRINT(name));',
         'u8* e = name ? fn_80076F54(FE10_PTRINT(name)) : NULL;')
    edit(vm, 'vm->sp = s + n;', 'vm->sp = s - n;')

    edit(FRAME, 'int n = F(fn, s16, 0x12);', 'int n = fe10_cmb_host16(fn + FE10_CMB_LOCAL_COUNT);')
    edit(FRAME, '(s8)F(fn, u8, 0xD)', '(s8)fn[FE10_CMB_ARGUMENT_COUNT]')
    edit(FRAME, 'F(fn, s16, 0x12)', 'n')
    edit(FRAME, 'vm->pc = F(fn, u8*, 4);', 'vm->pc = fe10_cmb_code(fn);')
    edit(FRAME, 'F(F(fn, u8*, 8), u16, 0x20)',
         'fe10_cmb_host16(fe10_cmb_owner(fn) + FE10_CMB_GLOBAL_BASE)')


def event_readers(edit: Edit) -> None:
    lookup = automatic('8009D948')
    edit(lookup, '#include "game/auto/m2c_prelude.h"',
         '#include "game/auto/m2c_prelude.h"\n' + FORMAT_HEADER)
    edit(lookup, 's32\n#if TARGET_PC\n*\n#endif\nfn_8009D948(s8 *arg0, s32 arg1)',
         '#if TARGET_PC\nchar *\n#else\ns32\n#endif\nfn_8009D948(void *arg0, s32 arg1)')
    edit(lookup, 'return (s8 *)M2C_FIELD(M2C_FIELD(arg0, s8 **, 8), s32 *, 0x24) + arg1;',
         'return fe10_cmb_strings((CmbCmd*)arg0) + arg1;')
    for name in ('8009CF6C', '8009DBE4', '8009E900'):
        path = SCRIPT / f'fn_{name}.cpp'
        include = '#include "game/rD_8008E3B4/evflags.h"' if name == '8009DBE4' else '#include "game/rD_8008E3B4/types.h"'
        edit(path, include, include + '\n' + FORMAT_HEADER)
        if name == '8009CF6C':
            edit(path, 'p = *(u8**)(obj + 4);', 'p = fe10_cmb_code(obj);')
            edit(path, '*(char**)(*(u8**)(obj + 8) + 0x24)', 'fe10_cmb_strings(obj)')
        if name != '8009E900':
            edit(path, '*(char**)(*(u8**)(p + 8) + 0x24)', 'fe10_cmb_strings(p)')
        else:
            edit(path, '(*(u8**)(s + 8))[3]', 'fe10_cmb_owner(s)[3]')


def command_arguments(edit: Edit) -> None:
    # These entry points take VM words. Only arguments passed to pointer APIs are decoded.
    commands = SCRIPT / 'fn_8008E3B4.c'
    for callee in ('80062318', '8006234C'):
        edit(commands, f'fn_{callee}(&lbl_803CAB38, a, b);',
             f'fn_{callee}(&lbl_803CAB38, a, fe10_p32((u32)b));')
    for old in (
        'func(unit, v);',
        'fn_8012A440(unit, v);',
        'fn_80110BFC(&((UnitItem*)(unit + 0x1bc))[slot], v);',
        'fn_80110BFC(&item, v);',
        'fn_8011AEA0(unit + 0x12c, v, 2, 0);',
    ):
        edit(commands, old, old.replace(', v', ', fe10_p32((u32)v)'))

    count = automatic('8008DD3C')
    edit(count, 's32 fn_8008DD3C(s32 arg0) {',
         'int fe10_native_count_army_names(int, int, const char* const*, unsigned);\n'
         's32 fn_8008DD3C(s32 arg0) {\n'
         '    const char* key = fe10_p32((u32)arg0);\n'
         '    return key ? fe10_native_count_army_names(1, 0, &key, 1) : 0;\n'
         '}\n#if !TARGET_PC\ns32 fn_8008DD3C(s32 arg0) {')
    edit(count, '    return var_r31;\n}', '    return var_r31;\n}\n#endif')

    for name, old, replacement in (
        ('8009AC94', 'fn_80245368(fn_8024BC94(), a)', 'fn_80245368(fn_8024BC94(), fe10_p32((u32)a))'),
        ('8009ACC8', 'fn_8026D02C(&sp8, arg0)', 'fn_8026D02C(sp8, fe10_p32((u32)arg0))'),
        ('800A2A48', 'fn_8014C148(arg0)', 'fn_8014C148(fe10_p32((u32)arg0))'),
        ('800A2A48', 'fn_8014BED4(arg0, 0)', 'fn_8014BED4(fe10_p32((u32)arg0), 0)'),
        ('800A2B50', 'fn_80075D78(arg0)', 'fn_80075D78(fe10_p32((u32)arg0))'),
        ('800A2B74', 'fn_8023F4EC(arg0)', 'fn_8023F4EC(fe10_p32((u32)arg0))'),
    ):
        edit(automatic(name), old, replacement)
    lookup = automatic('8009ACC8')
    edit(lookup, 'M2C_UNK sp8;', 'void *sp8[2];')
    edit(lookup, 'fn_8026D01C(&sp8, temp_r3_2 + 0x70);', 'fn_8026D01C(sp8, (u8 *)temp_r3_2 + 0x70);')
    edit(lookup, 's8 *temp_r3;', 'u8 *temp_r3;')
    edit(lookup, 'return *temp_r3;', 'return (s8)*temp_r3;')


def vm_contexts(edit: Edit) -> None:
    startup = SCRIPT / 'fn_8009CF6C.cpp'
    edit(startup, '''static u8 sCtx0[0x24];
static u8 sCtx1[0x24];
static u8 sCtx2[0x24];''', '''static u8 sCtx0[0x24] __attribute__((aligned(4)));
u8 lbl_803E5064[0x24] __attribute__((aligned(4)));
u8 lbl_803E5088[0x28] __attribute__((aligned(4)));''')
    for original, symbol in (('sCtx1', 'lbl_803E5064'), ('sCtx2', 'lbl_803E5088')):
        edit(startup, f'fn_801D0B20({original},', f'fn_801D0B20({symbol},')
    edit(startup, 'fn_800C3568(sCtx2);', 'fn_800C3568(lbl_803E5088);')
    edit(startup, 'void fn_801D0B20(void* ctx, int n);', 'int fn_801D0B20(void* ctx, int n);')

    # The event process reference follows the compact VM in the existing format.
    for name, value in (('8009CF6C', 'p'), ('8009E900', 'p'), ('800A04C8', 'proc')):
        edit(SCRIPT / f'fn_{name}.cpp', f'*(void**)(fn_800C3558() + 0x20) = {value};',
             f'fe10_native_ptr32_store(fn_800C3558() + 0x20, {value});')
    edit(SCRIPT / 'fn_8009E900.cpp', '*(u32*)(fn_800C3558() + 0x20) = z;',
         'fe10_native_ptr32_store(fn_800C3558() + 0x20, NULL);')
    edit(GAME / 'rK_800CF8BC/fn_800D7D74.cpp', '*(void**)(fn_800C3558() + 0x20)',
         'fe10_native_ptr32_load(fn_800C3558() + 0x20)')

    m2c = '#include "game/auto/m2c_prelude.h"'
    for symbol in ('801D0B20', '801D0BAC', '801D0C48', '801D0E18'):
        edit(automatic(symbol), m2c, m2c + '\n' + VM_HEADER)
    allocate = automatic('801D0B20')
    edit(allocate, '''s32 fn_801D0B20(s8 *arg0, s32 arg1) {
    s32 temp_r3;

    fn_800C3584(0);
    temp_r3 = fn_80079940(arg1 * 4, 0x40);
    M2C_FIELD(arg0, s32 *, 0) = temp_r3;
    M2C_FIELD(arg0, s32 *, 4) = arg1;
    if (temp_r3 == 0) {
        fn_800C3584(4);
        return 0;
    }
    M2C_FIELD(arg0, s32 *, 0x18) = temp_r3;
    M2C_FIELD(arg0, s32 *, 0x10) = 0;
    M2C_FIELD(arg0, s32 *, 0x14) = 0;
    M2C_FIELD(arg0, s32 *, 0xC) = 0;
    M2C_FIELD(arg0, s32 *, 8) = 0;
    M2C_FIELD(arg0, s8 *, 0x1C) = 0;
    M2C_FIELD(arg0, s8 *, 0x1D) = 0;
    return 1;
}''', '''s32 fn_801D0BAC(VM *, int *, int);

s32 fn_801D0B20(VM *vm, s32 words) {
    int *stack = words > 0 && words <= 0x1fffffff ? fn_80079940(words * sizeof(int), 0x40) : NULL;
    return fn_801D0BAC(vm, stack, words);
}''')
    bind = automatic('801D0BAC')
    edit(bind, '''s32 fn_801D0BAC(
#if TARGET_PC
s8 *arg0, s32 arg1, void *arg2
#else
s8 *arg0, s32 arg1, s32 arg2
#endif
) {
    fn_800C3584(0);
    M2C_FIELD(arg0, s32 *, 0) = arg1;
    M2C_FIELD(arg0, s32 *, 4) = arg2;
    M2C_FIELD(arg0, s32 *, 0x18) = arg1;
    M2C_FIELD(arg0, s32 *, 0x10) = 0;
    M2C_FIELD(arg0, s32 *, 0x14) = 0;
    M2C_FIELD(arg0, s32 *, 0xC) = 0;
    M2C_FIELD(arg0, s32 *, 8) = 0;
    M2C_FIELD(arg0, s8 *, 0x1C) = 0;
    M2C_FIELD(arg0, s8 *, 0x1D) = 0;
    return 1;
}''', '''s32 fn_801D0BAC(VM *vm, int *stack, int words) {
    *vm = (VM){0};
    if (!stack || words <= 0) {
        fn_800C3584(4);
        return 0;
    }
    fe10_native_ptr32_store(&vm->stackBase, stack);
    vm->sp = vm->stackBase;
    vm->stackWords = words;
    fn_800C3584(0);
    return 1;
}''')
    push = automatic('801D0C48')
    edit(push, '''void fn_801D0C48(
#if TARGET_PC
s8 *arg0, void *arg1
#else
s8 *arg0, s32 arg1
#endif
) {
    s32 *t = *(s32 **)(arg0 + 0x18);
    *t = arg1;
    *(s32 **)(arg0 + 0x18) = t + 1;
    *(u8 *)(arg0 + 0x1D) = *(u8 *)(arg0 + 0x1D) + 1;
}''', '''void fn_800C3584(p32arg);

void fn_801D0C48(VM *vm, int word) {
    int *stack = fe10_native_ptr32_decode(vm->stackBase);
    int *top = fe10_native_ptr32_decode(vm->sp);
    if (!stack || !top || top - stack >= vm->stackWords || vm->argc == 127) {
        fn_800C3584(7);
        return;
    }
    *top++ = word;
    fe10_native_ptr32_store(&vm->sp, top);
    ++vm->argc;
}''')
    resume = automatic('801D0E18')
    edit(resume, 'void fn_801D0EC0(s8 *);', 'void fn_801D0EC0(VM *);')
    edit(resume, '''s32 fn_801D0E18(s8 *a){ s32 *t; if (*(s32*)(a+0xC) == 0) return 0; fn_801D0EC0(a); t = *(s32**)(a+0x18) - 1; *(s32**)(a+0x18) = t; return *t; }''',
         '''s32 fn_801D0E18(VM *vm) {
    if (!vm->pc)
        return 0;
    fn_801D0EC0(vm);
    int *top = fe10_native_ptr32_decode(vm->sp);
    --top;
    fe10_native_ptr32_store(&vm->sp, top);
    return *top;
}''')

    # These process callbacks pass undecoded words through to the callee VM.
    thread_entries = {
        '8009A5F0': ('', ('fn_80098AB8.cpp', 'fn_8009999C.cpp')),
        '8009A67C': (', void* arg', ('fn_80098AB8.cpp', 'fn_8009999C.cpp')),
        '8009A720': (', void* a, void* b', ('fn_8009A720.cpp', 'fn_8009AB90.cpp')),
        '8009A7DC': (', void* a, void* b, void* c', ('fn_8009A720.cpp', 'fn_8009AB90.cpp')),
        '8009A890': (', void* a, void* b, void* c, void* d', ('fn_8009A720.cpp', 'fn_8009AB90.cpp')),
    }
    for filename in ('fn_80098AB8.cpp', 'fn_8009A720.cpp', 'fn_8009AB90.cpp', 'fn_8009999C.cpp'):
        path = SCRIPT / filename
        edit(path, OLD_THREAD,
             'typedef struct ScriptProc {\n    u8 pad0[0x30];\n    VM ctx;\n    void* self;\n    void* stack;\n} ScriptProc;')
        edit(path, '#include "game/rD_8008E3B4/script.h"',
             '#include "game/rD_8008E3B4/script.h"\n' + VM_HEADER)
        edit(path, 'void fn_801D0C48(void* ctx, void* v);', 'void fn_801D0C48(VM* ctx, int word);')
        # The registry is variadic by script arity, so its forwarded values are VM words.
        if filename != 'fn_8009999C.cpp':
            edit(path, 'void fn_801D0BAC(void* ctx, ptr32<const void>, p32arg);',
                 'int fn_801D0BAC(VM* ctx, void* stack, int words);')
        else:
            edit(path, 'void fn_801D0BAC(void* ctx, void* stack, int n);',
                 'int fn_801D0BAC(VM* ctx, void* stack, int words);')
        for name, (trailing, owners) in thread_entries.items():
            if filename in owners:
                edit(path, f'ScriptProc* fn_{name}(void* entry{trailing})',
                     f'int fn_{name}(int entry{trailing.replace("void*", "int")})')
        if filename in ('fn_80098AB8.cpp', 'fn_8009A720.cpp'):
            edit(path, '    void* stack = fn_800791B0(0x100);\n    proc->stack = stack;',
                 '    if (!proc) return 0;\n    void* stack = fn_800791B0(0x100);\n    proc->stack = stack;')
            edit(path, '    fn_801D0BAC(proc->ctx, stack, 0x40);',
                 '    if (!fn_801D0BAC(&proc->ctx, stack, 0x40)) {\n        fn_80081A90(proc);\n        return 0;\n    }')
            edit(path, 'fn_801D0C48(proc->ctx,', 'fn_801D0C48(&proc->ctx,')
            edit(path, 'fn_801D0C88(proc->ctx, entry);', 'fn_801D0C88(&proc->ctx, fe10_p32((u32)entry));')
            edit(path, '''    if (proc->running == 0) {
        fn_80081A90(proc);
    }
    return proc;''', '''    if (!proc->ctx.pc) {
        fn_80081A90(proc);
        return 0;
    }
    return (int)fe10_c32(proc);''')
        if filename == 'fn_8009A720.cpp':
            # Inline stack buffers are outside the registered pointer window.
            edit(path, '''    u8 ctx[0x28];
    u8 stack[0x100];
    fn_801D0BAC(ctx, stack, 0x40);
    return fn_801D0C88(ctx, entry);''',
                 '''    VM ctx;
    void* stack = fn_800791B0(0x100);
    if (!fn_801D0BAC(&ctx, stack, 0x40))
        return 0;
    int result = fn_801D0C88(&ctx, entry);
    fn_80079474(stack);
    return result;''')
            edit(path, 'int fn_8009A954(void** p)\n{', 'int fn_8009A954(int word)\n{\n    void** p = (void**)fe10_p32((u32)word);')
        elif filename == 'fn_8009AB90.cpp':
            edit(path, 'int fn_8009A954(void** p);', 'int fn_8009A954(int word);')

    registry = SCRIPT / 'fn_8009AE54.c'
    for count, name in enumerate(thread_entries, start=1):
        pointers = ', '.join(['void *'] * count)
        words = ', '.join(['int'] * count)
        edit(registry, f'void * fn_{name}({pointers});', f'int fn_{name}({words});')
    edit(registry, 'int fn_8009A954(void **);', 'int fn_8009A954(int);')

    for filename in ('fn_800A1848.cpp', 'fn_800A15F4.cpp', 'fn_800A04C8.cpp'):
        edit(SCRIPT / filename, 'void fn_801D0C48(void* ctx, p32arg);',
             'void fn_801D0C48(void* ctx, int word);')


def container_commands(edit: Edit) -> None:
    loader = RESOURCE / 'fn_800C358C.cpp'
    edit(loader, 'CmbCmd* fn_800C3BC8(CmbCmd* c) {', '''// The bytecode supplies one word to each of these named commands.
int fe10_native_load_cmb_word(int word) {
    const char* name = (const char*)fe10_p32((u32)word);
    return name && fn_800C3840(name, 0);
}

int fe10_native_suspend_cmb_word(int word) {
    return fn_800C3A48((const char*)fe10_p32((u32)word));
}

int fe10_native_resume_cmb_commands(void) {
    fn_800C3B1C();
    return 1;
}

CmbCmd* fn_800C3BC8(CmbCmd* c) {''')
    registry = SCRIPT / 'fn_800A35E0.c'
    edit(registry, 'void fn_800C3B1C();',
         'int fe10_native_load_cmb_word(int);\n'
         'int fe10_native_suspend_cmb_word(int);\n'
         'int fe10_native_resume_cmb_commands(void);')
    for original, replacement in (
        ('fn_800C3840, 1', 'fe10_native_load_cmb_word, 1'),
        ('fn_800C3A48, 1', 'fe10_native_suspend_cmb_word, 1'),
        ('fn_800C3B1C, 0', 'fe10_native_resume_cmb_commands, 0'),
    ):
        edit(registry, original, replacement)

    # CharFile() is a big-endian relocated resource (count, 32-bit window base, 0x30-byte records).
    edit(loader, '''void fn_800C3D30(CharTbl* t) {
    int* h = fn_80075FB4(CharFile(), 0x20);
    t->n = h[0];
    t->base = h[1];
    CharEntry* e;
    int off;
    int i;
    i = 0;
    off = 0;
    for (; i < t->n; off += 0x30, i++) {
        e = (CharEntry*)(t->base + off);
        fn_80076D48(*(const char**)(t->base + off), (CmbCmd*)e);
        if (e->flags & 4) {
            fn_80076D48(*(const char**)((u8*)e + 4), (CmbCmd*)e);
        }
    }
}''', '''void fn_800C3D30(CharTbl* t) {
    u8* h = (u8*)fn_80075FB4(CharFile(), 0x20);
    t->n = (int)fe10_ld32(h);
    t->base = fe10_ld32(h + 4);
    u8* base = (u8*)fe10_p32(t->base);
    int off = 0;
    for (int i = 0; i < t->n; off += 0x30, i++) {
        u8* e = base + off;
        fn_80076D48((const char*)fe10_p32(fe10_ld32(e)), (CmbCmd*)e);
        u16 flags = (u16)((e[0x20] << 8) | e[0x21]);
        if (flags & 4) {
            fn_80076D48((const char*)fe10_p32(fe10_ld32(e + 4)), (CmbCmd*)e);
        }
    }
}''')
    edit(loader, '''    int* h = fn_80075FB4(CharFile(), 0x20);
    t->n = h[0];
    t->base = h[1];''', '''    u8* h = (u8*)fn_80075FB4(CharFile(), 0x20);
    t->n = (int)fe10_ld32(h);
    t->base = fe10_ld32(h + 4);''')
    edit(loader, 'fn_80291110(tmp, r->pid);',
         'fn_80291110(tmp, (const char*)fe10_p32(fe10_ld32((const u8*)r + 0xC)));')
