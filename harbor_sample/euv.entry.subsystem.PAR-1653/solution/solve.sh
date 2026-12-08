#!/bin/bash
# Reference solution of euv.entry.subsystem.PAR-1653: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "subsystem": "thermal"
}
EUVDS_ANSWER
