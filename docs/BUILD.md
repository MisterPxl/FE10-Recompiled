# Building and running the native bench (Windows x64)

As of December 2026. All paths are relative to the repository root. The scripts and their layout are described
in [../tools/README.md](../tools/README.md).

This builds a **test bench**, not a game executable: it links the compiled game and runs `main` until the first
missing function, a fault or a watchdog timeout. Current state: [STATUS.md](STATUS.md).

**Not yet reproducible from a fresh clone.** Inputs that exist only on the maintainer's machine are marked
**Gap** and listed at the end.

## Prerequisites

Nothing from the game is in this repository. Game files and generated artefacts go under `.local/` (git-ignored).

- **Windows x64**, the only platform tried. No minimum version is set.
- **Your own RFEE01 disc image(s)**: the revision 1 `main.dol`, and an image for the data files (the bench has
  run with a revision 0 image).
- **LLVM-MinGW** `llvm-mingw-20261117-ucrt-x86_64` unpacked in `.tools/llvm-mingw/` (`clang`, `lld`,
  `llvm-nm`, `llvm-objcopy`, `llvm-objdump`, `lldb`). The launchers auto-detect `.tools/llvm-mingw/*/bin` or
  accept `-Clang` / `$env:FE10_LLVM_MINGW_BIN`.
- **Python 3.10+** (tested with 3.12) with the packages pinned in [requirements.txt](../requirements.txt)
  (`pip install -r requirements.txt`: `capstone`, `pyelftools`, `ninja`). The launchers auto-detect `.venv/`,
  `.tools/decompdecomp/.venv/`, or `python` on `PATH` (overridable via `-Python` / `$env:FE10_PYTHON`).
- **Reference toolchain** of the public decompilation in `.tools/decomp-toolchains/`: `mwcc/`, `dtk/dtk.exe`,
  `gc-wii-binutils/`, `objdiff-cli/objdiff-cli.exe`, `sjiswrap/sjiswrap.exe`; `ninja.exe` next to
  `python.exe`. **Gap:** installation not documented.
- **PowerShell** for the `run_native_*.ps1` launchers. On the maintainer's machine `powershell -File` is blocked
  by the execution policy; the launchers are run from a PowerShell session.
- **CMake 3.25+ and Ninja** for the Aurora bridge.
- **Aurora**: [encounter/aurora](https://github.com/encounter/aurora) checked out in `.local/references/aurora`
  (commit recorded in the docs: `f77492f74b0a`), and the Windows x64 nod package it pins (`bin/nod.dll`,
  `lib/nod.lib`, `include/`).
- Optional: a real save `FE10_US.dat` (Dolphin NAND or Wii) for `check_native_save_dolphin.py`.

## 1. Game files

Extract the data partition of the revision 1 image with decomp-toolkit
(`dtk disc extract --partition data <image> <folder>`) and copy `sys/main.dol` to
`.local/orig-rev1/RFEE01/sys/main.dol` (SHA-1 `d1b8deabfec5a96bf38945665ffe203867612c1c`). No other file needs
extracting: Aurora reads the disc image directly.

**Gap:** the revision 0 `main.dol` (SHA-1 `1accc9a2d2dfaa00ba7aed41b53823876e328eb0`) is read by default from
the old workshop's folder; pass it with `--dol`.

## 2. Public base working tree

```powershell
git clone https://github.com/Cenzo239/radiant-dawn-decomp .local/references/Cenzo239__radiant-dawn-decomp
python tools/public_base/public_retarget_run.py all                  # .local/retarget/rd-rev1
python tools/public_base/public_retarget_run.py all --revision 0     # .local/retarget/rd-rev0
```

Steps: `stage build catalog survey analyze try units build`, or `all`; options `--revision {0,1}`, `--work`,
`--reference`, `--dol`, `--commit`, `--jobs`. `stage` runs
`public_retarget.py --reference <clone> --work <tree> --force --revision <n> [--dol] [--compilers]`: the commit
pinned in `public-base/upstream.json` plus `public-base/overlay/` (and, for revision 0, the address move and
`public-base/rev0/patches/`). `all` must end with `main.dol ... identical` (about 50 minutes). The native
compile reads the tree's `compile_commands.json` and `build/tmp/buildtree/survey.json`. The revision 0 tree is
only read by the fallback generator.

## 3. Native compile

```powershell
$clang = ".tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin/clang.exe"
python tools/native/native_compile_public.py --clang $clang --tree .local/retarget/rd-rev1 --mode sources `
  --all-sources --native-port --emit-objects --target x86_64-w64-windows-gnu --out .local/diagnostics/native-public-<name>
```

Expected: 2,903/2,903 units, 0 errors (about 30 s). Output: `objects/`, `summary.json`, `native-overlay.json`
(the PC overlay as a clang VFS file). Recompile after changing an overlay or `native_port_prelude.h`. A new
`native-port/` source must be added to the lists in `native_link_public.py`, `check_native_main_after_display.py`
(two) and `check_native_display_init.py`.

## 4. Fallback lot

The link needs a lot folder (`manifest.json` with every entry `ok`, `obj/*.obj`, `obj/main.obj`). Current lot:
`.local/native-fallbacks/rd-rev1-windows-20261206-x64-gfx-thp-3`. The generator is:

```powershell
python tools/native/fallbacks/native_fallbacks.py --native-port-overlay .local/diagnostics/native-public-<name>/native-overlay.json `
  --out .local/native-fallbacks/<new lot> [--scores <json>] [--tree <tree>] [--clang <clang>]
```

**Gap (main one).** It reads the private decompdecomp workshop (`.local/decompdecomp/.decomp/decomp.db`,
`.local/reconstruction`), and its default `--scores` comes from `fallback_sources.py`, which reads the same
database. A fresh run does not give a complete lot (88 compile and 9 preparation failures recorded). The
current lot comes from hand-patched copies, then `native_fallback_refresh.py --source-lot --fresh-lot --lot`,
`native_gx_fallbacks.py --source-lot --lot`, and `native_resource_fallbacks.py`, `native_heap_fallbacks.py`,
`native_float_abi_overlay.py` (`--source-lot --lot --native-port-overlay`).

## 5. Aurora bridge

`native-port/aurora/` builds `fe10_aurora.dll` and `libfe10_aurora.dll.a` (maintainer's build folder:
`.local/aurora-bridge-win64`). Documented settings: `FE10_AURORA_SOURCE` (Aurora checkout), the LLVM-MinGW
compilers with the Ninja generator, `FE10_NOD_ROOT` (nod package), `AURORA_CACHE_USE_ZSTD=OFF`. The
`CMakeLists.txt` patches two Aurora sources at configure time and fails if those lines changed. Rebuild with
`cmake --build .local/aurora-bridge-win64`; a bench still running locks the DLL.

**Gap:** the exact configure command is not recorded. The runtime DLLs come from a separate Aurora build tree,
`.local/aurora-win64/_deps/` (`dawn_prebuilt-src/bin`, `nod_prebuilt-src/bin`, `sdl3_prebuilt-src/bin`,
`png-build`, `zlib-build`), whose origin is not recorded either.

## 6. Link

```powershell
python tools/native/native_link_public.py --sources .local/diagnostics/native-public-<name> `
  --fallbacks .local/native-fallbacks/rd-rev1-windows-20261206-x64-gfx-thp-3 --report .local/diagnostics/native-link-<name> `
  --dol-inventory .local/diagnostics/native-link-20261205-x64-single-owner/labels-dol.tsv `
  --dol-layouts .local/diagnostics/native-link-20261205-x64-dol-data/layouts.json --dol-relocations `
  --dol-relocation-layouts .local/diagnostics/native-link-20261205-x64-dialogue/relocation-layouts.json `
  --aurora-import-library .local/aurora-bridge-win64/libfe10_aurora.dll.a
```

A strict *report* link: exit code 1, with `unresolved.tsv`, `duplicates.txt`, `link-summary.json` and
`fe10-rd-rev1.rsp`. Latest: 636 unresolved, 0 duplicates.

**Gap:** the three `--dol-*` files are frozen measurements of 5 December, made from earlier link reports with
`native_dol_label_inventory.py --tree --before --after --out` and
`native_dol_layouts.py --inventory --sources --fallbacks --out [--relocations]`. The THP overlay depends on one
of these sizes. How to regenerate them from scratch is not written down.

## 7. Bench

```powershell
python tools/native/checks/check_native_main_after_display.py --sources .local/diagnostics/native-public-<name> `
  --link-report .local/diagnostics/native-link-<name> --dol .local/orig-rev1/RFEE01/sys/main.dol `
  --main-object .local/native-fallbacks/rd-rev1-windows-20261206-x64-gfx-thp-3/obj/main.obj `
  --aurora-source .local/references/aurora --aurora-import-library .local/aurora-bridge-win64/libfe10_aurora.dll.a `
  --runtime-dir .local/aurora-bridge-win64 --runtime-dir <each runtime DLL folder> --disc <image> `
  --report .local/diagnostics/check-<name>
```

It builds `.local/bin/check-main-after-display.exe` (all executables go to `.local/bin/` under fixed names, so
Windows Defender asks once), turns each unresolved symbol into a stub, runs for at most 120 s, and writes
`run.log` and `result.json` (`exit_code`, `watchdog`, `first_blocking_call`, `crash`, `stack`). Exit code 5:
the watchdog fired with no missing call and no fault. Run one bench at a time.

| Variable | Effect |
| --- | --- |
| `FE10_WATCHDOG_SECONDS` | watchdog, 20 s by default; keep under 120 |
| `FE10_WINDOW=1` | open a window and pump events (needed for real controllers) |
| `FE10_CAPTURE_DIR`, `_EVERY`, `_FRAMES` | save frames as PNG |
| `FE10_INPUT_SCRIPT`, `FE10_INPUT_LOG=1` | scripted inputs, e.g. `inline:every 1s wpad0 A 0.15s from 4s` |
| `FE10_AUDIO_WAV`, `FE10_AUDIO_DEVICE=0` | record the mix to WAV; no sound device |
| `FE10_NAND_ROOT` | NAND host folder (default `<report>/aurora-user/nand`) |
| `FE10_TRACE_AUDIO`, `FE10_TRACE_QUEUES`, `FE10_GFX_TRACE`, `FE10_AUDIO_STRICT` | traces, strict audio checks |

The bench sets `FE10_DISC`, `FE10_DOL`, `FE10_FONT_FILE` and `FE10_AURORA_USER_DIR` itself.

**Launchers** (`tools/native/scripts/`): all launchers share `native_env.ps1` and accept explicit parameters
(`-Disc`, `-Python`, `-Clang`, `-Fallbacks`, `-Dol`, `-AuroraBridge`, `-AuroraSource`, `-AuroraDeps`),
environment variables (`FE10_DISC`, `FE10_PYTHON`, `FE10_LLVM_MINGW_BIN`, `FE10_FALLBACK_LOT`, ...), or an
optional git-ignored `.local/native-config.ps1` setting `$FE10Config = @{ Disc = 'path/to/disc.iso' }`:
`run_native_cycle.ps1 -N <name>` (compile, link, bench); `run_native_linkbench.ps1 -N <name> -Src <compile>`
(link, bench); `run_native_bench.ps1 -Report <name> -Sources <compile> -Link <link>` (bench);
`run_native_exe.ps1 -Report <name> -Seconds 30 -Watchdog 10` (rerun the linked exe; `TRACEQ=1` traces queues);
`run_native_lldb.ps1 -Report <name> -Seconds 25` (under `lldb`, commands from `<report>/lldb.cmds`).

## 8. Probes

All take `--report`. Run those covering what you changed.

- `--clang` only: `check_native_threads`, `_font`, `_exp_heap`, `_unit_heap`, `_lists`, `_msl`, `_nand`,
  `_input`, `_save`, `_audio_out`, `_resource`, `_tpl` (optional `--disc`).
- With a compile: `check_native_audio --clang --sources [--dol]`, `check_native_proc_payloads --clang --sources`.
- With Aurora: `check_native_display_init`, `check_native_nw4r_sound`, `check_native_thp_player`
  (`--sources --aurora-import-library --runtime-dir --disc`; display also `--aurora-source`); `check_native_thp --clang --disc`.
- With a link: `check_native_proc_scripts --link-report <link> [--all]`.
- With a save: `check_native_save_dolphin --clang --save <FE10_US.dat>`.

## Gaps for a fresh clone

1. Fallback lot: depends on the private workshop and hand-patched copies.
2. DOL label inventory and layouts: frozen files, no regeneration recipe.
3. Aurora bridge: configure command, nod package and runtime DLL tree not recorded.
4. Reference toolchain in `.tools/decomp-toolchains/`: no install procedure.
5. Revision 0 `main.dol`: default path inside the old workshop.
6. Only revision 1 code with a revision 0 disc image has been run; a revision 1 image is untried for data.
