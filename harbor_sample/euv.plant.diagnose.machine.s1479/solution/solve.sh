#!/bin/bash
# Reference solution of euv.plant.diagnose.machine.s1479: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "faults": [
    {
      "class": "IL2_DZ",
      "magnitude": -0.00011440348478378588
    }
  ]
}
EUVDS_ANSWER
