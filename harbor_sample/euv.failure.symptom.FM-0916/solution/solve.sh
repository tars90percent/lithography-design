#!/bin/bash
# Reference solution of euv.failure.symptom.FM-0916: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "undercount of the particles"
}
EUVDS_ANSWER
