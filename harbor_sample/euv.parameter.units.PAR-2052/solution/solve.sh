#!/bin/bash
# Reference solution of euv.parameter.units.PAR-2052: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "degC"
}
EUVDS_ANSWER
