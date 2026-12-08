# Port status

As of December 2026. How to build and run: [BUILD.md](BUILD.md). Findings on FE10's formats and systems:
[porting-notes.md](porting-notes.md). Project direction: [AGENTS.md](../AGENTS.md).

## Summary

FE10 (RFEE01, revision 1) compiles for Windows x64, and its compiled `main` runs on a test bench. It reads the
disc through Aurora, initialises the original sound stack, runs the game's process (proc) scripts and plays
the opening movie without a fault, with colours verified against `gop.thp`. Scripted input (`wpad0 PLUS`) skips
the movie and reaches the next scene, where the bench crashes in `fn_80291188` (`strcmp`, called from
`fn_801194FC` / `fn_80109DF8`). No logo, title screen, menu, map or battle has been displayed yet. **The game
is not playable.** The bench is not a finished program: 629 symbols are still unresolved, and each becomes a
stub that stops the program when called. Nothing has been compared with a Wii or Dolphin run, except that a
probe reads a real Dolphin save and writes it back byte for byte. macOS has not been tried.

A *probe* is a small program under `tools/` that tests one subsystem (`check_native_*`). The *bench*
(`check_native_main_after_display.py`) links the whole game and runs `main`. "Runs" below means on one of
them; "verified" means compared with a named reference.

## Status by area

| Area | State | Current blocking point |
| --- | --- | --- |
| Build (compile) | Done for Windows x64 | None (Windows x64); macOS untried |
| Link | In progress | 629 unresolved symbols; no standalone executable |
| Boot | Runs | Skips opening movie with scripted input, then crashes in `fn_80291188` (`fn_801194FC` / `fn_80109DF8`) |
| Graphics | In progress | Logos not seen; two `GXEnd` vertex-size warnings per frame |
| Audio | In progress | The game has not requested a sound yet; sound objects not ported |
| Video (THP) | In progress | Opening movie colours verified against `gop.thp`; movie sound and pacing in the game not checked |
| Saves | In progress | Save and load not reached in the game |
| Input | In progress | Scripted `wpad0 PLUS` skips opening movie; real controller untried |
| Game logic | In progress | Layout and ABI issues across the code |

- **Build.** All 2,903 translation units compile with LLVM-MinGW clang, with 0 errors: the per-function game
  sources of the public base (`TARGET_PC=1`, `FE10_NONMATCHING`) and library sources from `lib/` (audio SDK,
  nw4r snd, MEM, SC). PC changes come from `native-port/` and from Python overlays under `tools/` that write
  `#if TARGET_PC` blocks into a generated copy of the tree.
- **Link.** The strict link (game, fallback lot, `native-port/`, Aurora bridge) leaves 629 unresolved symbols
  and 0 duplicates, mostly DOL data labels (`lbl_*`) and virtual tables. DOL data whose layout was measured is
  placed at link time.
- **Boot.** `main` reads about 30 files from the disc, unpacks compressed ones, builds the game font, starts the
  sound system and enters the per-frame loop at 60 fps. Loaded files were not compared with the disc. Static
  constructors of the DOL: 6 of 55 handled.
- **Graphics.** GX and VI come from Aurora (Dawn, Direct3D 12) through a bridge DLL built from
  `native-port/aurora/`. Texture objects keep the 0x20-byte console layout through an adapter; TPL binding is
  native; the game's direct GX FIFO writes go to Aurora. Frames can be captured (`FE10_CAPTURE_DIR`) or shown
  (`FE10_WINDOW=1`). The opening movie renders with all three Y/U/V planes and verified RGB colours (39–48 dB
  per channel against `gop.thp`); the logos were never seen; Aurora warns twice per frame about `GXEnd` vertex
  sizes. The HOME menu is a native stand-in with no menu.
- **Audio.** The original AX, AXFX, DSP and nw4r snd code runs on a silent fake DSP plus the AX mixer of
  Recharged (CC0, `native-port/ax_mixer/`), with host output. In a probe, disc sounds and a stream played
  through nw4r match a model of the mixer exactly and an independent ADPCM decoding within 2.63 LSB. On the
  bench, the game requested no sound before the movie. `SoundArchivePlayer` is an approximation: 30 of its 32
  functions are byte-identical to FE10.
- **Video (THP).** The game's own movie player is compiled with an overlay, on Aurora's decoders with the
  console's quarter IDCT. In a probe, two disc movies play to the end: sound identical to a transcription of the
  SDK's `THPAudioDecode`, images about 50 dB from an exact JPEG decoding. In the game, movie sound and pacing
  are not checked.
- **Saves.** A native NAND service stores files in a host folder (`FE10_NAND_ROOT`); CARD reports no card. The
  save code writes the console's bytes. A probe reads a real Dolphin save and rewrites the system block, slot
  headers, name tables and game state byte for byte; units, convoy and traps were fixed by reading code only.
  No save has been created or loaded in the game.
- **Input.** `native-port/aurora/input.c` provides `WPADProbe`, `KPADRead` and `PADRead`. Scripted inputs
  (`FE10_INPUT_SCRIPT`) reach the game's per-frame read. Real controllers and the keyboard come from Aurora,
  are read only with `FE10_WINDOW=1`, and were never tried. No key gives the Wii Remote's B (right mouse button).
- **Game logic.** 354 proc scripts of the DOL are converted at link time and checked against the DOL. Of 179
  groups of proc data in the Wii layout, 139 are converted. Known risks: bit-field order (MWCC and clang
  allocate bits in opposite orders), C++ types defined differently in different files (1 fixed, 9 more found),
  float arguments declared in another order than the definition, Wii structures with 4-byte pointers read in place.

## Remaining decompilation

- **Reference build.** 8,929 of 9,187 game functions have an exact source; **258 do not** (4 December 2026,
  pinned upstream commit). The rebuilt `main.dol` is identical to the original. 890 functions are linked as
  PowerPC assembly, 691 of which already have an exact source.
- **Native build: no assembly.** PowerPC code cannot run on x64. Each function's own source file is compiled,
  so the 8,929 exact sources are used as C or C++.
- **C fallbacks.** The 258 gaps come from a *fallback lot* built in one command by `native_fallbacks.py` from
  `public-base/fallbacks/`: 129 upstream `equiv/`, 45 upstream `wip/` (38 with minimal portability patches), and
  84 self-contained CC0 stand-ins. **None has been checked to behave like the original.** Native overlays adapt
  the resource manager, heap, movie player, GX FIFO and float argument order automatically at build time.
- **Library code.** `SoundArchivePlayer` is approximated. `fn_80291CEC` (`itoa`), `fn_80290EAC` (`rand`),
  `vsprintf` (`fn_80290C84`) and `fprintf` (`fn_80290B48` + `__files`) are implemented in `native-port/windows_msl.c`.

## Open tasks

In priority order. The immediate priorities are tracked in the
[Next Objectives milestone](https://github.com/MisterPxl/FE10-Recompiled/milestone/1)
([#5](https://github.com/MisterPxl/FE10-Recompiled/issues/5),
[#7](https://github.com/MisterPxl/FE10-Recompiled/issues/7),
[#2](https://github.com/MisterPxl/FE10-Recompiled/issues/2)). *Good first task* marks self-contained items.

**1. Get past the opening movie**

- [x] Fix the movie's colours, channel by channel against the reference of `check_native_thp_player`
  ([#5](https://github.com/MisterPxl/FE10-Recompiled/issues/5)). Fixed by patching fallback `fn_80021EF8` and
  `fn_8002230C` to share the `lbl_803BF878`..`lbl_803BFAD8` GX state cache symbols with `fn_80021754.c`.
- [ ] Run the bench past the movie with scripted inputs and captures; fix the next blocker (`fn_80291188` /
  `strcmp` crash from `fn_801194FC` <- `fn_80109DF8` right after skipping the movie with `wpad0 PLUS`).
- [ ] Explain the two `GXEnd` warnings per frame and the missing logos.

**2. Correctness across the code**

- [ ] Apply the bit-field decision ([AGENTS.md](../AGENTS.md)): finish and plug in `native_bitfield_overlay.py`
  and `native_bitfield_exceptions_overlay.py` (written, unplugged), then rerun the bit-field, save,
  Dolphin-save, NAND, proc-payload and display probes and the bench
  ([#7](https://github.com/MisterPxl/FE10-Recompiled/issues/7)).
- [ ] Finish `native_odr_overlay.py` (written, never plugged in). Types used by a fallback must stay shared
  (`LogE::clear` broke). Reach zero unexplained collisions (`Col::operator=`, `Slot::operator=`), then decide on
  removing `native_unit_slot_overlay.py` ([#7](https://github.com/MisterPxl/FE10-Recompiled/issues/7)).
- [ ] Extend `native_float_abi_inventory.py` from bridge calls to calls between game functions (decided: after
  the movie colours and the missing GX exports).
- [ ] Convert the 40 remaining proc data groups, and procs with a Wii `pad[0x30]` header, as they are reached.
- [ ] Place the remaining DOL tables as needed: 49 static constructors, 414 virtual tables, 375 mixed tables.

**3. Reproducible build** ([BUILD.md](BUILD.md))

- [x] Rebuild the fallback lot in one command from a fresh clone, without the private workshop (`public-base/fallbacks/` + `native_fallbacks.py`).
- [x] Script the DOL label inventory and layout measurements the link reuses (`tools/native/dol/native_dol_generate.py`).
- [x] *Good first task:* make the hard-coded paths of the `run_native_*.ps1` launchers parameters (`native_env.ps1` + optional `.local/native-config.ps1`).
- [x] *Good first task:* record the Aurora bridge configure command and add a Python requirements file (`build_aurora_bridge.ps1`, `requirements.txt`).
- [x] Document the reference toolchain install in `.tools/decomp-toolchains/` ([BUILD.md](BUILD.md)).
- [ ] Produce a game executable that is not the bench.

**4. Subsystems**

- [ ] Audio, first game sound (read from code, not run): sound object virtual tables (`lbl_80391180` to
  `lbl_80391888`) unresolved, Wii-sized sound objects in `fn_80251838.cpp`, inconsistent prototypes of
  `fn_80251838`, `SeqSound::SetChannelPriority` unresolved. Then stereo and looping streams, effects, MIX and
  SEQ/SYN (not compiled), mixer CPU cost.
- [ ] Saves in the game: create, reload, load a Dolphin save; run the unverified sections; type of the
  0x1000-byte block `a70`.
- [ ] GX exports: `GXSetTevColor`, `GXSetArray`/`GXSetVtx*v` (byte order), display lists (`fn_80018888`),
  `GXCopyTex` prototype, `GXSetCurrentGXThread`; `fn_8014348C` and two fallbacks pass a pointer to `GXSetTevKColor`.
- [x] *Good first task:* implement `fn_80291CEC`, `rand`, `vsprintf` and `fprintf` in the native C library
  layer, with cases in `check_native_msl`.
- [ ] Input: try a real controller with `FE10_WINDOW=1`; check the `KPADStatus` layout.
- [ ] Smaller gaps: libm differs from fdlibm in the last bit; SC returns only the language (English);
  `dictionaryF.bin` is opened under English; ROM font ANSI only; bytes after a file's end read as zeros;
  `mtx44.c` rounding not compared with the console.

**5. Validation and platforms**

- [ ] Compare with Dolphin: boot, movie, menus, saves, then a full playthrough.
- [ ] List timing dependencies (frame rate, simulation pacing) before changing any.
- [ ] macOS ARM64: native build never tried; the reference chain's macOS path never run.

**6. Decompilation**

- [ ] Update from upstream regularly; rerun the chain for both revisions.
- [ ] Check that the C fallbacks behave like the original (exactness not required).
- [ ] Match the remaining 258 functions (`public-base/overlay/`, one file per function, or upstream in
  [Cenzo239/radiant-dawn-decomp](https://github.com/Cenzo239/radiant-dawn-decomp);
  [#2](https://github.com/MisterPxl/FE10-Recompiled/issues/2)). 28 of our files are offered in
  [Cenzo239/radiant-dawn-decomp#4](https://github.com/Cenzo239/radiant-dawn-decomp/pull/4).
- [ ] Find why some functions with an exact source stay linked as assembly.
- [ ] Check the license of `lib/mhtri` in the public project.

## Open decisions

- **Windows architecture and minimum OS versions.** All work targets x64, but 32 or 64 bits is not formally
  decided; no minimum Windows or macOS version is set.
- **Game revision.** Revision 1 is the working base; revision 0 is rebuilt from it. Supporting revision 0, 1 or
  both is open. The bench has run revision 1 code with a revision 0 disc image.
- **Publication scope.** Port layer and patches only, or also the reconstructed source. The derived tree is
  generated, not committed.
- **Convention for PC changes.** In practice, overlays write `#if TARGET_PC` blocks and keep the console code in
  `#else`. Not formally fixed (patch series as in Recharged, or inline blocks as in Dusklight).
- **`compat.h` under clang** neutralises every `__attribute__` and `va_start`/`va_arg` in the natively compiled
  `lib/ogws`. The seven known effects are fixed locally; a global fix is undecided.
- **`GXTexObj` size.** An adapter keeps the 0x20-byte console layout for now; compiling with Aurora's headers,
  as Dusklight does, is to be reconsidered later.
- **Upstream.** Whether to ask the public project's author to publish their port definitions (`ptr32`,
  `p32arg`, `FE10_PROTO`, 32-bit address window), and how often to update. Contributing: waiting for a larger batch.

Already decided: Windows first, then macOS; the public decompilation (revision 1) as code base; CC0; saves
byte-compatible with the console; the mixed bit-field approach ([AGENTS.md](../AGENTS.md)); the game's own movie
player ported; the original audio SDK on a fake DSP; a native HOME menu stand-in now, the original later.
