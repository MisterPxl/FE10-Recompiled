"""Declare the game's libm calls with double arguments, the one signature the native math functions have."""

from pathlib import Path

from native_call_overlay import Edit, GAME


# The PowerPC passes a float in a floating-point register already widened to a double, so the game's
# sources declare the same MSL function with f32 in some files and f64 in others. On x86-64 a float
# travels in the low 32 bits of the register: the declarations that say f32 must say double.
MATH_DECLARATIONS = (
    ('rE_800E5DE4/fn_800EF25C.cpp', 'extern double fn_80295940(f32);', 'extern double fn_80295940(double);'),
    ('rE_800E5DE4/fn_800EF25C.cpp', 'extern double fn_80295534(f32);', 'extern double fn_80295534(double);'),
    ('rG_800A3D88/fn_800A8CC0.cpp', 'double fn_80295A90(f32);', 'double fn_80295A90(double);'),
    ('rL_80133EB4/fn_8013A8D8.cpp', 'extern f64 fn_80295940(f32);', 'extern f64 fn_80295940(f64);'),
    ('rL_80133EB4/fn_8013C4A4.cpp', 'extern f64 fn_80295940(f32);', 'extern f64 fn_80295940(f64);'),
    ('rL_80133EB4/fn_8013C4A4.cpp', 'extern f64 fn_80295534(f32);', 'extern f64 fn_80295534(f64);'),
    ('rN_8025EEF0/fn_8027DF84.cpp', 'f32 fn_80295A90(f32 a);', 'double fn_80295A90(double a);'),
    ('rS_8023FD30/fn_80251838.cpp', 'double fn_80295AA4(double, f32);', 'double fn_80295AA4(double, double);'),
    ('rS_8023FD30/fn_80259718.cpp', 'double fn_80295AA4(double, f32);', 'double fn_80295AA4(double, double);'),
)


# The runtime's float conversions (fn_8028C1A0 converts a double to an unsigned integer, fn_8028C764 a
# 64-bit integer to a float) have the same split: some declarations pass or return an f32.
RUNTIME_DECLARATIONS = (
    ('rA_800068A0/fn_8001D44C.cpp', 'extern u32 fn_8028C1A0(f32 v);', 'extern u32 fn_8028C1A0(double v);'),
    ('rG_800A3D88/fn_800A59A4.cpp', 'void* fn_8028C1A0(f32);', 'void* fn_8028C1A0(double);'),
    ('rG_800A3D88/fn_800A91C4.cpp', 'u32 fn_8028C1A0(f32);', 'u32 fn_8028C1A0(double);'),  # after native_camera_draw_overlay
    ('rG_800A3D88/fn_800AD068.cpp', 'u32 fn_8028C1A0(f32);', 'u32 fn_8028C1A0(double);'),
    ('rG_800A3D88/fn_800B0340.cpp', 'u32 fn_8028C1A0(f32);', 'u32 fn_8028C1A0(double);'),
    ('rN_8025EEF0/fn_8028A070.cpp', 'u32 fn_8028C1A0(f32 v);', 'u32 fn_8028C1A0(double v);'),
    ('rN_8025EEF0/fn_8028B2E0.cpp', 'u32 fn_8028C1A0(f32 v);', 'u32 fn_8028C1A0(double v);'),
    ('rO_80065D64/fn_8006E278.cpp', 'extern int fn_8028C1A0(f32);', 'extern int fn_8028C1A0(double);'),
    ('rO_80065D64/fn_8006E278.cpp', 'extern f32 fn_8028C764(s64);', 'extern f64 fn_8028C764(s64);'),
    ('rO_80065D64/fn_8006E610.cpp', 'extern f32 fn_8028C764(s64);', 'extern f64 fn_8028C764(s64);'),
    ('rF_8017F400/fn_801D820C.cpp', 'f32 fn_8028C764(long long); /* __cvt_sll_flt */',
     'f64 fn_8028C764(long long); /* __cvt_sll_flt */'),
)


def math_edits(edit: Edit) -> None:
    for relative, old, new in (*MATH_DECLARATIONS, *RUNTIME_DECLARATIONS):
        edit(GAME / relative, old, new)


# A callee that returns a u8 defines only al on x86-64, while the PowerPC returns the whole register.
# Callers declare fn_801D09F0 (the language flag) as s32 and index tables with it, so it returns an int.
def return_width_edits(edit: Edit) -> None:
    edit(Path('src/game/auto/801D0000/fn_801D09F0.c'), 'u8 fn_801D09F0(void) {', 'int fn_801D09F0(void) {')
