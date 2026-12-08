#!/bin/bash
# Reference solution of euv.optics.point.IL5.z: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 2.978
}
EUVDS_ANSWER
