# What was removed from the public repository

Before publication, the repository was cleaned so that newcomers find only what the port needs. Nothing
below was lost: everything is kept in the private archive repository, at commit `4502c27` (the last commit
before the cleanup). This page says what left and what replaced it.

## Working notes (French), replaced by English summaries

| Removed | Replaced by |
| --- | --- |
| `docs/native-compile-public.md`, the day-by-day journal of the native build (~360 KB, steps 1 to 33) | [porting-notes.md](porting-notes.md) |
| `docs/aurora-coverage.md`, `docs/sdk-libraries.md` | [porting-notes.md](porting-notes.md) |
| Dated handovers (`handover-*.md`, `decompdecomp-handover.txt`), `a-faire.md`, `tri-fonctions-manquantes.md`, `plan-bascule-base-publique.md` | [STATUS.md](STATUS.md), [BUILD.md](BUILD.md) |
| `ports-de-reference.md`, `public-base.md`, `validation.md`, `validation-template.md`, `import-jeu.md` | translated: [reference-ports.md](reference-ports.md), [public-base.md](public-base.md), [validation.md](validation.md), [validation-template.md](validation-template.md), [game-files.md](game-files.md) |
| `docs/archive/`: superseded trials and handovers of November 2026 (first functions, decompdecomp pilot, reference project, second PC room, early native compile, public base trials) | nothing; their conclusions are in AGENTS.md and the documents above |

## AI model trials

The project used AI helpers (Claude, GPT, local models through Ollama) inside decompdecomp to match
functions, and measured them. This tooling does not build or run the port.

- Trial runners and analysis: `run_astra_trial.py`, `run_parallel_trial.py`, `run_pair_series.py`,
  `run_throughput_trial.py`, `run_model_profile.py`, `run_function_batch.py`, `run_ollama_batch.py`,
  `analyze_model_trials.py`, `analyze_tool_timings.py`, `measure_permuter.py`, `diagnose_api.py`,
  `decomp-model.ps1`, `model_profiles.json`, `tools/ollama/`.
- Agent skills for driving decompdecomp: `.agents/`, `.claude/`.
- Their records: `claude-model-trials.md`, `multi-model.md`, `entrainement-modele.md`, `api-timeouts.txt`.

## The old decompilation workshop

Before 30 November 2026 the code base was a decompdecomp project of revision 0 (`fe10-rfee01`). The public
decompilation replaced it as the code base; the workshop stays a private place where helpers decompile the
functions the public base still lacks.

- Its first sources: `src/` (pilot functions of November).
- Its setup scripts: `create_reference.py`, `finish_reference.py`, `prepare_reference.py`,
  `register_reference.py`, `reference_app.py`, `reference_sources.json`, `match_strlen.py`.
- Trials replaced by the public base: `public_decomp_import.py`, `public_lib_trial.py`, and the patches
  `message-semantic-names*.patch`, `message-text-types.patch`.
- The launcher `Ouvrir decompdecomp.bat`.

## macOS decomp.wtf setup

decomp.wtf is archived upstream and was never used for the port: the shell scripts `tools/bootstrap`,
`tools/decomp` and `tools/dtk` (today's `tools/decomp/` folder is unrelated), and `requirements-tools.txt`.
