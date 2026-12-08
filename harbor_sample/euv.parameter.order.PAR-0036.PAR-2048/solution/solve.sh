#!/bin/bash
# Reference solution of euv.parameter.order.PAR-0036.PAR-2048: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "order": [
    "3",
    "1",
    "4",
    "2"
  ]
}
EUVDS_ANSWER
