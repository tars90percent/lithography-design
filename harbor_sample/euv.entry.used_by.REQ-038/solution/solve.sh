#!/bin/bash
# Reference solution of euv.entry.used_by.REQ-038: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "used_by": [
    "reality_check"
  ]
}
EUVDS_ANSWER
