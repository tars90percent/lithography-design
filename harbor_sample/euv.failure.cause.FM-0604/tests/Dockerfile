# Verifier image of one task: the shared verifier image plus the tests of this task.
FROM ghcr.io/tars90percent/euvds-verifier:latest

COPY . /tests/
RUN chmod 755 /tests/test.sh
