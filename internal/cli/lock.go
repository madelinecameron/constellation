package cli

import (
	"context"
	"errors"
	"fmt"
	"maps"
	"os"
	"path/filepath"
	"slices"
	"strings"

	"google.golang.org/protobuf/encoding/protojson"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/manifest"
)

func (a *App) lock(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("lock", "<sat-dir> (--image <ref> | --connector-dir <path>) [--check]")
	image := fs.String("image", "", "sat or connector image to read capabilities from with docker")
	connectorDir := fs.String("connector-dir", "", "connector source directory to read capabilities from with python")
	python := fs.String("python", "python", "python interpreter for --connector-dir")
	check := fs.Bool("check", false, "exit 1 if sat.lock is missing or stale instead of writing it")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 1 {
		return 0, usageError(fs, "expected one sat directory")
	}
	if (*image == "") == (*connectorDir == "") {
		return 0, usageError(fs, "give exactly one of --image or --connector-dir")
	}

	m, path, err := loadManifest(pos[0])
	if err != nil {
		return 0, err
	}
	var out []byte
	if *image != "" {
		out, err = printCapabilitiesFromImage(ctx, a.Runner, *image)
	} else {
		out, err = printCapabilitiesFromDir(ctx, a.Runner, *python, *connectorDir)
	}
	if err != nil {
		return 0, fmt.Errorf("reading connector capabilities: %w", err)
	}
	decls, err := parseCapabilities(out)
	if err != nil {
		return 0, err
	}
	want, err := buildLock(m, decls)
	if err != nil {
		return 0, err
	}

	lockPath := filepath.Join(filepath.Dir(path), "sat.lock")
	if !*check {
		if err := manifest.WriteLock(lockPath, want); err != nil {
			return 0, err
		}
		a.logf("wrote %s (%d capabilities)\n", lockPath, len(want.Capabilities))
		return ExitOK, nil
	}

	have, err := manifest.LoadLock(lockPath)
	if errors.Is(err, os.ErrNotExist) {
		a.printf("%s is missing\n", lockPath)
		return ExitFindings, nil
	}
	if err != nil {
		a.printf("%s is invalid: %v\n", lockPath, err)
		return ExitFindings, nil
	}
	if problems := lockDrift(have, want); len(problems) > 0 {
		a.printf("%s is stale:\n", lockPath)
		for _, p := range problems {
			a.printf("  %s\n", p)
		}
		return ExitFindings, nil
	}
	a.printf("%s is up to date\n", lockPath)
	return ExitOK, nil
}

// parseCapabilities decodes --print-capabilities output, the protobuf JSON
// form of GetCapabilitiesResponse.
func parseCapabilities(out []byte) (map[string]*connectorv1.CapabilityDeclaration, error) {
	var resp connectorv1.GetCapabilitiesResponse
	if err := protojson.Unmarshal(out, &resp); err != nil {
		return nil, fmt.Errorf("parsing connector capabilities: %w", err)
	}
	decls := map[string]*connectorv1.CapabilityDeclaration{}
	for _, d := range resp.GetCapabilities() {
		if _, dup := decls[d.GetCapabilityId()]; dup {
			return nil, fmt.Errorf("connector declares capability %s more than once", d.GetCapabilityId())
		}
		decls[d.GetCapabilityId()] = d
	}
	return decls, nil
}

// buildLock locks every capability m declares to the hash of the connector's
// parameter_schema_json for it. The runtime hashes the same string from
// GetCapabilities with the same function.
func buildLock(m *manifest.Manifest, decls map[string]*connectorv1.CapabilityDeclaration) (*manifest.Lock, error) {
	sum, err := m.SHA256()
	if err != nil {
		return nil, err
	}
	l := &manifest.Lock{LockfileVersion: manifest.LockfileVersion, ManifestSHA256: sum}
	var missing []string
	for _, c := range m.Capabilities {
		d, ok := decls[c.Name]
		if !ok {
			missing = append(missing, c.Name)
			continue
		}
		if err := c.CheckConnectorDescription(d.GetDescription()); err != nil {
			return nil, err
		}
		hash, err := manifest.SchemaHash([]byte(d.GetParameterSchemaJson()))
		if err != nil {
			return nil, fmt.Errorf("capability %s: %w", c.Name, err)
		}
		l.Capabilities = append(l.Capabilities, manifest.LockedCapability{Name: c.Name, SchemaSHA256: hash})
	}
	if len(missing) > 0 {
		return nil, fmt.Errorf("the connector does not provide %s", strings.Join(missing, ", "))
	}
	return l, nil
}

func lockDrift(have, want *manifest.Lock) []string {
	var problems []string
	if have.ManifestSHA256 != want.ManifestSHA256 {
		problems = append(problems, fmt.Sprintf("manifest_sha256 is %s, sat.yaml hashes to %s", have.ManifestSHA256, want.ManifestSHA256))
	}
	names := map[string]bool{}
	for _, c := range have.Capabilities {
		names[c.Name] = true
	}
	for _, c := range want.Capabilities {
		names[c.Name] = true
	}
	for _, name := range slices.Sorted(maps.Keys(names)) {
		h, inHave := have.SchemaSHA256(name)
		w, inWant := want.SchemaSHA256(name)
		switch {
		case !inHave:
			problems = append(problems, fmt.Sprintf("capability %s is not locked", name))
		case !inWant:
			problems = append(problems, fmt.Sprintf("locked capability %s is no longer declared", name))
		case h != w:
			problems = append(problems, fmt.Sprintf("capability %s schema is %s, lock has %s", name, w, h))
		}
	}
	return problems
}
