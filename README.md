# FE10 Recompiled

> **Archived — superseded by [`fe10dc-port`](https://github.com/Cenzo239/fe10dc-port).**
>
> Active native PC port work has moved to our Windows x64 fork
> [`MisterPxl/fe10dc-port`](https://github.com/MisterPxl/fe10dc-port) (branch `win64`), built on top of
> [`Cenzo239/fe10dc-port`](https://github.com/Cenzo239/fe10dc-port) (CC0 1.0). This repository is kept as an
> archive of the earlier from-scratch bring-up, porting notes, and revision 0 retargeting scripts.

[![CI](https://github.com/MisterPxl/FE10-Recompiled/actions/workflows/ci.yml/badge.svg)](https://github.com/MisterPxl/FE10-Recompiled/actions/workflows/ci.yml)

A native PC port of **Fire Emblem: Radiant Dawn** (Wii, RFEE01), built from its decompilation. Windows x64
comes first, macOS (ARM64) after. Emulation is not the goal: the game code is compiled and runs natively;
Dolphin is only a reference for comparison.

Longer term, the ported FE10 engine is meant to become the base of an editor able to bring other Fire Emblem
games onto it. That second phase only starts once the port is playable. See [AGENTS.md](AGENTS.md) for the
project direction and decisions.

**You need your own copy of the game.** This repository contains no game file, asset or save.

## Status

The game is **not playable yet**. As of December 2026, on Windows x64:

- The reconstructed game code compiles for x64 with clang (LLVM-MinGW) and links with the platform layer and
  Aurora. Symbols that are still missing are stubbed by the bench.
- The bench boots the game, runs its process scripts, plays the opening movie with verified colours, and
  reaches the **title screen** with background artwork rendering and title BGM playing through `nw4r::snd` +
  the AX mixer.
- Saves use the console's byte layout, so existing Wii or Dolphin saves are meant to load.
- The current blocker is loading the 3D title logo models (`GMatSet` `.gs` big-endian layout in
  `fn_80017FD0`, [#8](https://github.com/MisterPxl/FE10-Recompiled/issues/8)). Menus, maps and battles are
  not reached yet, and macOS has not been tried.

Details, open tasks and good first tasks: [docs/STATUS.md](docs/STATUS.md).

## Roadmap & Milestones

Work is organised into playable milestones on GitHub:

1. **[M1: Title Screen & Main Menu](https://github.com/MisterPxl/FE10-Recompiled/milestone/2)** —
   3D title logo (`GMatSet`, [#8](https://github.com/MisterPxl/FE10-Recompiled/issues/8)), real
   controller/keyboard input ([#9](https://github.com/MisterPxl/FE10-Recompiled/issues/9)), boot logos &
   `GXEnd` warnings ([#10](https://github.com/MisterPxl/FE10-Recompiled/issues/10)), and reaching the Main
   Menu ([#11](https://github.com/MisterPxl/FE10-Recompiled/issues/11)).
2. **[M2: Saves, New Game & Core x64 Correctness](https://github.com/MisterPxl/FE10-Recompiled/milestone/3)** —
   Bit-field and ODR overlays ([#7](https://github.com/MisterPxl/FE10-Recompiled/issues/7)), game-to-game
   float ABI ([#12](https://github.com/MisterPxl/FE10-Recompiled/issues/12)), in-game saves & Dolphin
   compatibility ([#14](https://github.com/MisterPxl/FE10-Recompiled/issues/14)), remaining GX exports
   ([#16](https://github.com/MisterPxl/FE10-Recompiled/issues/16)), and audio/THP verification
   ([#18](https://github.com/MisterPxl/FE10-Recompiled/issues/18)).
3. **[M3: First Playable Chapter (Prologue)](https://github.com/MisterPxl/FE10-Recompiled/milestone/4)** —
   Remaining proc data groups & DOL tables ([#13](https://github.com/MisterPxl/FE10-Recompiled/issues/13))
   and playing the Prologue end-to-end ([#15](https://github.com/MisterPxl/FE10-Recompiled/issues/15)).
4. **[M4: Standalone Executable, Validation & macOS](https://github.com/MisterPxl/FE10-Recompiled/milestone/5)** —
   Standalone Windows executable ([#17](https://github.com/MisterPxl/FE10-Recompiled/issues/17)), Dolphin
   comparison & timing audit ([#19](https://github.com/MisterPxl/FE10-Recompiled/issues/19)), and macOS ARM64
   bring-up ([#20](https://github.com/MisterPxl/FE10-Recompiled/issues/20)).
5. **[Decompilation & Fallbacks](https://github.com/MisterPxl/FE10-Recompiled/milestone/6)** *(parallel track)* —
   Match the remaining 258 game functions ([#2](https://github.com/MisterPxl/FE10-Recompiled/issues/2)),
   verify C fallback parity ([#21](https://github.com/MisterPxl/FE10-Recompiled/issues/21)), and audit
   `lib/mhtri` / upstream sync ([#22](https://github.com/MisterPxl/FE10-Recompiled/issues/22)).

## How it works

```text
FE10 game code (public decompilation, compiled with clang)
  + x64 adaptations applied as compile-time overlays       tools/native/
  + C stand-ins for functions still only in assembly
        |
Platform layer for FE10                                    native-port/
  threads, memory arenas, DVD/archives, NAND saves, audio (AX/DSP), THP, fonts...
        |
Aurora: GX graphics, VI, pads, disc reading                https://github.com/encounter/aurora
        |
Windows (later macOS)
```

- **Code base.** The public decompilation [Cenzo239/radiant-dawn-decomp](https://github.com/Cenzo239/radiant-dawn-decomp)
  (CC0, revision 1 of RFEE01), pinned at one commit. Our additions to it (per-function sources, revision 0
  retargeting) live in `public-base/`. Both revisions rebuild a `main.dol` identical to the original.
- **The reference build stays intact.** PC changes are never edited into the decompilation: they are applied
  by overlay scripts at compile time, so the matching PowerPC build can still be verified.
- **Aurora** provides GX, VI, pads and DVD through a small bridge (`native-port/aurora/`). Audio, NAND saves
  and Wii system services are FE10's own adaptations, in `native-port/`.

The technical knowledge gathered so far (memory model, bit-fields, float ABI, subsystems) is in
[docs/porting-notes.md](docs/porting-notes.md).

## Repository layout

| Path | What it is |
| --- | --- |
| `native-port/` | The platform layer written for the port: `windows_*.c` services, x64 layouts of game structures, the Aurora bridge (`aurora/`), the AX mixer from Recharged (`ax_mixer/`), a stand-in font. |
| `tools/` | Python and PowerShell scripts: native compile and link, overlays, DOL data extraction, fallbacks, test probes and bench, public base retargeting, decompilation helpers. See [tools/README.md](tools/README.md). |
| `public-base/` | Our additions to the pinned public decompilation: matched functions (`overlay/`), revision 0 patches, the upstream pin. |
| `docs/` | Status, build guide, porting notes, reference ports, validation protocol. Index: [docs/README.md](docs/README.md). |
| `.local/`, `.tools/` | Git-ignored: game files, build trees, Aurora build, toolchains, diagnostics. |

## Getting started

1. Read [docs/BUILD.md](docs/BUILD.md) to set up the toolchain, provide the game files and run the bench.
2. Read [CONTRIBUTING.md](CONTRIBUTING.md) for the conventions.
3. Pick a task in [docs/STATUS.md](docs/STATUS.md).

## References

- [Dusklight](https://github.com/TwilitRealm/dusklight) (Twilight Princess) and
  [Recharged](https://github.com/previouslevelgames/recharged) (Mario Strikers Charged, Wii) are the native ports
  this project learns from. Findings and limits: [docs/reference-ports.md](docs/reference-ports.md).
- [decompdecomp](https://github.com/n-delic/decompdecomp) is used to decompile the remaining functions.

## License

CC0 1.0 ([LICENSE](LICENSE)), with a few third-party exceptions listed in [NOTICE.md](NOTICE.md).
Not affiliated with Nintendo or Intelligent Systems.
