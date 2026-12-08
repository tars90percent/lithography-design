#!/bin/bash
# Reference solution of euv.plant.predict.C0_DR.lat4.v0: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 0.0
}
EUVDS_ANSWER
