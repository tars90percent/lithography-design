#!/bin/bash
# Reference solution of euv.component.materials.COMP-0434: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "items": [
    "nano thin film with 80 to 99 per cent transmission"
  ]
}
EUVDS_ANSWER
