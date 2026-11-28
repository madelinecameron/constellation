.PHONY: build install test lint vet fmt fmt-check generate proto-lint secrets image-base e2e relock

GO       := go
GO_FILES := $(shell find . -name '*.go' -not -path './.git/*' -not -path './connectors/*' -not -path './sdk/*' -not -path './gen/*')

BINDIR  ?= $(HOME)/go/bin
VERSION ?= $(shell git describe --always --dirty 2>/dev/null || echo dev)

build:
	$(GO) build ./...

CLI_PKG := github.com/madelinecameron/constellation/internal/cli

# Installs sat and sat-runtime into BINDIR, stamped with the checkout's commit
# and path so sat can build connector images from anywhere.
install:
	GOBIN=$(BINDIR) $(GO) install -ldflags "-X $(CLI_PKG).Version=$(VERSION) -X $(CLI_PKG).RepoDir=$(CURDIR)" ./cmd/sat ./cmd/sat-runtime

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

IMAGE_PREFIX ?= constellation
IMAGE_TAG    ?= dev
BASE_IMAGE   ?= $(IMAGE_PREFIX)/sat-base:$(IMAGE_TAG)
E2E_CONNECTORS := github gmail calendly

image-base:
	docker build -f images/sat-base/Dockerfile --build-context sdk=sdk/python -t $(BASE_IMAGE) .

# Builds the image of one connector, e.g. make image-connector-github.
image-connector-%: image-base
	@dir=$$(ls -d connectors/svc-*/connector-$* 2>/dev/null | head -n 1); \
	test -n "$$dir" || { echo "no connector named connector-$* under connectors/" >&2; exit 2; }; \
	docker build -f images/sat/Dockerfile --build-arg BASE=$(BASE_IMAGE) -t $(IMAGE_PREFIX)/connector-$*:$(IMAGE_TAG) $$dir

# Runs the reference sats with sat up in a temporary home, with fake
# credentials, and checks them over MCP. Needs Docker and network access to
# the sats' APIs.
e2e: $(addprefix image-connector-,$(E2E_CONNECTORS))
	SAT_E2E=1 $(GO) test -count=1 -v ./e2e/

# Rewrites the sat.lock of each reference sat from freshly built connector
# images. Run it after changing a connector the reference sats use.
relock: $(addprefix image-connector-,$(E2E_CONNECTORS))
	SAT_RELOCK=1 $(GO) test -count=1 -run TestRelockReferenceSats -v ./internal/cli/
