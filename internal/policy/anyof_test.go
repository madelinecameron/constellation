package policy

import (
	"encoding/json"
	"slices"
	"testing"
)

const anyOfYAML = `
name: demo
version: 1.0.0
connector: {svc: svc-a, name: connector-a, provider: github, image: i}
capabilities:
  - name: github.list_repos
    effect: read
    pins:
      org: {inFold: [madelinecameron, 6rhinos], present: anyOf}
      username: {inFold: [madelinecameron, 6rhinos], present: anyOf}
      filter:
        owner: {eq: a, present: anyOf}
        team: {eq: b, present: anyOf}
  - name: github.list_org_repos
    effect: read
    pins:
      org: {eq: acme, present: anyOf}
      username: {in: [ada], present: anyOf}
`

func TestPresentAnyOf(t *testing.T) {
	p := compile(t, anyOfYAML)
	for _, tc := range []struct {
		args    string
		allowed bool
		param   string
	}{
		{`{"org": "6Rhinos", "filter": {"owner": "a"}}`, true, ""},
		{`{"username": "MadelineCameron", "filter": {"team": "b"}}`, true, ""},
		{`{"org": "6rhinos", "username": "madelinecameron", "filter": {"owner": "a", "team": "b"}}`, true, ""},
		{`{"filter": {"owner": "a"}}`, false, "org,username"},
		{`{"org": "6rhinos"}`, false, "filter.owner,filter.team"},
		{`{"org": "6rhinos", "filter": {}}`, false, "filter.owner,filter.team"},
		{`{"username": "torvalds", "filter": {"owner": "a"}}`, false, "username"},
		{`{"org": null, "filter": {"owner": "a"}}`, false, "org"},
		{`{"org": [], "filter": {"owner": "a"}}`, false, "org"},
	} {
		d, err := p.Evaluate("github.list_repos", json.RawMessage(tc.args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed != tc.allowed {
			t.Errorf("Evaluate(%s) = %+v, want allowed %v", tc.args, d, tc.allowed)
			continue
		}
		if tc.param != "" && !slices.ContainsFunc(d.Violations, func(v Violation) bool { return v.Param == tc.param }) {
			t.Errorf("Evaluate(%s) violations = %+v, want one on %s", tc.args, d.Violations, tc.param)
		}
	}
}

func TestPresentAnyOfWithCedarPins(t *testing.T) {
	p := compile(t, anyOfYAML)
	for args, allowed := range map[string]bool{
		`{"org": "acme"}`:     true,
		`{"username": "ada"}`: true,
		`{}`:                  false,
		`{"org": "other"}`:    false,
		`{"username": "bob"}`: false,
		`{"page": 2}`:         false,
		`{"org": []}`:         false,
		`{"username": []}`:    false,
	} {
		d, err := p.Evaluate("github.list_org_repos", json.RawMessage(args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed != allowed {
			t.Errorf("Evaluate(%s) = %+v, want allowed %v", args, d, allowed)
		}
	}
}
