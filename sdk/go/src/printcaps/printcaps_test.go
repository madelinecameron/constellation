package printcaps_test

import (
	"bytes"
	"context"
	"errors"
	"net"
	"os"
	"os/exec"
	"strings"
	"testing"
	"time"

	"github.com/madelinecameron/constellation/sdk/go/src/printcaps"
	"google.golang.org/protobuf/encoding/protojson"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/reflect/protodesc"
	"google.golang.org/protobuf/reflect/protoreflect"
	"google.golang.org/protobuf/types/descriptorpb"
	"google.golang.org/protobuf/types/dynamicpb"
)

// responseDescriptor mirrors constellation.connector.v1.GetCapabilitiesResponse so
// the tests exercise the real message shape without depending on the
// generated proto module.
var responseDescriptor = func() protoreflect.MessageDescriptor {
	repeated := descriptorpb.FieldDescriptorProto_LABEL_REPEATED.Enum()
	optional := descriptorpb.FieldDescriptorProto_LABEL_OPTIONAL.Enum()
	str := descriptorpb.FieldDescriptorProto_TYPE_STRING.Enum()
	i32 := descriptorpb.FieldDescriptorProto_TYPE_INT32.Enum()
	b := descriptorpb.FieldDescriptorProto_TYPE_BOOL.Enum()
	msg := descriptorpb.FieldDescriptorProto_TYPE_MESSAGE.Enum()
	field := func(name string, num int32, label *descriptorpb.FieldDescriptorProto_Label, typ *descriptorpb.FieldDescriptorProto_Type, typeName string) *descriptorpb.FieldDescriptorProto {
		f := &descriptorpb.FieldDescriptorProto{Name: proto.String(name), Number: proto.Int32(num), Label: label, Type: typ}
		if typeName != "" {
			f.TypeName = proto.String(typeName)
		}
		return f
	}
	fd, err := protodesc.NewFile(&descriptorpb.FileDescriptorProto{
		Name:    proto.String("constellation/connector/v1/connector_test.proto"),
		Package: proto.String("constellation.connector.v1"),
		Syntax:  proto.String("proto3"),
		MessageType: []*descriptorpb.DescriptorProto{
			{
				Name: proto.String("GetCapabilitiesResponse"),
				Field: []*descriptorpb.FieldDescriptorProto{
					field("capabilities", 1, repeated, msg, ".constellation.connector.v1.CapabilityDeclaration"),
				},
			},
			{
				Name: proto.String("CapabilityDeclaration"),
				Field: []*descriptorpb.FieldDescriptorProto{
					field("capability_id", 1, optional, str, ""),
					field("provider", 2, optional, str, ""),
					field("description", 3, optional, str, ""),
					field("parameter_schema_json", 4, optional, str, ""),
					field("timeout_override_ms", 6, optional, i32, ""),
					field("required_scopes", 7, repeated, str, ""),
					field("scope_options", 8, repeated, msg, ".constellation.connector.v1.ScopeOption"),
				},
			},
			{
				Name: proto.String("ScopeOption"),
				Field: []*descriptorpb.FieldDescriptorProto{
					field("scope", 1, optional, str, ""),
					field("label", 2, optional, str, ""),
					field("capabilities", 3, repeated, str, ""),
					field("default", 4, optional, b, ""),
				},
			},
		},
	}, nil)
	if err != nil {
		panic(err)
	}
	return fd.Messages().ByName("GetCapabilitiesResponse")
}()

type getCapabilitiesRequest struct{}

type fakeServer struct {
	err   error
	calls int
}

func (s *fakeServer) GetCapabilities(_ context.Context, req *getCapabilitiesRequest) (*dynamicpb.Message, error) {
	s.calls++
	if req == nil {
		return nil, errors.New("nil request")
	}
	if s.err != nil {
		return nil, s.err
	}
	return sampleResponse(), nil
}

func sampleResponse() *dynamicpb.Message {
	resp := dynamicpb.NewMessage(responseDescriptor)
	capDesc := responseDescriptor.Fields().ByName("capabilities").Message()
	scopeDesc := capDesc.Fields().ByName("scope_options").Message()

	c := dynamicpb.NewMessage(capDesc)
	c.Set(capDesc.Fields().ByName("capability_id"), protoreflect.ValueOfString("acme.list_widgets"))
	c.Set(capDesc.Fields().ByName("provider"), protoreflect.ValueOfString("acme"))
	c.Set(capDesc.Fields().ByName("description"), protoreflect.ValueOfString("List widgets"))
	c.Set(capDesc.Fields().ByName("parameter_schema_json"), protoreflect.ValueOfString(`{"type":"object"}`))
	c.Set(capDesc.Fields().ByName("timeout_override_ms"), protoreflect.ValueOfInt32(5000))
	scopes := c.Mutable(capDesc.Fields().ByName("required_scopes")).List()
	scopes.Append(protoreflect.ValueOfString("widgets.read"))

	opt := dynamicpb.NewMessage(scopeDesc)
	opt.Set(scopeDesc.Fields().ByName("scope"), protoreflect.ValueOfString("widgets.read"))
	opt.Set(scopeDesc.Fields().ByName("label"), protoreflect.ValueOfString("Read widgets"))
	opt.Set(scopeDesc.Fields().ByName("default"), protoreflect.ValueOfBool(true))
	opt.Mutable(scopeDesc.Fields().ByName("capabilities")).List().Append(protoreflect.ValueOfString("acme.list_widgets"))
	c.Mutable(capDesc.Fields().ByName("scope_options")).List().Append(protoreflect.ValueOfMessage(opt))

	resp.Mutable(responseDescriptor.Fields().ByName("capabilities")).List().Append(protoreflect.ValueOfMessage(c))
	return resp
}

func TestRequested(t *testing.T) {
	cases := []struct {
		args []string
		want bool
	}{
		{nil, false},
		{[]string{"--port=50051"}, false},
		{[]string{"--print-capabilities"}, true},
		{[]string{"--verbose", "--print-capabilities"}, true},
		{[]string{"-print-capabilities"}, false},
		{[]string{"--print-capabilities=true"}, false},
	}
	for _, tc := range cases {
		if got := printcaps.Requested(tc.args); got != tc.want {
			t.Errorf("Requested(%q) = %v, want %v", tc.args, got, tc.want)
		}
	}
}

func TestPrintMatchesGetCapabilities(t *testing.T) {
	srv := &fakeServer{}
	var stdout, stderr bytes.Buffer

	code := printcaps.Print(context.Background(), &stdout, &stderr, srv.GetCapabilities)

	if code != 0 {
		t.Fatalf("exit code = %d, stderr = %q", code, stderr.String())
	}
	if stderr.Len() != 0 {
		t.Errorf("stderr = %q, want empty", stderr.String())
	}
	if srv.calls != 1 {
		t.Errorf("GetCapabilities called %d times, want 1", srv.calls)
	}
	assertMatchesResponse(t, stdout.Bytes())
}

func TestPrintHandlerError(t *testing.T) {
	srv := &fakeServer{err: errors.New("ACME_REGION not set")}
	var stdout, stderr bytes.Buffer

	code := printcaps.Print(context.Background(), &stdout, &stderr, srv.GetCapabilities)

	if code == 0 {
		t.Fatal("exit code = 0, want non-zero")
	}
	if stdout.Len() != 0 {
		t.Errorf("stdout = %q, want empty", stdout.String())
	}
	if !strings.Contains(stderr.String(), "ACME_REGION not set") {
		t.Errorf("stderr = %q, want handler error", stderr.String())
	}
}

func TestPrintNilResponse(t *testing.T) {
	handler := func(context.Context, *getCapabilitiesRequest) (*dynamicpb.Message, error) { return nil, nil }
	var stdout, stderr bytes.Buffer

	if code := printcaps.Print(context.Background(), &stdout, &stderr, handler); code == 0 {
		t.Fatal("exit code = 0, want non-zero")
	}
	if stdout.Len() != 0 {
		t.Errorf("stdout = %q, want empty", stdout.String())
	}
}

func assertMatchesResponse(t *testing.T, out []byte) {
	t.Helper()
	got := dynamicpb.NewMessage(responseDescriptor)
	if err := protojson.Unmarshal(out, got); err != nil {
		t.Fatalf("stdout is not valid GetCapabilitiesResponse JSON: %v\n%s", err, out)
	}
	if !proto.Equal(got, sampleResponse()) {
		t.Errorf("printed response differs from GetCapabilities\ngot:  %s\nwant: %s", out, protojson.Format(sampleResponse()))
	}
}

const (
	helperEnv   = "PRINTCAPS_TEST_HELPER"
	dialAddrEnv = "PRINTCAPS_TEST_DIAL_ADDR"
	failEnv     = "PRINTCAPS_TEST_FAIL"
)

// TestMain doubles as a connector main when re-executed by the subprocess
// tests: it calls Handle first, then does what a shell would do next and
// connects to a stand-in discovery listener.
func TestMain(m *testing.M) {
	if os.Getenv(helperEnv) == "1" {
		connectorMain()
		return
	}
	os.Exit(m.Run())
}

func connectorMain() {
	srv := &fakeServer{}
	if os.Getenv(failEnv) == "1" {
		srv.err = errors.New("capabilities need config")
	}
	printcaps.Handle(srv.GetCapabilities)

	conn, err := net.DialTimeout("tcp", os.Getenv(dialAddrEnv), 5*time.Second)
	if err != nil {
		_, _ = os.Stderr.WriteString("register: " + err.Error() + "\n")
		os.Exit(3)
	}
	_ = conn.Close()
	_, _ = os.Stdout.WriteString("serving\n")
	os.Exit(0)
}

type runResult struct {
	code        int
	stdout      string
	stderr      string
	connections int
}

func runConnector(t *testing.T, fail bool, args ...string) runResult {
	t.Helper()
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = ln.Close() }()
	accepted := make(chan struct{}, 16)
	go func() {
		for {
			c, err := ln.Accept()
			if err != nil {
				return
			}
			accepted <- struct{}{}
			_ = c.Close()
		}
	}()

	cmd := exec.Command(os.Args[0], args...)
	cmd.Env = append(os.Environ(), helperEnv+"=1", dialAddrEnv+"="+ln.Addr().String())
	if fail {
		cmd.Env = append(cmd.Env, failEnv+"=1")
	}
	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	err = cmd.Run()

	res := runResult{stdout: stdout.String(), stderr: stderr.String()}
	var exitErr *exec.ExitError
	switch {
	case errors.As(err, &exitErr):
		res.code = exitErr.ExitCode()
	case err != nil:
		t.Fatal(err)
	}
	for {
		select {
		case <-accepted:
			res.connections++
		case <-time.After(200 * time.Millisecond):
			return res
		}
	}
}

func TestHandleWithoutFlagContinuesStartup(t *testing.T) {
	res := runConnector(t, false)

	if res.code != 0 || res.stdout != "serving\n" {
		t.Fatalf("code = %d, stdout = %q, stderr = %q", res.code, res.stdout, res.stderr)
	}
	if res.connections != 1 {
		t.Errorf("connections = %d, want 1", res.connections)
	}
}

func TestHandleFlagPrintsAndExitsBeforeStartup(t *testing.T) {
	res := runConnector(t, false, printcaps.Flag)

	if res.code != 0 {
		t.Fatalf("exit code = %d, stderr = %q", res.code, res.stderr)
	}
	if res.stderr != "" {
		t.Errorf("stderr = %q, want empty", res.stderr)
	}
	if res.connections != 0 {
		t.Errorf("connector made %d network connections, want 0", res.connections)
	}
	assertMatchesResponse(t, []byte(res.stdout))
}

func TestHandleFlagFailureExitsNonZero(t *testing.T) {
	res := runConnector(t, true, printcaps.Flag)

	if res.code == 0 {
		t.Fatal("exit code = 0, want non-zero")
	}
	if res.stdout != "" {
		t.Errorf("stdout = %q, want empty", res.stdout)
	}
	if !strings.Contains(res.stderr, "capabilities need config") {
		t.Errorf("stderr = %q, want handler error", res.stderr)
	}
	if res.connections != 0 {
		t.Errorf("connector made %d network connections, want 0", res.connections)
	}
}
