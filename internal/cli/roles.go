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
// the sat is limited to, none for no limit.
type roleLimit struct {
	role   *connectorv1.ScopeRole
	values []string
}

func (l roleLimit) limited() bool { return len(l.values) > 0 }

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
// to every value the sat already pins it to.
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
		def := strings.Join(w.oldRoleValues(role.GetName()), ", ")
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

// oldRoleValues are the values the sat being edited pins arguments with
// role to, in any tool, in the order first seen.
func (w *wizard) oldRoleValues(role string) []string {
	if w.old == nil {
		return nil
	}
	var values []string
	for _, c := range w.old.Capabilities {
		d, ok := w.decls[c.Name]
		if !ok {
			continue
		}
		args := roleArguments(d)
		for _, arg := range slices.Sorted(maps.Keys(args)) {
			p, ok := parseScopePin(c.Pins[arg])
			if args[arg] != role || !ok {
				continue
			}
			for _, v := range p.values {
				if !slices.Contains(values, v) {
					values = append(values, v)
				}
			}
		}
	}
	return values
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
// with the presence rolePresence gives. It replaces whatever pinned those
// arguments before. A role answered with no values removes its pins.
func (w *wizard) rolePins(caps []manifest.Capability, limits []roleLimit) {
	for _, l := range limits {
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
			var leaf map[string]any
			switch {
			case l.role.GetCaseInsensitive():
				leaf = map[string]any{"inFold": toAny(l.values)}
			case len(l.values) == 1 && !useIn:
				leaf = map[string]any{"eq": l.values[0]}
			default:
				leaf = map[string]any{"in": toAny(l.values)}
			}
			if present != "" {
				leaf["present"] = present
			}
			return leaf
		}
		for i := range caps {
			d := w.decls[caps[i].Name]
			for arg, r := range roleArguments(d) {
				if r != name {
					continue
				}
				pins := caps[i].Pins
				if len(l.values) == 0 {
					delete(pins, arg)
				} else {
					pins = setPin(pins, arg, leaf(rolePresence(d, arg)))
				}
				if len(pins) == 0 {
					pins = nil
				}
				caps[i].Pins = pins
			}
		}
	}
}

// rolePresence is the present value of the pin on arg, an argument of d
// with a scope role. A required argument is required. Two or more optional
// arguments with the same role and none required with it are alternatives,
// such as the org or username to list repositories of, so one of them is
// required: anyOf. anyOf joins every such argument at its level into one
// group, so when d has alternatives for more than one role each of them is
// required instead. Any other optional argument has no presence: it may be
// left out, and must match when given.
func rolePresence(d *connectorv1.CapabilityDeclaration, arg string) string {
	if slices.Contains(schemaRequired(d), arg) {
		return "required"
	}
	groups := alternativeRoles(d)
	switch {
	case !groups[roleArguments(d)[arg]]:
		return ""
	case len(groups) > 1:
		return "required"
	}
	return "anyOf"
}

// alternativeRoles are the roles d takes two or more arguments with, none
// of them required.
func alternativeRoles(d *connectorv1.CapabilityDeclaration) map[string]bool {
	required := schemaRequired(d)
	count := map[string]int{}
	hasRequired := map[string]bool{}
	for arg, role := range roleArguments(d) {
		count[role]++
		if slices.Contains(required, arg) {
			hasRequired[role] = true
		}
	}
	groups := map[string]bool{}
	for role, n := range count {
		if n > 1 && !hasRequired[role] {
			groups[role] = true
		}
	}
	return groups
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
