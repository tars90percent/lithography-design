#!/bin/bash
# Reference solution of euv.optics.distance.IL4.M6: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 1.0395561552893617
}
EUVDS_ANSWER
