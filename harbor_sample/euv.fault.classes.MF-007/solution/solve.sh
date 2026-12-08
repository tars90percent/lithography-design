#!/bin/bash
# Reference solution of euv.fault.classes.MF-007: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "classes": [
    "RET_DX",
    "RET_TILT"
  ]
}
EUVDS_ANSWER
