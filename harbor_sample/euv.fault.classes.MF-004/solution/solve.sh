#!/bin/bash
# Reference solution of euv.fault.classes.MF-004: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "classes": [
    "VESSEL_ROTATION"
  ]
}
EUVDS_ANSWER
