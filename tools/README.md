# tools

Scripts that build, link, probe and reconstruct the native PC port of Fire Emblem: Radiant Dawn (FE10).

They are written for a Windows development machine: LLVM-MinGW under `.tools/llvm-mingw/`, the game files and
every build tree under `.local/`. Both folders are git-ignored and are not part of the repository. Without the
game files, and without that toolchain, most scripts only start and print their `--help`.

## Layout

| Folder | Content |
| --- | --- |
| `native/` | Build and link entry points (`native_compile_public.py`, `native_link_public.py`), their shared helpers, the port prelude header |
| `native/overlays/` | `native_*_overlay.py`: each rewrites some reconstructed sources for x64; `native_port_overlay.py` aggregates them into a clang virtual file overlay |
| `native/dol/` | `native_dol_*.py`: data read from the game's `main.dol` (aliases, vtables, relocations, layouts, ...) |
| `native/fallbacks/` | C bodies standing in for functions still in assembly, and the scripts that stage and compile them |
| `native/inventories/` | Inventories and evidence scripts (bit-fields, ODR, float ABI, DOL labels, proc payloads) |
| `native/checks/` | `check_native_*.py` probes with their C/C++ sources; `check_native_main_after_display.py` is the main bench |
| `native/scripts/` | PowerShell launchers for the bench, the compile/link cycle and the debugger runs |
| `public_base/` | Tooling for the pinned public decompilation: retarget, export, trial; `public_retarget_shim/` is the Windows shim copied into the retargeted tree |
| `decomp/` | decompdecomp and permuter workflow (triage, permuter, pragma sweep) and `patches/` for decompdecomp and the DOL build |
| (root) | `inspect_game.py`, `aurora_coverage.py`, `aurora_extra_names.json`, `check_repo_hygiene.py`, `_paths.py` |

## Main entry points

Run from the repository root with a Python 3.10+ virtual environment with `requirements.txt` installed
(`.venv\Scripts\python.exe` on Windows; the launchers also fall back to
`.tools\decompdecomp\.venv\Scripts\python.exe` or `python` on `PATH`).

- Compile the reconstructed sources: `tools/native/native_compile_public.py` (`--clang`, `--tree`, `--mode sources`, `--out`).
- Link them with `native-port/` and the Aurora bridge: `tools/native/native_link_public.py` (`--sources`, `--fallbacks`, `--report`).
- Compile, link and run the bench in one go: `tools/native/scripts/run_native_cycle.ps1 -N <name>`.
- Bench alone: `tools/native/scripts/run_native_bench.ps1 -Report <name>`, which runs `tools/native/checks/check_native_main_after_display.py`.
- Other probes: `tools/native/checks/check_native_*.py`.
- Public base: `tools/public_base/public_retarget_run.py` (`stage`, `build`, `all`, ...), built on `public_retarget.py`; `public_base_export.py` exports matched functions.

Each script documents its options with `--help`.

## Imports

Modules import each other by file name (`from native_call_overlay import ...`), whatever folder they sit in.
`_paths.py` puts every module folder of `tools/` on `sys.path`. A script that imports other modules of `tools/`
starts with these two lines, where `N` is the depth of the script's folder below `tools/`
(`1` for `tools/native/x.py`, `2` for `tools/native/checks/x.py`):

```python
sys.path.insert(0, str(Path(__file__).resolve().parents[N]))
import _paths  # noqa: E402,F401
```

No `PYTHONPATH` is needed. Library modules do not repeat the lines: they are imported by a script that has run them.
A new folder with Python modules must be added to `MODULE_FOLDERS` in `_paths.py`, and file names must stay unique
across `tools/`.

Scripts compute the repository root from their own location (`Path(__file__).resolve().parents[N]`) and refer to
other tools by their path from the root (`tools/native/native_port_prelude.h`).
