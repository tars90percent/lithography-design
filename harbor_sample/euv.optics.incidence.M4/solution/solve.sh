#!/bin/bash
# Reference solution of euv.optics.incidence.M4: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 15.878687469024186
}
EUVDS_ANSWER
