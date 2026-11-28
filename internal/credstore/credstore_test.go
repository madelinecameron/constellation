package credstore

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"testing"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/manifest"
)

func apiKey(token string) *credentials.File {
	return &credentials.File{
		Version:     credentials.Version,
		Provider:    "github",
		Kind:        manifest.CredentialAPIKey,
		Credentials: map[string]string{"access_token": token},
	}
}

func TestFileStoreRoundTrip(t *testing.T) {
	ctx := context.Background()
	h := home.Home{Root: t.TempDir()}
	s, err := For(h, nil, "gh")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := s.Get(ctx, "gh"); !errors.Is(err, ErrNotFound) {
		t.Fatalf("get before put: %v", err)
	}
	if err := s.Put(ctx, "gh", apiKey("one")); err != nil {
		t.Fatal(err)
	}
	if err := s.Put(ctx, "gh", apiKey("two")); err != nil {
		t.Fatal(err)
	}
	f, err := s.Get(ctx, "gh")
	if err != nil {
		t.Fatal(err)
	}
	if f.Credentials["access_token"] != "two" {
		t.Fatal("put did not replace the credentials")
	}

	dir, err := os.Stat(h.CredentialsDir())
	if err != nil {
		t.Fatal(err)
	}
	if dir.Mode().Perm() != 0o700 {
		t.Fatalf("dir mode = %v", dir.Mode())
	}
	file, err := os.Stat(filepath.Join(h.CredentialsDir(), "gh.json"))
	if err != nil {
		t.Fatal(err)
	}
	if file.Mode().Perm() != 0o600 {
		t.Fatalf("file mode = %v", file.Mode())
	}

	if err := s.Delete(ctx, "gh"); err != nil {
		t.Fatal(err)
	}
	if _, err := s.Get(ctx, "gh"); !errors.Is(err, ErrNotFound) {
		t.Fatalf("get after delete: %v", err)
	}
	if err := s.Delete(ctx, "gh"); err != nil {
		t.Fatalf("second delete: %v", err)
	}
}

func TestFileStoreTightensExistingDir(t *testing.T) {
	h := home.Home{Root: t.TempDir()}
	if err := os.MkdirAll(h.CredentialsDir(), 0o755); err != nil {
		t.Fatal(err)
	}
	s := &FileStore{Dir: h.CredentialsDir()}
	if err := s.Put(context.Background(), "gh", apiKey("x")); err != nil {
		t.Fatal(err)
	}
	info, _ := os.Stat(h.CredentialsDir())
	if info.Mode().Perm() != 0o700 {
		t.Fatalf("dir mode = %v", info.Mode())
	}
}

func TestFileStoreRejectsInvalid(t *testing.T) {
	ctx := context.Background()
	s := &FileStore{Dir: t.TempDir()}
	if err := s.Put(ctx, "../escape", apiKey("x")); err == nil {
		t.Fatal("accepted a path as a sat name")
	}
	if err := s.Put(ctx, "gh", &credentials.File{Version: credentials.Version}); err == nil {
		t.Fatal("stored an invalid file")
	}
	if _, err := For(home.Home{Root: t.TempDir()}, nil, "Bad"); err == nil {
		t.Fatal("For accepted an invalid name")
	}
}
