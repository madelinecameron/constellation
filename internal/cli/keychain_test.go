package cli

import (
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/credstore"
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
	key := ta.project(ta.home) + "/" + sat
	if !strings.Contains(kr.entries[key], sentinel) {
		t.Fatalf("keychain = %v", kr.entries)
	}
	if !strings.Contains(ta.stderr.String(), "to keychain://"+ta.project(ta.home)+"#"+sat) {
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
	for _, want := range []string{"could not save to the system keychain", "IsLocked", "saving to a file instead", "to " + ta.credentialsFile(sat)} {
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
	if !strings.Contains(ta.stderr.String(), "no system keychain") {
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
