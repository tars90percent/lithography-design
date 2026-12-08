#!/bin/bash
# Reference solution of euv.component.subsystem.COMP-0265: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "subsystem": "source"
}
EUVDS_ANSWER
