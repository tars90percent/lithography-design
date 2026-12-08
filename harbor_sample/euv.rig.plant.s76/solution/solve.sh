#!/bin/bash
# Reference solution of euv.rig.plant.s76: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "config": {
    "C0_DISTANCE": -7.67634e-05,
    "COL_R": -0.0005,
    "IF_ALIGN_DZ": 1.33511e-06,
    "PLASMA_DZ": 1.89642e-05,
    "RETICLE_DX": 1.13407e-06,
    "RETICLE_DZ": -1.19134e-07,
    "RETICLE_TILT": -3.13043e-16,
    "VESSEL_EXPANSION": 5.67813e-08,
    "dr_IL1": 0.000403008,
    "dx_IL1": 3.33869e-07,
    "dx_IL2": -8.7008e-07,
    "dx_IL3": -5.54867e-07,
    "dx_IL4": 1.37344e-07,
    "dx_IL5": -1.70235e-07,
    "dx_IL6": 8.56439e-09,
    "dz_IL1": -2.44771e-07,
    "dz_IL2": -8.39663e-08,
    "dz_IL3": -6.74926e-07,
    "dz_IL4": 2.93613e-07,
    "dz_IL5": -8.17416e-07,
    "dz_IL6": 4.29381e-07,
    "tilt_IL1": 2.80373e-06,
    "tilt_IL2": -4.53296e-06,
    "tilt_IL3": 7.5254e-06,
    "tilt_IL4": -9.16527e-06,
    "tilt_IL5": 1.14203e-05,
    "tilt_IL6": -1.21098e-05
  }
}
EUVDS_ANSWER
