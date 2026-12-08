#!/bin/bash
# Reference solution of euv.rig.heater_trim.v1: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "config": {
    "heater_W": 2.95
  }
}
EUVDS_ANSWER
