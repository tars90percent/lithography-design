#!/bin/bash
# Reference solution of euv.budget.sigma.optical_path.accepted_sr.PLASMA_DX_x2.0: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "sigma": 0.01803952772421764
}
EUVDS_ANSWER
