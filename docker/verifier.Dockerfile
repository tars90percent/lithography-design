# Verifier image: the project at /opt/euvds with the grader (euvds/tasks/grader.py) and the
# engines it recomputes answers with.  Every materialised task builds its own verifier on top
# of this image (tests/Dockerfile: FROM this image, COPY . /tests/); the expected answer is
# baked into that per-task image and never enters the agent's environment.
#
#   docker build -f docker/verifier.Dockerfile -t ghcr.io/tars90percent/euvds-verifier:latest .
#
# The build context is the project root.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg \
    EUVDS_PROJECT=/opt/euvds \
    PYTHONPATH=/opt/euvds

RUN pip install --no-cache-dir numpy==2.4.6 PyYAML==6.0.4 matplotlib==3.10.9 Pillow==12.2.0

WORKDIR /opt/euvds
COPY . /opt/euvds
RUN rm -rf /opt/euvds/euvds/tasks/corpus /opt/euvds/harbor_sample /opt/euvds/rebuild \
    && find /opt/euvds -name '__pycache__' -type d -prune -exec rm -rf {} + \
    && python3 -c "import euvds.tasks.grader, euvds.budgets.error_budget, euvds.gym.plant"

WORKDIR /tests
