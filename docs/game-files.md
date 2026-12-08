# Receiving and inspecting the FE10 game files

State as of 9 November 2026: procedure prepared, no game file inspected at that date.
Goal: obtain an identifiable reference and a usable working copy, before making a final choice of reconstruction tools.

The game files are never part of this repository; each contributor supplies their own copy.

## 1. Keep the source intact

Place the game copy in `orig/` or note its external path. Do not modify the received image. `orig/`, reports, working saves and downloaded tools stay local and excluded from Git. Extracted files must also stay under `orig/`.

Use a distinct local identifier for each source (example: `reception-01`). After inspection, record the disc ID, region and revision actually reported; write "unknown" when a piece of data is missing. A file name is not an identification.

## 2. Produce the first report

From the repository root, with Python 3.11 or later:

```sh
python3 tools/inspect_game.py "orig/FE10.rvz" --output reports/reception-01/disc.txt
```

Adjust the path to the received file. The script queries decomp-toolkit (`dtk disc info`) and computes the SHA-256 of the whole file. This can take a while. It does not modify the source and does not extract it. It needs a decomp-toolkit (`dtk`) executable.

The hash identifies the received file; it proves neither its authenticity nor its integrity against a known reference. Two different containers of the same disc can have different hashes. Keep the disc information and the hashes of its executables separately.

## 3. Extract a working copy

Extract the data partition with decomp-toolkit (`dtk disc extract --partition data <image> <destination>`), using a new destination folder for each source, for example `orig/reception-01/extracted`.

Check the resulting tree, then give the script the folder containing `sys/main.dol` (adjust the path if needed):

```sh
python3 tools/inspect_game.py "orig/reception-01/extracted" --output reports/reception-01/executables.txt
```

The script prints the DOL information and computes its hashes as well as those of the `*.rel` files found recursively. It does not yet recognise the compiler, does not analyse the game's dependencies and does not produce a complete resource inventory. A successful extraction does not validate the data as a whole.

## 4. Build the observation folder

After receiving the game, keep under `reports/reception-01/`:

- source and date of receipt, size, hash, disc ID, observed region/revision;
- tool versions/commits, commands run, logs and errors;
- list of relative paths and sizes of all extracted files;
- list of executables and modules with their hashes;
- first resource groups observed, without assigning a format based on the extension alone;
- open questions: compiler, loaded modules, compression, Wii services and save formats.

The complete inventory and format recognition remain to be done on the real files. Raw reports may contain local paths; only publish reviewed summaries in `docs/`, with evidence and limits, and without original game data.

## 5. Decide on the first reconstruction trial

Evaluate decompdecomp on a limited scope: importing the DOL, compiler clues, rebuilding one function and comparing it with the binary, then a reproducible export. Record failures as well as successes. A matching function does not prove that the whole game is rebuilt or portable.

In parallel, establish a behaviour reference on the game copy using the [validation protocol](validation.md). The Aurora adaptation will follow from the observed needs; no separate prototype is planned before the game is received.
