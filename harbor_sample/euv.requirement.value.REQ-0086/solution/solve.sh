#!/bin/bash
# Reference solution of euv.requirement.value.REQ-0086: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "1",
  "value": 0.2
}
EUVDS_ANSWER
