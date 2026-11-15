.PHONY: build install test lint vet fmt fmt-check generate proto-lint secrets images image-base e2e

GO       := go
GO_FILES := $(shell find . -name '*.go' -not -path './.git/*' -not -path './connectors/*' -not -path './sdk/*' -not -path './gen/*')

BINDIR  ?= $(HOME)/go/bin
VERSION ?= $(shell git describe --always --dirty 2>/dev/null || echo dev)

build:
	$(GO) build ./...

# Installs sat and sat-runtime into BINDIR, stamped with the checkout's commit.
install:
	GOBIN=$(BINDIR) $(GO) install -ldflags "-X github.com/madelinecameron/constellation/internal/cli.Version=$(VERSION)" ./cmd/sat ./cmd/sat-runtime

test:
	$(GO) test ./...

lint: vet
	@if command -v golangci-lint >/dev/null 2>&1; then golangci-lint run ./...; else echo "golangci-lint not installed; ran go vet only"; fi

vet:
	$(GO) vet ./...

fmt:
	gofmt -w $(GO_FILES)

fmt-check:
	@test -z "$$(gofmt -l $(GO_FILES))"

generate:
	buf generate

proto-lint:
	buf lint

secrets:
	gitleaks dir --redact .

SATS         := gmail-triage github-issues calendar-scheduler
IMAGE_PREFIX ?= constellation
IMAGE_TAG    ?= dev
BASE_IMAGE   ?= $(IMAGE_PREFIX)/sat-base:$(IMAGE_TAG)

# The connector directory named by connector.svc and connector.name in a
# sat's sat.yaml.
connector_dir = $(shell awk '/^connector:/ { c = 1; next } /^[^ ]/ { c = 0 } c && $$1 == "svc:" { s = $$2 } c && $$1 == "name:" { n = $$2 } END { if (s && n) print "connectors/" s "/" n }' sats/$(1)/sat.yaml)

images: $(addprefix image-,$(SATS))

image-base:
	docker build -f images/sat-base/Dockerfile --build-context sdk=sdk/python -t $(BASE_IMAGE) .

image-%: image-base
	@test -f sats/$*/sat.yaml || { echo "sats/$*/sat.yaml does not exist; create it with: sat init sats/$*" >&2; exit 2; }
	docker build -f images/sat/Dockerfile --build-context sat=sats/$* --build-arg BASE=$(BASE_IMAGE) -t $(IMAGE_PREFIX)/sat-$*:$(IMAGE_TAG) $(call connector_dir,$*)

# Runs the reference sats from the images with fake credentials and checks
# them over MCP. Needs Docker and network access to the sats' APIs.
e2e: images
	SAT_E2E=1 SAT_E2E_IMAGE_PREFIX=$(IMAGE_PREFIX) SAT_E2E_TAG=$(IMAGE_TAG) $(GO) test -count=1 -v ./e2e/
