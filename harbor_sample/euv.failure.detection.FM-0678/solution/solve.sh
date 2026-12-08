#!/bin/bash
# Reference solution of euv.failure.detection.FM-0678: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Measurement of the position error with a constant command."
}
EUVDS_ANSWER
