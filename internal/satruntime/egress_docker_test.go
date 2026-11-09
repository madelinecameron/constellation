package satruntime

import (
	"context"
	"fmt"
	"os/exec"
	"strings"
	"testing"
	"time"
)

// listenScript accepts and closes TCP connections on ports 443 and 80
// over IPv4 and IPv6.
const listenScript = `import socket, threading
def serve(port):
    s = socket.create_server(("", port), family=socket.AF_INET6, dualstack_ipv6=True)
    while True:
        s.accept()[0].close()
for port in (443, 80):
    threading.Thread(target=serve, args=(port,)).start()
`

// serveScript accepts and closes TCP connections on port argv[1] over
// IPv4 and IPv6.
const serveScript = `import socket, sys
s = socket.create_server(("", int(sys.argv[1])), family=socket.AF_INET6, dualstack_ipv6=True)
while True:
    s.accept()[0].close()
`

// dialScript exits 0 if it can open a TCP connection to argv[1]:argv[2].
const dialScript = `import socket, sys
socket.create_connection((sys.argv[1], int(sys.argv[2])), timeout=5).close()
`

// TestDockerEgress runs a sat whose manifest allows allowed.egress.test on
// a dual-stack Docker network that also serves blocked.egress.test, and
// checks that the connector resolves only the allowed host, through the
// runtime's DNS proxy whichever resolver it asks, reaches it over IPv4 and
// IPv6, only on port 443, and reaches neither the blocked host by address
// nor the runtime on loopback; that a peer cannot connect to it; and that
// the runtime itself is not restricted. It then starts late.egress.test
// and checks the connector can reach it as soon as it resolves.
func TestDockerEgress(t *testing.T) {
	ctx, cancel := context.WithTimeout(t.Context(), 4*time.Minute)
	defer cancel()
	image := dockerTestImage(ctx, t)
	network := dockerNetwork(ctx, t)
	allowed4, allowed6 := startListener(ctx, t, image, network, "allowed.egress.test")
	blocked4, blocked6 := startListener(ctx, t, image, network, "blocked.egress.test")

	lookups := []string{
		"allowed.egress.test@127.0.0.11:53/udp", "allowed.egress.test@127.0.0.11:53/tcp",
		"blocked.egress.test@127.0.0.11:53/udp", "blocked.egress.test@127.0.0.11:53/tcp",
		"blocked.egress.test@192.0.2.53:53/udp", "blocked.egress.test@[2001:db8::53]:53/tcp",
	}
	// The allowed host is dialed by name first, which allows its addresses.
	probes := []string{
		"allowed.egress.test:443", "[" + allowed6 + "]:443", allowed4 + ":443",
		"allowed.egress.test:80", blocked4 + ":443", "[" + blocked6 + "]:443", "127.0.0.1:8080", "[::1]:8080",
		"blocked.egress.test:443",
	}
	name := startPrivsepContainer(ctx, t, privsep{
		mode:   "0400",
		egress: []string{"allowed.egress.test", "late.egress.test"},
		args: []string{
			"--network", network, "-e", EnvEgressAllowPrivate + "=1",
			"-e", "FAKE_LOOKUP=" + strings.Join(lookups, ","), "-e", "FAKE_DIAL=" + strings.Join(probes, ","),
		},
	})
	waitContainerReady(ctx, t, name)

	logs, _ := dockerCmd(ctx, "logs", name)
	if !strings.Contains(logs, `"level":"WARN","msg":"egress hosts may resolve to private and unique local addresses"`) {
		t.Errorf("logs lack the private address warning:\n%s", logs)
	}
	results := map[string]string{}
	for line := range strings.Lines(logs) {
		for _, prefix := range []string{"dial ", "lookup "} {
			if rest, ok := strings.CutPrefix(strings.TrimSpace(line), prefix); ok {
				probe, result, _ := strings.Cut(rest, ": ")
				results[prefix+probe] = result
			}
		}
	}
	for i, l := range lookups {
		got := results["lookup "+l]
		if allowed := i < 2; allowed && got != fmt.Sprintf("[%s %s]", allowed4, allowed6) {
			t.Errorf("connector looking up %s: %q, want [%s %s]", l, got, allowed4, allowed6)
		} else if !allowed && !strings.HasSuffix(got, "no such host") {
			t.Errorf("connector looking up %s: %q, want no such host", l, got)
		}
	}
	// Every probed address has a listener, so a refusal is the rules'.
	for i, probe := range probes {
		got := results["dial "+probe]
		switch {
		case i < 3:
			if got != "ok" {
				t.Errorf("connector dialing %s: %q, want ok", probe, got)
			}
		case i < len(probes)-1:
			if !strings.HasSuffix(got, "connect: connection refused") {
				t.Errorf("connector dialing %s: %q, want connection refused", probe, got)
			}
		default:
			if !strings.HasSuffix(got, "no such host") {
				t.Errorf("connector dialing %s: %q, want no such host", probe, got)
			}
		}
	}

	// Any process of the connector's user is restricted, and only it: the
	// runtime's user and root reach the blocked host.
	for user, want := range map[string]bool{"10002": false, "10001": true, "0": true} {
		_, err := dockerCmd(ctx, "exec", "-u", user, name, "python", "-c", dialScript, "blocked.egress.test", "443")
		if (err == nil) != want {
			t.Errorf("uid %s dialing blocked.egress.test:443: %v, want reached %v", user, err, want)
		}
	}

	// A peer that reaches the container can connect to the runtime's user
	// but not to the connector's, which could otherwise use the
	// connection as a channel out.
	for user, port := range map[string]string{"10001": "9001", "10002": "9002"} {
		if out, err := dockerCmd(ctx, "exec", "-d", "-u", user, name, "python", "-c", serveScript, port); err != nil {
			t.Fatalf("listening as uid %s: %v\n%s", user, err, out)
		}
		deadline := time.Now().Add(30 * time.Second)
		for {
			_, err := dockerCmd(ctx, "exec", "-u", "10001", name, "python", "-c", dialScript, "127.0.0.1", port)
			if err == nil {
				break
			}
			if time.Now().After(deadline) {
				t.Fatalf("uid %s never listened on loopback port %s: %v", user, port, err)
			}
			time.Sleep(250 * time.Millisecond)
		}
	}
	for port, want := range map[string]bool{"9001": true, "9002": false} {
		_, err := dockerCmd(ctx, "run", "--rm", "--network", network, "--entrypoint", "python", image, "-c", dialScript, name, port)
		if (err == nil) != want {
			t.Errorf("peer dialing %s:%s: %v, want reached %v", name, port, err, want)
		}
	}

	ruleset, err := dockerCmd(ctx, "exec", name, "nft", "list", "table", "inet", egressTable)
	if err != nil {
		t.Fatalf("nft list: %v\n%s", err, ruleset)
	}
	t.Logf("ruleset:\n%s", ruleset)
	for _, want := range []string{
		"type nat hook output priority dstnat - 10; policy accept;",
		fmt.Sprintf("meta skuid %d udp dport 53 redirect to :", ConnectorUID),
		fmt.Sprintf("meta skuid %d tcp dport 53 redirect to :", ConnectorUID),
		"type filter hook output priority filter; policy accept;",
		fmt.Sprintf("meta skuid %d jump connector", ConnectorUID),
		"ct direction original ct state established,related accept",
		`ct direction reply oifname "lo" accept`,
		"ip daddr 127.0.0.1 udp dport ",
		"ip6 daddr ::1 tcp dport ",
		"ip daddr @allowed4 tcp dport 443 accept",
		"ip6 daddr @allowed6 tcp dport 443 accept",
		"elements = { " + allowed6 + " }",
		"reject with icmpx admin-prohibited",
	} {
		if !strings.Contains(ruleset, want) {
			t.Errorf("ruleset lacks %q", want)
		}
	}
	if strings.Contains(ruleset, "dport 53 accept") {
		t.Error("ruleset lets the connector reach a resolver directly")
	}

	startListener(ctx, t, image, network, "late.egress.test")
	if _, err := dockerCmd(ctx, "exec", "-u", "10002", name, "python", "-c", dialScript, "late.egress.test", "443"); err != nil {
		logs, _ := dockerCmd(ctx, "logs", name)
		t.Fatalf("connector's user did not reach late.egress.test: %v\n%s", err, logs)
	}
	if logs, _ := dockerCmd(ctx, "logs", name); strings.Contains(logs, "allowing egress addresses") {
		t.Errorf("runtime failed to allow addresses:\n%s", logs)
	}
}

// TestDockerEgressRefusesInternalAddresses checks that, without
// SAT_EGRESS_ALLOW_PRIVATE, an egress host resolving to a private address
// does not resolve for the connector, and the address is not allowed.
func TestDockerEgressRefusesInternalAddresses(t *testing.T) {
	ctx, cancel := context.WithTimeout(t.Context(), 3*time.Minute)
	defer cancel()
	image := dockerTestImage(ctx, t)
	network := dockerNetwork(ctx, t)
	internal4, _ := startListener(ctx, t, image, network, "internal.egress.test")
	probes := []string{"internal.egress.test:443", internal4 + ":443"}
	name := startPrivsepContainer(ctx, t, privsep{
		mode:   "0400",
		egress: []string{"internal.egress.test"},
		args:   []string{"--network", network, "-e", "FAKE_DIAL=" + strings.Join(probes, ",")},
	})
	waitContainerReady(ctx, t, name)
	logs, _ := dockerCmd(ctx, "logs", name)
	for _, want := range []string{
		"dial internal.egress.test:443: dial tcp: lookup internal.egress.test",
		"dial " + internal4 + ":443: dial tcp " + internal4 + ":443: connect: connection refused",
		`"msg":"egress host resolved to an address it may not use"`,
	} {
		if !strings.Contains(logs, want) {
			t.Errorf("logs lack %q:\n%s", want, logs)
		}
	}
	if strings.Contains(logs, "private and unique local addresses") {
		t.Errorf("private addresses allowed by default:\n%s", logs)
	}
}

// TestDockerConnectorHasNoCapabilities checks that the connector has no
// capabilities, not even in its bounding set, cannot gain privileges even
// in a container started without no-new-privileges, and cannot trace the
// runtime, which keeps only CAP_NET_ADMIN.
func TestDockerConnectorHasNoCapabilities(t *testing.T) {
	for _, newPrivileges := range []bool{false, true} {
		t.Run(fmt.Sprintf("newPrivileges=%v", newPrivileges), func(t *testing.T) {
			testConnectorHasNoCapabilities(t, newPrivileges)
		})
	}
}

func testConnectorHasNoCapabilities(t *testing.T, newPrivileges bool) {
	ctx, cancel := context.WithTimeout(t.Context(), 3*time.Minute)
	defer cancel()
	name := startPrivsepContainer(ctx, t, privsep{mode: "0400", args: []string{"-e", "FAKE_CAPS=1"}, newPrivileges: newPrivileges})
	waitContainerReady(ctx, t, name)

	none := "0000000000000000"
	netAdmin := "0000000000001000"
	logs, _ := dockerCmd(ctx, "logs", name)
	for _, want := range []string{
		"status CapInh:\t" + none, "status CapPrm:\t" + none, "status CapEff:\t" + none,
		"status CapBnd:\t" + none, "status CapAmb:\t" + none, "status NoNewPrivs:\t1",
		"ptrace parent: operation not permitted",
		"read parent environ: open /proc/1/environ: permission denied",
	} {
		if !strings.Contains(logs, want+"\n") {
			t.Errorf("connector logs lack %q:\n%s", want, logs)
		}
	}

	status, err := dockerCmd(ctx, "exec", name, "cat", "/proc/1/status")
	if err != nil {
		t.Fatalf("reading the runtime's status: %v\n%s", err, status)
	}
	for _, want := range []string{
		fmt.Sprintf("Uid:\t%d\t%d\t%d\t%d", ConnectorUID, RuntimeUID, RuntimeUID, RuntimeUID),
		"CapInh:\t" + none, "CapPrm:\t" + netAdmin, "CapEff:\t" + netAdmin,
		"CapBnd:\t" + none, "CapAmb:\t" + none,
	} {
		if !strings.Contains(status, want+"\n") {
			t.Errorf("runtime status lacks %q:\n%s", want, status)
		}
	}
}

// TestDockerEgressFailsClosed checks that a runtime that cannot restrict
// the connector does not start it, unless told to run without egress
// enforcement.
func TestDockerEgressFailsClosed(t *testing.T) {
	for _, tt := range []struct {
		name string
		caps []string
		want string
	}{
		{"no NET_ADMIN", []string{"SETUID", "SETGID", "SETPCAP"}, "enforcing egress needs CAP_NET_ADMIN"},
		{"no SETPCAP", []string{"SETUID", "SETGID", "NET_ADMIN"}, "needs CAP_SETPCAP"},
	} {
		t.Run(tt.name, func(t *testing.T) {
			ctx, cancel := context.WithTimeout(t.Context(), 3*time.Minute)
			defer cancel()
			name := startPrivsepContainer(ctx, t, privsep{mode: "0400", caps: tt.caps})
			if out, err := dockerCmd(ctx, "wait", name); err != nil || strings.TrimSpace(out) == "0" {
				logs, _ := dockerCmd(ctx, "logs", name)
				t.Fatalf("runtime exited with %s (%v), want a failure:\n%s", out, err, logs)
			}
			logs, _ := dockerCmd(ctx, "logs", name)
			if !strings.Contains(logs, tt.want) {
				t.Errorf("logs lack %q:\n%s", tt.want, logs)
			}
			if strings.Contains(logs, "identity uid=") {
				t.Errorf("connector started:\n%s", logs)
			}
		})
	}

	t.Run("unenforced", func(t *testing.T) {
		ctx, cancel := context.WithTimeout(t.Context(), 3*time.Minute)
		defer cancel()
		name := startPrivsepContainer(ctx, t, privsep{
			mode: "0400",
			caps: []string{"SETUID", "SETGID", "SETPCAP"},
			args: []string{"-e", EnvEgressUnenforced + "=1"},
		})
		waitContainerReady(ctx, t, name)
		logs, _ := dockerCmd(ctx, "logs", name)
		if !strings.Contains(logs, "egress is not enforced: the connector can reach any host") {
			t.Errorf("logs lack the warning:\n%s", logs)
		}
	})
}

// dockerNetwork creates a network for one test.
func dockerNetwork(ctx context.Context, t *testing.T) string {
	t.Helper()
	name := fmt.Sprintf("egress-%d", time.Now().UnixNano())
	if out, err := dockerCmd(ctx, "network", "create", "--ipv6", name); err != nil {
		t.Fatalf("docker network create: %v\n%s", err, out)
	}
	t.Cleanup(func() { _, _ = exec.Command("docker", "network", "rm", name).CombinedOutput() })
	return name
}

// startListener starts a container on network, reachable as alias, that
// accepts connections on ports 443 and 80, and returns its IPv4 and IPv6
// addresses.
func startListener(ctx context.Context, t *testing.T, image, network, alias string) (string, string) {
	t.Helper()
	name := fmt.Sprintf("listener-%d", time.Now().UnixNano())
	out, err := dockerCmd(ctx, "run", "-d", "--name", name, "--network", network, "--network-alias", alias,
		"--user", "0", "--entrypoint", "python", image, "-c", listenScript)
	if err != nil {
		t.Fatalf("starting %s: %v\n%s", alias, err, out)
	}
	t.Cleanup(func() { _, _ = exec.Command("docker", "rm", "--force", name).CombinedOutput() })
	deadline := time.Now().Add(30 * time.Second)
	for {
		_, err := dockerCmd(ctx, "exec", name, "python", "-c", dialScript, "127.0.0.1", "443")
		if err == nil {
			break
		}
		if time.Now().After(deadline) {
			t.Fatalf("%s never listened: %v", alias, err)
		}
		time.Sleep(250 * time.Millisecond)
	}
	out, err = dockerCmd(ctx, "inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}} {{.GlobalIPv6Address}}{{end}}", name)
	addrs := strings.Fields(out)
	if err != nil || len(addrs) != 2 {
		t.Fatalf("no IPv4 and IPv6 address for %s: %v\n%s", alias, err, out)
	}
	return addrs[0], addrs[1]
}
