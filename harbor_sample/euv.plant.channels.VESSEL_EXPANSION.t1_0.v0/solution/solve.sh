#!/bin/bash
# Reference solution of euv.plant.channels.VESSEL_EXPANSION.t1_0.v0: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "channels": [
    "spot",
    "angle",
    "lat2",
    "lat3",
    "lat4",
    "lat5",
    "lat6"
  ]
}
EUVDS_ANSWER
