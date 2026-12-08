#!/bin/bash
# Reference solution of euv.process.previous.PROC-0355.v3: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Compile the list of all devices connected to the power source and their normal and peak loads."
}
EUVDS_ANSWER
