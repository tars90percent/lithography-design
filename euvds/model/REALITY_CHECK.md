# Reality check: the model against published values

What the published figures say, what the model does with them, and where the two differ.
Every figure carries its source id (euvds/knowledge/sources.yaml) and how far it was verified in
the session that built the knowledge base:

- **page-opened** - the page was fetched and read;
- **search-index-text** - the text as returned by the search tool, the page was not opened;
- **snippet-only** - only the search snippet was seen;
- **inference** - no source, derived here.

Nothing in the model is ASML data.  The priors of the three error budgets are hypothetical,
and so is every limit of the optical path budget.

## 1. Hand calculations behind the knowledge base

| # | check | arithmetic | result | source |
|---|---|---|---|---|
| 1 | Ten Mo/Si reflections at 67 % peak reflectivity | 0.67^10 | 1.82 % | REQ-038 (S5, paper, search-index-text) |
| 2 | 250 W at the intermediate focus after the mirrors | 250 W x 1.82 % | 4.6 W | REQ-026 (S6, page-opened), REQ-027 (S3, page-opened) |
| 3 | 200 W at the focus (100 wph, 60 % duty) after the mirrors | 200 W x 1.82 % | 3.6 W, of which the same source asks for more than 0.55 W at the wafer (15 %) | REQ-023 (S6, page-opened), FM-020 (S7, search-index-text) |
| 4 | Drive laser for 200 W at 5 % conversion | 200 W / 0.05 | 4 kW - the source says "more than 20 kW" and "about 40 kW average"; the three figures are not consistent | REQ-024, REQ-025, REQ-033 (S6, page-opened) |
| 5 | Photons at 30 mJ/cm2 | 3e-16 J/nm2 / (91.84 eV x 1.602e-19 J) | 20.4 photons per nm2 | REQ-043 (S7, search-index-text) |
| 6 | Rayleigh depth of focus at NA 0.33 | 0.5 x 13.5 nm / 0.33^2 | 62.0 nm; the focus budget's limit is 60 nm (3 sigma) | REQ-045 (inference) |
| 7 | Overlay limit | 0.9 nm matched-machine (3 sigma) / 3 | 0.3 nm rms | REQ-010 (S16, search-index-text), REQ-046 (inference) |
| 8 | Field size | 26 x 33 mm at the wafer x 4 | 104 x 132 mm on the reticle | REQ-040 (S7, search-index-text) |
| 9 | Resolution 13 nm at NA 0.33 | 13 nm x 0.33 / 13.5 nm | k1 = 0.32 | REQ-001 (S1, page-opened) |
| 10 | Collector solid angle of the model | 2 pi (1 - cos 60 deg) | 3.141 sr; a sample collector of 5.5 sr is shown and "about 2 pi sr" is said to be usable | REQ-037 (S5, search-index-text) |
| 11 | Droplet stability of 2 um (3 sigma) at the intermediate focus | 2 um x 14.2 (model), 2 um x 201.7 (ideal ellipsoid, axial) | 28 um, 403 um | REQ-030 (S5, search-index-text), SIM-005 (inference) |
| 12 | Collector lifetime | 1.0e11 pulses / 50 kHz, 3.5e10 pulses / 50 kHz | 23.1 days, 8.1 days of continuous firing | REQ-034 (S5), REQ-036 (S11), both search-index-text |

Row 4 is the one inconsistency inside a single source: 200 W at 5 % conversion needs 4 kW of
drive laser, not 20 kW or 40 kW.  At 40 kW and 5 % the plasma would radiate 2 kW of EUV, of
which 250 W at the intermediate focus would be 12.5 %.  The order of magnitude is plausible;
the figures are not.

## 2. What the model takes from the sources

| quantity | model | published | verdict |
|---|---|---|---|
| Wavelength | 13.5 nm | 13.5 nm within a 2 % bandwidth (REQ-028, S5) | consistent |
| Reduction | 4x | 26 x 33 mm at the wafer, 104 x 132 mm on the reticle (REQ-040) | consistent |
| Overlay limit | 0.3 nm rms | 0.9 nm matched-machine 3 sigma (REQ-010) | consistent by construction; a tool-to-tool figure divided by three is a modelling choice |
| Focus limit | 60 nm 3 sigma | depth of focus 62 nm at NA 0.33 (inference) | consistent by construction |
| Collector solid angle | 3.141 sr | 5.5 sr sample, about 2 pi sr usable (REQ-037) | a design choice of the model; the 1.8 sr acceptance limit is scaled to it |
| Accepted fraction | 60.2 % (geometric) | no figure; the physical statement is that the etendue limits what the scanner can accept (FM-017, snippet-only) | unsourced number |
| Mirror reflectivity | absent | 67 % peak (REQ-038) | the model overstates the light that reaches the reticle |
| Largest incidence angle | 22.54 deg | no source for the 25 deg limit (REQ-044, inference) | hypothetical limit |
| Reticle incidence | 6 deg | no source opened (REQ-048, inference) | model design value |
| Illuminator limits (spot 25 um rms, angle 10 urad rms, accepted 1.8 sr) | as in the budget | none published | hypothetical (REQ-044) |
| Priors of the three budgets | as in the budget files | none published | hypothetical (SIM-009) |

## 3. Where the model is known to differ from a real machine

The knowledge base lists 22 residuals (SIM-001 to SIM-022, rendered in euvds/knowledge/KNOWLEDGE_BASE.md).
The ones that change conclusions:

- **One chief ray, not a cone** (SIM-001).  A tilt of the condenser and a vertical shift of
  the intermediate focus are indistinguishable in the model (RULE-006); with a cone the
  footprint on the condenser would move differently.
- **Axial magnification of the plasma** (SIM-005).  The model uses 14.2 in both directions;
  an ideal ellipsoid gives 201.7 along the axis, so an axial plasma shift moves the focus
  about 14 times further than the model says.
- **Collector obscuration** (SIM-003).  The drip hole removes 0.8 % (5 deg) to 3.0 % (10 deg)
  of the collected light.
- **No reflectivity, no dose in mJ/cm2** (SIM-002, SIM-012, SIM-013).  The dose channel of
  the model is a relative geometric quantity.
- **Two dimensions** (SIM-019).  Half of the alignment degrees of freedom are missing.
- **No stage dynamics, no vibration** (SIM-016, SIM-022).  Stage errors are static offsets.
- **Uniform thermal expansion** (SIM-006).  Real deformation is non-uniform and time
  dependent.
- **Collector degradation as geometry** (SIM-017).  Real degradation is a nanometre-scale
  change of the multilayer and of the figure (FM-016, 3 nm).

## 4. What the model gets right

The relations that follow from geometry are checked numerically (euvds/budgets/verify_budgets.py,
euvds/gym/verify_gym.py): a mirror tilt turns the beam by twice the angle, a flat-mirror shift
leaves the angle unchanged, the spot moves by twice the tilt times the lever arm, the
accepted solid angle is the collector's times the condenser's acceptance, the reticle error
is divided by 4 laterally and by 16 axially at the wafer.  The residual between the
first-order budgets and the Monte Carlo of the engine is below 3 % for every metric
(euvds/budgets/verify_budgets.py).
