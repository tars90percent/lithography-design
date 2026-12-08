#!/bin/bash
# Reference solution of euv.process.last.PROC-1082: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "choice": "A"
}
EUVDS_ANSWER
