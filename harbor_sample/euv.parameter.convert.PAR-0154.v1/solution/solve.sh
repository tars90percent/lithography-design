#!/bin/bash
# Reference solution of euv.parameter.convert.PAR-0154.v1: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "1",
  "value": 0.2
}
EUVDS_ANSWER
