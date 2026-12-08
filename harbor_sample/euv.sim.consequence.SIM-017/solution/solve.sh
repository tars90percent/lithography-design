#!/bin/bash
# Reference solution of euv.sim.consequence.SIM-017: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "the model therefore understates the dose loss per pulse and overstates what moving the condenser can recover."
}
EUVDS_ANSWER
