#!/bin/bash
# Reference solution of euv.optics.distance.IF.M5: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 2.469088900789115
}
EUVDS_ANSWER
