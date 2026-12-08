#!/bin/bash
# Reference solution of euv.plant.separability.IL2_TILT.IL6_DZ.min: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "sigma": 7.945499488068473
}
EUVDS_ANSWER
