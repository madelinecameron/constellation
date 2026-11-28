package cli

import (
	"context"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"strings"
)

// RepoDir is the checkout sat was installed from, set by make install with
// -ldflags "-X <package>.RepoDir=…".
var RepoDir = ""

// repoEnv overrides RepoDir.
const repoEnv = "CONSTELLATION_REPO"

// repo returns the Constellation checkout images are built from:
// $CONSTELLATION_REPO, else RepoDir, else the checkout holding the current
// directory.
func (a *App) repo() (string, error) {
	if dir := a.Getenv(repoEnv); dir != "" {
		if !isRepo(dir) {
			return "", fmt.Errorf("$%s is %s, which is not a Constellation checkout", repoEnv, dir)
		}
		return filepath.Abs(dir)
	}
	if RepoDir != "" && isRepo(RepoDir) {
		return RepoDir, nil
	}
	wd, err := os.Getwd()
	if err != nil {
		return "", err
	}
	if dir, ok := findRepo(wd); ok {
		return dir, nil
	}
	if RepoDir != "" {
		return "", fmt.Errorf("sat was installed from %s, which is no longer a Constellation checkout; run make install in the checkout again or set $%s", RepoDir, repoEnv)
	}
	return "", fmt.Errorf("cannot find the Constellation checkout; run make install in it, run sat from inside it or set $%s", repoEnv)
}

// findRepo returns the nearest ancestor of dir that is a Constellation
// checkout.
func findRepo(dir string) (string, bool) {
	for {
		if isRepo(dir) {
			return dir, true
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			return "", false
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

// baseImage is the runtime and Python SDK every connector image builds on.
const baseImage = "constellation/sat-base:dev"

// connectorImage is the image of a connector, named with or without its
// "connector-" prefix. A sat runs it with the sat's directory mounted at
// /sat.
func connectorImage(connector string) string {
	return "constellation/connector-" + strings.TrimPrefix(connector, "connector-") + ":dev"
}

func (c connectorRef) image() string { return connectorImage(c.Name) }

func (a *App) imageExists(ctx context.Context, image string) bool {
	_, err := a.Runner.Run(ctx, "", "docker", "image", "inspect", "--format", "{{.Id}}", image)
	return err == nil
}

// ensureConnectorImage builds the base image and conn's image from the
// checkout when they are missing, or always when rebuild is set, and
// returns conn's image.
func (a *App) ensureConnectorImage(ctx context.Context, conn connectorRef, rebuild bool) (string, error) {
	image := conn.image()
	buildBase := rebuild || !a.imageExists(ctx, baseImage)
	if !buildBase && a.imageExists(ctx, image) {
		return image, nil
	}
	repo, err := a.repo()
	if err != nil {
		return "", err
	}
	if _, err := os.Stat(conn.dir(repo)); err != nil {
		return "", fmt.Errorf("connector %s/%s is not in %s: %w", conn.Svc, conn.Name, repo, err)
	}
	if buildBase {
		a.logf("building %s\n", baseImage)
		if _, err := a.Runner.Run(ctx, repo, "docker", "build", "-f", "images/sat-base/Dockerfile",
			"--build-context", "sdk=sdk/python", "-t", baseImage, "."); err != nil {
			return "", err
		}
	}
	a.logf("building %s\n", image)
	if _, err := a.Runner.Run(ctx, repo, "docker", "build", "-f", "images/sat/Dockerfile",
		"--build-arg", "BASE="+baseImage, "-t", image, conn.dir(repo)); err != nil {
		return "", err
	}
	return image, nil
}
