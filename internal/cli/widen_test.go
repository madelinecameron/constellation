package cli

import (
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/manifest"
)

type parts struct {
	capabilities string
	credentials  string
	egress       string
	limits       string
	connector    string
	version      string
}

func (p parts) yaml() string {
	or := func(s, def string) string {
		if s == "" {
			return def
		}
		return s
	}
	return "name: demo\nversion: " + or(p.version, "0.1.0") + "\n" +
		"connector: {svc: svc-demo, name: connector-demo, provider: demo, image: " + or(p.connector, "example.com/connector-demo:1") + "}\n" +
		"capabilities:\n" + or(p.capabilities, "  - {name: demo.list, effect: read}\n") +
		or(p.credentials, "") + or(p.egress, "") + or(p.limits, "")
}

func parseManifest(t *testing.T, yaml string) *manifest.Manifest {
	t.Helper()
	m, err := manifest.Parse([]byte(yaml))
	if err != nil {
		t.Fatal(err)
	}
	if err := m.Validate(); err != nil {
		t.Fatalf("%v\n%s", err, yaml)
	}
	return m
}

func pinned(pins string) string {
	return "  - name: demo.list\n    effect: read\n    pins:\n" + pins
}

func TestDiffRules(t *testing.T) {
	tests := []struct {
		name     string
		old, new parts
		class    Class
		path     string
	}{
		{"capability added", parts{}, parts{capabilities: "  - {name: demo.list, effect: read}\n  - {name: demo.create, effect: write}\n"}, Widens, "capabilities[demo.create]"},
		{"capability removed", parts{capabilities: "  - {name: demo.list, effect: read}\n  - {name: demo.create, effect: write}\n"}, parts{}, Narrows, "capabilities[demo.create]"},
		{"read to write", parts{}, parts{capabilities: "  - {name: demo.list, effect: write}\n"}, Widens, "capabilities[demo.list].effect"},
		{"write to destructive", parts{capabilities: "  - {name: demo.list, effect: write}\n"}, parts{capabilities: "  - {name: demo.list, effect: destructive}\n"}, Widens, "capabilities[demo.list].effect"},
		{"destructive to read", parts{capabilities: "  - {name: demo.list, effect: destructive}\n"}, parts{}, Narrows, "capabilities[demo.list].effect"},
		{"approval dropped", parts{capabilities: "  - {name: demo.list, effect: read, requireApproval: true}\n"}, parts{}, Widens, "capabilities[demo.list].requireApproval"},
		{"approval added", parts{}, parts{capabilities: "  - {name: demo.list, effect: read, requireApproval: true}\n"}, Narrows, "capabilities[demo.list].requireApproval"},

		{"pin removed", parts{capabilities: pinned("      repo: {eq: a}\n")}, parts{}, Widens, "capabilities[demo.list].pins.repo"},
		{"pin added", parts{}, parts{capabilities: pinned("      repo: {eq: a}\n")}, Narrows, "capabilities[demo.list].pins.repo"},
		{"operator removed", parts{capabilities: pinned("      repo: {eq: a, maxLength: 5}\n")}, parts{capabilities: pinned("      repo: {eq: a}\n")}, Widens, "capabilities[demo.list].pins.repo.maxLength"},
		{"operator added", parts{capabilities: pinned("      repo: {eq: a}\n")}, parts{capabilities: pinned("      repo: {eq: a, matches: ^a$}\n")}, Narrows, "capabilities[demo.list].pins.repo.matches"},
		{"eq changed", parts{capabilities: pinned("      repo: {eq: a}\n")}, parts{capabilities: pinned("      repo: {eq: b}\n")}, Widens, "capabilities[demo.list].pins.repo.eq"},
		{"in grows", parts{capabilities: pinned("      repo: {in: [a]}\n")}, parts{capabilities: pinned("      repo: {in: [a, b]}\n")}, Widens, "capabilities[demo.list].pins.repo.in"},
		{"in shrinks", parts{capabilities: pinned("      repo: {in: [a, b]}\n")}, parts{capabilities: pinned("      repo: {in: [b]}\n")}, Narrows, "capabilities[demo.list].pins.repo.in"},
		{"in swaps", parts{capabilities: pinned("      repo: {in: [a]}\n")}, parts{capabilities: pinned("      repo: {in: [b]}\n")}, Widens, "capabilities[demo.list].pins.repo.in"},
		{"inFold grows", parts{capabilities: pinned("      owner: {inFold: [a]}\n")}, parts{capabilities: pinned("      owner: {inFold: [a, b]}\n")}, Widens, "capabilities[demo.list].pins.owner.inFold"},
		{"inFold shrinks", parts{capabilities: pinned("      owner: {inFold: [a, b]}\n")}, parts{capabilities: pinned("      owner: {inFold: [B]}\n")}, Narrows, "capabilities[demo.list].pins.owner.inFold"},
		{"inFold swaps", parts{capabilities: pinned("      owner: {inFold: [a]}\n")}, parts{capabilities: pinned("      owner: {inFold: [b]}\n")}, Widens, "capabilities[demo.list].pins.owner.inFold"},
		{"in to inFold of the same values", parts{capabilities: pinned("      owner: {in: [a, b]}\n")}, parts{capabilities: pinned("      owner: {inFold: [A, b]}\n")}, Widens, "capabilities[demo.list].pins.owner.inFold"},
		{"in to inFold gaining a value", parts{capabilities: pinned("      owner: {in: [a]}\n")}, parts{capabilities: pinned("      owner: {inFold: [a, b]}\n")}, Widens, "capabilities[demo.list].pins.owner.inFold"},
		{"in to inFold losing a value", parts{capabilities: pinned("      owner: {in: [a, b]}\n")}, parts{capabilities: pinned("      owner: {inFold: [a]}\n")}, Widens, "capabilities[demo.list].pins.owner.inFold"},
		{"inFold to in gaining a value", parts{capabilities: pinned("      owner: {inFold: [a]}\n")}, parts{capabilities: pinned("      owner: {in: [a, b]}\n")}, Widens, "capabilities[demo.list].pins.owner.in"},
		{"inFold of a Kelvin sign to inFold of k", parts{capabilities: pinned("      owner: {inFold: [\"\u212a\"]}\n")}, parts{capabilities: pinned("      owner: {inFold: [k]}\n")}, Widens, "capabilities[demo.list].pins.owner.inFold"},
		{"anyOf member added beside anyOf", parts{capabilities: pinned("      org: {inFold: [a], present: anyOf}\n")}, parts{capabilities: pinned("      org: {inFold: [a], present: anyOf}\n      username: {inFold: [a], present: anyOf}\n")}, Widens, "capabilities[demo.list].pins.username"},
		{"optional pin joins anyOf", parts{capabilities: pinned("      org: {inFold: [a], present: anyOf}\n      username: {inFold: [a]}\n")}, parts{capabilities: pinned("      org: {inFold: [a], present: anyOf}\n      username: {inFold: [a], present: anyOf}\n")}, Widens, "capabilities[demo.list].pins.username.present"},
		{"anyOf pins added together", parts{}, parts{capabilities: pinned("      org: {inFold: [a], present: anyOf}\n      username: {inFold: [a], present: anyOf}\n")}, Narrows, "capabilities[demo.list].pins.org"},
		{"inFold to in", parts{capabilities: pinned("      owner: {inFold: [a]}\n")}, parts{capabilities: pinned("      owner: {in: [a]}\n")}, Narrows, "capabilities[demo.list].pins.owner.in"},
		{"inFold to eq", parts{capabilities: pinned("      owner: {inFold: [a]}\n")}, parts{capabilities: pinned("      owner: {eq: a}\n")}, Narrows, "capabilities[demo.list].pins.owner.eq"},
		{"eq to inFold", parts{capabilities: pinned("      owner: {eq: a}\n")}, parts{capabilities: pinned("      owner: {inFold: [a]}\n")}, Widens, "capabilities[demo.list].pins.owner.inFold"},
		{"inFold added", parts{}, parts{capabilities: pinned("      owner: {inFold: [a], present: required}\n")}, Narrows, "capabilities[demo.list].pins.owner"},
		{"required presence dropped", parts{capabilities: pinned("      owner: {inFold: [a], present: required}\n")}, parts{capabilities: pinned("      owner: {inFold: [a]}\n")}, Widens, "capabilities[demo.list].pins.owner.present"},
		{"notIn shrinks", parts{capabilities: pinned("      label: {notIn: [TRASH, SPAM]}\n")}, parts{capabilities: pinned("      label: {notIn: [TRASH]}\n")}, Widens, "capabilities[demo.list].pins.label.notIn"},
		{"notIn grows", parts{capabilities: pinned("      label: {notIn: [TRASH]}\n")}, parts{capabilities: pinned("      label: {notIn: [TRASH, SPAM]}\n")}, Narrows, "capabilities[demo.list].pins.label.notIn"},
		{"notIn swaps", parts{capabilities: pinned("      label: {notIn: [TRASH]}\n")}, parts{capabilities: pinned("      label: {notIn: [SPAM]}\n")}, Widens, "capabilities[demo.list].pins.label.notIn"},
		{"lte raised", parts{capabilities: pinned("      amount: {lte: 100}\n")}, parts{capabilities: pinned("      amount: {lte: 100.5}\n")}, Widens, "capabilities[demo.list].pins.amount.lte"},
		{"lte lowered", parts{capabilities: pinned("      amount: {lte: 100}\n")}, parts{capabilities: pinned("      amount: {lte: 99}\n")}, Narrows, "capabilities[demo.list].pins.amount.lte"},
		{"gte lowered", parts{capabilities: pinned("      amount: {gte: 10}\n")}, parts{capabilities: pinned("      amount: {gte: 1}\n")}, Widens, "capabilities[demo.list].pins.amount.gte"},
		{"gte raised", parts{capabilities: pinned("      amount: {gte: 1}\n")}, parts{capabilities: pinned("      amount: {gte: 10}\n")}, Narrows, "capabilities[demo.list].pins.amount.gte"},
		{"maxLength raised", parts{capabilities: pinned("      body: {maxLength: 10000}\n")}, parts{capabilities: pinned("      body: {maxLength: 20000}\n")}, Widens, "capabilities[demo.list].pins.body.maxLength"},
		{"maxLength lowered", parts{capabilities: pinned("      body: {maxLength: 10000}\n")}, parts{capabilities: pinned("      body: {maxLength: 100}\n")}, Narrows, "capabilities[demo.list].pins.body.maxLength"},
		{"minLength lowered", parts{capabilities: pinned("      body: {minLength: 5}\n")}, parts{capabilities: pinned("      body: {minLength: 1}\n")}, Widens, "capabilities[demo.list].pins.body.minLength"},
		{"minLength raised", parts{capabilities: pinned("      body: {minLength: 1}\n")}, parts{capabilities: pinned("      body: {minLength: 5}\n")}, Narrows, "capabilities[demo.list].pins.body.minLength"},
		{"matches changed", parts{capabilities: pinned("      owner: {matches: ^a$}\n")}, parts{capabilities: pinned("      owner: {matches: ^a+$}\n")}, Widens, "capabilities[demo.list].pins.owner.matches"},
		{"forbidden to optional", parts{capabilities: pinned("      group: {present: forbidden}\n")}, parts{capabilities: pinned("      group: {present: optional}\n")}, Widens, "capabilities[demo.list].pins.group.present"},
		{"required to forbidden", parts{capabilities: pinned("      group: {present: required}\n")}, parts{capabilities: pinned("      group: {present: forbidden}\n")}, Widens, "capabilities[demo.list].pins.group.present"},
		{"optional to required", parts{capabilities: pinned("      group: {present: optional}\n")}, parts{capabilities: pinned("      group: {present: required}\n")}, Narrows, "capabilities[demo.list].pins.group.present"},
		{"required to anyOf", parts{capabilities: pinned("      group: {present: required}\n")}, parts{capabilities: pinned("      group: {present: anyOf}\n")}, Widens, "capabilities[demo.list].pins.group.present"},
		{"anyOf to required", parts{capabilities: pinned("      group: {present: anyOf}\n")}, parts{capabilities: pinned("      group: {present: required}\n")}, Narrows, "capabilities[demo.list].pins.group.present"},
		{"anyOf to optional", parts{capabilities: pinned("      group: {present: anyOf}\n")}, parts{capabilities: pinned("      group: {present: optional}\n")}, Widens, "capabilities[demo.list].pins.group.present"},
		{"optional to anyOf", parts{capabilities: pinned("      group: {present: optional}\n")}, parts{capabilities: pinned("      group: {present: anyOf}\n")}, Narrows, "capabilities[demo.list].pins.group.present"},
		{"present dropped from leaf", parts{capabilities: pinned("      group: {present: forbidden, maxLength: 3}\n")}, parts{capabilities: pinned("      group: {maxLength: 3}\n")}, Widens, "capabilities[demo.list].pins.group.present"},
		{"nested pin removed", parts{capabilities: pinned("      filter:\n        owner: {eq: me}\n        state: {eq: open}\n")}, parts{capabilities: pinned("      filter:\n        owner: {eq: me}\n")}, Widens, "capabilities[demo.list].pins.filter.state"},
		{"nested in grows", parts{capabilities: pinned("      filter:\n        state: {in: [open]}\n")}, parts{capabilities: pinned("      filter:\n        state: {in: [open, closed]}\n")}, Widens, "capabilities[demo.list].pins.filter.state.in"},

		{"credential added", parts{}, parts{credentials: "credentials:\n  - {kind: api_key, provider: demo}\n"}, Widens, "credentials[demo]"},
		{"credential removed", parts{credentials: "credentials:\n  - {kind: api_key, provider: demo}\n"}, parts{}, Narrows, "credentials[demo]"},
		{"credential kind changed", parts{credentials: "credentials:\n  - {kind: api_key, provider: demo}\n"}, parts{credentials: "credentials:\n  - {kind: oauth2, provider: demo, scopes: [read]}\n"}, Widens, "credentials[demo].kind"},
		{"scope added", parts{credentials: "credentials:\n  - {kind: oauth2, provider: demo, scopes: [read]}\n"}, parts{credentials: "credentials:\n  - {kind: oauth2, provider: demo, scopes: [read, write]}\n"}, Widens, "credentials[demo].scopes"},
		{"scope removed", parts{credentials: "credentials:\n  - {kind: oauth2, provider: demo, scopes: [read, write]}\n"}, parts{credentials: "credentials:\n  - {kind: oauth2, provider: demo, scopes: [read]}\n"}, Narrows, "credentials[demo].scopes"},

		{"egress added", parts{egress: "egress: [api.demo.example]\n"}, parts{egress: "egress: [api.demo.example, uploads.demo.example]\n"}, Widens, "egress"},
		{"egress removed", parts{egress: "egress: [api.demo.example]\n"}, parts{}, Narrows, "egress"},

		{"rate raised", parts{limits: "limits: {ratePerMinute: 60}\n"}, parts{limits: "limits: {ratePerMinute: 120}\n"}, Widens, "limits.ratePerMinute"},
		{"rate unset", parts{limits: "limits: {ratePerMinute: 60}\n"}, parts{}, Widens, "limits.ratePerMinute"},
		{"rate set", parts{}, parts{limits: "limits: {ratePerMinute: 60}\n"}, Narrows, "limits.ratePerMinute"},
		{"memory raised", parts{limits: "limits: {memory: 256Mi}\n"}, parts{limits: "limits: {memory: 1Gi}\n"}, Widens, "limits.memory"},
		{"memory lowered", parts{limits: "limits: {memory: 1Gi}\n"}, parts{limits: "limits: {memory: 1000Mi}\n"}, Narrows, "limits.memory"},
		{"cpu raised", parts{limits: "limits: {cpu: 500m}\n"}, parts{limits: "limits: {cpu: '1'}\n"}, Widens, "limits.cpu"},
		{"cpu set to zero", parts{limits: "limits: {cpu: '1'}\n"}, parts{limits: "limits: {cpu: '0'}\n"}, Widens, "limits.cpu"},
		{"cpu zero to a limit", parts{limits: "limits: {cpu: '0.0'}\n"}, parts{limits: "limits: {cpu: 500m}\n"}, Narrows, "limits.cpu"},
		{"cpu zero rewritten", parts{limits: "limits: {cpu: '0'}\n"}, parts{limits: "limits: {cpu: '0.0'}\n"}, Neutral, "limits.cpu"},
		{"cpu rewritten", parts{limits: "limits: {cpu: '1'}\n"}, parts{limits: "limits: {cpu: 1000m}\n"}, Neutral, "limits.cpu"},

		{"connector image changed", parts{}, parts{connector: "example.com/connector-demo:2"}, Neutral, "connector.image"},
		{"version changed", parts{}, parts{version: "0.2.0"}, Neutral, "version"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			changes := Diff(parseManifest(t, tt.old.yaml()), parseManifest(t, tt.new.yaml()))
			if len(changes) == 0 {
				t.Fatal("no changes")
			}
			if c := changes[0]; c.Class != tt.class || c.Path != tt.path {
				t.Fatalf("got %s %s (%s), want %s %s", c.Class, c.Path, c.Message, tt.class, tt.path)
			}
			for _, c := range changes[1:] {
				if c.Class != tt.class {
					t.Errorf("extra change %s %s (%s)", c.Class, c.Path, c.Message)
				}
			}
		})
	}
}

func TestDiffNumbersCompareByValue(t *testing.T) {
	old := parts{capabilities: pinned("      amount: {lte: 100, in: [1, 2]}\n")}
	new := parts{capabilities: pinned("      amount: {lte: 100.0, in: [2.0, 1]}\n")}
	if changes := Diff(parseManifest(t, old.yaml()), parseManifest(t, new.yaml())); len(changes) != 0 {
		t.Fatalf("changes = %+v", changes)
	}
}

// The name picks the credentials a deployment mounts, so a renamed sat can
// receive another sat's credentials.
// in checks each element of a list argument, so in [a] admits [] and
// [a, a], which eq a denies.
func TestDiffEqToInOfTheSameValueWidens(t *testing.T) {
	eq := parts{capabilities: pinned("      repo: {eq: a}\n")}
	in := parts{capabilities: pinned("      repo: {in: [a]}\n")}
	if !Widening(Diff(parseManifest(t, eq.yaml()), parseManifest(t, in.yaml()))) {
		t.Fatal("eq a to in [a] does not widen")
	}
}

func TestDiffNameChangeWidens(t *testing.T) {
	old := parseManifest(t, parts{}.yaml())
	new := parseManifest(t, strings.Replace(parts{}.yaml(), "name: demo", "name: demo-admin", 1))
	changes := Diff(old, new)
	if len(changes) != 1 || changes[0].Class != Widens || changes[0].Path != "name" {
		t.Fatalf("changes = %+v", changes)
	}
}

func TestDiffNotInComparesLikeThePolicy(t *testing.T) {
	old := parts{capabilities: pinned("      label: {notIn: [TRASH, '5']}\n")}
	new := parts{capabilities: pinned("      label: {notIn: [trash, 5]}\n")}
	if changes := Diff(parseManifest(t, old.yaml()), parseManifest(t, new.yaml())); len(changes) != 0 {
		t.Fatalf("changes = %+v", changes)
	}
	in := parts{capabilities: pinned("      label: {in: [TRASH]}\n")}
	inFolded := parts{capabilities: pinned("      label: {in: [trash]}\n")}
	if !Widening(Diff(parseManifest(t, in.yaml()), parseManifest(t, inFolded.yaml()))) {
		t.Fatal("in compared case-insensitively")
	}
}

func TestDiffLeafReplacedByNested(t *testing.T) {
	old := parts{capabilities: pinned("      filter: {eq: x}\n")}
	new := parts{capabilities: pinned("      filter:\n        owner: {eq: me}\n")}
	changes := Diff(parseManifest(t, old.yaml()), parseManifest(t, new.yaml()))
	if !Widening(changes) {
		t.Fatalf("not widening: %+v", changes)
	}
}

func TestDiffIdentical(t *testing.T) {
	m := parseManifest(t, demoSat)
	if changes := Diff(m, m); len(changes) != 0 {
		t.Fatalf("changes = %+v", changes)
	}
}

func TestWriteChanges(t *testing.T) {
	narrow := strings.Replace(demoSat, "  - name: demo.list\n    effect: read\n", "", 1)
	tests := []struct {
		name     string
		old, new string
		want     string
	}{
		{"widening", narrow, demoSat, "WIDENS   capabilities[demo.list]: capability demo.list added (read)"},
		{"narrowing", demoSat, narrow, "NARROWS  capabilities[demo.list]: capability demo.list removed"},
		{"same", demoSat, demoSat, "no changes"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			ta := newTestApp(t)
			writeChanges(ta.App, Diff(parseManifest(t, tt.old), parseManifest(t, tt.new)))
			if !strings.Contains(ta.stdout.String(), tt.want) {
				t.Fatalf("stdout = %s, want %q", ta.stdout, tt.want)
			}
		})
	}
}

func TestDiffInToRequiredInFoldWidens(t *testing.T) {
	old := parts{capabilities: pinned("      owner: {in: [Example-Org]}\n")}
	new := parts{capabilities: pinned("      owner: {inFold: [example-org], present: required}\n")}
	changes := Diff(parseManifest(t, old.yaml()), parseManifest(t, new.yaml()))
	if len(changes) != 2 || !Widening(changes) {
		t.Fatalf("changes = %+v", changes)
	}
}
