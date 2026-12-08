#!/bin/bash
# Reference solution of euv.rig.mirror_null.v30: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "config": {
    "tilt_x_urad": 187.3,
    "tilt_y_urad": -168.5
  }
}
EUVDS_ANSWER
