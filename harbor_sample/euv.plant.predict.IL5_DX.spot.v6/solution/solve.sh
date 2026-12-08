#!/bin/bash
# Reference solution of euv.plant.predict.IL5_DX.spot.v6: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 13.09157738662275
}
EUVDS_ANSWER
