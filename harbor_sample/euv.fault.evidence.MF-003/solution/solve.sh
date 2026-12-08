#!/bin/bash
# Reference solution of euv.fault.evidence.MF-003: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "evidence": "modelled"
}
EUVDS_ANSWER
