package manifest

import (
	"fmt"
	"regexp"
	"strings"

	"github.com/distribution/reference"

	"github.com/madelinecameron/constellation/internal/parampolicy"
)

var (
	namePattern       = regexp.MustCompile(`^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$`)
	versionPattern    = regexp.MustCompile(`^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$`)
	svcPattern        = regexp.MustCompile(`^svc-[a-z0-9]+(-[a-z0-9]+)*$`)
	connectorPattern  = regexp.MustCompile(`^connector-[a-z0-9]+(-[a-z0-9]+)*$`)
	providerPattern   = regexp.MustCompile(`^[a-z0-9]+(_[a-z0-9]+)*$`)
	credentialPattern = regexp.MustCompile(`^[a-z][a-z0-9_]{0,63}$`)
	capabilityPattern = regexp.MustCompile(`^[a-z0-9_]+(\.[a-z0-9_]+)+$`)
	hostPattern       = regexp.MustCompile(`^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$`)
	memoryPattern     = regexp.MustCompile(`^[1-9][0-9]*(Ki|Mi|Gi)$`)
	cpuPattern        = regexp.MustCompile(`^([1-9][0-9]*m|[0-9]+(\.[0-9]+)?)$`)
)

// ValidEgressHost reports whether h is acceptable in a manifest's egress list.
func ValidEgressHost(h string) bool { return hostPattern.MatchString(h) }

// ValidCredentialProvider reports whether p is acceptable as a credential
// provider.
func ValidCredentialProvider(p string) bool { return credentialPattern.MatchString(p) }

// FieldError is one validation failure at a dotted field path such as
// "capabilities[2].effect".
type FieldError struct {
	Field string
	Msg   string
}

func (e FieldError) Error() string { return e.Field + ": " + e.Msg }

// ValidationError lists every problem found in a document.
type ValidationError []FieldError

func (v ValidationError) Error() string {
	msgs := make([]string, len(v))
	for i, e := range v {
		msgs[i] = e.Error()
	}
	return strings.Join(msgs, "; ")
}

type validator struct{ errs ValidationError }

func (v *validator) add(field, format string, args ...any) {
	v.errs = append(v.errs, FieldError{Field: field, Msg: fmt.Sprintf(format, args...)})
}

func (v *validator) match(field, value string, re *regexp.Regexp, want string) {
	switch {
	case value == "":
		v.add(field, "is required")
	case !re.MatchString(value):
		v.add(field, "%q is not %s", value, want)
	}
}

func (v *validator) err() error {
	if len(v.errs) == 0 {
		return nil
	}
	return v.errs
}

// Validate reports every problem with the manifest in one error that wraps a
// ValidationError.
func (m *Manifest) Validate() error {
	v := &validator{}
	v.match("name", m.Name, namePattern, "a lowercase DNS label")
	v.match("version", m.Version, versionPattern, "a semantic version")

	v.match("connector.svc", m.Connector.Svc, svcPattern, "a service directory like svc-email")
	v.match("connector.name", m.Connector.Name, connectorPattern, "a connector directory like connector-gmail")
	v.match("connector.provider", m.Connector.Provider, providerPattern, "a catalog provider ID like gmail")
	if m.Connector.Image == "" {
		v.add("connector.image", "is required")
	} else if _, err := reference.ParseNormalizedNamed(m.Connector.Image); err != nil {
		v.add("connector.image", "%q is not an image reference: %v", m.Connector.Image, err)
	}

	if len(m.Capabilities) == 0 {
		v.add("capabilities", "at least one capability is required")
	}
	seen := map[string]bool{}
	for i, c := range m.Capabilities {
		field := fmt.Sprintf("capabilities[%d]", i)
		v.match(field+".name", c.Name, capabilityPattern, "a capability ID like gmail.list_messages")
		if seen[c.Name] {
			v.add(field+".name", "%q is declared more than once", c.Name)
		}
		seen[c.Name] = true
		switch c.Effect {
		case EffectRead, EffectWrite, EffectDestructive:
		case "":
			v.add(field+".effect", "is required")
		default:
			v.add(field+".effect", "%q must be one of read, write, destructive", c.Effect)
		}
		if c.Pins != nil {
			if err := parampolicy.Validate(c.Pins); err != nil {
				v.add(field+".pins", "%v", err)
			}
		}
	}

	for i, c := range m.Credentials {
		field := fmt.Sprintf("credentials[%d]", i)
		v.match(field+".provider", c.Provider, credentialPattern, "a provider ID like google")
		switch c.Kind {
		case CredentialOAuth2:
			if len(c.Scopes) == 0 {
				v.add(field+".scopes", "oauth2 credentials need at least one scope")
			}
		case CredentialAPIKey:
			if len(c.Scopes) > 0 {
				v.add(field+".scopes", "api_key credentials take no scopes")
			}
		case "":
			v.add(field+".kind", "is required")
		default:
			v.add(field+".kind", "%q must be one of api_key, oauth2", c.Kind)
		}
		for j, s := range c.Scopes {
			if strings.TrimSpace(s) == "" {
				v.add(fmt.Sprintf("%s.scopes[%d]", field, j), "is empty")
			}
		}
	}

	hosts := map[string]bool{}
	for i, h := range m.Egress {
		field := fmt.Sprintf("egress[%d]", i)
		v.match(field, h, hostPattern, "a lowercase hostname without wildcard, scheme, port or path")
		if hosts[h] {
			v.add(field, "%q is listed more than once", h)
		}
		hosts[h] = true
	}

	if m.Limits.RatePerMinute < 0 {
		v.add("limits.ratePerMinute", "must not be negative")
	}
	if m.Limits.Memory != "" && !memoryPattern.MatchString(m.Limits.Memory) {
		v.add("limits.memory", "%q is not a quantity like 256Mi", m.Limits.Memory)
	}
	if m.Limits.CPU != "" && !cpuPattern.MatchString(m.Limits.CPU) {
		v.add("limits.cpu", "%q is not a quantity like 500m or 1", m.Limits.CPU)
	}
	if err := v.err(); err != nil {
		return fmt.Errorf("invalid manifest: %w", err)
	}
	return nil
}
