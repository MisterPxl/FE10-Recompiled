"""Use the native entry convention and save-worker request layout."""

from native_call_overlay import Edit, GAME, automatic


RS = GAME / 'rS_8023FD30'
RI = GAME / 'rI_801DD7D4'
RF = GAME / 'rF_8017F400'
SAVE_TYPE = '#include "game/rS_8023FD30/types.h"'
THREAD = '#include "thread_entry.h"'
REQUEST = '#include "save_worker_args.h"'
SOURCE_CPP = frozenset((RS / name).as_posix() for name in ('fn_80246ADC.c', 'fn_80248CCC.c'))
THREAD_FALLBACK = 'fn_8019AEA8'
THREAD_FALLBACK_PATH = RF / 'fn_8019F0F4.cpp'


def save_starter_edits(edit: Edit) -> None:
    source = RS / 'fn_8024B450.cpp'
    edit(source, SAVE_TYPE, SAVE_TYPE + '\n' + THREAD + '\n' + REQUEST)
    edit(source, '''struct JobArg {
    u8 a;
    u8 b;
    u8 c;
    u8 pad;
    s32 d;
    s32 e;
    s32 f;
};

static u8 sHeader[0x10];         /* +0x0000 lbl_80427810 */
static u8 sData0[0x1BE0];        /* +0x0010 lbl_80427820 */
static u8 sData1[0x1070];        /* +0x1BF0 lbl_80429400 */
static u8 sThread[0x318];        /* +0x2C60 lbl_8042A470 */
static u8 sStack[0x4000];        /* +0x2F78 */
static JobArg sArg;              /* +0x6F78 */''', '''extern "C" {
extern u8 lbl_80427810[];
extern u8 lbl_80427820[];
extern u8 lbl_80429400[];
u8 lbl_8042A470[0x4328] __attribute__((aligned(32)));
}

static u8 sStack[0x4000] __attribute__((aligned(32)));
static Fe10SaveWorkerArgs sArg;
static bool sStarted;

template<int (*Worker)(Fe10SaveWorkerArgs*)>
static void* run_save_worker(void* argument) {
    return reinterpret_cast<void*>(static_cast<__INTPTR_TYPE__>(
        Worker(static_cast<Fe10SaveWorkerArgs*>(argument))));
}

template<int (*Worker)(s8*)>
static void* run_save_worker(void* argument) {
    return reinterpret_cast<void*>(static_cast<__INTPTR_TYPE__>(
        Worker(&static_cast<Fe10SaveWorkerArgs*>(argument)->slot)));
}

template<int (*Worker)(void*)>
static void* run_save_worker(void*) {
    return reinterpret_cast<void*>(static_cast<__INTPTR_TYPE__>(Worker(0)));
}

template<int (*Worker)()>
static void* run_save_worker(void*) {
    return reinterpret_cast<void*>(static_cast<__INTPTR_TYPE__>(Worker()));
}''')
    for old, label in (('sHeader', 'lbl_80427810'), ('sData0', 'lbl_80427820'), ('sData1', 'lbl_80429400')):
        edit(source, f' = {old};', f' = {label};')
    edit(source, '''void fn_8031FC48(void*, void*, void*, void*, s32, s32, s32);
void fn_803202B0(void*);
void fn_80081194(void*, void*);

#define JOB_DECL(name) void name(void*);

JOB_DECL(fn_80246568)
JOB_DECL(fn_80246E0C)
JOB_DECL(fn_80246E68)
JOB_DECL(fn_80247578)
JOB_DECL(fn_802479A8)
JOB_DECL(fn_80248154)
JOB_DECL(fn_802488B8)
JOB_DECL(fn_80248CCC)
JOB_DECL(fn_802493B4)
JOB_DECL(fn_8024953C)
JOB_DECL(fn_80249BDC)
JOB_DECL(fn_80249FF4)
JOB_DECL(fn_8024A410)
JOB_DECL(fn_8024AB04)
JOB_DECL(fn_8024AC94)
JOB_DECL(fn_8024B0B4)

#define JOB_RUN(job) \\
    fn_8031FC48(sThread, job, &sArg, sStack + 0x4000, 0x4000, 0x18, 1); \\
    if (parent != 0) { \\
        fn_80081194(lbl_803910F0, parent); \\
    } \\
    fn_803202B0(sThread);
''', '''extern s32 lbl_804CBFCC;
void* fn_80081194(void*, void*);
void fn_80246494(void);

int fn_80246568(Fe10SaveWorkerArgs*);
int fn_80246E0C(void);
int fn_80246E68(void*);
int fn_80247578(void);
int fn_802479A8(void);
int fn_80248154(Fe10SaveWorkerArgs*);
int fn_802488B8(Fe10SaveWorkerArgs*);
int fn_80248CCC(s8*);
int fn_802493B4(Fe10SaveWorkerArgs*);
int fn_8024953C(Fe10SaveWorkerArgs*);
int fn_80249BDC(Fe10SaveWorkerArgs*);
int fn_80249FF4(Fe10SaveWorkerArgs*);
int fn_8024A410(s8*);
int fn_8024AB04(Fe10SaveWorkerArgs*);
int fn_8024AC94(Fe10SaveWorkerArgs*);
int fn_8024B0B4(void);

static void start_save_worker(Fe10ThreadEntry entry, const Fe10SaveWorkerArgs& request, void* parent) {
    // Starters run on the game thread. The previous request may still be in use.
    if (sStarted)
        fn_80246494();
    sArg = request;
    if (!fn_8031FC48(lbl_8042A470, entry, &sArg, sStack + sizeof(sStack), sizeof(sStack), 0x18, 1)) {
        const int nandFatalError = -128;
        lbl_804CBFCC = nandFatalError;
        if (sArg.status)
            *sArg.status = lbl_804CBFCC;
        return;
    }
    sStarted = true;
    if (parent != 0)
        fn_80081194(lbl_803910F0, parent);
    fn_803202B0(lbl_8042A470);
}

#define JOB_RUN(job) start_save_worker(run_save_worker<job>, request, parent);
''')
    edit(source, '''void fn_8024B450(s32 a, void* parent) {
    *(s32*)&sArg = a;''', '''void fn_8024B450(int* status, void* parent) {
    Fe10SaveWorkerArgs request = {0, 0, 0, 0, 0, status};''')
    for name in ('fn_80246E0C', 'fn_80246E68', 'fn_80247578', 'fn_802479A8', 'fn_8024B0B4'):
        edit(source, f'{{ JOB_RUN({name}) }}',
             f'{{\n    Fe10SaveWorkerArgs request = {{}};\n    JOB_RUN({name})\n}}')
    edit(source, '''void fn_8024B6D4(u8 a, u8 c, s32 d, void* parent) {
    sArg.a = a;
    sArg.c = c;
    sArg.d = d;''', '''void fn_8024B6D4(u8 slot, u8 options, void* input, void* parent) {
    Fe10SaveWorkerArgs request = {(s8)slot, 0, options, input, 0, 0};''')
    edit(source, '        sArg.a = a; \\', '        Fe10SaveWorkerArgs request = {(s8)a, 0, 0, 0, 0, 0}; \\')
    edit(source, '    sArg.a = a;\n    sArg.b = b;',
         '    Fe10SaveWorkerArgs request = {(s8)a, (s8)b, 0, 0, 0, 0};')
    for address in ('8024B978', '8024BB8C'):
        edit(source, f'''void fn_{address}(u8 a, s32 e, void* parent) {{
    sArg.a = a;
    sArg.e = e;''', f'''void fn_{address}(u8 slot, void* destination, void* parent) {{
    Fe10SaveWorkerArgs request = {{(s8)slot, 0, 0, 0, destination, 0}};''')
    waiter = RS / 'fn_80246494.cpp'
    edit(waiter, 'void fn_80320978(s64);',
         'void fn_80320978(s64);\nextern u32 __OSBusClock;')
    edit(waiter, '(*(u32*)0x800000F8 / 4)', '(__OSBusClock / 4)')


def save_worker_edits(edit: Edit) -> None:
    probe = automatic('80246568')
    prelude = '#include "game/auto/m2c_prelude.h"'
    edit(probe, prelude, prelude + '\n' + REQUEST)
    edit(probe, 's32 fn_80246568(s32 **arg0)', 's32 fn_80246568(Fe10SaveWorkerArgs *arg0)')
    edit(probe, '*arg0;', 'arg0->status;')
    edit(probe, 's32 fn_803164E0();', 's32 fn_803164E0(int, int, s32 *);')
    path = RS / 'fn_802479A8.cpp'
    edit(path, SAVE_TYPE, SAVE_TYPE + '\n' + REQUEST)
    edit(path, '''struct LoadArg {
    s8 slot;
    u8 pad01[7];
    void* dst;
};''', '')
    edit(path, 'LoadArg* arg', 'Fe10SaveWorkerArgs* arg')
    edit(path, 'arg->dst', 'arg->destination')
    copy = RS / 'fn_8024953C.cpp'
    edit(copy, SAVE_TYPE, SAVE_TYPE + '\n' + REQUEST)
    edit(copy, 'struct CopyArg { s8 a; s8 b; };\nint fn_8024953C(CopyArg* arg)',
         'int fn_8024953C(Fe10SaveWorkerArgs* arg)')
    edit(copy, 'arg->a', 'arg->slot')
    edit(copy, 'arg->b', 'arg->copy_slot')
    save = RS / 'fn_80248154.cpp'
    edit(save, SAVE_TYPE, SAVE_TYPE + '\n' + REQUEST)
    edit(save, '''struct SaveArg {
    s8 a;
    u8 b;
    u8 c;
    u8 pad03;
    void* d;
};''', '')
    edit(save, 'fn_80248154(SaveArg* arg)', 'fn_80248154(Fe10SaveWorkerArgs* arg)')
    for old, new in (('d', 'input'), ('c', 'options'), ('a', 'slot')):
        edit(save, f'arg->{old}', f'arg->{new}')
    for name in ('fn_801945C0.cpp', 'fn_80194D58.cpp', 'fn_80196E14.cpp', 'fn_80198CC0.cpp'):
        caller = RF / name
        prefix = 'int slot, ' if name in ('fn_801945C0.cpp', 'fn_80194D58.cpp') else 'int, '
        for address in ('8024B978', '8024BB8C'):
            edit(caller, f'extern FE10_PROTO void fn_{address}({prefix}ptr32<const void>, p32arg);',
                 f'extern void fn_{address}(u8, void*, void*);')
    for address in ('8024B978', '8024BB8C'):
        edit(RF / 'fn_801959A0.cpp', f'extern void fn_{address}(int, void*, int);',
             f'extern void fn_{address}(u8, void*, void*);')
    inherit = RF / 'fn_801959A0.cpp'
    file_menu_types = '#include "game/rF_8017F400/types.h"'
    edit(inherit, file_menu_types, file_menu_types + '\n' + REQUEST)
    for address in ('8024B978', '8024BB8C'):
        edit(inherit, f'extern void fn_{address}(u8, void*, void*);\n', '')
    edit(inherit, 'SS st(lbl_804CB934->x88, 0x1000);', 'SS st(fe10_file_menu_save_blob(), 0x1000);')


def save_input_edits(edit: Edit) -> None:
    source = THREAD_FALLBACK_PATH
    header = '#include "game/rF_8017F400/types.h"'
    edit(source, header, header + '\n' + REQUEST + '\n#include "proc_layout.h"')
    edit(source, '''typedef struct FMProc {
    u8 pad[0x30];
    FMGlobal* g; /* 0x30 */''', '''typedef struct FMProc {
    u8 pad[FE10_PROC_PAYLOAD_OFFSET];
    FMGlobal* g;''')
    edit(source, 'fn_80078CCC(0x4F0,', 'fn_80078CCC(sizeof(FMGlobal),')
    edit(source, 'memset(lbl_804CB934, 0, 0x4F0);', 'memset(lbl_804CB934, 0, sizeof(FMGlobal));')
    edit(source, 'void fn_8019F534(void)\n{', '''void* fe10_file_menu_save_blob(void)
{
    return lbl_804CB934->buf;
}

void fn_8019F534(void)
{''')


def thread_fallback_source(source: str) -> str:
    """Keep the caller's file-menu buffer as a full native pointer."""
    for old, new in (
        ('extern void fn_8024B450(int, void*);\n', ''),
        ('extern void fn_8024B6D4(int, int, int, void*);\n', ''),
        ('G->x88', 'fe10_file_menu_save_blob()'),
    ):
        if old not in source:
            raise ValueError(f'{THREAD_FALLBACK} no longer contains {old}')
        source = source.replace(old, new)
    return REQUEST + '\n' + source


def save_system_edits(edit: Edit) -> None:
    constructor = RS / 'fn_802414B4.cpp'
    edit(constructor, '    u8 pad33[9];\n    void* vt3C;', '    u8 pad33[0x40 - 0x33];')
    edit(constructor, 'extern char lbl_80391150[];\n', '')
    edit(constructor, '    s->vt3C = lbl_80391150;\n', '')
    edit(constructor, 'struct Hdr {', '''typedef char SaveSystemBufferSize[sizeof(Sys2) == 0x1070 ? 1 : -1];
typedef char SaveSystemPayloadOffset[__builtin_offsetof(Sys2, v70) == 0x70 ? 1 : -1];

struct Hdr {''')
    stream = RS / 'fn_80245888.cpp'
    edit(stream, '    SObj o3C;\n    u32 pad40;',
         '    u32 pad3C;\n    u32 v40;')
    edit(stream, 'static inline void pair16(', '''typedef char SaveSystemStreamSize[sizeof(SaveSys) == 0x1070 ? 1 : -1];
typedef char SaveSystemStreamPayloadOffset[__builtin_offsetof(SaveSys, a70) == 0x70 ? 1 : -1];

static inline void pair16(''')
    # lbl_80391150 selects fn_8024CC84/98, which transfer the four bytes
    # following the original vtable word, without interpreting their type.
    edit(stream, '    s->o3C.wr(st);', '    fn_8008A780(st, 4, &s->v40);')
    edit(stream, '    s->o3C.rd(st);', '    fn_8008A43C(st, 4, &s->v40);')


def thread_callback_edits(edit: Edit) -> None:
    thp = RI / 'fn_thp.h'
    header = '#include "game/rI_801DD7D4/types.h"'
    edit(thp, header, header + '\n' + THREAD)
    edit(thp, 'int fn_8031FC48(void*, void*, void*, void*, int, int, int);\n'
         'void fn_803202B0(void*);\n', '')
    for path, entries in (
        ('fn_802356BC.cpp', (('8023580C', True), ('802357E4', False))),
        ('fn_80237A80.cpp', (('80237B78', False),)),
        ('fn_80237CF8.cpp', (('80237EF0', True), ('80237E24', True))),
        ('fn_8023825C.cpp', (('802381C8', False),)),
    ):
        source = RI / path
        for address, takes_arg in entries:
            if not takes_arg:
                edit(source, f'void fn_{address}(void*);', f'void fn_{address}(void);')
            edit(source, f'fn_8031FC48(sThread, fn_{address},',
                 f'fn_8031FC48(sThread, fe10_void_thread<fn_{address}>,')
    archive = RI / 'fn_802383F4.cpp'
    edit(archive, 'void fn_80238FB8(void*);', 'void fn_80238FB8(void);')
    edit(archive, '''#if TARGET_PC
        fn_8031FC48(sThread, (void*)fn_80238FB8, 0, sStack + 0x2000, 0x2000, 0x10, 1);
#else
        fn_8031FC48(sThread, fn_80238FB8, 0, sStack + 0x2000, 0x2000, 0x10, 1);
#endif''', '''        fn_8031FC48(sThread, fe10_void_thread<fn_80238FB8>, 0, sStack + 0x2000, 0x2000, 0x10, 1);''')
    sound = RS / 'fn_8024CF54.cpp'
    sound_header = '#include "game/rS_8023FD30/sndmgr.h"'
    edit(sound, sound_header, sound_header + '\n' + THREAD)
    edit(sound, 'void fn_8024CCF8(void*);', 'void fn_8024CCF8(void);')
    edit(sound, 'int fn_8031FC48(void*, void (*)(void*), void*, void*, u32, int, int);\n', '')
    edit(sound, 'fn_8031FC48(lbl_8042F1B0, fn_8024CCF8,',
         'fn_8031FC48(lbl_8042F1B0, fe10_void_thread<fn_8024CCF8>,')
    edit(sound, 'int fn_803202B0(void*);\n', '')
    decomp = RF / 'fn_8017F990.cpp'
    decomp_header = '#include "game/rF_8017F400/types.h"'
    edit(decomp, decomp_header, decomp_header + '\n' + THREAD)
    edit(decomp, 'extern int fn_8031FC48(OSThread* t, void (*func)(void), void* param, void* stack, u32 stackSize, int prio, u16 attr); /* OSCreateThread */\n'
         'extern int fn_803202B0(OSThread* t); /* OSResumeThread */\n', '')
    edit(decomp, 'fn_8031FC48(&sThread, fn_8017FC60,',
         'fn_8031FC48(&sThread, fe10_void_thread<fn_8017FC60>,')


def save_cpp_extract_edits(edit: Edit) -> None:
    check = RS / 'fn_80246ADC.c'
    edit(check, '''extern const char lbl_80372B4C[308];
extern int lbl_804CBFCC;
void fn_80246ADC(void);
void *fn_80079958(int, int);
void fn_80079978(void *);
int fn_80290D04(char *, int, const char *, ...);
int fn_80315C6C(void *);
int fn_80315A5C(void *);
extern const char *lbl_804CAAB0;
#ifndef COMMON_H
typedef unsigned char u8;
typedef signed long s32;
typedef unsigned long u32;
typedef unsigned long long u64;
#endif
extern unsigned char lbl_80427820[13];
#pragma cplusplus on''', SAVE_TYPE)
    edit(check, '        u32* entry;', '        u32* entry;\n        int valid = 0;')
    edit(check, '        if (err != 0) goto done;\n        int valid = 0;',
         '        if (err != 0) goto done;')

    writer = RS / 'fn_80248CCC.c'
    edit(writer, '''typedef struct Fn80245D9CObj { unsigned long long a0; unsigned int a8; int aC; unsigned long long a10; unsigned int a18, a1C; unsigned long long a20, a28; unsigned char b[8]; unsigned short h38, h3a; void *v3c; char pad40[4]; char sub44[0x2c]; char data70[1]; } Fn80245D9CObj;
extern const char lbl_80372B4C[308];
void fn_8017F44C(void *, int, int);
extern void *lbl_804CBFD0[2];
extern unsigned char lbl_80380940[24];
void fn_80078E24(void *);
extern int lbl_804CBFCC;
void fn_80246ADC(void);
void *fn_80079958(int, int);
void fn_80079978(void *);
int fn_80290D04(char *, int, const char *, ...);
int fn_8031490C(const char *, void *, int, void *, int);
int fn_80315C6C(void *);
int fn_80315A5C(void *);
int fn_80313E54(void *, int, int);
int fn_80313D74(void *, void *);
int fn_80314C40(void *);
extern const char *lbl_804CAAB0;
extern const char *lbl_804CAAB8;
#ifndef COMMON_H
typedef signed char s8;
typedef unsigned char u8;
typedef signed long s32;
typedef unsigned long u32;
typedef signed long long s64;
typedef unsigned long long u64;
typedef int BOOL;
#endif
#pragma cplusplus on
extern "C" void fn_80245888(Fn80245D9CObj *obj, void *out);
extern unsigned char lbl_80427820[13];
extern unsigned char lbl_80429400[13];
int fn_8024BD18(void *p);''', SAVE_TYPE)
    edit(writer, 'extern "C" s32 lbl_804CBFCC;', 'extern "C" s32 lbl_804CBFCC;\nextern "C" int fn_80246ADC(void);')
    for path in ('fn_802479A8.cpp', 'fn_8024953C.cpp'):
        source = RS / path
        edit(source, 'void fn_80246ADC(void*);', 'int fn_80246ADC(void);')
        edit(source, 'fn_80246ADC(arg);', 'fn_80246ADC();')


def thread_types_edits(edit: Edit) -> None:
    save_starter_edits(edit)
    save_worker_edits(edit)
    save_input_edits(edit)
    save_system_edits(edit)
    thread_callback_edits(edit)
    save_cpp_extract_edits(edit)
