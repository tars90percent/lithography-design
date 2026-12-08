#!/bin/bash
# Reference solution of euv.failure.judge.FM-0390: write the answer file.
set -euo pipefail
mkdir -p /workspace
cat > /workspace/answer.json <<'EUVDS_ANSWER'
{
  "answer": "cause: The long range correction of the writer is applied on the tool while the short range correction is computed offline with a different dose.\ndetection: Compare the measured critical dimension with the prediction of the offline correction.\nmitigation: Give the local exposure dose of the writer to the mask process correction engine."
}
EUVDS_ANSWER
