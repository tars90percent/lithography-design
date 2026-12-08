#!/bin/bash
# Reference solution of euv.requirement.objects.REQ-040: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "objects": [
    "RS_Reticle"
  ]
}
EUVDS_ANSWER
