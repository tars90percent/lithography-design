#!/bin/bash
# Reference solution of euv.budget.share.optical_path.spot_rel.RETICLE_DX: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "share": 1.4611710977922678e-07
}
EUVDS_ANSWER
