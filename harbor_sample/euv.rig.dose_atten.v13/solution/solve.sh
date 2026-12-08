#!/bin/bash
# Reference solution of euv.rig.dose_atten.v13: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "config": {
    "optical_density": 1.21
  }
}
EUVDS_ANSWER
