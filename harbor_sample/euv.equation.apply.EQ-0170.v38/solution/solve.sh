#!/bin/bash
# Reference solution of euv.equation.apply.EQ-0170.v38: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "h",
  "value": 750.0
}
EUVDS_ANSWER
