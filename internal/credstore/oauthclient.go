package credstore

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/strictjson"
)

// OAuthClient is an OAuth app's client, saved once per provider and shared
// by every sat that signs in with it.
type OAuthClient struct {
	ClientID     string `json:"client_id"`
	ClientSecret string `json:"client_secret,omitempty"`
}

// LoadOAuthClient returns the client saved for group, and false when none is.
func LoadOAuthClient(h home.Home, group string) (OAuthClient, bool, error) {
	path := h.OAuthClientPath(group)
	data, err := os.ReadFile(path)
	if errors.Is(err, os.ErrNotExist) {
		return OAuthClient{}, false, nil
	}
	if err != nil {
		return OAuthClient{}, false, err
	}
	var c OAuthClient
	if err := strictjson.Decode(data, &c); err != nil {
		return OAuthClient{}, false, fmt.Errorf("%s: %w", path, err)
	}
	if c.ClientID == "" {
		return OAuthClient{}, false, fmt.Errorf("%s: client_id is empty", path)
	}
	return c, true, nil
}

// SaveOAuthClient replaces the client saved for group. The directory is
// mode 0700 and the file 0600.
func SaveOAuthClient(h home.Home, group string, c OAuthClient) error {
	if err := ensureDir(h.OAuthClientsDir()); err != nil {
		return err
	}
	data, err := json.MarshalIndent(c, "", "  ")
	if err != nil {
		return err
	}
	return credentials.WritePrivate(h.OAuthClientPath(group), append(data, '\n'))
}
