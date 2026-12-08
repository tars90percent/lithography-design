#!/bin/bash
# Reference solution of euv.rig.plant.s14: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "config": {
    "C0_DISTANCE": -6.92147e-05,
    "COL_R": -0.0005,
    "IF_ALIGN_DZ": -1.71389e-07,
    "PLASMA_DZ": -2.43445e-06,
    "RETICLE_DX": 7.06535e-07,
    "RETICLE_DZ": -7.42212e-08,
    "RETICLE_TILT": -1.95029e-16,
    "VESSEL_EXPANSION": -4.44476e-07,
    "dr_IL1": 0.000363377,
    "dx_IL1": 2.08003e-07,
    "dx_IL2": -5.42067e-07,
    "dx_IL3": -3.45687e-07,
    "dx_IL4": 8.55663e-08,
    "dx_IL5": -1.06058e-07,
    "dx_IL6": 5.33569e-09,
    "dz_IL1": 8.50679e-07,
    "dz_IL2": -5.23117e-08,
    "dz_IL3": -4.20484e-07,
    "dz_IL4": 1.82923e-07,
    "dz_IL5": -5.09257e-07,
    "dz_IL6": 2.67508e-07,
    "tilt_IL1": -3.59916e-07,
    "tilt_IL2": -7.17408e-07,
    "tilt_IL3": 2.58172e-06,
    "tilt_IL4": -3.60338e-06,
    "tilt_IL5": 5.00828e-06,
    "tilt_IL6": -5.43785e-06
  }
}
EUVDS_ANSWER
