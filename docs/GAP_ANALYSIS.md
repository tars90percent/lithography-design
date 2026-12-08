# Gap analysis: what a functional EUV design system still lacks

The standard is the definition of done in `CHARTER.md`: requirements in, design out, budgets
that close, every number traceable, one command that re-verifies everything, and a design that
has been exercised in the fault-injecting plant. This page measures the project against that
standard on 2026-12-05 (updated on 2026-12-06 after the research merges, the corpus
rebuild and the design-gate decisions) and lists what is missing. `docs/ROADMAP.md` says in which order to
build it.

Two kinds of gap are kept apart. **Toolchain gaps** (T) are things the software does not do
yet; they can be closed inside the project. **Evidence gaps** (E) are things that keep the
numbers from saying anything about a real machine; they need data the project does not have,
and the charter puts part of them out of scope. The toolchain gaps come first, because a
number is only worth sourcing once it flows through the toolchain.

## 1. Where the project stands

| # | Criterion | State | Measured on 2026-12-05 |
| --- | --- | --- | --- |
| 1 | Requirements in | Partly | 6 requirements are gated; they are defined inside the budget files, and 5 of the 6 limits are hypothetical or a design constraint |
| 2 | Design out | No | 1 design point, set by hand in `euvds/model/params.py`; 228 objects, 7 of them at high confidence |
| 3 | Budgets close | No | 3 of 6 requirements fail; 8 of 8 published references are consistent (M1 to M2 fixed on 2026-12-06) |
| 4 | Traceable | Partly | 7,421 knowledge entries with source and verification level; the budgets link to them by prose only |
| 5 | Verified | Yes | 44 + 61 self-checks, knowledge validation, the task generator's self-checks, file integrity, imports, the design gate; regeneration and a model rebuild reproduce the delivered files |
| 6 | Robust | Partly | 5 task families on the illuminator; the plant is not generated from the design point and does not see the wafer |

## 2. Toolchain gaps

**T1. Requirements are not an input.** The six gated requirements are defined in the budget
files (`euvds/budgets/optical_path.yaml`, `overlay.yaml`, `focus.yaml`: id, metric,
statistic, limit, source). `designs/scanner_v1.yaml` lists their ids and names the parameter
module; the gate checks that the module exists and reads the delivered results. A different
requirement set therefore means editing an analysis file, which criterion 1 rules out.

**T2. Two spec sets for the same quantities.** The gate asks for a spot of 25 um rms and a
beam angle of 10 urad rms. The production task of the gym uses +-60 um, +-15 urad and a dose
error of +-2 % (`euvds/gym/tasks_production.py`, `SPEC`). Nothing connects the two, and
dose has no gate at all. A design system needs one requirement set that both the budgets and
the plant read.

**T3. The design point is set by hand.** The layout lives in `euvds/model/params.py`; the
design file points at it. There is no generator, so a second design point is a second
hand-edited parameter set. The only design space is the gym's menu of 23 packages (6
calibrations, 15 tolerance changes, 2 layout changes) with invented costs, and nothing checks
whether a tolerance is buildable.

**T4. The closure search is not connected to the gate.** The machine-level oracle of the gym
finds a package set that closes its budget (8 packages, cost 26, reward 0.526 on the delivered
priors; 4.4 s per instance for the exhaustive search). The result is not written to a design
file, and the gate never sees it. The loop requirements, design, budgets, gate stops at the
gate.

**T5. The plant is not generated from the design point and is blind at the wafer.** It is the
optical path budget as a machine: 29 parameters, 30 fault classes, 12 sensors. Overlay and
focus do not exist in it, so a reticle height error is nearly silent (SIM-011), and the
production reward cannot use the limits of the gate. Stage dynamics, sensor drift and cone
effects are not trained (`euvds/gym/REALITY_CHECK.md`, section 4).

**T6. No traceability chain in the data.** A requirement's `source` is prose
("hypothetical", "0.9 nm / 3, NXE:3800E matched-machine overlay (secondary source)"); a
contributor's `basis` is prose and its `confidence` is a label. The knowledge ids that
the documents cite (REQ-010, REQ-044, REQ-045) appear nowhere in the budget files. Of the 7,421
knowledge entries, 18 are marked as used by a budget, 53 by the gym, 33 by a reality check and
7,317 by nothing; the last group is the raw material of the task corpus.

**T7. No coverage check.** Nothing verifies that every gated limit, every prior and every
design parameter is either linked to a knowledge entry or accepted as hypothetical by a
recorded decision. The labels are consistent today because each file was written by hand.

**T8. The verdict has no robustness.** Each budget reports one pass or fail from one prior
draw. The gym perturbs the priors (log-normal, sigma 0.20) but only to score an agent.
Measured with `python3 run_all.py whatif`: the delivered point fails on 13 of 13 draws, and
the point closed by the oracle's four tightenings passes on 5 of 13; focus fails on 7 of the 12
perturbed draws.

**T9. Engineering hygiene.** The 105 self-checks are scripts, not a test suite; there is no
continuous integration, no lockfile and no version control, and `pip install -e .` has not
been run. Everything else in the project is reproducible; this is the part that protects
reproducibility over time.

## 3. Evidence gaps

**E1. Limits.** Five of the six limits are hypothetical or a constraint of the model's own
layout script; the sixth, overlay 0.9 nm, comes from a secondary source that cites an annual
report and was not re-verified on the manufacturer's site. The illuminator limits are scaled
to the model's own collector (3.14 sr drawn, 1.8 sr required).

**E2. Priors.** The 53 contributors of the three machine budgets are labelled hypothetical
(30) or illustrative (23); 26 of them are calibratable. The widths of the fidelity budget are
a modelling assumption by confidence class. The budgets show how the method behaves; they do
not describe a machine.

**E3. Model fidelity.** One chief ray: no field, pupil, aberrations or mirror figure. The
illuminator is planar, the model has two dimensions, stages are static, thermal deformation
is one scalar per vessel, mirror reflectivity is absent and dose is a relative geometric
quantity. M3 to M6 and the diameters of M1 and M2 are schematic, the POB neck is too narrow
for the imaging beam, and the full Zeiss prescription is not public. The closest published
prescription is Table 4 of US 7,973,908 B2, a 0.25 NA design whose asphere columns C and G are
missing from every accessible copy (`docs/DESIGN_GATE_INVESTIGATION.md`, section 4). The fidelity
budget moves and scales the 228 objects that exist; it cannot account for a missing part or a
wrong topology. Not modelled at all: stage dynamics and vibration, plasma physics, collector
lifetime, dose and throughput, cost.

**E4. Sources.** The knowledge base has 1,624 sources (735 primary, 503 secondary, 360 paper,
25 third-party, 1 inference); 376 were opened and read.  Of the 7,421 entries, 2,402 rest on an
opened page, 4,875 on search-index text, 3 on a snippet and 141 are inferences.  Of the 674
design rules, 19 are inferences.  Of the 282 requirement entries that carry a number, 107 were
read on the page.  The large share that rests on search-index text is the price of sources
that refuse direct fetching (Google Patents, MDPI, IEEE and others); the level is recorded
per entry.

**E5. The plant's numbers.** Fault magnitudes, sensor noises, drift rates, production limits,
package costs and reward weights are hypothetical. The collector is made to degrade two to
three orders of magnitude faster than published so that maintenance happens inside an
episode. The gym's results say what is learnable from its own reward, not how a machine
behaves.

## 4. What is already solid

- **The geometry is checked, not asserted.** 44 budget checks and 61 gym checks test the
  relations the model relies on: a tilt turns the beam by twice the angle, the reticle error
  is divided by 4 laterally and by 16 axially, the first-order model agrees with the Monte
  Carlo.
- **Everything delivered is reproducible, with one caveat that was found and removed.** The
  budgets and the gym results regenerate byte-identically (19 of 19 files); the model rebuilds
  to the same GLB, register, fidelity boxes and label anchors (10 of 10).  The renders were the
  caveat: five of the six images delivered on 2026-12-04 had been rendered before the sub-fab
  light was dimmed from 600 W to 60 W, so the delivered .blend did not reproduce them (32 % of
  the pixels of the exterior view differed).  All six views were regenerated from the fixed
  model on 2026-12-06; the exterior view rendered from the delivered .blend on the same day
  differs from the new one in 0.32 % of its pixels, by at most 6 of 255.
- **The uncertainty is explicit.** Every object of the model carries a confidence class, and
  the fidelity budget turns that into intervals for the envelope and for the illuminator
  layout.
- **The gate is honest.** It reports the three failing requirements instead of hiding them, and it
  fails when a requirement is left out of the design file.

## 5. Not gaps

Out of scope for the toolchain by the charter: process technology, the wafer fab, cost of
ownership, and any statement about a real manufacturer's machine. The knowledge base is the
exception the charter's dated updates record: it holds published, sourced facts about those
subjects as context, and nothing in the toolchain models them. Hypothetical numbers are
allowed when they are labelled; E1, E2 and E5 are listed because they limit what the results mean, not because the
labels are missing.

## 6. The shortest path

T1, T4 and T3, in that order, turn the project from one analysed design point into a design
system: one requirement set that the budgets and the plant read, a closure search that writes
a design point and re-runs the gate, and a design point that drives the model. T6 and T7 make
the result auditable, T8 makes the verdict mean something, and T9 keeps all of it
reproducible. The evidence gaps are worked on in parallel and never block the toolchain.
