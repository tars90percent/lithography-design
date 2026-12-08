#!/bin/bash
# Reference solution of euv.component.failures.COMP-0456: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "ids": [
    "FM-0314"
  ]
}
EUVDS_ANSWER
