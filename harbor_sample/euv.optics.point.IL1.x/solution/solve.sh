#!/bin/bash
# Reference solution of euv.optics.point.IL1.x: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": -1.05
}
EUVDS_ANSWER
