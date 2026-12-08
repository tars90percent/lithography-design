#!/bin/bash
# Reference solution of euv.entry.related.REQ-0370: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "ids": [
    "REQ-0369"
  ]
}
EUVDS_ANSWER
