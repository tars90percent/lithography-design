#!/bin/bash
# Reference solution of euv.requirement.units.REQ-028: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "nm"
}
EUVDS_ANSWER
