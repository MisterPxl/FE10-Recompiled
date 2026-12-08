## Summary

<!-- Describe what this change does and why. -->

## Area

- [ ] Decompilation (`public-base/overlay/` or rev0 patch)
- [ ] Native port overlay (`tools/native/overlays/` or `tools/native/fallbacks/`)
- [ ] Platform service (`native-port/`)
- [ ] Build / tooling (`tools/`)
- [ ] Documentation (`docs/`)

## Verification

Check only what you actually ran (see [CONTRIBUTING.md](../CONTRIBUTING.md#reporting-results)):

- [ ] `python tools/check_repo_hygiene.py` passes
- [ ] Compiles cleanly
- [ ] Links cleanly
- [ ] Standalone / subsystem probes run (list which ones below)
- [ ] Main bench run (state how far it got and exit code)
- [ ] Reference `main.dol` still matches byte for byte (if touching `public-base/`)
- [ ] Compared against Dolphin or a Wii

<!-- Paste relevant commands, probe results or notes here. -->

## Checklist

- [ ] Contributions are released under **CC0 1.0** (`LICENSE`), and any reused third-party code has a compatible license recorded in `NOTICE.md` / `PROVENANCE.md` (no GPL/AGPL code copied into the port).
- [ ] No copyrighted game files, extracted assets, saves, screenshots of copyrighted content or personal machine paths are included.
- [ ] Any new findings about FE10's formats or subsystems are documented in `docs/porting-notes.md`.
