#!/bin/bash
# Reference solution of euv.sim.consequence.SIM-003: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "the model therefore overstates the collected light by the obscuration fraction."
}
EUVDS_ANSWER
