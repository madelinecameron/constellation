package credstore

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strings"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/home"
)

// refScheme prefixes the contents of a <sat>.ref file:
// vault://<path>#<field>.
const refScheme = "vault://"

// VaultCLI runs the vault command with stdin and returns its standard
// output. Tests replace it so they need no Vault server.
type VaultCLI interface {
	Run(ctx context.Context, stdin []byte, args ...string) ([]byte, error)
}

// ExecVault runs the vault binary on PATH, which reads VAULT_ADDR,
// VAULT_TOKEN and the rest of its configuration from the environment.
type ExecVault struct{}

func (ExecVault) Run(ctx context.Context, stdin []byte, args ...string) ([]byte, error) {
	cmd := exec.CommandContext(ctx, "vault", args...)
	cmd.Stdin = bytes.NewReader(stdin)
	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	if err := cmd.Run(); err != nil {
		return nil, &VaultError{Args: args, Stderr: strings.TrimSpace(stderr.String()), Err: err}
	}
	return stdout.Bytes(), nil
}

// VaultError is a failed vault command. It carries the arguments and
// standard error, never standard input or output, which hold the values.
type VaultError struct {
	Args   []string
	Stderr string
	Err    error
}

func (e *VaultError) Error() string {
	msg := fmt.Sprintf("vault %s: %v", strings.Join(e.Args, " "), e.Err)
	if e.Stderr != "" {
		msg += ": " + e.Stderr
	}
	return msg
}

func (e *VaultError) Unwrap() error { return e.Err }

// notFound reports whether err says the entry or the field does not exist.
func notFound(err error) bool {
	var ve *VaultError
	if !errors.As(err, &ve) {
		return false
	}
	for _, s := range []string{"No value found at", "not present in secret", "Code: 404"} {
		if strings.Contains(ve.Stderr, s) {
			return true
		}
	}
	return false
}

// FieldName returns the field a sat's credentials live in by default, e.g.
// my_github_credentials for the sat my-github.
func FieldName(sat string) string {
	return strings.ReplaceAll(sat, "-", "_") + "_credentials"
}

var fieldPattern = regexp.MustCompile(`^[a-z][a-z0-9_]*$`)

// ValidateVaultPath rejects paths the vault command would misread: empty,
// flag-like, absolute, or containing whitespace, '#', '=' or "..".
func ValidateVaultPath(path string) error {
	switch {
	case path == "":
		return errors.New("vault path is empty")
	case strings.HasPrefix(path, "-"), strings.HasPrefix(path, "/"),
		strings.ContainsAny(path, "#= \t\r\n"), strings.Contains(path, ".."):
		return fmt.Errorf("vault path %q must be a KV path such as secret/team/app", path)
	}
	return nil
}

// VaultStore keeps credentials as JSON in one field of a Vault KV v2 entry
// and leaves the entry's other fields alone.
type VaultStore struct {
	// Path is the entry, e.g. secret/workplace/constellation.
	Path string
	// Field overrides FieldName(sat).
	Field string
	CLI   VaultCLI
	// RefDir, when set, is where Put records <sat>.ref so For returns
	// this store, and where Delete removes it.
	RefDir string
}

func (s *VaultStore) field(sat string) (string, error) {
	if err := home.ValidateName(sat); err != nil {
		return "", err
	}
	if err := ValidateVaultPath(s.Path); err != nil {
		return "", err
	}
	field := s.Field
	if field == "" {
		field = FieldName(sat)
	}
	if !fieldPattern.MatchString(field) {
		return "", fmt.Errorf("vault field %q must be lower_snake_case", field)
	}
	return field, nil
}

func (s *VaultStore) cli() VaultCLI {
	if s.CLI == nil {
		return ExecVault{}
	}
	return s.CLI
}

// Ref returns the vault://<path>#<field> reference for sat.
func (s *VaultStore) Ref(sat string) (string, error) {
	field, err := s.field(sat)
	if err != nil {
		return "", err
	}
	return refScheme + s.Path + "#" + field, nil
}

func (s *VaultStore) Get(ctx context.Context, sat string) (*credentials.File, error) {
	field, err := s.field(sat)
	if err != nil {
		return nil, err
	}
	out, err := s.cli().Run(ctx, nil, "kv", "get", "-format=json", "-field="+field, s.Path)
	if notFound(err) {
		return nil, fmt.Errorf("%s: %w in %s%s#%s", sat, ErrNotFound, refScheme, s.Path, field)
	}
	if err != nil {
		return nil, err
	}
	var value string
	if err := json.Unmarshal(out, &value); err != nil {
		return nil, fmt.Errorf("%s%s#%s is not a string", refScheme, s.Path, field)
	}
	f, err := credentials.Parse([]byte(value))
	if err != nil {
		return nil, fmt.Errorf("%s%s#%s: %w", refScheme, s.Path, field, err)
	}
	return f, nil
}

// Put patches the field into the entry, creating the entry only when it
// does not exist yet. With RefDir set it then records the reference and
// removes any credentials file for sat.
func (s *VaultStore) Put(ctx context.Context, sat string, f *credentials.File) error {
	field, err := s.field(sat)
	if err != nil {
		return err
	}
	data, err := f.Marshal()
	if err != nil {
		return err
	}
	data = bytes.TrimSpace(data)
	_, err = s.cli().Run(ctx, data, "kv", "patch", s.Path, field+"=-")
	if notFound(err) {
		_, err = s.cli().Run(ctx, data, "kv", "put", "-cas=0", s.Path, field+"=-")
	}
	if err != nil {
		return err
	}
	if s.RefDir == "" {
		return nil
	}
	ref, err := s.Ref(sat)
	if err != nil {
		return err
	}
	if err := writeRef(s.RefDir, sat, ref); err != nil {
		return err
	}
	return removeIfExists(filepath.Join(s.RefDir, sat+".json"))
}

// Delete removes the field, then removes the reference when RefDir is set.
func (s *VaultStore) Delete(ctx context.Context, sat string) error {
	if err := s.DeleteSecret(ctx, sat); err != nil {
		return err
	}
	if s.RefDir == "" {
		return nil
	}
	return removeIfExists(filepath.Join(s.RefDir, sat+".ref"))
}

// DeleteSecret removes the field with a JSON merge patch, leaving the
// entry's other fields and the reference.
func (s *VaultStore) DeleteSecret(ctx context.Context, sat string) error {
	field, err := s.field(sat)
	if err != nil {
		return err
	}
	_, err = s.cli().Run(ctx, nil, "kv", "get", "-format=json", "-field="+field, s.Path)
	switch {
	case notFound(err):
		return nil
	case err != nil:
		return err
	}
	patch, err := s.deletePatch(field)
	if err != nil {
		return err
	}
	_, err = s.cli().Run(ctx, patch, "kv", "patch", "-method=patch", s.Path, "-")
	return err
}

func (s *VaultStore) deletePatch(field string) ([]byte, error) {
	return json.Marshal(map[string]any{field: nil})
}

// Location is the vault://<path>#<field> reference for sat.
func (s *VaultStore) Location(sat string) (string, error) { return s.Ref(sat) }

// DeleteCommand is a shell command that deletes sat's field by hand.
func (s *VaultStore) DeleteCommand(sat string) string {
	field, err := s.field(sat)
	if err != nil {
		return ""
	}
	patch, err := s.deletePatch(field)
	if err != nil {
		return ""
	}
	return fmt.Sprintf("echo '%s' | vault kv patch -method=patch %s -", patch, s.Path)
}

// ParseRef splits vault://<path>#<field> into its path and field.
func ParseRef(ref string) (path, field string, err error) {
	rest, ok := strings.CutPrefix(strings.TrimSpace(ref), refScheme)
	if !ok {
		return "", "", fmt.Errorf("credentials reference %q does not start with %s", ref, refScheme)
	}
	path, field, ok = strings.Cut(rest, "#")
	if !ok {
		return "", "", fmt.Errorf("credentials reference %q has no #field", ref)
	}
	if err := ValidateVaultPath(path); err != nil {
		return "", "", err
	}
	if !fieldPattern.MatchString(field) {
		return "", "", fmt.Errorf("vault field %q must be lower_snake_case", field)
	}
	return path, field, nil
}

// readRef returns the store <dir>/<sat>.ref names, or nil when there is
// no reference. kr reads keychain references.
func readRef(dir, sat string, kr Keyring) (Store, error) {
	path := filepath.Join(dir, sat+".ref")
	data, err := os.ReadFile(path)
	if errors.Is(err, os.ErrNotExist) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	ref := string(data)
	if strings.HasPrefix(strings.TrimSpace(ref), keychainScheme) {
		service, account, err := parseKeychainRef(ref)
		if err != nil {
			return nil, fmt.Errorf("%s: %w", path, err)
		}
		if account != sat {
			return nil, fmt.Errorf("%s: names the keychain entry of %s, not %s", path, account, sat)
		}
		return &KeychainStore{Keyring: kr, Service: service, RefDir: dir}, nil
	}
	vaultPath, field, err := ParseRef(ref)
	if err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	return &VaultStore{Path: vaultPath, Field: field, RefDir: dir}, nil
}

func writeRef(dir, sat, ref string) error {
	if err := ensureDir(dir); err != nil {
		return err
	}
	path := filepath.Join(dir, sat+".ref")
	tmp, err := os.CreateTemp(dir, "."+sat+".ref.*")
	if err != nil {
		return err
	}
	defer func() { _ = os.Remove(tmp.Name()) }()
	if _, err := tmp.WriteString(ref + "\n"); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Close(); err != nil {
		return err
	}
	return os.Rename(tmp.Name(), path)
}

func removeIfExists(path string) error {
	if err := os.Remove(path); err != nil && !errors.Is(err, os.ErrNotExist) {
		return err
	}
	return nil
}
