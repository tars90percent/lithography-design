# Error budgets for the EUV scanner model

Three error budgets are built on the 3D model. All of them are pure Python + numpy; Blender is
not needed.

| Budget | Kind | Forward model | Priors |
| --- | --- | --- | --- |
| `optical_path` | machine budget on the drawn geometry | chief-ray trace of the illuminator and the collector (`budget_models.optical_path`) | hypothetical residuals after calibration |
| `overlay`, `focus` | structure budgets at the wafer | linear sum with explicit sensitivities | illustrative |
| `model_fidelity` | fidelity budget over the uncertainty register | every object scaled and moved; envelopes, illuminator re-trace and published quantities recomputed | width by confidence class (modelling assumption) |

The results show how the method behaves on this model. They are not predictions for any real
machine, and no prior comes from ASML.

## 1. Run

    cd euv_design_system                                                  # the project root; every command below is run from there
    python3 euvds/budgets/build_fidelity.py                               # once: bounding boxes of the 228 objects from the .glb
    python3 euvds/budgets/error_budget.py                                 # all four budgets, 20000 samples, seed 7
    python3 euvds/budgets/error_budget.py optical_path                    # one budget
    python3 euvds/budgets/error_budget.py --mc 50000 --seed 3 --no-plots
    python3 euvds/budgets/verify_budgets.py                               # self-checks; prints "0 check(s) failed"

`overlay` takes the illumination angle error from `euvds/budgets/results/optical_path.json`, so run
`optical_path` first (the default order does).

Each run writes `euvds/budgets/results/<name>.txt`, `<name>.json`, `<name>_contributors.csv` and
`<name>.png` (contributors, distribution, requirements).

## 2. Files

| File | Content |
| --- | --- |
| `euvds/budgets/error_budget.py` | engine: distributions, contributors, linear model, Monte Carlo, requirement and reference checks, reports, CLI |
| `euvds/budgets/budget_models.py` | forward models: `illuminator_offsets`, `collector_offsets`, `optical_path`, `fidelity` |
| `euvds/budgets/optical_path.yaml`, `overlay.yaml`, `focus.yaml` | budget definitions: contributors, priors, sensitivities, requirements |
| `euvds/budgets/budget_fidelity.py`, `fidelity_overrides.yaml` | fidelity budget built from the register; prior widths, groups, overrides, published references |
| `euvds/budgets/build_fidelity.py`, `fidelity_boxes.csv` | bounding boxes of the 228 objects, read from the exported .glb |
| `euvds/budgets/budget_plots.py` | figures |
| `euvds/budgets/verify_budgets.py` | self-checks |
| `euvds/budgets/results/` | the delivered results: one `.txt`, `.json`, `.png` and `_contributors.csv` per budget |
| `euvds/budgets/ERROR_BUDGETS.md` | this file |

## 3. Method

A budget is a forward model plus a prior on each input. Every contributor has an id, a class
(random, systematic, drift), a prior, a sensitivity and the register objects it belongs to.

- **Sensitivities** are either written down (overlay, focus) or computed as central finite
  differences of the forward model (optical_path, fidelity).
- **Linear model**: root-sum-square with correlation groups, a sigma per class, and a
  first-order share of variance per contributor.
- **Monte Carlo**: 20,000 samples from the same priors with the same correlations; every
  reported interval comes from this run.
- **Requirement statistics**: rms, 95th percentile, probability, 97.5th or 2.5th percentile of
  the value.
- **Cross-budget link**: `from_budget: optical_path:beam_angle_to_pob:dev_sigma` uses the
  illumination angle error of the optical-path budget as an input of the overlay budget.
- **References**: model value against a published value, with a z-score against the model's
  own sigma.

## 4. Results

### 4.1 optical_path

What moves the illumination beam at the reticle, and what limits the collected light.
29 contributors.

| Requirement | Limit | Monte Carlo | Verdict |
| --- | --- | --- | --- |
| REQ-ILL-ANGLE, beam angle to the POB axis (rms) | 10 urad | 6.59 urad | PASS |
| REQ-ILL-SPOT, spot position along the reticle (rms) | 25 um | 26.2 um | FAIL |
| REQ-ILL-INCIDENCE, largest incidence on the six mirrors (97.5th percentile) | 25 deg | 22.54 deg | PASS |
| REQ-SRC-ACCEPT, accepted source solid angle (2.5th percentile) | 1.8 sr | 1.856 sr | PASS |

- The spot error is dominated by the plasma height (56 % of the variance) and the condenser
  tilt (14 %). The collector magnifies a plasma shift by 14.2 at the intermediate focus, and
  the beam then travels 5.9 m to the reticle.
- The accepted solid angle is set by the collector clear radius (74 %) and the condenser
  radius (26 %).
- First-order and Monte Carlo results agree to better than 1 % (angle 6.566 against
  6.590 urad, spot 26.16 against 26.21 um).

Sensitivities that follow from the geometry (finite differences of the trace):

| Input | Beam angle | Spot at the reticle |
| --- | --- | --- |
| Tilt of any of the six mirrors by d | 2d, sign alternating | 2d x remaining path: 1.5 to 9.7 m/rad |
| Translation of the condenser (IL1) in z | -0.95 rad/m | -5.57 m/m |
| Translation of IL2 to IL6 | 0 | 0.01 to 0.77 m/m (component along the reticle) |
| Intermediate focus z | +0.95 rad/m | +4.61 m/m |
| Plasma z (magnified 14.2x by the collector) | +13.5 rad/m | +65.5 m/m |
| Thermal expansion of the vessel | 0.46 rad per unit | 2.72 m per unit |

**Correction to the worked example given earlier.** There, every mirror was treated alike. On
the real geometry the condenser differs from the other five mirrors: the chief ray leaves the
intermediate focus towards the centre of the condenser, so moving the condenser steers the
beam exactly like moving the intermediate focus (-0.95 rad/m in z) and moves the spot by 5.6
times the shift. The other five mirrors only shift the hit point; the angle is unchanged and
the spot moves by the component of the shift along the reticle.

### 4.2 overlay and focus

| Budget | Requirement | Limit | Monte Carlo | Verdict |
| --- | --- | --- | --- | --- |
| overlay | 3 sigma at the wafer | 0.90 nm | 1.02 nm | FAIL |
| focus | 3 sigma defocus at the wafer | 60 nm | 70.1 nm | FAIL |

- Overlay: reticle stage x/y (0.150 nm), wafer alignment (0.150 nm), lens distortion
  (0.130 nm) and wafer stage x/y (0.120 nm) carry 66 % of the variance.
- Focus: wafer flatness (15 nm), lens focus drift (10 nm), wafer stage z (8 nm) and lens
  heating (8 nm) carry 83 % of the variance.
- The reticle height and flatness terms are shared between the two budgets: sin(6 deg)/4 =
  0.0261 in overlay, 1/16 = 0.0625 in focus.
- The illumination angle error from `optical_path` (6.59 urad) enters overlay as a
  telecentricity error times a 3 nm reticle height residual; its effect is 5e-6 nm, far below
  every other term.

The overlay limit is the 0.9 nm matched-machine overlay of the NXE:3800E, taken from a
secondary source citing ASML's 2024 annual report and not re-verified on asml.com. It is a
tool-to-tool figure, so it is conservative for a single machine. The focus limit is
hypothetical: 60 nm, about one Rayleigh depth of focus at NA 0.33.

Because the priors are illustrative, the two FAIL verdicts say nothing about a real machine.
They show that the structure of the budget gives totals of the right order for a 0.33 NA tool
(about 1 nm overlay, tens of nm focus), which is a sanity check on the structure, not a
validation.

**The gate stays open by decision.**  On 2026-12-05 the three failing requirements were left as
they are and documented; the design point meets 3 of its 6 requirements and is consistent with
8 of 8 published references.  `docs/DESIGN_GATE_INVESTIGATION.md`, section 6, gives the basis
of each limit and what would close each shortfall:

| requirement | value | limit | margin | basis of the limit | what closes it |
| --- | --- | --- | --- | --- | --- |
| REQ-ILL-SPOT | 26.21 um rms | 25 um | -4.9 % | hypothetical (REQ-044) | PLASMA_DZ from sigma 19.65 to 18.01 um (x 0.916) alone, or every contributor x 0.954 |
| REQ-OVL-3SIGMA | 1.020 nm | 0.900 nm | -13.4 % | 0.9 nm matched-machine overlay of the NXE:3800E, secondary source, divided by three | no single contributor: RET_XY_POS and WAFER_ALIGN together, or every contributor x 0.882 |
| REQ-FOCUS-3SIGMA | 70.12 nm | 60 nm | -16.9 % | hypothetical (REQ-045): one Rayleigh depth of focus | WAFER_FLATNESS from sigma 15 to 8.93 nm (x 0.595) alone, or every contributor x 0.856 |

`python3 run_all.py whatif` applies the four tightenings that close all three (sigma x 0.5 on the
plasma position, the wafer alignment, the reticle stage position and the wafer flatness) and
reports how robust the closure is: the closed point passes on 5 of 13 perturbed prior draws.
Those values are illustrative priors, not measurements, and the gate is not closed with them.

### 4.3 model_fidelity

1374 contributors: six per register object (size and position per axis) plus six for the
enclosure, which moves and scales as one structure.

Machine envelope, clean-room part only (no environment, drawn beams or sub-fab laser):

| Axis | Drawn | 5-95 % interval |
| --- | --- | --- |
| x (length) | 7.640 m | 7.60 to 7.89 m |
| y (depth) | 5.230 m | 5.18 to 5.45 m |
| z (height) | 5.770 m | 5.63 to 5.93 m |

- The widest subsystem intervals are the illuminator (+2 to +31 % along y) and the wafer
  stage (-14 to +20 % along z).
- Illuminator layout: path length 5.87 +- 0.11 m; largest incidence 22.5 deg drawn, 22.6 to
  23.7 deg; beam angle to the POB axis 12.0 deg drawn, 10.9 to 13.1 deg.
- The drawn chief ray still lands on all six mirrors in 15.7 % of the draws. A real
  illuminator is re-optimised for its actual mirror positions, so this measures how tightly
  the reconstruction is constrained; it does not say the machine is misaligned.
- Collector solid angle: 3.14 sr drawn, 2.1 to 4.3 sr.

Documented references:

| Quantity | Published | Model | Deviation | z | Verdict |
| --- | --- | --- | --- | --- | --- |
| reticle to M1 | 1.36962 m | 1.370 m | +0.38 mm | +0.4 | consistent |
| M1 to M2 | 0.84267 m | 0.842669 m | 3.3e-13 mm | +0.0 | consistent |
| M1 radius of curvature | 1.56539 m | 1.565 m | -0.4 mm | - | consistent |
| M2 radius of curvature | 15.7032 m | 15.703 m | -0.2 mm | - | consistent |
| reticle size | 0.1524 m | 0.1524 m | 0 | - | consistent |
| wafer diameter | 0.300 m | 0.300 m | 0 | - | consistent |
| chief ray angle at the reticle | 6.000 deg | 5.997 deg | -0.003 deg | -0.01 | consistent |
| collector solid angle (maximum) | 5.5 sr | 3.14 sr | -2.36 sr | - | consistent (one-sided) |

The M1 and M2 distances and radii come from Table 4 (embodiment 2) of Zeiss patent
US 7,973,908 B2, an NA 0.25 design; its distances are measured between the mirror vertices
along the optical axis, and the model is measured the same way.  The other sources are listed
in `euvds/model/MODEL_NOTES.md`.

## 5. Findings

1. **M1 to M2 now matches the patent value** (0.842669 m against 0.842669 m; z = +0.0 against a
   model sigma of 1.4 mm), and the reticle-to-M1 distance is consistent (+0.38 mm). Until
   2026-12-06 the model was 14.7 mm short, for two reasons: M2 was drawn at z = 2.860 m, 12.7 mm
   below the patent's vertex distance, and the metric measured between the two points where the
   chief ray meets the mirrors, 2.0 mm less than the vertex distance the patent defines. Both
   were corrected after the design-gate investigation (`docs/DESIGN_GATE_INVESTIGATION.md`):
   `euvds/model/params.py` puts M2 at z = 2.872669 m, the metric measures vertex to vertex, and
   the model, the six renders and the four budgets were regenerated.
2. **The condenser is not like the other five illuminator mirrors** (section 4.1).
3. **The enclosure dominates the envelope uncertainty**: 70 % of the length variance and 95 %
   of the height variance, because most enclosure parts are speculative and it is modelled as
   one structure.
4. **The illuminator layout is the least constrained part of the reconstruction**: under the
   position priors the drawn chief ray misses at least one mirror in 84 % of the draws.

## 6. What is real and what is hypothetical

- **From the model or from geometry**: the layout in `euvds/model/params.py`, the forward models, every
  sensitivity computed by finite differences, the magnification and tilt factors (1/4, 1/16,
  sin(6 deg)/4), the bounding boxes.
- **Published**: the eight reference values; the 0.9 nm overlay figure (secondary source).
- **Hypothetical**: every prior width in `optical_path`, `overlay` and `focus`; all requirement
  limits except the overlay figure; the fidelity prior widths by confidence class.

## 7. Limits

- The first-order model is checked against a Monte Carlo run of the same forward model, not
  against measurements.
- `optical_path` traces one chief ray: no field, no pupil, no aberrations, no mirror figure
  errors. The overlay and focus budgets are wafer-level sums with no spatial structure across
  the field.
- The fidelity budget moves and scales the parts that exist; it cannot account for parts that
  are missing or for a wrong topology.
- Requirements are single numbers. A real overlay budget is split into field-to-field,
  wafer-to-wafer and lot-to-lot terms.

## 8. Verification

`python3 euvds/budgets/verify_budgets.py` runs 44 checks and prints "0 check(s) failed":

- mirror tilt rotates the beam by exactly 2; translation of IL2 to IL6 leaves the angle
  unchanged; the condenser behaves as described in section 4.1;
- first-order against Monte Carlo for three metrics; variance shares sum to 1; the same seed
  reproduces the run;
- the cross-budget link; root-sum-square against Monte Carlo; the sensitivities sin(6 deg)/4
  and 1/16; the overlay limit;
- every object named by a budget exists in the uncertainty register;
- contributor count; the envelope intervals bracket the drawn values; all eight references;
  the M1-to-M2 distance against the patent (vertex to vertex);
- the three samplers.
