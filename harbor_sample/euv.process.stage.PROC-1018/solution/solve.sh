#!/bin/bash
# Reference solution of euv.process.stage.PROC-1018: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "stages": [
    "qualification"
  ]
}
EUVDS_ANSWER
