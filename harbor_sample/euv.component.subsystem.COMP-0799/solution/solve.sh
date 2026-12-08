#!/bin/bash
# Reference solution of euv.component.subsystem.COMP-0799: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "subsystem": "machine"
}
EUVDS_ANSWER
