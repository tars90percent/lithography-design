#!/bin/bash
# Reference solution of euv.budget.share.optical_path.spot_rel.VESSEL_EXPANSION: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "share": 0.04322080916895601
}
EUVDS_ANSWER
