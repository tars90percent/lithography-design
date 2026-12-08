#!/bin/bash
# Reference solution of euv.parameter.value.PAR-0452: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "mm",
  "value": 3.5
}
EUVDS_ANSWER
