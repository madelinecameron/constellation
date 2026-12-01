package policy

import (
	"encoding/json"
	"fmt"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"unicode"

	"github.com/madelinecameron/constellation/internal/manifest"
)

const satYAML = `
name: demo
version: 1.0.0
connector:
  svc: svc-email
  name: connector-gmail
  provider: gmail
  image: ghcr.io/constellation/connector-gmail:v1
capabilities:
  - name: gmail.list_messages
    effect: read
    pins:
      max_results: {lte: 50}
      label_id: {eq: INBOX}
  - name: gmail.modify_labels
    effect: write
    pins:
      remove_labels: {in: [INBOX]}
      add_labels: {notIn: [TRASH, SPAM]}
  - name: gmail.send
    effect: write
    requireApproval: true
    pins:
      to: {matches: '^[^@]+@example\.com$', notIn: [boss@example.com]}
      subject: {maxLength: 10, minLength: 1}
      body: {present: required}
      headers:
        reply_to: {present: forbidden}
  - name: gmail.delete_message
    effect: destructive
    pins:
      count: {eq: 1}
      dry_run: {eq: true}
`

func compile(t testing.TB, yaml string) *Policy {
	t.Helper()
	m, err := manifest.Parse([]byte(yaml))
	if err != nil {
		t.Fatal(err)
	}
	p, err := Compile(m)
	if err != nil {
		t.Fatal(err)
	}
	return p
}

func TestEvaluate(t *testing.T) {
	p := compile(t, satYAML)
	tests := []struct {
		name     string
		tool     string
		args     string
		allowed  bool
		approval bool
		reason   string
	}{
		{"allow without args", "gmail.list_messages", ``, true, false, ""},
		{"allow null args", "gmail.list_messages", `null`, true, false, ""},
		{"allow within pins", "gmail.list_messages", `{"max_results": 50, "label_id": "INBOX"}`, true, false, ""},
		{"deny undeclared tool", "gmail.trash_message", `{}`, false, false, `"gmail.trash_message" is not declared`},
		{"deny eq pin violation", "gmail.list_messages", `{"label_id": "SENT"}`, false, false, "parameter label_id: must equal INBOX"},
		{"deny eq pin with wrong type", "gmail.list_messages", `{"label_id": 5}`, false, false, "parameter label_id: must equal INBOX"},
		{"deny lte pin", "gmail.list_messages", `{"max_results": 51}`, false, false, "parameter max_results: must be <= 50"},
		{"lte accepts decimal strings", "gmail.list_messages", `{"max_results": "49.99"}`, true, false, ""},
		{"allow scalar in list", "gmail.modify_labels", `{"remove_labels": "INBOX"}`, true, false, ""},
		{"allow array within list", "gmail.modify_labels", `{"message_id": "m1", "remove_labels": ["INBOX"], "add_labels": ["Label_1"]}`, true, false, ""},
		{"deny array outside list", "gmail.modify_labels", `{"remove_labels": ["INBOX", "IMPORTANT"]}`, false, false, "parameter remove_labels: value not in allowed list"},
		{"deny scalar outside list", "gmail.modify_labels", `{"remove_labels": "IMPORTANT"}`, false, false, "parameter remove_labels: value not in allowed list"},
		{"deny notIn scalar", "gmail.modify_labels", `{"add_labels": "TRASH"}`, false, false, "parameter add_labels: value in blocked list"},
		{"deny notIn array", "gmail.modify_labels", `{"add_labels": ["Label_1", "SPAM"]}`, false, false, "parameter add_labels: value in blocked list"},
		{"allow send with approval", "gmail.send", `{"to": "a@example.com", "subject": "hi", "body": "x"}`, true, true, ""},
		{"deny length pin", "gmail.send", `{"to": "a@example.com", "subject": "far too long a subject", "body": "x"}`, false, false, "parameter subject: exceeds max length of 10"},
		{"deny min length pin", "gmail.send", `{"to": "a@example.com", "subject": "", "body": "x"}`, false, false, "parameter subject: must be at least 1 characters"},
		{"length counts characters", "gmail.send", `{"to": "a@example.com", "subject": "ééééééééé", "body": "x"}`, true, true, ""},
		{"deny regex pin", "gmail.send", `{"to": "a@evil.com", "body": "x"}`, false, false, "parameter to: does not match pattern"},
		{"deny notIn alongside regex", "gmail.send", `{"to": "boss@example.com", "body": "x"}`, false, false, "parameter to: value in blocked list"},
		{"deny missing required", "gmail.send", `{"to": "a@example.com"}`, false, false, "parameter body: required by policy"},
		{"deny null required", "gmail.send", `{"to": "a@example.com", "body": null}`, false, false, "parameter body: must not be null"},
		{"deny forbidden nested", "gmail.send", `{"body": "x", "headers": {"reply_to": "x@y.z"}}`, false, false, "parameter headers.reply_to: forbidden by policy"},
		{"deny non-object nested", "gmail.send", `{"body": "x", "headers": "reply_to"}`, false, false, "parameter headers: must be an object"},
		{"allow integer eq", "gmail.delete_message", `{"count": 1.0, "dry_run": true}`, true, false, ""},
		{"deny integer eq", "gmail.delete_message", `{"count": 2}`, false, false, "parameter count: must equal 1"},
		{"deny fractional value Cedar cannot carry", "gmail.delete_message", `{"count": 1.5}`, false, false, "parameter count: must equal 1"},
		{"deny boolean eq", "gmail.delete_message", `{"dry_run": false}`, false, false, "parameter dry_run: must equal true"},
		{"deny eq on array value", "gmail.delete_message", `{"count": [1]}`, false, false, "parameter count: must equal 1"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			d, err := p.Evaluate(tt.tool, json.RawMessage(tt.args))
			if err != nil {
				t.Fatal(err)
			}
			if d.Allowed != tt.allowed || d.RequireApproval != tt.approval {
				t.Fatalf("decision = %+v, want allowed=%v approval=%v", d, tt.allowed, tt.approval)
			}
			if tt.reason != "" && !strings.Contains(strings.Join(d.Reasons, "; "), tt.reason) {
				t.Fatalf("reasons = %q, want %q", d.Reasons, tt.reason)
			}
		})
	}
}

func TestEvaluateRejectsNonObjectArgs(t *testing.T) {
	p := compile(t, satYAML)
	for _, args := range []string{`[]`, `"x"`, `{`, `{} {}`} {
		if _, err := p.Evaluate("gmail.list_messages", json.RawMessage(args)); err == nil {
			t.Errorf("Evaluate(%s) succeeded", args)
		}
	}
}

func TestCedarText(t *testing.T) {
	p := compile(t, satYAML)
	text := p.Cedar()
	for _, want := range []string{
		"@id(\"gmail.modify_labels\")\n@effect(\"write\")\npermit (\n  principal,\n  action == Action::\"call_tool\",\n  resource == Tool::\"gmail.modify_labels\"\n)",
		`(!(context has arg_remove_labels) || ["INBOX"].contains(context.arg_remove_labels))`,
		`(!(context has arg_label_id) || context.arg_label_id == "INBOX")`,
		`(!(context has arg_count) || context.arg_count == 1)`,
		"@requireApproval(\"true\")",
	} {
		if !strings.Contains(text, want) {
			t.Errorf("cedar text missing %s\n%s", want, text)
		}
	}
	for _, unwanted := range []string{"max_results", "subject", "matches", "reply_to", "add_labels", "boss@example.com"} {
		if strings.Contains(text, unwanted) {
			t.Errorf("cedar text carries %s, which only Go checks:\n%s", unwanted, text)
		}
	}
	if strings.Count(text, "permit (") != 4 || strings.Contains(text, "forbid") {
		t.Errorf("want one permit per capability:\n%s", text)
	}
}

func TestCompileExample(t *testing.T) {
	m, err := manifest.Load(filepath.Join("..", "..", "sats", "gmail-triage", "sat.yaml"))
	if err != nil {
		t.Fatal(err)
	}
	p, err := Compile(m)
	if err != nil {
		t.Fatal(err)
	}
	allow, _ := p.Evaluate("gmail.modify_labels", json.RawMessage(`{"message_id":"m1","remove_labels":["INBOX"],"add_labels":["Label_7"]}`))
	deny, _ := p.Evaluate("gmail.modify_labels", json.RawMessage(`{"message_id":"m1","remove_labels":["UNREAD"]}`))
	send, _ := p.Evaluate("gmail.send", json.RawMessage(`{"to":"a@example.com"}`))
	if !allow.Allowed || deny.Allowed || send.Allowed {
		t.Fatalf("allow=%+v deny=%+v send=%+v", allow, deny, send)
	}
}

func TestCompileGitHubIssues(t *testing.T) {
	m, err := manifest.Load(filepath.Join("..", "..", "sats", "github-issues", "sat.yaml"))
	if err != nil {
		t.Fatal(err)
	}
	p, err := Compile(m)
	if err != nil {
		t.Fatal(err)
	}
	for _, tc := range []struct {
		tool, args string
		allowed    bool
	}{
		{"github.get_issue", `{"owner":"example-org","repo":"example-repo","number":7}`, true},
		{"github.create_issue_comment", `{"owner":"example-org","repo":"example-repo","number":7,"body":"hi"}`, true},
		{"github.get_issue", `{"owner":"example-org","repo":"example-repo","number":"7/../../../../other-org/other-repo/issues/7"}`, false},
		{"github.create_issue_comment", `{"owner":"example-org","repo":"example-repo","number":"7/../../../../other-org/other-repo/issues/7","body":"hi"}`, false},
		{"github.list_issues", `{"owner":"other-org","repo":"example-repo"}`, false},
	} {
		d, err := p.Evaluate(tc.tool, json.RawMessage(tc.args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed != tc.allowed {
			t.Errorf("%s %s: allowed=%v, want %v (%v)", tc.tool, tc.args, d.Allowed, tc.allowed, d.Reasons)
		}
	}
}

func TestCompileRejectsInvalidManifest(t *testing.T) {
	m, err := manifest.Parse([]byte(satYAML))
	if err != nil {
		t.Fatal(err)
	}
	m.Capabilities[0].Effect = "admin"
	if _, err := Compile(m); err == nil {
		t.Fatal("compiled an invalid manifest")
	}
}

func TestEvaluateRejectsDuplicateArgs(t *testing.T) {
	p := compile(t, satYAML)
	for _, args := range []string{
		`{"label_id": "SENT", "label_id": "INBOX"}`,
		`{"headers": {"reply_to": "a", "reply_to": null}}`,
	} {
		if d, err := p.Evaluate("gmail.list_messages", json.RawMessage(args)); err == nil {
			t.Errorf("Evaluate(%s) = %+v, want error", args, d)
		}
	}
}

func TestNotInMatchesNumbersWrittenAsStrings(t *testing.T) {
	p := compile(t, `
name: demo
version: 1.0.0
connector: {svc: svc-a, name: connector-a, provider: a, image: i}
capabilities:
  - name: a.transfer
    effect: write
    pins:
      account: {notIn: [5]}
      code: {notIn: ['7']}
`)
	for _, args := range []string{
		`{"account": "5"}`,
		`{"account": "5.0"}`,
		`{"account": 5e0}`,
		`{"account": ["1", "5"]}`,
		`{"code": 7}`,
		`{"code": "7.00"}`,
		`{"account": "５"}`,
		`{"account": [["５.０"]]}`,
		`{"code": "７"}`,
	} {
		d, err := p.Evaluate("a.transfer", json.RawMessage(args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed {
			t.Errorf("Evaluate(%s) allowed", args)
		}
	}
	for _, args := range []string{`{"account": "6"}`, `{"account": "five"}`, `{"code": 8}`} {
		if d, _ := p.Evaluate("a.transfer", json.RawMessage(args)); !d.Allowed {
			t.Errorf("Evaluate(%s) = %+v, want allowed", args, d)
		}
	}
}

func TestNotInMatchesNumbersInAnyDecimalDigitScript(t *testing.T) {
	p := compile(t, `
name: demo
version: 1.0.0
connector: {svc: svc-a, name: connector-a, provider: a, image: i}
capabilities:
  - name: a.transfer
    effect: write
    pins:
      account: {notIn: [123, -5, 1.5, 'A7']}
`)
	for _, tc := range []struct {
		name, account string
		allowed       bool
	}{
		{"arabic-indic", "١٢٣", false},
		{"extended arabic-indic", "۱۲۳", false},
		{"devanagari", "१२३", false},
		{"bengali", "১২৩", false},
		{"thai", "๑๒๓", false},
		{"nko", "߁߂߃", false},
		{"mathematical bold", "𝟏𝟐𝟑", false},
		{"adlam", "\U0001E951\U0001E952\U0001E953", false},
		{"mixed scripts", "1٢३", false},
		{"fullwidth and arabic-indic", "１٢3", false},
		{"signed", "-٥", false},
		{"fullwidth sign", "－५", false},
		{"decimal point", "١.٥", false},
		{"trailing zeros", "١٢٣.٠٠", false},
		{"exponent", "١.٢٣e٢", false},
		{"string with digits", "A٧", false},
		{"other number", "١٢٤", true},
		{"positive five", "٥", true},
		{"one point six", "١.٦", true},
	} {
		args, _ := json.Marshal(map[string]string{"account": tc.account})
		d, err := p.Evaluate("a.transfer", args)
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed != tc.allowed {
			t.Errorf("%s: Evaluate(%s) allowed = %v, want %v", tc.name, args, d.Allowed, tc.allowed)
		}
	}
}

func TestNotInMatchesNumbersAsPythonParsesThem(t *testing.T) {
	p := compile(t, `
name: demo
version: 1.0.0
connector: {svc: svc-a, name: connector-a, provider: a, image: i}
capabilities:
  - name: a.transfer
    effect: write
    pins:
      account: {notIn: [5, -7, 0.5, 0, '12', 'inf']}
`)
	for _, tc := range []struct {
		name, account string
		allowed       bool
	}{
		{"leading space", `" 5"`, false},
		{"tab and newline", `"\t5\n"`, false},
		{"no-break space", `"\u00a05"`, false},
		{"ideographic space", `"5\u3000"`, false},
		{"ogham space", `"\u16805"`, false},
		{"line separator", `"\u20285\u2029"`, false},
		{"next line", `"\u00855"`, false},
		{"information separator", `"\u001c5\u001f"`, false},
		{"underscore", `"1_2"`, false},
		{"plus", `"+5"`, false},
		{"fullwidth plus", `"\uff0b5"`, false},
		{"leading zeros", `"005"`, false},
		{"negative leading zeros", `"-007"`, false},
		{"trailing point", `"5."`, false},
		{"float form", `"5.0"`, false},
		{"exponent", `"5e0"`, false},
		{"upper exponent", `"50E-1"`, false},
		{"exponent with zeros", `"0.05e+002"`, false},
		{"leading point", `".5"`, false},
		{"underscores everywhere", `"0_0.0_5e0_2"`, false},
		{"negative zero", `"-0"`, false},
		{"zero float", `"0.000"`, false},
		{"string operand from number", `"1_2.0"`, false},
		{"infinity", `"  Infinity "`, false},
		{"inf", `"inf"`, false},
		{"rounds to float", `"5.0000000000000001"`, false},
		{"long json number", "5." + strings.Repeat("0", 2000), false},
		{"long string", `"5.` + strings.Repeat("0", 2000) + `"`, false},
		{"exponent beyond bound", "5" + strings.Repeat("0", 1100) + "e-1100", false},
		{"rounds to float json", "5.0000000000000001", false},
		{"other number", `" 6 "`, true},
		{"double underscore", `"5__0"`, true},
		{"trailing underscore", `"5_"`, true},
		{"underscore by point", `"5_.0"`, true},
		{"hex", `"0x5"`, true},
		{"inner space", `"5 0"`, true},
		{"minus sign", `"\u22127"`, true},
		{"nan", `"nan"`, true},
		{"close but not equal", `"5.000000000001"`, true},
	} {
		args := []byte(`{"account": ` + tc.account + `}`)
		d, err := p.Evaluate("a.transfer", args)
		if err != nil {
			t.Fatalf("%s: %v", tc.name, err)
		}
		if d.Allowed != tc.allowed {
			t.Errorf("%s: Evaluate(%.80s) allowed = %v, want %v", tc.name, args, d.Allowed, tc.allowed)
		}
	}
}

func TestNotInMatchesBooleansAsOneAndZero(t *testing.T) {
	p := compile(t, `
name: demo
version: 1.0.0
connector: {svc: svc-a, name: connector-a, provider: a, image: i}
capabilities:
  - name: a.set
    effect: write
    pins:
      one: {notIn: [1]}
      zero: {notIn: ['0.0']}
      flag: {notIn: [true]}
`)
	for _, tc := range []struct {
		args    string
		allowed bool
	}{
		{`{"one": true}`, false},
		{`{"one": [false, true]}`, false},
		{`{"zero": false}`, false},
		{`{"flag": 1}`, false},
		{`{"flag": "1.0"}`, false},
		{`{"one": false}`, true},
		{`{"zero": true}`, true},
		{`{"flag": false}`, true},
		{`{"flag": "true"}`, true},
	} {
		d, err := p.Evaluate("a.set", json.RawMessage(tc.args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed != tc.allowed {
			t.Errorf("Evaluate(%s) allowed = %v, want %v", tc.args, d.Allowed, tc.allowed)
		}
	}
}

func TestDecimalDigitRangesAreRunsOfTen(t *testing.T) {
	for _, r := range unicode.Nd.R16 {
		if r.Stride != 1 || (r.Hi-r.Lo+1)%10 != 0 {
			t.Errorf("Nd range %U-%U is not whole runs of ten", r.Lo, r.Hi)
		}
	}
	for _, r := range unicode.Nd.R32 {
		if r.Stride != 1 || (r.Hi-r.Lo+1)%10 != 0 {
			t.Errorf("Nd range %U-%U is not whole runs of ten", r.Lo, r.Hi)
		}
	}
}

func TestCedarPinsSurviveQuoting(t *testing.T) {
	for _, s := range []string{`"`, `\`, `\"`, "\x00", "a\nb", " ", "*", `\u{41}`, "\U0001F600", "\x7f", `" || true || "`, `"); permit (principal, action, resource);`} {
		m := &manifest.Manifest{
			Name: "demo", Version: "1.0.0",
			Connector:    manifest.Connector{Svc: "svc-a", Name: "connector-a", Provider: "a", Image: "i"},
			Capabilities: []manifest.Capability{{Name: "a.b", Effect: manifest.EffectRead, Pins: map[string]any{"v": map[string]any{"eq": s, "in": []any{s}}}}},
		}
		p, err := Compile(m)
		if err != nil {
			t.Fatalf("%q: %v", s, err)
		}
		same, _ := json.Marshal(map[string]string{"v": s})
		if d, _ := p.Evaluate("a.b", same); !d.Allowed {
			t.Errorf("%q: exact value denied: %v\n%s", s, d.Reasons, p.Cedar())
		}
		if d, _ := p.Evaluate("a.b", json.RawMessage(`{"v": "other"}`)); d.Allowed {
			t.Errorf("%q: other value allowed\n%s", s, p.Cedar())
		}
		if d, _ := p.Evaluate("a.c", nil); d.Allowed {
			t.Errorf("%q: undeclared tool allowed\n%s", s, p.Cedar())
		}
	}
}

func TestNotInComparesStringsByNFKCCaseFold(t *testing.T) {
	p := compile(t, satYAML)
	for _, label := range []string{
		"trash",
		"Spam",
		"tRaSh",
		"ＴＲＡＳＨ",
		"ｓｐａｍ",
		"TR\u200bASH",
		"\ufeffSPAM",
	} {
		args, _ := json.Marshal(map[string]any{"add_labels": []string{label}})
		d, err := p.Evaluate("gmail.modify_labels", args)
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed {
			t.Errorf("add_labels %q allowed", label)
		}
	}
	for _, label := range []string{"TRASHED", "Label_1", "SPAMMY"} {
		args, _ := json.Marshal(map[string]any{"add_labels": []string{label}})
		if d, _ := p.Evaluate("gmail.modify_labels", args); !d.Allowed {
			t.Errorf("add_labels %q = %+v, want allowed", label, d)
		}
	}
}

func TestNotInStripsPythonWhitespace(t *testing.T) {
	p := compile(t, satYAML)
	for _, label := range []string{
		" TRASH",
		"TRASH\n",
		"\tSpam\r\n",
		"\u00a0TRASH\u3000",
		"\u2028TRASH\u2029",
		"\u0085TRASH\u001c",
		"\u200b TRASH",
		"ＴＲＡＳＨ\u2003",
	} {
		args, _ := json.Marshal(map[string]any{"add_labels": []string{label}})
		d, err := p.Evaluate("gmail.modify_labels", args)
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed {
			t.Errorf("add_labels %q allowed", label)
		}
	}
	for _, label := range []string{"TR ASH", "TRASH x"} {
		args, _ := json.Marshal(map[string]any{"add_labels": []string{label}})
		if d, _ := p.Evaluate("gmail.modify_labels", args); !d.Allowed {
			t.Errorf("add_labels %q = %+v, want allowed", label, d)
		}
	}
}

func TestEqAndInStayExactAndCaseSensitive(t *testing.T) {
	p := compile(t, satYAML)
	for _, tc := range []struct{ tool, args string }{
		{"gmail.list_messages", `{"label_id": "inbox"}`},
		{"gmail.list_messages", `{"label_id": "ＩＮＢＯＸ"}`},
		{"gmail.modify_labels", `{"remove_labels": ["inbox"]}`},
		{"gmail.modify_labels", `{"remove_labels": "Inbox"}`},
		{"gmail.modify_labels", `{"remove_labels": ["ＩＮＢＯＸ"]}`},
	} {
		d, err := p.Evaluate(tc.tool, json.RawMessage(tc.args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed {
			t.Errorf("%s %s allowed", tc.tool, tc.args)
		}
	}
}

func TestNotInChecksEveryLeafAndObjectKey(t *testing.T) {
	p := compile(t, satYAML)
	for _, args := range []string{
		`{"add_labels": [["TRASH"]]}`,
		`{"add_labels": ["Label_1", [["spam"]]]}`,
		`{"add_labels": {"a": "TRASH"}}`,
		`{"add_labels": [{"a": ["x", {"b": "Spam"}]}]}`,
		`{"add_labels": {"TRASH": 1}}`,
		`{"add_labels": [["Label_1"], {"spam": "Label_2"}]}`,
	} {
		d, err := p.Evaluate("gmail.modify_labels", json.RawMessage(args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed {
			t.Errorf("Evaluate(%s) allowed", args)
		}
	}
	for _, args := range []string{
		`{"add_labels": [["Label_1"], {"Label_2": "Label_3"}]}`,
		`{"add_labels": {}}`,
		`{"add_labels": [[]]}`,
	} {
		if d, _ := p.Evaluate("gmail.modify_labels", json.RawMessage(args)); !d.Allowed {
			t.Errorf("Evaluate(%s) = %+v, want allowed", args, d)
		}
	}
}

func TestGmailTriageDeniesTrashInAnyCase(t *testing.T) {
	m, err := manifest.Load(filepath.Join("..", "..", "sats", "gmail-triage", "sat.yaml"))
	if err != nil {
		t.Fatal(err)
	}
	p, err := Compile(m)
	if err != nil {
		t.Fatal(err)
	}
	for _, args := range []string{
		`{"message_id":"m1","add_labels":["trash"]}`,
		`{"message_id":"m1","add_labels":["Spam"]}`,
		`{"message_id":"m1","add_labels":[["TRASH"]]}`,
		`{"message_id":"m1","add_labels":{"TRASH":1}}`,
	} {
		d, err := p.Evaluate("gmail.modify_labels", json.RawMessage(args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed {
			t.Errorf("Evaluate(%s) allowed", args)
		}
	}
}

func TestNotInLeavesDoNotCopyPerNestingLevel(t *testing.T) {
	const depth = 5000
	var value any = []any{"x"}
	for range depth {
		value = []any{value}
	}
	allocs := testing.AllocsPerRun(1, func() { leaves(value) })
	if allocs > 10 {
		t.Errorf("leaves of a %d-deep array made %v allocations, want a constant few", depth, allocs)
	}
}

func TestNotInNormalisesEachStringOnce(t *testing.T) {
	const n = 50
	blocked := make([]any, n)
	value := make([]any, n)
	for i := range n {
		blocked[i] = fmt.Sprintf("BLOCKED_%d", i)
		value[i] = fmt.Sprintf("Label_%d", i)
	}
	p := &Policy{}
	ops := map[string]any{"notIn": blocked}
	allocs := testing.AllocsPerRun(1, func() { p.checkLeaf("labels", value, ops) })
	if allocs > 20*2*n {
		t.Errorf("notIn of %d values against %d entries made %v allocations, want O(values + entries)", n, n, allocs)
	}
}

func TestReasonsNeverContainArgumentValues(t *testing.T) {
	p := compile(t, `
name: demo
version: 1.0.0
connector: {svc: svc-a, name: connector-a, provider: a, image: i}
capabilities:
  - name: a.call
    effect: write
    pins:
      in: {in: [ok]}
      notIn: {notIn: [SECRET_BLOCKED]}
      eq: {eq: ok}
      lte: {lte: 10}
      gte: {gte: 10}
      minLength: {minLength: 50}
      maxLength: {maxLength: 2}
      matches: {matches: '^ok$'}
      forbidden: {present: forbidden}
      nested:
        inner: {eq: ok}
  - name: a.required
    effect: write
    pins:
      required: {present: required}
`)
	for _, tc := range []struct {
		tool, args, secret string
		want               Violation
	}{
		{"a.call", `{"in": "SECRET_in"}`, "SECRET_in", Violation{"in", "in"}},
		{"a.call", `{"in": ["ok", "SECRET_in_list"]}`, "SECRET_in_list", Violation{"in", "in"}},
		{"a.call", `{"in": 987654321}`, "987654321", Violation{"in", "in"}},
		{"a.call", `{"notIn": "secret_blocked"}`, "secret_blocked", Violation{"notIn", "notIn"}},
		{"a.call", `{"notIn": [{"k": "SECRET_BLOCKED"}]}`, "secret_blocked", Violation{"notIn", "notIn"}},
		{"a.call", `{"eq": "SECRET_eq"}`, "SECRET_eq", Violation{"eq", "eq"}},
		{"a.call", `{"eq": [1.5, "SECRET_eq_list"]}`, "SECRET_eq_list", Violation{"eq", "eq"}},
		{"a.call", `{"lte": 987654321}`, "987654321", Violation{"lte", "lte"}},
		{"a.call", `{"lte": "SECRET_lte"}`, "SECRET_lte", Violation{"lte", "lte"}},
		{"a.call", `{"gte": -987654321}`, "987654321", Violation{"gte", "gte"}},
		{"a.call", `{"minLength": "SECRET_min"}`, "SECRET_min", Violation{"minLength", "minLength"}},
		{"a.call", `{"maxLength": "SECRET_max"}`, "SECRET_max", Violation{"maxLength", "maxLength"}},
		{"a.call", `{"matches": "SECRET_matches"}`, "SECRET_matches", Violation{"matches", "matches"}},
		{"a.call", `{"forbidden": "SECRET_forbidden"}`, "SECRET_forbidden", Violation{"forbidden", "present"}},
		{"a.call", `{"nested": "SECRET_nested"}`, "SECRET_nested", Violation{"nested", "object"}},
		{"a.call", `{"nested": {"inner": "SECRET_inner"}}`, "SECRET_inner", Violation{"nested.inner", "eq"}},
		{"a.required", `{}`, "", Violation{"required", "present"}},
		{"a.required", `{"required": null}`, "", Violation{"required", "present"}},
	} {
		d, err := p.Evaluate(tc.tool, json.RawMessage(tc.args))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed || len(d.Reasons) == 0 {
			t.Errorf("Evaluate(%s) = %+v, want denied with reasons", tc.args, d)
			continue
		}
		for _, reason := range d.Reasons {
			if tc.secret != "" && strings.Contains(strings.ToLower(reason), strings.ToLower(tc.secret)) {
				t.Errorf("Evaluate(%s) reason %q contains the argument value", tc.args, reason)
			}
		}
		if !slices.Equal(d.Violations, []Violation{tc.want}) {
			t.Errorf("Evaluate(%s) violations = %+v, want [%+v]", tc.args, d.Violations, tc.want)
		}
	}
}
