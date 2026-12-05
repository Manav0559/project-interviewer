# Interviewer system as a JSON-lines program (standard input/output mode).
# Build: docker build -t submission .
# Pinned base image (tag + digest). git comes from the Debian release of that image (the one unpinned package,
# as in the starter kit's example). No Python packages and no model are needed.
FROM python:3.11.18-slim-trixie@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && git config --system --add safe.directory '*'

ENV PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY interviewer /app/interviewer
COPY submission.py /app/submission.py
ENTRYPOINT ["python", "/app/submission.py"]
