# FE10 Recompiled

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
- The bench boots the game, runs its process scripts and plays the opening movie (colours still wrong).
- Saves use the console's byte layout, so existing Wii or Dolphin saves are meant to load.
- Audio, the remaining graphics paths, menus, maps and battles are in progress or not reached. Nothing has
  been checked against a Wii or Dolphin run yet. Nothing has been tried on macOS.

Details, open tasks and good first tasks: [docs/STATUS.md](docs/STATUS.md).

## Next objectives

Tracked in the [Next Objectives milestone](https://github.com/MisterPxl/FE10-Recompiled/milestone/1) (pinned on
the Issues tab):

1. **Opening movie & boot progression (port):**
   [#5 — Fix red-magenta colour cast in the opening movie](https://github.com/MisterPxl/FE10-Recompiled/issues/5)
2. **Cross-codebase x64 correctness (port):**
   [#7 — Finish and plug in the bit-field and ODR overlays](https://github.com/MisterPxl/FE10-Recompiled/issues/7)
3. **Decompilation:**
   [#2 — Match the remaining 258 game functions (RFEE01 rev1 / rev0)](https://github.com/MisterPxl/FE10-Recompiled/issues/2)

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
