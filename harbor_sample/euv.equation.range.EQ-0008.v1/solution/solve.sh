#!/bin/bash
# Reference solution of euv.equation.range.EQ-0008.v1: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "hi": 1.2,
  "lo": 0.6,
  "units": "m"
}
EUVDS_ANSWER
