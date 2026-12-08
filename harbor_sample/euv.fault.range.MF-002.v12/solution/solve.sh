#!/bin/bash
# Reference solution of euv.fault.range.MF-002.v12: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "hi": 0.0002,
  "lo": 3e-05
}
EUVDS_ANSWER
