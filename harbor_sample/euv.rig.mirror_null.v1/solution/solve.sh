#!/bin/bash
# Reference solution of euv.rig.mirror_null.v1: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "config": {
    "tilt_x_urad": -287.0,
    "tilt_y_urad": -133.9
  }
}
EUVDS_ANSWER
