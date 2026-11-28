// Package credstore keeps each sat's credentials outside its directory.
package credstore

import (
	"context"
	"errors"
	"fmt"
	"os"
	"path/filepath"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/home"
)

// ErrNotFound is returned by Get when a sat has no stored credentials.
var ErrNotFound = errors.New("no credentials stored")

// Store holds credentials files by sat name.
type Store interface {
	// Get returns the sat's credentials, or an error wrapping ErrNotFound.
	Get(ctx context.Context, sat string) (*credentials.File, error)
	// Put validates f and replaces the sat's credentials with it.
	Put(ctx context.Context, sat string, f *credentials.File) error
	// Delete removes the sat's credentials. Deleting absent credentials is
	// not an error.
	Delete(ctx context.Context, sat string) error
	// DeleteSecret removes only the sat's credentials, leaving any
	// <sat>.ref file, which the store the sat moved to has already written
	// or removed. Deleting absent credentials is not an error.
	DeleteSecret(ctx context.Context, sat string) error
	// Location names where the store keeps the sat's credentials; two
	// stores with the same location are the same place.
	Location(sat string) (string, error)
	// DeleteCommand is a shell command that deletes the sat's credentials
	// by hand.
	DeleteCommand(sat string) string
}

// For returns the store that holds sat's credentials: the Vault entry
// named in <credentials dir>/<sat>.ref when there is one, else the file
// store.
func For(h home.Home, sat string) (Store, error) {
	if err := home.ValidateName(sat); err != nil {
		return nil, err
	}
	vs, err := readRef(h.CredentialsDir(), sat)
	if err != nil {
		return nil, err
	}
	if vs != nil {
		return vs, nil
	}
	return &FileStore{Dir: h.CredentialsDir()}, nil
}

// Choose returns the store to save sat's credentials to: the Vault entry
// at vaultPath, the file store when toFile, and otherwise the store For
// returns, so the sat stays where it is. Its Put makes it the store For
// returns from then on.
func Choose(h home.Home, sat, vaultPath string, toFile bool) (Store, error) {
	if err := home.ValidateName(sat); err != nil {
		return nil, err
	}
	switch {
	case vaultPath != "" && toFile:
		return nil, errors.New("choose either a Vault path or the file store, not both")
	case toFile:
		return &FileStore{Dir: h.CredentialsDir()}, nil
	case vaultPath == "":
		return For(h, sat)
	}
	if err := ValidateVaultPath(vaultPath); err != nil {
		return nil, err
	}
	return &VaultStore{Path: vaultPath, RefDir: h.CredentialsDir()}, nil
}

// FileStore keeps each sat's credentials in <Dir>/<sat>.json. Dir is mode
// 0700 and the files 0600. Put removes any <Dir>/<sat>.ref so the sat's
// credentials are read from the file again.
type FileStore struct {
	Dir string
}

func (s *FileStore) path(sat string) (string, error) {
	if err := home.ValidateName(sat); err != nil {
		return "", err
	}
	return filepath.Join(s.Dir, sat+".json"), nil
}

func (s *FileStore) Get(_ context.Context, sat string) (*credentials.File, error) {
	path, err := s.path(sat)
	if err != nil {
		return nil, err
	}
	f, err := credentials.Load(path)
	if errors.Is(err, os.ErrNotExist) {
		return nil, fmt.Errorf("%s: %w", sat, ErrNotFound)
	}
	return f, err
}

func (s *FileStore) Put(_ context.Context, sat string, f *credentials.File) error {
	path, err := s.path(sat)
	if err != nil {
		return err
	}
	if err := ensureDir(s.Dir); err != nil {
		return err
	}
	if err := f.Write(path); err != nil {
		return err
	}
	return removeIfExists(filepath.Join(s.Dir, sat+".ref"))
}

func ensureDir(dir string) error {
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return err
	}
	return os.Chmod(dir, 0o700)
}

func (s *FileStore) Delete(_ context.Context, sat string) error {
	path, err := s.path(sat)
	if err != nil {
		return err
	}
	return removeIfExists(path)
}

// DeleteSecret is Delete: the file store never writes a reference.
func (s *FileStore) DeleteSecret(ctx context.Context, sat string) error { return s.Delete(ctx, sat) }

// Location is the path of sat's credentials file.
func (s *FileStore) Location(sat string) (string, error) { return s.path(sat) }

func (s *FileStore) DeleteCommand(sat string) string {
	path, err := s.path(sat)
	if err != nil {
		return ""
	}
	return "rm '" + path + "'"
}
