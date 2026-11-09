# Egress

A sat's connector can resolve only the hosts in its `sat.yaml` `egress` list
and open connections only to their addresses, on TCP port 443. The sat
runtime enforces this inside the sat container with a DNS proxy and nftables
rules that match the connector's user, UID 10002.

```yaml
egress:
  - gmail.googleapis.com
  - oauth2.googleapis.com
```

Each entry is an exact lowercase hostname. Wildcards such as
`*.googleapis.com`, schemes, ports and paths are rejected. Adding a host is a
widening change for `sat diff`.

## The DNS proxy

The connector's only resolver is a DNS proxy in the runtime, on a loopback
port the runtime picks at startup. Every DNS query the connector sends, over
UDP or TCP and to any address, is redirected to it, so the connector cannot
reach Docker's resolver, the host's or any other directly.

- An A or AAAA query for an egress host is sent to the nameservers in
  `/etc/resolv.conf` by the runtime, as UID 10001. If the answer is a CNAME
  chain, every name in it must also be an egress host, or the proxy answers
  REFUSED.
- The proxy drops any address the connector may not reach: loopback,
  link-local, multicast, broadcast, unspecified, shared (`100.64.0.0/10`),
  the cloud metadata services (`169.254.169.254`, `fd00:ec2::254`,
  `100.100.100.200`), and private (`10.0.0.0/8`, `172.16.0.0/12`,
  `192.168.0.0/16`) and unique local (`fc00::/7`) addresses.
- `SAT_EGRESS_ALLOW_PRIVATE=1`, set in the sat container's environment,
  allows private and unique local addresses only, for hosts such as a
  self-hosted GitLab on an internal network. It never allows metadata,
  loopback or link-local addresses, nor any other address listed above. It
  is off by default, and the runtime logs a warning at startup when it is
  on.
- It adds the remaining addresses to the allowed sets, and only then
  replies, with TTLs capped at 300 seconds. An address stays allowed until an
  hour after the proxy last answered with it.
- The allowed sets hold at most 64 addresses of one host and 1024 in all.
  An answer with more than 64 addresses is cut to its first 64. Beyond
  either limit, the address the proxy answered with longest ago is removed,
  so the connector may lose an address it still caches but never gains one
  it should not have.
- The query sent upstream is for the egress host itself, fully qualified,
  so no `search` domain in `/etc/resolv.conf` applies to it.
- Any other name gets NXDOMAIN, any other type an empty answer, and queries
  of other classes or opcodes, with more than one question or over 512 bytes
  get REFUSED or no answer. The proxy answers at most 50 queries a second,
  with bursts of 100, and REFUSED beyond that.

Because the connector learns addresses only from the proxy, and the proxy
allows each address before the connector learns it, a host whose addresses
change, such as one behind a CDN, is reachable at whatever address it
resolves to.

## What the runtime installs

Started as root, before it starts the connector, the runtime starts the
proxy and installs table `inet sat_egress`. For a sat allowing one host on a
Docker network, after the connector has resolved it, it looks like this:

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
	chain dns {
		type nat hook output priority dstnat - 10; policy accept;
		meta skuid 10002 udp dport 53 redirect to :41123
		meta skuid 10002 tcp dport 53 redirect to :41123
	}
	chain output {
		type filter hook output priority filter; policy accept;
		meta skuid 10002 jump connector
	}
	chain connector {
		ct direction original ct state established,related accept
		ct direction reply oifname "lo" accept
		ip daddr 127.0.0.1 udp dport 41123 accept
		ip daddr 127.0.0.1 tcp dport 41123 accept
		ip6 daddr ::1 udp dport 41123 accept
		ip6 daddr ::1 tcp dport 41123 accept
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
- The `dns` chain runs before Docker's NAT rules, so a query to Docker's
  embedded resolver at `127.0.0.11` reaches the proxy rather than Docker's
  resolver port. The filter chain runs after NAT and allows only the proxy's
  port, so a query that was not redirected is rejected, not delivered.
- Packets on connections the connector opened pass once the first one
  did. Replies on connections opened to the connector pass only on
  loopback, where the runtime opens them to its gRPC port. A peer that can
  reach the container's address, such as another container on its network
  or a host routing to a public IPv6 address, cannot open a connection to
  the connector and use it as a channel out.
- The connector cannot open connections on loopback except to the proxy, so
  it cannot reach the runtime's MCP listener or anything else listening in
  the container.
- Everything else is rejected, so the connector fails fast instead of
  timing out.

Inspect the rules in a running sat with:

```sh
docker exec <container> nft list table inet sat_egress
```

## Privileges

To add addresses as the proxy answers, the runtime keeps `CAP_NET_ADMIN`
after it drops root, and no other capability. It is in the runtime's
permitted and effective sets only, never inheritable or ambient. The
connector starts with no capabilities, an empty bounding set and
`no_new_privs`, so no program it runs can gain a capability or, through a
setuid bit, another user whose traffic the rules would not check, even in a
container started without `no-new-privileges`. The connector cannot borrow
the runtime's capability: the runtime's effective and saved UIDs are 10001,
it is not dumpable after changing them, and its permitted set is not a
subset of the connector's, each of which on its own denies `ptrace` and
access to the runtime's `/proc` files.

## Running it

The runtime needs these capabilities, which `sat compose` and
[`deploy/compose`](../deploy/compose) grant:

| Capability | Used for |
| --- | --- |
| `SETUID`, `SETGID` | starting the connector as UID 10002 and dropping to UID 10001 |
| `NET_ADMIN` | installing the rules and adding the addresses the proxy answers with |
| `SETPCAP` | emptying the bounding set the connector inherits |

The host kernel needs nf_tables with its conntrack, NAT, redirect and reject
expressions, which distributions build as modules that the kernel loads
when the runtime first uses them. The runtime installs the rules over
netlink and needs no `nft` binary; the image carries one only to inspect
them.

The runtime refuses to start if it cannot start the proxy or install the
rules, or if it was not started as root and so cannot tell the connector's
traffic apart. Set `SAT_EGRESS_UNENFORCED=1` to start anyway, for
development only: the runtime logs a warning and the connector can reach
any host.

## What it stops and what it does not

DNS exfiltration is closed: the connector can look up only the egress hosts,
whose names it cannot vary, and the proxy forwards nothing else upstream.
What remains is the choice among those names, types and the timing of its
queries, a few bits per query at 50 queries a second at most.

It does not stop:

- **Other names on the same addresses.** Rules match addresses, not names.
  An allowed address that a CDN shares with other sites lets the connector
  reach those sites too, by sending their name in TLS SNI and the HTTP Host
  header.
- **The allowed hosts themselves.** The connector holds the sat's access
  token and can send anything to an allowed API, such as creating a gist on
  `api.github.com`. Policy limits which tools agents can call, not what the
  connector does with its network access.
- **Addresses that move.** An address stays allowed for an hour after the
  proxy last answered with it, even if the host has since moved away from it
  and it now serves someone else.
- **The runtime.** The runtime's own traffic, OAuth token refreshes to the
  provider's token endpoint and the proxy's upstream queries for egress
  hosts, is not restricted. A compromised runtime holds the credentials and
  `CAP_NET_ADMIN`, so restricting it would not contain it.
- **Signals.** The connector shares the runtime's real UID, so it can signal
  and kill the runtime, which stops the sat.
