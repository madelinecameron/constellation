# Egress

A sat's connector can open connections only to the hosts in its `sat.yaml`
`egress` list, on TCP port 443. The sat runtime enforces this inside the sat
container with nftables rules that match the connector's user, UID 10002.

```yaml
egress:
  - gmail.googleapis.com
  - oauth2.googleapis.com
```

Each entry is an exact lowercase hostname. Wildcards such as
`*.googleapis.com`, schemes, ports and paths are rejected: a wildcard cannot
be resolved to addresses, so it could not be enforced. Adding a host is a
widening change for `sat diff`.

## What the runtime installs

Started as root, before it starts the connector, the runtime resolves every
egress host and installs table `inet sat_egress`. For a sat allowing one host
on a Docker network it looks like this:

```
table inet sat_egress {
	set allowed4 {
		type ipv4_addr
		elements = { 172.20.0.2 }
	}
	set allowed6 {
		type ipv6_addr
		elements = { fd1e:7269:f38::2 }
	}
	chain output {
		type filter hook output priority mangle; policy accept;
		meta skuid 10002 jump connector
	}
	chain connector {
		ct direction original ct state established,related accept
		ct direction reply oifname "lo" accept
		ip daddr 127.0.0.11 udp dport 53 accept
		ip daddr 127.0.0.11 tcp dport 53 accept
		ip daddr @allowed4 tcp dport 443 accept
		ip6 daddr @allowed6 tcp dport 443 accept
		meta l4proto tcp reject with tcp reset
		reject with icmpx admin-prohibited
	}
}
```

- Only packets from sockets owned by UID 10002 are checked. Any process the
  connector starts runs as the same user and is checked too. The runtime
  (UID 10001) is not restricted.
- Packets on connections the connector opened pass once the first one
  did. Replies on connections opened to the connector pass only on
  loopback, where the runtime opens them to its gRPC port. A peer that can
  reach the container's address, such as another container on its network
  or a host routing to a public IPv6 address, cannot open a connection to
  the connector and use it as a channel out.
- The connector cannot open connections on loopback, so it cannot reach the
  runtime's MCP listener or anything else listening in the container.
- DNS is allowed to the nameservers in `/etc/resolv.conf`, or to
  `127.0.0.1` and `::1` if it names none. The chain runs at the mangle
  priority, before NAT, so it sees a query to Docker's embedded resolver at
  `127.0.0.11:53` before Docker's own rules redirect it to the resolver's
  real port.
- Everything else is rejected, so the connector fails fast instead of
  timing out.

Inspect the rules in a running sat with:

```sh
docker exec <container> nft list table inet sat_egress
```

## Addresses that change

Hosts behind CDNs change addresses, and a resolver may answer with any
address of a pool. The runtime resolves every egress host again every 30
seconds and keeps each address it has seen in the allowed sets for an hour
after it last saw it. A host that does not resolve at startup is logged and
added when it does.

Loopback, link-local, multicast and unspecified addresses are never allowed,
whatever a host's DNS answers, so a host whose records point at
`127.0.0.1` or at a cloud metadata service on `169.254.169.254` does not
open those to the connector. Private addresses are allowed, for hosts such
as a self-hosted GitLab on an internal network.

To do this the runtime keeps `CAP_NET_ADMIN` after it drops root, and no other
capability. It is in the runtime's permitted and effective sets only, never
inheritable or ambient. The connector starts with no capabilities, an
empty bounding set and `no_new_privs`, so no program it runs can gain a
capability or, through a setuid bit, another user whose traffic the rules
would not check, even in a container started without `no-new-privileges`.
The connector cannot borrow the
runtime's capability: the runtime's effective and saved UIDs are 10001, it is
not dumpable after changing them, and its permitted set is not a subset of
the connector's, each of which on its own denies `ptrace` and access to the
runtime's `/proc` files.

## Running it

The runtime needs these capabilities, which `sat compose` and
[`deploy/compose`](../deploy/compose) grant:

| Capability | Used for |
| --- | --- |
| `SETUID`, `SETGID` | starting the connector as UID 10002 and dropping to UID 10001 |
| `NET_ADMIN` | installing the rules and updating the allowed addresses |
| `SETPCAP` | emptying the bounding set the connector inherits |

The host kernel needs nf_tables with its conntrack and reject expressions,
which distributions build as modules that the kernel loads when the runtime
first uses them. The runtime installs the rules over netlink and needs no
`nft` binary; the image carries one only to inspect them.

The runtime refuses to start if it cannot install the rules, or if it was not
started as root and so cannot tell the connector's traffic apart. Set
`SAT_EGRESS_UNENFORCED=1` to start anyway, for development only: the runtime
logs a warning and the connector can reach any host.

## What it does not stop

- **DNS exfiltration.** The connector can send any query to the resolver,
  and the resolver forwards it. Data encoded in the names it looks up
  reaches whoever runs the authoritative servers for those names.
- **Other names on the same addresses.** Rules match addresses, not names.
  An allowed address that a CDN shares with other sites lets the connector
  reach those sites too, by sending their name in TLS SNI and the HTTP Host
  header.
- **The allowed hosts themselves.** The connector holds the sat's access
  token and can send anything to an allowed API, such as creating a gist on
  `api.github.com`. Policy limits which tools agents can call, not what the
  connector does with its network access.
- **Addresses the runtime has not seen yet.** If the connector's resolver
  answers with an address the runtime has not resolved in the last hour, that
  connection is rejected until the runtime's next resolution returns it.
- **The runtime.** The runtime's own traffic, OAuth token refreshes to the
  provider's token endpoint, is not restricted. A compromised runtime holds
  the credentials and `CAP_NET_ADMIN`, so restricting it would not contain
  it.
- **Signals.** The connector shares the runtime's real UID, so it can signal
  and kill the runtime, which stops the sat.
