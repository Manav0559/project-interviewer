# Interviewer system as a JSON-lines program (standard input/output mode).
# Build: docker build -t submission .
# The base image is pinned by tag and digest and already contains git, so every version is fixed.
# No Python packages and no model are needed.
FROM python:3.11.18-trixie@sha256:451ded09f0f625f8e484ce55d0652460361878e613687bd20609d83e1f3d888e

# git refuses to read a repository owned by another user unless its folder is marked as safe
RUN git config --system --add safe.directory '*'

ENV PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY interviewer /app/interviewer
COPY submission.py /app/submission.py
ENTRYPOINT ["python", "/app/submission.py"]
