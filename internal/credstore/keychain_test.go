package credstore

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/home"
)

// memKeyring is a Keyring in memory. Values longer than limit, when it is
// set, fail with ErrTooBig.
type memKeyring struct {
	entries map[string]string
	limit   int
	broken  bool
	// dropSets makes Set report success without saving anything.
	dropSets bool
	gets     int
}

func newMemKeyring() *memKeyring { return &memKeyring{entries: map[string]string{}} }

func (k *memKeyring) Get(service, account string) (string, error) {
	k.gets++
	if k.broken {
		return "", errors.New("no secret service")
	}
	v, ok := k.entries[service+"/"+account]
	if !ok {
		return "", ErrNotFound
	}
	return v, nil
}

func (k *memKeyring) Set(service, account, secret string) error {
	if k.limit > 0 && len(secret) > k.limit {
		return ErrTooBig
	}
	if k.dropSets {
		return nil
	}
	k.entries[service+"/"+account] = secret
	return nil
}

func (k *memKeyring) Delete(service, account string) error {
	if _, ok := k.entries[service+"/"+account]; !ok {
		return ErrNotFound
	}
	delete(k.entries, service+"/"+account)
	return nil
}

func TestKeychainAvailable(t *testing.T) {
	for _, tc := range []struct {
		name string
		kc   Keychain
		want bool
	}{
		{"nil keyring", Keychain{Service: "constellation"}, false},
		{"answers", Keychain{Keyring: newMemKeyring(), Service: "constellation"}, true},
		{"broken", Keychain{Keyring: &memKeyring{broken: true}, Service: "constellation"}, false},
		{"bad service", Keychain{Keyring: newMemKeyring(), Service: "Bad Name"}, false},
	} {
		if got := tc.kc.Available(); got != tc.want {
			t.Errorf("%s: Available = %v, want %v", tc.name, got, tc.want)
		}
	}
}

func TestChooseDefaultsToKeychain(t *testing.T) {
	h := home.Home{Root: t.TempDir()}
	kr := newMemKeyring()
	kc := Keychain{Keyring: kr, Service: "constellation"}
	ctx := context.Background()

	s, err := Choose(h, kc, "gh", Destination{})
	if err != nil {
		t.Fatal(err)
	}
	if _, ok := s.(*KeychainStore); !ok {
		t.Fatalf("Choose = %#v, want the keychain", s)
	}
	if err := s.Put(ctx, "gh", apiKeyFile("tok")); err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(kr.entries["constellation/gh"], `"tok"`) {
		t.Fatalf("keychain = %v", kr.entries)
	}
	ref, err := os.ReadFile(filepath.Join(h.CredentialsDir(), "gh.ref"))
	if err != nil || string(ref) != "keychain://constellation#gh\n" {
		t.Fatalf("ref = %q, %v", ref, err)
	}

	got, err := For(h, kr, "gh")
	if err != nil {
		t.Fatal(err)
	}
	f, err := got.Get(ctx, "gh")
	if err != nil || f.Credentials["access_token"] != "tok" {
		t.Fatalf("Get = %v, %v", f, err)
	}

	if err := got.Delete(ctx, "gh"); err != nil {
		t.Fatal(err)
	}
	if len(kr.entries) != 0 {
		t.Fatalf("entry left behind: %v", kr.entries)
	}
	if _, err := os.Stat(filepath.Join(h.CredentialsDir(), "gh.ref")); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("ref left behind: %v", err)
	}
}

func TestChooseFallsBackToFileWithoutKeychain(t *testing.T) {
	h := home.Home{Root: t.TempDir()}
	s, err := Choose(h, Keychain{}, "gh", Destination{})
	if err != nil {
		t.Fatal(err)
	}
	if !isFileStore(s) {
		t.Fatalf("Choose = %#v, want the file store", s)
	}
	broken := &memKeyring{broken: true}
	if _, err := Choose(h, Keychain{Keyring: broken, Service: "constellation"}, "gh", Destination{Keychain: true}); err == nil {
		t.Fatal("Choose put credentials in a keychain that does not answer")
	}
	if _, err := Choose(h, Keychain{}, "gh", Destination{Keychain: true}); err == nil {
		t.Fatal("Choose put credentials in a keychain that is not there")
	}
}

func TestChooseDoesNotLookUpTheDefaultKeychain(t *testing.T) {
	h := home.Home{Root: t.TempDir()}
	kr := &memKeyring{broken: true}
	s, err := Choose(h, Keychain{Keyring: kr, Service: "constellation"}, "gh", Destination{})
	if err != nil {
		t.Fatal(err)
	}
	if _, ok := s.(*KeychainStore); !ok {
		t.Fatalf("Choose = %#v, want the keychain", s)
	}
	if kr.gets != 0 {
		t.Fatalf("Choose looked up the keychain %d times before anything was saved", kr.gets)
	}
}

func TestChooseKeepsExistingFile(t *testing.T) {
	h := home.Home{Root: t.TempDir()}
	kc := Keychain{Keyring: newMemKeyring(), Service: "constellation"}
	if err := (&FileStore{Dir: h.CredentialsDir()}).Put(context.Background(), "gh", apiKeyFile("tok")); err != nil {
		t.Fatal(err)
	}
	s, err := Choose(h, kc, "gh", Destination{})
	if err != nil {
		t.Fatal(err)
	}
	if !isFileStore(s) {
		t.Fatalf("Choose = %#v, want the file store the sat is in", s)
	}
}

func TestChooseReportsAnUnreadableCredentialsDir(t *testing.T) {
	if os.Geteuid() == 0 {
		t.Skip("root reads any directory")
	}
	h := home.Home{Root: t.TempDir()}
	if err := os.MkdirAll(h.CredentialsDir(), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.Chmod(h.CredentialsDir(), 0); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = os.Chmod(h.CredentialsDir(), 0o700) })
	kc := Keychain{Keyring: newMemKeyring(), Service: "constellation"}
	if s, err := Choose(h, kc, "gh", Destination{}); !errors.Is(err, os.ErrPermission) {
		t.Fatalf("Choose = %#v, %v; want a permission error", s, err)
	}
}

func TestKeychainPutRemovesFile(t *testing.T) {
	h := home.Home{Root: t.TempDir()}
	kc := Keychain{Keyring: newMemKeyring(), Service: "constellation"}
	ctx := context.Background()
	if err := (&FileStore{Dir: h.CredentialsDir()}).Put(ctx, "gh", apiKeyFile("old")); err != nil {
		t.Fatal(err)
	}
	s, err := Choose(h, kc, "gh", Destination{Keychain: true})
	if err != nil {
		t.Fatal(err)
	}
	if err := s.Put(ctx, "gh", apiKeyFile("new")); err != nil {
		t.Fatal(err)
	}
	if _, err := os.Stat(filepath.Join(h.CredentialsDir(), "gh.json")); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("credentials file left behind: %v", err)
	}
}

func TestKeychainPutChecksTheEntryWasKept(t *testing.T) {
	h := home.Home{Root: t.TempDir()}
	ctx := context.Background()
	file := &FileStore{Dir: h.CredentialsDir()}
	if err := file.Put(ctx, "gh", apiKeyFile("old")); err != nil {
		t.Fatal(err)
	}
	kr := newMemKeyring()
	kr.dropSets = true
	s := &KeychainStore{Keyring: kr, Service: "constellation", RefDir: h.CredentialsDir()}
	if err := s.Put(ctx, "gh", apiKeyFile("new")); !errors.Is(err, ErrNotKept) {
		t.Fatalf("Put = %v, want ErrNotKept", err)
	}
	if _, err := os.Stat(filepath.Join(h.CredentialsDir(), "gh.ref")); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("ref written for an entry that is not there: %v", err)
	}
	if f, err := file.Get(ctx, "gh"); err != nil || f.Credentials["access_token"] != "old" {
		t.Fatalf("credentials file = %v, %v", f, err)
	}
}

func TestKeychainRefMustNameTheSat(t *testing.T) {
	h := home.Home{Root: t.TempDir()}
	dir := h.CredentialsDir()
	if err := os.MkdirAll(dir, 0o700); err != nil {
		t.Fatal(err)
	}
	for _, ref := range []string{"keychain://constellation#other", "keychain://constellation", "keychain://Bad#gh"} {
		if err := os.WriteFile(filepath.Join(dir, "gh.ref"), []byte(ref+"\n"), 0o600); err != nil {
			t.Fatal(err)
		}
		if _, err := For(h, newMemKeyring(), "gh"); err == nil {
			t.Errorf("For accepted %q", ref)
		}
	}
}

func TestKeychainGetWithoutKeyring(t *testing.T) {
	s := &KeychainStore{Service: "constellation"}
	if _, err := s.Get(context.Background(), "gh"); err == nil || errors.Is(err, ErrNotFound) {
		t.Fatalf("Get = %v, want an error saying there is no keychain", err)
	}
}

// TestSystemKeyring round-trips an entry through the real keychain. It
// needs one, so it runs only with SAT_KEYRING_TESTS=1.
func TestSystemKeyring(t *testing.T) {
	if os.Getenv("SAT_KEYRING_TESTS") != "1" {
		t.Skip("set SAT_KEYRING_TESTS=1 to use the system keychain")
	}
	kc := Keychain{Keyring: SystemKeyring{}, Service: "constellation-test"}
	if !kc.Available() {
		_, err := kc.Keyring.Get(kc.Service, probeAccount)
		t.Fatalf("no system keychain: %v", err)
	}
	s := &KeychainStore{Keyring: kc.Keyring, Service: kc.Service}
	ctx := context.Background()
	t.Cleanup(func() { _ = s.Delete(ctx, "keyring-test") })
	if err := s.Put(ctx, "keyring-test", apiKeyFile("tok")); err != nil {
		t.Fatal(err)
	}
	f, err := s.Get(ctx, "keyring-test")
	if err != nil || f.Credentials["access_token"] != "tok" {
		t.Fatalf("Get = %v, %v", f, err)
	}
	if err := s.Delete(ctx, "keyring-test"); err != nil {
		t.Fatal(err)
	}
	if _, err := s.Get(ctx, "keyring-test"); !errors.Is(err, ErrNotFound) {
		t.Fatalf("Get after Delete = %v", err)
	}
}

func apiKeyFile(token string) *credentials.File {
	return &credentials.File{
		Version:     credentials.Version,
		Provider:    "github",
		Kind:        "api_key",
		Credentials: map[string]string{"access_token": token},
	}
}
