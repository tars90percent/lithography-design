#!/bin/bash
# Reference solution of euv.equation.solve.EQ-0237.v2004: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 38.879999999999995
}
EUVDS_ANSWER
