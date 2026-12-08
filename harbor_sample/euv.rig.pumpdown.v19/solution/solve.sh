#!/bin/bash
# Reference solution of euv.rig.pumpdown.v19: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "config": {
    "pump_fraction": 0.514
  }
}
EUVDS_ANSWER
