package cli

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/manifest"
)

type memKeyring struct {
	entries map[string]string
	limit   int
	// getErr, setErr and deleteErr, when set, are returned by Get, Set and
	// Delete, as a locked or missing keychain would.
	getErr, setErr, deleteErr error
}

var errLocked = errors.New("org.freedesktop.Secret.Error.IsLocked: Cannot unlock collection")

func (k *memKeyring) Get(service, account string) (string, error) {
	if k.getErr != nil {
		return "", k.getErr
	}
	v, ok := k.entries[service+"/"+account]
	if !ok {
		return "", credstore.ErrNotFound
	}
	return v, nil
}

func (k *memKeyring) Set(service, account, secret string) error {
	if k.limit > 0 && len(secret) > k.limit {
		return credstore.ErrTooBig
	}
	if k.setErr != nil {
		return k.setErr
	}
	k.entries[service+"/"+account] = secret
	return nil
}

func (k *memKeyring) Delete(service, account string) error {
	if k.deleteErr != nil {
		return k.deleteErr
	}
	if _, ok := k.entries[service+"/"+account]; !ok {
		return credstore.ErrNotFound
	}
	delete(k.entries, service+"/"+account)
	return nil
}

func (ta *testApp) useKeychain() *memKeyring {
	kr := &memKeyring{entries: map[string]string{}}
	ta.Keyring = kr
	return kr
}

func (ta *testApp) credentialsFile(sat string) string {
	return filepath.Join(ta.home.CredentialsDir(), sat+".json")
}

func TestAuthSavesToKeychainByDefault(t *testing.T) {
	ta := newTestApp(t)
	kr := ta.useKeychain()
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	ta.assertNoSentinel(t)
	key := ta.keychain(ta.home).Service + "/" + sat
	if !strings.Contains(kr.entries[key], sentinel) {
		t.Fatalf("keychain = %v", kr.entries)
	}
	if !strings.Contains(ta.stderr.String(), "to keychain://"+ta.keychain(ta.home).Service+"#"+sat) {
		t.Fatalf("stderr = %s", ta.stderr)
	}
	if _, err := os.Stat(ta.credentialsFile(sat)); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("credentials file written: %v", err)
	}
	if f := ta.stored(t, sat); f.Credentials["access_token"] != sentinel {
		t.Fatalf("stored %v", f.Credentials)
	}
}

func TestAuthFallsBackToFileWhenTooBig(t *testing.T) {
	ta := newTestApp(t)
	kr := ta.useKeychain()
	kr.limit = 10
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if len(kr.entries) != 0 {
		t.Fatalf("keychain = %v", kr.entries)
	}
	for _, want := range []string{"too large for the system keychain", "saving to a file instead", "to " + ta.credentialsFile(sat)} {
		if !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
		}
	}
	if f := ta.stored(t, sat); f.Credentials["access_token"] != sentinel {
		t.Fatalf("stored %v", f.Credentials)
	}
}

func TestAuthFallsBackToFileWhenKeychainFails(t *testing.T) {
	ta := newTestApp(t)
	kr := ta.useKeychain()
	kr.getErr, kr.setErr = errLocked, errLocked
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	for _, want := range []string{"the system keychain is locked or unavailable (" + errLocked.Error() + "); saving to a file instead", "to " + ta.credentialsFile(sat)} {
		if !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
		}
	}
	ta.assertNoSentinel(t)
	if f := ta.stored(t, sat); f.Credentials["access_token"] != sentinel {
		t.Fatalf("stored %v", f.Credentials)
	}
}

func TestAuthKeychainFlagFailsWhenTooBig(t *testing.T) {
	ta := newTestApp(t)
	ta.useKeychain().limit = 10
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify", "--keychain"); code == ExitOK {
		t.Fatal("--keychain saved somewhere else")
	}
	if !strings.Contains(ta.stderr.String(), "nothing was saved; run sat auth "+sat+" again, with --file") {
		t.Errorf("stderr = %s", ta.stderr)
	}
	if _, err := os.Stat(ta.credentialsFile(sat)); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("--keychain wrote a file: %v", err)
	}
}

func TestAuthKeychainFlagWithoutKeychain(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("auth", ta.addSat(t, demoSat), "--no-verify", "--keychain"); code == ExitOK {
		t.Fatal("accepted --keychain with no keychain")
	}
	if !strings.Contains(ta.stderr.String(), "the system keychain is locked or unavailable; unlock it") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
}

func TestAuthFileMovesCredentialsOutOfKeychain(t *testing.T) {
	ta := newTestApp(t)
	kr := ta.useKeychain()
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if code := ta.run("auth", sat, "--no-verify", "--file"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if len(kr.entries) != 0 {
		t.Fatalf("keychain entry left behind: %v", kr.entries)
	}
	if _, err := os.Stat(filepath.Join(ta.home.CredentialsDir(), sat+".ref")); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("ref left behind: %v", err)
	}
	if _, err := os.Stat(ta.credentialsFile(sat)); err != nil {
		t.Fatal(err)
	}
}

func TestAuthKeepsExistingFileWithKeychain(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	kr := ta.useKeychain()
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if len(kr.entries) != 0 {
		t.Fatalf("moved to the keychain without --keychain: %v", kr.entries)
	}
}

func TestRmDeletesKeychainEntry(t *testing.T) {
	ta := newTestApp(t)
	kr := ta.useKeychain()
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	ta.runner.answers["claude mcp remove"] = func(call) ([]byte, error) { return nil, nil }
	ta.runner.answers["docker compose"] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("rm", sat, "--yes"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if len(kr.entries) != 0 {
		t.Fatalf("keychain entry left behind: %v", kr.entries)
	}
}

// lockedKeychainSat adds a locked sat whose credentials are in a keychain
// entry, then makes the keychain fail as a locked one does.
func (ta *testApp) lockedKeychainSat(t *testing.T) *memKeyring {
	t.Helper()
	kr := ta.useKeychain()
	ta.addLockedSat(t, demoSat)
	s := &credstore.KeychainStore{Keyring: kr, Service: ta.keychain(ta.home).Service, RefDir: ta.home.CredentialsDir()}
	f := &credentials.File{Version: credentials.Version, Provider: "demo", Kind: manifest.CredentialAPIKey, Credentials: map[string]string{"access_token": sentinel}}
	if err := s.Put(context.Background(), "demo", f); err != nil {
		t.Fatal(err)
	}
	kr.getErr, kr.setErr, kr.deleteErr = errLocked, errLocked, errLocked
	return kr
}

func TestUpWithLockedKeychain(t *testing.T) {
	ta := newTestApp(t)
	ta.lockedKeychainSat(t)
	ta.answerDocker()
	if code := ta.run("up"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	want := "the system keychain is locked or unavailable (" + errLocked.Error() + "); unlock it, or move the sat with: sat auth demo --file"
	if !strings.Contains(ta.stderr.String(), want) {
		t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
	}
	if ta.runner.ran(ta.composePrefix() + " create") {
		t.Error("created containers")
	}
}

func TestLsWithLockedKeychain(t *testing.T) {
	ta := newTestApp(t)
	ta.lockedKeychainSat(t)
	ta.runner.answers["docker ps --all --filter label=com.docker.compose.project="+ta.project(ta.home)] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("ls"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if !strings.Contains(ta.stdout.String(), "demo  demo       error: the system keychain is locked") {
		t.Errorf("ls:\n%s", ta.stdout)
	}
	if !strings.Contains(ta.stderr.String(), "demo: checking its credentials: the system keychain is locked or unavailable") {
		t.Errorf("stderr = %s", ta.stderr)
	}
}

func TestRmWithLockedKeychain(t *testing.T) {
	ta := newTestApp(t)
	kr := ta.lockedKeychainSat(t)
	ta.runner.answers["claude mcp remove"] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("rm", "demo", "--yes"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	for _, want := range []string{"the system keychain is locked or unavailable", "nothing was removed", "--keep-credentials"} {
		if !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
		}
	}
	if _, err := os.Stat(ta.home.SatDir("demo")); err != nil {
		t.Fatalf("sat removed although its credentials were not: %v", err)
	}

	ta.stderr.Reset()
	if code := ta.run("rm", "demo", "--yes", "--keep-credentials"); code != ExitOK {
		t.Fatalf("--keep-credentials: exit = %d: %s", code, ta.stderr)
	}
	ref := "keychain://" + ta.keychain(ta.home).Service + "#demo"
	if !strings.Contains(ta.stderr.String(), "leaving demo's credentials in "+ref+"; delete them later with: ") {
		t.Errorf("stderr = %s", ta.stderr)
	}
	if len(kr.entries) != 1 {
		t.Errorf("keychain = %v", kr.entries)
	}
}

func TestAuthMoveWarnsWhenKeychainDeleteFails(t *testing.T) {
	ta := newTestApp(t)
	kr := ta.useKeychain()
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	kr.deleteErr = errLocked
	ta.stderr.Reset()
	if code := ta.run("auth", sat, "--no-verify", "--file"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	ref := "keychain://" + ta.keychain(ta.home).Service + "#" + sat
	for _, want := range []string{
		"saved credentials for " + sat + " to " + ta.credentialsFile(sat),
		"warning: the old copy of " + sat + "'s credentials in " + ref + " was not deleted",
		"delete it with: ",
	} {
		if !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
		}
	}
	if f := ta.stored(t, sat); f.Credentials["access_token"] != sentinel {
		t.Fatalf("stored %v", f.Credentials)
	}
	if len(kr.entries) != 1 {
		t.Errorf("keychain = %v", kr.entries)
	}
}

func TestKeychainServiceIsHashedForEveryHome(t *testing.T) {
	ta := newTestApp(t)
	ta.env = map[string]string{"XDG_CONFIG_HOME": "/xdg"}
	def, err := ta.App.home()
	if err != nil {
		t.Fatal(err)
	}
	if ta.project(def) != "constellation" {
		t.Fatalf("project of the default home = %s", ta.project(def))
	}
	s := ta.keychain(def).Service
	if !strings.HasPrefix(s, "constellation-") || s == ta.keychain(ta.home).Service {
		t.Errorf("keychain service of the default home = %s, of another = %s", s, ta.keychain(ta.home).Service)
	}
}

func TestAuthKeychainMovesEntryFromAnotherService(t *testing.T) {
	ta := newTestApp(t)
	kr := ta.useKeychain()
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	old := &credstore.KeychainStore{Keyring: kr, Service: "constellation", RefDir: ta.home.CredentialsDir()}
	f := &credentials.File{Version: credentials.Version, Provider: "demo", Kind: manifest.CredentialAPIKey, Credentials: map[string]string{"access_token": "old"}}
	if err := old.Put(context.Background(), sat, f); err != nil {
		t.Fatal(err)
	}
	if code := ta.run("auth", sat, "--no-verify", "--keychain"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if _, ok := kr.entries["constellation/"+sat]; ok {
		t.Errorf("entry under the old service left behind: %v", kr.entries)
	}
	if !strings.Contains(kr.entries[ta.keychain(ta.home).Service+"/"+sat], sentinel) {
		t.Errorf("keychain = %v", kr.entries)
	}
	if !strings.Contains(ta.stderr.String(), "deleted the old copy from keychain://constellation#"+sat) {
		t.Errorf("stderr = %s", ta.stderr)
	}
}
