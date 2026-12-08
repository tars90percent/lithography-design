#!/bin/bash
# Reference solution of euv.parameter.units.PAR-0710: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "L/s"
}
EUVDS_ANSWER
