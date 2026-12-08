# Native reference ports: lessons for FE10

Survey of 16 November 2026. This document records what native PC ports of GameCube/Wii games teach us for the FE10 port, with the sources and limits of each finding. It is dated: some of the open points below have since been decided (code base, revision, licence); the current decisions are in [../AGENTS.md](../AGENTS.md).

## Method and limits

- Reading of the READMEs, architecture documents and repository trees, at the commits listed below.
- None of these projects has been built or run here. No finding has been verified on FE10: the game files are not in this repository.
- Claims about a project's state (playable, complete, accurate) are its authors' claims.
- The list of other ports comes from [PCGamingWiki's list of unofficial ports](https://www.pcgamingwiki.com/wiki/List_of_unofficial_ports), consulted the same day and not cross-checked project by project.

## Repositories studied

| Project | Game, console | Origin of the game code | Platform layer | Licence | Commit read |
| --- | --- | --- | --- | --- | --- |
| [Recharged](https://github.com/previouslevelgames/recharged) | Mario Strikers Charged, Wii | [mscharged-decomp](https://github.com/yannicksuter/mscharged-decomp) decompilation | Aurora (GX, VI, DVD), original Wii SDK recompiled, own native layer | CC0 for its own code | `053746ffc142` |
| [Nebula](https://github.com/keepvaibin/nebula) | Super Mario Galaxy, Wii | 1.0: static recompilation; current branch: Petari decompilation | Own runtime (Direct3D 12 or Vulkan) | GPLv3 | `e3a36fa3617d` |
| [WiiCompiled](https://github.com/patchzyy/Wiicompiled) | Mario Kart Wii, Wii | Static recompilation of the DOL and REL | Own HLE runtime, Aurora for rendering | GPLv3 | `549b14aefe3c` |
| [Nookery](https://github.com/flyngmt/Nookery) | Animal Crossing, GameCube | ac-decomp decompilation | Aurora, `pc/` layer | CC0 (decompilation), MIT (PC layer) | `1295ed1942f8` |
| [Dusklight](https://github.com/TwilitRealm/dusklight) | Twilight Princess, GameCube | zeldaret/tp decompilation | Aurora | CC0 | `77705f8bb95e` |
| [Aurora](https://github.com/encounter/aurora) | Library | — | — | MIT | `f77492f74b0a` |

## Findings

### Decompilation-based ports start from a finished decompilation

Recharged, Nookery and Dusklight compile already-reconstructed source code for PC. mscharged-decomp announces 100 % matching and linked code across five regional versions; its repository dates from 21 August 2026 and Recharged 1.0.0 from 10 October 2026. That timeline says nothing about FE10: the sizes of the two games have not been compared and the working method of that decompilation has not been studied.

No public decompilation of FE10 was found (GitHub and web searches of 16 November 2026). The decompdecomp README states that no complete game has yet been decompiled with that tool. (The public decompilation [Cenzo239/radiant-dawn-decomp](https://github.com/Cenzo239/radiant-dawn-decomp) was later adopted as the code base on 30 November 2026; see [public-base.md](public-base.md).)

### Recharged is the closest Wii model

Main source: its [architecture document](https://github.com/previouslevelgames/recharged/blob/main/docs/ARCHITECTURE.md).

- **Targets**: Windows, Linux and macOS 15+ packages (Apple Silicon and Intel, Metal).
- **Split of Wii services**: Aurora only provides GX, VI and DVD. AX audio, WPAD/KPAD controllers, the NAND and THP videos are the original SDK code from the decompilation, compiled natively. Underneath that code, `src/platform` and `src/runtime` provide the audio DSP, interrupts, threads, clocks, IOS and video output.
- **Audio**: the original AX library builds its command lists; the port executes them in place of the DSP microcode, then sends the mix to SDL.
- **Saves**: the Wii's flash file system is a directory on disk, and the game reads and writes its own files there.
- **Game code never edited by hand**: the decompilation and dependencies are pinned submodules. The build exports a copy, then applies ordered patch series. The "faithful" series adapts the code to a modern compiler and a 64-bit PC (syntax and intrinsics of the Wii compiler, pointer width, data endianness, switching to native services). The "tweaks" series carries all intentional changes.
- **Modified Aurora**: `patches/aurora` holds more than a hundred patches (MEM2 memory, clocks, VI, GX FIFO, DVD, THP, pipelines).
- **One game module per regional version**, loaded as a shared library by the host program, which calls the original `main()`.
- **Timing**: simulation stays at a fixed 50 Hz during matches and the video signal at 59.94 Hz; a frame-rate option relies on interpolation already present in the game.
- **Graphics pipelines**: a catalogue of rendering configurations, recorded during scripted runs, is compiled before launch to avoid stutter.
- **Tooling**: mscharged-decomp is built on dtk-template and decomp-toolkit.

### Aurora covers only part of the Wii

In Aurora's tree, `include/revolution` and `lib/revolution` contain only WPAD and KPAD. `lib/dolphin` implements AR, CARD, DVD, GD, GX, MS, MTX, PAD, SI, THP, VI and part of OS (memory, time, logging; no threads or alarms). The `ai.h` and `dsp.h` headers exist without a matching implementation. There are no NAND, AX, SC or IPC files.

For FE10, audio, Wii saves and system services therefore belong to the game-specific adaptation layer, not to Aurora. The exact list depends on the calls FE10 actually makes, which remain to be inventoried.

### Nookery

- The author first wrote their own GX renderer in OpenGL, then migrated to Aurora. Its [FAQ](https://github.com/flyngmt/Nookery/blob/main/FAQ.md) says that without Aurora they would not have targeted macOS, iOS or Android.
- The port code is isolated in `pc/`, next to the decompiled code in `src/`.
- `pc/include/pc_save_bswap.h` declares a bidirectional endianness conversion for saves, with a round-trip check. The original saves are big-endian; the same problem will arise when loading FE10 Wii saves.
- Its saves go through Aurora's CARD layer (GameCube `.gci` files), which does not apply to the Wii NAND.

### Static recompilation

- According to the PCGamingWiki list, most Wii games playable on PC are so through static recompilation, several with WiiCompiled.
- WiiCompiled uses Aurora for rendering and announces macOS on Apple Silicon. Its translator accepts a generic DOL (`projects/examples/generic-dol.yml`), but its README states that a playable port requires a runtime adapted to the game.
- Nebula 1.0 translates PowerPC code into C++; its current, unreleased branch builds the game from the Petari decompilation. Both approaches have thus followed one another within the same project.
- Static recompilation does not produce readable code and does not serve phase 2. Its platform layer works on the original game's memory; it does not seem directly reusable underneath decompiled code. This last point is a deduction from the architecture, not tested.

### Dusklight

See [../AGENTS.md](../AGENTS.md). Its [mod API](https://github.com/TwilitRealm/dusklight/blob/main/docs/modding.md) distinguishes resource mods, native mods and script mods, with versioned services and hooks before, after or in place of a game function. It remains the reference for the engine/content/editor separation in phase 2.

### decompdecomp on Wii

Sources: its [guide](https://github.com/n-delic/decompdecomp/blob/main/docs/GUIDE.md), its roadmap and `src/decompnet/consoles/gc_wii/scratch.py`, at commit `83f57e45d694`.

- A GameCube or Wii project created by decompdecomp is a dtk-template project. Every build rebuilds the game and compares it byte for byte with the original via SHA-1.
- The project keeps its work in its own git repository. The game's code and data are not in it: the build regenerates them from the game copy.
- Each code region found by decomp-toolkit gets a source file `src/auto/text_<address>.c`. This split is automatic; it is not the original organisation of the code.
- A file is "linked" when all its functions and all its data match; the game is then built from that file's C. The guide states that a port needs linked files.
- On GameCube and Wii, the code of SDK libraries linked into the game counts as game code; setting them aside automatically is an upcoming roadmap item.
- A project can declare this code itself in `config/<game id>/set_aside.json`: the listed functions are no longer offered to the agents and leave the progress calculation (`_set_aside` in `app/forkengine.py`). decompdecomp's tests only cover this file for a PC project; its effect on a Wii project has not been tried. The steps to follow are in [STATUS.md](STATUS.md).
- The guide states that no real GameCube or Wii game has yet been tested end to end with the tool.

## Consequences for FE10

- **Decompilation gates the port.** According to the user (16 November 2026), an FE10 decompilation with decompdecomp is under way on a Windows machine, in a clone of this repository: 14 % of the code matches, i.e. about half of the 12,770 functions, the lightest ones. The project (`fe10-rfee01`) and its reports live under `.local/`, which git ignores; this repository does not contain them. The remaining 86 % are in the heaviest functions. For the port, the useful measure is the share of linked files, which is not known here, and this function total includes SDK code.
- **Expect the FE10 adaptation layer to be the bulk of the platform work**: audio, NAND, system, video. Recharged's `src/platform` is the most complete example.
- **Choose how to separate reference and adaptations**: patch series over an untouched decompilation (Recharged) or `#if TARGET_PC` blocks in the code (Dusklight, Nookery). The first leaves the decompilation untouched and verifiable as-is; the second keeps everything in a single source tree, where the two intermingle.
- **Do not write a custom GX renderer** before evaluating Aurora on FE10.
- **Deal early with endianness and pointer width** in the data the game reads and in saves.

## Publication and licences

Decision of 16 November 2026: the port will be published in a public repository, without any game files.

- This repository does not have a licence yet. (Since 7 December 2026, the repository's code is under CC0 1.0; see [../AGENTS.md](../AGENTS.md).)
- Recharged's own code (CC0), Aurora (MIT) and Nookery's PC layer (MIT) can be reused with their notices. Reusing code from WiiCompiled or Nebula (GPLv3) would impose that licence on the port. To be settled before any code reuse; this document is not legal advice.
- The decompdecomp README asks not to publish the code it produces from a game. The public decompilations cited here do, however, publish their reconstructed source code, without game assets. What will be published therefore remains to be decided: only the port layer and its patches, or the reconstructed source code as well. The patches contain excerpts of the code they modify.

## Open points

- The revision of the decompiled game (the project name indicates `RFEE01`) and the share of linked files.
- The share of the 12,770 functions that belongs to the SDK, and among them those Aurora would replace.
- Proposal of 16 November 2026, to be confirmed: push the decompdecomp project from the Windows machine to a separate FE10 decompilation repository, private at first, then use it here as a pinned submodule, the way Recharged does. Its rebuild would still have to be verified here by hashes.
- The list of SDK libraries and third-party libraries used by FE10 (audio, video, saves), to compare with Aurora and Recharged.
- The publication scope and the repository's licence.

## Existing FE10 tools spotted

Not evaluated. They document data formats useful for phase 2: the Python library [Ninjaclasher/fe10](https://github.com/Ninjaclasher/fe10) and its [article series](https://evanzhang.ca/blog/fire-emblem-10-modding-1/) (`FE10Data.cms`, `.cmb` scripts), as well as [Inotia12/Fire-Emblem-Radiant-Dawn-Mod-Editor](https://github.com/Inotia12/Fire-Emblem-Radiant-Dawn-Mod-Editor).
