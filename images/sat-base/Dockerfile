# syntax=docker/dockerfile:1

FROM golang:1.26.10@sha256:cfa27959837144bf4649802ba38e59daffd0dd2a7994aa83daaf113285b0f551 AS runtime
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags='-s -w' -o /out/sat-runtime ./cmd/sat-runtime

FROM python:3.12.16-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b AS python
# The runtime starts as root, starts the connector as connector and then
# drops to appuser, which alone can read the credentials. No program is
# setuid or setgid, so the connector cannot regain privileges through one
# when the container runs without no-new-privileges. The runtime installs
# its egress rules over netlink itself; nft is there to inspect them with
# `docker exec <container> nft list ruleset`.
RUN apt-get update \
 && apt-get install -y --no-install-recommends nftables=1.1.3-1 \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd -r -g 10001 appuser && useradd -r -u 10001 -g appuser -s /bin/false appuser \
 && groupadd -r -g 10002 connector && useradd -r -u 10002 -g connector -s /bin/false connector \
 && find / -xdev -perm /6000 -type f -exec chmod ug-s {} +
COPY --from=sdk . /tmp/sdk
RUN pip install --no-cache-dir /tmp/sdk && rm -rf /tmp/sdk
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    BIND_HOST=127.0.0.1 \
    PORT=50051
ENV SAT_CONNECTOR_CMD="python main.py"

FROM python
COPY --from=runtime /out/sat-runtime /usr/local/bin/sat-runtime
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=3 \
    CMD ["/usr/local/bin/sat-runtime", "healthcheck"]
ENTRYPOINT ["/usr/local/bin/sat-runtime"]
