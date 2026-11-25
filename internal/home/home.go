// Package home locates the directory sat keeps its sats, credentials and
// generated run files in.
package home

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"slices"
)

// Env names the variable that overrides the home directory.
const Env = "CONSTELLATION_HOME"

// Home is the root of sat's state:
//
//	sats/<name>/sat.yaml, sat.lock
//	credentials/<name>.json, or <name>.ref naming a Vault field
//	oauth-clients/<provider>.json, one OAuth client per provider
//	run/docker-compose.yaml, endpoints.json
type Home struct {
	Root string
}

// Resolve returns $CONSTELLATION_HOME, else $XDG_CONFIG_HOME/constellation,
// else ~/.config/constellation. A relative XDG_CONFIG_HOME is ignored, as
// the XDG spec asks.
func Resolve(getenv func(string) string) (Home, error) {
	if dir := getenv(Env); dir != "" {
		abs, err := filepath.Abs(dir)
		if err != nil {
			return Home{}, err
		}
		return Home{Root: abs}, nil
	}
	if dir := getenv("XDG_CONFIG_HOME"); filepath.IsAbs(dir) {
		return Home{Root: filepath.Join(dir, "constellation")}, nil
	}
	user := getenv("HOME")
	if user == "" {
		var err error
		if user, err = os.UserHomeDir(); err != nil {
			return Home{}, fmt.Errorf("cannot find the home directory; set %s: %w", Env, err)
		}
	}
	return Home{Root: filepath.Join(user, ".config", "constellation")}, nil
}

func (h Home) SatsDir() string                 { return filepath.Join(h.Root, "sats") }
func (h Home) SatDir(name string) string       { return filepath.Join(h.SatsDir(), name) }
func (h Home) ManifestPath(name string) string { return filepath.Join(h.SatDir(name), "sat.yaml") }
func (h Home) LockPath(name string) string     { return filepath.Join(h.SatDir(name), "sat.lock") }
func (h Home) CredentialsDir() string          { return filepath.Join(h.Root, "credentials") }
func (h Home) OAuthClientsDir() string         { return filepath.Join(h.Root, "oauth-clients") }
func (h Home) RunDir() string                  { return filepath.Join(h.Root, "run") }
func (h Home) ComposePath() string             { return filepath.Join(h.RunDir(), "docker-compose.yaml") }
func (h Home) EndpointsPath() string           { return filepath.Join(h.RunDir(), "endpoints.json") }

// OAuthClientPath is where the OAuth client for a provider's ClientGroup
// is saved.
func (h Home) OAuthClientPath(group string) string {
	return filepath.Join(h.OAuthClientsDir(), group+".json")
}

// Sats returns the names of the sats that have a sat.yaml, sorted.
func (h Home) Sats() ([]string, error) {
	entries, err := os.ReadDir(h.SatsDir())
	if errors.Is(err, os.ErrNotExist) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	var names []string
	for _, e := range entries {
		if !e.IsDir() || ValidateName(e.Name()) != nil {
			continue
		}
		if _, err := os.Stat(h.ManifestPath(e.Name())); err == nil {
			names = append(names, e.Name())
		}
	}
	slices.Sort(names)
	return names, nil
}

var namePattern = regexp.MustCompile(`^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$`)

// ValidateName accepts a lowercase DNS label that starts with a letter, so
// it is also a valid manifest name, Compose service and file name.
func ValidateName(name string) error {
	if !namePattern.MatchString(name) {
		return fmt.Errorf("sat name %q must be lowercase letters, digits and dashes, start with a letter and end with a letter or digit", name)
	}
	return nil
}
