#!/bin/bash
# Reference solution of euv.budget.metric.optical_path.beam_angle_to_pob.p95.R3_TILT_x0.5.s7: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 1.2320450826791558e-05
}
EUVDS_ANSWER
