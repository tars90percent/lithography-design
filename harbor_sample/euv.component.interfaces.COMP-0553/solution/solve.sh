#!/bin/bash
# Reference solution of euv.component.interfaces.COMP-0553: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "overlay target on the wafer",
    "alignment optics",
    "detector"
  ]
}
EUVDS_ANSWER
