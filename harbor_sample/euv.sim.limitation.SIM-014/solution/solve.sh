#!/bin/bash
# Reference solution of euv.sim.limitation.SIM-014: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "The production limits of the gym (spot plus or minus 60 um, angle plus or minus 15 urad, dose plus or minus 2 %) are hypothetical.  Published limits exist at other levels: matched overlay (REQ-010 to REQ-012) and source dose error below 0.5 % (REQ-031)."
}
EUVDS_ANSWER
