#!/bin/bash
# Reference solution of euv.equation.variable.EQ-0417.v1: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "energy that one wafer needs at the wafer"
}
EUVDS_ANSWER
