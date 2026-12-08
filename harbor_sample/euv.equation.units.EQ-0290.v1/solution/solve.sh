#!/bin/bash
# Reference solution of euv.equation.units.EQ-0290.v1: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "mJ/cm2"
}
EUVDS_ANSWER
