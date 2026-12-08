# Reality check: the training environment against published values

What in the gym comes from physics or from the budget files, what is a hypothetical number,
and where the two differ.  Source ids are those of euvds/knowledge/sources.yaml; the verification
level of each source is in euvds/model/REALITY_CHECK.md and in the knowledge base.

## 1. What is real

- **The forward model.**  The plant is euvds.budgets.budget_models.optical_path: the same trace the
  optical path budget uses.  Its geometry relations (RULE-001 to RULE-015) are checked
  numerically in euvds/gym/verify_gym.py.
- **The budget files.**  A healthy machine's residual errors are drawn from the optical path
  budget's effective priors.  The numbers in the review documents (contributions, shares of
  variance) are computed by the budget engine.  The budget task's surrogate agrees with the
  engine's Monte Carlo to within 1 % on every requirement, for the raw tolerances and for the
  oracle's package set.
- **The reward.**  Every reward is computed by the plant or by the budget engine from the true
  state; no learned critic is involved.

## 2. What is hypothetical

| quantity | gym | published | verdict |
|---|---|---|---|
| Sensor noise: spot 0.5 um, angle 0.5 urad, landing positions 1 um, focus 0.5 um, solid angles 0.003 sr, reticle incidence 20 urad | 0.8 %, 3.3 % and 7.9 % of the production limits for spot, angle and dose | stage metrology is far finer (0.25 nm wafer positioning, REQ-017; 60 pm sensors, REQ-018); no published figure for an illuminator beam sensor was found | chosen so that the fault classes are identifiable (SIM-007) |
| Fault magnitudes: tilts 20 to 200 urad, mirror shifts 30 to 200 um, vessel expansion 10 to 50 ppm, focus shift 20 to 200 um, reticle shift 20 to 100 um, reticle tilt 100 to 500 urad, collector and condenser radius 1 to 4 mm, sensor bias 5 to 50 urad and 10 to 100 um | see euvds/gym/plant.py | the budget's own residual after alignment is 1 urad and 1 um (hypothetical); the only sourced scale is the droplet stability of 2 um (3 sigma), REQ-030 | illustrative (SIM-020); 2 um x 14.2 = 28 um at the focus falls inside the focus-shift class |
| Production limits: spot +-60 um, angle +-15 urad, dose +-2 % | | dose error below 0.5 % for 50 kHz sources (REQ-031, paper, search-index-text); no published limit for the spot at the reticle (60 um is 0.05 % of the 132 mm field); the angle limit is close to the optical path budget's own 10 urad rms | hypothetical; the dose window is four times wider than the published figure (SIM-014) |
| Collector drift: the rim radius starts 2 to 10 mm above nominal and grows 0.15 to 0.45 mm per lot, 1.64 % of the accepted light per mm | a new collector is needed after 2 to 60 lots | replacement every 30 to 40 billion pulses (REQ-036, secondary, search-index-text, low confidence), about 2500 lots of 25 wafers at 195 wafers per hour and 60 % duty; 100 billion pulses demonstrated (REQ-034), about 7200 lots | two to three orders of magnitude faster than published, so that maintenance happens inside an episode (SIM-017) |
| Thermal drift: mirror tilts random-walk by 1.2 urad (condenser) and 0.8 urad (others) per lot, positions by 0.5 um, the vessel expands 0.2 to 0.6 ppm per lot | without control 39 % of the machines are in spec after the first lot and 17 % after forty | mirror heating is actively corrected (FM-006); no drift rate is published | hypothetical (SIM-010) |
| Plasma drift: 0.05 um random walk per lot, jumps of 0.3 to 1.2 um in 6 % of the lots | at the focus 14.2 times larger | droplet stability 2 um (3 sigma), REQ-030 | the jumps are of the order of the published stability |
| Dose actuator: a scalar gain of up to +30 %, cost 2 (p - 1)^2 per lot | | dose is set by the pulse energy and the exposure time, and the cost is lost throughput (SIM-018) | hypothetical |
| Maintenance: costs two lots | | no published duration of a collector swap was found; the collector is a consumable and the proposed metric is the useful energy between maintenance events (FM-015) | hypothetical and cheap: the gym maintains more often than a real machine could |
| Actuators and their ranges | tilts +-500 urad, shifts +-500 um, plasma +-50 um | none published | hypothetical (SIM-021) |
| Scan costs, package costs, reward weights | see euvds/gym/README.md | none | design choices |

## 3. Residuals of the simulation that matter here

| id | residual | consequence for the gym |
|---|---|---|
| SIM-001 | one chief ray, not a cone | a condenser tilt and a vertical focus shift are the same in the beam channels (RULE-006); only the focus sensor tells them apart |
| SIM-005 | axial plasma magnification 14.2 instead of 201.7 | an axial plasma shift moves the focus about 14 times less than an ideal ellipsoid would |
| SIM-006 | uniform thermal expansion | the vessel fault is one scalar; real deformation has many modes |
| SIM-007 | fixed, independent sensor noise | the gym cannot separate a noisy machine from a noisy sensor |
| SIM-008 | landing positions are chief-ray positions | the first mirror's channel is identically zero (RULE-007) |
| SIM-010 | abstract time axis | a step is a lot; real drift has thermal time constants of hours |
| SIM-011 | no overlay or focus at the wafer in the plant | a reticle height error is nearly silent in the plant (RULE-008) and is not a fault class |
| SIM-016 | no stage dynamics | stage faults are static offsets, repairs are instantaneous |
| SIM-017 | collector degradation as geometry | the dose loss per pulse is understated; what a condenser move can recover is overstated |
| SIM-019 | two dimensions | half of the alignment degrees of freedom are missing, so some signatures are cleaner than they would be |
| SIM-022 | no stochastic faults | no vibration, no pulse-to-pulse dose error |

## 4. What the gym does not train

- telling a noisy machine from a noisy sensor (SIM-022);
- three-dimensional alignment (SIM-019) and stage dynamics (SIM-016);
- sensor drift and cross-talk (SIM-007);
- cone effects: footprint clipping, illumination uniformity, pupil effects (SIM-001);
- wafer-level overlay and focus (SIM-011);
- anything that depends on dose in mJ/cm2 or on mirror reflectivity (SIM-002, SIM-013).

## 5. How to read the results

The numbers in euvds/gym/results/RESULTS.md say whether each task can be learned from the reward
and the observations, and how far a simple learner gets against a greedy heuristic and an
oracle.  They say nothing about how a real machine behaves: the tasks are built on a model
whose residuals are listed above, and on hypothetical numbers.
