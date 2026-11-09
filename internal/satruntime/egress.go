package satruntime

import (
	"bufio"
	"bytes"
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net"
	"net/netip"
	"os"
	"slices"
	"strings"
	"sync"
	"time"

	"github.com/google/nftables"
	"github.com/google/nftables/binaryutil"
	"github.com/google/nftables/expr"
	"golang.org/x/sys/unix"
)

// EnvEgressUnenforced set to 1 lets the runtime start without restricting
// the connector's outbound traffic, for development.
const EnvEgressUnenforced = "SAT_EGRESS_UNENFORCED"

const (
	egressTable     = "sat_egress"
	egressSet4      = "allowed4"
	egressSet6      = "allowed6"
	egressPort      = 443
	dnsPort         = 53
	resolvConfPath  = "/etc/resolv.conf"
	egressLookupMax = 10 * time.Second
	// The runtime resolves the egress hosts every egressRefreshEvery and
	// keeps each address it saw in the allowed sets for egressRetain, so
	// the connector, which resolves the hosts itself and may be handed
	// other addresses of a rotating pool, finds most of them allowed.
	egressRefreshEvery = 30 * time.Second
	egressRetain       = time.Hour
)

// egressRules are what a runtime started as root installs in the
// container's network namespace before it starts the connector. Every new
// connection from uid may go only to the resolvers on port 53 and to the
// addresses in the allowed sets on TCP egressPort; everything else,
// including the runtime's own listeners on loopback, is rejected. Replies
// on connections opened to the connector are allowed only on loopback,
// where the runtime opens them, so a peer that reaches the container's
// address cannot give the connector a channel by connecting to it.
type egressRules struct {
	uid       uint32
	resolvers []netip.Addr
}

// The rules hook output at the mangle priority, after conntrack and before
// NAT, so they see a DNS query to Docker's embedded resolver at 127.0.0.11
// before Docker's own rules rewrite its port.
func (r egressRules) table() (*nftables.Table, *nftables.Set, *nftables.Set, *nftables.Chain, *nftables.Chain) {
	t := &nftables.Table{Name: egressTable, Family: nftables.TableFamilyINet}
	set4 := &nftables.Set{Table: t, Name: egressSet4, KeyType: nftables.TypeIPAddr}
	set6 := &nftables.Set{Table: t, Name: egressSet6, KeyType: nftables.TypeIP6Addr}
	output := &nftables.Chain{
		Name:     "output",
		Table:    t,
		Type:     nftables.ChainTypeFilter,
		Hooknum:  nftables.ChainHookOutput,
		Priority: nftables.ChainPriorityMangle,
		Policy:   ptr(nftables.ChainPolicyAccept),
	}
	connector := &nftables.Chain{Name: "connector", Table: t}
	return t, set4, set6, output, connector
}

// outputRule sends packets from sockets owned by uid to the connector
// chain. Packets without a socket, such as the kernel's resets, never
// match it.
func (r egressRules) outputRule() []expr.Any {
	return []expr.Any{
		&expr.Meta{Key: expr.MetaKeySKUID, Register: 1},
		&expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: binaryutil.NativeEndian.PutUint32(r.uid)},
		&expr.Verdict{Kind: expr.VerdictJump, Chain: "connector"},
	}
}

// connectorRules are the connector chain's rules, in order, looking up
// addresses in set4 and set6.
func (r egressRules) connectorRules(set4, set6 *nftables.Set) [][]expr.Any {
	accept := &expr.Verdict{Kind: expr.VerdictAccept}
	rules := [][]expr.Any{{
		&expr.Ct{Register: 1, Key: expr.CtKeyDIRECTION},
		&expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: []byte{ctDirOriginal}},
		&expr.Ct{Register: 1, Key: expr.CtKeySTATE},
		&expr.Bitwise{
			SourceRegister: 1, DestRegister: 1, Len: 4,
			Mask: binaryutil.NativeEndian.PutUint32(expr.CtStateBitESTABLISHED | expr.CtStateBitRELATED),
			Xor:  binaryutil.NativeEndian.PutUint32(0),
		},
		&expr.Cmp{Op: expr.CmpOpNeq, Register: 1, Data: binaryutil.NativeEndian.PutUint32(0)},
		accept,
	}, {
		&expr.Ct{Register: 1, Key: expr.CtKeyDIRECTION},
		&expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: []byte{ctDirReply}},
		&expr.Meta{Key: expr.MetaKeyOIFNAME, Register: 1},
		&expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: ifname("lo")},
		accept,
	}}
	for _, addr := range r.resolvers {
		for _, proto := range []byte{unix.IPPROTO_UDP, unix.IPPROTO_TCP} {
			rule := slices.Concat(daddr(addr.Is4(), &expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: addr.AsSlice()}), dport(proto, dnsPort))
			rules = append(rules, append(rule, accept))
		}
	}
	for _, set := range []*nftables.Set{set4, set6} {
		lookup := &expr.Lookup{SourceRegister: 1, SetName: set.Name, SetID: set.ID}
		rule := slices.Concat(daddr(set == set4, lookup), dport(unix.IPPROTO_TCP, egressPort))
		rules = append(rules, append(rule, accept))
	}
	return append(rules,
		[]expr.Any{
			&expr.Meta{Key: expr.MetaKeyL4PROTO, Register: 1},
			&expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: []byte{unix.IPPROTO_TCP}},
			&expr.Reject{Type: unix.NFT_REJECT_TCP_RST},
		},
		[]expr.Any{&expr.Reject{Type: unix.NFT_REJECT_ICMPX_UNREACH, Code: unix.NFT_REJECT_ICMPX_ADMIN_PROHIBITED}},
	)
}

// Conntrack directions: a packet of a connection its socket opened is
// original, one answering a connection opened to its socket is reply.
const (
	ctDirOriginal = 0
	ctDirReply    = 1
)

// ifname is name as an interface name register holds it.
func ifname(name string) []byte {
	b := make([]byte, unix.IFNAMSIZ)
	copy(b, name)
	return b
}

// daddr matches IPv4 or IPv6 packets whose destination address in register
// 1 satisfies match.
func daddr(v4 bool, match expr.Any) []expr.Any {
	proto, offset, length := byte(unix.NFPROTO_IPV6), uint32(24), uint32(16)
	if v4 {
		proto, offset, length = unix.NFPROTO_IPV4, 16, 4
	}
	return []expr.Any{
		&expr.Meta{Key: expr.MetaKeyNFPROTO, Register: 1},
		&expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: []byte{proto}},
		&expr.Payload{DestRegister: 1, Base: expr.PayloadBaseNetworkHeader, Offset: offset, Len: length},
		match,
	}
}

// dport matches packets of protocol proto to port.
func dport(proto byte, port uint16) []expr.Any {
	return []expr.Any{
		&expr.Meta{Key: expr.MetaKeyL4PROTO, Register: 1},
		&expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: []byte{proto}},
		&expr.Payload{DestRegister: 1, Base: expr.PayloadBaseTransportHeader, Offset: 2, Len: 2},
		&expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: binaryutil.BigEndian.PutUint16(port)},
	}
}

// install replaces the sat_egress table with the rules and the allowed
// sets holding addrs, in one transaction.
func (r egressRules) install(addrs []netip.Addr) error {
	c, err := nftables.New()
	if err != nil {
		return err
	}
	t, set4, set6, output, connector := r.table()
	// Adding the table before deleting it makes the delete succeed whether
	// or not a previous run left it behind.
	c.AddTable(t)
	c.DelTable(t)
	c.AddTable(t)
	v4, v6 := setElements(addrs)
	if err := c.AddSet(set4, v4); err != nil {
		return err
	}
	if err := c.AddSet(set6, v6); err != nil {
		return err
	}
	c.AddChain(output)
	c.AddChain(connector)
	c.AddRule(&nftables.Rule{Table: t, Chain: output, Exprs: r.outputRule()})
	for _, exprs := range r.connectorRules(set4, set6) {
		c.AddRule(&nftables.Rule{Table: t, Chain: connector, Exprs: exprs})
	}
	return c.Flush()
}

// setAllowed replaces the allowed sets' contents with addrs in one
// transaction.
func (r egressRules) setAllowed(addrs []netip.Addr) error {
	c, err := nftables.New()
	if err != nil {
		return err
	}
	_, set4, set6, _, _ := r.table()
	v4, v6 := setElements(addrs)
	for set, elems := range map[*nftables.Set][]nftables.SetElement{set4: v4, set6: v6} {
		c.FlushSet(set)
		if len(elems) == 0 {
			continue
		}
		if err := c.SetAddElements(set, elems); err != nil {
			return err
		}
	}
	return c.Flush()
}

func setElements(addrs []netip.Addr) (v4, v6 []nftables.SetElement) {
	for _, a := range addrs {
		if a.Is4() {
			v4 = append(v4, nftables.SetElement{Key: a.AsSlice()})
		} else {
			v6 = append(v6, nftables.SetElement{Key: a.AsSlice()})
		}
	}
	return v4, v6
}

// resolvers returns the nameservers in a resolv.conf, or the loopback
// addresses a resolver falls back to when it names none.
func resolvers(conf []byte) []netip.Addr {
	var out []netip.Addr
	sc := bufio.NewScanner(bytes.NewReader(conf))
	for sc.Scan() {
		fields := strings.Fields(sc.Text())
		if len(fields) < 2 || fields[0] != "nameserver" {
			continue
		}
		addr, err := netip.ParseAddr(fields[1])
		if err != nil {
			continue
		}
		addr = addr.WithZone("").Unmap()
		if !slices.Contains(out, addr) {
			out = append(out, addr)
		}
	}
	if len(out) == 0 {
		return []netip.Addr{netip.MustParseAddr("127.0.0.1"), netip.IPv6Loopback()}
	}
	return out
}

// lookupFunc resolves a host name to its addresses.
type lookupFunc func(ctx context.Context, host string) ([]netip.Addr, error)

func lookupHost(ctx context.Context, host string) ([]netip.Addr, error) {
	return net.DefaultResolver.LookupNetIP(ctx, "ip", host)
}

// egressAddrs remembers when each address of the egress hosts was last
// resolved.
type egressAddrs struct {
	hosts  []string
	lookup lookupFunc
	retain time.Duration

	mu   sync.Mutex
	seen map[netip.Addr]time.Time
}

func newEgressAddrs(hosts []string, lookup lookupFunc, retain time.Duration) *egressAddrs {
	return &egressAddrs{hosts: hosts, lookup: lookup, retain: retain, seen: map[netip.Addr]time.Time{}}
}

// refresh resolves every host, records the addresses found at now and
// returns, sorted, every address seen within retain of now. A host that
// does not resolve keeps the addresses it last had until they age out.
// Loopback, link-local, multicast and unspecified addresses, such as a
// cloud metadata service at 169.254.169.254, are never allowed, whatever
// a host's DNS answers.
func (e *egressAddrs) refresh(ctx context.Context, now time.Time) ([]netip.Addr, error) {
	var errs []error
	found := map[netip.Addr]bool{}
	for _, h := range e.hosts {
		lctx, cancel := context.WithTimeout(ctx, egressLookupMax)
		addrs, err := e.lookup(lctx, h)
		cancel()
		if err != nil {
			errs = append(errs, fmt.Errorf("resolving %s: %w", h, err))
			continue
		}
		for _, a := range addrs {
			a = a.WithZone("").Unmap()
			if !a.IsGlobalUnicast() {
				errs = append(errs, fmt.Errorf("%s resolved to %s, which is not a unicast address on a network; ignoring it", h, a))
				continue
			}
			found[a] = true
		}
	}
	e.mu.Lock()
	defer e.mu.Unlock()
	for a := range found {
		e.seen[a] = now
	}
	var out []netip.Addr
	for a, at := range e.seen {
		if now.Sub(at) > e.retain {
			delete(e.seen, a)
			continue
		}
		out = append(out, a)
	}
	slices.SortFunc(out, netip.Addr.Compare)
	return out, errors.Join(errs...)
}

// egressFilter keeps the installed rules' allowed sets in step with the
// egress hosts' addresses.
type egressFilter struct {
	rules egressRules
	addrs *egressAddrs
	log   *slog.Logger
	now   func() time.Time
}

// enforceEgress installs rules that let ConnectorUID reach only hosts on
// TCP egressPort, through the resolvers in resolv.conf. It needs
// CAP_NET_ADMIN. A host that does not resolve yet is logged, not fatal: its
// addresses are added once it does.
func enforceEgress(ctx context.Context, hosts []string, lookup lookupFunc, log *slog.Logger, now func() time.Time) (*egressFilter, error) {
	conf, err := os.ReadFile(resolvConfPath)
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}
	f := &egressFilter{
		rules: egressRules{uid: ConnectorUID, resolvers: resolvers(conf)},
		addrs: newEgressAddrs(hosts, lookup, egressRetain),
		log:   log,
		now:   now,
	}
	addrs, err := f.addrs.refresh(ctx, now())
	if err != nil {
		log.Warn("egress addresses not allowed; the connector cannot reach a host until one is", slog.String("error", err.Error()))
	}
	if err := f.rules.install(addrs); err != nil {
		return nil, fmt.Errorf("installing nftables rules: %w", err)
	}
	log.Info("egress enforced",
		slog.Any("hosts", hosts), slog.Int("port", egressPort),
		slog.Any("resolvers", f.rules.resolvers), slog.Any("addresses", addrs))
	return f, nil
}

// run re-resolves the egress hosts every interval until ctx is done.
func (f *egressFilter) run(ctx context.Context, interval time.Duration) {
	tick := time.NewTicker(interval)
	defer tick.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-tick.C:
		}
		addrs, err := f.addrs.refresh(ctx, f.now())
		if err != nil && ctx.Err() == nil {
			f.log.Warn("egress addresses not allowed; keeping the last ones", slog.String("error", err.Error()))
		}
		if err := f.rules.setAllowed(addrs); err != nil {
			f.log.Error("updating egress addresses", slog.String("error", err.Error()))
		}
	}
}

func ptr[T any](v T) *T { return &v }
