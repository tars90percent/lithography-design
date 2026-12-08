#!/bin/bash
# Reference solution of euv.equation.range.EQ-0403.v2: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "hi": 0.06,
  "lo": 0.005,
  "units": "um"
}
EUVDS_ANSWER
