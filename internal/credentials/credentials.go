// Package credentials reads and writes the credentials file that `sat auth`
// produces and the sat runtime reads.
package credentials

import (
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"os"
	"path/filepath"
	"slices"
	"time"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/connectorclient"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/oauth"
	"github.com/madelinecameron/constellation/internal/strictjson"
)

const (
	Version = 1
	// SecretName is the file name the runtime reads the credentials from.
	SecretName  = "sat-credentials"
	DefaultPath = "/run/secrets/" + SecretName
	// PathEnv overrides DefaultPath.
	PathEnv = "SAT_CREDENTIALS_FILE"
	// RuntimeUID is the user, and group, that sat-runtime runs as. It owns
	// the credentials file.
	RuntimeUID = 10001
)

// File is the credentials file.
type File struct {
	Version  int                     `json:"version"`
	Provider string                  `json:"provider"`
	Kind     manifest.CredentialKind `json:"kind"`
	// Credentials are provider-defined fields passed to the connector as
	// is, e.g. api_key. OAuth files may carry extra fields here too.
	Credentials map[string]string `json:"credentials,omitempty"`
	OAuth       *OAuth            `json:"oauth,omitempty"`
}

// OAuth is an OAuth token plus what is needed to refresh it.
type OAuth struct {
	AccessToken  string    `json:"access_token"`
	RefreshToken string    `json:"refresh_token,omitempty"`
	TokenType    string    `json:"token_type,omitempty"`
	Expiry       time.Time `json:"expiry,omitzero"`
	Scopes       []string  `json:"scopes,omitempty"`
	ClientID     string    `json:"client_id,omitempty"`
	ClientSecret string    `json:"client_secret,omitempty"`
	// Vars fills the provider's URL placeholders, e.g. Mastodon's instance.
	Vars map[string]string `json:"vars,omitempty"`
}

// Path returns the path in PathEnv, or DefaultPath.
func Path() string {
	if p := os.Getenv(PathEnv); p != "" {
		return p
	}
	return DefaultPath
}

// Load reads, parses and validates a credentials file.
func Load(path string) (*File, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	f, err := Parse(data)
	if err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	return f, nil
}

// Parse decodes and validates credentials file bytes. Unknown, duplicate
// and case-variant keys are rejected.
func Parse(data []byte) (*File, error) {
	var f File
	if err := strictjson.Decode(data, &f); err != nil {
		return nil, fmt.Errorf("parsing credentials: %w", err)
	}
	if err := f.Validate(); err != nil {
		return nil, err
	}
	return &f, nil
}

// Validate checks the file's version, kind and that the kind's fields are
// set.
func (f *File) Validate() error {
	if f.Version != Version {
		return fmt.Errorf("credentials: unsupported version %d", f.Version)
	}
	if f.Provider == "" {
		return errors.New("credentials: provider is required")
	}
	switch f.Kind {
	case manifest.CredentialAPIKey:
		if len(f.Credentials) == 0 {
			return errors.New("credentials: api_key credentials need at least one field")
		}
		if f.OAuth != nil {
			return errors.New("credentials: api_key credentials cannot have an oauth block")
		}
	case manifest.CredentialOAuth2:
		if f.OAuth == nil || f.OAuth.AccessToken == "" {
			return errors.New("credentials: oauth2 credentials need oauth.access_token")
		}
	default:
		return fmt.Errorf("credentials: unknown kind %q", f.Kind)
	}
	return nil
}

// Marshal returns the file as indented JSON.
func (f *File) Marshal() ([]byte, error) {
	if err := f.Validate(); err != nil {
		return nil, err
	}
	data, err := json.MarshalIndent(f, "", "  ")
	if err != nil {
		return nil, err
	}
	return append(data, '\n'), nil
}

// Write validates f and writes it to path with mode 0600, replacing any
// existing file atomically.
func (f *File) Write(path string) error {
	data, err := f.Marshal()
	if err != nil {
		return err
	}
	return WritePrivate(path, data)
}

// WritePrivate atomically replaces path with data, readable only by the
// owner.
func WritePrivate(path string, data []byte) error {
	tmp, err := os.CreateTemp(filepath.Dir(path), "."+filepath.Base(path)+".*")
	if err != nil {
		return err
	}
	defer func() { _ = os.Remove(tmp.Name()) }()
	if err := tmp.Chmod(0o600); err != nil {
		_ = tmp.Close()
		return err
	}
	if _, err := tmp.Write(data); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Sync(); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Close(); err != nil {
		return err
	}
	return os.Rename(tmp.Name(), path)
}

// ConnectorCredentials returns what the connector receives in an
// ExecuteRequest: the OAuth token, if any, and the credential fields.
func (f *File) ConnectorCredentials() connectorclient.Credentials {
	c := connectorclient.Credentials{Values: maps.Clone(f.Credentials)}
	if f.OAuth != nil {
		c.Token = &connectorv1.OAuthToken{AccessToken: f.OAuth.AccessToken, TokenType: f.OAuth.TokenType}
	}
	return c
}

// Token returns the OAuth token.
func (o *OAuth) Token() oauth.Token {
	return oauth.Token{
		AccessToken:  o.AccessToken,
		RefreshToken: o.RefreshToken,
		TokenType:    o.TokenType,
		Expiry:       o.Expiry,
		Scopes:       slices.Clone(o.Scopes),
	}
}

// SetToken replaces the OAuth token, e.g. after a refresh.
func (o *OAuth) SetToken(t oauth.Token) {
	o.AccessToken = t.AccessToken
	o.RefreshToken = t.RefreshToken
	o.TokenType = t.TokenType
	o.Expiry = t.Expiry
	o.Scopes = slices.Clone(t.Scopes)
}

// OAuthConfig returns the configuration for refreshing f's token.
func (f *File) OAuthConfig() (oauth.Config, error) {
	if f.OAuth == nil {
		return oauth.Config{}, errors.New("credentials: no oauth block")
	}
	p, ok := oauth.Lookup(f.Provider)
	if !ok {
		return oauth.Config{}, fmt.Errorf("credentials: unknown OAuth provider %q", f.Provider)
	}
	return oauth.Config{
		Provider:     p,
		ClientID:     f.OAuth.ClientID,
		ClientSecret: f.OAuth.ClientSecret,
		Scopes:       f.OAuth.Scopes,
		Vars:         f.OAuth.Vars,
	}, nil
}
