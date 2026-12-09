---
name: native-crash-fix
description: Debug and fix native PC port runtime crashes in FE10-Recompiled with a strict 1-2 crash budget per session and a map of known 32-bit BE to 64-bit LE porting fixes. Use when fixing a game crash, advancing past a screen or cutscene, or diagnosing native build/runtime failures.
---

# Native Crash Fix Workflow (FE10-Recompiled)

## Hard Budget Rules

- **Max 1–2 distinct crashes per session.** Advancing past a cutscene or menu typically uncovers a chain of unrelated bugs. Fixing 5+ in one chat causes quadratic token growth.
- **Stop as soon as 1–2 crashes are fixed and verified.** Even if a new crash appears immediately downstream, stop and hand off cleanly.
- **Keep tool output tiny.** Filter compiler errors, link errors, and crash stacks to the failing lines only. Read specific line ranges, not entire decompiled files or overlay scripts.

## Step-by-Step Workflow

1. **Capture only the minimal crash signal**
   - Faulting address/exception, symbol name (`fn_80XXXXXX` / `lbl_80XXXXXX`), and top 5–10 stack frames.
2. **Locate the symbol with targeted search**
   - Search for the symbol name first (`rg` / `Grep`) in `public-base/`, `native-port/`, and `tools/native/`.
   - Read only the offending function and its direct callees.
3. **Classify the crash using the FE10 pattern map below**
   - Pick the right layer (DOL data, overlay, fallback patch, or native runtime/Aurora bridge) before editing.
4. **Apply one minimal fix and verify**
   - Rebuild only what is needed, rerun, and confirm execution moves past the previous failure point.
5. **Stop and write the handoff summary**
   - If the target screen works, report success.
   - If a new downstream crash appears and you have already fixed 1–2 crashes (or spent >15–20 tool calls), **stop immediately** and output the Handoff Template below.

## Known FE10 Crash-Class Map

Check this map before exploring `tools/native/` broadly:

| Symptom / Crash Class | Where to Look First | Typical Fix |
|---|---|---|
| Bad pointer / out-of-bounds offset when reading game tables, scripts, or `.cms`/archive records | `public-base/fallbacks/patches/`, `tools/native/overlays/native_archive_overlay.py`, `native-port/native_window_layout.h` | Decode 32-bit big-endian offsets / views instead of native 64-bit pointers |
| Wrong struct field offset on x64 (`ModelProc`, `TitleProc`, callbacks, vtables) | `tools/native/overlays/native_proc_callback_types_overlay.py`, `native_remaining_engine_overlay.py`, `native_script_resource_types_overlay.py` | Fix x64 layout/offset assumptions or add typed overlay rewrite |
| False-positive DTK relocation in `.rodata` Shift-JIS string pool | `tools/native/dol/native_dol_data.py` | Whitelist/handle the `.rodata` string pool label |
| `.bss` global object too small on x64 (memory corruption near `lbl_803E...`) | `tools/native/dol/native_dol_pad.py` | Pad the `.bss` object to its x64 size |
| Missing `GX*` symbol or wrong GX state/colour | `native-port/aurora/exports.def`, `native-port/aurora/*.c`, `tools/native/fallbacks/native_gx_fallbacks.py` | Implement/export the GX function in the Aurora bridge or patch GX fallback |
| Audio / `SndCfg` / `SndPlay` / `nw4r` sound crash | `tools/native/overlays/native_audio_lifecycle_overlay.py`, `native-port/native_audio_lifecycle.h`, `native-port/nw4r_sound_objects.cpp` | Align native vtable and `SoundHandle` lifecycle helpers |
| Bitfield endianness mismatch | `tools/native/overlays/native_bitfield_overlay.py`, `native_bitfield_exceptions_overlay.py` | Handle via overlay or local disc-read conversion (see `docs/porting-notes.md`) |

## Handoff Template (Required When Stopping Mid-Chain)

```markdown
### Session Handoff
- **Fixed (N/2):**
  1. `<symbol / symptom>` — `<1-line root cause>` (`<file(s)>`)
- **Verified:** `<how far execution now reaches>`
- **Next crash (for a fresh session):**
  - Location: `<symbol / address>`
  - Stack top: `<top 3–5 frames>`
  - First lead: `<1-line hypothesis + suggested file>`
```
