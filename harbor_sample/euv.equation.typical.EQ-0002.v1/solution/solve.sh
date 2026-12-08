#!/bin/bash
# Reference solution of euv.equation.typical.EQ-0002.v1: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 0.5
}
EUVDS_ANSWER
