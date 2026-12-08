# Licenses and notices

## This repository

The code and documents of this repository are dedicated to the public domain under
[CC0 1.0 Universal](LICENSE), **except** the files listed under "Exceptions" below.

## What this repository does not contain

- No file from Fire Emblem: Radiant Dawn: no disc image, no `main.dol`, no REL module, no asset, no save.
  You must provide your own copy of the game.
- `native-port/dol_data.c` only holds the SHA-1 of the expected `main.dol`.
- This project is not affiliated with or endorsed by Nintendo or Intelligent Systems. "Fire Emblem" and
  "Radiant Dawn" are trademarks of their respective owners.

## Exceptions

| Files | License | Why |
| --- | --- | --- |
| `tools/decomp/patches/decompdecomp-*.patch` | AGPL-3.0 | Changes to [decompdecomp](https://github.com/n-delic/decompdecomp), itself under AGPL-3.0 (its code inherited from decomp.wtf keeps its MIT license). These patches are derivative works. |
| `native-port/fonts/Roboto-Medium.ttf` | Apache-2.0 | Roboto by Christian Robertson (Google Fonts). Text: `native-port/fonts/LICENSE-Apache-2.0.txt`. |
| `native-port/third_party/stb_truetype.h` | Public domain or MIT, at your choice | stb_truetype 1.26 by Sean Barrett, with Dear ImGui's fixes. The license is at the end of the file. |

## CC0 origins

- `native-port/ax_mixer/` reuses the project-owned code of [Recharged](https://github.com/previouslevelgames/recharged)
  (CC0 1.0). Details and changes: `native-port/ax_mixer/PROVENANCE.md`.
- `public-base/` holds our additions to the decompilation
  [Cenzo239/radiant-dawn-decomp](https://github.com/Cenzo239/radiant-dawn-decomp) (CC0 1.0), pinned at the commit in
  `public-base/upstream.json`: matched per-function sources (`overlay/`), revision 0 patches (`rev0/`), and
  reconstructed C/C++ fallback stand-ins and portability patches (`fallbacks/`). The upstream decompilation itself
  is not copied here.

## Tools and libraries used but not included

Aurora, Dawn, SDL, LLVM-MinGW, decompdecomp, decomp-toolkit, objdiff and the SDK sources of the upstream
decompilation keep their own licenses. This repository does not redistribute their code.
