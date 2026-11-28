package cli

import (
	"cmp"
	"errors"
	"fmt"
	"maps"
	"regexp"
	"slices"
	"strings"

	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/oauth"
)

// accessLevel is the one choice the default wizard asks for.
type accessLevel string

const (
	accessRead      accessLevel = "read"
	accessReadWrite accessLevel = "read+write"
	accessPick      accessLevel = "pick"
)

func (l accessLevel) describe(service string) string {
	switch l {
	case accessRead:
		return "Reads " + service + ". Cannot change or delete anything."
	case accessReadWrite:
		return "Reads and changes " + service + ", asking you to approve each change. Cannot delete anything."
	}
	return "Chosen " + service + " tools."
}

// access asks for an access level and returns the capabilities it grants,
// with scope pins. Capabilities already in sat.yaml keep their settings,
// with their effect raised to the connector's if it declares a higher one;
// new ones get their effect, and approval unless they only read. When the
// connector declares scope roles, it asks for them first and leaves out of
// Read only and Read and write the tools that cannot be limited to them.
func (w *wizard) access() (accessLevel, []manifest.Capability, error) {
	var limits []roleLimit
	if len(w.roles) > 0 {
		var err error
		if limits, err = w.askRoles(); err != nil {
			return "", nil, err
		}
	}
	var reads, writes, leftOut []string
	for _, name := range slices.Sorted(maps.Keys(w.decls)) {
		effect := guessEffect(w.decls[name])
		if effect != manifest.EffectDestructive && len(unlimitedRoles(w.decls[name], limits)) > 0 {
			leftOut = append(leftOut, name)
			continue
		}
		switch effect {
		case manifest.EffectRead:
			reads = append(reads, name)
		case manifest.EffectWrite:
			writes = append(writes, name)
		}
	}
	readWrite := slices.Sorted(slices.Values(append(slices.Clone(reads), writes...)))

	var options []choice
	if len(reads) > 0 {
		options = append(options, choice{Label: fmt.Sprintf("Read only (%d tools)", len(reads)), Value: string(accessRead)})
	}
	if len(writes) > 0 {
		options = append(options, choice{Label: fmt.Sprintf("Read and write (%d tools, you approve each write)", len(readWrite)), Value: string(accessReadWrite)})
	}
	options = append(options, choice{Label: "Pick tools", Value: string(accessPick)})
	def := options[0].Value
	if w.old != nil {
		have := make([]string, len(w.old.Capabilities))
		for i, c := range w.old.Capabilities {
			have[i] = c.Name
		}
		slices.Sort(have)
		switch {
		case len(reads) > 0 && slices.Equal(have, reads):
			def = string(accessRead)
		case len(writes) > 0 && slices.Equal(have, readWrite):
			def = string(accessReadWrite)
		default:
			def = string(accessPick)
		}
	}
	answer, err := w.p.Select("Access",
		"What an agent may do with "+w.conn.Short()+". Tools that delete are left out unless you pick them.", options, def)
	if err != nil {
		return "", nil, err
	}

	level := accessLevel(answer)
	var names []string
	switch level {
	case accessRead:
		names = reads
		w.reportLeftOut(limits, slices.DeleteFunc(leftOut, func(name string) bool {
			return guessEffect(w.decls[name]) != manifest.EffectRead
		}))
	case accessReadWrite:
		names = readWrite
		w.reportLeftOut(limits, leftOut)
	default:
		if names, err = w.pickCapabilities(); err != nil {
			return "", nil, err
		}
		w.reportUnlimited(limits, names)
	}

	caps := make([]manifest.Capability, 0, len(names))
	for _, name := range names {
		if old, ok := w.oldCapability(name); ok {
			old.Pins = maps.Clone(old.Pins)
			caps = append(caps, w.raiseEffect(old))
			continue
		}
		c := manifest.Capability{Name: name, Effect: guessEffect(w.decls[name])}
		c.RequireApproval = c.Effect != manifest.EffectRead
		caps = append(caps, c)
	}
	if len(w.roles) > 0 {
		w.rolePins(caps, limits)
	} else if err := w.scopePins(caps); err != nil {
		return "", nil, err
	}
	return level, caps, nil
}

// raiseEffect raises c's effect to the one the connector declares for it
// when that is higher, and then requires approval unless c only reads. The
// diff against the old sat.yaml reports it as widening.
func (w *wizard) raiseEffect(c manifest.Capability) manifest.Capability {
	declared, ok := declaredEffect(w.decls[c.Name])
	if !ok || effectRank[declared] <= effectRank[c.Effect] {
		return c
	}
	w.logf("%s: the connector now declares effect %s, raised from %s\n", c.Name, declared, c.Effect)
	c.Effect = declared
	c.RequireApproval = c.RequireApproval || declared != manifest.EffectRead
	return c
}

var scopeArgument = regexp.MustCompile(`^(owner|repo|repository|org|organization|workspace|team|project|account|calendar|folder|drive|channel|zone|site|board|base|space|bucket|domain|database|namespace|environment|store|shop|mailbox|server|guild)(_?(id|name|slug|key|gid))?$`)

// scopeArguments are the string arguments naming where a capability acts,
// such as a repository or calendar, that at least a third of caps take, and
// at least two of them unless there is only one.
func (w *wizard) scopeArguments(caps []manifest.Capability) []string {
	count := map[string]int{}
	for _, c := range caps {
		for arg, p := range schemaProperties(w.decls[c.Name]) {
			if p.kind() == "string" && len(p.Enum) == 0 && scopeArgument.MatchString(arg) {
				count[arg]++
			}
		}
	}
	var args []string
	for arg, n := range count {
		if 3*n >= len(caps) && n >= min(2, len(caps)) {
			args = append(args, arg)
		}
	}
	slices.Sort(args)
	return args
}

// scopePins asks once for each scope argument and pins it in every
// capability that takes it: with in when there are several values or the
// argument is already pinned with in, else with eq. An empty answer removes
// the pin. Arguments already pinned some other way are left alone.
func (w *wizard) scopePins(caps []manifest.Capability) error {
	for _, arg := range w.scopeArguments(caps) {
		var with []int
		var about string
		for i, c := range caps {
			if p, ok := schemaProperties(w.decls[c.Name])[arg]; ok {
				with = append(with, i)
				about = cmp.Or(about, p.Description)
			}
		}
		def, ok := scopeValue(caps, with, arg)
		if !ok {
			continue
		}
		useIn := slices.ContainsFunc(with, func(i int) bool {
			leaf, _ := caps[i].Pins[arg].(map[string]any)
			_, ok := leaf["in"]
			return ok
		})
		desc := fmt.Sprintf("Limit %s to one value, or several separated by commas, in the %d tools that take it. Leave empty for any.", arg, len(with))
		if about != "" {
			desc = about + "\n" + desc
		}
		answer, err := w.p.Input("Limit "+arg, desc, def, nil)
		if err != nil {
			return err
		}
		values := splitList(answer)
		for _, i := range with {
			pins := caps[i].Pins
			switch {
			case len(values) == 0:
				delete(pins, arg)
			case len(values) == 1 && !useIn:
				pins = setPin(pins, arg, map[string]any{"eq": values[0]})
			default:
				pins = setPin(pins, arg, map[string]any{"in": toAny(values)})
			}
			if len(pins) == 0 {
				pins = nil
			}
			caps[i].Pins = pins
		}
	}
	return nil
}

func setPin(pins map[string]any, arg string, leaf map[string]any) map[string]any {
	if pins == nil {
		pins = map[string]any{}
	}
	pins[arg] = leaf
	return pins
}

// scopeValue is the value the capabilities at with already pin arg to, as
// the scope question shows it. It is not ok when they disagree or pin arg
// with other operators than a single eq or in.
func scopeValue(caps []manifest.Capability, with []int, arg string) (string, bool) {
	value, seen := "", false
	for _, i := range with {
		raw, ok := caps[i].Pins[arg]
		if !ok {
			continue
		}
		v, ok := renderScope(raw)
		if !ok || (seen && v != value) {
			return "", false
		}
		value, seen = v, true
	}
	return value, true
}

// renderScope is the value a scope question shows for a pin with a single
// eq or in, as the heuristic scope questions write it.
func renderScope(raw any) (string, bool) {
	p, ok := parseScopePin(raw)
	if !ok || p.required || p.op == "inFold" {
		return "", false
	}
	return strings.Join(p.values, ", "), true
}

// renderRoleScope is renderScope that also takes the pins role questions
// write: inFold, and present: required or anyOf.
func renderRoleScope(raw any) (string, bool) {
	p, ok := parseScopePin(raw)
	if !ok {
		return "", false
	}
	return strings.Join(p.values, ", "), true
}

// scopePin is a pin leaf of one eq, in or inFold of strings, optionally
// with present: required or anyOf.
type scopePin struct {
	op       string
	values   []string
	required bool
}

func parseScopePin(raw any) (scopePin, bool) {
	leaf, ok := raw.(map[string]any)
	if !ok {
		return scopePin{}, false
	}
	var p scopePin
	for op, v := range leaf {
		switch op {
		case "present":
			if v != "required" && v != "anyOf" {
				return scopePin{}, false
			}
			p.required = true
		case "eq":
			s, ok := v.(string)
			if !ok || p.op != "" {
				return scopePin{}, false
			}
			p.op, p.values = op, []string{s}
		case "in", "inFold":
			list, ok := v.([]any)
			if !ok || p.op != "" {
				return scopePin{}, false
			}
			p.op, p.values = op, make([]string, len(list))
			for i, v := range list {
				if p.values[i], ok = v.(string); !ok {
					return scopePin{}, false
				}
			}
		default:
			return scopePin{}, false
		}
	}
	return p, p.op != ""
}

// defaultCredentialKind is oauth2 when the capabilities declare scopes,
// unless the provider's connector takes a personal token, which is simpler
// to set up than an OAuth app.
func defaultCredentialKind(provider string, scopes []string) manifest.CredentialKind {
	if _, ok := personalTokens[provider]; ok || len(scopes) == 0 {
		return manifest.CredentialAPIKey
	}
	return manifest.CredentialOAuth2
}

// inferCredentials is the credential caps need, asking only for what
// cannot be inferred: an OAuth provider sat auth does not know, or scopes
// when the connector names none.
func (w *wizard) inferCredentials(caps []manifest.Capability) ([]manifest.Credential, error) {
	scopeSet := map[string]bool{}
	for _, c := range caps {
		for _, s := range w.decls[c.Name].GetRequiredScopes() {
			scopeSet[s] = true
		}
	}
	scopes := slices.Sorted(maps.Keys(scopeSet))
	cred := manifest.Credential{Kind: defaultCredentialKind(w.provider(), scopes), Provider: w.provider()}
	var rest []manifest.Credential
	if w.old != nil {
		if len(w.old.Credentials) == 0 {
			return nil, nil
		}
		old := w.old.Credentials[0]
		cred.Kind, cred.Provider = old.Kind, old.Provider
		if len(scopes) == 0 {
			scopes = old.Scopes
		}
		rest = w.old.Credentials[1:]
	}
	if cred.Kind != manifest.CredentialOAuth2 {
		return append([]manifest.Credential{cred}, rest...), nil
	}

	var err error
	if cred.Provider, err = w.oauthProvider(cred.Provider); err != nil {
		return nil, err
	}
	if len(scopes) == 0 {
		extra, err := w.p.Input("OAuth scopes", "The connector names no scopes for these capabilities. Comma-separated.", "", nil)
		if err != nil {
			return nil, err
		}
		if scopes = splitList(extra); len(scopes) == 0 {
			return nil, errors.New("oauth2 credentials need at least one scope")
		}
	}
	cred.Scopes = slices.Clone(scopes)
	return append([]manifest.Credential{cred}, rest...), nil
}

// oauthProvider is provider when sat auth knows it, and otherwise asks.
func (w *wizard) oauthProvider(provider string) (string, error) {
	ids := oauth.IDs()
	if slices.Contains(ids, provider) {
		return provider, nil
	}
	return w.p.Select("OAuth provider", "The authorization server sat auth signs in with.", choices(ids), ids[0])
}
