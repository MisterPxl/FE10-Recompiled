"""Use Clang equivalents for scalar CodeWarrior operations and declarations."""

from native_call_overlay import Edit, GAME


def scalar_compat_edits(edit: Edit) -> None:
    for path in (
        'rB_8002E1C4/fn_8002AAEC.cpp',
        'rG_800A3D88/fn_800A5120.cpp',
        'rG_800A3D88/fn_800B99DC.cpp',
        'rG_800A3D88/fn_800BD294.cpp',
        'rG_800A3D88/fn_800BFE24.cpp',
        'rL_80133EB4/fn_8013F238.cpp',
    ):
        edit(GAME / path, '__fabs(', '__builtin_fabs(')

    for path in (
        'rM_8014C9F8/fn_80161E04.cpp',
        'rM_8014C9F8/fn_80161F14.cpp',
        'rM_8014C9F8/fn_80162F04.cpp',
        'rM_8014C9F8/fn_80162F88.cpp',
        'rQ_80163178/fn_8016BE04.cpp',
    ):
        edit(GAME / path, '__abs(', '__builtin_abs(')

    for path in ('rG_800A3D88/fn_800CA1B4.cpp', 'rI_801DD7D4/fn_801DF530.cpp'):
        edit(GAME / path, '__alloca(', '__builtin_alloca(')

    for path in (
        'rI_801DD7D4/fn_801DFF2C.cpp',
        'rI_801DD7D4/fn_801E00D0.cpp',
        'rI_801DD7D4/fn_801E0274.cpp',
        'rI_801DD7D4/fn_801E041C.cpp',
        'rN_8025EEF0/fn_8027F368.cpp',
    ):
        edit(GAME / path, 'operator new(unsigned long, void* p)', 'operator new(__SIZE_TYPE__, void* p)')

    for address in ('80077F98', '800785FC'):
        source = GAME / f'rJ_800799AC/fn_{address}.cpp'
        edit(source, 'static_assert(sizeof(Block) == 0x20, "Block");',
             'typedef char BlockSizeCheck[sizeof(Block) == 0x20 ? 1 : -1];')
        edit(source, 'static_assert(sizeof(Heap) == 0x30, "Heap");',
             'typedef char HeapSizeCheck[sizeof(Heap) == 0x30 ? 1 : -1];')
    edit(GAME / 'rP_80105B04/fn_8010F64C.cpp', 'static_assert(sizeof(ItemN) == 0x40, "ItemN");',
         'typedef char ItemSizeCheck[sizeof(ItemN) == 0x40 ? 1 : -1];')

    source = GAME / 'rN_8025EEF0/fn_80289214.cpp'
    # These are ordinary C++ objects in the PC image. No reader relies on
    # the original linker placing them in the Gekko small-data section.
    edit(source, '__declspec(section ".sdata2") static C4', 'static C4')

    source = GAME / 'rI_801DD7D4/fn_801E2424.c'
    edit(source, '#pragma cplusplus on\nvoid *fn_801E2204(void *self, unsigned short *out, unsigned short *pos);\n',
         '')
    edit(source, 'extern "C" void fn_801E2424(char *self)', 'void fn_801E2424(char *self)')

    source = GAME / 'rO_80065D64/fn_80066E24.cpp'
    edit(source, '                        goto found;', '                        return t;')
    edit(source, '                        found:\n', '')

    scalar_calls_edits(edit)
    weather_quantization_edits(edit)


def scalar_calls_edits(edit: Edit) -> None:
    source = GAME / 'rG_800A3D88/fn_800A471C.cpp'
    edit(source, '''#if TARGET_PC
FE10_PROTO ptr32<void> fn_800A8208(void*);
#else
void* fn_800A8208(void*);
#endif
#if TARGET_PC
FE10_PROTO void fn_800A5F08(void*, void*, i32arg);
#else
void fn_800A5F08(void*, void*, void*);
#endif''', '''struct Body;
int fn_800A8208(const char*);
int fn_800A5F08(Body*, void*, int);''')
    edit(source, 'fn_800A5F08(a, b, fn_800A8208(c));',
         'fn_800A5F08(static_cast<Body*>(a), b, fn_800A8208(static_cast<const char*>(c)));')

    source = GAME / 'rI_801DD7D4/fn_8021EA80.cpp'
    edit(source, '''#if TARGET_PC
FE10_PROTO ptr32<void> fn_80127A90(void*);
#else
void* fn_80127A90(void*);
#endif
#if TARGET_PC
FE10_PROTO void fn_801C6D94(i32arg, f32, f32, f32);
#else
void fn_801C6D94(void*, f32, f32, f32);
#endif''', '''struct Unit;
u32 fn_80127A90(Unit*);
void fn_801C6D94(s32, f32, f32, f32);''')
    edit(source, 'fn_801C6D94(fn_80127A90(o->a44), x, y, z);',
         'fn_801C6D94(fn_80127A90(reinterpret_cast<Unit*>(o->a44)), x, y, z);')


def weather_quantization_edits(edit: Edit) -> None:
    weather = GAME / 'rL_80133EB4'
    for name in ('80144BAC', '80145078'):
        source = weather / f'fn_{name}.cpp'
        types = '#include "game/rL_80133EB4/types.h"'
        edit(source, types, types + '\n#include "gekko_quantization.h"')
        edit(source, 'static inline void SetGQR5(register u32 v) { asm { mtspr GQR5, v } }',
             'static inline void SetGQR5(u32 value) { fe10_gqr[5] = value; }')
        edit(source, 'static inline f32 LD5(register const void* p) { register f32 r; asm { psq_l r, 0(p), 1, 5 } return r; }',
             'static inline f32 LD5(const s16* value) { return fe10_psq_l(value, 5); }')
    edit(weather / 'fn_80145078.cpp',
         'static inline s16 ST5(register f32 v) { u32 tmp; register u32* p = &tmp; register s16 out; asm { psq_st v, 0(p), 1, 5; lha out, 0(p) } return out; }',
         'static inline s16 ST5(f32 value) {\n    s16 result;\n    fe10_psq_st(&result, value, 5);\n    return result;\n}')
