#!/bin/bash
# Reference solution of euv.budget.close.optical_path.REQ-ILL-SPOT.x0.7: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "contributor": "PLASMA_DZ"
}
EUVDS_ANSWER
