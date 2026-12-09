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

### Upstream `lib/mhtri` audit

In [Cenzo239/radiant-dawn-decomp](https://github.com/Cenzo239/radiant-dawn-decomp) (at the pinned commit
`4a834219efed002d24d88dbf0085ffe55d7415da`, unchanged on `main` through `d3cba40c`), `lib/mhtri/` contains two
files (`lib/mhtri/src/MIX/mix.c` and `lib/mhtri/src/MIX/mix.h`) without a local `LICENSE` file and is omitted
from that repository's `README.md` credits list.

- **Verified origin:** [InusualZ/mhtri-decomp](https://github.com/InusualZ/mhtri-decomp) (`src/MIX/mix.c` and
  `src/MIX/mix.h`, commit `aa6e24aab0`), adapted in `radiant-dawn-decomp` to FE10's November 2006 SDK and
  `lib/ogws` AX headers (documented in `lib/mhtri/src/MIX/mix.c` and `docs/LIB.md` upstream).
- **Verified license:** [CC0 1.0 Universal](https://github.com/InusualZ/mhtri-decomp/blob/main/LICENSE)
  (repository root `LICENSE`, SPDX `CC0-1.0`; neither `mix.c` nor `mix.h` carries a conflicting license or
  copyright header).
- **Scope in this repository:** Not redistributed here. In the PowerPC reference build
  (`tools/public_base/public_retarget_run.py`), `lib/mhtri/src/MIX/mix.c` is linked as a matched library unit
  (13/13 functions in upstream `config/RFEE01/units.json`). In the native Windows x64 build
  (`tools/native/native_compile_public.py`), no file from `lib/mhtri/` is compiled or linked.
- **Compatibility:** Compatible with this repository's CC0 1.0 license and public publication rules.
