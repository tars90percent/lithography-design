# EUV design system

A design toolchain for an EUV lithography scanner, under construction. The goal is in
CHARTER.md: enter requirements, get a machine design whose error budgets meet them, and
re-run every check from one command. The project today holds one design point, `scanner_v1`,
and the machinery to analyse and verify it. It does not yet close its own budgets; see
docs/ROADMAP.md.

Nothing here is ASML data. The model is a schematic reconstruction from published figures.
The budget priors, the fault magnitudes, the sensor noises and the production limits are
hypothetical and labelled as such.

## Run everything

    python3 run_all.py

This checks every file against SHA256SUMS, imports every module, runs the self-checks of the
budgets (44) and of the training environment (61), validates the knowledge base (7,421
entries), runs the self-checks of the task generator, evaluates the design point against its
requirements and writes STATUS.md.

It exits 1 at the moment: the design point meets 3 of its 6 requirements. All 8 published
references are consistent. That is the state of the design, not a failure of the checks.
The three shortfalls are documented in `euvds/budgets/ERROR_BUDGETS.md` (section 4.2) and
`docs/DESIGN_GATE_INVESTIGATION.md` (section 6); the first item of the roadmap closes them.

| command | what it does |
| --- | --- |
| `python3 run_all.py integrity` | every file against SHA256SUMS |
| `python3 run_all.py imports` | every pure-Python module imports; no stale paths or bare imports |
| `python3 run_all.py budgets` | self-checks of the error budgets |
| `python3 run_all.py gym` | self-checks of the training environment |
| `python3 run_all.py knowledge` | validate the knowledge base; rendered files up to date |
| `python3 run_all.py tasks` | self-checks of the task generator and of the task corpus |
| `python3 run_all.py design` | the design gate: delivered budgets against the requirements |
| `python3 run_all.py whatif` | what would close the budgets of the delivered point, and how robust the result is (read-only) |
| `python3 run_all.py rebuild` | regenerate the budgets and the gym results in rebuild/ and compare with the delivered files |
| `python3 run_all.py model [--render]` | rebuild the Blender model in rebuild/ and compare (needs Blender 4.2 LTS) |
| `python3 run_all.py update-sums` | rewrite SHA256SUMS after an intended change |

Python 3.11 with numpy, PyYAML, matplotlib and Pillow; Blender 4.2 LTS for the model.
Nothing has to be installed; the commands are run from the project root.

## Layout

    CHARTER.md          goal, definition of done, scope, principles
    STATUS.md           status and verification register (written by run_all.py)
    SHA256SUMS          checksums of every file of the project
    run_all.py          the single entry point
    designs/            design points: scanner_v1.yaml
    docs/               GAP_ANALYSIS.md, ROADMAP.md, MIGRATION.md, KNOWLEDGE_SCHEMA.md, TASK_FRAMEWORK.md,
                        DESIGN_GATE_INVESTIGATION.md
    docker/             the three images the Harbor tasks refer to
    harbor_sample/      200 materialised tasks in the Harbor layout
    euvds/              the package
      model/            the parametric 3D model: Blender scripts, .blend, .glb, renders, uncertainty register
      budgets/          error-budget engine, budget definitions, delivered results
      gym/              fault-injecting training environment on the budgets
      knowledge/        requirements, failure modes, sim-to-real residuals, design rules, parameters,
                        equations, processes, components
      design/           the design gate
      tasks/            the task generator, the grader and the task corpus
      project.py        the code behind run_all.py

## The design point

`designs/scanner_v1.yaml` names the parameters (`euvds/model/params.py`), the four budgets
and the six requirements that gate the design. `python3 run_all.py design` prints the gate:

| requirement | budget | value | limit | verdict |
| --- | --- | --- | --- | --- |
| REQ-ILL-ANGLE, beam angle to the POB axis (rms) | optical_path | 6.59 urad | 10 urad | PASS |
| REQ-ILL-SPOT, spot position at the reticle (rms) | optical_path | 26.2 um | 25 um | FAIL, 4.9 % over |
| REQ-ILL-INCIDENCE, largest incidence on the six mirrors (97.5th percentile) | optical_path | 22.5 deg | 25 deg | PASS |
| REQ-SRC-ACCEPT, accepted source solid angle (2.5th percentile) | optical_path | 1.856 sr | 1.8 sr | PASS |
| REQ-OVL-3SIGMA, overlay at the wafer (3 sigma) | overlay | 1.02 nm | 0.90 nm | FAIL, 13.4 % over |
| REQ-FOCUS-3SIGMA, defocus at the wafer (3 sigma) | focus | 70.1 nm | 60 nm | FAIL, 16.9 % over |

All eight published references are consistent. The M1-to-M2 distance of the model is the
patent's value (0.842669 m, vertex to vertex; fixed on 2026-12-06, before which the model was
14.7 mm short).

## Task corpus

`euvds/tasks` turns the knowledge base and the project's own models into verifiable tasks in
the Harbor format: a question, an answer file, a verifier that grades it.  The delivered corpus
holds 175,103 task records - 163,084 knowledge tasks, 11,598 engine tasks and 421 rig tasks - of which
106,997 are questions of their own and 68,106 are drawn cases of those questions.  All 7,421 of the 7,421
knowledge entries have at least one task.  `harbor_sample/` holds 200 materialised tasks,
two of every form; `docs/TASK_FRAMEWORK.md` describes the format, the grading and the
limits.  No container was built or run in this environment.

## Where to read next

| document | content |
| --- | --- |
| `euvds/model/MODEL_NOTES.md` | the model: what is documented, what is estimated, what could not be verified |
| `euvds/model/REALITY_CHECK.md` | the model against published values, with the hand calculations |
| `euvds/budgets/ERROR_BUDGETS.md` | method, results and findings of the four budgets |
| `euvds/gym/README.md` | the training environment: tasks, agents, results |
| `euvds/gym/REALITY_CHECK.md` | what in the training environment is hypothetical |
| `euvds/knowledge/KNOWLEDGE_BASE.md` | 7,421 entries with source and verification level |
| `docs/KNOWLEDGE_SCHEMA.md` | the contract of a knowledge entry |
| `docs/KNOWLEDGE_MERGE_REPORT.md` | how the research drafts were merged into the knowledge base |
| `docs/TASK_FRAMEWORK.md` | the task generator: what a task is, how an answer is graded, the corpus |
| `docs/GAP_ANALYSIS.md` | what a functional design system still lacks |
| `docs/ROADMAP.md` | the order in which to close the gaps |
| `docs/DESIGN_GATE_INVESTIGATION.md` | why the design gate is open, and what each option would change |
| `docs/MIGRATION.md` | where the files of the earlier tree went |
