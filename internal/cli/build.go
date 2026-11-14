package cli

import (
	"context"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"strings"
)

// findRepo returns the Constellation checkout holding dir: the nearest
// ancestor with images/sat/Dockerfile and connectors/.
func findRepo(dir string) (string, error) {
	dir, err := filepath.Abs(dir)
	if err != nil {
		return "", err
	}
	for {
		if isRepo(dir) {
			return dir, nil
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			return "", errors.New("not inside a Constellation checkout; run from one or pass --repo")
		}
		dir = parent
	}
}

func isRepo(dir string) bool {
	if _, err := os.Stat(filepath.Join(dir, "images", "sat", "Dockerfile")); err != nil {
		return false
	}
	info, err := os.Stat(filepath.Join(dir, "connectors"))
	return err == nil && info.IsDir()
}

// connectorRef is a connector directory under connectors/.
type connectorRef struct {
	Svc  string // e.g. "svc-cloud-storage"
	Name string // e.g. "connector-google-drive"
}

func (c connectorRef) dir(repo string) string {
	return filepath.Join(repo, "connectors", c.Svc, c.Name)
}

// Short is the connector name without its "connector-" prefix.
func (c connectorRef) Short() string { return strings.TrimPrefix(c.Name, "connector-") }

// listConnectors returns every connector under repo/connectors, sorted by
// name.
func listConnectors(repo string) ([]connectorRef, error) {
	mains, err := filepath.Glob(filepath.Join(repo, "connectors", "svc-*", "connector-*", "main.py"))
	if err != nil {
		return nil, err
	}
	refs := make([]connectorRef, 0, len(mains))
	for _, m := range mains {
		dir := filepath.Dir(m)
		refs = append(refs, connectorRef{Svc: filepath.Base(filepath.Dir(dir)), Name: filepath.Base(dir)})
	}
	slices.SortFunc(refs, func(a, b connectorRef) int { return strings.Compare(a.Name, b.Name) })
	return refs, nil
}

// findConnector resolves a connector name, with or without its
// "connector-" prefix.
func findConnector(refs []connectorRef, name string) (connectorRef, error) {
	want := "connector-" + strings.TrimPrefix(name, "connector-")
	for _, r := range refs {
		if r.Name == want {
			return r, nil
		}
	}
	return connectorRef{}, fmt.Errorf("no connector named %s under connectors/", want)
}

// imageNames are the images make builds, which sat init builds the same way.
type imageNames struct {
	prefix, tag string
}

func (n imageNames) base() string           { return n.prefix + "/sat-base:" + n.tag }
func (n imageNames) sat(name string) string { return n.prefix + "/sat-" + name + ":" + n.tag }

// buildSatImage builds the sat-base image and then the sat image from the
// connector and satDir, as make image-<sat> does. A satDir without sat.yaml
// builds with an empty one, which is enough to read the connector's
// capabilities but not to run the sat.
func (a *App) buildSatImage(ctx context.Context, repo string, conn connectorRef, satName, satDir string, images imageNames) error {
	a.logf("building %s\n", images.base())
	if _, err := a.Runner.Run(ctx, repo, "docker", "build", "-f", "images/sat-base/Dockerfile",
		"--build-context", "sdk=sdk/python", "-t", images.base(), "."); err != nil {
		return err
	}
	satContext, err := filepath.Abs(satDir)
	if err != nil {
		return err
	}
	if _, err := os.Stat(filepath.Join(satDir, "sat.yaml")); errors.Is(err, os.ErrNotExist) {
		tmp, err := os.MkdirTemp("", "sat-init-")
		if err != nil {
			return err
		}
		defer func() { _ = os.RemoveAll(tmp) }()
		if err := os.WriteFile(filepath.Join(tmp, "sat.yaml"), nil, 0o644); err != nil {
			return err
		}
		satContext = tmp
	}
	a.logf("building %s\n", images.sat(satName))
	_, err = a.Runner.Run(ctx, repo, "docker", "build", "-f", "images/sat/Dockerfile",
		"--build-context", "sat="+satContext, "--build-arg", "BASE="+images.base(),
		"-t", images.sat(satName), conn.dir(repo))
	return err
}
