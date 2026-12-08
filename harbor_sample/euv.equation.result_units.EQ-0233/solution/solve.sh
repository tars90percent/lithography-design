#!/bin/bash
# Reference solution of euv.equation.result_units.EQ-0233: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "units": "h"
}
EUVDS_ANSWER
