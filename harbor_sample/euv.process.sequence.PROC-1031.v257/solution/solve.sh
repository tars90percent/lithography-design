#!/bin/bash
# Reference solution of euv.process.sequence.PROC-1031.v257: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "B"
}
EUVDS_ANSWER
