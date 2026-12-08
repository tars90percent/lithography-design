#!/bin/bash
# Reference solution of euv.failure.mitigation.FM-0562: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "Ramp down the production of one or more layers before the maintenance action so that no substrate straddles the swap."
}
EUVDS_ANSWER
