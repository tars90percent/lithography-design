# The EUV gym

A training environment on top of the error budgets of the EUV scanner model.  The optical
path budget becomes a machine that can fail: a hidden state, the nonlinear forward model of
the illuminator, twelve noisy sensors and thirty fault classes.  Five task families -
diagnosis, experiment design, budget closure, production drift and design review - are
scored by the plant or by the budget engine, so every reward is verifiable.  A curriculum
runs from one mirror to the whole machine; four baselines and one learner are evaluated on
held-out seeds.

Nothing here is ASML data.  The priors, the fault magnitudes, the sensor noises and the
production limits are hypothetical; `euvds/gym/REALITY_CHECK.md` says which numbers are published
and which are not.

## Run it

    cd euv_design_system                  # the project root; every command below is run from there
    python3 euvds/gym/verify_gym.py       # self-checks, about a minute
    python3 euvds/gym/run_gym.py          # train, evaluate, write euvds/gym/results (about three minutes)
    python3 euvds/gym/run_gym.py --quick  # smoke test, about 40 s

Python 3 with numpy and PyYAML.  No Blender.

## The machine

The hidden state of a machine is the sum of four things: its own residual errors, drawn from
the effective priors of the optical path budget (the delivered budget); the fault offsets;
the actuator positions; and the sensor biases.  The forward model is
`euvds.budgets.budget_models.optical_path`, the same trace the budget uses, over the 29 parameters of the
budget; a rigid rotation of the vessel is expanded into a shift and a tilt of every mirror.

Twelve sensors, three of them free:

| sensor | scan | noise |
|---|---|---|
| spot position at the reticle | free | 0.5 um |
| beam angle to the projection optics | free | 0.5 urad |
| accepted source solid angle (the dose channel) | free | 0.003 sr |
| landing position on mirrors 2 to 6 | lat | 1 um |
| intermediate focus, along and across the beam | if | 0.5 um |
| collector solid angle | src | 0.003 sr |
| incidence angle on the reticle | ret | 20 urad |

The agents work on the difference between a reading after the fault and a reading before
it, whose noise is sqrt(2) times the sensor noise.

Thirty fault classes:

| classes | element | magnitude | in the nominal model | repair |
|---|---|---|---|---|
| IL1_TILT to IL6_TILT | the six illuminator mirrors | 20 to 200 urad | yes | actuate |
| IL1_DX, IL1_DZ to IL6_DX, IL6_DZ | the six mirrors | 30 to 200 um | yes | actuate |
| VESSEL_EXPANSION | illuminator vessel | 10 to 50 ppm | yes | reset |
| VESSEL_ROTATION | illuminator vessel | 20 to 200 urad | no | reset |
| IF_DX, IF_DZ | intermediate focus | 20 to 200 um | yes | actuate |
| RET_DX | reticle | 20 to 100 um | yes | actuate |
| RET_TILT | reticle | 100 to 500 urad | yes | actuate |
| COL_R | collector | +1 to +4 mm of rim radius (less light) | yes | replace |
| C0_DR | condenser | -1 to -4 mm of clear radius | yes | replace |
| SENSOR_ANGLE | angle sensor | 5 to 50 urad | no | recalibrate |
| SENSOR_LAT3 to SENSOR_LAT5 | landing sensors | 10 to 100 um | no | recalibrate |

Five classes are outside the engineer's nominal model, so that a learner meets fault modes
the model does not contain.  The diagnosis reward applies the repair the answer implies and
measures what it removes: 0.6 x share of the fault's signature removed + 0.4 x root cause
(right class 1.0, right element but wrong class 0.5).  An episode without a fault scores 1
for an empty answer.

## The five task families

| task | level | what the agent sees | what it does | reward |
|---|---|---|---|---|
| diagnose | component | baseline and reading of all twelve sensors, 18 classes on one mirror, one fault | one (class, magnitude) | 0.6 outcome + 0.4 root cause |
| diagnose | machine | the same with 30 classes, one or two faults, 10 % false alarms | one or two (class, magnitude) | the same |
| experiment | subsystem | the three free sensors, 30 classes, 10 % false alarms; a scan costs 1, at most three | scan, or submit a diagnosis | diagnosis reward - 0.08 x scans |
| budget | subsystem | the optical path budget from its raw tolerances: 4 requirements, 29 contributors, 16 packages | a subset of the packages | 1 if all pass + 0.5 x min margin (cap 0.25) + 0.25 x mean margin (cap 0.30) - 0.02 x cost |
| budget | machine | optical path, overlay and focus: 6 requirements, 53 contributors, 23 packages | the same | the same |
| production | machine | 64 machines for 40 lots: spot, angle, dose, power, actuator positions | three actuator moves, the power, a maintenance call | +1 in spec, -0.002 per actuator moved, -2 (power - 1)^2, -2 per maintenance |
| review | component | one budget document of 6 to 8 rows | (row, defect type) flags | (hits - false alarms) / planted; half a hit for the right row with the wrong type |
| review | machine | three documents, one defect in each | the same | the same |

**Diagnosis** is one set of measurements and one answer.  At machine level two faults on
different elements occur in 40 % of the episodes.

**Experiment design** starts from an alarm and the three production sensors.  Everything
else has to be bought: the landing positions on the mirrors, the intermediate focus, the
collector solid angle, the incidence angle on the reticle.  The episode ends when the agent
submits a diagnosis.

**Budget closure** starts from the raw tolerances of the budget files, nothing calibrated.
The menu holds calibrations (raw tolerance to calibrated residual), tighter tolerances
(sigma x 0.5) and two layout changes (condenser closer to the focus, deeper collector cap).
The re-evaluation uses a first-order surrogate of the budget engine - the same linearised
sensitivities the engine uses for its ranking, with normal quantiles for the percentile
requirements - and `euvds/gym/verify_gym.py` checks it against the engine's Monte Carlo.  Seed 0 is
the delivered budget; every other seed perturbs each prior by a log-normal factor (sigma
0.20).  The same budget files as delivered, with the calibratable contributors at their
residual, still fail three requirements: the spot (26.2 um against 25 um), the overlay
(1.02 nm against 0.9 nm, 3 sigma) and the focus (70.1 nm against 60 nm, 3 sigma).

**Production** runs 64 machines in parallel for 40 lots under seven drift scenarios (thermal,
plasma, collector and their combinations).  Mirror tilts and positions random-walk, the
vessel expands, the plasma jumps, and the collector erodes: its rim radius grows, the
accepted light falls by 1.64 % per millimetre, and the power has to rise to hold the dose.
Maintenance replaces the collector and resets the power.

**Design review** generates a budget document from the real budget files - the
contributions and the shares of variance are computed by the engine - and plants one of
eight defects: a prior in the wrong unit, a share that does not follow from the
contribution, a double count, a limit that is not the limit of the requirement it cites, a
total that is not the root-sum-square of the table, an evidence claim the row does not
support, a correlation the budget does not assume, a link to a requirement that is not in
the document.

## Agents

Baselines:

- **Random** guesses.
- **Greedy** is the heuristic an engineer would try first: the nominal fault dictionary over
  the known classes, the scans in a fixed order, packages added greedily, the single best
  actuator per step, the rule-based review checklist.
- **Ideal observer** is a Bayesian observer with the nominal physics.  Its hypotheses are no
  fault, one fault on a nine-point magnitude grid and, at machine level, two faults; the
  decision profiles the magnitude out.  In the experiment task it buys the scan that reduces
  the Bhattacharyya bound on the pairwise error the most, if the reduction exceeds a tuned
  threshold.
- **Oracle** reads the hidden state: the true faults, the exhaustive search over package
  subsets, least-squares control with a tuned maintenance threshold, the planted defects.

The learner:

- **Diagnoser** learns the fault dictionary from the post-mortem of every episode (the
  regression of the measured deviation on the magnitude), learns the level below which a
  machine counts as quiet from the episodes without a fault, and fits a pair of faults at
  machine level.
- **Scan policy**: the cross-entropy method over 17 features and 5 actions.
- **Budget policy**: the cross-entropy method over 7 features per package, one policy per
  level.  The features include what the greedy heuristic does with the package.
- **Production controller**: it identifies the response of the spot and the angle to its
  three actuators by probing - ordinary least squares on its own moves, shared by all
  machines - until the standard error of the predicted response is below 5 % of the spec,
  and then controls by least squares.  The maintenance threshold and the deadband are tuned
  on training seeds.  A linear policy trained by the cross-entropy method on the reward alone
  was tried first and failed (see `euvds/gym/linear_policy_experiment.py`).
- **Review classifier**: one binary logistic detector per defect type on 14 row features,
  trained online with class balancing.

## Curriculum

Eight stages, in this order: diagnose/component, experiment/subsystem, diagnose/machine,
budget/subsystem, budget/machine, production/machine, review/component, review/machine.
Training uses seeds from 1000, 2000, 3000, 4000 and 5000 upwards; evaluation uses seeds 1 to
300 for the episode tasks, 1 to 100 and 1 to 12 for the two budget levels (the exhaustive
oracle needs 4.4 s per machine-level instance) and four batches of 64 machines for
production.  The fault dictionary learned in the diagnosis stages is carried into the later
stages.  The learner is frozen on the evaluation seeds: no probing, no learning.

## Results

From `euvds/gym/results/RESULTS.md` (full run):

| stage | random | greedy | ideal | learner | oracle |
|---|---|---|---|---|---|
| diagnose/component | 0.085 | 0.995 | 0.995 | 0.995 | 1.000 |
| experiment/subsystem | -0.046 | 0.530 | 0.705 | 0.821 | 1.000 |
| diagnose/machine | 0.048 | 0.695 | 0.940 | 0.987 | 1.000 |
| budget/subsystem | -0.857 | 0.688 | - | 0.688 | 0.700 |
| budget/machine | -0.940 | 0.478 | - | 0.478 | 0.488 |
| production/machine | -1.80 | 11.35 | - | 36.83 | 37.44 |
| review/component | -0.572 | 1.000 | - | 0.960 | 1.000 |
| review/machine | -0.718 | 1.000 | - | 0.953 | 1.000 |

Production returns are over 40 lots; a policy that never touches the machine scores 9.35 on
the same batches.  At the delivered design point the oracle closes the optical path budget
with five packages (cost 18): calibrate the tilts, the positions, the focus and the plasma,
and halve the plasma stability.  At machine level it adds three wafer and reticle packages
(cost 26).

Figures in `euvds/gym/results/`: `learning_curves.png`, `baselines.png`, `production.png`,
`budget_closure.png`, `separability.png`.

## What the results say

- **Diagnosis is learnable from post-mortems.**  The dictionary learned from the episodes
  reaches 0.995 on one mirror and 0.987 on the whole machine, against 0.695 for the greedy
  heuristic with the nominal dictionary.  The gap is the five classes the nominal model does
  not contain and the pairs of faults.
- **Experiment design is learnable from the reward.**  The scan policy reaches 0.821 against
  0.530 for buying every scan and 0.705 for the ideal observer's myopic criterion; it learns
  to buy the scan that separates the classes the free sensors cannot.
- **Production is learnable by identification.**  The controller identifies the response
  matrix from 76 probes during its first training episode (return 27.0 in that episode, 37.2
  in the next) and then holds 97 % of the machines in spec, close to the oracle's 37.4.  The
  cross-entropy search over a linear policy did not learn the task (2.8 against 11.4 for
  greedy).
- **Budget closure is not improved on by the learner.**  It reproduces the greedy heuristic
  and the oracle is only 0.012 better: with this menu the greedy choice is nearly optimal.
- **Design review is learnable, and the checklist is already perfect.**  The rule-based
  reviewer scores 1.000 on these synthetic documents; the classifier approaches it from
  data (0.960 and 0.953).
- **Separability sets the difficulty.**  The closest pair of classes is 2.1 noise sigmas
  apart at the smallest magnitudes (a shift of relay mirror R1 against a bias of its landing
  sensor) and 5.1 sigmas at typical magnitudes.

## Files

| file (in `euvds/gym/`) | content |
|---|---|---|
| `plant.py` | the machine: hidden state, forward model, sensors, fault library, scoring |
| `tasks_diagnose.py`, `tasks_experiment.py`, `tasks_budget.py`, `tasks_production.py`, `tasks_review.py` | the five task families |
| `agents.py` | random, greedy, ideal observer, oracle, and the learners |
| `analysis.py` | fault separability and the per-class sensor table |
| `curriculum.py` | the stages, the training loops, the evaluation |
| `run_gym.py` | command line: train, evaluate, write results and figures |
| `verify_gym.py` | self-checks, including every design rule that names the gym |
| `linear_policy_experiment.py` | the abandoned linear production policy |
| `results/` | `RESULTS.md`, `results.json` and five figures |
| `REALITY_CHECK.md` | what is hypothetical, what is published, what is not trained |

## Limits

`euvds/gym/REALITY_CHECK.md` lists what is hypothetical and what the gym does not train.  The
short version: the geometry relations and the budget numbers are real, the fault
magnitudes, sensor noises, drift rates, production limits and costs are not; and the gym
does not train three-dimensional alignment, stage dynamics, noisy sensors, cone effects or
anything at the wafer.
