#!/bin/bash
# Reference solution of euv.process.inputs.PROC-1204: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "tool log with the hours of every period",
    "failure list",
    "assist list"
  ]
}
EUVDS_ANSWER
