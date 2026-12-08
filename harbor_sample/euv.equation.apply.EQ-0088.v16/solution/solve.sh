#!/bin/bash
# Reference solution of euv.equation.apply.EQ-0088.v16: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "1",
  "value": 2.4038461538461537
}
EUVDS_ANSWER
