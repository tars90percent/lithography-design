#!/bin/bash
# Reference solution of euv.entry.subsystem.RULE-0577: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "subsystem": "process"
}
EUVDS_ANSWER
