package cli

import (
	"cmp"
	"fmt"
	"maps"
	"slices"
	"strings"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// roleLimit is the answer to the question about one scope role: the values
// the sat is limited to, none for no limit. keep means the sat's pins for
// the role differ between tools, so the question was not asked and they
// stay as they are.
type roleLimit struct {
	role   *connectorv1.ScopeRole
	values []string
	keep   bool
}

func (l roleLimit) limited() bool { return !l.keep && len(l.values) > 0 }

func roleLabel(r *connectorv1.ScopeRole) string {
	return cmp.Or(r.GetLabel(), r.GetName())
}

// roleArguments maps each top-level argument of d that names a scope with
// x-scope to its role.
func roleArguments(d *connectorv1.CapabilityDeclaration) map[string]string {
	args := map[string]string{}
	for arg, p := range schemaProperties(d) {
		if p.Scope != "" {
			args[arg] = p.Scope
		}
	}
	return args
}

func takesRole(d *connectorv1.CapabilityDeclaration, role string) bool {
	return slices.Contains(slices.Collect(maps.Values(roleArguments(d))), role)
}

// askRoles asks once for each scope role that any tool takes, defaulting
// to what the sat already pins it to.
func (w *wizard) askRoles() ([]roleLimit, error) {
	var limits []roleLimit
	for _, role := range w.roles {
		n := 0
		for _, d := range w.decls {
			if takesRole(d, role.GetName()) {
				n++
			}
		}
		if n == 0 {
			continue
		}
		def, ok := w.oldRoleValue(role.GetName())
		if !ok {
			limits = append(limits, roleLimit{role: role, keep: true})
			continue
		}
		desc := fmt.Sprintf("One value, or several separated by commas, for the %d tools that take one. Leave empty for no limit. "+
			"Read only and Read and write then leave out tools that cannot be limited to it.", n)
		if role.GetCaseInsensitive() {
			desc += " Case does not matter."
		}
		if about := role.GetDescription(); about != "" {
			desc = about + "\n" + desc
		}
		answer, err := w.p.Input("Limit "+roleLabel(role), desc, def, nil)
		if err != nil {
			return nil, err
		}
		limits = append(limits, roleLimit{role: role, values: splitList(answer)})
	}
	return limits, nil
}

// oldRoleValue is the value the sat being edited pins role's arguments to,
// as the role question shows it. It is not ok when the pins differ between
// tools or use other operators.
func (w *wizard) oldRoleValue(role string) (string, bool) {
	if w.old == nil {
		return "", true
	}
	value, seen := "", false
	for _, c := range w.old.Capabilities {
		d, ok := w.decls[c.Name]
		if !ok {
			continue
		}
		for arg, r := range roleArguments(d) {
			raw, pinned := c.Pins[arg]
			if r != role || !pinned {
				continue
			}
			v, ok := renderRoleScope(raw)
			if !ok || (seen && v != value) {
				return "", false
			}
			value, seen = v, true
		}
	}
	return value, true
}

// unlimitedRoles are the limited roles d cannot be limited to: d takes no
// argument with the role and is not marked unscoped.
func unlimitedRoles(d *connectorv1.CapabilityDeclaration, limits []roleLimit) []*connectorv1.ScopeRole {
	if d.GetUnscoped() {
		return nil
	}
	var out []*connectorv1.ScopeRole
	for _, l := range limits {
		if l.limited() && !takesRole(d, l.role.GetName()) {
			out = append(out, l.role)
		}
	}
	return out
}

func limitedLabels(limits []roleLimit) string {
	var labels []string
	for _, l := range limits {
		if l.limited() {
			labels = append(labels, roleLabel(l.role))
		}
	}
	return strings.Join(labels, " and ")
}

// reportLeftOut says which tools an access level left out because they
// cannot be limited to the roles asked for.
func (w *wizard) reportLeftOut(limits []roleLimit, names []string) {
	if len(names) == 0 {
		return
	}
	w.logf("\nLeft out %d %s that cannot be limited to %s. Add them with Pick tools:\n%s\n",
		len(names), plural(len(names), "tool"), limitedLabels(limits), wrapNames(names, 78))
}

// reportUnlimited warns which picked tools cannot be limited to the roles
// asked for, so they reach beyond them.
func (w *wizard) reportUnlimited(limits []roleLimit, picked []string) {
	var names []string
	for _, name := range picked {
		if len(unlimitedRoles(w.decls[name], limits)) > 0 {
			names = append(names, name)
		}
	}
	if len(names) == 0 {
		return
	}
	w.logf("\nWarning: %d picked %s cannot be limited to %s and can act outside it:\n%s\n",
		len(names), plural(len(names), "tool"), limitedLabels(limits), wrapNames(names, 78))
}

// rolePins pins every argument with a limited role, in every capability
// that takes one, to the role's values: with inFold when the role ignores
// case, else with eq for one value unless an in is already there, else in;
// always with the presence rolePresence gives. A role answered with no
// values removes its pins.
func (w *wizard) rolePins(caps []manifest.Capability, limits []roleLimit) {
	for _, l := range limits {
		if l.keep {
			continue
		}
		name := l.role.GetName()
		useIn := false
		for _, c := range caps {
			for arg, r := range roleArguments(w.decls[c.Name]) {
				if p, ok := parseScopePin(c.Pins[arg]); ok && r == name && p.op == "in" {
					useIn = true
				}
			}
		}
		leaf := func(present string) map[string]any {
			switch {
			case l.role.GetCaseInsensitive():
				return map[string]any{"inFold": toAny(l.values), "present": present}
			case len(l.values) == 1 && !useIn:
				return map[string]any{"eq": l.values[0], "present": present}
			}
			return map[string]any{"in": toAny(l.values), "present": present}
		}
		for i := range caps {
			present := rolePresence(w.decls[caps[i].Name], name)
			for arg, r := range roleArguments(w.decls[caps[i].Name]) {
				if r != name {
					continue
				}
				pins := caps[i].Pins
				if len(l.values) == 0 {
					delete(pins, arg)
				} else {
					pins = setPin(pins, arg, leaf(present))
				}
				if len(pins) == 0 {
					pins = nil
				}
				caps[i].Pins = pins
			}
		}
	}
}

// rolePresence is the present value of d's pins on arguments with role:
// anyOf when d takes several and requires none of them, since they are
// then alternatives, such as the org or username to list repositories of;
// otherwise required.
func rolePresence(d *connectorv1.CapabilityDeclaration, role string) string {
	required := schemaRequired(d)
	n := 0
	for arg, r := range roleArguments(d) {
		if r != role {
			continue
		}
		if slices.Contains(required, arg) {
			return "required"
		}
		n++
	}
	if n > 1 {
		return "anyOf"
	}
	return "required"
}

func plural(n int, word string) string {
	if n == 1 {
		return word
	}
	return word + "s"
}

// wrapNames lists names separated by commas in lines of at most width
// characters, each indented by two spaces.
func wrapNames(names []string, width int) string {
	var lines []string
	line := " "
	for i, name := range names {
		item := " " + name
		if i < len(names)-1 {
			item += ","
		}
		if len(line) > 1 && len(line)+len(item) > width {
			lines = append(lines, line)
			line = " "
		}
		line += item
	}
	return strings.Join(append(lines, line), "\n")
}
