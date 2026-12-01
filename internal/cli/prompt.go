package cli

import (
	"errors"
	"os"

	"github.com/charmbracelet/huh"
	"golang.org/x/term"
)

// choice is one option in a select or multi-select prompt.
type choice struct {
	Label    string
	Value    string
	Selected bool
}

// Prompter asks the interactive questions sat init needs. Tests replace it.
type Prompter interface {
	Select(title, description string, options []choice, def string) (string, error)
	MultiSelect(title, description string, options []choice, validate func([]string) error) ([]string, error)
	Input(title, description, def string, validate func(string) error) (string, error)
	Confirm(title, description string, def bool) (bool, error)
}

var errNotTerminal = errors.New("sat init and sat edit ask questions and need an interactive terminal")

// huhPrompter asks in the terminal with charmbracelet/huh.
type huhPrompter struct{}

func (huhPrompter) ready() error {
	if !term.IsTerminal(int(os.Stdin.Fd())) || !term.IsTerminal(int(os.Stderr.Fd())) {
		return errNotTerminal
	}
	return nil
}

func (p huhPrompter) run(field huh.Field) error {
	if err := p.ready(); err != nil {
		return err
	}
	err := huh.NewForm(huh.NewGroup(field)).WithOutput(os.Stderr).Run()
	if errors.Is(err, huh.ErrUserAborted) {
		return errors.New("cancelled")
	}
	return err
}

func (p huhPrompter) Select(title, description string, options []choice, def string) (string, error) {
	value := def
	opts := make([]huh.Option[string], len(options))
	for i, o := range options {
		opts[i] = huh.NewOption(o.Label, o.Value)
	}
	field := huh.NewSelect[string]().Title(title).Description(description).Options(opts...).Value(&value)
	if len(options) > 10 {
		field.Height(12)
	}
	if len(options) > 20 {
		field.Filtering(true)
	}
	return value, p.run(field)
}

func (p huhPrompter) MultiSelect(title, description string, options []choice, validate func([]string) error) ([]string, error) {
	var values []string
	opts := make([]huh.Option[string], len(options))
	for i, o := range options {
		opts[i] = huh.NewOption(o.Label, o.Value).Selected(o.Selected)
	}
	field := huh.NewMultiSelect[string]().Title(title).Description(description).Options(opts...).Value(&values).Filterable(true)
	if len(options) > 12 {
		field.Height(16)
	}
	if validate != nil {
		field.Validate(validate)
	}
	return values, p.run(field)
}

func (p huhPrompter) Input(title, description, def string, validate func(string) error) (string, error) {
	value := def
	field := huh.NewInput().Title(title).Description(description).Value(&value)
	if validate != nil {
		field.Validate(validate)
	}
	return value, p.run(field)
}

func (p huhPrompter) Confirm(title, description string, def bool) (bool, error) {
	value := def
	return value, p.run(huh.NewConfirm().Title(title).Description(description).Value(&value))
}
