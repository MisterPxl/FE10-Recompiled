# Building and running the native bench (Windows x64)

As of December 2026. All paths are relative to the repository root. The scripts and their layout are described
in [../tools/README.md](../tools/README.md).

This builds a **test bench**, not a game executable: it links the compiled game and runs `main` until the first
missing function, a fault or a watchdog timeout. Current state: [STATUS.md](STATUS.md).

**Partially reproducible from a fresh clone.** The native compile, fallback lot, Aurora bridge, DOL layout
generation and strict link now run end-to-end without the private workshop; the few remaining setup gaps are
marked **Gap** and listed at the end.

## Prerequisites

Nothing from the game is in this repository. Game files and generated artefacts go under `.local/` (git-ignored).

- **Windows x64**, the only platform tried. No minimum version is set.
- **Your own RFEE01 disc image(s)**: the revision 1 `main.dol`, and an image for the data files (the bench has
  run with a revision 0 image).
- **LLVM-MinGW** `llvm-mingw-20261117-ucrt-x86_64` from
  [mstorsjo/llvm-mingw](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261117), unpacked in
  `.tools/llvm-mingw/` (`clang`, `lld`, `llvm-nm`, `llvm-objcopy`, `llvm-objdump`, `lldb`). The launchers
  auto-detect `.tools/llvm-mingw/*/bin` or accept `-Clang` / `$env:FE10_LLVM_MINGW_BIN`.
- **Python 3.10+** (tested with 3.12) in a virtual environment (e.g. `.venv`) with the packages pinned in
  [requirements.txt](../requirements.txt) (`pip install -r requirements.txt`: `capstone`, `pyelftools`,
  `ninja`). Installing `ninja` in the venv places `ninja.exe` next to `python.exe`, which
  `public_retarget_run.py` expects. The launchers auto-detect `.venv/`, `.tools/decompdecomp/.venv/`, or
  `python` on `PATH` (overridable via `-Python` / `$env:FE10_PYTHON`).
- **Reference toolchain** of the public decompilation in `.tools/decomp-toolchains/` (`mwcc/`, `dtk/dtk.exe`,
  `gc-wii-binutils/`, `objdiff-cli/objdiff-cli.exe`, `sjiswrap/sjiswrap.exe`). See section 0 below.
- **PowerShell** for the `run_native_*.ps1` launchers. On the maintainer's machine `powershell -File` is blocked
  by the execution policy; the launchers are run from a PowerShell session.
- **CMake 3.25+ and Ninja** for the Aurora bridge.
- **Aurora**: [encounter/aurora](https://github.com/encounter/aurora) checked out in `.local/references/aurora`
  at commit `f77492f74b0a81895511220bafa6bdc7e8bb9734` (its CMake build fetches Dawn, SDL3, libpng and zlib-ng;
  `build_aurora_bridge.ps1` downloads the pinned `nod` package).
- Optional: a real save `FE10_US.dat` (Dolphin NAND or Wii) for `check_native_save_dolphin.py`.

## 0. Reference toolchain (`.tools/decomp-toolchains/`)

Required on Windows for `public_retarget_run.py` (step 2) and `dtk disc extract` (step 1). None of these
binaries are tracked in the repository.

| Tool | Version | Source | Destination | SHA-256 |
| --- | --- | --- | --- | --- |
| `dtk` | `v1.8.4` | [encounter/decomp-toolkit](https://github.com/encounter/decomp-toolkit/releases/download/v1.8.4/dtk-windows-x86_64.exe) | `.tools/decomp-toolchains/dtk/dtk.exe` | `6a693e95aa4d30acccc673343302a4abdfa3146bd0fb15cb1a2bce924cbc782a` |
| `gc-wii-binutils` | `2.42-2` | [encounter/gc-wii-binutils](https://github.com/encounter/gc-wii-binutils/releases/download/2.42-2/windows-x86_64.zip) | `.tools/decomp-toolchains/gc-wii-binutils/` | `bd95bd57607efb45c437e97b77ec199073e242869027eb72196b0720611bb1c1` |
| `mwcc` (CodeWarrior) | `20251118` | [files.decomp.dev](https://files.decomp.dev/compilers_20251118.zip) (proprietary) | `.tools/decomp-toolchains/mwcc/` | `69b0d4980a2eccea4ae6e70b486714b5190cb6c75e3bc7b8fb5878a8854d0d1c` |
| `objdiff-cli` | `v3.8.2` | [encounter/objdiff](https://github.com/encounter/objdiff/releases/download/v3.8.2/objdiff-cli-windows-x86_64.exe) | `.tools/decomp-toolchains/objdiff-cli/objdiff-cli.exe` | `36d229ac6ce74a26b47f42cf86ea8e808d8cd834a54aa62d7ed3f47b765d971b` |
| `sjiswrap` | `v1.2.2` | [encounter/sjiswrap](https://github.com/encounter/sjiswrap/releases/download/v1.2.2/sjiswrap-windows-x86.exe) | `.tools/decomp-toolchains/sjiswrap/sjiswrap.exe` | `01d50fa1148cfc3c3b16658c6c9b1c0d9f5324cde79ed6c09ef8353af9d63adf` |

From the repository root in PowerShell:

```powershell
$tc = ".tools/decomp-toolchains"
$dl = "$tc/.downloads"
foreach ($dir in @($dl, "$tc/dtk", "$tc/gc-wii-binutils", "$tc/mwcc", "$tc/objdiff-cli", "$tc/sjiswrap")) {
  New-Item -ItemType Directory -Force $dir | Out-Null
}

$items = @(
  @{ Url = "https://github.com/encounter/decomp-toolkit/releases/download/v1.8.4/dtk-windows-x86_64.exe";
     Sha = "6a693e95aa4d30acccc673343302a4abdfa3146bd0fb15cb1a2bce924cbc782a"; Out = "$tc/dtk/dtk.exe" },
  @{ Url = "https://github.com/encounter/objdiff/releases/download/v3.8.2/objdiff-cli-windows-x86_64.exe";
     Sha = "36d229ac6ce74a26b47f42cf86ea8e808d8cd834a54aa62d7ed3f47b765d971b"; Out = "$tc/objdiff-cli/objdiff-cli.exe" },
  @{ Url = "https://github.com/encounter/sjiswrap/releases/download/v1.2.2/sjiswrap-windows-x86.exe";
     Sha = "01d50fa1148cfc3c3b16658c6c9b1c0d9f5324cde79ed6c09ef8353af9d63adf"; Out = "$tc/sjiswrap/sjiswrap.exe" },
  @{ Url = "https://github.com/encounter/gc-wii-binutils/releases/download/2.42-2/windows-x86_64.zip";
     Sha = "bd95bd57607efb45c437e97b77ec199073e242869027eb72196b0720611bb1c1"; Zip = "$dl/binutils.zip"; Dir = "$tc/gc-wii-binutils" },
  @{ Url = "https://files.decomp.dev/compilers_20251118.zip";
     Sha = "69b0d4980a2eccea4ae6e70b486714b5190cb6c75e3bc7b8fb5878a8854d0d1c"; Zip = "$dl/compilers_20251118.zip"; Dir = "$tc/mwcc" }
)

foreach ($it in $items) {
  $target = if ($it.Zip) { $it.Zip } else { $it.Out }
  Invoke-WebRequest -Uri $it.Url -OutFile $target
  $actual = (Get-FileHash -Algorithm SHA256 $target).Hash.ToLowerInvariant()
  if ($actual -ne $it.Sha) { throw "SHA-256 mismatch for $($it.Url): got $actual" }
  if ($it.Zip) { Expand-Archive -Path $it.Zip -DestinationPath $it.Dir -Force }
}
```

Both archives extract directly into their destination folders (`gc-wii-binutils/powerpc-eabi-*.exe` and
`mwcc/GC/`, `mwcc/Wii/`, etc.). Make sure you invoke `public_retarget_run.py` with the venv Python
(`.venv\Scripts\python.exe`) so that `ninja.exe` sits alongside `python.exe`.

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
only needed when retargeting or checking revision 0 (`--revision 0`); the Windows x64 native build only needs
revision 1.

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

The link needs a lot folder (`manifest.json` with every entry `ok`, `obj/*.obj`, `obj/main.obj`) covering the
258 functions without an exact source in the pinned decompilation. `public-base/fallbacks/` holds the manifest
(`selection.json`), 36 minimal unified patches for upstream `equiv/` and `wip/` files (`patches/`), and 84
self-contained CC0 stand-ins (`sources/`). Build the complete lot in one command:

```powershell
python tools/native/fallbacks/native_fallbacks.py --tree .local/retarget/rd-rev1 `
  --native-port-overlay .local/diagnostics/native-public-<name>/native-overlay.json `
  --out .local/native-fallbacks/<lot>
```

Expected: 258/258 `ok` (257 objects, about 9 s), exit code 0, with GX-pipe rewrites, resource/heap overlays,
and float-ABI fixes applied and checked automatically.

## 5. Aurora bridge

`native-port/aurora/` builds `fe10_aurora.dll` and `libfe10_aurora.dll.a` (default build folder:
`.local/aurora-bridge-win64`) against [encounter/aurora](https://github.com/encounter/aurora) checked out at
commit `f77492f74b0a81895511220bafa6bdc7e8bb9734` in `.local/references/aurora`:

```powershell
git clone https://github.com/encounter/aurora .local/references/aurora
git -C .local/references/aurora checkout f77492f74b0a81895511220bafa6bdc7e8bb9734
.\tools\native\scripts\build_aurora_bridge.ps1                 # fresh deps + bridge build
.\tools\native\scripts\build_aurora_bridge.ps1 -SkipAuroraDeps # rebuild bridge only
.\tools\native\scripts\build_aurora_bridge.ps1 -DryRun         # print CMake commands only
```

What `build_aurora_bridge.ps1` does (with LLVM-MinGW's `bin/` prepended to `PATH`):

1. **Aurora dependencies & runtime DLLs (`.local/aurora-win64/_deps/`)** — downloads the pinned prebuilt `nod`
   package (`v2.0.0-alpha.12`, `libnod-windows-x86_64.tar.gz`) into `.local/aurora-win64/_deps/nod_prebuilt-src/`,
   configures Aurora with Ninja (`-DAURORA_RVL=ON`, `-DAURORA_ENABLE_DVD=OFF`, `-DAURORA_ENABLE_CARD=OFF`,
   `-DAURORA_ENABLE_THP=OFF`, `-DAURORA_ENABLE_EXAMPLES=OFF`, `-DAURORA_ENABLE_TESTS=OFF`,
   `-DAURORA_CACHE_USE_ZSTD=OFF`, `-DTRACY_ENABLE=OFF`), and builds `zlib-ng` and `png_shared`. This populates
   all five runtime DLL folders (`dawn_prebuilt-src/bin`, `nod_prebuilt-src/bin`, `sdl3_prebuilt-src/bin`,
   `png-build`, `zlib-build`).
2. **Bridge configure & build (`.local/aurora-bridge-win64`)** — configures `native-port/aurora/` with Ninja,
   LLVM-MinGW `clang.exe` / `clang++.exe`, `-DCMAKE_BUILD_TYPE=Release`, `-DFE10_AURORA_SOURCE=...`,
   `-DFE10_NOD_ROOT=...`, `-DFETCHCONTENT_BASE_DIR=...`, `-DAURORA_CACHE_USE_ZSTD=OFF`,
   `-DAURORA_ENABLE_CARD=ON`, `-DAURORA_ENABLE_THP=ON`, then builds `--target fe10_aurora`.

`native-port/aurora/CMakeLists.txt` generates patched copies of Aurora's `lib/gx/gx.cpp` (GX shutdown release),
`lib/dolphin/thp/THPDec.cpp` (`kBuggyQuarterIdct = true`), and Dawn's `DawnNative.h` (MSVC `ChainedStruct` tail
padding under MinGW) in the build directory without editing `.local/references/aurora`, and fails at configure
time if those lines change. For incremental edits under `native-port/aurora/`, rebuild with
`cmake --build .local/aurora-bridge-win64 --target fe10_aurora` (a bench still running locks `fe10_aurora.dll`).

## 6. DOL layouts and link

First generate the DOL label inventory and Clang IR layout measurements (`labels-dol.tsv`, `layouts.json`,
`relocation-layouts.json`) from your revision 1 tree (about 42 s; rerun when overlays or the fallback lot
change DOL data references):

```powershell
python tools/native/dol/native_dol_generate.py --tree .local/retarget/rd-rev1 `
  --sources .local/diagnostics/native-public-<name> --fallbacks .local/native-fallbacks/<lot> `
  --aurora-import-library .local/aurora-bridge-win64/libfe10_aurora.dll.a `
  --out .local/diagnostics/native-dol-<name>
```

Then run the strict *report* link:

```powershell
python tools/native/native_link_public.py --sources .local/diagnostics/native-public-<name> `
  --fallbacks .local/native-fallbacks/<lot> --report .local/diagnostics/native-link-<name> `
  --dol-inventory .local/diagnostics/native-dol-<name>/labels-dol.tsv `
  --dol-layouts .local/diagnostics/native-dol-<name>/layouts.json --dol-relocations `
  --dol-relocation-layouts .local/diagnostics/native-dol-<name>/relocation-layouts.json `
  --aurora-import-library .local/aurora-bridge-win64/libfe10_aurora.dll.a
```

Exit code 1 is expected while unresolved symbols remain, with `unresolved.tsv`, `duplicates.txt`,
`link-summary.json` and `fe10-rd-rev1.rsp`. Latest: 630 unresolved, 0 duplicates.

## 7. Bench

```powershell
python tools/native/checks/check_native_main_after_display.py --sources .local/diagnostics/native-public-<name> `
  --link-report .local/diagnostics/native-link-<name> --dol .local/orig-rev1/RFEE01/sys/main.dol `
  --main-object .local/native-fallbacks/<lot>/obj/main.obj `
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

## Remaining gaps for a fresh clone

1. Revision 0 `main.dol`: default path inside the old workshop (only needed for `--revision 0`, pass `--dol`).
2. Only revision 1 code with a revision 0 disc image has been run; a revision 1 image is untried for data.
