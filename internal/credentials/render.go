package credentials

import (
	"fmt"
	"regexp"

	"go.yaml.in/yaml/v3"
)

// Target is where `sat auth --to` puts the credentials.
type Target string

const (
	TargetFile       Target = "file"
	TargetDocker     Target = "docker"
	TargetKubernetes Target = "kubernetes"
)

// ParseTarget accepts file, docker, kubernetes or k8s.
func ParseTarget(s string) (Target, error) {
	switch s {
	case "file":
		return TargetFile, nil
	case "docker":
		return TargetDocker, nil
	case "kubernetes", "k8s":
		return TargetKubernetes, nil
	}
	return "", fmt.Errorf("unknown target %q: want file, docker or kubernetes", s)
}

var dnsName = regexp.MustCompile(`^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$`)

// DockerSecretCommand is the command that reads the output of Marshal from
// stdin into a Swarm secret the runtime finds at DefaultPath.
func DockerSecretCommand() string {
	return "docker secret create " + SecretName + " -"
}

type composeFile struct {
	Services map[string]composeService `yaml:"services"`
	Secrets  map[string]composeSecret  `yaml:"secrets"`
}

type composeService struct {
	Secrets []composeSecretMount `yaml:"secrets"`
}

type composeSecretMount struct {
	Source string `yaml:"source"`
	Target string `yaml:"target"`
}

type composeSecret struct {
	File string `yaml:"file"`
}

// ComposeSecrets is a Compose snippet that mounts file into service at
// DefaultPath.
func ComposeSecrets(service, file string) (string, error) {
	if service == "" || file == "" {
		return "", fmt.Errorf("compose secrets need a service and a file")
	}
	out, err := yaml.Marshal(composeFile{
		Services: map[string]composeService{
			service: {Secrets: []composeSecretMount{{Source: SecretName, Target: SecretName}}},
		},
		Secrets: map[string]composeSecret{SecretName: {File: file}},
	})
	return string(out), err
}

type kubernetesSecret struct {
	APIVersion string            `yaml:"apiVersion"`
	Kind       string            `yaml:"kind"`
	Metadata   kubernetesMeta    `yaml:"metadata"`
	Type       string            `yaml:"type"`
	StringData map[string]string `yaml:"stringData"`
}

type kubernetesMeta struct {
	Name      string            `yaml:"name"`
	Namespace string            `yaml:"namespace,omitempty"`
	Labels    map[string]string `yaml:"labels,omitempty"`
}

// KubernetesSecret renders f as a Secret manifest. Mount it as a volume at
// /run/secrets so the key lands at DefaultPath.
func (f *File) KubernetesSecret(name, namespace string) ([]byte, error) {
	if !dnsName.MatchString(name) {
		return nil, fmt.Errorf("secret name %q is not a valid Kubernetes name", name)
	}
	if namespace != "" && !dnsName.MatchString(namespace) {
		return nil, fmt.Errorf("namespace %q is not a valid Kubernetes name", namespace)
	}
	data, err := f.Marshal()
	if err != nil {
		return nil, err
	}
	return yaml.Marshal(kubernetesSecret{
		APIVersion: "v1",
		Kind:       "Secret",
		Metadata: kubernetesMeta{
			Name:      name,
			Namespace: namespace,
			Labels:    map[string]string{"app.kubernetes.io/managed-by": "sat"},
		},
		Type:       "Opaque",
		StringData: map[string]string{SecretName: string(data)},
	})
}
