# Public base: how it works and current state

State from passes 12 and 13 of 4 December 2026, at commit `4a834219` of the public project, with our
additions up to `3e02ded`.

## Summary

The code base is the public decompilation
[Cenzo239/radiant-dawn-decomp](https://github.com/Cenzo239/radiant-dawn-decomp) (CC0), pinned to a
commit. **Revision 1 is the working reference** (user decision; the user supplied that disc): it is
the revision the public project targets, so we work on it without moving anything. Revision 0 is
derived on demand by retargeting. Both trees are produced by one command, with no manual edits,
and each rebuilds the `main.dol` of its revision byte for byte.

| | Revision 1, working tree | Revision 0, derived tree |
| --- | ---: | ---: |
| Rebuilt `main.dol` | byte-identical | byte-identical |
| `main.dol` SHA-1 | `d1b8deabfec5a96bf38945665ffe203867612c1c` | `1accc9a2d2dfaa00ba7aed41b53823876e328eb0` |
| Game functions with exact source | 8,929 of 9,187 | 8,929 of 9,187 |
| Game code linked from C | 66.7 % of bytes, 8,011 functions | 66.7 % of bytes, 8,011 functions |
| Functions linked as `asm` in game units | 890 | 890 |
| Game units linked | 2,194 | 2,194 |
| Library objects linked | 386 | 383 |
| Matched code according to objdiff | 73.21 % | 72.08 % |

- **Left to decompile: 258 game functions**, the same in both revisions after retargeting.
- Link figures come from the final `units.json` manifest. Of the 890 `asm` functions, 691 have an
  exact source and 199 remain to be decompiled, in both revisions.
- Both builds produce PowerPC objects.

## How the trees are built

```text
public project at the pinned commit (local clone)
   + public-base/overlay/ : our files that it does not have
   -> .local/retarget/rd-rev1/ : working tree
   -> retargeting (public-base/revision.json) + public-base/rev0/patches/
        -> .local/retarget/rd-rev0/ : revision 0 tree
```

Neither tree is edited by hand: `stage` recreates them. Everything that comes from us is in
`public-base/`, in the repository, at revision 1 addresses like the public project:

| File | Role | Used for |
| --- | --- | --- |
| `upstream.json` | public project repository and pinned commit | both |
| `overlay/` | our files added to the tree, one per function | both |
| `overrides.json` | exceptions, each with its reason (`keep_previous_selection`, `exclude_libraries_in_revision_0`) | depends on the key |
| `revision.json` | how addresses map from revision 1 to revision 0: ten code segments, one offset per data section, section alignments, `main.dol` hash | revision 0 |
| `rev0/patches/*.patch` | sources whose code differs between the revisions | revision 0 |
| `fallbacks/` | native x64 fallback manifest (`selection.json`), unified patches for upstream `equiv/`/`wip/` (`patches/`), and CC0 stand-ins (`sources/`) covering revision 1 gaps | native x64 build (revision 1) |

- A patch that no longer applies, or an `overlay/` file that now exists in the public project,
  stops `stage` and names it.
- `stage` only compares file names. If the public project publishes the same function under another
  name or extension, `survey` stops the chain: it names our file that has a function also exact in
  a public file.
- `stage` only reads the pinned commit, whatever the state of the clone.

## What comes from us

- **31 functions in `public-base/overlay/`**, one file per function, all exact in both revisions.
  The final builds link 15 from C and 16 as `asm`, with the same per-function result in both
  revisions. They were matched in our former decompdecomp workshop (revision 0) or by hand, then
  extracted with `public_base_export.py`. The first 28 are proposed upstream in
  [Cenzo239/radiant-dawn-decomp#4](https://github.com/Cenzo239/radiant-dawn-decomp/pull/4). One
  earlier function, `fn_800DC824`, was removed on 30 November because the public project matched it
  in its own batch m39.
- **Two revision patches**, for revision 0 only:
  - `fn_80006A0C`: revision 1 clamps an out-of-range index to 0. The function is inlined into three
    others, so one line fixes four functions.
  - `fn_80198C80` (6,916 bytes in revision 0): revision 1 adds a second tile choice depending on
    `x2`, i.e. 26 instructions. The rest of the public source fits as-is.
- **Two overrides**: one unit kept on its published line in both revisions (the public project makes
  the same edit), and MetroTRK's `targimpl.c` excluded from the revision 0 link.

The retargeting itself adds 15 functions to revision 0: three addresses written as bytes in a file
are translated.

A cross-check of revision 1 sources against the revision 0 tree (at the earlier commit `f93e8045`,
not redone since) showed that **retargeting loses nothing**: the only functions exact in revision 1
and not in revision 0 were the five that really differ between the revisions, all fixed by our
patches. `fn_801D820C` (`fn_801D8164` in revision 0) is not exact in either revision; the public
source itself is not exact.

## History

Thirteen full-chain passes have produced a `main.dol` identical to that of their revision, from the
first retargeting study (8,875 exact functions, two manual edits, revision 0) to passes 12 and 13
(8,929 exact functions, no manual edits, both revisions). The count rose as retargeting became
reliable, as our overlay grew from 9 to 31 files, and with the update of the pinned commit on
30 November (public batches m39 and m40: three functions gained, one of ours replaced by the public
version, and `fn_801E8A84` lost because the stricter m40 check now compares string bytes; the source
writes four strings in UTF-8 where the game has Shift-JIS, while the code is identical). In some
passes the unit `tu_80205778` (`tu_802056D0` in revision 0) linked with a different number of `asm`
functions in each revision; in passes 12 and 13 it has 24 in both trees. The cause was not
investigated. The detailed pass-by-pass log is documented in the private archive.

## Tools

The scripts live under `tools/` (see [../tools/README.md](../tools/README.md) for their exact
location). On Windows they are run from the repository root with the decompdecomp virtual
environment's Python, `.tools\decompdecomp\.venv\Scripts\python.exe`.

| Script | Role |
| --- | --- |
| `public_retarget_run.py` | runs the chain steps in one of the trees; `--revision 1` by default |
| `public_retarget.py` | creates a tree: pinned commit, our files, then for revision 0 the retargeting and patches |
| `public_retarget_revision.py` | writes `public-base/revision.json` from the two symbol tables; reads our rebuilt project |
| `public_base_export.py` | extracts a function matched on our side into a per-function file, verified in both revisions; reads our rebuilt project and the decompdecomp database |
| `fallback_sources.py` | for each game function without an exact source, lists the non-exact C we have (public `equiv/` and `wip/`, best workshop attempt) and picks one; only writes under `.local/diagnostics/` |
| `public_base_target.py` | removes from the helpers' queue, in our decompdecomp project, the functions the base already has; writes nothing without `--apply` |
| `public_retarget_shim/` | Windows adaptations of the public tools |

`public_base_export.py` keeps only the declarations a function depends on, replaces SDK names with
the tree's names (`strcmp` is a function named by its address there), rewrites everything at
revision 1 addresses, and only writes the file if the public project's check finds it identical to
the binary in both revisions. If the declarations the function names are not enough to make it
exact (mwcc can depend on declarations the function does not name), it bisects the discarded
elements to find the missing ones. It also handles matches made in the `#pragma cplusplus on`
zones of our units, which hold imported public sources each in its own `namespace rd_… { }` block:
the function stays in its block, the blocks it uses are kept for their types with game functions
reduced to prototypes, and game symbols get C linkage (`extern "C"`).

For `public_retarget_run.py`, a source under `equiv/` does not count as exact: the public project's
chain never links those files, even when one of their functions is identical to the binary.

The former decompdecomp project (`fe10-rfee01`, revision 0) serves as a workshop for helpers; each
match is brought back into `public-base/overlay/` by `public_base_export.py`, and
`public_base_target.py --apply` keeps the workshop's queue limited to the functions the base still
lacks.

## Rebuilding and verifying both `main.dol`

```powershell
$py = ".tools\decompdecomp\.venv\Scripts\python.exe"
& $py tools/public_base/public_retarget_run.py all                 # revision 1
& $py tools/public_base/public_retarget_run.py all --revision 0    # revision 0
```

`all` chains `stage build catalog survey analyze try units build` and stops at the first error. Each
step can also be run on its own. Both runs must end on a `main.dol` identical to the one of their
revision (SHA-1 in the table above). A full pass took fifty minutes for revision 1 and fifty-six
for revision 0, of which thirty-six and forty-two were spent in `try`.

To export a function matched on our side (name in our revision 0 project; both trees must exist):

```powershell
$env:PYTHONPATH = "tools"
& $py tools/public_base/public_base_export.py fn_XXXXXXXX
```

To regenerate `revision.json` after a change to our symbol table:

```powershell
& $py tools/public_base/public_retarget_revision.py --reference .local\references\Cenzo239__radiant-dawn-decomp
```

## Updating the pin from the public project

The pinned commit is recorded in `public-base/upstream.json` (currently `4a834219`, 30 November 2026,
"Round m40"). On Windows, run the scripts with a venv Python that has `ninja.exe` alongside `python.exe`
(`.venv\Scripts\python.exe` or `.tools\decompdecomp\.venv\Scripts\python.exe`; see [BUILD.md](BUILD.md)).

### 1. Fetch upstream and pick the target commit

```powershell
git -C .local\references\Cenzo239__radiant-dawn-decomp fetch
git -C .local\references\Cenzo239__radiant-dawn-decomp log --oneline -n 20 origin/main
```

Record the full 40-character SHA as `$newCommit` (do not edit `public-base/upstream.json` yet; pass
`--commit` until both revisions verify).

### 2. Run and verify the revision 1 reference chain

```powershell
$py = ".venv\Scripts\python.exe"   # or .tools\decompdecomp\.venv\Scripts\python.exe
& $py tools/public_base/public_retarget_run.py all --commit $newCommit
```

Optional flags: `--reference <clone>`, `--dol <path-to-rev1-main.dol>`, `--work <tree>`, `--jobs <n>`
(default `14`). `all` runs `stage build catalog survey analyze try units build` and must finish with
`main.dol ... identical` (SHA-1 `d1b8deabfec5a96bf38945665ffe203867612c1c`).

While running revision 1, check and resolve:

- **`public-base/overlay/` collisions.**
  - If upstream added a file with the **same relative path**, `stage` stops immediately and names it.
    Compare the two files and remove ours from `public-base/overlay/` if upstream's version is exact.
  - If upstream matched the same function under a **different file name or extension**, `survey` stops
    (after about six minutes) and prints each superseded `overlay/` file and function. Remove those
    files from `public-base/overlay/`, then re-run `all --commit $newCommit`.
- **`public-base/overrides.json` (`keep_previous_selection`).**
  - During `try`, `public_retarget_run.py` re-applies each `keep_previous_selection` entry to
    `config/RFEE01/link_select.txt`. If it prints
    `override not applied, unit <range> is not in both selections`, the unit boundaries changed upstream
    and the entry is either obsolete (remove it if `build` still matches `main.dol`) or needs updated
    revision 1 bounds.
- **Tool patches in `tools/public_base/public_retarget.py`.**
  - `stage` verifies that every regex in `TOOL_PATCHES` matches at least once and aborts with
    `the reference tools changed, nothing to patch for: <label>` if upstream refactored `tools/`.
    Update `TOOL_PATCHES` before continuing.
- **Function-count regression check.**
  - Compare the exact function count (entries with status `"OK"` outside `/equiv/` in
    `.local/retarget/rd-rev1/build/tmp/buildtree/survey.json`) and linked C/asm counts (from
    `.local/retarget/rd-rev1/config/RFEE01/units.json`) against the previous pass. Explain every lost
    function even when the net total increases.

### 3. Run and verify the revision 0 reference chain

```powershell
& $py tools/public_base/public_retarget_run.py all --revision 0 --commit $newCommit --dol <path-to-rev0-main.dol>
```

(`--dol` defaults to `.local/reconstruction/orig/RFEE01/sys/main.dol` if the legacy workshop is present.)
The run must finish with `main.dol ... identical` (SHA-1 `1accc9a2d2dfaa00ba7aed41b53823876e328eb0`).

While running revision 0, check and resolve:

- **`public-base/rev0/patches/*.patch`.** `stage` applies every patch in sorted order with `git apply`.
  If a patch fails because the upstream source changed, regenerate it against the newly retargeted
  `.local/retarget/rd-rev0/` source and re-run `all --revision 0 --commit $newCommit`.
- **`public-base/overrides.json` (`exclude_libraries_in_revision_0`).** Verify that excluded library
  paths (currently MetroTRK `targimpl.c`) still exist and are still needed for a byte-identical
  revision 0 `main.dol`.
- **`public-base/revision.json`.** Only regenerate it with
  `tools/public_base/public_retarget_revision.py --reference .local/references/Cenzo239__radiant-dawn-decomp`
  if upstream changed `config/RFEE01/symbols.base.txt` in a way that breaks address translation
  (requires `.local/reconstruction/config/RFEE01/symbols.txt`).

### 4. Update `public-base/upstream.json` and `public-base/fallbacks/`

1. Write the verified 40-character SHA into `public-base/upstream.json` (`"commit"`).
2. Re-run `public_retarget_run.py` without `--commit` if needed, or confirm `.local/retarget/rd-rev1` is
   already built from that exact commit.
3. Re-run the native x64 compile and fallback lot rebuild against `.local/retarget/rd-rev1` (exact
   commands in [BUILD.md](BUILD.md), sections 3 and 4):

   ```powershell
   $clang = ".tools/llvm-mingw/llvm-mingw-20261117-ucrt-x86_64/bin/clang.exe"
   & $py tools/native/native_compile_public.py --clang $clang --tree .local/retarget/rd-rev1 `
     --mode sources --all-sources --native-port --emit-objects --target x86_64-w64-windows-gnu `
     --out .local/diagnostics/native-public-sync
   & $py tools/native/fallbacks/native_fallbacks.py --tree .local/retarget/rd-rev1 `
     --native-port-overlay .local/diagnostics/native-public-sync/native-overlay.json `
     --out .local/native-fallbacks/sync
   ```

   `native_fallbacks.py` enforces that `public-base/fallbacks/selection.json` covers **exactly** the
   remaining revision 1 gaps (`base.game` functions not exact in `survey.json`):
   - Remove entries from `public-base/fallbacks/selection.json` (and any unused files in
     `public-base/fallbacks/sources/` or `public-base/fallbacks/patches/`) for functions that upstream
     now matches.
   - Add entries if any previously exact function was lost.
   - Update `path` or rebase unified diffs in `public-base/fallbacks/patches/` if an upstream `equiv/`
     or `wip/` file was renamed or edited (context mismatches raise a `prepare_error`).
   - Confirm `native_compile_public.py` finishes with 0 errors and `native_fallbacks.py` exits `0` with
     all remaining gaps `ok`.

### 5. Optional: refresh the legacy decompdecomp workshop queue

If the former decompdecomp workshop (`.local/reconstruction`) is still in use, stop any running helper
and run:

```powershell
& $py tools/public_base/public_base_target.py --apply
```

This sets aside newly matched functions in `config/RFEE01/set_aside.json` so helpers do not duplicate
work already in the pinned base.

### 6. Commit

Review `git status` and `git diff` across `public-base/` (and any `docs/public-base.md` count updates),
then commit the pin update together with the `overlay/`, `overrides.json`, `rev0/patches/`, and
`fallbacks/` adjustments.

## Limits

- **macOS has not been tried.** Outside Windows, the public tools are left as published and the
  build downloads compilers and wibo itself; this path is written, not run.
- **Three library sources** linked in revision 1 are not linked in revision 0 (`HBMBase.cpp`,
  `snd_SoundSystem.cpp`, `targimpl.c`).
- **Addresses written as bytes**: four bytes are only treated as an address if their value is that
  of a symbol in the public table, not a label dtk derived from a constant. One value is left aside
  by this rule: `0x804020FF`, a colour in the source.
- **Extraction** finds dependencies by name: a missing declaration is caught by the compiler's
  messages, a superfluous one stays.
- **The public project's documentation** keeps revision 1 addresses in the revision 0 tree.

## Where things are

| What | Where |
| --- | --- |
| Revision 1 `main.dol`, extracted from the user's image | `.local/orig-rev1/RFEE01/sys/main.dol` |
| Working tree, revision 1, chain run at the pinned commit | `.local/retarget/rd-rev1/` |
| Revision 0 tree, chain run at the pinned commit | `.local/retarget/rd-rev0/` |
| Local clone of the public project | `.local/references/Cenzo239__radiant-dawn-decomp/` |
| Chain logs | `.local/retarget/*.log`, `.local/diagnostics/chain-*.log.rev1` and `.rev0` |

To delete a tree by hand, first remove its junction (`cmd /c rmdir <tree>\build\compilers`),
otherwise the recursive deletion can empty the compilers folder. `stage` does this itself when it
replaces a tree.
