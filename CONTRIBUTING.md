# Contributing

Thanks for helping. The goal is a complete, playable native port of Fire Emblem: Radiant Dawn. Start with
[docs/STATUS.md](docs/STATUS.md) for the current state and open tasks, and [docs/BUILD.md](docs/BUILD.md) to
get the bench running.

## Ground rules

- **No game files.** Never commit disc images, `main.dol`, REL modules, extracted assets, saves, screenshots
  of copyrighted content or dumps of game data. Game files live under `.local/`, which is git-ignored.
- **Licensing.** Contributions are released under CC0 1.0 ([LICENSE](LICENSE)). Do not copy code under
  GPL/AGPL or other copyleft licenses into the port (for example WiiCompiled or Nebula): it would force that
  license on the whole project. Check the license of any code you reuse and record its origin, as
  `native-port/ax_mixer/PROVENANCE.md` does.
- **No personal data** in files: no home directory paths, no real names. Use paths relative to the repository.

## Where changes go

| Change | Where |
| --- | --- |
| A function newly matched in the decompilation | Prefer an upstream PR to [Cenzo239/radiant-dawn-decomp](https://github.com/Cenzo239/radiant-dawn-decomp) so the shared base stays unified; functions staged here before upstream merges go in `public-base/overlay/`, one file per function, named by its revision 1 address (see [docs/public-base.md](docs/public-base.md)) |
| A PC adaptation of game code (types, pointer width, bit-fields, ABI) | an overlay script under `tools/native/overlays/`, never an edit of the decompilation |
| A platform service (OS, threads, DVD, NAND, audio, video...) | `native-port/` |
| A C stand-in for a function still only in assembly | the fallback generators under `tools/native/fallbacks/` |
| A test of a subsystem | a probe `check_native_*` under `tools/native/checks/` |

The decompilation must keep rebuilding a `main.dol` identical to the original. PC behaviour is added on top,
so the reference can always be checked.

## Behaviour and compatibility

- Preserve the game's original behaviour before improving anything (frame rate, resolution, fixes). Timing
  dependencies must be identified before they are changed.
- Saves stay byte-compatible with the console: anything written to a save keeps the console's byte order and
  layout, and existing Wii or Dolphin saves must still load.
- Keep a clear separation between the engine, the platform services and the game data. Phase 2 reuses the
  engine for an editor.

## Reporting results

Say exactly what you verified: **compiles**, **links**, **runs** (how far, on which bench or probe),
**matches the original** (compared with a Wii or Dolphin run), or **playable**. These are different claims.
When you find something about FE10's formats or systems, write it down in
[docs/porting-notes.md](docs/porting-notes.md) with its evidence and limits.

Run `python tools/check_repo_hygiene.py`, the probes that cover the code you touched (`tools/native/checks/`)
and the bench before submitting a change to the native build. Seven standalone probes (`threads`, `font`,
`exp_heap`, `unit_heap`, `lists`, `msl`, `nand`) require no game files and run automatically in CI.

## Style

- Code, comments, commit messages and documentation in English.
- Match the surrounding code: naming, comment density, idioms. Comments state constraints the code cannot
  show, not what the next line does.
- Use explicit types where possible.
- Prefer designs where new content is added locally (registration, typed resolution, data-driven
  definitions) rather than by growing central switches or global identifier lists.
- Commit messages: a short imperative summary line, then what changed and what was verified.
