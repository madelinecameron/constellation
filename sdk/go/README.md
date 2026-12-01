# connector-golang

Go SDK of shared helper packages for building Constellation provider connectors.
Each package under `src/` is its own Go module
(`github.com/madelinecameron/constellation/sdk/go/src/<package>`).

| Package | Purpose |
| --- | --- |
| `adapter` | Adapter interface, capability declarations, execution errors |
| `connectortest` | Test helpers for adapters |
| `httpclient` | HTTP client with error mapping, retries and backoff |
| `msgraph` | Microsoft Graph helpers |
| `oauth` | OAuth 2.0 token holder with refresh |
| `printcaps` | `--print-capabilities` flag for connector mains |
| `registration` | Discovery registration and heartbeating |
| `scrub` | Strip credential-like fields from upstream responses |
| `webhooks` | HMAC verification for inbound webhooks |

## `--print-capabilities`

Connector images must support `--print-capabilities` so the catalog generator
can read their capabilities with:

```sh
docker run --rm --network none <image@digest> --print-capabilities
```

With the flag, the connector writes its `GetCapabilitiesResponse` to stdout as
protobuf JSON and exits 0. It does not start the gRPC server, register with
discovery, read credentials or make network calls. If the capabilities can't be
built, it exits 1 with the error on stderr.

To adopt it, add one line at the top of `main`, passing the same
`GetCapabilities` method the gRPC server serves:

```go
import "github.com/madelinecameron/constellation/sdk/go/src/printcaps"

func main() {
	srv := &server{adapter: acme.New()}
	printcaps.Handle(srv.GetCapabilities)

	// config, credentials, registration and grpc.Serve follow as before
}
```

`printcaps.Handle` returns immediately when the flag is absent. When it is
present, it calls `srv.GetCapabilities` with an empty request, prints the
response and exits, so nothing after it runs.

Requirements for the connector:

- Call `printcaps.Handle` before anything that reads config or credentials,
  dials the network or registers. Constructing `srv` must not do any of those.
- `GetCapabilities` must build its response from static declarations, not from
  runtime config or upstream calls. It runs with no network.
- The image entrypoint must pass its arguments through to the binary, e.g.
  `ENTRYPOINT ["/connector"]` rather than a `CMD` that drops them.

Install it with:

```sh
go get github.com/madelinecameron/constellation/sdk/go/src/printcaps
```
