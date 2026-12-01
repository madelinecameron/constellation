package satruntime

import (
	"errors"
	"fmt"
	"io/fs"
	"net/http"
	"slices"
	"strings"
	"time"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/policy"
)

// errCredentialsMissing means sat.yaml declares credentials but the
// credentials file does not exist.
var errCredentialsMissing = errors.New("no credentials file")

// sat is everything loaded from disk before the connector starts.
type sat struct {
	manifest *manifest.Manifest
	lock     *manifest.Lock
	policy   *policy.Policy
	creds    *credentialSource
}

// loadSat reads and cross-checks the manifest, lock and credentials. A sat
// that declares no credentials does not read the credentials file.
func loadSat(manifestPath, lockPath, credentialsPath string, httpClient *http.Client, now func() time.Time) (*sat, error) {
	m, err := manifest.Load(manifestPath)
	if err != nil {
		return nil, err
	}
	l, err := manifest.LoadLock(lockPath)
	if err != nil {
		return nil, err
	}
	if err := l.Check(m); err != nil {
		return nil, fmt.Errorf("%s: %w", lockPath, err)
	}
	p, err := policy.Compile(m)
	if err != nil {
		return nil, err
	}
	var f *credentials.File
	if len(m.Credentials) > 0 {
		if f, err = credentials.Load(credentialsPath); err != nil {
			if errors.Is(err, fs.ErrNotExist) {
				return nil, fmt.Errorf("%w: %s", errCredentialsMissing, credentialsPath)
			}
			return nil, err
		}
		if err := checkCredentialKind(m, f); err != nil {
			return nil, fmt.Errorf("%s: %w", credentialsPath, err)
		}
	}
	creds, err := newCredentialSource(f, httpClient, now)
	if err != nil {
		return nil, err
	}
	return &sat{manifest: m, lock: l, policy: p, creds: creds}, nil
}

func checkCredentialKind(m *manifest.Manifest, f *credentials.File) error {
	for _, c := range m.Credentials {
		if c.Provider == f.Provider && c.Kind == f.Kind {
			return nil
		}
	}
	return fmt.Errorf("credentials are %s for %s, which sat.yaml does not declare", f.Kind, f.Provider)
}

// checkCapabilities matches the connector's declarations against the
// manifest and lock. Every declared capability must be offered with the
// locked schema hash; everything else the connector offers is ignored.
func checkCapabilities(m *manifest.Manifest, l *manifest.Lock, decls []*connectorv1.CapabilityDeclaration) (map[string]*tool, error) {
	offered := make(map[string]*connectorv1.CapabilityDeclaration, len(decls))
	var problems, changed []string
	for _, d := range decls {
		if _, dup := offered[d.GetCapabilityId()]; dup {
			problems = append(problems, fmt.Sprintf("connector declares %s more than once", d.GetCapabilityId()))
		}
		offered[d.GetCapabilityId()] = d
	}
	tools := map[string]*tool{}
	for _, c := range m.Capabilities {
		d, ok := offered[c.Name]
		if !ok {
			problems = append(problems, fmt.Sprintf("connector does not provide %s", c.Name))
			continue
		}
		locked, _ := l.SchemaSHA256(c.Name)
		got, err := manifest.CapabilityHash(d)
		if err != nil {
			problems = append(problems, fmt.Sprintf("%s: %v", c.Name, err))
			continue
		}
		if got != locked {
			changed = append(changed, c.Name)
			continue
		}
		if err := c.CheckConnectorDescription(d.GetDescription()); err != nil {
			problems = append(problems, err.Error())
			continue
		}
		if err := c.CheckConnectorEffect(d.GetEffect()); err != nil {
			problems = append(problems, err.Error())
			continue
		}
		schema, err := compileInputSchema(c.Name, d.GetParameterSchemaJson())
		if err != nil {
			problems = append(problems, fmt.Sprintf("%s: %v", c.Name, err))
			continue
		}
		tools[c.Name] = &tool{capability: c, description: toolDescription(c.Effect, d.GetDescription()), schema: schema}
	}
	if len(changed) > 0 {
		slices.Sort(changed)
		problems = append(problems, "the schema changed since sat.lock for "+summarize(changed))
	}
	if len(problems) > 0 {
		slices.Sort(problems)
		return nil, errors.New("connector does not match sat.lock: " + summarizeProblems(problems))
	}
	return tools, nil
}

const maxListed = 3

// summarize lists the first few names and counts the rest.
func summarize(names []string) string {
	if len(names) <= maxListed {
		return strings.Join(names, ", ")
	}
	return fmt.Sprintf("%s and %d more", strings.Join(names[:maxListed], ", "), len(names)-maxListed)
}

// summarizeProblems joins the first few problems and counts the rest.
func summarizeProblems(problems []string) string {
	if len(problems) <= maxListed {
		return strings.Join(problems, "; ")
	}
	return fmt.Sprintf("%s; and %d more", strings.Join(problems[:maxListed], "; "), len(problems)-maxListed)
}
