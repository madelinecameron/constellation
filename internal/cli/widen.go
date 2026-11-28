package cli

import (
	"encoding/json"
	"fmt"
	"maps"
	"math/big"
	"slices"
	"strings"

	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/parampolicy"
	"github.com/madelinecameron/constellation/internal/policy"
)

// Class says which way a change moves what a sat may do.
type Class string

const (
	// Widens lets the sat do something it could not do before.
	Widens Class = "widens"
	// Narrows only takes abilities away.
	Narrows Class = "narrows"
	// Neutral changes nothing the sat may do, e.g. its description.
	Neutral Class = "neutral"
)

// Change is one difference between two manifests.
type Change struct {
	Class Class `json:"class"`
	// Path locates the change, e.g. "capabilities[github.get_repo].pins.repo.in".
	Path    string `json:"path"`
	Message string `json:"message"`
	Old     any    `json:"old,omitempty"`
	New     any    `json:"new,omitempty"`
}

// Diff lists the changes from old to new in manifest order. The rules:
//
//   - A capability added widens; removed narrows.
//   - An effect moving up read < write < destructive widens; down narrows.
//   - requireApproval turned off widens; turned on narrows.
//   - A pin operator added narrows and removed widens, applied to arguments
//     and nested arguments alike. Changed operators:
//     eq to another value widens; in gaining any value widens, only losing
//     values narrows; inFold likewise, ignoring ASCII case; eq or in
//     becoming inFold widens, even with the same values, since case
//     variants now match; inFold becoming in or eq narrows unless it gains
//     a value; notIn losing any value widens, only gaining narrows,
//     comparing values as the policy does, so case-only changes are neutral;
//     lte or maxLength raised widens, lowered narrows; gte or minLength
//     lowered widens, raised narrows; matches changed widens; present moving
//     towards optional or between required and forbidden widens, from
//     optional or from anyOf to required narrows. A missing present means
//     optional. A pin becoming present: anyOf at a level that already has
//     anyOf pins widens, since calls may then leave out the others.
//   - A credential added widens, removed narrows, kind changed widens; a
//     scope added widens, removed narrows.
//   - An egress host added widens, removed narrows.
//   - A limit raised or unset widens; lowered or newly set narrows. A CPU
//     limit of zero is unset.
//   - A changed connector (svc, name, provider) widens: it is new code
//     behind the same tools. A changed image is neutral: sat up runs the
//     image it builds from connector.name and ignores connector.image.
//   - A changed name widens: deployments mount credentials by sat name.
//   - version and description changes are neutral.
func Diff(old, new *manifest.Manifest) []Change {
	d := &differ{}
	d.metadata(old, new)
	d.connector(old.Connector, new.Connector)
	d.capabilities(old.Capabilities, new.Capabilities)
	d.credentials(old.Credentials, new.Credentials)
	d.egress(old.Egress, new.Egress)
	d.limits(old.Limits, new.Limits)
	return d.changes
}

// Widening reports whether any change widens.
func Widening(changes []Change) bool {
	return slices.ContainsFunc(changes, func(c Change) bool { return c.Class == Widens })
}

type differ struct{ changes []Change }

func (d *differ) add(class Class, path string, old, new any, format string, args ...any) {
	d.changes = append(d.changes, Change{Class: class, Path: path, Message: fmt.Sprintf(format, args...), Old: old, New: new})
}

func (d *differ) metadata(old, new *manifest.Manifest) {
	if old.Name != new.Name {
		d.add(Widens, "name", old.Name, new.Name, "name changed from %s to %s, which selects the credentials it is deployed with", old.Name, new.Name)
	}
	for _, f := range []struct{ field, old, new string }{
		{"version", old.Version, new.Version},
		{"description", old.Description, new.Description},
	} {
		if f.old != f.new {
			d.add(Neutral, f.field, f.old, f.new, "%s changed", f.field)
		}
	}
}

func (d *differ) connector(old, new manifest.Connector) {
	for _, f := range []struct{ field, old, new string }{
		{"svc", old.Svc, new.Svc},
		{"name", old.Name, new.Name},
		{"provider", old.Provider, new.Provider},
	} {
		if f.old != f.new {
			d.add(Widens, "connector."+f.field, f.old, f.new, "connector %s changed from %s to %s", f.field, f.old, f.new)
		}
	}
	if old.Image != new.Image {
		d.add(Neutral, "connector.image", old.Image, new.Image, "connector image changed from %s to %s, which sat up ignores: it runs the image built from connector.name", old.Image, new.Image)
	}
}

var effectRank = map[manifest.Effect]int{manifest.EffectRead: 0, manifest.EffectWrite: 1, manifest.EffectDestructive: 2}

func (d *differ) capabilities(old, new []manifest.Capability) {
	oldByName := map[string]manifest.Capability{}
	for _, c := range old {
		oldByName[c.Name] = c
	}
	newNames := map[string]bool{}
	for _, c := range new {
		newNames[c.Name] = true
		path := "capabilities[" + c.Name + "]"
		o, ok := oldByName[c.Name]
		if !ok {
			d.add(Widens, path, nil, c.Effect, "capability %s added (%s)", c.Name, c.Effect)
			continue
		}
		if o.Effect != c.Effect {
			class := Narrows
			if effectRank[c.Effect] > effectRank[o.Effect] {
				class = Widens
			}
			d.add(class, path+".effect", o.Effect, c.Effect, "effect changed from %s to %s", o.Effect, c.Effect)
		}
		if o.RequireApproval != c.RequireApproval {
			if c.RequireApproval {
				d.add(Narrows, path+".requireApproval", false, true, "approval now required")
			} else {
				d.add(Widens, path+".requireApproval", true, false, "approval no longer required")
			}
		}
		d.pins(path+".pins", o.Pins, c.Pins)
	}
	for _, c := range old {
		if !newNames[c.Name] {
			d.add(Narrows, "capabilities["+c.Name+"]", c.Effect, nil, "capability %s removed", c.Name)
		}
	}
}

// pins compares two pin trees keyed by argument name.
func (d *differ) pins(path string, old, new map[string]any) {
	anyOfBefore := hasAnyOf(old)
	for _, arg := range slices.Sorted(maps.Keys(union(old, new))) {
		argPath := path + "." + arg
		o, inOld := old[arg].(map[string]any)
		n, inNew := new[arg].(map[string]any)
		switch {
		case !inOld && anyOfBefore && parampolicy.IsLeaf(n) && presence(n) == "anyOf":
			d.add(Widens, argPath, nil, n, "pin on %s added as another present: anyOf alternative, so calls may leave out the others", arg)
		case !inOld:
			d.add(Narrows, argPath, nil, n, "pin on %s added", arg)
		case !inNew:
			d.add(Widens, argPath, o, nil, "pin on %s removed", arg)
		case parampolicy.IsLeaf(o) != parampolicy.IsLeaf(n):
			d.add(Widens, argPath, o, nil, "pin on %s replaced", arg)
			d.add(Narrows, argPath, nil, n, "pin on %s replaced", arg)
		case parampolicy.IsLeaf(o):
			d.leaf(argPath, o, n, anyOfBefore)
		default:
			d.pins(argPath, o, n)
		}
	}
}

// hasAnyOf reports whether any leaf directly in pins has present: anyOf.
func hasAnyOf(pins map[string]any) bool {
	for _, raw := range pins {
		if leaf, ok := raw.(map[string]any); ok && parampolicy.IsLeaf(leaf) && presence(leaf) == "anyOf" {
			return true
		}
	}
	return false
}

// leaf compares two pin leaves. anyOfBefore says whether old's level had
// present: anyOf pins.
func (d *differ) leaf(path string, old, new map[string]any, anyOfBefore bool) {
	ops := union(old, new)
	if d.membership(path, old, new) {
		delete(ops, "eq")
		delete(ops, "in")
		delete(ops, "inFold")
	}
	for _, op := range slices.Sorted(maps.Keys(ops)) {
		if op == "present" {
			d.present(path+".present", presence(old), presence(new), anyOfBefore)
			continue
		}
		opPath := path + "." + op
		o, inOld := old[op]
		n, inNew := new[op]
		switch {
		case !inOld:
			d.add(Narrows, opPath, nil, n, "%s %s added", op, show(n))
		case !inNew:
			d.add(Widens, opPath, o, nil, "%s %s removed", op, show(o))
		case op == "in":
			d.set(opPath, o, n, Widens, Narrows, sameValue)
		case op == "inFold":
			d.set(opPath, o, n, Widens, Narrows, foldEqual)
		case op == "notIn":
			d.set(opPath, o, n, Narrows, Widens, policy.NotInEqual)
		case op == "lte", op == "maxLength":
			d.bound(opPath, op, o, n, Widens)
		case op == "gte", op == "minLength":
			d.bound(opPath, op, o, n, Narrows)
		default:
			if !sameValue(o, n) {
				d.add(Widens, opPath, o, n, "%s changed from %s to %s", op, show(o), show(n))
			}
		}
	}
}

// membership compares a leaf whose one eq, in or inFold became another of
// them, where one is inFold. Values are matched ignoring ASCII case.
// Gaining a value or starting to ignore case widens, since case variants of
// the old values now match, whatever values are lost. Otherwise, no longer
// ignoring case narrows. It reports whether it compared the leaf.
func (d *differ) membership(path string, old, new map[string]any) bool {
	oldOp, oldValues, okOld := membershipOperand(old)
	newOp, newValues, okNew := membershipOperand(new)
	if !okOld || !okNew || oldOp == newOp || (oldOp != "inFold" && newOp != "inFold") {
		return false
	}
	class := Narrows
	if newOp == "inFold" || len(difference(newValues, oldValues, foldEqual)) > 0 {
		class = Widens
	}
	d.add(class, path+"."+newOp, old[oldOp], new[newOp], "%s %s became %s %s", oldOp, show(old[oldOp]), newOp, show(new[newOp]))
	return true
}

// membershipOperand is the one eq, in or inFold of leaf and its values.
func membershipOperand(leaf map[string]any) (string, []any, bool) {
	op, values, n := "", []any(nil), 0
	for _, o := range []string{"eq", "in", "inFold"} {
		v, ok := leaf[o]
		if !ok {
			continue
		}
		n++
		op = o
		if o == "eq" {
			values = []any{v}
		} else {
			values, _ = v.([]any)
		}
	}
	return op, values, n == 1
}

// foldEqual compares strings ignoring ASCII case, as inFold does, and
// other values with sameValue.
func foldEqual(a, b any) bool {
	sa, okA := a.(string)
	sb, okB := b.(string)
	if okA && okB {
		return policy.FoldEqual(sa, sb)
	}
	return sameValue(a, b)
}

// set compares in or notIn operands, matching values with equal. Gaining
// values is classed gained and losing values lost; a change that both gains
// and loses is the wider of the two.
func (d *differ) set(path string, old, new any, gained, lost Class, equal func(a, b any) bool) {
	oldList, _ := old.([]any)
	newList, _ := new.([]any)
	added := difference(newList, oldList, equal)
	removed := difference(oldList, newList, equal)
	if len(added) == 0 && len(removed) == 0 {
		return
	}
	class := gained
	if len(added) == 0 {
		class = lost
	} else if len(removed) > 0 && lost == Widens {
		class = Widens
	}
	var parts []string
	if len(added) > 0 {
		parts = append(parts, "added "+show(added))
	}
	if len(removed) > 0 {
		parts = append(parts, "removed "+show(removed))
	}
	d.add(class, path, old, new, "%s", strings.Join(parts, ", "))
}

// bound compares numeric bounds. raised is the class of a higher value.
func (d *differ) bound(path, op string, old, new any, raised Class) {
	o, okOld := parampolicy.Number(old)
	n, okNew := parampolicy.Number(new)
	if !okOld || !okNew {
		if !sameValue(old, new) {
			d.add(Widens, path, old, new, "%s changed from %s to %s", op, show(old), show(new))
		}
		return
	}
	switch n.Cmp(o) {
	case 1:
		d.add(raised, path, old, new, "%s raised from %s to %s", op, show(old), show(new))
	case -1:
		d.add(opposite(raised), path, old, new, "%s lowered from %s to %s", op, show(old), show(new))
	}
}

// present compares presence values. anyOfBefore says whether the level
// had present: anyOf pins, which a new anyOf member gives an alternative.
func (d *differ) present(path, old, new string, anyOfBefore bool) {
	if old == new {
		return
	}
	class := Widens
	if (old == "optional" && !(new == "anyOf" && anyOfBefore)) || (old == "anyOf" && new == "required") {
		class = Narrows
	}
	d.add(class, path, old, new, "present changed from %s to %s", old, new)
}

func presence(leaf map[string]any) string {
	if s, ok := leaf["present"].(string); ok {
		return s
	}
	return "optional"
}

func (d *differ) credentials(old, new []manifest.Credential) {
	oldByProvider := map[string]manifest.Credential{}
	for _, c := range old {
		oldByProvider[c.Provider] = c
	}
	newProviders := map[string]bool{}
	for _, c := range new {
		newProviders[c.Provider] = true
		path := "credentials[" + c.Provider + "]"
		o, ok := oldByProvider[c.Provider]
		if !ok {
			d.add(Widens, path, nil, c.Kind, "%s credential for %s added", c.Kind, c.Provider)
			for _, s := range c.Scopes {
				d.add(Widens, path+".scopes", nil, s, "scope %s added", s)
			}
			continue
		}
		if o.Kind != c.Kind {
			d.add(Widens, path+".kind", o.Kind, c.Kind, "kind changed from %s to %s", o.Kind, c.Kind)
		}
		for _, s := range c.Scopes {
			if !slices.Contains(o.Scopes, s) {
				d.add(Widens, path+".scopes", nil, s, "scope %s added", s)
			}
		}
		for _, s := range o.Scopes {
			if !slices.Contains(c.Scopes, s) {
				d.add(Narrows, path+".scopes", s, nil, "scope %s removed", s)
			}
		}
	}
	for _, c := range old {
		if !newProviders[c.Provider] {
			d.add(Narrows, "credentials["+c.Provider+"]", c.Kind, nil, "%s credential for %s removed", c.Kind, c.Provider)
		}
	}
}

func (d *differ) egress(old, new []string) {
	for _, h := range new {
		if !slices.Contains(old, h) {
			d.add(Widens, "egress", nil, h, "egress host %s added", h)
		}
	}
	for _, h := range old {
		if !slices.Contains(new, h) {
			d.add(Narrows, "egress", h, nil, "egress host %s removed", h)
		}
	}
}

func (d *differ) limits(old, new manifest.Limits) {
	d.limit("limits.ratePerMinute", "ratePerMinute", intQuantity(old.RatePerMinute), intQuantity(new.RatePerMinute))
	d.limit("limits.memory", "memory", memoryQuantity(old.Memory), memoryQuantity(new.Memory))
	d.limit("limits.cpu", "cpu", cpuQuantity(old.CPU), cpuQuantity(new.CPU))
}

// quantity is a parsed limit. A nil value means unset, which is unlimited.
type quantity struct {
	text  string
	value *big.Rat
}

func (d *differ) limit(path, name string, old, new quantity) {
	switch {
	case old.text == new.text:
	case old.value == nil && new.value == nil:
		d.add(Neutral, path, old.text, new.text, "%s limit rewritten from %s to %s", name, old.text, new.text)
	case new.value == nil:
		d.add(Widens, path, old.text, nil, "%s limit %s removed", name, old.text)
	case old.value == nil:
		d.add(Narrows, path, nil, new.text, "%s limit %s set", name, new.text)
	case new.value.Cmp(old.value) > 0:
		d.add(Widens, path, old.text, new.text, "%s limit raised from %s to %s", name, old.text, new.text)
	case new.value.Cmp(old.value) < 0:
		d.add(Narrows, path, old.text, new.text, "%s limit lowered from %s to %s", name, old.text, new.text)
	default:
		d.add(Neutral, path, old.text, new.text, "%s limit rewritten from %s to %s", name, old.text, new.text)
	}
}

func intQuantity(n int) quantity {
	if n == 0 {
		return quantity{}
	}
	return quantity{text: fmt.Sprint(n), value: big.NewRat(int64(n), 1)}
}

var memoryUnits = map[string]int64{"Ki": 1 << 10, "Mi": 1 << 20, "Gi": 1 << 30}

func memoryQuantity(s string) quantity {
	if len(s) < 3 {
		return quantity{text: s}
	}
	n, ok := new(big.Rat).SetString(s[:len(s)-2])
	unit, known := memoryUnits[s[len(s)-2:]]
	if !ok || !known {
		return quantity{text: s}
	}
	return quantity{text: s, value: n.Mul(n, big.NewRat(unit, 1))}
}

// cpuQuantity parses a CPU limit. Zero CPUs is unlimited to Docker, so it
// parses as unset.
func cpuQuantity(s string) quantity {
	if s == "" {
		return quantity{}
	}
	n, ok := new(big.Rat).SetString(strings.TrimSuffix(s, "m"))
	if !ok || n.Sign() == 0 {
		return quantity{text: s}
	}
	if strings.HasSuffix(s, "m") {
		n.Quo(n, big.NewRat(1000, 1))
	}
	return quantity{text: s, value: n}
}

func opposite(c Class) Class {
	if c == Widens {
		return Narrows
	}
	return Widens
}

func union[V any](a, b map[string]V) map[string]bool {
	keys := map[string]bool{}
	for k := range a {
		keys[k] = true
	}
	for k := range b {
		keys[k] = true
	}
	return keys
}

// difference returns the values of a that are not in b.
func difference(a, b []any, equal func(a, b any) bool) []any {
	var out []any
	for _, v := range a {
		if !slices.ContainsFunc(b, func(w any) bool { return equal(v, w) }) {
			out = append(out, v)
		}
	}
	return out
}

// sameValue compares pin operands, treating numbers by value so 1 and 1.0
// are equal.
func sameValue(a, b any) bool {
	na, aNum := a.(json.Number)
	nb, bNum := b.(json.Number)
	if aNum && bNum {
		x, okA := parampolicy.Number(na)
		y, okB := parampolicy.Number(nb)
		if okA && okB {
			return x.Cmp(y) == 0
		}
	}
	ja, errA := json.Marshal(a)
	jb, errB := json.Marshal(b)
	return errA == nil && errB == nil && string(ja) == string(jb)
}

func show(v any) string {
	b, err := json.Marshal(v)
	if err != nil {
		return fmt.Sprint(v)
	}
	return string(b)
}

func writeChanges(a *App, changes []Change) {
	if len(changes) == 0 {
		a.println("no changes")
		return
	}
	counts := map[Class]int{}
	for _, c := range changes {
		counts[c.Class]++
		a.printf("%-8s %s: %s\n", strings.ToUpper(string(c.Class)), c.Path, c.Message)
	}
	a.printf("\n%d widening, %d narrowing, %d neutral\n", counts[Widens], counts[Narrows], counts[Neutral])
}
