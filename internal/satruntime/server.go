package satruntime

import (
	"bytes"
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"github.com/madelinecameron/constellation/internal/manifest"
)

// MCPServer returns an MCP server that lists the declared capabilities as
// tools and sends every tools/call, declared or not, through Call.
func (h *Handler) MCPServer() *mcp.Server {
	s := mcp.NewServer(&mcp.Implementation{Name: h.name, Version: h.version}, &mcp.ServerOptions{
		Capabilities: &mcp.ServerCapabilities{Tools: &mcp.ToolCapabilities{}},
	})
	for _, c := range h.order {
		t := h.tools[c]
		s.AddTool(&mcp.Tool{
			Name:        c,
			Description: t.description,
			InputSchema: t.schema.advertised(),
			Annotations: annotations(t.capability.Effect),
		}, func(ctx context.Context, req *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
			return h.Call(ctx, approverOf(req), req.Params.Name, req.Params.Arguments), nil
		})
	}
	s.AddReceivingMiddleware(func(next mcp.MethodHandler) mcp.MethodHandler {
		return func(ctx context.Context, method string, req mcp.Request) (mcp.Result, error) {
			if call, ok := req.(*mcp.CallToolRequest); ok && method == "tools/call" {
				if _, declared := h.tools[call.Params.Name]; !declared {
					return h.Call(ctx, approverOf(call), call.Params.Name, call.Params.Arguments), nil
				}
			}
			return next(ctx, method, req)
		}
	})
	return s
}

func annotations(e manifest.Effect) *mcp.ToolAnnotations {
	switch e {
	case manifest.EffectRead:
		return &mcp.ToolAnnotations{ReadOnlyHint: true}
	case manifest.EffectWrite:
		return &mcp.ToolAnnotations{DestructiveHint: new(false)}
	default:
		return &mcp.ToolAnnotations{DestructiveHint: new(true)}
	}
}

// toolDescription gives the connector's description the destructive prefix
// exactly when the manifest's effect is destructive. Connectors mark every
// change destructive, so without this a write tool would carry the prefix
// while its annotations say it is not destructive.
func toolDescription(e manifest.Effect, connector string) string {
	d := strings.TrimPrefix(connector, manifest.DestructivePrefix)
	if e == manifest.EffectDestructive {
		return manifest.DestructivePrefix + d
	}
	return d
}

// unauthorizedLogEvery is how often at most an unauthorized request is
// logged. Anyone who can reach the port can send them.
const unauthorizedLogEvery = 10 * time.Second

// httpServer serves /healthz, /readyz and, once a handler is set, /mcp.
type httpServer struct {
	mcp         atomic.Pointer[mcpEndpoint]
	tokenHash   []byte
	maxBody     int64
	maxSessions int
	sessionIdle time.Duration
	log         *slog.Logger
	now         func() time.Time

	// opening serializes requests that may open a session, so each one
	// sees the sessions the ones before it opened.
	opening sync.Mutex

	mu             sync.Mutex
	lastRejectLog  time.Time
	rejectsSkipped int
}

func newHTTPServer(authToken string, maxBody int64, log *slog.Logger) *httpServer {
	s := &httpServer{
		maxBody:     maxBody,
		maxSessions: DefaultMaxSessions,
		sessionIdle: DefaultSessionIdleTimeout,
		log:         log,
		now:         time.Now,
	}
	if authToken != "" {
		sum := sha256.Sum256([]byte(authToken))
		s.tokenHash = sum[:]
	}
	return s
}

// mcpEndpoint is the MCP server and the HTTP handler serving it.
type mcpEndpoint struct {
	server    *mcp.Server
	handler   http.Handler
	approvals *pendingApprovals
}

// setReady starts serving h at /mcp and reporting ready.
//
// Sessions are stateful because asking the client to approve a call is a
// request from the server to the client, which needs a session to carry
// the client's answer back.
func (s *httpServer) setReady(h *Handler) {
	srv := h.MCPServer()
	s.mcp.Store(&mcpEndpoint{
		server:    srv,
		approvals: h.pending,
		handler: mcp.NewStreamableHTTPHandler(func(*http.Request) *mcp.Server { return srv }, &mcp.StreamableHTTPOptions{
			MaxRequestBodyBytes: s.maxBody,
			SessionTimeout:      s.sessionIdle,
		}),
	})
}

// sessions counts the open sessions.
func (e *mcpEndpoint) sessions() int {
	n := 0
	for range e.server.Sessions() {
		n++
	}
	return n
}

func (s *httpServer) ready() bool { return s.mcp.Load() != nil }

func (s *httpServer) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		_, _ = w.Write([]byte("ok\n"))
	})
	mux.HandleFunc("GET /readyz", func(w http.ResponseWriter, _ *http.Request) {
		if !s.ready() {
			http.Error(w, "not ready", http.StatusServiceUnavailable)
			return
		}
		_, _ = w.Write([]byte("ok\n"))
	})
	mux.HandleFunc("/mcp", func(w http.ResponseWriter, r *http.Request) {
		if !s.authorized(r) {
			s.logUnauthorized(r)
			w.Header().Set("WWW-Authenticate", `Bearer realm="sat"`)
			http.Error(w, "unauthorized", http.StatusUnauthorized)
			return
		}
		e := s.mcp.Load()
		if e == nil {
			http.Error(w, "not ready", http.StatusServiceUnavailable)
			return
		}
		if r.ContentLength > s.maxBody {
			http.Error(w, "request body too large", http.StatusRequestEntityTooLarge)
			return
		}
		r.Body = http.MaxBytesReader(w, r.Body, s.maxBody)
		if r.Method == http.MethodPost && r.Header.Get("Mcp-Session-Id") == "" {
			// A request without a session ID may open one. It is read
			// before taking the lock, so a slow sender cannot hold it.
			body, err := io.ReadAll(r.Body)
			if err != nil {
				if _, ok := errors.AsType[*http.MaxBytesError](err); ok {
					http.Error(w, "request body too large", http.StatusRequestEntityTooLarge)
				} else {
					http.Error(w, "reading request body failed", http.StatusBadRequest)
				}
				return
			}
			// Only a lone initialize or server/discover, which the SDK
			// answers at once, may hold the lock. A batch could carry a
			// call that waits minutes for approval.
			if !opensSession(body) {
				http.Error(w, "a request without Mcp-Session-Id must be a single initialize or server/discover request", http.StatusBadRequest)
				return
			}
			r.Body = io.NopCloser(bytes.NewReader(body))
			s.opening.Lock()
			defer s.opening.Unlock()
			if e.sessions() >= s.maxSessions {
				w.Header().Set("Retry-After", "60")
				http.Error(w, "too many open sessions", http.StatusServiceUnavailable)
				return
			}
		}
		if r.Method == http.MethodDelete {
			// The SDK closes a session only once its calls return, so
			// stop the ones waiting for an answer the client will not give.
			e.approvals.closeSession(r.Header.Get("Mcp-Session-Id"))
		}
		e.handler.ServeHTTP(w, r)
	})
	return mux
}

// opensSession reports whether body is a lone request that may come
// without a session: initialize, or server/discover, which clients of the
// sessionless protocol send to learn that this server needs a session.
func opensSession(body []byte) bool {
	var msg struct {
		Method string `json:"method"`
	}
	return json.Unmarshal(body, &msg) == nil && (msg.Method == "initialize" || msg.Method == "server/discover")
}

// logUnauthorized logs r unless another unauthorized request was logged
// within unauthorizedLogEvery, and counts the ones it skips.
func (s *httpServer) logUnauthorized(r *http.Request) {
	s.mu.Lock()
	now := s.now()
	if !s.lastRejectLog.IsZero() && now.Sub(s.lastRejectLog) < unauthorizedLogEvery {
		s.rejectsSkipped++
		s.mu.Unlock()
		return
	}
	skipped := s.rejectsSkipped
	s.lastRejectLog, s.rejectsSkipped = now, 0
	s.mu.Unlock()
	s.log.LogAttrs(r.Context(), slog.LevelWarn, "unauthorized mcp request",
		slog.String("remote_addr", r.RemoteAddr), slog.Int("suppressed", skipped))
}

// authorized compares SHA-256 digests in constant time, so neither the
// token nor its length leaks through timing.
func (s *httpServer) authorized(r *http.Request) bool {
	if s.tokenHash == nil {
		return true
	}
	scheme, token, ok := strings.Cut(r.Header.Get("Authorization"), " ")
	if !ok || !strings.EqualFold(scheme, "Bearer") {
		return false
	}
	sum := sha256.Sum256([]byte(token))
	return subtle.ConstantTimeCompare(sum[:], s.tokenHash) == 1
}
