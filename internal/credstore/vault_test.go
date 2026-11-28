package credstore

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/home"
)

const sentinel = "s3ntinel-0123456789"

// fakeVault keeps KV v2 entries in memory and answers the vault commands
// VaultStore runs the way the real CLI does.
type fakeVault struct {
	entries map[string]map[string]string
	calls   [][]string
	fail    error
}

func newFakeVault() *fakeVault { return &fakeVault{entries: map[string]map[string]string{}} }

func (v *fakeVault) Run(_ context.Context, stdin []byte, args ...string) ([]byte, error) {
	v.calls = append(v.calls, args)
	if v.fail != nil {
		return nil, v.fail
	}
	fail := func(stderr string) error {
		return &VaultError{Args: args, Stderr: stderr, Err: errors.New("exit status 2")}
	}
	cmd := strings.Join(args[:2], " ")
	path := args[len(args)-1]
	switch {
	case cmd == "kv get" && args[2] == "-format=json":
		field := strings.TrimPrefix(args[3], "-field=")
		e, ok := v.entries[path]
		if !ok {
			return nil, fail("No value found at " + path)
		}
		val, ok := e[field]
		if !ok {
			return nil, fail(fmt.Sprintf("Field %q not present in secret", field))
		}
		return json.Marshal(val)
	case cmd == "kv patch" && args[2] == "-method=patch":
		path = args[3]
		e, ok := v.entries[path]
		if !ok {
			return nil, fail("Code: 404. Raw Message:")
		}
		var patch map[string]*string
		if err := json.Unmarshal(stdin, &patch); err != nil {
			return nil, err
		}
		for k, val := range patch {
			if val == nil {
				delete(e, k)
			} else {
				e[k] = *val
			}
		}
		return nil, nil
	case cmd == "kv patch":
		path, field := args[2], strings.TrimSuffix(args[3], "=-")
		e, ok := v.entries[path]
		if !ok {
			return nil, fail("Code: 404. Raw Message:")
		}
		e[field] = string(stdin)
		return nil, nil
	case cmd == "kv put" && args[2] == "-cas=0":
		path, field := args[3], strings.TrimSuffix(args[4], "=-")
		if _, ok := v.entries[path]; ok {
			return nil, fail("check-and-set parameter did not match the current version")
		}
		v.entries[path] = map[string]string{field: string(stdin)}
		return nil, nil
	}
	return nil, fmt.Errorf("unexpected vault %v", args)
}

func refPath(h home.Home, sat string) string {
	return filepath.Join(h.CredentialsDir(), sat+".ref")
}

func TestVaultStoreLifecycle(t *testing.T) {
	ctx := context.Background()
	h := home.Home{Root: t.TempDir()}
	fv := newFakeVault()
	fv.entries["kv/team/app"] = map[string]string{"other_field": "keep"}

	if err := (&FileStore{Dir: h.CredentialsDir()}).Put(ctx, "my-gh", apiKey("old")); err != nil {
		t.Fatal(err)
	}
	s, err := Choose(h, Keychain{}, "my-gh", Destination{Vault: "kv/team/app"})
	if err != nil {
		t.Fatal(err)
	}
	s.(*VaultStore).CLI = fv
	if err := s.Put(ctx, "my-gh", apiKey(sentinel)); err != nil {
		t.Fatal(err)
	}
	if got := fv.entries["kv/team/app"]["other_field"]; got != "keep" {
		t.Fatalf("other field = %q", got)
	}
	if !strings.Contains(fv.entries["kv/team/app"]["my_gh_credentials"], sentinel) {
		t.Fatalf("entry = %v", fv.entries["kv/team/app"])
	}
	ref, err := os.ReadFile(refPath(h, "my-gh"))
	if err != nil {
		t.Fatal(err)
	}
	if string(ref) != "vault://kv/team/app#my_gh_credentials\n" {
		t.Fatalf("ref = %q", ref)
	}
	if _, err := os.Stat(filepath.Join(h.CredentialsDir(), "my-gh.json")); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("credentials file left behind: %v", err)
	}

	got, err := For(h, nil, "my-gh")
	if err != nil {
		t.Fatal(err)
	}
	vs, ok := got.(*VaultStore)
	if !ok || vs.Path != "kv/team/app" || vs.Field != "my_gh_credentials" {
		t.Fatalf("For = %#v", got)
	}
	vs.CLI = fv
	f, err := vs.Get(ctx, "my-gh")
	if err != nil {
		t.Fatal(err)
	}
	if f.Credentials["access_token"] != sentinel {
		t.Fatalf("got %v", f.Credentials)
	}

	if err := vs.Delete(ctx, "my-gh"); err != nil {
		t.Fatal(err)
	}
	if e := fv.entries["kv/team/app"]; !maps.Equal(e, map[string]string{"other_field": "keep"}) {
		t.Fatalf("entry after delete = %v", e)
	}
	if _, err := os.Stat(refPath(h, "my-gh")); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("ref left behind: %v", err)
	}
	if _, err := vs.Get(ctx, "my-gh"); !errors.Is(err, ErrNotFound) {
		t.Fatalf("get after delete: %v", err)
	}
	if err := vs.Delete(ctx, "my-gh"); err != nil {
		t.Fatalf("second delete: %v", err)
	}
	if after, _ := For(h, nil, "my-gh"); !isFileStore(after) {
		t.Fatalf("For after delete = %#v", after)
	}
}

func isFileStore(s Store) bool {
	_, ok := s.(*FileStore)
	return ok
}

func TestVaultStoreCreatesMissingEntry(t *testing.T) {
	fv := newFakeVault()
	s := &VaultStore{Path: "kv/new", CLI: fv}
	if err := s.Put(context.Background(), "gh", apiKey(sentinel)); err != nil {
		t.Fatal(err)
	}
	if _, ok := fv.entries["kv/new"]["gh_credentials"]; !ok {
		t.Fatalf("entries = %v", fv.entries)
	}
	want := [][]string{
		{"kv", "patch", "kv/new", "gh_credentials=-"},
		{"kv", "put", "-cas=0", "kv/new", "gh_credentials=-"},
	}
	if !slices.EqualFunc(fv.calls, want, slices.Equal) {
		t.Fatalf("calls = %v", fv.calls)
	}
}

func TestFileStorePutSwitchesBackFromVault(t *testing.T) {
	ctx := context.Background()
	h := home.Home{Root: t.TempDir()}
	vs := &VaultStore{Path: "kv/team/app", CLI: newFakeVault(), RefDir: h.CredentialsDir()}
	if err := vs.Put(ctx, "gh", apiKey("v")); err != nil {
		t.Fatal(err)
	}
	fs, err := Choose(h, Keychain{}, "gh", Destination{File: true})
	if err != nil {
		t.Fatal(err)
	}
	if err := fs.Put(ctx, "gh", apiKey("f")); err != nil {
		t.Fatal(err)
	}
	s, err := For(h, nil, "gh")
	if err != nil {
		t.Fatal(err)
	}
	f, err := s.Get(ctx, "gh")
	if err != nil {
		t.Fatal(err)
	}
	if f.Credentials["access_token"] != "f" {
		t.Fatalf("read %v from %#v", f.Credentials, s)
	}
}

func TestVaultStoreDeleteSecretKeepsTheRef(t *testing.T) {
	ctx := context.Background()
	h := home.Home{Root: t.TempDir()}
	fv := newFakeVault()
	a := &VaultStore{Path: "kv/team/a", CLI: fv, RefDir: h.CredentialsDir()}
	if err := a.Put(ctx, "gh", apiKey("a")); err != nil {
		t.Fatal(err)
	}
	b := &VaultStore{Path: "kv/team/b", CLI: fv, RefDir: h.CredentialsDir()}
	if err := b.Put(ctx, "gh", apiKey("b")); err != nil {
		t.Fatal(err)
	}
	if err := a.DeleteSecret(ctx, "gh"); err != nil {
		t.Fatal(err)
	}
	if _, ok := fv.entries["kv/team/a"]["gh_credentials"]; ok {
		t.Fatal("DeleteSecret left the field")
	}
	ref, err := os.ReadFile(refPath(h, "gh"))
	if err != nil || string(ref) != "vault://kv/team/b#gh_credentials\n" {
		t.Fatalf("ref = %q, %v", ref, err)
	}
	if la, _ := a.Location("gh"); la != "vault://kv/team/a#gh_credentials" {
		t.Errorf("location = %s", la)
	}
	if lb, _ := b.Location("gh"); lb == "vault://kv/team/a#gh_credentials" {
		t.Error("two entries share a location")
	}
}

func TestChooseKeepsTheCurrentStore(t *testing.T) {
	ctx := context.Background()
	h := home.Home{Root: t.TempDir()}
	s, err := Choose(h, Keychain{}, "gh", Destination{})
	if err != nil {
		t.Fatal(err)
	}
	if _, ok := s.(*FileStore); !ok {
		t.Fatalf("Choose without a ref = %#v", s)
	}
	vs := &VaultStore{Path: "kv/team/app", Field: "shared_gh", CLI: newFakeVault(), RefDir: h.CredentialsDir()}
	if err := vs.Put(ctx, "gh", apiKey("v")); err != nil {
		t.Fatal(err)
	}
	s, err = Choose(h, Keychain{}, "gh", Destination{})
	if err != nil {
		t.Fatal(err)
	}
	if got, ok := s.(*VaultStore); !ok || got.Path != "kv/team/app" || got.Field != "shared_gh" || got.RefDir != h.CredentialsDir() {
		t.Fatalf("Choose with a ref = %#v", s)
	}
	if _, err := Choose(h, Keychain{}, "gh", Destination{Vault: "kv/team/app", File: true}); err == nil {
		t.Fatal("Choose accepted both a Vault path and the file store")
	}
}

func TestVaultStoreErrorsHideValues(t *testing.T) {
	ctx := context.Background()
	fv := newFakeVault()
	s := &VaultStore{Path: "kv/team/app", CLI: fv}

	fv.fail = &VaultError{Args: []string{"kv", "patch"}, Stderr: "Code: 403. permission denied", Err: errors.New("exit status 2")}
	err := s.Put(ctx, "gh", apiKey(sentinel))
	if err == nil || strings.Contains(err.Error(), sentinel) || !strings.Contains(err.Error(), "permission denied") {
		t.Fatalf("put error = %v", err)
	}
	if errors.Is(err, ErrNotFound) {
		t.Fatal("permission denied read as not found")
	}

	fv.fail = nil
	fv.entries["kv/team/app"] = map[string]string{"gh_credentials": `{"version":1,"oops":"` + sentinel + `"}`}
	if _, err := s.Get(ctx, "gh"); err == nil || strings.Contains(err.Error(), sentinel) {
		t.Fatalf("get error = %v", err)
	}
	fv.entries["kv/team/app"]["gh_credentials"] = sentinel
	if _, err := s.Get(ctx, "gh"); err == nil || strings.Contains(err.Error(), sentinel) {
		t.Fatalf("get error = %v", err)
	}
}

func TestParseRef(t *testing.T) {
	path, field, err := ParseRef("vault://kv/team/app#gh_credentials\n")
	if err != nil || path != "kv/team/app" || field != "gh_credentials" {
		t.Fatalf("ParseRef = %q, %q, %v", path, field, err)
	}
	for _, bad := range []string{
		"kv/team/app#gh",
		"vault://kv/team/app",
		"vault://#gh",
		"vault://-flag#gh",
		"vault:///abs#gh",
		"vault://kv/../x#gh",
		"vault://kv/a b#gh",
		"vault://kv/a#Bad-Field",
	} {
		if _, _, err := ParseRef(bad); err == nil {
			t.Errorf("ParseRef(%q) accepted", bad)
		}
	}
}

func TestForRejectsBadRef(t *testing.T) {
	h := home.Home{Root: t.TempDir()}
	if err := os.MkdirAll(h.CredentialsDir(), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(refPath(h, "gh"), []byte("garbage\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	if _, err := For(h, nil, "gh"); err == nil {
		t.Fatal("For accepted a malformed ref")
	}
	if _, err := Choose(h, Keychain{}, "gh", Destination{Vault: "-x"}); err == nil {
		t.Fatal("Choose accepted a flag as a path")
	}
}

// devMount is the KV v2 mount a `vault server -dev` starts with.
const devMount = "secret"

// TestVaultIntegration runs against the Vault server in VAULT_ADDR with
// VAULT_TOKEN, e.g. one from `vault server -dev`.
func TestVaultIntegration(t *testing.T) {
	if os.Getenv("SAT_VAULT_TESTS") != "1" {
		t.Skip("set SAT_VAULT_TESTS=1 and VAULT_ADDR, VAULT_TOKEN to run against Vault")
	}
	ctx := context.Background()
	h := home.Home{Root: t.TempDir()}
	path := fmt.Sprintf("%s/sat-test/%d", devMount, os.Getpid())
	cli := ExecVault{}
	if _, err := cli.Run(ctx, []byte("keep"), "kv", "put", path, "other_field=-"); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _, _ = cli.Run(ctx, nil, "kv", "metadata", "delete", path) })
	otherKept := func() {
		t.Helper()
		out, err := cli.Run(ctx, nil, "kv", "get", "-format=json", "-field=other_field", path)
		if err != nil || strings.TrimSpace(string(out)) != `"keep"` {
			t.Fatalf("other field = %s, %v", out, err)
		}
	}

	s, err := Choose(h, Keychain{}, "my-gh", Destination{Vault: path})
	if err != nil {
		t.Fatal(err)
	}
	if err := s.Put(ctx, "my-gh", apiKey(sentinel)); err != nil {
		t.Fatal(err)
	}
	otherKept()
	got, err := For(h, nil, "my-gh")
	if err != nil {
		t.Fatal(err)
	}
	f, err := got.Get(ctx, "my-gh")
	if err != nil {
		t.Fatal(err)
	}
	if f.Credentials["access_token"] != sentinel {
		t.Fatalf("got %v", f.Credentials)
	}

	if err := got.Delete(ctx, "my-gh"); err != nil {
		t.Fatal(err)
	}
	if _, err := (&VaultStore{Path: path}).Get(ctx, "my-gh"); !errors.Is(err, ErrNotFound) {
		t.Fatalf("get after delete: %v", err)
	}
	otherKept()
	if err := got.Delete(ctx, "my-gh"); err != nil {
		t.Fatalf("second delete: %v", err)
	}

	fresh := path + "-new"
	t.Cleanup(func() { _, _ = cli.Run(ctx, nil, "kv", "metadata", "delete", fresh) })
	if err := (&VaultStore{Path: fresh}).Put(ctx, "gh", apiKey("x")); err != nil {
		t.Fatalf("put to a missing entry: %v", err)
	}
	if _, err := (&VaultStore{Path: path + "-absent"}).Get(ctx, "gh"); !errors.Is(err, ErrNotFound) {
		t.Fatalf("get from a missing entry: %v", err)
	}
}
