#!/bin/bash
# Reference solution of euv.budget.rank.overlay.overlay.top.RET_Z_POS_x2.0: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "contributor": "RET_XY_POS"
}
EUVDS_ANSWER
