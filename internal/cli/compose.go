package cli

import (
	"bytes"
	"fmt"
	"math/big"
	"path"
	"strings"

	"go.yaml.in/yaml/v3"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/satruntime"
)

// satUser is the user sat containers start as. The runtime needs root only
// to start the connector as connectorUser, then drops it.
const satUser = "0"

// connectorUser is the user sat images run connectors as.
const connectorUser = "10002"

// Limits for containers whose sat.yaml sets none. Sat manifests cannot set a
// PID limit, so every container gets defaultPidsLimit.
const (
	defaultMemory    = "256m"
	defaultCPUs      = 0.5
	defaultPidsLimit = 512
)

type composeFile struct {
	Name     string                    `yaml:"name"`
	Services map[string]composeService `yaml:"services"`
	Networks map[string]struct{}       `yaml:"networks"`
}

type composeService struct {
	Image       string             `yaml:"image"`
	User        string             `yaml:"user"`
	ReadOnly    bool               `yaml:"read_only"`
	CapDrop     []string           `yaml:"cap_drop,flow"`
	CapAdd      []string           `yaml:"cap_add,flow"`
	SecurityOpt []string           `yaml:"security_opt,flow"`
	Tmpfs       []string           `yaml:"tmpfs,flow"`
	MemLimit    string             `yaml:"mem_limit"`
	CPUs        float64            `yaml:"cpus"`
	PidsLimit   int                `yaml:"pids_limit"`
	Restart     string             `yaml:"restart"`
	Healthcheck composeHealthcheck `yaml:"healthcheck"`
	Ports       []string           `yaml:"ports,flow"`
	Networks    []string           `yaml:"networks,flow"`
	Volumes     []composeVolume    `yaml:"volumes"`
	Environment map[string]string  `yaml:"environment"`
}

// composeHealthcheck keeps the image's healthcheck but probes every second
// during its start period, so sat up sees the sat healthy within seconds.
type composeHealthcheck struct {
	StartPeriod   string `yaml:"start_period"`
	StartInterval string `yaml:"start_interval"`
}

type composeVolume struct {
	Type     string `yaml:"type"`
	Source   string `yaml:"source,omitempty"`
	Target   string `yaml:"target"`
	ReadOnly bool   `yaml:"read_only,omitempty"`
}

// ComposeOptions configures Compose.
type ComposeOptions struct {
	Project string
	// Home holds the sat directories mounted at /sat.
	Home home.Home
	// Endpoints gives every sat its published port and bearer token.
	Endpoints Endpoints
}

// Compose renders a docker-compose.yaml that runs each sat from its
// connector's image in its own network, read-only, without privilege
// escalation and with only the capabilities the runtime needs to restrict
// the connector's egress and start it as another user with an empty
// bounding set before it drops root, with the manifest's memory and CPU
// limits (or defaults) and a PID limit. The sat's directory is mounted
// read-only at /sat. The directory of credentials.DefaultPath is a tmpfs
// that only the runtime's user can enter, which sat up writes the
// credentials into once the container has started, so they are held in
// memory only and are gone once the container stops. For the same reason a
// sat with credentials is not restarted on its own: it would wait for
// credentials that never come. The runtime is PID 1 and
// reaps orphans itself: an init would lack the CAP_KILL it needs to signal
// the runtime.
func Compose(sats []*manifest.Manifest, opts ComposeOptions) ([]byte, error) {
	f := composeFile{
		Name:     opts.Project,
		Services: map[string]composeService{},
		Networks: map[string]struct{}{},
	}
	for _, m := range sats {
		if _, dup := f.Services[m.Name]; dup {
			return nil, fmt.Errorf("two sats are named %s", m.Name)
		}
		ep, ok := opts.Endpoints[m.Name]
		if !ok {
			return nil, fmt.Errorf("%s has no port and token", m.Name)
		}
		svc := composeService{
			// connector.image is not used: sat init writes the image it
			// builds from connector.name there, and sat up runs that image.
			Image:       connectorImage(m.Connector.Name),
			User:        satUser,
			ReadOnly:    true,
			CapDrop:     []string{"ALL"},
			CapAdd:      []string{"SETUID", "SETGID", "SETPCAP", "NET_ADMIN"},
			SecurityOpt: []string{"no-new-privileges:true"},
			Tmpfs:       []string{"/tmp", secretsTmpfs},
			PidsLimit:   defaultPidsLimit,
			Restart:     restartPolicy(m),
			Healthcheck: composeHealthcheck{StartPeriod: "60s", StartInterval: "1s"},
			Ports:       []string{fmt.Sprintf("127.0.0.1:%d:8080", ep.Port)},
			Networks:    []string{m.Name},
			Volumes: []composeVolume{
				{Type: "bind", Source: composeEscape(opts.Home.SatDir(m.Name)), Target: "/sat", ReadOnly: true},
			},
			Environment: map[string]string{"SAT_AUTH_TOKEN": ep.Token},
		}
		var err error
		if svc.MemLimit, err = composeMemory(m.Limits.Memory); err != nil {
			return nil, fmt.Errorf("%s: %w", m.Name, err)
		}
		if svc.CPUs, err = composeCPUs(m.Limits.CPU); err != nil {
			return nil, fmt.Errorf("%s: %w", m.Name, err)
		}
		f.Services[m.Name] = svc
		f.Networks[m.Name] = struct{}{}
	}

	var buf bytes.Buffer
	buf.WriteString("# Generated by sat up. Each sat's runtime uses NET_ADMIN to let its\n")
	buf.WriteString("# connector reach only the hosts in its sat.yaml egress list, on port 443.\n")
	enc := yaml.NewEncoder(&buf)
	enc.SetIndent(2)
	if err := enc.Encode(f); err != nil {
		return nil, err
	}
	if err := enc.Close(); err != nil {
		return nil, err
	}
	return buf.Bytes(), nil
}

// secretsTmpfs mounts the directory of credentials.DefaultPath as a small
// tmpfs owned by the runtime's user with mode 0700.
var secretsTmpfs = fmt.Sprintf("%s:mode=0700,uid=%d,gid=%d,size=1m", path.Dir(credentials.DefaultPath), satruntime.RuntimeUID, satruntime.RuntimeUID)

func restartPolicy(m *manifest.Manifest) string {
	if len(m.Credentials) > 0 {
		return "no"
	}
	return "unless-stopped"
}

// composeEscape keeps Compose from interpolating a $ in s.
func composeEscape(s string) string { return strings.ReplaceAll(s, "$", "$$") }

var composeMemoryUnits = map[string]string{"Ki": "k", "Mi": "m", "Gi": "g"}

// composeMemory turns a Kubernetes quantity such as 256Mi into Compose's
// binary-unit form, 256m. An unset quantity is defaultMemory.
func composeMemory(q string) (string, error) {
	if q == "" {
		return defaultMemory, nil
	}
	if len(q) > 2 {
		if unit, ok := composeMemoryUnits[q[len(q)-2:]]; ok {
			return q[:len(q)-2] + unit, nil
		}
	}
	return "", fmt.Errorf("memory limit %q is not a quantity like 256Mi", q)
}

// composeCPUs turns a Kubernetes CPU quantity such as 500m into a number of
// CPUs, 0.5. An unset or zero quantity is defaultCPUs. Compose truncates
// CPUs to whole nanoCPUs and zero is unlimited, so smaller limits are
// rejected.
func composeCPUs(q string) (float64, error) {
	if q == "" {
		return defaultCPUs, nil
	}
	n, ok := new(big.Rat).SetString(strings.TrimSuffix(q, "m"))
	if !ok {
		return 0, fmt.Errorf("cpu limit %q is not a quantity like 500m or 1", q)
	}
	if strings.HasSuffix(q, "m") {
		n.Quo(n, big.NewRat(1000, 1))
	}
	if n.Sign() == 0 {
		return defaultCPUs, nil
	}
	if n.Cmp(big.NewRat(1, 1e9)) < 0 {
		return 0, fmt.Errorf("cpu limit %q is below one nanoCPU, which Compose treats as unlimited", q)
	}
	cpus, _ := n.Float64()
	return cpus, nil
}
