#!/bin/bash
# Reference solution of euv.process.tools.PROC-0355: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "power quality analyser",
    "UPS",
    "battery management system"
  ]
}
EUVDS_ANSWER
