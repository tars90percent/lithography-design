#!/bin/bash
# Reference solution of euv.optics.value.collector_sr: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 3.1407091855349574
}
EUVDS_ANSWER
