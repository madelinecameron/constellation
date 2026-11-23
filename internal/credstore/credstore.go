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
}

// For returns the store that holds sat's credentials.
func For(h home.Home, sat string) (Store, error) {
	if err := home.ValidateName(sat); err != nil {
		return nil, err
	}
	return &FileStore{Dir: h.CredentialsDir()}, nil
}

// FileStore keeps each sat's credentials in <Dir>/<sat>.json. Dir is mode
// 0700 and the files 0600.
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
	if err := os.MkdirAll(s.Dir, 0o700); err != nil {
		return err
	}
	if err := os.Chmod(s.Dir, 0o700); err != nil {
		return err
	}
	return f.Write(path)
}

func (s *FileStore) Delete(_ context.Context, sat string) error {
	path, err := s.path(sat)
	if err != nil {
		return err
	}
	if err := os.Remove(path); err != nil && !errors.Is(err, os.ErrNotExist) {
		return err
	}
	return nil
}
