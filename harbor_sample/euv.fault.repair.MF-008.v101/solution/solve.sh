#!/bin/bash
# Reference solution of euv.fault.repair.MF-008.v101: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "repair": "replace"
}
EUVDS_ANSWER
