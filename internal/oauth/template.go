package oauth

import (
	"fmt"
	"net/netip"
	"net/url"
	"regexp"
	"strings"
)

var (
	placeholderRE = regexp.MustCompile(`\{([a-zA-Z_][a-zA-Z0-9_]*)\}`)
	hostLabelRE   = regexp.MustCompile(`^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$`)
)

var internalHostSuffixes = []string{
	".internal", ".local", ".localhost", ".lan", ".home", ".corp", ".svc", ".localdomain", ".arpa",
}

// resolveURL fills the {var} placeholders in template and requires the
// result to use HTTPS, except on a loopback IP address.
func (p Provider) resolveURL(template string, values map[string]string) (string, error) {
	resolved, err := p.fillURL(template, values)
	if err != nil {
		return "", err
	}
	u, err := url.Parse(resolved)
	if err != nil {
		return "", fmt.Errorf("URL does not parse: %w", err)
	}
	if u.Scheme == "https" {
		return resolved, nil
	}
	if ip, err := netip.ParseAddr(u.Hostname()); u.Scheme == "http" && err == nil && ip.IsLoopback() {
		return resolved, nil
	}
	return "", fmt.Errorf("URL %s does not use https", u.Redacted())
}

// fillURL fills the {var} placeholders in template. A placeholder in the
// host must either sit in front of a fixed domain suffix, in which case its
// value must be one DNS label, or be the whole host of a per-instance
// provider, in which case its value must be a public domain name. Values
// outside the host are path-escaped.
func (p Provider) fillURL(template string, values map[string]string) (string, error) {
	if !strings.Contains(template, "{") {
		return template, nil
	}
	authority := templateAuthority(template)
	_, anchored := hostSuffix(authority)
	wholeHost := p.PerInstanceApp && placeholderRE.FindString(authority) == authority
	if strings.Contains(authority, "{") && !anchored && !wholeHost {
		return "", fmt.Errorf("URL template %q puts a value in the host without anchoring it to a fixed domain", template)
	}

	var firstErr error
	fail := func(err error) {
		if firstErr == nil {
			firstErr = err
		}
	}
	hostEnd := strings.Index(template, authority) + len(authority)
	wantHost := authority
	var out strings.Builder
	last := 0
	for _, m := range placeholderRE.FindAllStringSubmatchIndex(template, -1) {
		name := template[m[2]:m[3]]
		v, err := p.varValue(name, values)
		if err != nil {
			fail(err)
			continue
		}
		if m[0] < hostEnd {
			v = strings.TrimSuffix(strings.ToLower(v), ".")
			switch {
			case anchored && !hostLabelRE.MatchString(v):
				fail(fmt.Errorf("value for {%s} is not a valid DNS label", name))
			case !anchored && !isPublicHost(v):
				fail(fmt.Errorf("value for {%s} is not a public domain name", name))
			}
			wantHost = strings.Replace(wantHost, template[m[0]:m[1]], v, 1)
		} else {
			v = url.PathEscape(v)
		}
		out.WriteString(template[last:m[0]])
		out.WriteString(v)
		last = m[1]
	}
	if firstErr != nil {
		return "", firstErr
	}
	out.WriteString(template[last:])
	resolved := out.String()
	u, err := url.Parse(resolved)
	if err != nil {
		return "", fmt.Errorf("resolved URL does not parse: %w", err)
	}
	if u.User != nil || u.Host != wantHost {
		return "", fmt.Errorf("resolved URL host %q does not match template host", u.Host)
	}
	return resolved, nil
}

func (p Provider) varValue(name string, values map[string]string) (string, error) {
	for _, v := range p.Vars {
		if v.Name != name {
			continue
		}
		if s := values[name]; s != "" {
			return s, nil
		}
		if v.Default != "" {
			return v.Default, nil
		}
		return "", fmt.Errorf("provider %s needs a value for %q", p.ID, name)
	}
	return "", fmt.Errorf("provider %s: URL uses undeclared variable {%s}", p.ID, name)
}

func templateAuthority(template string) string {
	rest := template
	if i := strings.Index(rest, "://"); i >= 0 {
		rest = rest[i+3:]
	}
	if i := strings.IndexAny(rest, "/?#"); i >= 0 {
		rest = rest[:i]
	}
	return rest
}

// hostSuffix returns the fixed domain after the last placeholder of a
// templated host, e.g. ".zendesk.com" for "{subdomain}.zendesk.com". A bare
// TLD does not count.
func hostSuffix(authority string) (string, bool) {
	host := authority
	if i := strings.LastIndexByte(host, ':'); i >= 0 && !strings.Contains(host[i:], "}") {
		host = host[:i]
	}
	last := strings.LastIndexByte(host, '}')
	if last < 0 {
		return "", false
	}
	suffix := host[last+1:]
	if !strings.HasPrefix(suffix, ".") || strings.ContainsAny(suffix, "{}") || strings.Count(suffix, ".") < 2 {
		return "", false
	}
	for _, label := range strings.Split(suffix[1:], ".") {
		if !hostLabelRE.MatchString(label) {
			return "", false
		}
	}
	return suffix, true
}

// isPublicHost reports whether host is syntactically a public DNS name. It
// does not resolve the name.
func isPublicHost(host string) bool {
	if host == "" || len(host) > 253 || host != strings.ToLower(host) {
		return false
	}
	if _, err := netip.ParseAddr(strings.Trim(host, "[]")); err == nil {
		return false
	}
	labels := strings.Split(host, ".")
	if len(labels) < 2 {
		return false
	}
	for _, l := range labels {
		if !hostLabelRE.MatchString(l) {
			return false
		}
	}
	tld := labels[len(labels)-1]
	if strings.Trim(tld, "abcdefghijklmnopqrstuvwxyz") != "" && !strings.HasPrefix(tld, "xn--") {
		return false
	}
	for _, suffix := range internalHostSuffixes {
		if strings.HasSuffix(host, suffix) {
			return false
		}
	}
	return true
}
