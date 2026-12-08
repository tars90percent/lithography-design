#!/bin/bash
# Reference solution of euv.equation.solve.EQ-0262.v3010: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 50.0
}
EUVDS_ANSWER
