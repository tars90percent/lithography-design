#!/bin/bash
# Reference solution of euv.budget.sigma.overlay.overlay.METRO_FRAME_DRIFT_x0.5: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "sigma": 3.369747663392995e-10
}
EUVDS_ANSWER
