#!/bin/bash
# Reference solution of euv.process.first.PROC-0582: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "D"
}
EUVDS_ANSWER
