#!/bin/bash
# Reference solution of euv.entry.used_by.RULE-001: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "used_by": [
    "gym:plant"
  ]
}
EUVDS_ANSWER
