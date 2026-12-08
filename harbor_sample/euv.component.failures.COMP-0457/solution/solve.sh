#!/bin/bash
# Reference solution of euv.component.failures.COMP-0457: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "ids": [
    "FM-0313"
  ]
}
EUVDS_ANSWER
