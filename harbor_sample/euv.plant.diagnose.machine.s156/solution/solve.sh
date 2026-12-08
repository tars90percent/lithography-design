#!/bin/bash
# Reference solution of euv.plant.diagnose.machine.s156: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "faults": [
    {
      "class": "IF_DZ",
      "magnitude": -6.603383468581186e-05
    },
    {
      "class": "IL1_DZ",
      "magnitude": -0.00015845010412211726
    }
  ]
}
EUVDS_ANSWER
