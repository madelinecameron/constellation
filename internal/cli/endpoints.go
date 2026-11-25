package cli

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"net"
	"os"
	"path/filepath"
	"strconv"

	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/strictjson"
)

// firstPort is where sat up starts looking for a free port for a sat.
const firstPort = 20000

// Endpoint is where a started sat serves MCP and the bearer token it
// requires.
type Endpoint struct {
	Port  int    `json:"port"`
	Token string `json:"token"`
}

// URL is the endpoint's MCP URL.
func (e Endpoint) URL() string {
	return "http://" + net.JoinHostPort("127.0.0.1", strconv.Itoa(e.Port)) + "/mcp"
}

// Endpoints maps sat names to their endpoints. sat up assigns each sat a
// port and token once and keeps them in endpoints.json, so agents set up
// with sat connect keep working across restarts.
type Endpoints map[string]Endpoint

func loadEndpoints(h home.Home) (Endpoints, error) {
	data, err := os.ReadFile(h.EndpointsPath())
	if errors.Is(err, os.ErrNotExist) {
		return Endpoints{}, nil
	}
	if err != nil {
		return nil, err
	}
	eps := Endpoints{}
	if err := strictjson.Decode(data, &eps); err != nil {
		return nil, fmt.Errorf("%s: %w", h.EndpointsPath(), err)
	}
	return eps, nil
}

func (eps Endpoints) save(h home.Home) error {
	data, err := json.MarshalIndent(eps, "", "  ")
	if err != nil {
		return err
	}
	return writeRunFile(h, h.EndpointsPath(), append(data, '\n'))
}

// writeRunFile replaces path, in h's run directory, with data readable only
// by the user.
func writeRunFile(h home.Home, path string, data []byte) error {
	if err := os.MkdirAll(h.RunDir(), 0o700); err != nil {
		return err
	}
	tmp, err := os.CreateTemp(h.RunDir(), "."+filepath.Base(path)+".*")
	if err != nil {
		return err
	}
	defer func() { _ = os.Remove(tmp.Name()) }()
	if _, err := tmp.Write(data); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Close(); err != nil {
		return err
	}
	return os.Rename(tmp.Name(), path)
}

// assign gives name a port and a token unless it has them. The port is the
// first from firstPort up that no other sat has and that is free on
// 127.0.0.1.
func (eps Endpoints) assign(name string) error {
	if _, ok := eps[name]; ok {
		return nil
	}
	taken := map[int]bool{}
	for _, ep := range eps {
		taken[ep.Port] = true
	}
	port := firstPort
	for ; port <= 65535; port++ {
		if !taken[port] && portFree(port) {
			break
		}
	}
	if port > 65535 {
		return errors.New("no free port on 127.0.0.1")
	}
	token := make([]byte, 32)
	if _, err := rand.Read(token); err != nil {
		return err
	}
	eps[name] = Endpoint{Port: port, Token: hex.EncodeToString(token)}
	return nil
}

func portFree(port int) bool {
	l, err := net.Listen("tcp", net.JoinHostPort("127.0.0.1", strconv.Itoa(port)))
	if err != nil {
		return false
	}
	_ = l.Close()
	return true
}
