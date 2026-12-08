# Migration: from the session tree to the project tree

The earlier tree was a single directory, `euv_model/`, with every script in its root. The
project tree is `euv_design_system/` with one package, `euvds/`, and five subpackages. This
page says where every file went and what changed in it.

## Where the files went

| earlier path (in `euv_model/`) | project path (in `euv_design_system/`) |
| --- | --- |
| `build_euv.py`, `part_*.py`, `params.py`, `mats.py`, `euvlib.py`, `views.py` | `euvds/model/` |
| `render_euv.py`, `annotate.py`, `export_gltf.py`, `preview.py`, `build_test.py` | `euvds/model/` |
| `verify_optics.py`, `verify_outputs.py`, `check_glb.py`, `finish_notes.py`, `design_illuminator.py` | `euvds/model/` |
| `euv_lithography_scanner.blend`, `euv_lithography_scanner.glb` | `euvds/model/` |
| `uncertainty_register.csv`, `register_summary.json`, `MODEL_NOTES.md`, `REALITY_CHECK.md` | `euvds/model/` |
| `renders/` | `euvds/model/renders/` |
| `error_budget.py`, `budget_models.py`, `budget_fidelity.py`, `budget_plots.py`, `build_fidelity.py`, `verify_budgets.py` | `euvds/budgets/` |
| `budgets/*.yaml`, `budgets/fidelity_boxes.csv`, `ERROR_BUDGETS.md` | `euvds/budgets/` |
| `budget_results/` | `euvds/budgets/results/` |
| `gym/` | `euvds/gym/` |
| `knowledge/` | `euvds/knowledge/` |

## What changed in the files

- **Imports.** A module of the project is imported by its package path (`from euvds.budgets
  import error_budget`), never by a bare name. The scripts that are run as commands add the
  project root to `sys.path` first.
- **Paths.** `budget_results/` is `euvds/budgets/results/`; the budget definitions are in
  `euvds/budgets/` itself; the model files are read from `euvds/model/`.
- **Commands.** Every command is run from the project root and carries the `euvds/...` prefix,
  or is one of the `run_all.py` commands.
- **New options, old defaults.** `build_euv.py` and `export_gltf.py` take `--out`;
  `build_fidelity.py` takes `--out` and `--model`; `render_knowledge.py` takes `--check`
  (validate without writing); `error_budget.py --out` now also decides where the
  cross-budget input is read from. Without the options the behaviour is the earlier one.
- **Unchanged.** The 57 data files - the .blend, the .glb, the register, the 18 renders, the
  5 budget definitions, the 16 budget results, 7 gym result files and 7 knowledge data files -
  are byte-identical to the earlier tree. Their checksums were compared before and after the
  move.
- **Changed.** 42 scripts (imports, paths, the options above) and 7 documents (commands and
  paths). The rendered knowledge base differs in one line, the path of its generator.

## What is new

| path | content |
| --- | --- |
| `run_all.py`, `euvds/project.py`, `euvds/__main__.py` | the single entry point |
| `euvds/design/` | the design gate: `requirements.py`, `verify_design.py` |
| `designs/scanner_v1.yaml` | the design point: parameters, budgets, gated requirements |
| `SHA256SUMS` | checksums of every file of the project |
| `STATUS.md` | status and verification register, written by `run_all.py` |
| `CHARTER.md`, `README.md`, `pyproject.toml` | goal and scope, overview, package metadata |
| `docs/GAP_ANALYSIS.md`, `docs/ROADMAP.md` | what is missing, and in which order to build it |
| `docs/MIGRATION_BASELINE.sha256` | SHA-256 of every file of the earlier tree, taken before the move |

## Re-verification after the move

Run on 2026-12-05 from the project root.

| check | result |
| --- | --- |
| `python3 run_all.py budgets` | 44 checks, 0 failed; the log is identical to the one taken before the move |
| `python3 run_all.py gym` | 61 checks, 0 failed |
| `python3 run_all.py knowledge` | 116 entries, 20 sources, 0 checks failed; the rendered files are up to date |
| `python3 run_all.py imports` | 35 modules import, 19 need Blender, 2 run as commands, 0 stale references |
| `python3 run_all.py rebuild` | 19 of 19 regenerated files identical to the delivered ones (the gym results apart from the run time) |
| `python3 run_all.py model` | 10 of 10 regenerated files identical: register, summary, fidelity boxes, GLB, six anchor files |
| `python3 run_all.py model --render` | quarter-size smoke render: 10 of 10 match, label anchors within 0.75 px at full size |
| full-size re-render of the subfab view | pixel-identical to the delivered image; only the PNG text chunks differ (path of the .blend, date, render time) |

`docs/MIGRATION_BASELINE.sha256` holds the SHA-256 of the 110 files of the earlier tree, taken
before the move, with the paths of that tree. Mapped through the table above and hashed again
after the move, 57 data files are identical and 4 scripts are unchanged; the other 42 scripts
and 7 documents differ.

The quarter-size render of the subfab view is 450 x 337 px, where a quarter of 1800 x 1350
would be 337.5 px high. The camera frame is that much taller, so every label moves away from
the centre line by (y - 0.5) x (337.5 / 337 - 1): at most 0.75 px at full size. The comparison
of `model --render` allows 1 px for this and prints the measured deviation; `model`
without `--render` compares the anchors at full size and is exact.

## Addendum: what grew after the move (2026-12-05 and 2026-12-06)

The record above describes the tree as it was moved.  Later the same day and on the next
morning the knowledge base and the task corpus were enlarged.  No file of the design point, the budgets, the model or the
results was changed by it; `docs/DESIGN_GATE_INVESTIGATION.md` records what was found when the open
gate was investigated.  Later on 2026-12-06 the three decisions of that investigation were
applied: the M1-to-M2 distance was fixed in place and the model, the six renders and the four
budgets were regenerated; the gate was left open with the three shortfalls documented; and the
wording of REQ-045 was corrected.  The corpus row below is the state after the rebuild that
followed the correction.

| step | result |
| --- | --- |
| research drafts merged | 27 areas; the knowledge base grew from 116 entries and 20 sources to 7,421 entries and 1,624 sources (`docs/KNOWLEDGE_MERGE_REPORT.md`) |
| new task forms | 14 forms in `euvds/tasks/gen_knowledge.py`: entry.note, entry.quote_statement, process.previous, process.first, process.last, process.sequence, equation.typical, equation.range, equation.result, component.judge, requirement.restate, requirement.objects, sim.objects, rule.objects |
| corpus rebuilt | 175,103 records, 106,997 questions of their own, sha256 `3c786d331ac3bfc6611982f9b19bd34735fe44979e9444bbcca2ac99307c5426` |
| checks | `verify_tasks.py`: 17 of 17 passed; `validate_sample.py`: 200 of 200 passed: 144 deterministic, 34 recomputed by the engine, 10 scored by the judge proxy, 12 emulated rigs; `run_all.py` as in `STATUS.md` |

`SHA256SUMS` was rewritten after the rebuild (`python3 run_all.py update-sums`), so the integrity
check covers the knowledge base, the generator and the corpus in their new state.

