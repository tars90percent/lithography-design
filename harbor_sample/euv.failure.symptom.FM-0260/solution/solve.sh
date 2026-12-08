#!/bin/bash
# Reference solution of euv.failure.symptom.FM-0260: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Particle contamination of the tool on arrival."
}
EUVDS_ANSWER
