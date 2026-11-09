.PHONY: build test lint vet fmt fmt-check generate proto-lint secrets images image-base e2e

GO       := go
GO_FILES := $(shell find . -name '*.go' -not -path './.git/*' -not -path './connectors/*' -not -path './sdk/*' -not -path './gen/*')

build:
	$(GO) build ./...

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

CONNECTOR_gmail-triage       := connectors/svc-email/connector-gmail
CONNECTOR_github-issues      := connectors/svc-developer-tools/connector-github
CONNECTOR_calendar-scheduler := connectors/svc-scheduling/connector-calendly

images: $(addprefix image-,$(SATS))

image-base:
	docker build -f images/sat-base/Dockerfile --build-context sdk=sdk/python -t $(BASE_IMAGE) .

image-%: image-base
	$(if $(CONNECTOR_$*),,$(error no connector set for sat $*))
	docker build -f images/sat/Dockerfile --build-context sat=sats/$* --build-arg BASE=$(BASE_IMAGE) -t $(IMAGE_PREFIX)/sat-$*:$(IMAGE_TAG) $(CONNECTOR_$*)

# Runs the reference sats from the images with fake credentials and checks
# them over MCP. Needs Docker and network access to the sats' APIs.
e2e: images
	SAT_E2E=1 SAT_E2E_IMAGE_PREFIX=$(IMAGE_PREFIX) SAT_E2E_TAG=$(IMAGE_TAG) $(GO) test -count=1 -v ./e2e/
