#!/bin/bash
# Reference solution of euv.optics.incidence.IL5: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "value": 21.475818016364585
}
EUVDS_ANSWER
