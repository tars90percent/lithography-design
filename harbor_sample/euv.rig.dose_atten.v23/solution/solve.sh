#!/bin/bash
# Reference solution of euv.rig.dose_atten.v23: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "config": {
    "optical_density": 2.21
  }
}
EUVDS_ANSWER
