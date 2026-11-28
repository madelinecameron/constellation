package policy

import (
	"encoding/json"
	"slices"
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/manifest"
)

const inFoldYAML = `
name: demo
version: 1.0.0
connector: {svc: svc-a, name: connector-a, provider: github, image: i}
capabilities:
  - name: github.get_repo
    effect: read
    pins:
      owner: {inFold: [madelinecameron, 6rhinos], present: required}
      repo: {inFold: [Constellation]}
`

func TestInFold(t *testing.T) {
	p := compile(t, inFoldYAML)
	if strings.Contains(p.Cedar(), "madelinecameron") {
		t.Errorf("inFold pin reached Cedar:\n%s", p.Cedar())
	}
	for _, tc := range []struct {
		args    string
		allowed bool
		rule    string
	}{
		{`{"owner": "madelinecameron"}`, true, ""},
		{`{"owner": "MadelineCameron", "repo": "constellation"}`, true, ""},
		{`{"owner": "6RHINOS", "repo": "CONSTELLATION"}`, true, ""},
		{`{"owner": ["6rhinos", "MadelineCameron"]}`, true, ""},
		{`{}`, false, "present"},
		{`{"repo": "constellation"}`, false, "present"},
		{`{"owner": null}`, false, "inFold"},
		{`{"owner": "someone-else"}`, false, "inFold"},
		{`{"owner": "madelinecameron2"}`, false, "inFold"},
		{`{"owner": ["6rhinos", "other"]}`, false, "inFold"},
		{`{"owner": 6}`, false, "inFold"},
		{`{"owner": "6rhinos", "repo": "other"}`, false, "inFold"},
	} {
		d, err := p.Evaluate("github.get_repo", json.RawMessage(tc.args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed != tc.allowed {
			t.Errorf("Evaluate(%s) = %+v, want allowed %v", tc.args, d, tc.allowed)
			continue
		}
		if tc.rule != "" && !slices.ContainsFunc(d.Violations, func(v Violation) bool { return v.Rule == tc.rule }) {
			t.Errorf("Evaluate(%s) violations = %+v, want rule %s", tc.args, d.Violations, tc.rule)
		}
		for _, r := range d.Reasons {
			if strings.Contains(r, "someone-else") || strings.Contains(r, "other") {
				t.Errorf("reason %q quotes the argument", r)
			}
		}
	}
}

func TestInFoldRejectsNonStringOperands(t *testing.T) {
	m, err := manifest.Parse([]byte(strings.Replace(inFoldYAML, "[Constellation]", "[Constellation, 7]", 1)))
	if err != nil {
		t.Fatal(err)
	}
	if _, err := Compile(m); err == nil || !strings.Contains(err.Error(), "inFold") {
		t.Fatalf("Compile err = %v, want an invalid inFold operand", err)
	}
}
