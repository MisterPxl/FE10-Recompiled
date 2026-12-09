# Project direction

This file sets the goals and priorities that agents working in this repository must follow.

## Phase 1 — Native PC port of FE10

The top-priority goal is to port **Fire Emblem: Radiant Dawn (FE10)** so that it runs natively on PC.

- The expected result is a complete, playable game on PC that behaves like the reference: menus, maps, combat, progression, cutscenes, audio, input and saves.
- The game code must run natively on the target platform. Running it in Dolphin is not the requested port; Dolphin can serve as a comparison reference.
- Decompilation and static recompilation are both possible means. A complete, readable decompilation is not a prerequisite for the port.
- Choose tools based on their verified usefulness for FE10. The existing decomp.wtf installation does not mandate its use and does not prove it is compatible with the game.
- The target platforms are Windows and macOS, with **Windows first** (decision of 1 December 2026, replacing the 9 November decision that put macOS first). The first validation environment will be the Windows development machine; macOS ARM64 follows. The minimum OS versions and the Windows architecture (32- or 64-bit) are still to be specified.

Phase 1 is complete when a reproducible native build lets you play FE10 and it has been verified on the target platform, including progression and loading saves. Merely reaching a menu or compiling an executable is not enough.

## Phase 2 — Editor built on the FE10 engine

As a second step, build an **editor that can port every game in the Fire Emblem series onto the FE10 engine ported to PC**.

- The ambition covers the whole series, not only FE10 or the games that share its original platform.
- The FE10 engine is the common runtime base for the ported games.
- The editor must make it possible to integrate the content and rules of the different games into this base and adapt them to it. The precise editing, conversion and engine-extension needs will be established from the games concerned.
- Do not assume that every game is directly compatible with FE10's formats or mechanics, or that converting them will be automatic.
- This phase comes after the native FE10 port. Do not divert phase 1 into building a general-purpose editor ahead of time.

## Consequences for agents' work

### Decisions and reported state — 16 November 2026

- **Code base: the public project, revision 1** (decision of 30 November 2026). The public decompilation [Cenzo239/radiant-dawn-decomp](https://github.com/Cenzo239/radiant-dawn-decomp), under CC0, targets RFEE01 revision 1; the user owns both revisions. We work in that tree, pinned to a commit, with our additions in `public-base/`. Revision 0 is rebuilt by retargeting. The port must be able to keep one revision, the other, or both: that choice remains open. State and procedure: [docs/public-base.md](docs/public-base.md). The former decompdecomp project (`fe10-rfee01`, revision 0) stays in place as a workshop until it is retired.
- **Decompilation is the active track** for both the port and the editor. WiiCompiled remains an alternative or a complement, not committed to.
- **Console-compatible saves** (decision of 6 December 2026). The port's save files have the same bytes as the console's, and the port reads existing saves from the console or from Dolphin. Any data written to a save is therefore written in the console's order and endianness. For now, `NANDCheck` always answers that there is enough space.
- **Bit-fields: mixed approach** (decision of 6 December 2026, based on the inventory in the "Bit-fields" section of [docs/porting-notes.md](docs/porting-notes.md)). Under `TARGET_PC`, a tool-driven overlay reverses the bit-fields of all compiled code, fallback batch included, with no list of structures to maintain. Data read directly from disc is converted locally, and the two `WStr` types get `__attribute__((gcc_struct))`. To be applied once the ongoing graphics and resource work has landed.
- **Publication.** The port will be published in a public repository, without any game files. Decision of 7 December 2026: the repository's code is under **CC0 1.0** (`LICENSE`), except the decompdecomp patches, which are under AGPL-3.0; see `NOTICE.md`. The published scope (port layer and patches only, or the reconstructed source code as well) is still to be decided. The public repository must not carry the user's real name: no home-directory path or name in the files, and the history must be cleaned before the switch. Decision of 8 December 2026: the repository is in English (code, comments, documentation, commit messages), and is organised for outside contributors; what was removed for publication is listed in `docs/removed-from-public.md`.
- **References.** Lessons drawn from existing native ports, with their sources and limits, are in [docs/reference-ports.md](docs/reference-ports.md). The actions to carry out are in [docs/STATUS.md](docs/STATUS.md).

### Provisional technical orientation — 9 November 2026

**decompdecomp is the main candidate to evaluate for reconstructing FE10's code**, because of the dual goal: native port, then reuse and adaptation of the engine for the editor. Reconstructing C/C++, and the work of understanding and structuring that code, can serve both phases. This is a working preference, not a demonstrated superiority on FE10.

- Reference: [n-delic/decompdecomp](https://github.com/n-delic/decompdecomp), a continuation of decomp.wtf. Its README announces macOS Intel/Apple Silicon support; GameCube/Wii support is in beta. As of that date, the author does not yet announce any game fully decompiled with this tool.
- Before final adoption, verify on the FE10 copy: import, recognition of the version and compiler, compiling and comparing functions, then exporting a reproducible project and a verified reference rebuild.
- Binary matches alone do not guarantee a readable, modifiable or portable engine. Understanding the code and adapting the Wii services to PC remain to be done.
- Keep [WiiCompiled](https://github.com/patchzyy/Wiicompiled) as an alternative or complementary track for the native port. Its translator accepts generic DOL/REL files, but the runtime has to be adapted to each game; its compatibility with FE10 is not established. It uses Aurora for rendering, announces macOS on Apple Silicon and is under GPLv3. Static recompilation does not produce readable code for the editor.
- The tooling installed on this Mac is still decomp.wtf and decomp-toolkit. Do not confuse this recommendation, or the decompilation carried out on the Windows machine, with an installation of decompdecomp on this Mac.

### Planned architecture: FE10 engine and Aurora

**Aurora is the GameCube/Wii compatibility library to evaluate underneath the FE10 engine for the PC port.** This role complements decompdecomp's; it is neither an integration already done nor a verified compatibility with FE10.

```text
FE10, then content and campaigns produced by the editor
                         |
                  Ported FE10 engine
       rules, units, maps, resources and animations
                         |
               Platform adaptation layer
             +-- Aurora: compatible services
             +-- FE10-specific adaptations: needs not covered
                         |
                 PC operating system and hardware
```

- **decompdecomp** is a development tool for reconstructing and verifying C/C++. It does not need to run during a play session.
- **The FE10 engine** runs the game: rules, progression, unit and map management, resource selection and animations. Aurora knows nothing about Fire Emblem's domain concepts.
- **Aurora** is a runtime dependency of the port. It provides source-level implementations of GameCube/Wii services: notably GX for graphics, PAD for input and DVD for reading data. Its rendering is built on WebGPU/Dawn with backends such as Vulkan, Metal and Direct3D 12.
- **The FE10 adaptations** complete the library for the services the game actually needs. Inventory and verify in particular audio, saves and Wii-specific services. Aurora's CARD compatibility with GameCube memory cards does not prove compatibility with FE10's Wii saves.
- **The future editor** produces the content and parameters loaded by the engine. It replaces neither the engine nor Aurora. A campaign package format and versioned engine interfaces are leads for phase 2, to be defined after the port is validated.

Before adopting Aurora, list FE10's calls and dependencies, compare that list with the interfaces actually supported, then verify concrete play paths: rendering, input, resource access, audio and saves. Do not promise an automatic port or full Wii coverage.

Finding of 16 November 2026, on Aurora's tree at commit `f77492f74b0a`: on the Wii side, only WPAD and KPAD are implemented. There are no NAND, AX, SC or IPC files, and the `ai.h` and `dsp.h` headers have no matching implementation. FE10's audio, Wii saves and system services therefore fall under the game-specific adaptations.

### Wii porting reference: Recharged

[previouslevelgames/recharged](https://github.com/previouslevelgames/recharged) ports Mario Strikers Charged (Wii) to Windows, Linux and macOS from the [mscharged-decomp](https://github.com/yannicksuter/mscharged-decomp) decompilation. Of the ports studied, it is the closest to FE10 in terms of console. Its own code is under CC0. Findings taken from its [architecture document](https://github.com/previouslevelgames/recharged/blob/main/docs/ARCHITECTURE.md) on 16 November 2026, not verified by a build:

- Aurora only provides GX, VI and DVD there. AX audio, WPAD/KPAD, the NAND and THP videos are the original SDK code recompiled, sitting on the port's own native layer (`src/platform`, `src/runtime`). Use it as a reference to size the FE10 adaptations.
- The decompilation is never edited by hand there: pinned submodule, then ordered patch series, one "faithful" (modern compiler, 64-bit, endianness), the other for intentional changes. Compare this approach with Dusklight's `TARGET_PC` blocks before settling FE10's convention.
- The port applies more than a hundred patches to Aurora. Do not assume Aurora can be used as-is for a Wii game.
- Simulation and video signal keep their original rates there. Those values are Mario Strikers Charged's, not FE10's.

This port proves neither that FE10 uses the same libraries nor that its platform layer applies to FE10 without adaptation.

### Porting reference: Dusklight

Study [TwilitRealm/dusklight](https://github.com/TwilitRealm/dusklight) and its dependency [encounter/aurora](https://github.com/encounter/aurora) for the technical adaptations and the organisation of a native port. The official site is [twilitrealm.dev](https://twilitrealm.dev/); duskport.com is an independent guide.

Findings documented as of 9 November 2026, and lessons for FE10:

- Dusklight is built on the [zeldaret/tp decompilation](https://github.com/zeldaret/tp), currently matching for GameCube. Even though it accepts Wii discs, that does not show it provides a generic Wii engine directly reusable for FE10.
- [Dusklight's conventions](https://github.com/TwilitRealm/dusklight/blob/main/docs/code-conventions.md) distinguish PC adaptations (`TARGET_PC`) from fixes for undefined behaviour (`AVOID_UB`). Likewise, keep an explicit distinction between the reference reconstruction and the FE10 port's adaptations, so that the original can still be verified.
- Dusklight reads resources from the game copy provided by the user. For FE10, first evaluate loading its original formats; do not require converting all resources before a first working port.
- Its [mod system](https://github.com/TwilitRealm/dusklight/blob/main/docs/modding.md) offers resource replacements, scripts and versioned services. It is a reference for the future engine/content/editor separation, not a Fire Emblem editor reusable as-is.
- Its [display handling](https://twilitrealm.dev/faq/) separates simulation rate from rendering rate, with interpolation. For FE10, identify the timing dependencies and preserve behaviour before any FPS increase; do not assume its rate is Twilight Princess's.

These references guide the technical evaluation. They prove neither shared resource formats nor a shared engine between Twilight Princess and FE10. decompdecomp remains the code reconstruction tool, Aurora the candidate for compatible platform services, and Recharged and Dusklight architecture and porting references.

### Working rules

- Where useful for the port, keep a clear separation between the engine, the platform services and the game data, to prepare for the editor reusing the engine.
- Record findings about FE10's formats, systems and dependencies together with their evidence and limits. They will also serve phase 2.
- Distinguish what is installed, what compiles, what runs and what is actually playable. Check the current state before announcing progress or a result.
- The original game files are not in this repository; the user will provide them. Without them, do not claim to have validated FE10's import, reconstruction or execution.
- Before reusing code from another port, check its licence and whether it is compatible with public release. Code under GPLv3 (WiiCompiled, Nebula) would impose that licence on the port.
- Do not treat a technical hypothesis or a tool mentioned in conversation as a final decision.

### Runtime debugging & token budget

- **Cap at 1–2 distinct crashes per session.** When advancing past a cutscene, menu, or runtime blocker, fix and verify at most 1–2 root causes, then stop and provide a concise handoff summary (fixed root causes, files touched, verification state, and next faulting symbol/stack top) so the next crash starts in a fresh session.
- **Keep context lean.** Filter build/crash logs to the actual error and top stack frames; read only targeted line ranges instead of full overlays or large decompiled files.
- **Use the `native-crash-fix` skill** (`.claude/skills/native-crash-fix/SKILL.md` / `.agents/skills/native-crash-fix/SKILL.md`) for the known FE10 crash-class map before exploring `tools/native/` broadly.

`README.md` describes the tooling and the state of the repository; this file sets the project's direction. Later explicit instructions from the user take precedence over these guidelines.
