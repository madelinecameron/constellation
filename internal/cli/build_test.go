package cli

import (
	"path/filepath"
	"strings"
	"testing"
)

func TestRepoResolution(t *testing.T) {
	stamped := fakeRepo(t)
	fromEnv := fakeRepo(t)
	checkout, err := filepath.Abs("../..")
	if err != nil {
		t.Fatal(err)
	}
	tests := []struct {
		name    string
		env     string
		repoDir string
		want    string
		wantErr string
	}{
		{"environment wins", fromEnv, stamped, fromEnv, ""},
		{"invalid environment", t.TempDir(), stamped, "", "is not a Constellation checkout"},
		{"stamped", "", stamped, stamped, ""},
		{"stale stamp falls back to the working directory", "", t.TempDir(), checkout, ""},
		{"working directory", "", "", checkout, ""},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			old := RepoDir
			RepoDir = tt.repoDir
			t.Cleanup(func() { RepoDir = old })
			ta := newTestApp(t)
			ta.env[repoEnv] = tt.env
			got, err := ta.repo()
			if tt.wantErr != "" {
				if err == nil || !strings.Contains(err.Error(), tt.wantErr) {
					t.Fatalf("err = %v, want %q", err, tt.wantErr)
				}
				return
			}
			if err != nil {
				t.Fatal(err)
			}
			if got != tt.want {
				t.Fatalf("repo = %s, want %s", got, tt.want)
			}
		})
	}
}

func TestConnectorImage(t *testing.T) {
	for _, in := range []string{"github", "connector-github"} {
		if got := connectorImage(in); got != "constellation/connector-github:dev" {
			t.Errorf("connectorImage(%q) = %s", in, got)
		}
	}
}
