#!/bin/bash
# Reference solution of euv.parameter.convert.PAR-0361.v2: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "cm",
  "value": 150.0
}
EUVDS_ANSWER
