# syntax=docker/dockerfile:1

FROM golang:1.26 AS runtime
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags='-s -w' -o /out/sat-runtime ./cmd/sat-runtime

FROM python:3.12-slim AS python
RUN useradd -r -u 10001 -s /bin/false appuser
COPY --from=sdk . /tmp/sdk
RUN pip install --no-cache-dir /tmp/sdk && rm -rf /tmp/sdk
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    BIND_HOST=127.0.0.1 \
    PORT=50051
ENV SAT_CONNECTOR_ADDR=${BIND_HOST}:${PORT} \
    SAT_CONNECTOR_CMD="python main.py"
USER appuser

FROM python
COPY --from=runtime /out/sat-runtime /usr/local/bin/sat-runtime
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/sat-runtime"]
