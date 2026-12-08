#!/bin/bash
# Reference solution of euv.process.missing.PROC-0806: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "D"
}
EUVDS_ANSWER
