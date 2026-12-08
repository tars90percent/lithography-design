#!/bin/bash
# Reference solution of euv.equation.units.EQ-0214.v2: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "min"
}
EUVDS_ANSWER
