// Package msgraph provides Microsoft Graph helpers — auth, paginated reads,
// delta queries.
//
// Used by Wave 1 connectors:
//   - Outlook mail (svc-email/connector-outlook)
//   - Outlook calendar (svc-calendar/connector-outlook-calendar)
//   - OneDrive (svc-cloud-storage/connector-onedrive)
//   - Outlook contacts (svc-contacts/connector-outlook-contacts)
//   - Microsoft Teams (svc-messaging/connector-teams)
package msgraph

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
	"time"

	"github.com/clawband/connector-wrappers/golang/adapter"
	"github.com/clawband/connector-wrappers/golang/httpclient"
	"github.com/clawband/connector-wrappers/golang/oauth"
)

// Base URLs for Microsoft Graph.
const (
	BaseV1   = "https://graph.microsoft.com/v1.0"
	BaseBeta = "https://graph.microsoft.com/beta"
)

// Tenant aliases.
const (
	TenantCommon        = "common"        // personal + work/school
	TenantOrganizations = "organizations" // work/school only
	TenantConsumers     = "consumers"     // personal only
)

// Scopes — pass these in OAuth flows or to ClientCredentialsToken.
const (
	ScopeMailRead             = "https://graph.microsoft.com/Mail.Read"
	ScopeMailReadWrite        = "https://graph.microsoft.com/Mail.ReadWrite"
	ScopeMailSend             = "https://graph.microsoft.com/Mail.Send"
	ScopeCalendarsRead        = "https://graph.microsoft.com/Calendars.Read"
	ScopeCalendarsReadWrite   = "https://graph.microsoft.com/Calendars.ReadWrite"
	ScopeFilesRead            = "https://graph.microsoft.com/Files.Read"
	ScopeFilesReadWrite       = "https://graph.microsoft.com/Files.ReadWrite"
	ScopeContactsRead         = "https://graph.microsoft.com/Contacts.Read"
	ScopeContactsReadWrite    = "https://graph.microsoft.com/Contacts.ReadWrite"
	ScopeTeamsReadBasic       = "https://graph.microsoft.com/Team.ReadBasic.All"
	ScopeChannelMessageSend   = "https://graph.microsoft.com/ChannelMessage.Send"
	ScopeChatRead             = "https://graph.microsoft.com/Chat.Read"
	ScopeUserRead             = "https://graph.microsoft.com/User.Read"
	ScopeOfflineAccess        = "offline_access"
	ScopeDefault              = "https://graph.microsoft.com/.default"
)

// TokenEndpoint returns the v2 token endpoint for the given tenant.
func TokenEndpoint(tenant string) string {
	if tenant == "" {
		tenant = TenantCommon
	}
	return "https://login.microsoftonline.com/" + tenant + "/oauth2/v2.0/token"
}

// AuthorizeEndpoint returns the v2 authorize endpoint (used by frontends building
// auth-code URLs).
func AuthorizeEndpoint(tenant string) string {
	if tenant == "" {
		tenant = TenantCommon
	}
	return "https://login.microsoftonline.com/" + tenant + "/oauth2/v2.0/authorize"
}

// ClientCredentialsToken acquires an app-only token via the client_credentials
// grant. For daemon scenarios (no signed-in user). Most consumer-style
// connectors should use the auth-code flow + refresh_token instead.
func ClientCredentialsToken(ctx context.Context, hc *http.Client, tenant, clientID, clientSecret, scope string) (oauth.Token, error) {
	if scope == "" {
		scope = ScopeDefault
	}
	form := url.Values{
		"grant_type":    {"client_credentials"},
		"client_id":     {clientID},
		"client_secret": {clientSecret},
		"scope":         {scope},
	}
	if hc == nil {
		hc = &http.Client{Timeout: 30 * time.Second}
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, TokenEndpoint(tenant), strings.NewReader(form.Encode()))
	if err != nil {
		return oauth.Token{}, &adapter.ExecutionError{Code: adapter.ErrUpstream, Message: err.Error()}
	}
	req.Header.Set("Content-Type", "application/x-www-form-urlencoded")

	resp, err := hc.Do(req)
	if err != nil {
		return oauth.Token{}, &adapter.ExecutionError{
			Code:      adapter.ErrUpstream,
			Message:   "token endpoint network error: " + err.Error(),
			Retryable: true,
		}
	}
	defer resp.Body.Close()

	body, _ := io.ReadAll(io.LimitReader(resp.Body, 4096))
	if resp.StatusCode != 200 {
		return oauth.Token{}, &adapter.ExecutionError{
			Code:    adapter.ErrInvalidToken,
			Message: fmt.Sprintf("client_credentials failed (%d): %s", resp.StatusCode, body),
		}
	}

	var parsed struct {
		AccessToken string `json:"access_token"`
		ExpiresIn   int    `json:"expires_in"`
		TokenType   string `json:"token_type"`
		Scope       string `json:"scope"`
	}
	if err := json.Unmarshal(body, &parsed); err != nil {
		return oauth.Token{}, &adapter.ExecutionError{Code: adapter.ErrUpstream, Message: "decode token: " + err.Error()}
	}

	tt := parsed.TokenType
	if tt == "" {
		tt = "Bearer"
	}
	expiresIn := parsed.ExpiresIn
	if expiresIn == 0 {
		expiresIn = 3600
	}
	return oauth.Token{
		AccessToken: parsed.AccessToken,
		ExpiresAt:   time.Now().Add(time.Duration(expiresIn) * time.Second),
		TokenType:   tt,
		Scope:       parsed.Scope,
	}, nil
}

// BuildOAuthClient builds an oauth.Client from the credentials map an adapter
// receives. Pass clientID/clientSecret if you want refresh-on-expiry to work.
func BuildOAuthClient(creds map[string]interface{}, tenant, clientID, clientSecret string) *oauth.Client {
	c := oauth.NewClient(oauth.FromCredentials(creds))
	c.TokenEndpoint = TokenEndpoint(tenant)
	c.ClientID = clientID
	c.ClientSecret = clientSecret
	return c
}

// Client wraps httpclient.Client with Microsoft Graph conventions.
//
//   - Bearer auth from an oauth.Client (auto-refreshes)
//   - `Prefer: IdType="ImmutableId"` header by default — Graph's mutable IDs
//     rotate on move/copy and break sync state, so always opt into immutable.
//   - Optional `Prefer: outlook.timezone="..."` header
//   - IterPages / IterItems for `@odata.nextLink` pagination
//   - Delta for change-tracking endpoints
type Client struct {
	OAuth         *oauth.Client
	HTTP          *httpclient.Client
	Timezone      string
	ImmutableIDs  bool // default true; set false for Graph endpoints that don't support immutable IDs
}

// NewClient builds a Graph client with sensible defaults.
func NewClient(o *oauth.Client) *Client {
	return &Client{
		OAuth:        o,
		HTTP:         httpclient.New(httpclient.Options{BaseURL: BaseV1}),
		ImmutableIDs: true,
	}
}

// ClientFromCredentials is a one-liner used at the top of adapter.Execute.
func ClientFromCredentials(creds map[string]interface{}, tenant, clientID, clientSecret string) *Client {
	return NewClient(BuildOAuthClient(creds, tenant, clientID, clientSecret))
}

func (c *Client) headers(ctx context.Context, extra http.Header) (http.Header, error) {
	authVal, err := c.OAuth.AuthHeader(ctx)
	if err != nil {
		return nil, err
	}
	h := http.Header{"Authorization": {authVal}}

	preferParts := []string{}
	if c.ImmutableIDs {
		preferParts = append(preferParts, `IdType="ImmutableId"`)
	}
	if c.Timezone != "" {
		preferParts = append(preferParts, fmt.Sprintf(`outlook.timezone="%s"`, c.Timezone))
	}
	if extra != nil {
		if extraPrefer := extra.Get("Prefer"); extraPrefer != "" {
			preferParts = append(preferParts, extraPrefer)
		}
	}
	if len(preferParts) > 0 {
		h.Set("Prefer", strings.Join(preferParts, ", "))
	}
	for k, vs := range extra {
		if k == "Prefer" {
			continue
		}
		for _, v := range vs {
			h.Add(k, v)
		}
	}
	return h, nil
}

// Get fetches a single resource and decodes JSON into out.
func (c *Client) Get(ctx context.Context, path string, out interface{}, headers http.Header) error {
	h, err := c.headers(ctx, headers)
	if err != nil {
		return err
	}
	resp, err := c.HTTP.Get(ctx, path, nil, h)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	return decodeJSON(resp, out)
}

// Post sends a JSON body and decodes the response into out (out may be nil).
func (c *Client) Post(ctx context.Context, path string, body, out interface{}, headers http.Header) error {
	return c.write(ctx, http.MethodPost, path, body, out, headers)
}

// Patch sends a JSON body and decodes the response into out.
func (c *Client) Patch(ctx context.Context, path string, body, out interface{}, headers http.Header) error {
	return c.write(ctx, http.MethodPatch, path, body, out, headers)
}

// Delete sends a DELETE.
func (c *Client) Delete(ctx context.Context, path string, headers http.Header) error {
	h, err := c.headers(ctx, headers)
	if err != nil {
		return err
	}
	resp, err := c.HTTP.Delete(ctx, path, h)
	if err != nil {
		return err
	}
	resp.Body.Close()
	return nil
}

func (c *Client) write(ctx context.Context, method, path string, body, out interface{}, headers http.Header) error {
	h, err := c.headers(ctx, headers)
	if err != nil {
		return err
	}
	if h.Get("Content-Type") == "" && body != nil {
		h.Set("Content-Type", "application/json")
	}
	var raw []byte
	if body != nil {
		raw, err = json.Marshal(body)
		if err != nil {
			return &adapter.ExecutionError{Code: adapter.ErrBadRequest, Message: "marshal body: " + err.Error()}
		}
	}
	var resp *http.Response
	switch method {
	case http.MethodPost:
		resp, err = c.HTTP.Post(ctx, path, raw, h)
	case http.MethodPatch:
		resp, err = c.HTTP.Patch(ctx, path, raw, h)
	default:
		resp, err = c.HTTP.Put(ctx, path, raw, h)
	}
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if out == nil {
		io.Copy(io.Discard, resp.Body)
		return nil
	}
	return decodeJSON(resp, out)
}

// Page is a single OData collection page.
type Page struct {
	Value     []json.RawMessage `json:"value"`
	NextLink  string            `json:"@odata.nextLink"`
	DeltaLink string            `json:"@odata.deltaLink"`
}

// IterPages calls fn for each page of an OData collection, following @odata.nextLink.
func (c *Client) IterPages(ctx context.Context, path string, headers http.Header, fn func(Page) error) error {
	current := path
	for {
		var page Page
		if err := c.Get(ctx, current, &page, headers); err != nil {
			return err
		}
		if err := fn(page); err != nil {
			return err
		}
		if page.NextLink == "" {
			return nil
		}
		current = page.NextLink
	}
}

// IterItems calls fn for each item across all pages.
func (c *Client) IterItems(ctx context.Context, path string, headers http.Header, fn func(json.RawMessage) error) error {
	return c.IterPages(ctx, path, headers, func(p Page) error {
		for _, item := range p.Value {
			if err := fn(item); err != nil {
				return err
			}
		}
		return nil
	})
}

// Delta runs a delta query starting from pathOrDeltaLink. On the first call,
// pass an endpoint path (e.g. "/me/messages/delta"). On subsequent calls, pass
// the next_delta_link returned previously. Returns all items and the
// next_delta_link to persist.
func (c *Client) Delta(ctx context.Context, pathOrDeltaLink string, headers http.Header) ([]json.RawMessage, string, error) {
	var items []json.RawMessage
	nextDelta := ""
	current := pathOrDeltaLink
	for {
		var page Page
		if err := c.Get(ctx, current, &page, headers); err != nil {
			return nil, "", err
		}
		items = append(items, page.Value...)
		if page.DeltaLink != "" {
			nextDelta = page.DeltaLink
			break
		}
		if page.NextLink == "" {
			break
		}
		current = page.NextLink
	}
	return items, nextDelta, nil
}

// Me returns the signed-in user (sanity check / discovery).
func (c *Client) Me(ctx context.Context, out interface{}) error {
	return c.Get(ctx, "/me", out, nil)
}

func decodeJSON(resp *http.Response, out interface{}) error {
	if out == nil {
		io.Copy(io.Discard, resp.Body)
		return nil
	}
	if resp.StatusCode == http.StatusNoContent {
		return nil
	}
	if err := json.NewDecoder(resp.Body).Decode(out); err != nil && err != io.EOF {
		return &adapter.ExecutionError{Code: adapter.ErrUpstream, Message: "decode response: " + err.Error()}
	}
	return nil
}
