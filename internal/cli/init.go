package cli

import (
	"cmp"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"maps"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strconv"
	"strings"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/oauth"
	"github.com/madelinecameron/constellation/internal/parampolicy"
)

func (a *App) initSat(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("init", "[<connector>] [--name <name>] [--advanced] [--rebuild]")
	name := fs.String("name", "", "name of the new sat (default: the connector's name without connector-)")
	advanced := fs.Bool("advanced", false, advancedUsage)
	rebuild := fs.Bool("rebuild", false, "rebuild the sat-base and connector images even if they exist")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) > 1 {
		return 0, usageError(fs, "expected one connector, e.g. github; run sat connectors to list them")
	}
	if a.Prompter == nil {
		return 0, errNotTerminal
	}
	h, err := a.home()
	if err != nil {
		return 0, err
	}
	repo, err := a.repo()
	if err != nil {
		return 0, err
	}
	refs, err := listConnectors(repo)
	if err != nil {
		return 0, err
	}
	var conn connectorRef
	if len(pos) == 1 {
		conn, err = findConnector(refs, pos[0])
	} else {
		conn, err = a.pickConnector(refs)
	}
	if err != nil {
		return 0, err
	}
	satName := cmp.Or(*name, conn.Short())
	if err := home.ValidateName(satName); err != nil {
		return 0, fmt.Errorf("%w; choose another with --name", err)
	}
	if _, err := os.Stat(h.ManifestPath(satName)); err == nil {
		return 0, fmt.Errorf("sat %s already exists; change it with: sat edit %s", satName, satName)
	} else if !errors.Is(err, os.ErrNotExist) {
		return 0, err
	}
	return a.configure(ctx, h, repo, conn, satName, nil, *advanced, *rebuild)
}

func (a *App) edit(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("edit", "<name> [--advanced] [--rebuild]")
	advanced := fs.Bool("advanced", false, advancedUsage)
	rebuild := fs.Bool("rebuild", false, "rebuild the sat-base and connector images even if they exist")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 1 {
		return 0, usageError(fs, "expected one sat name")
	}
	if a.Prompter == nil {
		return 0, errNotTerminal
	}
	h, err := a.home()
	if err != nil {
		return 0, err
	}
	old, err := loadSat(h, pos[0])
	if err != nil {
		return 0, err
	}
	repo, err := a.repo()
	if err != nil {
		return 0, err
	}
	conn := connectorRef{Svc: old.Connector.Svc, Name: old.Connector.Name}
	return a.configure(ctx, h, repo, conn, old.Name, old, *advanced, *rebuild)
}

const advancedUsage = "ask about each capability's effect, approval and pins, and about credentials and egress"

// configure runs the wizard for the sat called name on conn, starting from
// old when editing, and writes its sat.yaml and sat.lock.
func (a *App) configure(ctx context.Context, h home.Home, repo string, conn connectorRef, name string, old *manifest.Manifest, advanced, rebuild bool) (int, error) {
	if _, err := os.Stat(conn.dir(repo)); err != nil {
		return 0, fmt.Errorf("connector %s/%s is not in %s: %w", conn.Svc, conn.Name, repo, err)
	}
	image, err := a.ensureConnectorImage(ctx, conn, rebuild)
	if err != nil {
		return 0, err
	}
	out, err := printCapabilitiesFromImage(ctx, a.Runner, image)
	if err != nil {
		return 0, fmt.Errorf("reading connector capabilities: %w", err)
	}
	decls, roles, err := parseConnector(out)
	if err != nil {
		return 0, err
	}
	if len(decls) == 0 {
		return 0, fmt.Errorf("%s declares no capabilities", conn.Name)
	}

	w := &wizard{p: a.Prompter, logf: a.logf, decls: decls, roles: roles, old: old, conn: conn, connDir: conn.dir(repo), advanced: advanced}
	m, err := w.run(name)
	if err != nil {
		return 0, err
	}
	data, err := m.MarshalYAML()
	if err != nil {
		return 0, err
	}
	written, err := manifest.Parse(data)
	if err != nil {
		return 0, err
	}
	l, err := buildLock(written, decls)
	if err != nil {
		return 0, err
	}

	a.logf("\n%s\n", data)
	confirmDefault := true
	description := "And lock it to the capabilities " + image + " declares."
	if old != nil {
		changes := Diff(old, m)
		if oldLock, err := manifest.LoadLock(h.LockPath(name)); err == nil {
			changes = append(changes, schemaChanges(oldLock, l)...)
		}
		writeChanges(a, changes)
		if Widening(changes) {
			confirmDefault = false
			a.logln("\nThese changes give the sat more access than it has now. Read the WIDENS lines before you write them.")
			description = "This gives the sat more access. " + description
		}
	}
	path := h.ManifestPath(name)
	ok, err := a.Prompter.Confirm("Write "+path+"?", description, confirmDefault)
	if err != nil {
		return 0, err
	}
	if !ok {
		a.logln("nothing written")
		return ExitOK, nil
	}
	if err := os.MkdirAll(h.SatDir(name), 0o755); err != nil {
		return 0, err
	}
	if err := os.WriteFile(path, data, 0o644); err != nil {
		return 0, err
	}
	if err := manifest.WriteLock(h.LockPath(name), l); err != nil {
		return 0, err
	}
	a.logf("wrote %s and sat.lock (%d capabilities)\n", path, len(l.Capabilities))

	a.logln("\nNext:")
	if len(m.Credentials) > 0 {
		store, err := credstore.For(h, a.Keyring, name)
		if err != nil {
			return 0, err
		}
		if _, err := store.Get(ctx, name); errors.Is(err, credstore.ErrNotFound) {
			a.logf("  sat auth %s\n", name)
		}
	}
	a.logln("  sat up")
	return ExitOK, nil
}

// wizard asks for each part of a sat.yaml, starting from old when editing.
// Unless advanced, it asks only for an access level and scope pins and
// infers the rest.
type wizard struct {
	p        Prompter
	logf     func(format string, args ...any)
	decls    map[string]*connectorv1.CapabilityDeclaration
	roles    []*connectorv1.ScopeRole
	old      *manifest.Manifest
	conn     connectorRef
	connDir  string
	advanced bool
}

func (w *wizard) run(satName string) (*manifest.Manifest, error) {
	m := &manifest.Manifest{
		Name:    satName,
		Version: "0.1.0",
		Connector: manifest.Connector{
			Svc:      w.conn.Svc,
			Name:     w.conn.Name,
			Provider: w.provider(),
			Image:    w.conn.image(),
		},
		Limits: manifest.Limits{RatePerMinute: 60, Memory: "256Mi", CPU: "500m"},
	}
	if w.old != nil {
		m.Version = cmp.Or(w.old.Version, m.Version)
		m.Description = w.old.Description
		if w.old.Limits != (manifest.Limits{}) {
			m.Limits = w.old.Limits
		}
	}

	var err error
	if w.advanced {
		if m.Description, err = w.p.Input("Description", "What an agent can do with this sat, and what it cannot.", m.Description, nil); err != nil {
			return nil, err
		}
		if m.Capabilities, err = w.capabilities(); err != nil {
			return nil, err
		}
		if m.Credentials, err = w.credentials(m.Capabilities); err != nil {
			return nil, err
		}
	} else {
		var level accessLevel
		if level, m.Capabilities, err = w.access(); err != nil {
			return nil, err
		}
		if m.Description == "" {
			m.Description = level.describe(w.conn.Short())
		}
		if m.Credentials, err = w.inferCredentials(m.Capabilities); err != nil {
			return nil, err
		}
	}
	if m.Egress, err = w.egress(m.Credentials); err != nil {
		return nil, err
	}
	if err := m.Validate(); err != nil {
		return nil, err
	}
	return m, nil
}

// provider is the provider the connector's capabilities declare.
func (w *wizard) provider() string {
	providers := map[string]bool{}
	for _, d := range w.decls {
		if d.GetProvider() != "" {
			providers[d.GetProvider()] = true
		}
	}
	if len(providers) == 1 {
		for p := range providers {
			return p
		}
	}
	return strings.ReplaceAll(w.conn.Short(), "-", "_")
}

func (w *wizard) oldCapability(name string) (manifest.Capability, bool) {
	if w.old == nil {
		return manifest.Capability{}, false
	}
	return w.old.Capability(name)
}

// pickCapabilities asks which capabilities the sat has, preselecting those
// already in sat.yaml.
func (w *wizard) pickCapabilities() ([]string, error) {
	names := slices.Sorted(maps.Keys(w.decls))
	options := make([]choice, len(names))
	for i, name := range names {
		d := w.decls[name]
		_, had := w.oldCapability(name)
		options[i] = choice{
			Label:    fmt.Sprintf("%-23s %s  %s", effectLabel(d), name, truncate(plainDescription(d), 70)),
			Value:    name,
			Selected: had,
		}
	}
	picked, err := w.p.MultiSelect("Capabilities",
		"Space selects, / filters, enter confirms. Anything not selected is denied. Effects marked (guessed) come from the tool's name, not the connector.",
		options, func(v []string) error {
			if len(v) == 0 {
				return errors.New("pick at least one capability")
			}
			return nil
		})
	if err != nil {
		return nil, err
	}
	slices.Sort(picked)
	return picked, nil
}

func (w *wizard) capabilities() ([]manifest.Capability, error) {
	picked, err := w.pickCapabilities()
	if err != nil {
		return nil, err
	}

	// Capabilities already in sat.yaml stay as they are unless picked here.
	var kept []string
	for _, name := range picked {
		if _, ok := w.oldCapability(name); ok {
			kept = append(kept, name)
		}
	}
	redo := map[string]bool{}
	if len(kept) > 0 {
		options := make([]choice, len(kept))
		for i, name := range kept {
			old, _ := w.oldCapability(name)
			options[i] = choice{Label: name + "  " + describeCapability(old), Value: name}
		}
		names, err := w.p.MultiSelect("Reconfigure",
			"Capabilities already in sat.yaml keep their settings. Select any to set up again.", options, nil)
		if err != nil {
			return nil, err
		}
		for _, name := range names {
			redo[name] = true
		}
	}

	caps := make([]manifest.Capability, 0, len(picked))
	var fresh []string
	for _, name := range picked {
		if old, ok := w.oldCapability(name); ok && !redo[name] {
			caps = append(caps, w.raiseEffect(old))
			continue
		}
		c, err := w.effect(w.decls[name])
		if err != nil {
			return nil, err
		}
		caps = append(caps, c)
		fresh = append(fresh, name)
	}
	if err := w.pinCapabilities(caps, fresh); err != nil {
		return nil, err
	}
	return caps, nil
}

// effect asks what a capability does and whether each call needs approval,
// as one question. Names that mean read are not asked about: a read needs
// no approval.
func (w *wizard) effect(d *connectorv1.CapabilityDeclaration) (manifest.Capability, error) {
	name := d.GetCapabilityId()
	c := manifest.Capability{Name: name, Effect: guessEffect(d)}
	if c.Effect == manifest.EffectRead {
		return c, nil
	}
	options := []choice{
		{Label: "destructive, ask me to approve each call", Value: "destructive+approval"},
		{Label: "destructive", Value: "destructive"},
	}
	def := "destructive+approval"
	if c.Effect == manifest.EffectWrite {
		options = append([]choice{
			{Label: "write", Value: "write"},
			{Label: "write, ask me to approve each call", Value: "write+approval"},
			{Label: "read: it only reads data", Value: "read"},
		}, options...)
		def = "write"
	}
	about := "The connector declares it " + string(c.Effect) + "."
	if _, ok := declaredEffect(d); !ok {
		about = "Effect " + string(c.Effect) + " (guessed) from the name."
	}
	answer, err := w.p.Select(name, plainDescription(d)+"\n"+about+" Approval asks you in your MCP client before the call runs.", options, def)
	if err != nil {
		return c, err
	}
	effect, approval, _ := strings.Cut(answer, "+")
	c.Effect = manifest.Effect(effect)
	c.RequireApproval = approval == "approval"
	return c, nil
}

// pinCapabilities asks once which of the newly set up capabilities to pin,
// then only about those.
func (w *wizard) pinCapabilities(caps []manifest.Capability, fresh []string) error {
	var options []choice
	for _, name := range fresh {
		if hasArguments(w.decls[name]) {
			options = append(options, choice{Label: name, Value: name})
		}
	}
	if len(options) == 0 {
		return nil
	}
	names, err := w.p.MultiSelect("Pins",
		"Pins limit the argument values an agent may pass, e.g. one folder or repository. Select the capabilities to pin, or none.", options, nil)
	if err != nil {
		return err
	}
	for _, name := range names {
		pins, err := w.pins(w.decls[name])
		if err != nil {
			return err
		}
		if len(pins) == 0 {
			continue
		}
		for i := range caps {
			if caps[i].Name == name {
				caps[i].Pins = pins
			}
		}
	}
	return nil
}

func hasArguments(d *connectorv1.CapabilityDeclaration) bool {
	return len(schemaProperties(d)) > 0
}

// schemaProperties are the top-level arguments of d's parameter schema.
func schemaProperties(d *connectorv1.CapabilityDeclaration) map[string]schemaProperty {
	var schema struct {
		Properties map[string]schemaProperty `json:"properties"`
	}
	if json.Unmarshal([]byte(d.GetParameterSchemaJson()), &schema) != nil {
		return nil
	}
	return schema.Properties
}

// schemaRequired lists the top-level arguments d's parameter schema
// requires.
func schemaRequired(d *connectorv1.CapabilityDeclaration) []string {
	var schema struct {
		Required []string `json:"required"`
	}
	if json.Unmarshal([]byte(d.GetParameterSchemaJson()), &schema) != nil {
		return nil
	}
	return schema.Required
}

// schemaProperty is the part of a JSON Schema property pins are built from.
type schemaProperty struct {
	Type        any    `json:"type"`
	Description string `json:"description"`
	Enum        []any  `json:"enum"`
	Scope       string `json:"x-scope"`
}

func (p schemaProperty) kind() string {
	switch t := p.Type.(type) {
	case string:
		return t
	case []any:
		for _, v := range t {
			if s, ok := v.(string); ok && s != "null" {
				return s
			}
		}
	}
	return ""
}

func (w *wizard) pins(d *connectorv1.CapabilityDeclaration) (map[string]any, error) {
	props := schemaProperties(d)
	if len(props) == 0 {
		return nil, nil
	}
	args := slices.Sorted(maps.Keys(props))
	options := make([]choice, len(args))
	for i, arg := range args {
		p := props[arg]
		options[i] = choice{Label: fmt.Sprintf("%s (%s)  %s", arg, cmp.Or(p.kind(), "any"), truncate(p.Description, 60)), Value: arg}
	}
	picked, err := w.p.MultiSelect("Arguments of "+d.GetCapabilityId()+" to pin",
		"Select the arguments to limit.", options, nil)
	if err != nil {
		return nil, err
	}
	pins := map[string]any{}
	for _, arg := range picked {
		leaf, err := w.pinArgument(d.GetCapabilityId(), arg, props[arg])
		if err != nil {
			return nil, err
		}
		if len(leaf) > 0 {
			pins[arg] = leaf
		}
	}
	if err := parampolicy.Validate(pins); err != nil {
		return nil, err
	}
	return pins, nil
}

var pinOperators = map[string][]choice{
	"string": {
		{Label: "eq: must equal", Value: "eq"},
		{Label: "in: must be one of", Value: "in"},
		{Label: "inFold: must be one of, ignoring case", Value: "inFold"},
		{Label: "notIn: must not be any of", Value: "notIn"},
		{Label: "maxLength: at most N characters", Value: "maxLength"},
		{Label: "matches: must match a regular expression", Value: "matches"},
	},
	"number": {
		{Label: "eq: must equal", Value: "eq"},
		{Label: "in: must be one of", Value: "in"},
		{Label: "notIn: must not be any of", Value: "notIn"},
		{Label: "gte: at least", Value: "gte"},
		{Label: "lte: at most", Value: "lte"},
	},
	"boolean": {{Label: "eq: must equal", Value: "eq"}},
}

var presentOperator = choice{Label: "present: required, optional or forbidden", Value: "present"}

func (w *wizard) pinArgument(capability, arg string, p schemaProperty) (map[string]any, error) {
	kind := p.kind()
	if kind == "integer" {
		kind = "number"
	}
	options := append(slices.Clone(pinOperators[kind]), presentOperator)
	ops, err := w.p.MultiSelect(fmt.Sprintf("How to pin %s.%s", capability, arg), p.Description, options, nil)
	if err != nil {
		return nil, err
	}
	leaf := map[string]any{}
	for _, op := range ops {
		v, err := w.pinValue(capability+"."+arg, op, kind, p)
		if err != nil {
			return nil, err
		}
		leaf[op] = v
	}
	return leaf, nil
}

func (w *wizard) pinValue(path, op, kind string, p schemaProperty) (any, error) {
	title := fmt.Sprintf("%s %s", path, op)
	enum := enumStrings(p.Enum)
	switch {
	case op == "present":
		return w.p.Select(title, "", []choice{
			{Label: "forbidden: the agent may not pass it", Value: "forbidden"},
			{Label: "required: the agent must pass it", Value: "required"},
			{Label: "anyOf: the agent must pass it or another argument marked anyOf", Value: "anyOf"},
			{Label: "optional", Value: "optional"},
		}, "forbidden")
	case kind == "boolean":
		v, err := w.p.Select(title, "", []choice{{Label: "true", Value: "true"}, {Label: "false", Value: "false"}}, "true")
		return v == "true", err
	case op == "maxLength":
		v, err := w.p.Input(title, "A whole number of characters.", "", func(s string) error {
			if n, err := strconv.Atoi(strings.TrimSpace(s)); err != nil || n < 0 {
				return errors.New("enter a whole number")
			}
			return nil
		})
		return json.Number(strings.TrimSpace(v)), err
	case op == "matches":
		return w.p.Input(title, "A regular expression, not a glob. It matches anywhere in the value; anchor it with ^ and $ to match the whole value, e.g. ^[a-z0-9-]+$.", "", func(s string) error {
			_, err := regexp.Compile(s)
			return err
		})
	case len(enum) > 0 && op == "eq":
		return w.p.Select(title, "", choices(enum), enum[0])
	case len(enum) > 0 && (op == "in" || op == "notIn"):
		v, err := w.p.MultiSelect(title, "", choices(enum), nonEmpty)
		return toAny(v), err
	case op == "in" || op == "notIn" || op == "inFold":
		v, err := w.p.Input(title, "Comma-separated values.", "", func(s string) error {
			_, err := parseList(s, kind)
			return err
		})
		if err != nil {
			return nil, err
		}
		return parseList(v, kind)
	default:
		v, err := w.p.Input(title, "", "", func(s string) error {
			_, err := parseScalar(s, kind)
			return err
		})
		if err != nil {
			return nil, err
		}
		return parseScalar(v, kind)
	}
}

func nonEmpty(v []string) error {
	if len(v) == 0 {
		return errors.New("pick at least one")
	}
	return nil
}

func parseScalar(s, kind string) (any, error) {
	s = strings.TrimSpace(s)
	if kind != "number" {
		if s == "" {
			return nil, errors.New("enter a value")
		}
		return s, nil
	}
	if _, ok := parampolicy.Number(s); !ok {
		return nil, fmt.Errorf("%q is not a number", s)
	}
	return json.Number(s), nil
}

func parseList(s, kind string) ([]any, error) {
	var list []any
	for _, part := range strings.Split(s, ",") {
		v, err := parseScalar(part, kind)
		if err != nil {
			return nil, err
		}
		list = append(list, v)
	}
	return list, nil
}

func (w *wizard) credentials(caps []manifest.Capability) ([]manifest.Credential, error) {
	scopeSet := map[string]bool{}
	for _, c := range caps {
		for _, s := range w.decls[c.Name].GetRequiredScopes() {
			scopeSet[s] = true
		}
	}
	var old *manifest.Credential
	if w.old != nil && len(w.old.Credentials) > 0 {
		old = &w.old.Credentials[0]
		for _, s := range old.Scopes {
			scopeSet[s] = true
		}
	}
	scopes := slices.Sorted(maps.Keys(scopeSet))

	def := string(defaultCredentialKind(w.provider(), scopes))
	if old != nil {
		def = string(old.Kind)
	}
	kind, err := w.p.Select("Credentials", "How the connector authenticates to the service.", []choice{
		{Label: "oauth2: sign in with the provider (sat auth opens a browser)", Value: "oauth2"},
		{Label: "api_key: a token or key you paste", Value: "api_key"},
		{Label: "none", Value: "none"},
	}, def)
	if err != nil || kind == "none" {
		return nil, err
	}

	provider := w.provider()
	if old != nil && string(old.Kind) == kind {
		provider = old.Provider
	}
	if kind == "api_key" {
		return []manifest.Credential{{Kind: manifest.CredentialAPIKey, Provider: provider}}, nil
	}

	if provider, err = w.oauthProvider(provider); err != nil {
		return nil, err
	}

	cred := manifest.Credential{Kind: manifest.CredentialOAuth2, Provider: provider}
	scopeOptions := make([]choice, len(scopes))
	for i, s := range scopes {
		scopeOptions[i] = choice{Label: s, Value: s, Selected: old == nil || slices.Contains(old.Scopes, s)}
	}
	if len(scopeOptions) > 0 {
		if cred.Scopes, err = w.p.MultiSelect("OAuth scopes", "Preselected: what the chosen capabilities need.", scopeOptions, nil); err != nil {
			return nil, err
		}
	}
	if len(cred.Scopes) == 0 {
		extra, err := w.p.Input("OAuth scopes", "The connector names no scopes for these capabilities. Comma-separated.", "", nil)
		if err != nil {
			return nil, err
		}
		cred.Scopes = splitList(extra)
	}
	if len(cred.Scopes) == 0 {
		return nil, errors.New("oauth2 credentials need at least one scope")
	}
	return []manifest.Credential{cred}, nil
}

func (w *wizard) egress(creds []manifest.Credential) ([]string, error) {
	found, err := connectorHosts(w.connDir)
	if err != nil {
		return nil, err
	}
	var tokenHosts []string
	for _, c := range creds {
		if p, ok := oauth.Lookup(c.Provider); ok && c.Kind == manifest.CredentialOAuth2 {
			if u, err := url.Parse(p.TokenURL); err == nil && manifest.ValidEgressHost(u.Hostname()) {
				tokenHosts = appendUnique(tokenHosts, u.Hostname())
			}
		}
	}
	found = appendUnique(found, tokenHosts...)
	var old []string
	if w.old != nil {
		old = w.old.Egress
	}
	if !w.advanced {
		hosts := found
		if w.old != nil {
			hosts = appendUnique(slices.Clone(old), tokenHosts...)
		}
		if len(hosts) > 0 || w.old != nil {
			slices.Sort(hosts)
			return hosts, nil
		}
		extra, err := w.p.Input("Egress hosts", "The connector's source names no https hosts. Comma-separated hostnames it may reach on port 443; leave empty for none.", "", validHosts)
		return splitList(extra), err
	}
	hosts := appendUnique(slices.Clone(old), found...)
	slices.Sort(hosts)
	options := make([]choice, len(hosts))
	for i, h := range hosts {
		options[i] = choice{Label: h, Value: h, Selected: len(old) == 0 || slices.Contains(old, h)}
	}
	var picked []string
	if len(options) > 0 {
		if picked, err = w.p.MultiSelect("Egress hosts",
			"The only hosts the connector may reach, on port 443. Found in the connector's source and OAuth provider.", options, nil); err != nil {
			return nil, err
		}
	}
	extra, err := w.p.Input("Other egress hosts", "Comma-separated hostnames; leave empty for none.", "", validHosts)
	if err != nil {
		return nil, err
	}
	return appendUnique(picked, splitList(extra)...), nil
}

func validHosts(s string) error {
	for _, h := range splitList(s) {
		if !manifest.ValidEgressHost(h) {
			return fmt.Errorf("%q is not a lowercase hostname", h)
		}
	}
	return nil
}

var hostInSource = regexp.MustCompile(`https://([a-z0-9.-]+\.[a-z]{2,63})\b`)

// connectorHosts lists the https hosts a connector's source names, leaving
// out tests, fixtures and example domains.
func connectorHosts(dir string) ([]string, error) {
	set := map[string]bool{}
	err := filepath.WalkDir(dir, func(path string, d fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if d.IsDir() {
			if d.Name() == "fixtures" || d.Name() == "tests" || d.Name() == "__pycache__" {
				return filepath.SkipDir
			}
			return nil
		}
		if !strings.HasSuffix(d.Name(), ".py") || strings.HasPrefix(d.Name(), "test_") {
			return nil
		}
		src, err := os.ReadFile(path)
		if err != nil {
			return err
		}
		for _, m := range hostInSource.FindAllStringSubmatch(string(src), -1) {
			h := m[1]
			if strings.Contains(h, "example") || !manifest.ValidEgressHost(h) {
				continue
			}
			set[h] = true
		}
		return nil
	})
	return slices.Sorted(maps.Keys(set)), err
}

func connectorMarksDestructive(d *connectorv1.CapabilityDeclaration) bool {
	return strings.HasPrefix(d.GetDescription(), manifest.DestructivePrefix)
}

var readVerb = regexp.MustCompile(`\.(get|list|search|read|query|find|fetch|download|export|describe|count|check|lookup)(_|$)`)

// declaredEffect is the effect the connector declares for d, or its legacy
// destructive description prefix. It is not ok when the connector says
// nothing about d's effect.
func declaredEffect(d *connectorv1.CapabilityDeclaration) (manifest.Effect, bool) {
	switch d.GetEffect() {
	case connectorv1.Effect_EFFECT_READ:
		return manifest.EffectRead, true
	case connectorv1.Effect_EFFECT_WRITE:
		return manifest.EffectWrite, true
	case connectorv1.Effect_EFFECT_DESTRUCTIVE:
		return manifest.EffectDestructive, true
	}
	if connectorMarksDestructive(d) {
		return manifest.EffectDestructive, true
	}
	return "", false
}

// guessEffect is the connector's declared effect, or a guess from the
// capability name.
func guessEffect(d *connectorv1.CapabilityDeclaration) manifest.Effect {
	if e, ok := declaredEffect(d); ok {
		return e
	}
	if readVerb.MatchString(d.GetCapabilityId()) {
		return manifest.EffectRead
	}
	return manifest.EffectWrite
}

// effectLabel is d's effect in brackets, marked when it is guessed from the
// name.
func effectLabel(d *connectorv1.CapabilityDeclaration) string {
	label := "[" + string(guessEffect(d)) + "]"
	if _, ok := declaredEffect(d); !ok {
		label += " (guessed)"
	}
	return label
}

func plainDescription(d *connectorv1.CapabilityDeclaration) string {
	return strings.Join(strings.Fields(strings.TrimPrefix(d.GetDescription(), manifest.DestructivePrefix)), " ")
}

func describeCapability(c manifest.Capability) string {
	s := string(c.Effect)
	if c.RequireApproval {
		s += ", approval"
	}
	if len(c.Pins) > 0 {
		s += ", pins " + strings.Join(slices.Sorted(maps.Keys(c.Pins)), ", ")
	}
	return "(" + s + ")"
}

func truncate(s string, n int) string {
	r := []rune(s)
	if len(r) <= n {
		return s
	}
	return string(r[:n-1]) + "…"
}

func enumStrings(enum []any) []string {
	var out []string
	for _, v := range enum {
		if s, ok := v.(string); ok {
			out = append(out, s)
		}
	}
	return out
}

func choices(values []string) []choice {
	out := make([]choice, len(values))
	for i, v := range values {
		out[i] = choice{Label: v, Value: v}
	}
	return out
}

func toAny(values []string) []any {
	out := make([]any, len(values))
	for i, v := range values {
		out[i] = v
	}
	return out
}

func splitList(s string) []string {
	var out []string
	for _, part := range strings.Split(s, ",") {
		if part = strings.TrimSpace(part); part != "" {
			out = append(out, part)
		}
	}
	return out
}

func appendUnique(list []string, values ...string) []string {
	for _, v := range values {
		if !slices.Contains(list, v) {
			list = append(list, v)
		}
	}
	return list
}
