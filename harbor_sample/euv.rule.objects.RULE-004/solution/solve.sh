#!/bin/bash
# Reference solution of euv.rule.objects.RULE-004: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "objects": [
    "SV_Tin_Plasma"
  ]
}
EUVDS_ANSWER
