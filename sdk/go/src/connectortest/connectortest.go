// Package connectortest provides test helpers for connector adapters.
//
// Two pieces:
//   - LoadFixture to read recorded HTTP responses from a connector's fixtures/
//     directory.
//   - RoutedServer / SequenceServer for canned httptest.Server responses.
//
// Convention:
//
//	connector-foo/
//	  adapter/
//	    adapter.go
//	    adapter_test.go
//	  fixtures/
//	    list_things.json
//	    things/create_response.json
//
// In adapter_test.go:
//
//	body := connectortest.LoadFixture(t, "list_things.json")
//	server := connectortest.SequenceServer(t, []connectortest.Response{
//	    {Status: 200, Body: body},
//	})
package connectortest

import (
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
)

// LoadFixture reads a fixture relative to the test file's "fixtures" directory.
//
// Walks up from the working directory to find a "fixtures" sibling. Pass path
// parts joined under fixtures/. JSON files are returned as []byte; callers
// unmarshal as needed.
func LoadFixture(t *testing.T, parts ...string) []byte {
	t.Helper()
	root := findFixturesDir(t)
	full := filepath.Join(append([]string{root}, parts...)...)
	data, err := os.ReadFile(full)
	if err != nil {
		t.Fatalf("load fixture %s: %v", full, err)
	}
	return data
}

func findFixturesDir(t *testing.T) string {
	t.Helper()
	cwd, err := os.Getwd()
	if err != nil {
		t.Fatalf("getwd: %v", err)
	}
	dir := cwd
	for i := 0; i < 5; i++ {
		candidate := filepath.Join(dir, "fixtures")
		if info, err := os.Stat(candidate); err == nil && info.IsDir() {
			return candidate
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			break
		}
		dir = parent
	}
	t.Fatalf("no fixtures/ directory found from %s", cwd)
	return ""
}

// Response describes a canned HTTP response.
type Response struct {
	Status  int
	Body    []byte
	Headers http.Header
}

// SequenceServer returns an httptest.Server that returns the given responses
// in order. Test fails if more requests arrive than responses defined.
func SequenceServer(t *testing.T, responses []Response) *httptest.Server {
	t.Helper()
	var idx int32
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		i := atomic.AddInt32(&idx, 1) - 1
		if int(i) >= len(responses) {
			t.Errorf("more requests than fixtures: %d > %d", i+1, len(responses))
			http.Error(w, "no fixture", 500)
			return
		}
		writeResponse(w, responses[i])
	}))
	t.Cleanup(server.Close)
	return server
}

// Route maps a method+suffix to a Response.
type Route struct {
	Method     string
	PathSuffix string
	Response   Response
}

// RoutedServer returns an httptest.Server that matches each incoming request
// to the first Route whose method matches and whose URL ends with PathSuffix.
// Unmatched requests fail the test.
func RoutedServer(t *testing.T, routes []Route) *httptest.Server {
	t.Helper()
	var mu sync.Mutex
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		defer mu.Unlock()
		for _, route := range routes {
			if !strings.EqualFold(route.Method, r.Method) {
				continue
			}
			if strings.HasSuffix(r.URL.RequestURI(), route.PathSuffix) {
				writeResponse(w, route.Response)
				return
			}
		}
		t.Errorf("unmatched request: %s %s", r.Method, r.URL.RequestURI())
		http.Error(w, "unmatched", 500)
	}))
	t.Cleanup(server.Close)
	return server
}

func writeResponse(w http.ResponseWriter, resp Response) {
	for k, vs := range resp.Headers {
		for _, v := range vs {
			w.Header().Add(k, v)
		}
	}
	status := resp.Status
	if status == 0 {
		status = 200
	}
	w.WriteHeader(status)
	if len(resp.Body) > 0 {
		w.Write(resp.Body)
	}
}
