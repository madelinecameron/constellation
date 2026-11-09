# syntax=docker/dockerfile:1

ARG BASE=constellation/sat-base:dev
FROM ${BASE}
USER root
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=sat sat.yaml sat.lock* /sat/
USER appuser
