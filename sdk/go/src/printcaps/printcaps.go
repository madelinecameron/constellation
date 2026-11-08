// Package printcaps implements the --print-capabilities flag for connector
// shells. With the flag, a connector writes the GetCapabilitiesResponse it
// would serve over gRPC to stdout as protobuf JSON and exits, so the catalog
// generator can read a connector image's capabilities without running it as
// a service.
package printcaps

import (
	"context"
	"fmt"
	"io"
	"os"
	"reflect"

	"google.golang.org/protobuf/encoding/protojson"
	"google.golang.org/protobuf/proto"
)

// Flag is the command-line argument that triggers printing.
const Flag = "--print-capabilities"

// Handle prints the connector's capabilities and exits the process when
// os.Args contains Flag. Otherwise it returns and the caller continues its
// normal startup.
//
// getCapabilities is the connector's gRPC GetCapabilities handler, e.g.
// server.GetCapabilities. Call Handle first in main, before reading config or
// credentials, registering with discovery or starting the gRPC server, so
// none of those happen when the flag is set. The exit code is 0 on success
// and 1 if the handler fails or its response can't be encoded; the error
// goes to stderr.
func Handle[Req any, Resp proto.Message](getCapabilities func(context.Context, *Req) (Resp, error)) {
	if !Requested(os.Args[1:]) {
		return
	}
	os.Exit(Print(context.Background(), os.Stdout, os.Stderr, getCapabilities))
}

// Requested reports whether args contains Flag.
func Requested(args []string) bool {
	for _, a := range args {
		if a == Flag {
			return true
		}
	}
	return false
}

// Print calls getCapabilities with an empty request, writes the response to
// stdout as protobuf JSON and returns the process exit code. Errors are
// written to stderr.
func Print[Req any, Resp proto.Message](ctx context.Context, stdout, stderr io.Writer, getCapabilities func(context.Context, *Req) (Resp, error)) int {
	resp, err := getCapabilities(ctx, new(Req))
	if err != nil {
		_, _ = fmt.Fprintf(stderr, "print-capabilities: %v\n", err)
		return 1
	}
	if v := reflect.ValueOf(resp); !v.IsValid() || (v.Kind() == reflect.Pointer && v.IsNil()) {
		_, _ = fmt.Fprintln(stderr, "print-capabilities: handler returned a nil response")
		return 1
	}
	out, err := protojson.Marshal(resp)
	if err != nil {
		_, _ = fmt.Fprintf(stderr, "print-capabilities: encode response: %v\n", err)
		return 1
	}
	if _, err := fmt.Fprintf(stdout, "%s\n", out); err != nil {
		_, _ = fmt.Fprintf(stderr, "print-capabilities: write response: %v\n", err)
		return 1
	}
	return 0
}
