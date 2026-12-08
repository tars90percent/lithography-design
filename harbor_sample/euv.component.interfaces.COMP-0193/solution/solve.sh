#!/bin/bash
# Reference solution of euv.component.interfaces.COMP-0193: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "Mo/Si reflective multilayer",
    "backside conductive layer"
  ]
}
EUVDS_ANSWER
