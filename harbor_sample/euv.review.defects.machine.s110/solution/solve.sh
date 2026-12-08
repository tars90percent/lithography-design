#!/bin/bash
# Reference solution of euv.review.defects.machine.s110: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "flags": [
    [
      0,
      3,
      "CORRELATION"
    ],
    [
      1,
      0,
      "CLAIM"
    ],
    [
      2,
      3,
      "LINK"
    ]
  ]
}
EUVDS_ANSWER
