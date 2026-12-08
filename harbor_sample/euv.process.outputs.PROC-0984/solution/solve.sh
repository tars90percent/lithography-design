#!/bin/bash
# Reference solution of euv.process.outputs.PROC-0984: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "decommissioning plan",
    "asset register",
    "documentation package"
  ]
}
EUVDS_ANSWER
