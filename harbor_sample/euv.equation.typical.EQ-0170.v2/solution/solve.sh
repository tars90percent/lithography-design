#!/bin/bash
# Reference solution of euv.equation.typical.EQ-0170.v2: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 4.0
}
EUVDS_ANSWER
