#!/bin/bash
# Reference solution of euv.requirement.objects.REQ-032: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "objects": [
    "SV_Tin_DropletStream"
  ]
}
EUVDS_ANSWER
