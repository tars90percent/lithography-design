#!/bin/bash
# Reference solution of euv.process.stage.PROC-0849: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "stages": [
    "design",
    "verification"
  ]
}
EUVDS_ANSWER
