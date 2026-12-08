"""Native edits for what lib/ogws/include/decomp/compat.h hides from clang in the compiled SDK and nw4r units.

compat.h (and lib/wiiplay's copy) is written for language servers: as soon as the compiler is clang
(COMPAT_CLANGD), it defines away `__attribute__(...)`, `__declspec(...)` and `ASM(...)`, makes `va_start` empty
and `va_arg` 0L, and turns the PowerPC intrinsics (`__abs`, `__fabs`...) into 0. The native build is clang, so
the compiled units get these definitions too. Inventory and proofs: docs/porting-notes.md, section 7.2.

Only the functions of FE10's DOL whose native code is wrong because of it are edited here, each under TARGET_PC
with the original in the #else:
- the two `__abs` of the compiled units (MEMGetAllocatableSizeForFrmHeapEx, WENCGetEncodeData);
- the only `va_start`/`va_arg` of the compiled units (AxVoiceParamBlock::SetVoiceRmtIIRCoefs), with the host's
  variadic builtins instead of MSL's PowerPC `va_list`;
- the four paired-single inlines that the compiled code calls (ut::Abs<f32>, math::VEC3Dot, VEC3Scale, VEC3Sub),
  whose emptied `ASM` block left them returning an uninitialized register or writing nothing.
The lost alignments need no edit: none of the remaining buffers is read through its host address by a device
(the DSP's static zones have physical addresses of their own; AXOut.c's buffers are native_audio_sdk_overlay.py's).
"""

from collections.abc import Callable
from pathlib import Path

OGWS = Path('lib/ogws')
NW4R_INCLUDE = OGWS / 'include/nw4r'


def target_pc(native: str, console: str) -> str:
    return f'#if TARGET_PC\n{native}#else\n{console}#endif\n'


def compat_edits(edit: Callable[[Path, str, str], None]) -> None:
    # compat.h: #define __abs(...) 0
    console = '    align = __abs(align);\n'
    edit(OGWS / 'src/revolution/MEM/mem_frameHeap.c', console,
         target_pc('    align = __builtin_abs(align);\n', console))
    console = '        dn = __abs(da - xn);\n'
    edit(OGWS / 'src/revolution/WENC/wenc.c', console, target_pc('        dn = __builtin_abs(da - xn);\n', console))

    # compat.h: va_start(...) is empty and va_arg(v, t) is 0L; std::va_list is MSL's PowerPC record.
    console = ('    std::va_list argv;\n    u16 coefs[5];\n\n    va_start(argv, type);\n'
               '    for (i = 0; i < argc; i++) {\n        coefs[i] = va_arg(argv, s32);\n    }\n    va_end(argv);\n')
    native = ('    __builtin_va_list argv;\n    u16 coefs[5];\n\n    __builtin_va_start(argv, type);\n'
              '    for (i = 0; i < argc; i++) {\n        coefs[i] = __builtin_va_arg(argv, s32);\n    }\n'
              '    __builtin_va_end(argv);\n')
    edit(OGWS / 'src/nw4r/snd/snd_AxVoice.cpp', console, target_pc(native, console))

    # compat.h: ASM(...) is empty. Each function gets the C form of its paired-single block.
    algorithm = NW4R_INCLUDE / 'ut/ut_algorithm.h'
    opening = 'template <> f32 inline Abs(register f32 x) {\n'
    edit(algorithm, opening, opening + '#if TARGET_PC\n    return __builtin_fabsf(x);\n#else\n')
    edit(algorithm, '    return ax;\n}', '    return ax;\n#endif\n}')

    types = NW4R_INCLUDE / 'math/math_types.h'
    opening = 'inline f32 VEC3Dot(register const VEC3* pA, register const VEC3* pB) {\n'
    edit(types, opening, opening + '#if TARGET_PC\n'
         '    return (pA->x * pB->x + pA->y * pB->y) + pA->z * pB->z;\n#else\n')
    edit(types, '    return dot;\n}', '    return dot;\n#endif\n}')
    opening = ('inline VEC3* VEC3Scale(register VEC3* pOut, register const VEC3* pIn,\n'
               '                       register f32 scale) {\n')
    edit(types, opening, opening + '#if TARGET_PC\n'
         '    pOut->x = pIn->x * scale;\n    pOut->y = pIn->y * scale;\n    pOut->z = pIn->z * scale;\n'
         '    return pOut;\n#else\n')
    edit(types, '    return pOut;\n}\n\ninline VEC3* VEC3Sub(', '    return pOut;\n#endif\n}\n\ninline VEC3* VEC3Sub(')
    opening = ('inline VEC3* VEC3Sub(register VEC3* pOut, register const VEC3* pA,\n'
               '                     register const VEC3* pB) {\n')
    edit(types, opening, opening + '#if TARGET_PC\n'
         '    pOut->x = pA->x - pB->x;\n    pOut->y = pA->y - pB->y;\n    pOut->z = pA->z - pB->z;\n'
         '    return pOut;\n#else\n')
    edit(types, '    return pOut;\n}\n\ninline VEC3* VEC3Cross', '    return pOut;\n#endif\n}\n\ninline VEC3* VEC3Cross')
