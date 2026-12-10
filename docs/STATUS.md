# Port status

> **Archived:** Active Windows x64 porting has moved to
> [`MisterPxl/fe10dc-port`](https://github.com/MisterPxl/fe10dc-port) (`win64` branch), forked from
> [`Cenzo239/fe10dc-port`](https://github.com/Cenzo239/fe10dc-port). The notes below reflect the final state of
> this earlier prototype before archiving.

As of December 2026. How to build and run: [BUILD.md](BUILD.md). Findings on FE10's formats and systems:
[porting-notes.md](porting-notes.md). Project direction: [AGENTS.md](../AGENTS.md).

## Summary

FE10 (RFEE01, revision 1) compiles for Windows x64, and its compiled `main` runs on a test bench. It reads the
disc through Aurora, initialises the original sound stack, runs the game's process (proc) scripts and plays
the opening movie without a fault, with colours verified against `gop.thp`. Scripted input (`wpad0 PLUS`) skips
the movie and reaches the **title screen**, with the title background artwork rendering and the title BGM
playing through `nw4r::snd` and the AX mixer. Around frame ~275, when the 3D title logo/emblem models
(`EID_TITLE1`..`EID_TITLE3`) load, the bench crashes in `fn_80017FD0` (`GMatSet` `.gs` resource read as
host-endian fields and native pointers, [#8](https://github.com/MisterPxl/FE10-Recompiled/issues/8)). No main
menu, map or battle has been displayed yet. **The game is not playable.** The bench is not a finished program:
629 symbols are still unresolved, and each becomes a stub that stops the program when called. Nothing has been
compared with a Wii or Dolphin run, except that a probe reads a real Dolphin save and writes it back byte for
byte. macOS has not been tried.

A *probe* is a small program under `tools/` that tests one subsystem (`check_native_*`). The *bench*
(`check_native_main_after_display.py`) links the whole game and runs `main`. "Runs" below means on one of
them; "verified" means compared with a named reference.

## Status by area

| Area | State | Current blocking point |
| --- | --- | --- |
| Build (compile) | Done for Windows x64 | None (Windows x64); macOS untried |
| Link | In progress | 629 unresolved symbols; no standalone executable ([#17](https://github.com/MisterPxl/FE10-Recompiled/issues/17)) |
| Boot & Title | Runs to title screen | Title background & BGM work; crashes at frame ~275 loading 3D logo `GMatSet` in `fn_80017FD0` ([#8](https://github.com/MisterPxl/FE10-Recompiled/issues/8)) |
| Graphics | In progress | `GMatSet` (`.gs`) layout ([#8](https://github.com/MisterPxl/FE10-Recompiled/issues/8)); boot logos missing; two `GXEnd` warnings per frame ([#10](https://github.com/MisterPxl/FE10-Recompiled/issues/10)) |
| Audio | In progress | Title BGM plays via `nw4r::snd` + AX mixer; menu SFX, looping/stereo streams & THP audio unverified ([#18](https://github.com/MisterPxl/FE10-Recompiled/issues/18)) |
| Video (THP) | In progress | Opening movie colours verified against `gop.thp`; movie sound and pacing in the game not checked ([#18](https://github.com/MisterPxl/FE10-Recompiled/issues/18)) |
| Saves | In progress | Save and load not reached in the game ([#14](https://github.com/MisterPxl/FE10-Recompiled/issues/14)) |
| Input | In progress | Scripted `wpad0 PLUS` skips opening movie; real controller/keyboard untried ([#9](https://github.com/MisterPxl/FE10-Recompiled/issues/9)) |
| Game logic | In progress | Layout and ABI issues across the code ([#7](https://github.com/MisterPxl/FE10-Recompiled/issues/7), [#12](https://github.com/MisterPxl/FE10-Recompiled/issues/12)) |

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
  bench, the title BGM now plays through `nw4r::snd` and the AX mixer via native `SndCfg`/`SndPlay`
  handling (`native_audio_lifecycle.h` / `nw4r_sound_objects.cpp`). `SoundArchivePlayer` is an
  approximation: 30 of its 32 functions are byte-identical to FE10.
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

Tracked by playable milestones on GitHub. *Good first task* marks self-contained items.

**1. [M1: Title Screen & Main Menu](https://github.com/MisterPxl/FE10-Recompiled/milestone/2)**

- [x] Fix the movie's colours, channel by channel against the reference of `check_native_thp_player`
  ([#5](https://github.com/MisterPxl/FE10-Recompiled/issues/5)). Fixed by patching fallback `fn_80021EF8` and
  `fn_8002230C` to share the `lbl_803BF878`..`lbl_803BFAD8` GX state cache symbols with `fn_80021754.c`.
- [x] Reach the title screen past the opening movie skip with title background rendering and title BGM playing
  through `nw4r::snd` + AX mixer (`ModelDef`, archive FE query offsets, Window `Layout`/`Part` `.cms` views,
  `SndCfg`/`SndPlay`, and `TitleProc` `ModelProc`/`ModelData` x64 offsets).
- [ ] Fix `GMatSet` (`.gs`) big-endian layout and 3D title logo loading (`fn_80017FD0` crash around frame ~275,
  [#8](https://github.com/MisterPxl/FE10-Recompiled/issues/8)).
- [ ] *Good first task:* validate real controller & keyboard input (`FE10_WINDOW=1`), map Wii Remote B, and
  audit `KPADStatus` ([#9](https://github.com/MisterPxl/FE10-Recompiled/issues/9)).
- [ ] Fix the two per-frame `GXEnd` vertex-size warnings and missing boot logos
  ([#10](https://github.com/MisterPxl/FE10-Recompiled/issues/10)).
- [ ] Navigate from the Title Screen into a working Main Menu
  ([#11](https://github.com/MisterPxl/FE10-Recompiled/issues/11)).

**2. [M2: Saves, New Game & Core x64 Correctness](https://github.com/MisterPxl/FE10-Recompiled/milestone/3)**

- [ ] Apply the bit-field decision ([AGENTS.md](../AGENTS.md)) and finish `native_odr_overlay.py`: plug in
  `native_bitfield_overlay.py`, `native_bitfield_exceptions_overlay.py`, and `native_odr_overlay.py`, reach
  zero unexplained collisions, and rerun all probes and the bench
  ([#7](https://github.com/MisterPxl/FE10-Recompiled/issues/7)).
- [ ] Extend `native_float_abi_inventory.py` from bridge calls to calls between game functions
  ([#12](https://github.com/MisterPxl/FE10-Recompiled/issues/12)).
- [ ] Saves in the game: create, reload, load a Dolphin save; run the unverified sections; identify the
  0x1000-byte block `a70` ([#14](https://github.com/MisterPxl/FE10-Recompiled/issues/14)).
- [ ] Remaining GX exports: `GXSetTevColor`, `GXSetArray`/`GXSetVtx*v` (byte order), display lists
  (`fn_80018888`), `GXCopyTex` prototype, `GXSetCurrentGXThread`; `fn_8014348C` and two fallbacks passing a
  pointer to `GXSetTevKColor` ([#16](https://github.com/MisterPxl/FE10-Recompiled/issues/16)).
- [ ] Audio & THP verification: menu SFX, stereo/looping streams, THP movie audio and pacing in-game,
  `SeqSound::SetChannelPriority`, effects, MIX and SEQ/SYN, mixer CPU cost
  ([#18](https://github.com/MisterPxl/FE10-Recompiled/issues/18)).
- [ ] Smaller gaps: libm differs from fdlibm in the last bit; SC returns only the language (English);
  `dictionaryF.bin` is opened under English; ROM font ANSI only; bytes after a file's end read as zeros;
  `mtx44.c` rounding not compared with the console.

**3. [M3: First Playable Chapter (Prologue)](https://github.com/MisterPxl/FE10-Recompiled/milestone/4)**

- [ ] Convert the 40 remaining proc data groups, procs with a Wii `pad[0x30]` header, and remaining DOL tables
  as reached: 49 static constructors, 414 virtual tables, 375 mixed tables
  ([#13](https://github.com/MisterPxl/FE10-Recompiled/issues/13)).
- [ ] Reach and play the Prologue (Part 1: Under Gray Skies) end-to-end: map, dialogues, combat, chapter clear,
  and post-chapter save ([#15](https://github.com/MisterPxl/FE10-Recompiled/issues/15)).

**4. [M4: Standalone Executable, Validation & macOS](https://github.com/MisterPxl/FE10-Recompiled/milestone/5)** ([BUILD.md](BUILD.md))

- [x] Rebuild the fallback lot in one command from a fresh clone, without the private workshop (`public-base/fallbacks/` + `native_fallbacks.py`).
- [x] Script the DOL label inventory and layout measurements the link reuses (`tools/native/dol/native_dol_generate.py`).
- [x] *Good first task:* make the hard-coded paths of the `run_native_*.ps1` launchers parameters (`native_env.ps1` + optional `.local/native-config.ps1`).
- [x] *Good first task:* record the Aurora bridge configure command and add a Python requirements file (`build_aurora_bridge.ps1`, `requirements.txt`).
- [x] Document the reference toolchain install in `.tools/decomp-toolchains/` ([BUILD.md](BUILD.md)).
- [x] *Good first task:* implement `fn_80291CEC`, `rand`, `vsprintf` and `fprintf` in the native C library
  layer, with cases in `check_native_msl`.
- [ ] Produce a standalone Windows x64 game executable outside the bench
  ([#17](https://github.com/MisterPxl/FE10-Recompiled/issues/17)).
- [ ] Compare with Dolphin (boot, movie, menus, saves, Prologue) and list timing/frame-pacing dependencies
  ([#19](https://github.com/MisterPxl/FE10-Recompiled/issues/19)).
- [ ] macOS ARM64: bring up the native build with Aurora Metal and verify the reference chain on macOS
  ([#20](https://github.com/MisterPxl/FE10-Recompiled/issues/20)).

**5. [Decompilation & Fallbacks](https://github.com/MisterPxl/FE10-Recompiled/milestone/6)** *(parallel track)*

- [ ] Match the remaining 258 functions (`public-base/overlay/`, one file per function, or upstream in
  [Cenzo239/radiant-dawn-decomp](https://github.com/Cenzo239/radiant-dawn-decomp);
  [#2](https://github.com/MisterPxl/FE10-Recompiled/issues/2)). 28 of our files are offered in
  [Cenzo239/radiant-dawn-decomp#4](https://github.com/Cenzo239/radiant-dawn-decomp/pull/4).
- [ ] Verify C fallback behavioural parity and investigate why matched functions stay linked as assembly
  ([#21](https://github.com/MisterPxl/FE10-Recompiled/issues/21)).
- [x] *Good first task:* check the license of `lib/mhtri` in the public project and document the upstream sync
  process for both revisions ([#22](https://github.com/MisterPxl/FE10-Recompiled/issues/22)). Verified
  `lib/mhtri` (`src/MIX/mix.c`, `mix.h`) originates from `InusualZ/mhtri-decomp` (CC0 1.0, compatible; linked
  in the PowerPC reference build only, not compiled in the native x64 build) and documented the upstream pin
  sync procedure in [public-base.md](public-base.md) and [NOTICE.md](../NOTICE.md).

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
