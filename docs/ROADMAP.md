# Roadmap: from one design point to a design system

Ordered by dependency, not by size. Every item names the gaps it closes
(`docs/GAP_ANALYSIS.md`), what "done" means as something `run_all.py` can check, and the
main risk. Sizes are relative - S is about a day, M about a week, L about a month of one
engineer - and are estimates, not commitments.

## Done on 2026-12-05

- One tree, one package, one entry point; the design gate; the integrity register; the
  migration record (`docs/MIGRATION.md`).
- Re-verification after the move: budgets 44 of 44, gym 61 of 61, knowledge base, imports;
  the budgets and the gym regenerate byte-identically; the model rebuilds to the delivered
  files.
- The knowledge base grown from 116 to 7,421 entries and from 20 to 1,624 sources by 27 research
  drafts (`docs/KNOWLEDGE_MERGE_REPORT.md`), and the task corpus rebuilt from it: 106,997 questions
  in 175,103 records (`docs/TASK_FRAMEWORK.md`).
- The design-gate investigation (`docs/DESIGN_GATE_INVESTIGATION.md`): the M1-to-M2 deviation
  is 12.669 mm of drawing and 2.000 mm of metric definition, and a dry run of the fix closes
  the reference without changing the optical path, overlay or focus results.

## Done on 2026-12-06

- The three decisions of the design-gate investigation applied (`docs/DESIGN_GATE_INVESTIGATION.md`,
  section 11): M2 moved to the patent's vertex distance and the budget measures vertex to vertex
  (8 of 8 references consistent, the three requirement results unchanged); the three failing
  budgets left as they are and documented; the REQ-045 wording corrected.
- The model (.blend, .glb, register, fidelity boxes), the six renders and the four budgets
  regenerated.  The mount of M2 now follows the mirror, and the five views that still showed
  the sub-fab light at 600 W were rendered again with the light the model has (60 W).
- The task corpus rebuilt from the corrected knowledge base and re-verified (numbers in
  `docs/TASK_FRAMEWORK.md`).

## R1. A second design point that passes the gate (M)

Closes the open gate; first slice of T1 and T3.

- `designs/scanner_v2.yaml` carries the changes from the delivered point: the four
  tolerance tightenings of the oracle (sigma x 0.5 on PLASMA_DX and PLASMA_DZ, WAFER_ALIGN,
  RET_XY_POS and RET_Z_POS, WAFER_FLATNESS).  M2 has been at the patent distance in the
  delivered point since 2026-12-06, so v2 differs from v1 in the tolerances only.
- The budget engine reads the overrides of a design file and writes the results of that design
  point to their own directory; `params.py` reads the M2 height from the same file.
- Rebuild the model, the register, the fidelity boxes and the renders for v2.

Done when `python3 run_all.py design --design designs/scanner_v2.yaml` exits 0, the v2 model
passes `verify_optics.py`, and every v1 file is byte-identical to today.

The budget side is already measured (`python3 run_all.py whatif`): with the four
tightenings all six requirements are met - spot 19.8 um, overlay 0.849 nm, focus 58.1 nm - and
each tightening is necessary for exactly one failing requirement. The margins are thin (focus
+3.2 %, accepted solid angle +3.1 %, overlay +5.7 %) and the point passes on only 5 of 13 prior
draws, so R1 proves that the chain works; it does not produce a robust design. That is R7.

Risk, retired: a dry run in a scratch copy on 2026-12-05 (`docs/DESIGN_GATE_INVESTIGATION.md`,
section 5) and the fix applied to the delivered point on 2026-12-06 both show that moving M2
to z = 2.872669 m and measuring the distance vertex to vertex passes `verify_optics.py` (M2
incidence 8.7 to 8.6 deg, M3 24.3 to 24.2 deg) and leaves the optical path, overlay and focus
results identical; only the two distance metrics and the two reference rows of the fidelity
budget change. The patent gives the distance; the rest of the prescription is schematic.

## R2. One requirement set (M)

Closes T1 and T2.

- `requirements/scanner.yaml`: id, metric, statistic, limit, units, source id, verification
  level, status (sourced, hypothetical, decision).
- The budget files keep contributors and metrics and read their requirements from the set; the
  production limits of the gym are derived from the same file; the gate reads the set, not a
  budget's copy.
- A check fails when a budget still defines a requirement of its own.

Done when a limit can be changed in one file and `run_all.py` re-evaluates the gate and the
gym's limits from it.

Risk: the statistics (rms, percentiles) belong to metrics defined in the budgets; the mapping
has to be explicit, not implied.

## R3. Traceability and coverage (M)

Closes T6 and T7.

- Requirements and contributors carry `knowledge: [REQ-010]` or
  `status: hypothetical` with a recorded decision.
- `python3 run_all.py traceability` prints requirement, contributor, register object,
  knowledge entry, source with its verification level, and the share of numbers that are
  sourced, by level.
- The gate refuses a design point with an uncovered number.

Done when the command prints the matrix and the coverage figures, and a deliberately
uncovered number makes it fail.

Risk: the first run will show a low share of sourced numbers. That is the point.

## R4. The closure loop (M)

Closes T4.

- `python3 run_all.py close`: from a requirement set and a design point, search the package
  menu, write the chosen packages into a new design file, run the budgets, run the gate, report
  cost and margins. Seeded, reproducible, writes only a new file in `designs/` and scratch
  output in `rebuild/`.
- The objective becomes the worst-case margin over prior draws (R7), not the margin at the
  nominal priors.

Done when `run_all.py close` turns the open `scanner_v1` into a passing design point
without hand edits, and a second run writes the same file.

Risk: the menu and its costs are hypothetical, so the loop optimises an invented objective.
Keep the cost model in the output.

## R5. Design generation (L)

Closes T3.

- The design file drives `params.py`: layout, mirror radii, tolerances. The model, the
  budgets, the fidelity boxes and the plant are generated from it; `params.py` becomes the
  default point.
- A design point is the only hand-edited input.

Done when a new point (a different collector half-angle, a different illuminator spacing) is
created by editing one YAML file, and `run_all.py model --design X` and
`rebuild --design X` reproduce all of its artefacts.

Risk: the 26 model scripts read module-level constants in many places; this is a refactor of
the model package, and the renders have to stay reproducible.

## R6. The plant from the design point, at the wafer (L)

Closes T5.

- The plant takes the three machine budgets, the tolerances of the design point as the
  machine's residual errors, and the production limits from the requirement set.
- Wafer-level channels and fault classes for the overlay and focus contributors.

Done when the production reward is computed from the requirement set of the design point, and
every contributor of the overlay and focus budgets has a fault class.

Risk: the separability analysis has to be redone; the closest pair today is 2.1 noise sigmas
apart.

## R7. Robustness of the verdict (M)

Closes T8.

- Every budget reports its verdict over prior draws (the gym's log-normal sigma 0.20, 12
  draws) and the margin interval; the gate reports the share of draws that pass and defines its
  exit code on that share.
- The closure loop optimises the worst case.

Done when `python3 run_all.py design` prints "passes on N of 13 prior draws" for the design
point, and the output of R4 is chosen by that number.

Risk: the perturbation model is itself an assumption; say so next to the number.

## R8. Evidence pass (L, ongoing)

Works on E1, E2 and E4.

- Re-open the 4,875 entries that rest on search-index text and the 3 that rest on a snippet;
  record the date and the level.
- Source the five hypothetical limits, or record a decision that they stay hypothetical.
- Replace the most load-bearing hypothetical priors (plasma stability, wafer flatness, reticle
  stage, lens drift) where a public figure exists; keep the label where none does.

Done when every gated limit is page-opened or has a recorded decision, and the coverage report
of R3 shows the share of sourced numbers.

Risk: public figures for a 0.33 NA tool are sparse and mostly marketing numbers. Expect the
share to stay low; the value is in knowing which numbers are load-bearing.

## R9. Model fidelity (L, the long pole)

Works on E3. In order: three-dimensional illuminator; cone trace with field and pupil; mirror
figure errors; stage dynamics and vibration; thermal deformation with more than one mode;
radiometry (reflectivity, dose, throughput); a source model (conversion efficiency, droplet
stability, collector lifetime). Each addition gets a contributor, a self-check and a knowledge
entry.

Done when the optical path budget traces a cone and the overlay budget has field structure.

Risk: every step adds parameters that need priors (E2), so R8 runs alongside.

## R10. Engineering hygiene (S, alongside R1)

Closes T9.

- Version control with a first commit; a test runner around the 105 self-checks; a continuous
  integration job that runs `run_all.py`; a lockfile; `pip install -e .` and the
  `euvds` command tested.

Done when a clean checkout passes `run_all.py` on a machine other than this one.

Risk: none. It is the cheapest item and it protects the others.

## Not now

- Knowledge entries for their own sake: 7,421 entries exist and 7,317 of them are used by nothing but
  the task corpus, which turns each into about 13.9 questions. What the design system lacks is
  traceability (R3), not entries.
- Larger learners: on budget closure the learner only reproduces the greedy heuristic (0.478
  against 0.488 for the oracle).
- Tuning the hypothetical priors until the gate passes. The gate is meant to fail when the
  design does.

## Order

R1 with R10 alongside, then R2, R3, R4, R7, R5, R6; R8 and R9 in parallel as time allows. R1
and R10 are small and make the rest safe; R2 to R4 are the toolchain; R5 and R6 are the heavy
refactors and should not start before the loop closes.
