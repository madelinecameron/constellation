package msgraph_test

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/madelinecameron/constellation/sdk/go/src/httpclient"
	"github.com/madelinecameron/constellation/sdk/go/src/msgraph"
	"github.com/madelinecameron/constellation/sdk/go/src/oauth"
)

func newClientForServer(t *testing.T, server *httptest.Server) *msgraph.Client {
	t.Helper()
	o := oauth.NewClient(oauth.Token{AccessToken: "tkn", ExpiresAt: time.Now().Add(time.Hour)})
	c := msgraph.NewClient(o)
	c.HTTP = httpclient.New(httpclient.Options{BaseURL: server.URL})
	c.HTTP.Sleep = func(time.Duration) {}
	return c
}

func TestEndpointsDefaults(t *testing.T) {
	if got := msgraph.TokenEndpoint(""); got != "https://login.microsoftonline.com/common/oauth2/v2.0/token" {
		t.Fatalf("default tenant: %q", got)
	}
	if got := msgraph.TokenEndpoint("tenant-1"); !strings.Contains(got, "tenant-1") {
		t.Fatalf("specific tenant: %q", got)
	}
	if got := msgraph.AuthorizeEndpoint(""); !strings.Contains(got, "authorize") {
		t.Fatalf("authorize: %q", got)
	}
}

func TestBuildOAuthClient(t *testing.T) {
	c := msgraph.BuildOAuthClient(
		map[string]interface{}{
			"access_token":  "abc",
			"refresh_token": "r",
			"expires_in":    float64(3600),
		},
		"tenant-1", "cid", "csec",
	)
	tok := c.Token()
	if tok.AccessToken != "abc" || tok.RefreshToken != "r" {
		t.Fatalf("token = %+v", tok)
	}
	if !strings.Contains(c.TokenEndpoint, "tenant-1") {
		t.Fatalf("token endpoint = %q", c.TokenEndpoint)
	}
	if c.ClientID != "cid" || c.ClientSecret != "csec" {
		t.Fatalf("client creds not propagated")
	}
}

func TestGetAttachesBearerAndPrefer(t *testing.T) {
	var seen http.Header
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		seen = r.Header
		w.Write([]byte(`{"id":"u1"}`))
	}))
	defer server.Close()
	c := newClientForServer(t, server)

	var out struct{ ID string }
	if err := c.Get(context.Background(), "/me", &out, nil); err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if seen.Get("Authorization") != "Bearer tkn" {
		t.Fatalf("auth header: %q", seen.Get("Authorization"))
	}
	if !strings.Contains(seen.Get("Prefer"), `IdType="ImmutableId"`) {
		t.Fatalf("prefer: %q", seen.Get("Prefer"))
	}
}

func TestImmutableIDsCanBeDisabled(t *testing.T) {
	var seen http.Header
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		seen = r.Header
		w.Write([]byte(`{}`))
	}))
	defer server.Close()
	c := newClientForServer(t, server)
	c.ImmutableIDs = false
	if err := c.Get(context.Background(), "/me", &struct{}{}, nil); err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if seen.Get("Prefer") != "" {
		t.Fatalf("expected no Prefer, got %q", seen.Get("Prefer"))
	}
}

func TestTimezoneAddedToPrefer(t *testing.T) {
	var seen http.Header
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		seen = r.Header
		w.Write([]byte(`{}`))
	}))
	defer server.Close()
	c := newClientForServer(t, server)
	c.Timezone = "UTC"
	if err := c.Get(context.Background(), "/me", &struct{}{}, nil); err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	prefer := seen.Get("Prefer")
	if !strings.Contains(prefer, `outlook.timezone="UTC"`) {
		t.Fatalf("prefer = %q", prefer)
	}
	if !strings.Contains(prefer, `IdType="ImmutableId"`) {
		t.Fatalf("prefer = %q", prefer)
	}
}

func TestExtraPreferMerged(t *testing.T) {
	var seen http.Header
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		seen = r.Header
		w.Write([]byte(`{}`))
	}))
	defer server.Close()
	c := newClientForServer(t, server)
	if err := c.Get(context.Background(), "/me", &struct{}{}, http.Header{"Prefer": {`outlook.body-content-type="text"`}}); err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	prefer := seen.Get("Prefer")
	if !strings.Contains(prefer, `IdType="ImmutableId"`) || !strings.Contains(prefer, `outlook.body-content-type="text"`) {
		t.Fatalf("prefer = %q", prefer)
	}
}

func TestIterPagesFollowsNextLink(t *testing.T) {
	hits := 0
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hits++
		if hits == 1 {
			w.Write([]byte(`{"value":[{"id":1},{"id":2}],"@odata.nextLink":"` + serverURL(r) + `/me/messages?p=2"}`))
			return
		}
		w.Write([]byte(`{"value":[{"id":3}]}`))
	}))
	defer server.Close()
	c := newClientForServer(t, server)

	var ids []int
	err := c.IterItems(context.Background(), "/me/messages", nil, func(item json.RawMessage) error {
		var v struct{ ID int }
		if err := json.Unmarshal(item, &v); err != nil {
			return err
		}
		ids = append(ids, v.ID)
		return nil
	})
	if err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if len(ids) != 3 {
		t.Fatalf("ids = %v", ids)
	}
	if hits != 2 {
		t.Fatalf("expected 2 hits, got %d", hits)
	}
}

func TestDeltaSinglePage(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Write([]byte(`{"value":[{"id":"m1"},{"id":"m2"}],"@odata.deltaLink":"https://graph.microsoft.com/v1.0/me/messages/delta?$deltatoken=t1"}`))
	}))
	defer server.Close()
	c := newClientForServer(t, server)

	items, nextDelta, err := c.Delta(context.Background(), "/me/messages/delta", nil)
	if err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if len(items) != 2 {
		t.Fatalf("items = %v", items)
	}
	if !strings.Contains(nextDelta, "deltatoken=t1") {
		t.Fatalf("nextDelta = %q", nextDelta)
	}
}

func TestDeltaPaginated(t *testing.T) {
	hits := 0
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hits++
		if hits == 1 {
			w.Write([]byte(`{"value":[{"id":"m1"}],"@odata.nextLink":"` + serverURL(r) + `/me/messages/delta?$skiptoken=s1"}`))
			return
		}
		w.Write([]byte(`{"value":[{"id":"m2"}],"@odata.deltaLink":"https://graph.microsoft.com/v1.0/me/messages/delta?$deltatoken=t2"}`))
	}))
	defer server.Close()
	c := newClientForServer(t, server)

	items, nextDelta, err := c.Delta(context.Background(), "/me/messages/delta", nil)
	if err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if len(items) != 2 {
		t.Fatalf("items = %d", len(items))
	}
	if !strings.Contains(nextDelta, "deltatoken=t2") {
		t.Fatalf("nextDelta = %q", nextDelta)
	}
}

func TestClientFromCredentials(t *testing.T) {
	c := msgraph.ClientFromCredentials(
		map[string]interface{}{"access_token": "x"},
		"common", "", "",
	)
	if c.OAuth.Token().AccessToken != "x" {
		t.Fatalf("token = %+v", c.OAuth.Token())
	}
}

// serverURL extracts the test server's base URL from a request — needed because
// httptest.Server.URL isn't visible inside the handler closure cleanly.
func serverURL(r *http.Request) string {
	scheme := "http"
	if r.TLS != nil {
		scheme = "https"
	}
	return scheme + "://" + r.Host
}
