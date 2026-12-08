#!/bin/bash
# Reference solution of euv.review.defects.machine.s590: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "flags": [
    [
      0,
      2,
      "CALIBRATION"
    ],
    [
      1,
      0,
      "LIMIT"
    ],
    [
      2,
      3,
      "PRIOR_UNIT"
    ]
  ]
}
EUVDS_ANSWER
