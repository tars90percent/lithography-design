#!/bin/bash
# Reference solution of euv.rule.objects.RULE-008: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "objects": [
    "RS_Reticle"
  ]
}
EUVDS_ANSWER
