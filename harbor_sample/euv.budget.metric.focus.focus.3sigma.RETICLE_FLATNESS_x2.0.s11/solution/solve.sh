#!/bin/bash
# Reference solution of euv.budget.metric.focus.focus.3sigma.RETICLE_FLATNESS_x2.0.s11: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 6.962180344283164e-08
}
EUVDS_ANSWER
