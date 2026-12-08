#!/bin/bash
# Verifier: grade the answer file against /tests/expected.json and write the reward.
set -u
mkdir -p /logs/verifier
export EUVDS_PROJECT="${EUVDS_PROJECT:-/opt/euvds}"
python3 "$EUVDS_PROJECT/euvds/tasks/grader.py" --expected /tests/expected.json --answer /workspace/answer.json --out /logs/verifier
if [ $? -ne 0 ] || [ ! -f /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
  echo '{"reward": 0.0}' > /logs/verifier/reward.json
fi
exit 0
