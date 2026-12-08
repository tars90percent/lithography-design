#!/bin/bash
# Reference solution of euv.process.tools.PROC-0972: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "configuration management system"
  ]
}
EUVDS_ANSWER
