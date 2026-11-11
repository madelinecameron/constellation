package cli

import (
	"bytes"
	"cmp"
	"context"
	"fmt"
	"math/big"
	"path"
	"slices"
	"strings"

	"github.com/distribution/reference"
	"go.yaml.in/yaml/v3"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/manifest"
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
	Name     string                    `yaml:"name,omitempty"`
	Services map[string]composeService `yaml:"services"`
	Networks map[string]struct{}       `yaml:"networks"`
	Secrets  map[string]composeSecret  `yaml:"secrets,omitempty"`
}

type composeService struct {
	Image       string               `yaml:"image"`
	User        string               `yaml:"user"`
	ReadOnly    bool                 `yaml:"read_only"`
	CapDrop     []string             `yaml:"cap_drop,flow"`
	CapAdd      []string             `yaml:"cap_add,flow"`
	SecurityOpt []string             `yaml:"security_opt,flow"`
	Tmpfs       []string             `yaml:"tmpfs,flow"`
	MemLimit    string               `yaml:"mem_limit"`
	CPUs        float64              `yaml:"cpus"`
	PidsLimit   int                  `yaml:"pids_limit"`
	Restart     string               `yaml:"restart"`
	Ports       []string             `yaml:"ports,omitempty,flow"`
	Networks    []string             `yaml:"networks,flow"`
	Environment map[string]string    `yaml:"environment"`
	Secrets     []composeSecretMount `yaml:"secrets,omitempty"`
}

type composeSecretMount struct {
	Source string `yaml:"source"`
	Target string `yaml:"target"`
}

type composeSecret struct {
	File string `yaml:"file"`
}

// ComposeOptions configures Compose.
type ComposeOptions struct {
	// Project names the Compose project. Empty leaves the name to Compose,
	// which uses the directory holding the file, so compose files written to
	// different directories do not share a project.
	Project     string
	ImagePrefix string
	Tag         string
	// Images maps a sat name to its image reference, overriding
	// ImagePrefix/sat-<name>:Tag. Pin these by digest for deployment.
	Images     map[string]string
	SecretsDir string
	// PortBase publishes the MCP port of the sat whose name sorts first on
	// 127.0.0.1:PortBase, the next on PortBase+1 and so on, whatever order
	// the sats are given in. Zero publishes nothing.
	PortBase int
	// AllowUnpinned accepts images not pinned by digest, for dev builds.
	AllowUnpinned bool
}

// Compose renders a docker-compose.yaml that runs each sat in its own
// network, read-only, without privilege escalation and with only the
// capabilities the runtime needs to restrict the connector's egress and
// start it as another user with an empty bounding set before it drops
// root, with the manifest's memory and CPU limits (or
// defaults), a PID limit and its credentials mounted at
// credentials.DefaultPath. The runtime is PID 1 and reaps orphans itself:
// an init would lack the CAP_KILL it needs to signal the runtime.
func Compose(sats []*manifest.Manifest, opts ComposeOptions) ([]byte, error) {
	f := composeFile{
		Name:     opts.Project,
		Services: map[string]composeService{},
		Networks: map[string]struct{}{},
		Secrets:  map[string]composeSecret{},
	}
	sats = slices.SortedStableFunc(slices.Values(sats), func(a, b *manifest.Manifest) int { return cmp.Compare(a.Name, b.Name) })
	for i, m := range sats {
		if _, dup := f.Services[m.Name]; dup {
			return nil, fmt.Errorf("two sats are named %s", m.Name)
		}
		image := opts.Images[m.Name]
		if image == "" {
			image = fmt.Sprintf("%s/sat-%s:%s", opts.ImagePrefix, m.Name, opts.Tag)
		}
		if err := checkPinned(image, opts.AllowUnpinned); err != nil {
			return nil, fmt.Errorf("%s: %w", m.Name, err)
		}
		svc := composeService{
			Image:       image,
			User:        satUser,
			ReadOnly:    true,
			CapDrop:     []string{"ALL"},
			CapAdd:      []string{"SETUID", "SETGID", "SETPCAP", "NET_ADMIN"},
			SecurityOpt: []string{"no-new-privileges:true"},
			Tmpfs:       []string{"/tmp"},
			PidsLimit:   defaultPidsLimit,
			Restart:     "unless-stopped",
			Networks:    []string{m.Name},
			Environment: map[string]string{"SAT_AUTH_TOKEN": authTokenVariable(m.Name)},
		}
		var err error
		if svc.MemLimit, err = composeMemory(m.Limits.Memory); err != nil {
			return nil, fmt.Errorf("%s: %w", m.Name, err)
		}
		if svc.CPUs, err = composeCPUs(m.Limits.CPU); err != nil {
			return nil, fmt.Errorf("%s: %w", m.Name, err)
		}
		if opts.PortBase > 0 {
			svc.Ports = []string{fmt.Sprintf("127.0.0.1:%d:8080", opts.PortBase+i)}
		}
		if len(m.Credentials) > 0 {
			svc.Secrets = []composeSecretMount{{Source: m.Name, Target: credentials.SecretName}}
			f.Secrets[m.Name] = composeSecret{File: secretFile(opts.SecretsDir, m.Name)}
		}
		f.Services[m.Name] = svc
		f.Networks[m.Name] = struct{}{}
	}
	for name := range opts.Images {
		if _, ok := f.Services[name]; !ok {
			return nil, fmt.Errorf("--image names %s, which is not one of the sats", name)
		}
	}

	var buf bytes.Buffer
	buf.WriteString("# Generated by sat compose. Each sat's runtime uses NET_ADMIN to let its\n")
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

// checkPinned rejects anything but an image reference, and references
// without a digest unless allowUnpinned.
func checkPinned(image string, allowUnpinned bool) error {
	ref, err := reference.ParseNormalizedNamed(image)
	if err != nil {
		return fmt.Errorf("%q is not an image reference: %w", image, err)
	}
	if _, pinned := ref.(reference.Canonical); !pinned && !allowUnpinned {
		return fmt.Errorf("image %s is not pinned by digest; pass --image <sat>=<ref>@sha256:… or --allow-unpinned for dev builds", image)
	}
	return nil
}

// authTokenVariable is a reference to the host variable holding the sat's
// MCP bearer token, e.g. SAT_GITHUB_ISSUES_AUTH_TOKEN, which Compose
// refuses to start without. The SAT_ prefix keeps the name valid for a sat
// whose name starts with a digit.
func authTokenVariable(sat string) string {
	v := "SAT_" + strings.ToUpper(strings.ReplaceAll(sat, "-", "_")) + "_AUTH_TOKEN"
	return fmt.Sprintf("${%s:?set %s to the bearer token agents use for %s}", v, v, sat)
}

func secretFile(dir, name string) string {
	if dir == "" {
		dir = "."
	}
	p := path.Join(dir, name+".json")
	if !path.IsAbs(p) && !strings.HasPrefix(p, "../") {
		p = "./" + p
	}
	return p
}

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

func (a *App) compose(_ context.Context, args []string) (int, error) {
	fs := a.flagSet("compose", "<sat-dir>... [--project <name>] [--image <sat>=<ref>@sha256:…]... [--allow-unpinned] [--image-prefix <prefix>] [--tag <tag>]")
	opts := ComposeOptions{Images: map[string]string{}}
	fs.StringVar(&opts.Project, "project", "", "Compose project name; by default Compose names the project after the directory holding the file")
	fs.StringVar(&opts.ImagePrefix, "image-prefix", "constellation", "image name prefix; images default to <prefix>/sat-<name>:<tag>")
	fs.StringVar(&opts.Tag, "tag", "dev", "image tag for images not given with --image")
	fs.StringVar(&opts.SecretsDir, "secrets-dir", "./secrets", "directory holding <sat>.json credentials files")
	fs.IntVar(&opts.PortBase, "port-base", 8081, "first localhost port to publish MCP on, assigned to sats in name order; 0 publishes nothing")
	fs.BoolVar(&opts.AllowUnpinned, "allow-unpinned", false, "accept images not pinned by @sha256 digest, for dev builds")
	var images stringList
	fs.Var(&images, "image", "image for one sat as <sat>=<ref>, e.g. github-issues=ghcr.io/x/sat-github-issues@sha256:…; a bare <ref> applies to a single sat")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) == 0 {
		return 0, usageError(fs, "expected at least one sat directory")
	}
	var sats []*manifest.Manifest
	for _, dir := range pos {
		m, _, err := loadManifest(dir)
		if err != nil {
			return 0, err
		}
		sats = append(sats, m)
	}
	for _, img := range images {
		name, ref, ok := strings.Cut(img, "=")
		if !ok {
			if len(sats) != 1 {
				return 0, usageError(fs, "--image %s: name the sat as <sat>=<ref> when composing more than one sat", img)
			}
			name, ref = sats[0].Name, img
		}
		if name == "" || ref == "" {
			return 0, usageError(fs, "--image %q: want <sat>=<ref>", img)
		}
		opts.Images[name] = ref
	}
	out, err := Compose(sats, opts)
	if err != nil {
		return 0, err
	}
	_, err = a.Stdout.Write(out)
	return ExitOK, err
}
