#!/bin/bash
# Reference solution of euv.equation.result_units.EQ-0034: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "1"
}
EUVDS_ANSWER
