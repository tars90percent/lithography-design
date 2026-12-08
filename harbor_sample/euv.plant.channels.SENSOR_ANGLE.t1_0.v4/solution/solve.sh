#!/bin/bash
# Reference solution of euv.plant.channels.SENSOR_ANGLE.t1_0.v4: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "channels": [
    "angle"
  ]
}
EUVDS_ANSWER
