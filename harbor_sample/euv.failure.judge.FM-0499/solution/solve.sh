#!/bin/bash
# Reference solution of euv.failure.judge.FM-0499: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "cause: the venting of the vessel was not completed and the gas supply was not isolated\ndetection: the gas detector and the check of the vessel pressure before the opening\nmitigation: isolate the gas supply, lock out the energy isolating devices and vent the vessel completely before it is opened"
}
EUVDS_ANSWER
