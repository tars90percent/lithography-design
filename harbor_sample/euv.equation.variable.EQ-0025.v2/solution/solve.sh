#!/bin/bash
# Reference solution of euv.equation.variable.EQ-0025.v2: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "design wavelength of the multilayer"
}
EUVDS_ANSWER
