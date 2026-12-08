# FE10 native port — porting notes

Technical knowledge needed to work on the Windows x64 port of Fire Emblem: Radiant Dawn, organized by subject.
It is distilled from the French working journal of 2–7 December 2026 (the full journal is kept in the private
archive). Every statement keeps the journal's level of proof:

- **compiled**: the code builds (clang objects, or a link);
- **runs**: observed executing, in a probe or in the bench;
- **verified**: compared against an independent reference (disc bytes, DOL, SDK transcription, Dolphin save…);
- **playable**: nobody has played anything yet.

Tool scripts are named by file name only; [../tools/README.md](../tools/README.md) says which folder holds each kind.
Paths under `.local/` are local, untracked working directories.

**Revision caveat.** The code is built from the public decompilation for RFEE01 **revision 1** and checks a
revision 1 `main.dol`, but the disc image used by every bench and disc probe so far is RFEE01 **revision 0**.
Assets read from the disc (TPL, sound, THP, saves) have only been checked on revision 0.

---

## 1. State at a glance

| Item | State |
| --- | --- |
| Compile (clang, x86_64-w64-windows-gnu) | 2,903 / 2,903 units, 0 errors (game sources, SDK audio, nw4r snd) |
| Fallback batch | 258 replacement functions (257 objects), all compile |
| Strict PE link | **still fails**: 636 unresolved symbols at the latest graphics link (`gfx-28`), 0 duplicates (from 4,434 unresolved / 31 duplicates at the first attempt) |
| Bench executable | links only because every unresolved symbol is replaced by a self-naming fixture |
| Furthest point reached | the opening movie is **displayed** for 100 s without fault, with a wrong red/magenta colour cast; logos not seen |
| Sound | the AX mixer chain is verified by probes on disc sounds; **no game sound has been mixed in the bench** (no scene requests one yet) |
| Saves | console-format read/write verified by a probe on a real Dolphin save; **no save created or loaded in the game** |
| Input | scripted input reaches the game's pad reader; no progression driven by input observed |
| Playable | no |

---

## 2. Native build pipeline

```text
public decompilation, revision 1 (pinned; tree in .local/retarget/rd-rev1)
  -> per-function sources + clang VFS overlay of TARGET_PC edits   (native_port_overlay.py)
  -> clang -c, x86_64-w64-windows-gnu, LLVM-MinGW                  (native_compile_public.py)
  -> fallback batch for functions still in asm / not compiled      (native_fallbacks.py)
  -> generated DOL data objects + aliases                          (native_dol_*.py, native_nw4r_aliases.py)
  -> strict LLD PE link                                            (native_link_public.py)
  -> bench: full exe, unresolved symbols as fixtures               (check_native_main_after_display.py)
  -> probes: one subsystem each                                    (check_native_*.py)
```

### 2.1 What is compiled: per-function sources, not build units

The public project glues per-function sources into translation units to reproduce the DOL layout for CodeWarrior
(`gen_tu.py` of the public tree). Those units are the wrong input for the port:

- each per-function source declares its own structures and prototypes; glued together (C++, separate namespaces)
  they become conflicting types that CodeWarrior tolerates and clang rejects (4,443 errors in the first trial);
- functions that do not match yet are `asm` blocks of original PowerPC instructions (2,004 errors);
- `gen_tu.py` reads the sources as if `TARGET_PC` were undefined, so the port branches disappear.

The port therefore compiles the per-function sources directly (`native_compile_public.py --mode sources`,
`--all-sources` adds the reconstruction files left out of the final DOL units: 2,816 game sources). `FE10_NONMATCHING`
is defined everywhere. Seven `.c` extracts that contain classes or namespaces (from mixed CodeWarrior units) are
compiled as C++ while keeping their C symbols (`native_cpp_sources` in the compile report). With `--native-port`,
the 15 audio SDK units (AX, AXFX, DSP, later WENC and three MEM units) and the nw4r units are added with their own
flags, giving 2,903 units.

The public sources contain 2,673 `#if TARGET_PC` blocks that use names whose definitions are **not published**
(`FE10_PROTO`, `p32arg`, `ptr32<T>`, `p32ret`, `FE10_PTRINT`, `FE10_P32`). `native_port_prelude.h` gives our own
definitions, deduced from their uses: they make the code compile, they are guesses about behaviour.

Toolchain: clang 23.1.6 from llvm-mingw 20261117 (UCRT, x86_64), LLD, `llvm-nm`, `llvm-objdump`, `llvm-cxxfilt`,
and `lldb.exe` (shipped with llvm-mingw).

### 2.2 Overlays

All PC changes are applied as a clang VFS overlay (`native-overlay.json`, written by `create_overlay` in
`native_port_overlay.py`): the reference tree on disk is never modified. `native_port_overlay.py` calls a long,
ordered list of topic overlays (`native_*_overlay.py`). Conventions:

- every edit replaces whole lines under `#if TARGET_PC`, with the original text in the `#else` branch;
- an edit whose anchor text no longer matches stops the overlay and names the file;
- order matters: e.g. the audio overlay runs before `native_thread_types_overlay.py`; `save_edits`, `thp_edits`,
  `movie_caption_edits`, `unit_slot_edits` come late; `native_proc_payload_overlay.py` and
  `native_float_abi_overlay.py` run after all others because they analyse the already-edited text.

See section 3 for why.

### 2.3 Fallbacks for functions still in asm

Functions with no compilable C in the tree are provided by a **fallback batch** ("lot") built by
`native_fallbacks.py` from the workshop (decompdecomp) or `equiv/` sources: 258 functions in 257 objects. Batches
live in `.local/native-fallbacks/<name>/` with a manifest, and the `run_native_*.ps1` wrappers name the default
batch (latest recorded: `rd-rev1-windows-20261206-x64-gfx-thp-3`).

The tree overlay **cannot reach** precompiled fallbacks. Fixes reach them in two ways:

- source patch hooks applied by `native_fallbacks.py` when a batch is regenerated (`archive_fallback_source`,
  `thp_fallback_sources`, `heap_fallback_sources`, `float_abi_fallback_source`, resource and bit-field hooks);
- "derive" tools that copy a batch, rewrite some sources and recompile them with the manifest's command:
  `native_gx_fallbacks.py` (write-gather pipe), `native_resource_fallbacks.py`, `native_heap_fallbacks.py`,
  `native_float_abi_overlay.py`.

Several workshop fallbacks turned out to be wrong beyond pointer width (they read console offsets from zeroed
labels, ignore arguments, or call undefined C++ names). Treat any fallback on a failing path as suspect.

### 2.4 Strict link

`native_link_public.py` links with LLD with duplicate-definition and unresolved-symbol checks enabled. Inputs: the
game objects, the fallback objects, `native-port/` support files, generated objects (`dol_labels.obj`,
`dol_data.obj`, `audio-aliases.obj`), the AX mixer, and the Aurora bridge import library
(`--aurora-import-library`). Useful options: `--dol-inventory`, `--dol-layouts`, `--dol-relocations`,
`--dol-relocation-layouts`. Outputs: `unresolved.tsv`, `duplicates.txt`, response files, LLD logs.

`native_link_ownership.py` keeps a single external definition per function (string-pool helpers made local,
redundant sources reduced to declarations): duplicates went from 31 to 0. A "report link" ends with exit code 1
as long as unresolved symbols remain; that is expected.

### 2.5 The bench

`check_native_main_after_display.py` links the **complete** executable from the latest link report and runs the
game's `main` (renamed `fe10_smoke_main`) on Windows with Aurora and Dawn D3D12, off-screen by default. Only
`main.obj` and `native-port/` files are rebuilt per run.

- Every symbol the strict link leaves unresolved becomes a **fixture**: a function or 4 KiB data block that, when
  called, names itself, prints the stack and stops. Data fixtures are zero-filled, so a missing vtable or script
  shows up as a null call or an immediately terminating script, not as a fixture hit.
- Access violations and null calls are reported with the faulting address and an unwound stack, resolved with
  `llvm-nm`.
- Watchdog: 20 s by default (`FE10_WATCHDOG_SECONDS`). Exit code 5 means "no missing call and no fault"; it then
  lists every thread (state, priorities, wait) with its stack. The bench ends with `TerminateProcess` after writing
  `result.json`.
- Wrappers: `run_native_bench.ps1` (stops at 120 s and then writes no `result.json`), `run_native_cycle.ps1`,
  `run_native_linkbench.ps1`, `run_native_lldb.ps1`, `native_audio_lldb.ps1`. Shared runs are serialized by
  `bench.lock` / `common.lock`.

```text
check_native_main_after_display.py --sources <native compile report>
  --link-report <link report> --dol <main.dol rev 1> --main-object <main.obj>
  --aurora-source <aurora> --aurora-import-library <libfe10_aurora.dll.a>
  --runtime-dir <DLL dir> (repeatable) --disc <image> --report <dir>
```

Debugging: lldb auto-continue breakpoints work well (`breakpoint set -n <fn> -G true`, then one
`breakpoint command add N -o "<cmd>"`; a second `-o` replaces the first and `finish` does not work inside a
breakpoint command). lldb slows the game a lot and unevenly (0.4–7.6 fps observed instead of 60).

### 2.6 Probes

Each probe compiles a subsystem with the build's flags and overlay, links it against stubs or the real native
files, and checks behaviour. They are the main evidence for "runs" and "verified".

| Probe | Checks |
| --- | --- |
| `check_native_display_init.py` | `DisplayInit` (`fn_8008BDDC`) returns with Aurora D3D12 off-screen, no fixtures |
| `check_native_threads.py` | scheduler: preemption, priority inheritance, yield, sleep, semaphores, queues (exact event orders) |
| `check_native_exp_heap.py`, `check_native_unit_heap.py` | SDK heap semantics, random operation runs |
| `check_native_lists.py` | nw4r `ut_list` against a model |
| `check_native_msl.py`, `check_native_font.py` | C runtime edge cases from the DOL; IPL font replacement |
| `check_native_unit_construction.py` | construction/destruction/reset of the 254 units and 11 factions |
| `check_native_tpl.py` | TPL conversion; with `--disc`, all 874 `.tpl` files and 2,563 textures |
| `check_native_input.py` | scripted input parser and merge (130 checks) |
| `check_native_nand.py`, `check_native_save.py`, `check_native_save_dolphin.py` | NAND service, save overlay, real Dolphin save round trip |
| `check_native_resource.py` | archive manager unload/evict |
| `check_native_audio.py`, `check_native_audio_out.py`, `check_native_nw4r_sound.py` | AX/DSP/mixer, SDL3/WAV output, nw4r sounds from the disc |
| `check_native_thp.py`, `check_native_thp_player.py` | THP decoders, ported THP player |
| `check_native_proc_scripts.py`, `check_native_proc_payloads.py` | DOL proc script conversion, proc payload layouts |
| `check_native_bitfields.py`, `check_native_bitfield_cases.py` | CodeWarrior vs clang bit-field allocation; overlaid cases |

Probes are not rerun automatically; the journal often notes which ones were rerun after a change. Check before
claiming non-regression.

### 2.7 Aurora bridge (`native-port/aurora`)

`fe10_aurora.dll` wraps Aurora (encounter/aurora at `f77492f74b0a`, MIT) and exports Aurora functions under the
game's DOL names through `exports.def` (`fn_XXXXXXXX=RealName`). It also holds bridge code: `display.c` (frames,
VI, DVD helpers), `input.c`, `texture.c`, `pipe.c`, `capture.c`, `mtx44.c`, `dawn_descriptor.cpp`.

Build with CMake + Ninja and the LLVM-MinGW compilers: `FE10_AURORA_SOURCE`, `FE10_NOD_ROOT` (nod package pinned by
Aurora with `bin/nod.dll` and `lib/nod.lib`), `AURORA_CACHE_USE_ZSTD=OFF`, `-DAURORA_ENABLE_CARD=ON`;
`AURORA_ENABLE_THP` is forced on. Target `fe10_aurora` produces the DLL and `libfe10_aurora.dll.a`. Runtime DLLs:
Dawn, SDL3, nod, libpng, zlib. Aurora links `aurora::pad`, `aurora::wpad`, `aurora::kpad`, `aurora::mtx`,
`aurora::thp`.

Policy: a GX/VI function is exported under its DOL name only when every caller's declaration matches Aurora's
prototype (65 GX functions in the first batch, 28 MTX/VEC/QUAT). Others go through bridge adapters or stay
unresolved until their callers are fixed.

### 2.8 Runtime environment variables

| Variable | Meaning |
| --- | --- |
| `FE10_DOL` | path to `main.dol` rev 1 (default: `main.dol` in the working directory) |
| `FE10_DISC` | disc image, mounted by Aurora at the first VI call |
| `FE10_AURORA_USER_DIR` | Aurora user dir (CARD, input bindings, default NAND root) |
| `FE10_NAND_ROOT` | NAND root (else `<aurora user>\nand`, else `.\nand`) |
| `FE10_FONT_FILE` | TTF replacing the IPL font (default `fonts/Roboto-Medium.ttf` next to the exe) |
| `FE10_WINDOW=1` | open an SDL window and pump events (needed for real controllers) |
| `FE10_GFX_TRACE=1`, `FE10_CAPTURE_DIR`, `FE10_CAPTURE_FRAMES`, `FE10_CAPTURE_EVERY`, `FE10_CAPTURE_SELFTEST=1` | GX trace and EFB PNG captures |
| `FE10_INPUT_SCRIPT`, `FE10_INPUT_LOG=1` | scripted input |
| `FE10_AUDIO_DEVICE=0`, `FE10_AUDIO_WAV`, `FE10_AUDIO_STRICT`, `FE10_TRACE_AUDIO` | audio output, capture, strict mixer, trace |
| `FE10_TRACE_QUEUES=1` | trace OS message queues |
| `FE10_WATCHDOG_SECONDS` | bench watchdog |

---

## 3. Why overlays rather than editing the decompilation

- **The reference build stays verifiable.** The decompilation's goal is a byte-matching `main.dol`. PC changes in
  `#if TARGET_PC` blocks, with the original in `#else`, leave the CodeWarrior build unchanged, so matching can
  continue and every adaptation stays visible as a diff against the original.
- **Same convention as upstream.** The public project's author already uses `TARGET_PC` blocks; following that
  convention keeps our changes mergeable. A separate patch series (as Recharged does) would conflict with those
  blocks at every update.
- **Generated, not hand-maintained.** Most overlays are tools that find their sites from the source text, the
  clang AST or the DOL, rather than lists of files (proc payloads, float ABI, bit-fields, ODR). New decompiled code
  is picked up without editing shared tables. Where a registry is needed, registration is local (proc script
  commands, probe cases, DSP memory zones).
- **The DOL stays the user's.** Game data is read at startup from the user's `main.dol`, never copied into the
  repository (section 5).

---

## 4. Memory model

### 4.1 Principle: Wii data layout, 32-bit window offsets

The host is 64-bit. Game data that is read in place (archives, `.bin` tables, DOL tables, save buffers) keeps its
Wii layout and big-endian words, and **pointers stored in such data are 32-bit offsets into a window**, as the
upstream `host:` comments describe ("pointer slots are 32-bit window offsets"). Native structures compiled by clang
use host pointers.

### 4.2 The window and the arenas

- Windows reserves one contiguous window: **24 MiB for MEM1, then 64 MiB for MEM2** immediately after
  (`windows_arenas.c`, `memory_ranges.c`). The ranges must be registered before scripts or archives are used.
- **Archive words** (`fe10_native_archive_encode/decode`, `fe10_native_archive_is_mem2`): `0x80000000 + offset`
  for MEM1, `0x90000000 + offset` for MEM2, preserving the `0x8`/`0x9` prefixes that lists and allocators test.
- **`FE10_P32(T)`** is a 4-byte offset into the registered window; offset 0 means `NULL`, so the first byte of the
  window is reserved (`fe10_native_ptr32_set_window/decode/load/store`; overlays use helpers such as `fe10_p32`,
  `fe10_c32`, `fe10_ld32` for big-endian loads).
- **Physical addresses** for the DSP (`windows_native_memory.c`): MEM1 at 0, MEM2 at `0x10000000` (archive word
  minus `0x80000000`), registered static zones from `0x14000000`, 32-byte aligned. `OSCachedToPhysical` panics on
  an address outside these ranges.
- **Startup arenas** (DEMO code, compiled): MEM1 holds the 512 KiB GX FIFO, two frame buffers and the game's 5 MiB
  heap; MEM2 holds a boot allocator and DEMO's 7.5 MiB sub-heap. The sound heap (`0x1800000`) and the stream buffer
  heap (`0x180000`) come from the DEMO allocator, so they are in the window (read in code; the stream buffer is not
  observed).
- `IsValidPtr` is replaced by a check of the full host address against the registered MEM1/MEM2 ranges.

### 4.3 Pointer-width fallout

Pointer↔integer conversion errors went from 1,254 to 0 over about fifteen compile passes (2–5 Dec). Recurring
patterns, all handled under `TARGET_PC`:

- structures grow when they hold pointers; every hard-coded Wii offset or stride must be found (unit stride
  `0x468` native vs `0x3F0` Wii, inventory entry `0x30` vs `0x28`, `Unit::w3C4` at `+0x43c`);
- a vtable pointer is 8 bytes instead of 4: raw accessors at Wii offsets overwrite half of it
  (`native_pad_overlay.py` shifts four pad accessors by 4);
- message queues: an OS message is an 8-byte pointer while the game buffer holds 4, so the native queue owns its
  storage; a message converted to `u32` in `fn_802359BC` still truncates;
- pools must use the native element stride; static destructor chains use native-size links;
- the CodeWarrior array runtime (`__construct_new_array` `fn_8028BE18`, `__construct_array` `fn_8028BFD8`,
  `__destroy_arr` `fn_8028C0D0`) is reimplemented in `native-port/array_runtime.cpp` (stride and count at `+0`/`+4`,
  first element at `+0x10`, constructor flag 1, destructor flag −1 in reverse order);
- the proc header grows from 0x30 to `FE10_PROC_PAYLOAD_OFFSET` (0x58) bytes (section 6).

### 4.4 Cache and low memory

- `DCFlushRange`, `DCInvalidateRange`, `DCStoreRange*`: no-ops (single memory). `DCZeroRange` zeroes the exact
  range (callers already round to 0x20). Locked-cache transfers use a native buffer.
- Reads of console low memory crash: the bus clock at `0x800000F8` (45 reads in 31 files) is replaced by
  `FE10_WII_BUS_CLOCK_HZ` (`os_clock.h`, `native_clock_overlay.py`; `__OSBusClock` defined in `windows_os.c`).
  **Other low-memory reads have not been searched.**

---

## 5. Data from main.dol

The repository contains no game bytes. Generated objects carry sizes, offsets and read operations; the bytes come
from the user's DOL at startup. The loader checks size and SHA-1 of RFEE01 revision 1 and refuses a missing or
different DOL. It runs before ordinary C++ constructors (priority 101) and `main`.

### 5.1 Label inventory

`native_dol_label_inventory.py` crosses every unresolved `lbl_*` with the symbol map, the loaded and BSS ranges,
DTK's extracted sections and `R_PPC_ADDR32` relocations. It describes the Wii data; it does **not** validate the
x64 layout each consumer expects. Classes at the first inventory (3,792 labels): strings/bytes 1,013, scalars 481,
zero-initialized 973, data with addresses to relocate 248, data with Wii code addresses 792, sized blocks of
unconfirmed format 234, aliases 50.

Sizes are measured from the clang IR of the units that reference each declaration (`native_dol_layouts.py`,
`--dol-layouts`). Labels declared with several sizes get the largest (59 labels; consistency of their uses not
verified).

### 5.2 What the generators handle

- **Plain data and zero storage**: 2,467 labels in the first generated object (1,494 initialized from the DOL).
- **Relocated data** (`native_dol_relocations.py`, `--dol-relocations`): all 248 candidates integrated. Each field
  is checked against DTK relocations and must have a native target. The 13 compact UI tables keep big-endian address
  words; only DTK-confirmed fields are redirected.
- **Vtables** (`native_dol_vtables.py`, `native_dol_pad.py`, `native_dol_dialogue.py`, families declared in
  `native_dol_data.py`): CodeWarrior vtables start with two zero header words; the native symbol points at the first
  method. Pure virtual slots stay null. Covered so far: dialogue tables (381 entries in 13 tables), range functors
  (33 tables, 66 entries), pads (343 slots), archive lock and entries, several `.ctors` objects. `fn_8006C2D0`
  forms an address inside a vtable table (`0x8037FB30`); such cases need the native entry point.
- **Strings**: any label whose DOL bytes are only NUL-terminated printable strings followed by zeros, DTK-covered,
  without relocation, and declared natively as byte arrays, is initialized automatically (`AUTO_STRING_OFFSETS`,
  `string_pool_offsets`). Bytes ≥ 0x80 (Shift-JIS) are copied as is. Empty strings between non-empty ones belong to
  the block. This unlocked 126 tables, including the `.cmp/.pak/.cms` extension table and window file names.
- **Function pointer tables** (`native_dol_code_pointers.py`): tables whose words are all null or relocations to
  native functions and that are not vtables (3 tables). Of the 375 mixed "code address" tables, 353 turned out to
  be proc scripts (section 6.2); 22 remain, plus 414 vtable-like tables not yet emitted.
- **`.bin` files with relocated pointers**: `fn_80075874` relocates `.bin` tables in place but keeps the console
  layout (big-endian count, then 32-bit window addresses). Readers must use `fe10_ld32` then `fe10_p32` (caption
  data, game registry records, conversation tables).

### 5.3 Static constructors (`.ctors`)

The DOL's `.ctors` table (55 entries, `0x803609A0`–`0x80360A7C`) is **not executed wholesale**: some entries
duplicate constructors clang already emits for real globals. `native_static_init_overlay.py` turns individual
entries into `__attribute__((constructor(110 + rank)))` when the bench needs them (entries 11, 13, 14, 18, 20, 35,
38 so far). `__register_global_object` does nothing: the program exits without running static destructors.

### 5.4 Audio tables read at runtime

`windows_audio.c` reads three blocks from the DOL at the first `DSPReset` or `__AXFXGetLfoSinTable`: the AX
microcode `axDspSlave` (`0x80395560`, 0x2000), `__AXCompressorTable` (`0x803945A0`, 0xFC0) and the LFO sine table
(`0x80397700`, 0x200), each checked by SHA-256 (`bcrypt.dll` loaded dynamically, because lld in MinGW mode ignores
`#pragma comment(lib)`). Without a DOL the tables stay zero; a DOL that is not revision 1 panics.

---

## 6. Proc engine and scripts

### 6.1 Proc layout

The game's process objects (procs) live in a native pool (`lbl_803D9A58`, 0x158-byte `Proc`). The console header is
0x30 bytes; the native header is `FE10_PROC_PAYLOAD_OFFSET` = 10 pointers + 8 = **0x58** bytes (`proc_layout.h`).
Any payload view that keeps `u8 pad[0x30]`, or any raw access at `p + 0x34`, overwrites `parent`, `child`, `next`
or `prev`.

### 6.2 Proc scripts converted at link time

Script word: `(arg << 16) | (len << 12) | (group << 8) | opcode`, group on 3 bits as in the dispatcher
`fn_80085F0C`; a zero word ends the script. Decision (option B): convert DOL scripts into native `void*` scripts at
link time, the form of the hand-written scripts (`sFade`), instead of interpreting Wii words at runtime.

- `native_dol_proc_scripts.py` describes commands by local registration, `command(group, opcode, handler,
  *operands)`, with operand kinds `WORD`, `CODE`, `NAME`, `SCRIPT` (converted recursively), `DATA`, `OPAQUE`.
  Groups 0 (41 handlers), 1 and 2 (12 handlers) are described; op 0.34 is not (unused).
- Scripts are rejected with a reason in `proc-scripts.tsv` (unknown command, inconsistent length, relocation on a
  number, address without relocation, non-native function…). DTK places false relocations on command words
  (`0x80071200`); they are kept as numbers unless they hit a symbol start.
- Result: **354 scripts converted** (including `GameController` `lbl_803832E0`), 9,129 slots, checked word by word
  against the DOL by `check_native_proc_scripts.py --all` (independent recomputation). Unresolved symbols dropped
  from 1,032 to 679. `lbl_80385090` remains (it calls `0x800FC5D4`, absent from the native build).
- Group 2 handlers read scripts through a Wii `ScriptCtx`; `native_proc_commands_overlay.py` routes them through
  `proc_script.h` accessors.

Only `GameController`, `E_OpeningLogo` and the fade and movie procs have executed. Code that reads an operand as
another type is only found at runtime.

### 6.3 Payload conversion

`native_proc_payload_overlay.py` (runs after all other overlays) converts proc payload views without a list:

1. collect every callback set by a DOL script (1,880; 1,717 have readable source; macro-defined or fallback-only
   ones are not read);
2. read each callback's views and raw accesses; group scripts that share data (union-find);
3. build a console→native offset map per group (each pointer 4→8 bytes, aligned), rewrite `pad[0x30]` to
   `pad[FE10_PROC_PAYLOAD_OFFSET]` and raw offsets to `FE10_PROC_PAYLOAD_OFFSET + δ`;
4. emit a compiled `typedef char …[cond ? 1 : -1]` check per view.

Where views disagree (pointer in one, integer in another), `native_proc_payload_evidence.py` disassembles the DOL
callbacks with capstone to decide: proven pointers or unproven scalars are widened to `__INTPTR_TYPE__`. At `gfx-28`:
179 groups, **139 converted**, 40 refused (variable offset, unreadable view, header rewritten below 0x30, mixed
hand/Wii views, pointer conflict, alignment conflict, bit-field in `OptProc`). `check_native_proc_payloads.py`
recomputes the plan and checks alignment, capacity, non-overlap and the presence of every compiled check.

Limits: accesses made outside script callbacks, procs created by other means, and the 163 callbacks without source
are not covered.

---

## 7. ABI, C++ and compiler pitfalls

### 7.1 Float arguments

- **Register classes vs positions.** On PowerPC, floats go in FPRs and other arguments in GPRs, each class in its
  own order, so declaring floats first or last made no difference. m2c often wrote floats first
  (`fn_803128AC(f32, f32, f32, void*)` for `C_MTXTrans(Mtx, f32, f32, f32)`). On Win64, position matters.
  `native_float_abi_inventory.py` compares every active declaration of a **bridge-exported** float function with
  the exported signature (39 wrong declarations in 30 files); `native_float_abi_overlay.py` reorders declarations
  and calls per file (and in fallbacks). After it, 0 wrong declarations. **Game-to-game calls are not inventoried**;
  more cases are likely (e.g. at least 6 conflicting prototypes of `fn_80251838`, music playback).
- **`GXInitTexObjLOD`**: callers declare different argument orders; `native_gx_overlay.py` adds a local inline
  adapter in 12 files. The precompiled fallback `fn_80141334` still calls it in the wrong order.
- **Unprototyped calls** promote `f32` to `double` (`GXSetViewport`/`GXSetViewportJitter` in `fn_8023550C`).
- **`f32` vs `f64`**: PowerPC holds a float already widened in an FPR, so MSL functions were declared with `f32`
  here and `f64` there. On x86-64 that silently passes a wrong value. `native_math_overlay.py` fixes 20
  declarations; any new float call to a library function must be checked the same way.
- **Return width**: a function defined returning `u8` (only `al` set) but declared `s32` by callers returns garbage
  in the upper bits (`fn_801D09F0`, fixed by `return_width_edits`). Check every `u8`/`s8` getter declared wider.
- **Structures by value**: PowerPC passes `GXColor` by address; some sources declare a pointer, others pass by
  value. Each export taking a struct by value must be checked per caller.

### 7.2 `compat.h` under clang

`lib/ogws/include/decomp/compat.h` (and its `wiiplay` copy) detect clang, not `TARGET_PC`, and then define
`__attribute__(...)`, `__declspec(...)`, `ASM(...)`, `register` and `DECL_ADDRESS(...)` as empty, neutralize forty
PowerPC intrinsics, empty `va_start` and make `va_arg` the literal `0L`. Only the 87 library units and
`nw4r_sound_objects.cpp` include it; no game unit does.

- `ALIGN(32)` had no effect: `__AXOutBuffer` was 16-byte aligned and the AI read 4 stereo samples before it. Fixed
  in `AXOut.c` with `__attribute((aligned(32)))`.
- `native_compat_overlay.py` fixes seven functions with wrong native code (`__abs` → `__builtin_abs`, native
  varargs, C forms of `VEC3Sub`/`VEC3Dot`/`VEC3Scale`, `ut::Abs<f32>`), each proven by disassembly. Only `VEC3Sub`
  is reached today (Doppler only, disabled).
- A global `TARGET_PC` fix of `compat.h` is **not decided**: it would change layouts in any `ogws`/`wiiplay` unit
  compiled later (GX, TPL, NAND, HBM). `__declspec` must stay masked (clang rejects `section ".init"`). Functions to
  watch if ever called: `VEC3Add`, `VEC3LenSq`, `VEC3Lerp`, `FAbs`, `FInv`, `FSelect`, `OSFastCast`, `std::fabs`.

### 7.3 One program, many per-function sources: ODR and statics

- **COMDAT collisions.** Two sources that each define a `struct Slot` with an inline `Slot::init` emit COMDAT
  sections of the same name; LLD keeps one for every caller. In `fn_8012E264` the kept copy (16-byte `Slot` from
  `fn_80185D0C.cpp`) overwrote the loop counter and the unit constructor looped forever. Fixed by
  `native_unit_slot_overlay.py`. `native_odr_inventory.py` compares COMDAT sections across objects; two collisions
  were left open in the journal (`Col::operator=`, `Slot::operator=`). `native_odr_overlay.py` (puts file-local C++
  types in anonymous namespaces, decided from the clang AST) exists in the tree but, at the time of writing, is not
  called by `native_port_overlay.py`.
- **`static` in shared headers.** Headers such as `sndmgr.h`, `rI_801DD7D4/fn_fe.h` and
  `rB_8002E1C4/statefn_bss.h` declare `static` objects, so each split source gets its own copy (an uninitialized
  sound command queue was the symptom). Shared storage is made `extern` and defined once (`FE10_AUDIO_STORAGE`),
  or the static is replaced by the DOL label other files already name.
- **Duplicate C definitions** are resolved by `native_link_ownership.py` (section 2.4).

### 7.4 CodeWarrior name mangling

- The game calls nw4r through CodeWarrior names (`__ct__Q34nw4r3snd…`). `native_cw_names.py` demangles them;
  `native_nw4r_aliases.py` pairs them with clang's Itanium names (via `llvm-cxxfilt`), preferring C1/D1, then
  C2/D2, never D0, and adds reverse aliases for OS functions (703 direct + 12 reverse aliases at one link).
- Audio and OS aliases are written as `/alternatename:fn_802BDC48=AXInit` directives in `audio-aliases.obj`,
  generated from the `renames` of `units.json`; lld uses them only when nothing defines the game name.
- `fn_*` functions declared in C++ files get mangled names (`_Z11fn_80295A18d`); native replacements must also
  provide those aliases.

---

## 8. Bit-fields

### 8.1 Allocation rules (measured)

- **CodeWarrior GC/3.0a5.2**: first field at the most significant bit of its unit (the declared type); a field never
  crosses a unit; the unit is shared with following members while space remains; 64-bit bit-fields are rejected.
  Confirmed by the compiler and by the PowerPC System V ABI supplement.
- **clang x86_64-w64-windows-gnu**: first field at the least significant bit; **Microsoft layout is the default**
  (same result with `-mms-bitfields`, different with `-mno-ms-bitfields`): a type change starts a new unit and an
  ordinary member never shares a bit-field unit (`u8 a:4; u32 b:4` is 8 bytes instead of 4).
- Consequence: at equal declaration each field sits at the mirror position. Views agree with each other; the danger
  is numeric access to the same bytes (masks, shifts, words written to saves), external bytes, and MS layout.
  "Reversed declaration" alone restores the console's **numeric value** of each unit; adding a byte swap per unit
  restores the console's **bytes**.

### 8.2 Inventory (6 Dec)

211 game/SDK structures with bit-fields (179 in `src/game`, 26 in fallbacks, 6 in SDK MEM), 711 access sites in
310 functions, all unsigned, no structure mixing field types. Only **two** structures are affected by MS layout: the
two `WStr` (`u32 heap:1, len7:7; u8 inl[3]; …`), 24 bytes instead of 16 with `inl` moved from byte 1 to 4. Mixed
field/numeric access is proven on 7 memory objects (options block of `fn_80060728`, item flag byte 5, unit
half-words, `MapUnit` flags, short-string flag, model nodes, global state `lbl_804CB700`). No bit-field structure is
read directly from DOL data; 11 structures of unknown origin (`ModelHdr`, `B8`, `FB`, `SB`, `BF`) remain to check.
Tools: `check_native_bitfields.py`, `bitfield_inventory.py` (about 1 min).

### 8.3 Decision (6 December 2026): mixed choice

1. **Overlay B, tooled**: under `TARGET_PC`, reverse the bit-field order of every storage unit in all compiled code,
   fallbacks included, with a leading pad for partial units, without any list of structures.
2. **Local conversion** for data read directly from disk.
3. **`__attribute__((gcc_struct))`** on the two `WStr`.

Implementation status (from the tree at the time of writing, beyond the journal): `native_bitfield_overlay.py`
(overlay B) and `native_bitfield_exceptions_overlay.py` (`WStr` with `gcc_struct`, short-string flag redeclared
byte by byte, `word >> 31` rewritten as `*(u8*)&word >> 7`) exist, with `check_native_bitfield_cases.py`, but both
calls are **commented out** in `native_port_overlay.py` pending verification. Until they are plugged in, bit-field
words written by the save code carry clang's bit positions.

---

## 9. Subsystems

### 9.1 Startup and OS services

`main` runs `OSGetCurrentThread`, `SCCheckStatus`, `LCEnable`, `DisplayInit`, input setup, sound init, then the
per-frame loop. Native services (`windows_boot.c`, `windows_os.c`, `windows_aurora.c`):

- `OSGetTime`/`OSGetTick` from `QueryPerformanceCounter` scaled to 60.75 MHz; `OSReport`/`OSPanic` on stderr;
  OS alarms in `windows_audio.c`, fired at service points;
- SC: `SCInit`, `SCCheckStatus`, `SCGetLanguage` returns 1 (English, no system config on the host),
  `SCGetSoundMode` returns stereo. This is not SC support;
- no-ops with no PC equivalent: `VIEnableDimming`, `VISetTimeToDimming`, `OSSetPowerCallback`,
  `OSSetResetCallback`, `SISetSamplingRate`, `KPADiUpdateSensorHeight` (pointer not verified);
- `OSAllocFromHeap`/`OSFreeToHeap` abort (FE10 creates no OS heap);
- boot profile: NTSC interlaced, FE10 mode 608×448. DEMO's four fallback modes for a null mode are not linked.

### 9.2 Threads and scheduler (`windows_threads.c`)

The Wii runs one thread at a time, the highest priority, without time slicing among equals. Each `OSThread` gets a
Windows thread, but only the holder of a **baton** runs game code; switches happen where the Wii switches (calls
that block or ready a thread). Provided: create/resume/suspend/cancel/exit/join/yield, sleep, idle function
(priority 31), recursive mutexes with priority inheritance, message queues, semaphores, thread queues. Rules follow
the SDK and Recharged (`src/platform/thread_queues.cpp`, CC0), without Recharged's parallel execution model. Game
`OSThread`/`OSMutex`/… structures are only keys; Wii stacks are ignored (4 MiB host stack each).

- **Host waits**: a bridge call that waits on the clock must release the baton (`fe10_os_host_wait_begin/_end`).
  `VIWaitForRetrace` (`fn_80330018`) does so, then runs expired alarms with the baton.
- **Cooperative only**: a thread readied by a host thread only runs at the next scheduler call. The idle function
  `fn_800227BC` loops without system calls, so `idle_edits` inserts `fe10_os_idle_yield()` after each pass.
- **Interrupts**: per-thread enable state; delivered on the baton holder at safe points
  (`fe10_os_safe_point`, idle loop and after retrace waits); the scheduler is frozen during a handler.
- **Bug fixed**: a thread that picked itself in `fe10_os_host_wait_end` signalled its own gate; the stale signal
  later let two game threads run at once.
- Limits: no external preemption; `OSDisableInterrupts`/`OSDisableScheduler` not implemented; sync objects are
  created on first use by address (a freed object reused at the same address keeps its state); nothing compared to
  the Wii or Dolphin.

### 9.3 C runtime, math, matrices

- `windows_msl.c`: MSL math (atan, cos, sin, tan, acos, asin, fmod, pow, sqrt) on the host libm (not bit-identical
  to fdlibm), string functions, `sprintf`/`snprintf` on `vsnprintf`, 64-bit division (divisor 0 returns 0 like the
  console), conversions, `abs`, `memcmp` returning ±1. Addresses are taken from the DOL.
- `windows_mtx.c` (a few `PSMTX`/`PSVEC` in C), `aurora::mtx` exports, and `native-port/aurora/mtx44.c`
  (`PSMTX44Copy/Concat/Inverse/MultVec`, written from the SDK C reference semantics, rounding not compared).

### 9.4 Heaps and lists (`windows_arenas.c`)

- Expanded heap following the SDK model (16-byte block headers in game memory, address-sorted free list, alloc
  from bottom or top, merge on free, clear option). Entry points accept a host pointer or a Wii address
  (`uintptr_t`: inside MEM1/MEM2 → used as is, else decoded).
- Unit heap (`mem_unitHeap.c` API, SDK size formula read from disassembly). Frame heap comes from the compiled SDK
  MEM units (for nw4r's `SoundHeap`).
- nw4r `ut_list` (Init/Append/Remove/GetNext) with SDK layout and archive words as links.
- The game's recursive heap mutex is a Windows lock (`fe10_native_game_heap_lock`).

### 9.5 DVD, archives and resources

- DVD comes from Aurora (`DVDOpen`, `DVDFastOpen`, `DVDReadPrio`, `DVDReadAsyncPrio`, `DVDConvertPathToEntrynum`,
  `DVDGetDriveStatus`, `DVDCancel`…). The image is a host file mounted at the first VI call.
- **`FE10ArchiveFile`** (`archive_entry.h`) mirrors Aurora's x64 `DVDFileInfo`: 0x40-byte command block, user data
  at 0x40, start 0x48, length 0x4C, callback 0x50, `auroraHandle` 0x58, 0x60 bytes total (`_Static_assert`s in
  `display.c`). Any game `DVDFileInfo` of 0x3C/0x40 bytes overflows (`fn_802465E0`, THP player).
- **Transferred size**: Aurora counts file bytes, the console counts whole 32-byte units; reads past EOF looped
  forever. `fe10_dvd_transferred_size` rounds up to 32 and zero-fills (the console would deliver the following disc
  bytes).
- `DVDCheckDiskAsync` (`fn_802FB1C4`) calls back with 1 (disc readable), taken from the SDK jump table, not
  compared.
- **Archive manager statics**: the console statics start at `lbl_80425478` (list A +0, list B +0xC, pending list
  +0x18, lock +0x24); natively they are `fe10_fe_sA`, `fe10_fe_sB`, `fe10_fe_sPad`, `fe10_fe_sLock`. The generated
  `lbl_80425478`/`…490`/`…49C` are zero blocks: any code using them sees empty lists and a null lock vtable.
  `native_dvd_overlay.py` fixes `fn_8023F9F4` and `fn_802465E0`; `windows_resource.h` + `native_resource_fallbacks.py`
  replace the wrong workshop fallbacks `fn_8023CD24` (unload group), `fn_8023E264`/`fn_8023E8EC` (evict), following
  the public `wip/r18i` reconstruction with masks confirmed in the DOL. Probe green; only `fn_8023CD24` reached in
  the bench.
- Archive file names are lowercased with ASCII ranges (the MSL locale table pointer is an uninitialized DOL datum).
  LZ decompression `fn_8017F4C8` takes a `void*` destination.
- "ARC in NAND" reader (`fn_8025F3D0`…) is dead code in the retail game; no NAND/ARC service is needed for it.
- At startup the game opens about 31 files (`fonts/system.cms`, `sound/sound_data.cms`, HOME button files,
  `scripts/startup.cmb`, `fe10data.cms`, `fe10anim.cms`, `fe10effect.cms`, `window/*`, `mess/common.m`,
  `Sound/sound_us.brsar`…) without an open failure. **File contents read through this path are not compared to the
  disc**; the only indicator is the absence of faults.

### 9.6 Fonts

- **IPL ROM font** (`OSGetFontEncode/OSLoadFont/OSGetFontTexel`): the console reads it from IPL ROM, which is not on
  the disc, in the DOL or in the repository. Decision (5 Dec): render a free font. `windows_font.c` uses Roboto
  Medium (Apache 2.0, `native-port/fonts/`) and stb_truetype (`native-port/third_party/`), produces I4 texels in
  the original cell format, encoding ANSI (Windows-1252). Looks different from the console; Shift-JIS two-byte
  codes not supported.
- **Game fonts** (`Fonts/*.cms`) are big-endian tables read in place; `fe10_font_to_native` converts the header and
  16-byte glyph records once per buffer (unread header fields not verified).

### 9.7 Graphics (GX through Aurora)

- **Frames**: Aurora draws only between `aurora_begin_frame` and `aurora_end_frame`. `native_gx_overlay.py` calls
  `fe10_aurora_frame_begin` at the start of `fn_8023550C` and `fe10_aurora_frame_end` in `fn_802355D4` after
  `GXDrawDone`. A failed frame open panics (should skip instead).
- **VI** (in the bridge): `VIFlush` publishes the requested buffer, made current at the next retrace; retrace
  clock on SDL's monotonic clock at 59.94 Hz (NTSC) / 50 Hz (PAL); `VISetPostRetraceCallback` (`fn_8032F774`)
  delivers one call per elapsed retrace in order. `VISetBlack` only stores the state; `VIGetNextField` parity is
  unverified. `GXSetDispCopyYScale` returns 0 in Aurora, so the bridge computes copy lines from EFB height.
- **Write-gather pipe** (`*(volatile T*)0xCC008000`): equivalent to Aurora's `GXParam1u8/u16/u32/f32`, which append
  to its FIFO in console order. `windows_gx_pipe.h` provides pipe objects whose assignment calls `GXParam1*`;
  `pipe_edits` covers the 37 compiled files; `native_gx_fallbacks.py` rewrote 7 fallbacks. The game never calls
  `GXEnd` (empty inline in the SDK) while Aurora needs it: `pipe.c` closes the open primitive at the next
  `GXBegin`, at copy and before frame end. Aurora's "vertex data not evenly divisible: 39 bytes" warning comes from
  BP register writes landing in the still-open primitive and is harmless; two other per-frame `GXEnd` warnings
  during the movie (111 bytes, and a negative size) are **not explained**.
- **Texture objects**: Aurora's `GXTexObj` is 0x40 bytes and `GXTlutObj` 0x28, versus 0x20 and 0x0C in the game,
  which embeds them in its own structures and compares 8 words in its state cache. Decision (b): the game keeps
  0x20-byte SDK objects with console register values; `texture.c` stores a 24-bit token in `image3`, maps it to a
  host pointer, and keeps one Aurora object per distinct texture (key: token, size, format, palette, mipmap flag).
  Probe: 26/26 checks, and all 874 disc TPLs reach a fake Aurora with the right arguments. Never freed; cost not
  measured.
- **TPL** (`windows_tpl.c`): `TPLBind`/`TPLGet`/`TPLGetGXTexObjFromPalette` build native descriptors once per
  buffer; texels and palettes stay big-endian (Aurora swaps them). `fn_80006938` (an inline relink of TPL palettes
  with `(u32)` arithmetic) now calls `TPLBind`.
- **Screen effects and opening logo**: payload views adapted (`windows_gx_opening_logo.h`, then the general payload
  overlay). The logo's draw function `fn_80175444` has never been reached; no logo frame was captured.
- **Observation**: `capture.c` writes EFB PNGs just before `GXCopyDisp` (asynchronous readback; frames lost if the
  process stops). `FE10_CAPTURE_SELFTEST=1` draws four exact colour squares: capture path verified.
- **Opening movie displayed** (`check-20261206-x64-gfx-28`): 5,940 frames in 100 s, no fault; recognizable images
  from frame 100, but black comes out red (~0xB4,0,0): luma right, chroma wrong. Hypotheses not separated: a chroma
  plane not re-uploaded each frame (upload volume matches one 640×448 plane and a single 320×224 plane), TEV
  colour/map selection by the game's GX wrapper, or `GXSetTevColorS10` registers. A breakpoint on `fn_80235FF4` was
  not hit, so the drawing path itself is unconfirmed.
- **Open GX items**: `GXSetTevColor`/`GXSetTevKColor` called with a pointer in some files (`GXSetTevKColor` has a
  guard in `pipe.c` that ignores out-of-range ids, so those colours stay wrong); `GXCopyTex` declared `(int, u8)`;
  display lists passed as `u32` (`fn_80018888`); vertex array endianness for `GXSetArray`/`GXSetVtx*v`;
  `GXSetCurrentGXThread` absent from Aurora. Aurora at this commit also lacks `GXGetTlutObjData/NumEntries`,
  `GXInitFogAdjTable` and `GXPeekZ`; `GXSetZTexture` and `GXSetCopyFilter` are empty bodies worth checking.

### 9.8 THP movies

- Decoders: Aurora's `THPVideoDecode`/`THPAudioDecode`/`THPInit`, built into the bridge with the console's "quarter
  IDCT" (`kBuggyQuarterIdct = true`, patched at configure time). Probe `check_native_thp.py`: `c07.thp` (153
  frames) and `gop.thp` (opening, 6,596 frames) decode without failure; audio **bit-identical** to a transcription of
  the SDK's `THPAudioDecode`; video within 1 level of an exact JPEG decode (≥ 50 dB with the console IDCT). Pixel
  identity with the console is not established.
- Player: the original player is ported by `native_thp_overlay.py` + `windows_thp_player.h` (one `THPPlayer` of
  720 bytes with the native `FE10ArchiveFile`, big-endian header converted, file statics mapped to DOL labels,
  mode 1 mixing through `fe10_ai_dma_start_buffer`, volume table computed). Open/Prepare are fallbacks patched by
  `native_fallbacks.py`. `check_native_thp_player.py` plays both films entirely: every displayed frame equals its
  decode, sound matches the reference exactly. The probe drives the player itself; in the game the movie is
  displayed (9.7) but its sound has not been checked.
- Captions: `native_movie_caption_overlay.py` reads `/Movie/caption_data.bin` as relocated big-endian words. Its
  reader functions (`fn_800D0EE0`…) have no source and are unresolved.

### 9.9 Audio

**Stack in the DOL**: AI, AX (Dec 2006), DSP, AXFX, NW4R SND (Jul 2007). The game calls 79 audio functions, nearly
all in `nw4r::snd`, plus `AIInit`/`AXInit` and the THP player's AI calls. Aurora provides no audio.

- **AI native** (`windows_audio.c`): `ai.c` is pure register access, so AI is native, DMA paced on QPC (one
  384-byte block = 3 ms; 96 samples at 32 kHz).
- **AX, AXFX, DSP, WENC compiled from `ogws`** (`native_audio_sdk_overlay.py`): host-width `intptr_t`/`size_t`,
  `userContext` as `uintptr_t`, DSP register accessors routed to the fake DSP, hardware address definitions made
  `extern`, `ROUND_UP_PTR` through `uintptr_t`.
- **Fake DSP** (`windows_audio.c`): implements the AX task mail protocol (loader mail `0x8071FEED`, INIT, per-frame
  `BABE0080` + list address, SYNC/YIELD, CONTINUE), read from Recharged (CC0), nothing taken from Dolphin. Frames run
  on the baton holder at safe points.
- **Mixer**: Recharged's native AX mixer (CC0, commit `08290fd34e98`) in `native-port/ax_mixer/`, files identical
  to the original except a `TARGET_PC` block in `dsp_memory.cpp` (see `PROVENANCE.md`), built by
  `native_ax_mixer.py`. It reproduces the microcode's work in C++. FE10 uses the same microcode (same SHA-256), the
  same command set and the same voice block layout. Rejected by the mixer: non-ADPCM formats, ITD, biquad, DPL2,
  non-zero ADPCM gain; refused frames are silenced (`FE10_AUDIO_STRICT` aborts instead).
- **Addresses for the mixer**: `OSCachedToPhysical` under `TARGET_PC` (section 4.2); AX's `ADDRHI/ADDRLO`,
  `LIST_WRITE_32` and mails go through it; host buffers are registered as DSP zones by the module that initializes
  them (`fe10_dsp_register_static`, no central list): 10 AX buffers, the compressor table, and nw4r's
  `AxManager::sZeroBuffer`. Memory ownership: under `TARGET_PC`, the owner is whichever game thread holds the baton
  (Recharged required the thread that attached MEM1, which would have refused ~784 early frames).
- **Output** (`windows_audio_out.c`): each finished AI block goes to an SDL3 stream (`SDL3.dll` loaded at runtime,
  same DLL as Aurora's) and optionally to a WAV. The AI buffer holds right then left; the module swaps to L/R. AI is
  the master clock; no drift compensation.
- **nw4r snd compiled** with host-sized objects: `nw4r_sound_objects.cpp` owns the sound manager's objects (heap,
  3D manager/listener, `DvdSoundArchive`, effects, `Fe10SoundArchivePlayer` subclass reusing the game vtable
  `lbl_80391840`); `native_nw4r_overlay.py` makes headers compile on x64 and marks sound file fields as
  `ut::BigEndian<T>` (files are read in place). Two local pointers that bypassed that (wave channel table,
  ADPCM block history in `ReadAdpcBlockData`) caused faults/wrong history and are fixed.
  `native_audio_lifecycle_overlay.py` routes the game's raw accesses to those objects through accessors.
- **`SoundArchivePlayer` is an APPROXIMATION**: its FE10 range has no matching unit; the `ogws` source
  (`native_nw4r_sap_approximation.py`) matches 30 of the 32 FE10 functions byte for byte; `detail_GetFileAddress`
  and `detail_SetupSoundImpl` (r15/r16 swap in the SEQ case) did not match after thousands of permutations.
- **Sound thread**: the fallback `equiv/fn_8024CCF8.cpp` used its own copies of the queue and lock; replaced by
  `fe10_sound_thread` (`sound_thread_edits`) working on the shared storage and typed accessors.
- **Verified by probes**: `check_native_audio.py` mixes a known ADPCM voice within 1 LSB of an independent reference;
  `check_native_nw4r_sound.py` plays five cases from the disc archive through real nw4r → AX → fake DSP → mixer →
  AI → WAV (`SE1_SYS_SAVE_OK1`, 22,050 Hz and 44,100 Hz resampled sounds, a `.brstm` voice stream from the start and
  from block 3): **0 LSB** against a model of the mixer's arithmetic, and within the filter's own error against an
  ideal interpolator. All disc sound data (1,186 streams, 183 RWSD, 114 RBNK) is DSP ADPCM with zero gain.
- **Not verified**: the 4-tap resampler is approximated (console coefficients are in ROM, not in game files), so
  output is not bit-identical to the console; stereo/looping streams, RBNK, sequences, AXFX effects, remote speaker
  untested; mixer CPU cost not measured; no comparison with Dolphin or hardware. **In the bench, no game voice has
  ever been active**: at startup the game only loads `SND_GROUP_STATIC`, and sound requests come from scenes.
- **Known blockers for the first game sound** (read in code): sound player vtables (`lbl_80391180`…`lbl_80391888`)
  unresolved; player objects allocated at Wii sizes (0x60/0xE0) with a `u32` handle where nw4r writes an 8-byte
  `SoundHandle`; inconsistent `fn_80251838` prototypes; `rand` and `SeqSound::SetChannelPriority` unresolved. A
  `native_audio_players_overlay.py` was proposed, not started.

### 9.10 Saves and NAND

**Decision (6 December 2026): console byte-compatible saves.** Port save files have the console's bytes, and the port
reads existing console or Dolphin saves; everything written is in console order and endianness. `NANDCheck` always
answers "enough space".

- **Files** (in `/title/00010000/52464545/data`): `FE10_US.dat`, 0x124000 bytes: system block 0x4000 (`FE10ASYS`,
  CRC at 0x18, zlib crc32 with the field zeroed), slots of 0x18000 at `0x4000 + k·0x18000` for k = 0–5 (`FE10ADAT`,
  use counter at 0x1C, slot number at 0x30), second region at 0x94000 for k = 6–11; `banner.bin` 0xF0A0 bytes.
- **NAND service** (`windows_nand.c`): the 16 functions the game calls, faithful to the SDK API and IOS file system
  rules (path limits, `/shared2` private, safe open via `/tmp/sys/<n>/` then rename, `NAND_RESULT_*` codes; async
  calls complete before returning). `Fe10NandFileInfo` (0x8C) fits the game's `u32 info[0x24]`. Probe 51/51.
- **Save overlay** (`native_save_overlay.py`): save names stored as 32-bit window offsets so the root block keeps the
  console layout (asserts: names 0x3C, hashes 0xC3C, flags 0x183C, log 0x18F8, language 0x1BC8); vtable slots of
  embedded objects become 32-bit holes; magic/date/CRC/counter in big-endian; native `MemStream` layout (data 0,
  cursor 8, size 0x10); `fn_80246E68` and `fn_8024A410` (fallback-only) replaced by native equivalents.
  `console_format_edits` (from a call-graph inventory of 47 stream users reached from the save roots) brings every
  raw copy back to console form: game state, units, items, name tables, end-of-slot counters.
- **Verified**: `check_native_save_dolphin.py` uses the game's real `MemStream` primitives on a real Dolphin save
  (kept under `.local/saves/`, never in the repo): system block reread and rewritten identically, slots 0–3 accepted,
  option words and name tables round-trip byte for byte; without `console_format_edits` it faults.
- **Not verified**: creation, reload or Dolphin-save loading inside the game (not reached); unit/convoy/trap
  sections (corrected from code, not run); content of the 0x1000-byte block `a70` (copied raw); bit positions of
  bit-field words (depends on overlay B, section 8).

### 9.11 CARD

`CARDInit` passes the disc id to Aurora CARD (GameCube memory cards; unrelated to Wii saves). The game also uses
CARD for the Path of Radiance import and the card serial in its random seed. `windows_card.c` answers
`CARD_RESULT_NOCARD` for the ten other functions, like a console with no card in slot A. The import is therefore
untested.

### 9.12 Input

- Path: `fn_8007A868`, once per frame per channel: `WPADProbe` → `KPADRead` (up to 16 samples) → `PADRead` (GameCube
  pad only if no Wiimote). `KPADStatus` is 0x84 bytes in both the game and Aurora, so `KPADRead` maps directly;
  Aurora's `PADStatus` is 16 bytes under `TARGET_PC` versus 12, so `input.c` copies field by field.
- **Scripted input** (`input.c`, `FE10_INPUT_SCRIPT=<file>` or `inline:<script>`): OR-ed onto Aurora's state;
  commands `at <t> <pad> <buttons> [<dur>]`, `every <period> <pad> <buttons> [<dur>] [from <t>] [until <t>]`,
  `device wpad<n> core|nunchuk|classic`; times in frames or seconds; pads `wpad0-3`, `cl0-3`, `pad0-3`; example
  `every 1s wpad0 A 0.15s from 4s`. Observed in the bench at 60 frames per second.
- **Real controllers and keyboard** come from Aurora's provider (SDL gamepad → Wiimote/Classic, keyboard on port 0;
  no keyboard key gives B, use the right mouse button). Events are only read with `FE10_WINDOW=1`. Not tried with a
  real controller.
- `native_pad_overlay.py` also makes `fn_8007A868.cpp` share the pad objects of `lbl_803D7918` instead of declaring
  its own.

### 9.13 HOME menu (HBM)

The game calls 8 HBM functions. `windows_hbm.c` is a native stand-in under the DOL names: the menu closes at its
first frame and returns the HOME button, which resumes the game. The original HBM (`homebuttonMiniLib`, `lyt_hbm`,
`ut_hbm`, `math_hbm`: 31 units) is meant to replace it once compiled for the host; Recharged needed 21 patches and
18 CMake modules for its HBM. HBM uses AX directly and WPAD/WENC for the remote speaker; Aurora's
`WPADControlSpeaker`/`WPADCanSendStreamData`/`WPADSendStreamData` are exported for nw4r's `RemoteSpeaker`.

---

## 10. Known pitfalls

- **A zero-filled fixture is silent.** Unresolved data (vtables, scripts, string tables) becomes 4 KiB of zeros in
  the bench: expect null calls or procs that end immediately, not a fixture message (`GameController` was exactly
  that).
- **Precompiled fallbacks ignore overlays.** A fix to the tree does not reach a function provided by the batch;
  regenerate or derive the batch, and update the `run_native_*.ps1` default.
- **Console labels vs native statics.** A label generated as zero storage (e.g. `lbl_80425478`) is not the native
  object (`fe10_fe_s*`); code that reaches globals through console labels and offsets reads zeros.
- **Big-endian data read through a host-typed local.** Converting struct fields to `BigEndian<T>` does not cover a
  local `const u32*` into the same file (nw4r wave table, ADPC block history, `.bin` tables, save headers).
- **Float argument order, `f32`/`f64`, `u8` returns and unprototyped calls** compile without a warning and give
  wrong values (section 7.1).
- **ODR**: same-named types with inline methods in two C++ sources silently share one COMDAT; `static` in a shared
  header gives one copy per source.
- **`compat.h`** silently drops `__attribute__`, `va_arg` and intrinsics in `ogws`/`wiiplay` units under clang.
- **Proc payloads at Wii offsets** overwrite the native proc header (0x30 vs 0x58).
- **8-byte vptr** shifts every raw field access by 4 in classes with virtual methods.
- **`ALIGN(32)` and AI addresses**: AI takes addresses in 32-byte units; a 16-byte aligned buffer plays the wrong
  samples.
- **Aurora DVD counts bytes, the console counts 32-byte units** (EOF reads).
- **`DVDFileInfo` is 0x60 bytes natively**; game-local 0x3C/0x40 copies overflow.
- **The DOL's `.ctors` are not run**; a global whose constructor sets a vtable stays zero until its entry is
  converted.
- **Bench locks**: a leftover `check_native_main_after_display.exe` keeps `fe10_aurora.dll` open and blocks the
  bridge rebuild; `run_native_bench.ps1` stops at 120 s without writing `result.json`.
- **Revision mismatch**: code and DOL are revision 1, the bench disc is revision 0.
- **lldb timing** is not the game's timing; do not draw cadence conclusions from it.
- **PNG size** of captures is constant (uncompressed); it says nothing about content.
- **Probe ≠ game**: several probes use their own initialization (e.g. a plain `SoundArchivePlayer`, buffers in
  MEM2, the probe driving the THP player); passing them does not prove the game takes the same path.

---

## 11. Open questions and next steps (as of 7 December 2026)

- Movie colours (chroma), the unexplained `GXEnd` warnings, the logos, and what follows the movie.
- Plugging in and verifying the bit-field overlays; deciding the remaining disk-data conversions (`ModelHdr`, `B8`,
  `FB`; nw4r `lyt` once compiled).
- Extending the float-ABI inventory to game-to-game calls; resolving the remaining COMDAT collisions and wiring the
  ODR overlay.
- Exporting `GXSetTevColor`, `GXSetArray`/`GXSetVtx*v` and display lists once their callers are fixed.
- Sound player objects and vtables before the first scene sound; checking the movie's sound in game.
- A global decision on `compat.h` under `TARGET_PC`.
- The remaining DOL tables (22 mixed tables, 414 vtable-like tables) and unexamined `.ctors` entries.
- In-game save creation and reload, then loading a console/Dolphin save, which is part of the phase 1 exit criterion.
