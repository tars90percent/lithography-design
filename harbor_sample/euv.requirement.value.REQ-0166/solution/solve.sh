#!/bin/bash
# Reference solution of euv.requirement.value.REQ-0166: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "nm",
  "value": 20.0
}
EUVDS_ANSWER
