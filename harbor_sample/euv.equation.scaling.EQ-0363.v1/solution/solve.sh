#!/bin/bash
# Reference solution of euv.equation.scaling.EQ-0363.v1: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "factor": 1.414213562373095
}
EUVDS_ANSWER
