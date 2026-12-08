#!/bin/bash
# Reference solution of euv.process.next.PROC-0784.v2: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Mark the device with the isolation function and the voltage."
}
EUVDS_ANSWER
