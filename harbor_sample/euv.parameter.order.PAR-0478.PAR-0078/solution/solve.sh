#!/bin/bash
# Reference solution of euv.parameter.order.PAR-0478.PAR-0078: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "order": [
    "3",
    "1",
    "2"
  ]
}
EUVDS_ANSWER
