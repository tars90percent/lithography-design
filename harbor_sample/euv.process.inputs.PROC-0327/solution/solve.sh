#!/bin/bash
# Reference solution of euv.process.inputs.PROC-0327: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "reference coherence signal",
    "measurement coherence signal",
    "delay path difference"
  ]
}
EUVDS_ANSWER
