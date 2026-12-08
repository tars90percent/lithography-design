#!/bin/bash
# Reference solution of euv.equation.scaling.EQ-0010.v3: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "factor": 3.785714285714286
}
EUVDS_ANSWER
