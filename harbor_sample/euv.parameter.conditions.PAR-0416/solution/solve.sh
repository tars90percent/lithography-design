#!/bin/bash
# Reference solution of euv.parameter.conditions.PAR-0416: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "present NA 0.33 EUV systems"
}
EUVDS_ANSWER
