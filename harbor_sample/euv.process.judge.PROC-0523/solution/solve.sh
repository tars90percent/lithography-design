#!/bin/bash
# Reference solution of euv.process.judge.PROC-0523: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "1. Build a stochastic model of the resist that reproduces the measured failure metrics.\n2. Simulate the layout with the stochastic model and count the pixels and the features that fail.\n3. Move the mask geometry to lower the failure probability.\n4. Validate the predicted failure probability against wafer measurements.\nInputs: layout geometry; calibrated stochastic resist model; failure metric definition\nOutputs: stochastic aware corrected mask geometry; predicted failure probability\nAcceptance: The predicted failure probability matches the wafer measurement within the validation band of the metric."
}
EUVDS_ANSWER
