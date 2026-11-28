// Package satruntime is the sat runtime: it starts the connector as a child
// process, checks it against sat.yaml and sat.lock, and serves the declared
// capabilities as MCP tools, passing each call through schema validation,
// policy and rate limiting before it reaches the connector.
package satruntime

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"os"
	"slices"
	"strconv"
	"strings"
	"syscall"
	"time"

	"github.com/madelinecameron/constellation/internal/connectorclient"
	"github.com/madelinecameron/constellation/internal/credentials"
)

// Environment variables the runtime reads. The connector reads its own,
// such as PORT; the runtime never does.
const (
	EnvManifest      = "SAT_MANIFEST"
	EnvLock          = "SAT_LOCK"
	EnvConnectorCmd  = "SAT_CONNECTOR_CMD"
	EnvConnectorAddr = "SAT_CONNECTOR_ADDR"
	EnvListenAddr    = "SAT_LISTEN_ADDR"
	EnvAuthToken     = "SAT_AUTH_TOKEN"
	// EnvAllowUnauthenticated set to 1 lets the runtime start without
	// EnvAuthToken and serve /mcp to anyone who can reach it.
	EnvAllowUnauthenticated = "SAT_ALLOW_UNAUTHENTICATED"
	EnvMaxRequest           = "SAT_MAX_REQUEST_BYTES"
	EnvApprovalTimeout      = "SAT_APPROVAL_TIMEOUT"
	EnvMaxSessions          = "SAT_MAX_SESSIONS"
	EnvMaxPendingApprovals  = "SAT_MAX_PENDING_APPROVALS"

	DefaultManifestPath = "/sat/sat.yaml"
	DefaultLockPath     = "/sat/sat.lock"
	DefaultListenAddr   = ":8080"
	DefaultMaxRequest   = 1 << 20
	// DefaultMaxSessions caps open MCP sessions.
	DefaultMaxSessions = 64
	// DefaultSessionIdleTimeout closes a session that has had no request
	// for this long. A call waiting for approval keeps its session open.
	DefaultSessionIdleTimeout = 30 * time.Minute

	// DefaultCredentialsWait is how long a runtime configured from the
	// environment waits for its credentials file.
	DefaultCredentialsWait = 60 * time.Second

	// MinAuthTokenLen is the shortest EnvAuthToken the runtime accepts.
	MinAuthTokenLen = 32
)

// Config is how the runtime is started.
type Config struct {
	ManifestPath    string
	LockPath        string
	CredentialsPath string
	// ConnectorCmd is the connector's argv, run in the working directory.
	ConnectorCmd  []string
	ConnectorEnv  []string
	ConnectorAddr string
	ListenAddr    string
	// AuthToken is the bearer token /mcp requires. Run refuses to start
	// without one unless AllowUnauthenticated is set.
	AuthToken            string
	AllowUnauthenticated bool
	// EgressUnenforced lets the connector reach any host. Without it Run
	// refuses to start unless it can restrict the connector to the
	// manifest's egress hosts, which needs root and CAP_NET_ADMIN.
	EgressUnenforced bool
	// EgressAllowPrivate lets egress hosts resolve to private and unique
	// local addresses.
	EgressAllowPrivate bool
	// MaxRequestBytes caps an /mcp request body.
	MaxRequestBytes int64
	// ApprovalTimeout bounds how long a call waits for the human to approve
	// it.
	ApprovalTimeout time.Duration
	// MaxPendingApprovals caps the calls one session may have waiting for
	// approval.
	MaxPendingApprovals int
	// MaxSessions caps open MCP sessions; SessionIdleTimeout closes idle
	// ones.
	MaxSessions        int
	SessionIdleTimeout time.Duration

	// CredentialsWait is how long the runtime waits for a missing
	// credentials file to appear, for a sat whose credentials are written
	// into the container after it starts.
	CredentialsWait time.Duration

	// DialTimeout bounds how long the connector has to start serving.
	DialTimeout time.Duration
	// ShutdownTimeout bounds how long the connector has to exit after a
	// forwarded signal before it is killed.
	ShutdownTimeout time.Duration

	Logger *slog.Logger
	// ConnectorOutput receives the connector's stdout and stderr.
	ConnectorOutput io.Writer
	// Reap makes the runtime reap every child process, not only the
	// connector. ConfigFromEnv sets it when the runtime is PID 1.
	Reap bool
	// HTTPClient is used for OAuth token refreshes.
	HTTPClient *http.Client
	Now        func() time.Time
	// Listening, if set, is called with the MCP listener's address once it
	// is open.
	Listening func(addr net.Addr)
}

// ConfigFromEnv builds a Config from the environment.
func ConfigFromEnv(getenv func(string) string, environ []string) (Config, error) {
	cfg := Config{
		ManifestPath:    orDefault(getenv(EnvManifest), DefaultManifestPath),
		LockPath:        orDefault(getenv(EnvLock), DefaultLockPath),
		CredentialsPath: orDefault(getenv(credentials.PathEnv), credentials.DefaultPath),
		ConnectorCmd:    strings.Fields(getenv(EnvConnectorCmd)),
		ConnectorEnv:    childEnv(environ),
		ListenAddr:      orDefault(getenv(EnvListenAddr), DefaultListenAddr),
		AuthToken:       getenv(EnvAuthToken),
		MaxRequestBytes: DefaultMaxRequest,
		CredentialsWait: DefaultCredentialsWait,
		Reap:            os.Getpid() == 1,
	}
	var problems []string
	if len(cfg.ConnectorCmd) == 0 {
		problems = append(problems, EnvConnectorCmd+" must be set")
	}
	switch v := getenv(EnvAllowUnauthenticated); v {
	case "":
		if cfg.AuthToken == "" {
			problems = append(problems, fmt.Sprintf("%s must be set, or %s=1 to serve /mcp without authentication", EnvAuthToken, EnvAllowUnauthenticated))
		}
	case "1":
		cfg.AllowUnauthenticated = true
	default:
		problems = append(problems, fmt.Sprintf("%s must be 1 or unset, not %q", EnvAllowUnauthenticated, v))
	}
	if err := checkAuthToken(cfg.AuthToken); err != nil {
		problems = append(problems, err.Error())
	}
	switch v := getenv(EnvEgressUnenforced); v {
	case "":
	case "1":
		cfg.EgressUnenforced = true
	default:
		problems = append(problems, fmt.Sprintf("%s must be 1 or unset, not %q", EnvEgressUnenforced, v))
	}
	switch v := getenv(EnvEgressAllowPrivate); v {
	case "":
	case "1":
		cfg.EgressAllowPrivate = true
	default:
		problems = append(problems, fmt.Sprintf("%s must be 1 or unset, not %q", EnvEgressAllowPrivate, v))
	}
	addr, err := connectorAddr(getenv(EnvConnectorAddr), getenv("BIND_HOST"), getenv("PORT"))
	if err != nil {
		problems = append(problems, err.Error())
	}
	cfg.ConnectorAddr = addr
	if v := getenv(EnvMaxRequest); v != "" {
		n, err := strconv.ParseInt(v, 10, 64)
		if err != nil || n <= 0 {
			problems = append(problems, fmt.Sprintf("%s must be a positive number of bytes, not %q", EnvMaxRequest, v))
		}
		cfg.MaxRequestBytes = n
	}
	if v := getenv(EnvApprovalTimeout); v != "" {
		d, err := time.ParseDuration(v)
		if err != nil || d <= 0 {
			problems = append(problems, fmt.Sprintf("%s must be a positive duration such as 5m, not %q", EnvApprovalTimeout, v))
		}
		cfg.ApprovalTimeout = d
	}
	if v := getenv(EnvMaxSessions); v != "" {
		n, err := strconv.Atoi(v)
		if err != nil || n <= 0 {
			problems = append(problems, fmt.Sprintf("%s must be a positive number, not %q", EnvMaxSessions, v))
		}
		cfg.MaxSessions = n
	}
	if v := getenv(EnvMaxPendingApprovals); v != "" {
		n, err := strconv.Atoi(v)
		if err != nil || n <= 0 {
			problems = append(problems, fmt.Sprintf("%s must be a positive number, not %q", EnvMaxPendingApprovals, v))
		}
		cfg.MaxPendingApprovals = n
	}
	if len(problems) > 0 {
		return Config{}, errors.New(strings.Join(problems, "; "))
	}
	return cfg, nil
}

// connectorAddr is the address to dial the connector on. The connector
// listens on BIND_HOST and PORT, so without SAT_CONNECTOR_ADDR the address
// is derived from them, and an address that disagrees with them is an
// error rather than a connector that is never reached.
func connectorAddr(addr, bindHost, port string) (string, error) {
	dialHost := dialable(bindHost)
	if addr == "" {
		if port == "" {
			return "", fmt.Errorf("%s or PORT must be set", EnvConnectorAddr)
		}
		return net.JoinHostPort(dialHost, port), nil
	}
	host, addrPort, err := net.SplitHostPort(addr)
	if err != nil {
		return "", fmt.Errorf("%s: %w", EnvConnectorAddr, err)
	}
	if port != "" && addrPort != port {
		return "", fmt.Errorf("%s is %s but the connector listens on PORT %s; set %s=%s or unset it",
			EnvConnectorAddr, addr, port, EnvConnectorAddr, net.JoinHostPort(dialHost, port))
	}
	if bindHost != "" && dialHost == bindHost && host != bindHost {
		return "", fmt.Errorf("%s is %s but the connector listens on BIND_HOST %s", EnvConnectorAddr, addr, bindHost)
	}
	return addr, nil
}

// checkAuthToken rejects a set token too short to resist guessing.
func checkAuthToken(token string) error {
	if token != "" && len(token) < MinAuthTokenLen {
		return fmt.Errorf("%s must be at least %d characters, not %d", EnvAuthToken, MinAuthTokenLen, len(token))
	}
	return nil
}

func orDefault(v, def string) string {
	if v == "" {
		return def
	}
	return v
}

func (c *Config) setDefaults() {
	if c.MaxRequestBytes == 0 {
		c.MaxRequestBytes = DefaultMaxRequest
	}
	if c.ApprovalTimeout == 0 {
		c.ApprovalTimeout = DefaultApprovalTimeout
	}
	if c.MaxPendingApprovals == 0 {
		c.MaxPendingApprovals = DefaultMaxPendingApprovals
	}
	if c.MaxSessions == 0 {
		c.MaxSessions = DefaultMaxSessions
	}
	if c.SessionIdleTimeout == 0 {
		c.SessionIdleTimeout = DefaultSessionIdleTimeout
	}
	if c.DialTimeout == 0 {
		c.DialTimeout = 2 * time.Minute
	}
	if c.ShutdownTimeout == 0 {
		c.ShutdownTimeout = 20 * time.Second
	}
	if c.Logger == nil {
		c.Logger = slog.New(slog.NewJSONHandler(os.Stdout, nil))
	}
	if c.ConnectorOutput == nil {
		c.ConnectorOutput = os.Stderr
	}
	if c.Now == nil {
		c.Now = time.Now
	}
}

// ErrConnectorExited means the connector stopped on its own.
var ErrConnectorExited = errors.New("connector exited")

// Run starts the sat and serves until a signal arrives on signals, which it
// forwards to the connector before shutting down, or until the connector
// exits on its own. It returns nil only after a signalled shutdown.
func Run(ctx context.Context, cfg Config, signals <-chan os.Signal) error {
	cfg.setDefaults()
	log := cfg.Logger
	if cfg.AuthToken == "" {
		if !cfg.AllowUnauthenticated {
			return fmt.Errorf("%s must be set, or %s=1 to serve /mcp without authentication", EnvAuthToken, EnvAllowUnauthenticated)
		}
		log.Warn("serving /mcp without authentication", slog.String("reason", EnvAllowUnauthenticated+"=1"))
	}
	if err := checkAuthToken(cfg.AuthToken); err != nil {
		return err
	}
	root := os.Geteuid() == 0
	if cfg.EgressUnenforced {
		log.Warn("egress is not enforced: the connector can reach any host", slog.String("reason", EnvEgressUnenforced+"=1"))
	} else if !root {
		return fmt.Errorf("enforcing egress needs the runtime started as root, to tell the connector's traffic apart by its uid %d; set %s=1 to run without", ConnectorUID, EnvEgressUnenforced)
	}
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()

	// Started as root, the runtime reads the credentials as RuntimeUID,
	// checks ConnectorUID cannot read them, restricts ConnectorUID's
	// egress, starts the connector as ConnectorUID with an empty bounding
	// set and no_new_privs and drops to RuntimeUID before serving.
	var egress *egressFilter
	var s *sat
	load := func() (err error) {
		deadline := time.Now().Add(cfg.CredentialsWait)
		logged := false
		for {
			s, err = loadSat(cfg.ManifestPath, cfg.LockPath, cfg.CredentialsPath, cfg.HTTPClient, cfg.Now)
			if !errors.Is(err, errCredentialsMissing) {
				return err
			}
			if !time.Now().Before(deadline) {
				if cfg.CredentialsWait > 0 {
					return fmt.Errorf("%w after waiting %s; sat up writes it once the container has started, so start the sat with sat up", err, cfg.CredentialsWait)
				}
				return err
			}
			if !logged {
				log.Info("waiting for the credentials file", slog.String("path", cfg.CredentialsPath))
				logged = true
			}
			select {
			case <-ctx.Done():
				return ctx.Err()
			case sig := <-signals:
				return fmt.Errorf("stopped by %v while waiting for the credentials file", sig)
			case <-time.After(200 * time.Millisecond):
			}
		}
	}
	var cred *syscall.Credential
	if root {
		if err := asRuntimeUser(load); err != nil {
			return err
		}
		if len(s.manifest.Credentials) > 0 {
			if err := checkConnectorCannotRead(cfg.CredentialsPath); err != nil {
				return err
			}
		}
		if !cfg.EgressUnenforced {
			var err error
			if egress, err = enforceEgress(ctx, s.manifest.Egress, cfg.EgressAllowPrivate, log, cfg.Now); err != nil {
				return fmt.Errorf("enforcing egress needs CAP_NET_ADMIN (set %s=1 to run without): %w", EnvEgressUnenforced, err)
			}
		}
		if err := dropBoundingSet(); err != nil {
			return err
		}
		if err := forbidNewPrivileges(); err != nil {
			return err
		}
		cred = connectorCredential
	} else {
		if err := load(); err != nil {
			return err
		}
		log.Warn("runtime is not root, so the connector runs as the same user and can read the credentials file")
	}

	lis, err := net.Listen("tcp", cfg.ListenAddr)
	if err != nil {
		return err
	}
	if cfg.Listening != nil {
		cfg.Listening(lis.Addr())
	}

	child, err := startChild(cfg.ConnectorCmd, cfg.ConnectorEnv, cfg.ConnectorOutput, cfg.Reap, cred)
	if err != nil {
		_ = lis.Close()
		return err
	}
	stopChild := func() {
		if err := child.stop(syscall.SIGTERM, cfg.ShutdownTimeout); err != nil {
			log.Warn("stopping connector", slog.String("error", err.Error()))
		}
	}
	if root {
		if err := dropPrivileges(egress != nil); err != nil {
			_ = lis.Close()
			stopChild()
			return err
		}
	}
	log.Info("connector started", slog.Int("pid", child.pid()), slog.String("command", cfg.ConnectorCmd[0]))

	httpSrv := newHTTPServer(cfg.AuthToken, cfg.MaxRequestBytes, log)
	httpSrv.maxSessions = cfg.MaxSessions
	httpSrv.sessionIdle = cfg.SessionIdleTimeout
	server := newServer(httpSrv.Handler())
	serveErr := make(chan error, 1)
	go func() { serveErr <- server.Serve(lis) }()
	defer func() {
		shutdownCtx, cancel := context.WithTimeout(context.WithoutCancel(ctx), 5*time.Second)
		defer cancel()
		_ = server.Shutdown(shutdownCtx)
	}()

	type dialed struct {
		client *connectorclient.Client
		err    error
	}
	dialCtx, cancelDial := context.WithTimeout(ctx, cfg.DialTimeout)
	defer cancelDial()
	ready := make(chan dialed, 1)
	go func() {
		client, h, err := connect(dialCtx, cfg, s)
		if err == nil {
			httpSrv.setReady(h)
		}
		ready <- dialed{client, err}
	}()

	var client *connectorclient.Client
	for client == nil {
		select {
		case d := <-ready:
			if d.err != nil {
				stopChild()
				return d.err
			}
			client = d.client
			log.Info("sat ready", slog.String("sat", s.manifest.Name), slog.Int("tools", len(s.manifest.Capabilities)))
		case sig := <-signals:
			cancelDial()
			return shutdown(log, child, sig, cfg.ShutdownTimeout)
		case <-child.Done():
			cancelDial()
			return childExited(child)
		case err := <-serveErr:
			stopChild()
			return fmt.Errorf("mcp listener: %w", err)
		case <-ctx.Done():
			stopChild()
			return ctx.Err()
		}
	}
	defer func() { _ = client.Close() }()

	select {
	case sig := <-signals:
		return shutdown(log, child, sig, cfg.ShutdownTimeout)
	case <-child.Done():
		return childExited(child)
	case err := <-serveErr:
		stopChild()
		return fmt.Errorf("mcp listener: %w", err)
	case <-ctx.Done():
		stopChild()
		return ctx.Err()
	}
}

// newServer serves h with timeouts on reading requests and on idle
// connections, but none on writing, which would cut off slow tool calls.
func newServer(h http.Handler) *http.Server {
	return &http.Server{
		Handler:           h,
		ReadHeaderTimeout: 10 * time.Second,
		ReadTimeout:       time.Minute,
		IdleTimeout:       2 * time.Minute,
	}
}

// connect dials the connector, checks its capabilities against the lock and
// builds the call handler.
func connect(ctx context.Context, cfg Config, s *sat) (*connectorclient.Client, *Handler, error) {
	client, err := connectorclient.Dial(ctx, cfg.ConnectorAddr)
	if err != nil {
		return nil, nil, err
	}
	decls, err := client.GetCapabilities(ctx)
	if err != nil {
		_ = client.Close()
		return nil, nil, fmt.Errorf("listing connector capabilities: %w", err)
	}
	tools, err := checkCapabilities(s.manifest, s.lock, decls)
	if err != nil {
		_ = client.Close()
		return nil, nil, err
	}
	h := newHandler(s, tools, client, cfg.Logger, cfg.Now)
	h.approvalTimeout = cfg.ApprovalTimeout
	h.pending = newPendingApprovals(cfg.MaxPendingApprovals)
	return client, h, nil
}

func newHandler(s *sat, tools map[string]*tool, exec Executor, log *slog.Logger, now func() time.Time) *Handler {
	h := &Handler{
		name:            s.manifest.Name,
		version:         s.manifest.Version,
		tools:           tools,
		policy:          s.policy,
		exec:            exec,
		creds:           s.creds,
		approvalTimeout: DefaultApprovalTimeout,
		pending:         newPendingApprovals(DefaultMaxPendingApprovals),
		log:             log,
		now:             now,
	}
	for _, c := range s.manifest.Capabilities {
		h.order = append(h.order, c.Name)
	}
	slices.Sort(h.order)
	if rpm := s.manifest.Limits.RatePerMinute; rpm > 0 {
		h.limiter = newRateLimiter(rpm, now)
	}
	return h
}

func shutdown(log *slog.Logger, child *supervisor, sig os.Signal, grace time.Duration) error {
	log.Info("shutting down", slog.String("signal", sig.String()))
	return child.stop(sig, grace)
}

func childExited(child *supervisor) error {
	if err := child.Err(); err != nil {
		return fmt.Errorf("%w: %v", ErrConnectorExited, err)
	}
	return fmt.Errorf("%w with status 0", ErrConnectorExited)
}
