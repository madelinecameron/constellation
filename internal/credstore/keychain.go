package credstore

import (
	"context"
	"errors"
	"fmt"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"

	"github.com/zalando/go-keyring"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/home"
)

// keychainScheme prefixes a <sat>.ref that names a keychain entry:
// keychain://<service>#<sat>.
const keychainScheme = "keychain://"

// probeAccount is looked up to tell whether a keychain answers at all.
const probeAccount = ".constellation-probe"

// ErrTooBig is returned by a Keyring that cannot hold a value that large.
var ErrTooBig = errors.New("too large for the system keychain")

// ErrUnavailable is wrapped by errors from a keychain that is locked, not
// running or refused the request.
var ErrUnavailable = errors.New("the system keychain is locked or unavailable")

func unavailable(err error) error {
	return fmt.Errorf("%w (%v)", ErrUnavailable, err)
}

// ErrNotKept is returned when a keychain reports a write succeeded but the
// entry read back afterwards differs.
var ErrNotKept = errors.New("the system keychain did not keep the entry it reported saving")

// Keyring is a store of secrets by service and account, such as the macOS
// Keychain, the Secret Service on Linux or the Windows Credential Manager.
type Keyring interface {
	// Get returns the secret, or an error wrapping ErrNotFound.
	Get(service, account string) (string, error)
	// Set replaces the secret, or returns an error wrapping ErrTooBig.
	Set(service, account, secret string) error
	// Delete removes the secret, or returns an error wrapping ErrNotFound.
	Delete(service, account string) error
}

// SystemKeyring is the operating system's keychain.
type SystemKeyring struct{}

func (SystemKeyring) Get(service, account string) (string, error) {
	s, err := keyring.Get(service, account)
	return s, keyringError(err)
}

func (SystemKeyring) Set(service, account, secret string) error {
	return keyringError(keyring.Set(service, account, secret))
}

func (SystemKeyring) Delete(service, account string) error {
	return keyringError(keyring.Delete(service, account))
}

func keyringError(err error) error {
	switch {
	case errors.Is(err, keyring.ErrNotFound):
		return ErrNotFound
	case errors.Is(err, keyring.ErrSetDataTooBig):
		return ErrTooBig
	}
	return err
}

// Keychain is where new credentials go by default: Keyring under Service.
// A nil Keyring means there is no keychain, and credentials go to files.
type Keychain struct {
	Keyring Keyring
	Service string
}

// Available reports whether the keychain answers lookups. A machine with
// no keychain, or a Linux session with no Secret Service, does not.
func (k Keychain) Available() bool {
	if k.Keyring == nil || !servicePattern.MatchString(k.Service) {
		return false
	}
	_, err := k.Keyring.Get(k.Service, probeAccount)
	return errors.Is(err, ErrNotFound)
}

var servicePattern = regexp.MustCompile(`^[a-z][a-z0-9-]*$`)

// KeychainStore keeps each sat's credentials as JSON in a keychain entry
// whose service is Service and whose account is the sat's name.
type KeychainStore struct {
	Keyring Keyring
	Service string
	// RefDir, when set, is where Put records <sat>.ref so For returns
	// this store, and where Delete removes it.
	RefDir string
}

func (s *KeychainStore) check(sat string) error {
	if err := home.ValidateName(sat); err != nil {
		return err
	}
	if s.Keyring == nil {
		return fmt.Errorf("%w: no keyring is configured", ErrUnavailable)
	}
	if !servicePattern.MatchString(s.Service) {
		return fmt.Errorf("keychain service %q must be lowercase letters, digits and dashes", s.Service)
	}
	return nil
}

// Ref returns the keychain://<service>#<sat> reference for sat.
func (s *KeychainStore) Ref(sat string) string {
	return keychainScheme + s.Service + "#" + sat
}

func (s *KeychainStore) Get(_ context.Context, sat string) (*credentials.File, error) {
	if err := s.check(sat); err != nil {
		return nil, err
	}
	value, err := s.Keyring.Get(s.Service, sat)
	if errors.Is(err, ErrNotFound) {
		return nil, fmt.Errorf("%s: %w in %s", sat, ErrNotFound, s.Ref(sat))
	}
	if err != nil {
		return nil, fmt.Errorf("%w; unlock it, or move the sat with: sat auth %s --file", unavailable(err), sat)
	}
	f, err := credentials.Parse([]byte(value))
	if err != nil {
		return nil, fmt.Errorf("%s: %w", s.Ref(sat), err)
	}
	return f, nil
}

// Put replaces the entry and reads it back, since a keychain tool can
// report success for a write it did not make. With RefDir set it then
// records the reference and removes any credentials file for sat.
func (s *KeychainStore) Put(_ context.Context, sat string, f *credentials.File) error {
	if err := s.check(sat); err != nil {
		return err
	}
	data, err := f.Marshal()
	if err != nil {
		return err
	}
	value := strings.TrimSpace(string(data))
	if err := s.Keyring.Set(s.Service, sat, value); err != nil {
		if errors.Is(err, ErrTooBig) {
			return fmt.Errorf("%s: %w", s.Ref(sat), err)
		}
		return unavailable(err)
	}
	got, err := s.Keyring.Get(s.Service, sat)
	if err != nil && !errors.Is(err, ErrNotFound) {
		return fmt.Errorf("reading the entry back: %w", unavailable(err))
	}
	if got != value {
		return fmt.Errorf("%s: %w", s.Ref(sat), ErrNotKept)
	}
	if s.RefDir == "" {
		return nil
	}
	if err := writeRef(s.RefDir, sat, s.Ref(sat)); err != nil {
		return err
	}
	return removeIfExists(filepath.Join(s.RefDir, sat+".json"))
}

// Delete removes the entry, then the reference when RefDir is set.
func (s *KeychainStore) Delete(ctx context.Context, sat string) error {
	if err := s.DeleteSecret(ctx, sat); err != nil {
		return err
	}
	if s.RefDir == "" {
		return nil
	}
	return removeIfExists(filepath.Join(s.RefDir, sat+".ref"))
}

// DeleteSecret removes the entry and leaves the reference.
func (s *KeychainStore) DeleteSecret(_ context.Context, sat string) error {
	if err := s.check(sat); err != nil {
		return err
	}
	if err := s.Keyring.Delete(s.Service, sat); err != nil && !errors.Is(err, ErrNotFound) {
		return unavailable(err)
	}
	return nil
}

// Location is the keychain://<service>#<sat> reference for sat.
func (s *KeychainStore) Location(sat string) (string, error) {
	if err := home.ValidateName(sat); err != nil {
		return "", err
	}
	return s.Ref(sat), nil
}

// DeleteCommand is a shell command that deletes sat's entry by hand with
// the operating system's own keychain tool.
func (s *KeychainStore) DeleteCommand(sat string) string {
	svc, acct := shellQuote(s.Service), shellQuote(sat)
	switch runtime.GOOS {
	case "darwin":
		return "security delete-generic-password -s " + svc + " -a " + acct
	case "windows":
		return "cmdkey /delete:" + s.Service + ":" + sat
	}
	return "secret-tool clear service " + svc + " username " + acct
}

func shellQuote(s string) string {
	return "'" + strings.ReplaceAll(s, "'", `'\''`) + "'"
}

func parseKeychainRef(ref string) (service, sat string, err error) {
	rest, _ := strings.CutPrefix(strings.TrimSpace(ref), keychainScheme)
	service, sat, ok := strings.Cut(rest, "#")
	if !ok {
		return "", "", fmt.Errorf("credentials reference %q has no #account", ref)
	}
	if !servicePattern.MatchString(service) {
		return "", "", fmt.Errorf("keychain service %q must be lowercase letters, digits and dashes", service)
	}
	if err := home.ValidateName(sat); err != nil {
		return "", "", err
	}
	return service, sat, nil
}
