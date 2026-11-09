package satruntime

import (
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"log/slog"
	"net/http"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"github.com/clawband/constellation/internal/manifest"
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
			return h.Call(ctx, req.Params.Name, req.Params.Arguments), nil
		})
	}
	s.AddReceivingMiddleware(func(next mcp.MethodHandler) mcp.MethodHandler {
		return func(ctx context.Context, method string, req mcp.Request) (mcp.Result, error) {
			if call, ok := req.(*mcp.CallToolRequest); ok && method == "tools/call" {
				if _, declared := h.tools[call.Params.Name]; !declared {
					return h.Call(ctx, call.Params.Name, call.Params.Arguments), nil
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

// destructivePrefix is what the Python connector SDK puts before the
// description of a capability the connector marks destructive.
const destructivePrefix = "[Destructive — confirm with user before invoking] "

// toolDescription gives the connector's description the destructive prefix
// exactly when the manifest's effect is destructive. Connectors mark every
// change destructive, so without this a write tool would carry the prefix
// while its annotations say it is not destructive.
func toolDescription(e manifest.Effect, connector string) string {
	d := strings.TrimPrefix(connector, destructivePrefix)
	if e == manifest.EffectDestructive {
		return destructivePrefix + d
	}
	return d
}

// unauthorizedLogEvery is how often at most an unauthorized request is
// logged. Anyone who can reach the port can send them.
const unauthorizedLogEvery = 10 * time.Second

// httpServer serves /healthz, /readyz and, once a handler is set, /mcp.
type httpServer struct {
	mcp       atomic.Pointer[http.Handler]
	tokenHash []byte
	maxBody   int64
	log       *slog.Logger
	now       func() time.Time

	mu             sync.Mutex
	lastRejectLog  time.Time
	rejectsSkipped int
}

func newHTTPServer(authToken string, maxBody int64, log *slog.Logger) *httpServer {
	s := &httpServer{maxBody: maxBody, log: log, now: time.Now}
	if authToken != "" {
		sum := sha256.Sum256([]byte(authToken))
		s.tokenHash = sum[:]
	}
	return s
}

// setReady starts serving h at /mcp and reporting ready.
func (s *httpServer) setReady(h *Handler) {
	srv := h.MCPServer()
	var mh http.Handler = mcp.NewStreamableHTTPHandler(func(*http.Request) *mcp.Server { return srv }, &mcp.StreamableHTTPOptions{
		Stateless:           true,
		MaxRequestBodyBytes: s.maxBody,
	})
	s.mcp.Store(&mh)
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
		h := s.mcp.Load()
		if h == nil {
			http.Error(w, "not ready", http.StatusServiceUnavailable)
			return
		}
		if r.ContentLength > s.maxBody {
			http.Error(w, "request body too large", http.StatusRequestEntityTooLarge)
			return
		}
		r.Body = http.MaxBytesReader(w, r.Body, s.maxBody)
		(*h).ServeHTTP(w, r)
	})
	return mux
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
