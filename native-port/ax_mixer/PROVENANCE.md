# Provenance of the native AX mixer

This folder takes over the native AX mixer of **Recharged**, the PC port of Mario Strikers Charged:

- repository: [previouslevelgames/recharged](https://github.com/previouslevelgames/recharged);
- commit: `08290fd34e98c518f1651e195d94ccafdfd1849b` (local copy: `.local/references/recharged`);
- license: **CC0 1.0 Universal** for the project's own code (`LICENSE` and `LICENSES/README.md` of the repository). The files taken over here are Recharged's own code. They contain no Aurora code, no Dolphin code and no code from the game's decompilation.

## Files taken over

In `platform/`, copied from `src/platform/` at the commit above:

| File | State |
|---|---|
| `ax_frame_commands.cpp`, `.h` | identical |
| `ax_active_voice.cpp`, `.h` | identical |
| `ax_adpcm_samples.cpp`, `.h` | identical |
| `ax_native_filter.cpp`, `.h` | identical |
| `ax_studio_depop.cpp`, `.h` | identical |
| `ax_command_service.cpp`, `.h` | identical |
| `dsp_memory.h`, `dsp_memory_abi.h` | identical |
| `dsp_memory.cpp` | **modified**: two `TARGET_PC` adaptations (see below) |

In `include/`:

| File | Origin |
|---|---|
| `dolphin/os/OSNativeMemory.h` | Header created by Recharged's Aurora patch `0019-owned-native-static-and-mem2-physical-backing.patch`, completed by the patch `0106-expose-native-address-generation.patch`. Text identical to the header obtained after those two patches. |
| `revolution/thp/THPAdpcmStep.h` | Header created by Recharged's patch `mscharged-decomp/0093-share-original-dsp-adpcm-integer-step.patch`. Identical text. It contains the DSP-ADPCM equation of `THPAudio` (public algorithm of the format, taken from the Mario Strikers Charged decompilation). |

## Files specific to the port

- `fe10_ax_mixer.cpp`, `fe10_ax_mixer.h`: the glue between the port's fake DSP (`native-port/windows_audio.c`) and the mixer. It reproduces what Recharged's functional device (`ax_functional_device.cpp`, read but not copied) does: `NativeWindowedSinc4TapV1` filter, cold history at task start, one memory lock per frame, then `PrepareNativeAXCommandFrame` and `CommitNativeAXCommandFrame`.
- `include/dolphin/types.h`, `include/revolution/types.h` and `include/dolphin/os.h`: minimal headers that replace Aurora's for the files taken over. They declare the SDK integer types and the OS functions that are called, with Aurora's signatures.

The OS functions called by the mixer are defined outside this folder:

- `OSGetArenaLo` and `OSGetArenaHi` in `native-port/windows_arenas.c` (existing);
- `OSGetPhysicalMemSize`, `OSCachedToPhysical`, `OSPhysicalToCached` and the `OSNativeMemory` API in `native-port/windows_native_memory.c` (new). This file is written for the port. Its behavior follows Recharged's patches 0019 and 0106, read as documentation.

## Adaptations

- **`dsp_memory.cpp`, `RequireLive`** (`#if defined(TARGET_PC)` block). Recharged reads the MEM1 size back from the `OSBootInfo` placed at physical address 0. In the port, physical address 0 is the start of the MEM1 window of the game's arena (`windows_arenas.c`), and the arena starts 32 bytes further on. The `memorySize` field (offset 0x28) would therefore fall into the game's data there. The block compares against `OSGetPhysicalMemSize()` instead.
- **`dsp_memory.cpp`, owner thread** (7 December; new function `OwnerThread`, called by `RequireOwner` and `DetachNativeDSPMEM1`, and declaration of `fe10_os_is_running_game_thread`, under `#if defined(TARGET_PC)`). Recharged reserves region pinning and detaching for the thread that attached MEM1, that of its DSP. In the port, the fake DSP has no thread of its own: each frame runs on the game thread that holds the scheduler's token, at the safe point where the interrupt is taken (`windows_audio.c`). A region registered after startup was therefore refused if the next frame landed on another thread (bench `check-gfx-3`, probe `check_native_audio`). Under `TARGET_PC`, the owner is the thread that holds the token (`fe10_os_is_running_game_thread`, `windows_threads.c`). The scheduler runs only one game thread at a time, like the console. A host thread unknown to the scheduler is still refused. The original text is kept in the `#else` branch. Recharged's memory lock does not change.
- **Static regions** (in `windows_native_memory.c`, not in this folder). Recharged takes its reservations from the top of the MEM1 arena, before the game captures the arena. In the port, the arena window is already in place when the audio SDK starts. The regions are therefore placed after MEM2, starting at physical address 0x10000000 + MEM2 size (0x14000000), aligned to 32 bytes.
- **Errors** (in `windows_native_memory.c`). Recharged throws an exception for an unknown address. The port, called from C, stops the program (`OSPanic`). The mixer's own exceptions are caught in `fe10_ax_mixer.cpp` and returned as an error code.

## Build

`tools/native/native_ax_mixer.py`: `-std=c++20 -O2 -DTARGET_PC -DMSCHARGED_NATIVE -I native-port/ax_mixer -I native-port/ax_mixer/include`. The script is called by `tools/native/native_link_public.py` and by `tools/native/checks/check_native_audio.py`.
