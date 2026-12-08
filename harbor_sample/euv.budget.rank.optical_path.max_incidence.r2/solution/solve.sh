#!/bin/bash
# Reference solution of euv.budget.rank.optical_path.max_incidence.r2: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "contributor": "C0_TILT"
}
EUVDS_ANSWER
