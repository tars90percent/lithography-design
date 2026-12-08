#!/bin/bash
# Reference solution of euv.process.outputs.PROC-0604: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "carrier state",
    "substrate history",
    "agreed state between host and material handling"
  ]
}
EUVDS_ANSWER
