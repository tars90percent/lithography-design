#!/bin/bash
# Reference solution of euv.fault.range.MF-005.v2: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "hi": 0.0002,
  "lo": 2e-05
}
EUVDS_ANSWER
