"""Use the native bonus portrait request in its factory and consumers."""

from native_call_overlay import Edit, GAME


HEADER = '#include "bonus_portrait.h"'
PORTRAIT = GAME / 'rF_8017F400'


def portrait_tail_types_edits(edit: Edit) -> None:
    source = PORTRAIT / 'fn_801C6830.cpp'
    edit(source, '#include "combat_action_state.h"', '#include "combat_action_state.h"\n' + HEADER)
    edit(source, 'typedef struct BProc2 { u8 pad[0x30]; BData2* d; } BProc2;',
         'typedef struct BProc2 { u8 pad[FE10_PROC_PAYLOAD_OFFSET]; BData2* d; } BProc2;')
    edit(source, '''typedef struct PA { u8 pad[0x34]; int x34, x38, x3C, x40; } PA;
PA* fn_801C6D2C(int a, void* parent, int b, int c, int d) {
    PA* r = (PA*)fn_80081194(lbl_8038A8A8, parent);
    r->x38 = a;
    r->x34 = b;
    r->x3C = c;
    r->x40 = d;
    return r;
}''', '''BonusPortraitStartProc* fn_801C6D2C(void* unit, void* parent, int mode,
                                      BonusPortraitCallback callback, void* argument) {
    BonusPortraitStartProc* proc =
        static_cast<BonusPortraitStartProc*>(fn_80081194(lbl_8038A8A8, parent));
    proc->request.unit = unit;
    proc->request.mode = mode;
    proc->request.callback = callback;
    proc->request.argument = argument;
    return proc;
}''')
    consumer = PORTRAIT / 'fn_801BCB08.cpp'
    edit(consumer, '    int x34; u8* x38; void (*x3C)(void*); void* x40;\n} BProc;',
         '    BonusPortraitRequest request;\n} BProc;\n'
         'typedef char BonusPortraitRequestOffset[__builtin_offsetof(BProc, request) ==\n'
         '    __builtin_offsetof(BonusPortraitStartProc, request) ? 1 : -1];')
    edit(consumer, 'd->unit = p->x38;', 'd->unit = static_cast<u8*>(p->request.unit);')
    edit(consumer, 'd->x4 = p->x34;', 'd->x4 = p->request.mode;')
    edit(consumer, 'if (p->x3C) p->x3C(p->x40);',
         'if (p->request.callback) p->request.callback(p->request.argument);')

    commands = GAME / 'rC2_8005259C'
    edit(commands / 'decls.h', '''#if TARGET_PC
FE10_PROTO void fn_801C6D2C(ptr32<const void>, void* a, int b, ptr32<const void>, ptr32<const void>);
#else
void fn_801C6D2C(Unit* u, void* a, int b, void (*cb)(void*), void* c);
#endif''', HEADER)
    for symbol in ('80052B64', '80052FC8'):
        source = commands / f'fn_{symbol}.cpp'
        unit = 'UX*' if symbol == '80052B64' else 'void*'
        edit(source, '#if TARGET_PC\nFE10_PROTO void fn_801C6D2C(ptr32<const void>, void*, int, int, int);\n'
             f'#else\nvoid fn_801C6D2C({unit}, void*, int, int, int);\n#endif',
             HEADER)

    source = GAME / 'rI_801DD7D4/fn_801E5448.cpp'
    edit(source, '''#if TARGET_PC
FE10_PROTO void fn_801C6D2C(ptr32<const void>, void*, ptr32<const void>, ptr32<const void>, int);
#else
void fn_801C6D2C(void*, void*, void*, void*, int);
#endif''', HEADER)
    edit(source, 'typedef struct ProcA { u8 pad[0x30]; void* x30; void* x34; } ProcA;',
         'typedef struct ProcA { u8 pad[FE10_PROC_PAYLOAD_OFFSET]; void* unit; int mode; } ProcA;\n\n'
         'static void resumeSequences(void*) { fn_801E6BD8(); }')
    edit(source, 'fn_801C6D2C(p->x30, p, p->x34, fn_801E6BD8, 0);',
         'fn_801C6D2C(p->unit, p, p->mode, resumeSequences, 0);')
    edit(source, 'void fn_801E6C44(void* a, void* parent, void* c)',
         'void fn_801E6C44(void* a, void* parent, int mode)')
    edit(source, 'p->x30 = a;\n    p->x34 = c;', 'p->unit = a;\n    p->mode = mode;')
    edit(source, 'void* v = o->x30;', 'void* v = o->unit;')
    edit(source, '    p->x30 = a;\n}', '    p->unit = a;\n}')

    source = GAME / 'rN_8025EEF0/fn_8025F6A0.cpp'
    edit(source, '''#if TARGET_PC
FE10_PROTO void fn_801C6D2C(ptr32<const void>, void* b, int c, ptr32<const void>, int d);
#else
void fn_801C6D2C(void* a, void* b, int c, void (*cb)(void), int d);
#endif''', HEADER)
    edit(source, 'void fn_8026A118(u8* p) { fn_801C6D2C(*(void**)(p + 0x30), p, 2, fn_8026A134, 0); }',
         'static void countPortrait(void*) { fn_8026A134(); }\n'
         'void fn_8026A118(BonusPortraitUnitProc* p) { fn_801C6D2C(p->unit, p, 2, countPortrait, 0); }')
    source = GAME / 'rN_8025EEF0/fn_80266E3C.cpp'
    edit(source, 'extern u8 lbl_80391AA8[];', HEADER + '\nextern u8 lbl_80391AA8[];')
    edit(source, '*(void**)((u8*)fn_80081194(lbl_80391AA8, m) + 0x30) = u;',
         'static_cast<BonusPortraitUnitProc*>(fn_80081194(lbl_80391AA8, m))->unit = u;')

    source = GAME / 'rA_800068A0/fn_800235B8.cpp'
    edit(source, 'extern u32 lbl_803CA870[];', '#include "combat_action_state.h"\nextern CombatActionState lbl_803CA870;')
    edit(source, '''#if TARGET_PC
extern FE10_PROTO void fn_801C6D2C(u32, void*, int, ptr32<const void>, ptr32<const void>);
#else
extern void fn_801C6D2C(u32, void*, int, void*, void*);
#endif''', HEADER)
    edit(source, 'fn_801C6D2C(lbl_803CA870[0], a, 0, (void*)fn_800243D0, a);',
         'fn_801C6D2C(lbl_803CA870.unit, a, 0, fn_800243D0, a);')
    edit(source, '((u8*)lbl_803CA870)[0xC]', 'lbl_803CA870.action')
    edit(source, 'extern void fn_800453B4(void*, int);', 'extern void fn_800453B4(CombatActionState*, int);')
    edit(source, 'fn_800453B4(lbl_803CA870, 0);', 'fn_800453B4(&lbl_803CA870, 0);')

    source = PORTRAIT / 'fn_801B603C.cpp'
    edit(source, '''#if TARGET_PC
extern FE10_PROTO void fn_801C6D2C(ptr32<const void>, GView* p, int m, ptr32<const void>, ptr32<const void>);
#else
extern void fn_801C6D2C(void* a, GView* p, int m, void* cb, GView* q);
#endif''', HEADER)
    edit(source, 'typedef struct GHolder {', 'static void closeGalleryOverlay(void* view) {\n'
         '    fn_801BA094(static_cast<GView*>(view));\n}\n\ntypedef struct GHolder {')
    edit(source, '(void*)fn_801BA094, p)', 'closeGalleryOverlay, p)')
