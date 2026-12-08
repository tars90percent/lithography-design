# Gym results

Produced by euvds/gym/run_gym.py in 167 s.  Every number is the mean reward on held-out seeds; SEM in brackets.  Nothing here is ASML data.

| stage | random | greedy | ideal | learner | oracle |
|---|---|---|---|---|---|
| diagnose/component | 0.085 (0.009) | 0.995 (0.000) | 0.995 (0.000) | 0.995 (0.000) | 1.000 (0.000) |
| experiment/subsystem | -0.046 (0.010) | 0.530 (0.022) | 0.705 (0.024) | 0.821 (0.018) | 1.000 (0.000) |
| diagnose/machine | 0.048 (0.008) | 0.695 (0.021) | 0.940 (0.013) | 0.987 (0.004) | 1.000 (0.000) |
| budget/subsystem | -0.857 (0.024) | 0.688 (0.003) | - | 0.688 (0.003) | 0.700 (0.002) |
| budget/machine | -0.940 (0.052) | 0.478 (0.016) | - | 0.478 (0.016) | 0.488 (0.016) |
| production/machine | -1.80 (0.04) | 11.35 (0.95) | - | 36.83 (0.18) | 37.44 (0.12) |
| review/component | -0.572 (0.030) | 1.000 (0.000) | - | 0.960 (0.011) | 1.000 (0.000) |
| review/machine | -0.718 (0.019) | 1.000 (0.000) | - | 0.953 (0.007) | 1.000 (0.000) |

## Budget closure from the raw tolerances (seed 0)

Seed 0 is the tolerances of the budget files with nothing calibrated; the other seeds perturb every prior by a log-normal factor (sigma 0.20).

| level | package set | cost | reward |
|---|---|---|---|
| subsystem | raw: (none) | 0 | -0.617 |
| subsystem | learner: CAL_TILT, CAL_POS, CAL_IF, CAL_PLASMA, TIGHT_PLASMA | 18 | 0.695 |
| subsystem | oracle: CAL_TILT, CAL_POS, CAL_IF, CAL_PLASMA, TIGHT_PLASMA | 18 | 0.695 |
| machine | raw: (none) | 0 | -0.591 |
| machine | learner: CAL_TILT, CAL_POS, CAL_IF, CAL_PLASMA, TIGHT_PLASMA, TIGHT_WAFER_STAGE, TIGHT_WAFER_ALIGN, TIGHT_WAFER_FLAT | 26 | 0.515 |
| machine | oracle: CAL_TILT, CAL_POS, CAL_IF, CAL_PLASMA, TIGHT_PLASMA, TIGHT_WAFER_ALIGN, TIGHT_RET_STAGE, TIGHT_WAFER_FLAT | 26 | 0.526 |

The same budget files as delivered (every calibratable contributor at its residual), through the engine's Monte Carlo with 20000 samples:

| requirement | stat | value | limit | pass |
|---|---|---|---|---|
| REQ-ILL-ANGLE | rms | 6.59 urad | 10 urad | yes |
| REQ-ILL-SPOT | rms | 26.2 um | 25 um | no |
| REQ-ILL-INCIDENCE | value_p975 | 22.5 deg | 25 deg | yes |
| REQ-SRC-ACCEPT | value_p025 | 1.86 sr | 1.8 sr | yes |
| REQ-OVL-3SIGMA | rms | 1.02 nm | 0.9 nm | no |
| REQ-FOCUS-3SIGMA | rms | 70.1 nm | 60 nm | no |

## Fault separability

Distance in noise sigmas of a difference reading between the best fits of two classes:

| sigma | class | against |
|---|---|---|
| 2.10 | IL4_DX | SENSOR_LAT4 |
| 2.48 | IL5_DX | SENSOR_LAT5 |
| 3.53 | IL6_TILT | RET_TILT |
| 3.54 | IL5_TILT | RET_TILT |
| 3.54 | IL4_TILT | RET_TILT |
| 3.54 | IL3_TILT | RET_TILT |
| 3.54 | IL2_TILT | RET_TILT |
| 3.54 | IL1_TILT | RET_TILT |

## Training

| stage | what | last |
|---|---|---|
| diagnose/component | mean reward of the last 50 training episodes | 0.996 |
| diagnose/machine | mean reward of the last 50 training episodes | 0.987 |
| review/component | mean reward of the last 50 training episodes | 0.960 |
| review/machine | mean reward of the last 50 training episodes | 0.920 |
| experiment/subsystem | elite mean of the last cross-entropy iteration | 0.809 |
| budget/subsystem | elite mean of the last cross-entropy iteration | 0.681 |
| budget/machine | elite mean of the last cross-entropy iteration | 0.485 |
| production/machine | mean return of the last 5 training episodes | 36.56 |

Oracle maintenance threshold: power needed > 1.22 before it calls for a new collector.
Ideal observer: it buys a scan when the bound on the pairwise error drops by more than 0.02.
Learner: maintenance when the power needed exceeds 1.22, deadband 0.3 of the spec; the response matrix was identified from 76 probes.

Figures: learning_curves.png, baselines.png, production.png, budget_closure.png, separability.png.
