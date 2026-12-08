#!/bin/bash
# Reference solution of euv.failure.object.FM-001: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "objects": [
    "SV_Collector_Mirror"
  ]
}
EUVDS_ANSWER
