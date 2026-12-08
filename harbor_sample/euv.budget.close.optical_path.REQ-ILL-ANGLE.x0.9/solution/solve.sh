#!/bin/bash
# Reference solution of euv.budget.close.optical_path.REQ-ILL-ANGLE.x0.9: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "contributor": "PLASMA_DZ"
}
EUVDS_ANSWER
