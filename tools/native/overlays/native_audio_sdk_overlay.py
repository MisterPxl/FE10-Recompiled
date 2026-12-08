"""The original audio SDK (AX, AXFX, DSP) compiled for the Windows x64 port, and the native edits it needs.

The SDK sources of lib/ are compiled as they are, with three kinds of edits:
- the MSL integer types that hold a pointer or a size get the host width (they were `long`, 32 bits on Windows);
- the voice's user context (`AXVPB.userContext`, `AXAcquireVoice`) holds a host pointer, since nw4r stores an
  `AxVoice*` there and reads it back;
- the DSP registers become calls into the port's DSP (native-port/windows_audio.c): the console's mailbox, control
  register and interrupt acknowledgement are hardware that the PC does not have.

The AI library (ai.c) is not compiled: native-port/windows_audio.c provides AI from the host clock, because ai.c
is a set of register accesses (sample counter, DMA registers) that would all have to be emulated.

The DSP sees the console's physical addresses (dsp_address_edits): the command list (LIST_WRITE_32, the remote
output pointers), the parameter blocks' links (ADDRHI/ADDRLO) and the command list's mail hold OSCachedToPhysical of
the host address, which native-port/windows_native_memory.c defines under TARGET_PC (OSAddress.h): MEM1 at 0, MEM2
at 0x10000000, and after MEM2 the static zones each AX module registers for its own buffers, with the byte order the
DSP sees them in. nw4r's sample addresses go through the same OSCachedToPhysical (native_nw4r_overlay.py).
"""

from collections.abc import Callable
import json
from pathlib import Path
import re
import subprocess

# Units of units.json whose source is compiled (their renames give the game's names, fn_XXXXXXXX).
AUDIO_SDK_UNITS: tuple[str, ...] = (
    'lib/ogws/src/revolution/AX/AX.c',
    'lib/ogws/src/revolution/AX/AXAlloc.c',
    'lib/ogws/src/revolution/AX/AXAux.c',
    'lib/ogws/src/revolution/AX/AXCL.c',
    'lib/ogws/src/revolution/AX/AXOut.c',
    'lib/ogws/src/revolution/AX/AXSPB.c',
    'lib/ogws/src/revolution/AX/AXVPB.c',
    'lib/ogws/src/revolution/AX/AXProf.c',
    'lib/ogws/src/revolution/AXFX/AXFXHooks.c',
    'lib/ogws/src/revolution/AXFX/AXFXReverbHi.c',
    'lib/ogws/src/revolution/AXFX/AXFXSrcCoef.c',
    'lib/wiiplay/src/revolution/AXFX/AXFXReverbHiExp.c',
    'lib/wii-ipl/libs/RVL_SDK/src/axfx/AXFXChorusExp.c',  # nw4r::snd::FxChorus
    'lib/ogws/src/revolution/DSP/dsp.c',
    'lib/ogws/src/revolution/DSP/dsp_debug.c',
    'lib/ogws/src/revolution/DSP/dsp_task.c',
    # The Wii Remote speaker's ADPCM encoder, for nw4r::snd::RemoteSpeaker (arithmetic only).
    'lib/ogws/src/revolution/WENC/wenc.c',
    # MEM's frame heap, for nw4r's SoundHeap and AXFX work areas (snd_FrameHeap.cpp, snd_AxfxImpl.cpp). The
    # SDK code keeps addresses in uintptr_t already. The expanded and unit heaps stay native (windows_arenas.c).
    'lib/ogws/src/revolution/MEM/mem_frameHeap.c',
    'lib/ogws/src/revolution/MEM/mem_heapCommon.c',
    'lib/wiiplay/src/revolution/MEM/mem_list.c',
)
# Units whose functions the port provides natively under their SDK names (aliases still come from units.json).
AUDIO_NATIVE_UNITS: tuple[str, ...] = (
    'lib/ogws/src/revolution/AI/ai.c',
)

# OS names that the SDK objects call and native-port provides (windows_audio.c, windows_os.c, windows_threads.c).
# Where units.json renames one of them (the game calls it fn_XXXXXXXX), the game's name becomes an alias too.
NATIVE_OS_NAMES: frozenset[str] = frozenset({
    'OSDisableInterrupts', 'OSEnableInterrupts', 'OSRestoreInterrupts', '__OSSetInterruptHandler',
    '__OSGetInterruptHandler', '__OSUnmaskInterrupts', '__OSMaskInterrupts', 'OSClearContext',
    'OSSetCurrentContext', 'OSGetCurrentContext', 'OSInitThreadQueue', 'OSSleepThread', 'OSWakeupThread',
    'OSRegisterVersion', 'DCFlushRangeNoSync', 'DCStoreRange', 'DCStoreRangeNoSync', 'OSAllocFromHeap',
    'OSFreeToHeap', '__OSCurrHeap',
})

OGWS = Path('lib/ogws')
INCLUDE = OGWS / 'include'


def audio_aliases(units_json: Path) -> dict[str, str]:
    """The game's names (fn_XXXXXXXX, lbl_XXXXXXXX) of the audio SDK's functions and data, and of the OS
    functions the port provides, mapped to the names the native objects define."""
    units = {unit['name']: unit for unit in json.loads(units_json.read_bytes())['units']}
    aliases: dict[str, str] = {}
    for name in (*AUDIO_SDK_UNITS, *AUDIO_NATIVE_UNITS):
        aliases.update(units[name].get('renames') or {})
    for unit in units.values():
        aliases.update({game: real for game, real in (unit.get('renames') or {}).items() if real in NATIVE_OS_NAMES})
    bad = sorted(real for real in aliases.values() if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', real))
    if bad:
        raise ValueError(f'audio aliases to names that are not C identifiers: {bad}')
    return aliases


def write_audio_alias_object(units_json: Path, clang: Path, target: str, output: Path,
                             extra: dict[str, str] | None = None) -> int:
    """An object whose linker directives resolve each game name left undefined to the native definition
    (lld's /alternatename: used only when nothing defines the game name itself). Returns the alias count.
    `extra` adds aliases computed elsewhere (native_nw4r_aliases.py); the audio SDK's own take precedence."""
    aliases = {**(extra or {}), **audio_aliases(units_json)}
    source = output.with_suffix('.s')
    source.write_text('\t.section .drectve,"yni"\n' + ''.join(
        f'\t.ascii " -alternatename:{game}={real}"\n' for game, real in sorted(aliases.items())), encoding='utf-8')
    subprocess.run([str(clang), f'--target={target}', '-c', str(source), '-o', str(output)], check=True)
    return len(aliases)


# Console registers and low-memory globals that the SDK headers define at a fixed address (DECL_ADDRESS, empty
# outside CodeWarrior). Native objects would each define them: they become declarations, so that any use links
# to nothing and shows.
HARDWARE_DEFINITIONS: tuple[tuple[str, str], ...] = (
    ('revolution/AI/ai_hardware.h', 'volatile u32 DECL_HW_REGS(AI) DECL_ADDRESS(0xCD006C00);'),
    ('revolution/DSP/dsp_hardware.h', 'volatile u16 DECL_HW_REGS(DSP) DECL_ADDRESS(0xCC005000);'),
    ('revolution/EXI/EXIHardware.h',
     'volatile EXIChannelParam EXI_CHAN_PARAMS[EXI_MAX_CHAN] DECL_ADDRESS(0xCD006800);'),
    ('revolution/IPC/ipcHardware.h', 'volatile u32 DECL_HW_REGS(IPC_PPC) DECL_ADDRESS(0xCD000000);'),
    ('revolution/IPC/ipcHardware.h', 'volatile u32 DECL_HW_REGS(IPC) DECL_ADDRESS(0xCD800000);'),
    ('revolution/OS/OSHardware.h', '    type OS_##name DECL_ADDRESS(addr);'),
    ('revolution/OS/OSHardware.h', '    type OS_##name arr DECL_ADDRESS(addr);'),
    ('revolution/OS/OSHardware.h', 'volatile u32 DECL_HW_REGS(PI) DECL_ADDRESS(0xCC003000);'),
    ('revolution/OS/OSHardware.h', 'volatile u16 DECL_HW_REGS(MI) DECL_ADDRESS(0xCC004000);'),
    ('revolution/OS/OSHardware.h', 'volatile u32 DECL_HW_REGS(DI) DECL_ADDRESS(0xCD006000);'),
    ('revolution/SI/SIHardware.h', 'volatile u32 DECL_HW_REGS(SI) DECL_ADDRESS(0xCD006400);'),
    ('revolution/VI/vihardware.h', 'volatile u16 DECL_HW_REGS(VI) DECL_ADDRESS(0xCC002000);'),
)


def audio_sdk_edits(edit: Callable[[Path, str, str], None]) -> None:
    for library in ('ogws', 'wiiplay'):
        for header, definition in HARDWARE_DEFINITIONS:
            indent = definition[:len(definition) - len(definition.lstrip())]
            edit(Path('lib') / library / 'include' / header, definition, f'{indent}extern {definition.lstrip()}')

    # MEM's frame heap rounds its bounds with these macros, through u32: a host address keeps its width.
    macros = INCLUDE / 'macros.h'
    edit(macros, '    ((void*)((((u32)(x)) + (align) - 1) & (~((align) - 1))))',
         '    ((void*)((((uintptr_t)(x)) + (align) - 1) & (~(uintptr_t)((align) - 1)))) /* TARGET_PC */')
    edit(macros, '#define ROUND_DOWN_PTR(x, align) ((void*)(((u32)(x)) & (~((align) - 1))))',
         '#define ROUND_DOWN_PTR(x, align) ((void*)(((uintptr_t)(x)) & (~(uintptr_t)((align) - 1)))) /* TARGET_PC */')

    # The IPL SDK (AXFXChorusExp.c) declares the clocks the same way; native-port/windows_os.c defines them.
    ipl_os = Path('lib/wii-ipl/libs/RVL_SDK/include/revolution/os.h')
    for clock in ('u32 __OSBusClock ADDRESS(', 'u32 __OSCoreClock ADDRESS('):
        edit(ipl_os, f'\n{clock}', f'\nextern {clock}')

    for library in ('ogws', 'wiiplay'):
        stddef = Path('lib') / library / 'include/MSL/stddef.h'
        edit(stddef, 'typedef signed long intptr_t;\ntypedef unsigned long uintptr_t;\ntypedef intptr_t ptrdiff_t;',
             'typedef __INTPTR_TYPE__ intptr_t;\ntypedef __UINTPTR_TYPE__ uintptr_t;\n'
             'typedef __PTRDIFF_TYPE__ ptrdiff_t;')
        edit(stddef, 'typedef unsigned long size_t;', 'typedef __SIZE_TYPE__ size_t;')

    # nw4r keeps its AxVoice* in the voice's user context and casts it back in the voice callback.
    edit(INCLUDE / 'revolution/AX/AXVPB.h', '    u32 userContext;          // at 0x14',
         '    uintptr_t userContext;    // at 0x14 (host pointer on the PC)')
    for path in (INCLUDE / 'revolution/AX/AXAlloc.h', OGWS / 'src/revolution/AX/AXAlloc.c'):
        edit(path, 'AXAcquireVoice(u32 prio, AXVoiceCallback callback, u32 userContext)',
             'AXAcquireVoice(u32 prio, AXVoiceCallback callback, uintptr_t userContext)')

    dsp = OGWS / 'src/revolution/DSP/dsp.c'
    edit(dsp, '#include <revolution/OS.h>\n',
         '#include <revolution/OS.h>\n\n'
         '/* TARGET_PC: the DSP registers are the port\'s DSP (native-port/windows_audio.c). */\n'
         'BOOL fe10_dsp_mail_to_dsp_full(void);\nBOOL fe10_dsp_mail_from_dsp_full(void);\n'
         'u32 fe10_dsp_read_mail_from_dsp(void);\nvoid fe10_dsp_send_mail_to_dsp(u32 mail);\n'
         'void fe10_dsp_assert_cpu_interrupt(void);\nvoid fe10_dsp_reset(void);\n')
    edit(dsp, '    return (DSP_HW_REGS[DSP_DSPMBOX_H] & DSP_DSPMBOX_H_STATUS) != 0;',
         '    return fe10_dsp_mail_to_dsp_full();')
    edit(dsp, '    return (DSP_HW_REGS[DSP_CPUMBOX_H] & DSP_CPUMBOX_H_STATUS) != 0;',
         '    return fe10_dsp_mail_from_dsp_full();')
    edit(dsp, '    return (DSPMail)(DSP_HW_REGS[DSP_CPUMBOX_H] << 16 |\n                     DSP_HW_REGS[DSP_CPUMBOX_L]);',
         '    return (DSPMail)(uintptr_t)fe10_dsp_read_mail_from_dsp();')
    edit(dsp, '    DSP_HW_REGS[DSP_DSPMBOX_H] = ((uintptr_t)mail) >> 16 & 0xFFFF;\n'
              '    DSP_HW_REGS[DSP_DSPMBOX_L] = ((uintptr_t)mail) & 0xFFFF;',
         '    fe10_dsp_send_mail_to_dsp((u32)(uintptr_t)mail);')
    edit(dsp, '    DSP_HW_REGS[DSP_CSR] =\n        (DSP_HW_REGS[DSP_CSR] &\n'
              '         ~(DSP_CSR_AIDINT | DSP_CSR_ARINT | DSP_CSR_DSPINT)) |\n        DSP_CSR_PIINT;',
         '    fe10_dsp_assert_cpu_interrupt();')
    edit(dsp, '    DSP_HW_REGS[DSP_CSR] =\n        (DSP_HW_REGS[DSP_CSR] &\n'
              '         ~(DSP_CSR_AIDINT | DSP_CSR_ARINT | DSP_CSR_DSPINT)) |\n        DSP_CSR_RES;\n\n'
              '    DSP_HW_REGS[DSP_CSR] &=\n'
              '        ~(DSP_CSR_HALT | DSP_CSR_AIDINT | DSP_CSR_ARINT | DSP_CSR_DSPINT);',
         '    fe10_dsp_reset(); /* TARGET_PC: reset, then run (HALT cleared) */')

    task = OGWS / 'src/revolution/DSP/dsp_task.c'
    edit(task, 'DSPTask* __DSP_curr_task;',
         'void fe10_dsp_acknowledge_interrupt(void); /* TARGET_PC */\n\nDSPTask* __DSP_curr_task;')
    edit(task, '    DSP_HW_REGS[DSP_CSR] =\n        (DSP_HW_REGS[DSP_CSR] & ~(DSP_CSR_AIDINT | DSP_CSR_ARINT)) |\n'
               '        DSP_CSR_DSPINT;',
         '    fe10_dsp_acknowledge_interrupt();')

    dsp_address_edits(edit)


OS_ADDRESS_CONSOLE = '''static inline void* OSPhysicalToCached(u32 ofs) {
    return (void*)(ofs + 0x80000000);
}

static inline void* OSPhysicalToUncached(u32 ofs) {
    return (void*)(ofs + 0xC0000000);
}

static inline void* OSCachedToPhysical(const void* ofs) {
    return (u8*)ofs - 0x80000000;
}
'''
# Same functions and encoding numbers as native-port/windows_native_memory.h; the SDK's shapes are kept (nw4r
# assigns OSCachedToPhysical's result to a pointer).
OS_ADDRESS_NATIVE = '''/* TARGET_PC: host addresses. The console's physical space (MEM1 at 0, MEM2 at 0x10000000, the DSP's static
 * zones after MEM2) is native-port/windows_native_memory.c's. */
u32 fe10_os_cached_to_physical(const void* address);
void* fe10_os_physical_to_cached(u32 physical);
typedef enum fe10_dsp_encoding {
    FE10_DSP_RAW_BYTES = 0,
    FE10_DSP_NATIVE_U16 = 1,
    FE10_DSP_NATIVE_U32 = 2,
    FE10_DSP_AX_PARAMETER_BLOCKS = 3,
    FE10_DSP_AX_STUDIO = 4
} fe10_dsp_encoding;
u32 fe10_dsp_register_static(const char* name, const void* address, u32 bytes, int writable,
                             fe10_dsp_encoding encoding);

static inline void* OSPhysicalToCached(u32 ofs) {
    return fe10_os_physical_to_cached(ofs);
}

static inline void* OSPhysicalToUncached(u32 ofs) {
    return fe10_os_physical_to_cached(ofs);
}

static inline void* OSCachedToPhysical(const void* ofs) {
    return (void*)(__UINTPTR_TYPE__)fe10_os_cached_to_physical(ofs);
}
'''


def dsp_address_edits(edit: Callable[[Path, str, str], None]) -> None:
    """The addresses AX hands the DSP become physical, and each AX module registers the buffers the DSP reads or
    writes where it initializes them (the encoding is how the DSP's big-endian bus sees their native fields)."""
    edit(INCLUDE / 'revolution/OS/OSAddress.h', OS_ADDRESS_CONSOLE, OS_ADDRESS_NATIVE)
    ax = OGWS / 'src/revolution/AX'

    vpb = ax / 'AXVPB.c'
    edit(vpb, '#define ADDRHI(x) (((uintptr_t)x) >> 16 & 0xFFFF)\n#define ADDRLO(x) (((uintptr_t)x) & 0xFFFF)',
         '/* TARGET_PC: the DSP links the parameter blocks by physical address. */\n'
         '#define ADDRHI(x) (((uintptr_t)OSCachedToPhysical((const void*)(x))) >> 16 & 0xFFFF)\n'
         '#define ADDRLO(x) (((uintptr_t)OSCachedToPhysical((const void*)(x))) & 0xFFFF)')
    edit(vpb, '    __AXVPB = __s_AXVPB;\n\n    __AXVPBInitCommon();',
         '    __AXVPB = __s_AXVPB;\n\n'
         '    /* TARGET_PC */\n'
         '    fe10_dsp_register_static("AXPB", __s_AXPB, sizeof(__s_AXPB), TRUE, FE10_DSP_AX_PARAMETER_BLOCKS);\n'
         '    fe10_dsp_register_static("AXITD", __s_AXITD, sizeof(__s_AXITD), TRUE, FE10_DSP_RAW_BYTES);\n\n'
         '    __AXVPBInitCommon();')

    edit(ax / 'AXSPB.c', 'void __AXSPBInit(void) {\n',
         'void __AXSPBInit(void) {\n'
         '    /* TARGET_PC */\n'
         '    fe10_dsp_register_static("AXStudio", &__AXStudio, sizeof(__AXStudio), FALSE, FE10_DSP_AX_STUDIO);\n\n')

    edit(ax / 'AXAux.c', '    u32* bufferC = (u32*)__AXBufferAuxC;\n',
         '    u32* bufferC = (u32*)__AXBufferAuxC;\n\n'
         '    /* TARGET_PC */\n'
         '    fe10_dsp_register_static("AXAuxA", __AXBufferAuxA, sizeof(__AXBufferAuxA), TRUE, FE10_DSP_NATIVE_U32);\n'
         '    fe10_dsp_register_static("AXAuxB", __AXBufferAuxB, sizeof(__AXBufferAuxB), TRUE, FE10_DSP_NATIVE_U32);\n'
         '    fe10_dsp_register_static("AXAuxC", __AXBufferAuxC, sizeof(__AXBufferAuxC), TRUE, FE10_DSP_NATIVE_U32);\n')

    cl = ax / 'AXCL.c'
    edit(cl, '#define LIST_WRITE_32(x)                                                       \\\n'
             '    do {                                                                       \\\n'
             '        __AXWriteToCommandList((x) >> 16);                                     \\\n'
             '        __AXWriteToCommandList((x));                                           \\\n'
             '    } while (0)',
         '/* TARGET_PC: every 32-bit word of the list is an address, physical for the DSP. */\n'
         '#define LIST_WRITE_32(x)                                                       \\\n'
         '    do {                                                                       \\\n'
         '        u32 physical = (u32)(uintptr_t)OSCachedToPhysical((const void*)(x));   \\\n'
         '        __AXWriteToCommandList(physical >> 16);                                \\\n'
         '        __AXWriteToCommandList(physical);                                      \\\n'
         '    } while (0)')
    # __AXOutNewFrame and __AXOutInit pass the remote outputs as an array of pointers (8 bytes each on the PC).
    edit(cl, '    LIST_WRITE_16(COMMAND_WM_OUTPUT);\n',
         '    LIST_WRITE_16(COMMAND_WM_OUTPUT); /* TARGET_PC: rmt holds four pointers */\n')
    edit(cl, 'LIST_WRITE_32(((u32*)rmt)[', 'LIST_WRITE_32(((void**)rmt)[')
    edit(cl, 'void __AXClInit(void) {\n',
         'void __AXClInit(void) {\n'
         '    /* TARGET_PC */\n'
         '    fe10_dsp_register_static("AXCommandLists", __AXCommandList, sizeof(__AXCommandList), TRUE,\n'
         '                             FE10_DSP_NATIVE_U16);\n\n')

    out = ax / 'AXOut.c'
    # decomp/compat.h defines __attribute__(...) away under clang, so ALIGN(32) aligns nothing. The AI takes its
    # DMA address in 32-byte units (windows_audio.c, as the console's register): a 16-byte-aligned output buffer
    # played 16 bytes of the neighbouring memory at the start of every block. __attribute is the same keyword.
    edit(out, ' ALIGN(32);', ' __attribute((aligned(32))); /* TARGET_PC */')
    edit(out, '    DSP_SEND_MAIL_SYNC(list);',
         '    DSP_SEND_MAIL_SYNC(OSCachedToPhysical(list)); /* TARGET_PC: physical */')
    edit(out, '    __AXOutInitDSP();\n',
         '    /* TARGET_PC */\n'
         '    fe10_dsp_register_static("AXStereoPCM16", __AXOutBuffer, sizeof(__AXOutBuffer), TRUE,\n'
         '                             FE10_DSP_NATIVE_U16);\n'
         '    fe10_dsp_register_static("AXSurround32", __AXOutSBuffer, sizeof(__AXOutSBuffer), TRUE,\n'
         '                             FE10_DSP_NATIVE_U32);\n'
         '    fe10_dsp_register_static("AXRemotePCM16", __AXRmtOutBuffer, sizeof(__AXRmtOutBuffer), TRUE,\n'
         '                             FE10_DSP_NATIVE_U16);\n\n'
         '    __AXOutInitDSP();\n')
