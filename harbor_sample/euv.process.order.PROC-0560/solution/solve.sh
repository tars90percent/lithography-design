#!/bin/bash
# Reference solution of euv.process.order.PROC-0560: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "order": [
    "2",
    "1",
    "4",
    "3"
  ]
}
EUVDS_ANSWER
