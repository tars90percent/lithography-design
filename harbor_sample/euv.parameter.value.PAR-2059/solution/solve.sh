#!/bin/bash
# Reference solution of euv.parameter.value.PAR-2059: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "kg",
  "value": 48.0
}
EUVDS_ANSWER
