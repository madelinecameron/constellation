package connectortest_test

import (
	"io"
	"net/http"
	"os"
	"path/filepath"
	"testing"

	"github.com/madelinecameron/constellation/sdk/go/src/connectortest"
)

func TestLoadFixture(t *testing.T) {
	// Create a temporary working directory with a fixtures/ subdir and chdir there.
	tmp := t.TempDir()
	fixtures := filepath.Join(tmp, "fixtures")
	if err := os.MkdirAll(fixtures, 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(fixtures, "data.json"), []byte(`{"x":1}`), 0o644); err != nil {
		t.Fatal(err)
	}

	old, _ := os.Getwd()
	t.Cleanup(func() { os.Chdir(old) })
	if err := os.Chdir(tmp); err != nil {
		t.Fatal(err)
	}

	got := connectortest.LoadFixture(t, "data.json")
	if string(got) != `{"x":1}` {
		t.Fatalf("got %q", got)
	}
}

func TestLoadFixtureNested(t *testing.T) {
	tmp := t.TempDir()
	if err := os.MkdirAll(filepath.Join(tmp, "fixtures", "sub"), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(tmp, "fixtures", "sub", "x.json"), []byte("[1,2]"), 0o644); err != nil {
		t.Fatal(err)
	}

	old, _ := os.Getwd()
	t.Cleanup(func() { os.Chdir(old) })
	if err := os.Chdir(tmp); err != nil {
		t.Fatal(err)
	}
	if got := string(connectortest.LoadFixture(t, "sub", "x.json")); got != "[1,2]" {
		t.Fatalf("got %q", got)
	}
}

func TestSequenceServerReturnsInOrder(t *testing.T) {
	server := connectortest.SequenceServer(t, []connectortest.Response{
		{Status: 200, Body: []byte("first")},
		{Status: 200, Body: []byte("second")},
	})
	for _, want := range []string{"first", "second"} {
		resp, err := http.Get(server.URL + "/x")
		if err != nil {
			t.Fatalf("unexpected: %v", err)
		}
		body, _ := io.ReadAll(resp.Body)
		resp.Body.Close()
		if string(body) != want {
			t.Fatalf("got %q want %q", body, want)
		}
	}
}

func TestRoutedServerMatchesBySuffix(t *testing.T) {
	server := connectortest.RoutedServer(t, []connectortest.Route{
		{Method: "GET", PathSuffix: "/users", Response: connectortest.Response{Status: 200, Body: []byte(`["alice"]`)}},
		{Method: "POST", PathSuffix: "/users", Response: connectortest.Response{Status: 201, Body: []byte(`{"created":true}`)}},
	})

	resp, err := http.Get(server.URL + "/api/v1/users")
	if err != nil {
		t.Fatal(err)
	}
	body, _ := io.ReadAll(resp.Body)
	resp.Body.Close()
	if string(body) != `["alice"]` {
		t.Fatalf("got %q", body)
	}

	resp, err = http.Post(server.URL+"/api/v1/users", "application/json", nil)
	if err != nil {
		t.Fatal(err)
	}
	if resp.StatusCode != 201 {
		t.Fatalf("got %d", resp.StatusCode)
	}
	resp.Body.Close()
}
