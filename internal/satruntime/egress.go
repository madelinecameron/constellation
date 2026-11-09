package satruntime

import (
	"bufio"
	"bytes"
	"context"
	"errors"
	"fmt"
	"log/slog"
	"maps"
	"net"
	"net/netip"
	"os"
	"slices"
	"strings"
	"sync"
	"syscall"
	"time"

	"github.com/google/nftables"
	"github.com/google/nftables/binaryutil"
	"github.com/google/nftables/expr"
	"golang.org/x/sys/unix"
)

// EnvEgressUnenforced set to 1 lets the runtime start without restricting
// the connector's outbound traffic, for development.
const EnvEgressUnenforced = "SAT_EGRESS_UNENFORCED"

// EnvEgressAllowPrivate set to 1 lets egress hosts resolve to private and
// unique local addresses, for hosts on the deployment's own network.
const EnvEgressAllowPrivate = "SAT_EGRESS_ALLOW_PRIVATE"

const (
	egressTable    = "sat_egress"
	egressSet4     = "allowed4"
	egressSet6     = "allowed6"
	egressPort     = 443
	dnsPort        = 53
	resolvConfPath = "/etc/resolv.conf"
	// The DNS proxy allows each address it answers with until
	// egressRetain after it last did, which outlasts the TTL it gives the
	// connector. Expired addresses are removed every egressSweepEvery.
	egressRetain     = time.Hour
	egressSweepEvery = time.Minute
	// The allowed sets hold at most maxAddrsPerHost addresses of one host
	// and maxAllowedAddrs in all. Beyond either, the address the proxy
	// answered with longest ago is removed first: the connector may lose
	// an address it still caches, but never reaches one it should not.
	maxAddrsPerHost = 64
	maxAllowedAddrs = 1024
	// The NAT chain runs before Docker's, at the NAT priority, so the
	// connector's queries to Docker's embedded resolver reach the proxy.
	egressNATPriority = -110
)

// egressRules are what a runtime started as root installs in the
// container's network namespace before it starts the connector. Every DNS
// query from uid, to any address, is redirected to the runtime's DNS
// proxy on proxyPort. Every new connection from uid may then go only to
// the proxy and to the addresses in the allowed sets on TCP egressPort;
// everything else, including the runtime's other listeners on loopback,
// is rejected. Replies on connections opened to the connector are allowed
// only on loopback, where the runtime opens them, so a peer that reaches
// the container's address cannot give the connector a channel by
// connecting to it.
type egressRules struct {
	uid       uint32
	proxyPort uint16
}

// The filter chain hooks output after NAT, so it sees a redirected query's
// new destination; a query the redirect missed, or one Docker's rules
// rewrote instead, is rejected rather than reaching a resolver.
func (r egressRules) table() (t *nftables.Table, set4, set6 *nftables.Set, nat, output, connector *nftables.Chain) {
	t = &nftables.Table{Name: egressTable, Family: nftables.TableFamilyINet}
	set4 = &nftables.Set{Table: t, Name: egressSet4, KeyType: nftables.TypeIPAddr}
	set6 = &nftables.Set{Table: t, Name: egressSet6, KeyType: nftables.TypeIP6Addr}
	nat = &nftables.Chain{
		Name:     "dns",
		Table:    t,
		Type:     nftables.ChainTypeNAT,
		Hooknum:  nftables.ChainHookOutput,
		Priority: nftables.ChainPriorityRef(egressNATPriority),
	}
	output = &nftables.Chain{
		Name:     "output",
		Table:    t,
		Type:     nftables.ChainTypeFilter,
		Hooknum:  nftables.ChainHookOutput,
		Priority: nftables.ChainPriorityFilter,
		Policy:   ptr(nftables.ChainPolicyAccept),
	}
	connector = &nftables.Chain{Name: "connector", Table: t}
	return t, set4, set6, nat, output, connector
}

// natRules redirect uid's DNS queries over UDP and TCP to the proxy, on
// the loopback address of the query's family.
func (r egressRules) natRules() [][]expr.Any {
	var rules [][]expr.Any
	for _, proto := range []byte{unix.IPPROTO_UDP, unix.IPPROTO_TCP} {
		rules = append(rules, slices.Concat(owner(r.uid), dport(proto, dnsPort), []expr.Any{
			&expr.Immediate{Register: 1, Data: binaryutil.BigEndian.PutUint16(r.proxyPort)},
			&expr.Redir{RegisterProtoMin: 1},
		}))
	}
	return rules
}

// outputRule sends packets from sockets owned by uid to the connector
// chain. Packets without a socket, such as the kernel's resets, never
// match it.
func (r egressRules) outputRule() []expr.Any {
	return append(owner(r.uid), &expr.Verdict{Kind: expr.VerdictJump, Chain: "connector"})
}

func owner(uid uint32) []expr.Any {
	return []expr.Any{
		&expr.Meta{Key: expr.MetaKeySKUID, Register: 1},
		&expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: binaryutil.NativeEndian.PutUint32(uid)},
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
	for _, lo := range []netip.Addr{netip.MustParseAddr("127.0.0.1"), netip.IPv6Loopback()} {
		for _, proto := range []byte{unix.IPPROTO_UDP, unix.IPPROTO_TCP} {
			rule := slices.Concat(daddr(lo.Is4(), &expr.Cmp{Op: expr.CmpOpEq, Register: 1, Data: lo.AsSlice()}), dport(proto, r.proxyPort))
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

// install replaces the sat_egress table with the rules and empty allowed
// sets, in one transaction.
func (r egressRules) install() error {
	c, err := nftables.New()
	if err != nil {
		return err
	}
	t, set4, set6, nat, output, connector := r.table()
	// Adding the table before deleting it makes the delete succeed whether
	// or not a previous run left it behind.
	c.AddTable(t)
	c.DelTable(t)
	c.AddTable(t)
	for _, set := range []*nftables.Set{set4, set6} {
		if err := c.AddSet(set, nil); err != nil {
			return err
		}
	}
	c.AddChain(nat)
	c.AddChain(output)
	c.AddChain(connector)
	for _, exprs := range r.natRules() {
		c.AddRule(&nftables.Rule{Table: t, Chain: nat, Exprs: exprs})
	}
	c.AddRule(&nftables.Rule{Table: t, Chain: output, Exprs: r.outputRule()})
	for _, exprs := range r.connectorRules(set4, set6) {
		c.AddRule(&nftables.Rule{Table: t, Chain: connector, Exprs: exprs})
	}
	return c.Flush()
}

// updateAllowed removes del from the allowed sets and adds add to them in
// one transaction.
func (r egressRules) updateAllowed(add, del []netip.Addr) error {
	return r.writeAllowed(add, del, false)
}

// setAllowed replaces the allowed sets' contents with addrs in one
// transaction.
func (r egressRules) setAllowed(addrs []netip.Addr) error {
	return r.writeAllowed(addrs, nil, true)
}

func (r egressRules) writeAllowed(add, del []netip.Addr, replace bool) error {
	c, err := nftables.New()
	if err != nil {
		return err
	}
	_, set4, set6, _, _, _ := r.table()
	add4, add6 := setElements(add)
	del4, del6 := setElements(del)
	for _, s := range []struct {
		set      *nftables.Set
		add, del []nftables.SetElement
	}{{set4, add4, del4}, {set6, add6, del6}} {
		if replace {
			c.FlushSet(s.set)
		}
		if len(s.del) > 0 {
			if err := c.SetDeleteElements(s.set, s.del); err != nil {
				return err
			}
		}
		if len(s.add) > 0 {
			if err := c.SetAddElements(s.set, s.add); err != nil {
				return err
			}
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

// egressAddrs is what the allowed sets hold: for each address, the host
// the DNS proxy last answered with it for, and when.
type egressAddrs struct {
	retain         time.Duration
	perHost, total int
	seen           map[netip.Addr]seenAddr
}

type seenAddr struct {
	host string
	at   time.Time
}

func newEgressAddrs(retain time.Duration, perHost, total int) *egressAddrs {
	return &egressAddrs{retain: retain, perHost: perHost, total: total, seen: map[netip.Addr]seenAddr{}}
}

// add returns what the sets hold once host's addrs are recorded as seen
// at now, the addresses new to them and those evicted to keep within
// perHost and total. Eviction removes the address seen longest ago, never
// one of addrs, which the DNS proxy keeps to at most perHost. It leaves e
// as it is, so a caller can apply the change before it keeps it.
func (e *egressAddrs) add(now time.Time, host string, addrs []netip.Addr) (next map[netip.Addr]seenAddr, added, evicted []netip.Addr) {
	next = maps.Clone(e.seen)
	for _, a := range addrs {
		if _, ok := next[a]; !ok {
			added = append(added, a)
		}
		next[a] = seenAddr{host, now}
	}
	evict := func(match func(seenAddr) bool) bool {
		var oldest netip.Addr
		for a, s := range next {
			if match(s) && !slices.Contains(addrs, a) && (!oldest.IsValid() || s.at.Before(next[oldest].at)) {
				oldest = a
			}
		}
		if !oldest.IsValid() {
			return false
		}
		delete(next, oldest)
		evicted = append(evicted, oldest)
		return true
	}
	for countHost(next, host) > e.perHost {
		if !evict(func(s seenAddr) bool { return s.host == host }) {
			break
		}
	}
	for len(next) > e.total {
		if !evict(func(seenAddr) bool { return true }) {
			break
		}
	}
	return next, added, evicted
}

func countHost(seen map[netip.Addr]seenAddr, host string) int {
	n := 0
	for _, s := range seen {
		if s.host == host {
			n++
		}
	}
	return n
}

// expire returns what the sets hold once addresses not seen within retain
// of now are forgotten, and, sorted, the addresses in it. Like add it
// leaves e as it is, so an expired address the kernel still holds expires
// again until a caller has removed it.
func (e *egressAddrs) expire(now time.Time) (next map[netip.Addr]seenAddr, left []netip.Addr) {
	next = maps.Clone(e.seen)
	for a, s := range next {
		if now.Sub(s.at) > e.retain {
			delete(next, a)
			continue
		}
		left = append(left, a)
	}
	slices.SortFunc(left, netip.Addr.Compare)
	return next, left
}

// egressFilter keeps the installed rules' allowed sets holding the
// addresses the DNS proxy has answered with.
type egressFilter struct {
	rules egressRules
	addrs *egressAddrs
	log   *slog.Logger
	now   func() time.Time
	// mu guards addrs and orders updates to the allowed sets.
	mu sync.Mutex
}

// allow adds host's addrs to the allowed sets, evicting old addresses to
// keep within the limits, and returns once the kernel has them.
func (f *egressFilter) allow(host string, addrs []netip.Addr) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	next, added, evicted := f.addrs.add(f.now(), host, addrs)
	if len(added) > 0 || len(evicted) > 0 {
		if err := f.rules.updateAllowed(added, evicted); err != nil {
			return err
		}
	}
	if len(evicted) > 0 {
		f.log.Warn("egress addresses evicted to stay within the limits", slog.Any("addresses", evicted),
			slog.Int("per_host", f.addrs.perHost), slog.Int("total", f.addrs.total))
	}
	f.addrs.seen = next
	return nil
}

// sweep removes expired addresses from the allowed sets every interval
// until ctx is done.
func (f *egressFilter) sweep(ctx context.Context, interval time.Duration) {
	tick := time.NewTicker(interval)
	defer tick.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-tick.C:
		}
		f.mu.Lock()
		next, left := f.addrs.expire(f.now())
		var err error
		if len(next) < len(f.addrs.seen) {
			if err = f.rules.setAllowed(left); err == nil {
				f.addrs.seen = next
			}
		}
		f.mu.Unlock()
		if err != nil {
			f.log.Error("removing expired egress addresses", slog.String("error", err.Error()))
		}
	}
}

// enforceEgress starts the DNS proxy for hosts and installs rules that
// let ConnectorUID reach only the proxy and, on TCP egressPort, the
// addresses it answers with. It needs CAP_NET_ADMIN. The proxy asks the
// resolvers in resolv.conf and serves until ctx is done.
func enforceEgress(ctx context.Context, hosts []string, private bool, log *slog.Logger, now func() time.Time) (*egressFilter, error) {
	conf, err := os.ReadFile(resolvConfPath)
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}
	upstream := resolvers(conf)
	lis, err := listenDNSProxy()
	if err != nil {
		return nil, fmt.Errorf("starting the DNS proxy: %w", err)
	}
	f := &egressFilter{
		rules: egressRules{uid: ConnectorUID, proxyPort: lis.port},
		addrs: newEgressAddrs(egressRetain, maxAddrsPerHost, maxAllowedAddrs),
		log:   log,
		now:   now,
	}
	if err := f.rules.install(); err != nil {
		lis.close()
		return nil, fmt.Errorf("installing nftables rules: %w", err)
	}
	proxy := newDNSProxy(hosts, private, upstreamExchange(upstream), f.allow, log)
	lis.serve(ctx, proxy)
	go f.sweep(ctx, egressSweepEvery)
	if private {
		log.Warn("egress hosts may resolve to private and unique local addresses", slog.String("reason", EnvEgressAllowPrivate+"=1"))
	}
	log.Info("egress enforced",
		slog.Any("hosts", hosts), slog.Int("port", egressPort),
		slog.Any("resolvers", upstream), slog.Int("dns_proxy_port", int(lis.port)),
		slog.Bool("private_addresses", private))
	return f, nil
}

// dnsListeners are the DNS proxy's sockets, all on one port: UDP and TCP
// on 127.0.0.1, and on ::1 when the container has IPv6.
type dnsListeners struct {
	port uint16
	udp  []*net.UDPConn
	tcp  []net.Listener
}

// listenDNSProxy opens the proxy's sockets on a free port.
func listenDNSProxy() (*dnsListeners, error) {
	var lastErr error
	for range 20 {
		l, err := listenDNSPort()
		if err == nil {
			return l, nil
		}
		lastErr = err
	}
	return nil, lastErr
}

func listenDNSPort() (*dnsListeners, error) {
	u4, err := net.ListenUDP("udp4", &net.UDPAddr{IP: net.IPv4(127, 0, 0, 1)})
	if err != nil {
		return nil, err
	}
	l := &dnsListeners{port: uint16(u4.LocalAddr().(*net.UDPAddr).Port), udp: []*net.UDPConn{u4}}
	t4, err := net.Listen("tcp4", fmt.Sprintf("127.0.0.1:%d", l.port))
	if err != nil {
		l.close()
		return nil, err
	}
	l.tcp = append(l.tcp, t4)
	u6, err := net.ListenUDP("udp6", &net.UDPAddr{IP: net.IPv6loopback, Port: int(l.port)})
	switch {
	case errors.Is(err, syscall.EADDRNOTAVAIL) || errors.Is(err, syscall.EAFNOSUPPORT):
		return l, nil
	case err != nil:
		l.close()
		return nil, err
	}
	l.udp = append(l.udp, u6)
	t6, err := net.Listen("tcp6", fmt.Sprintf("[::1]:%d", l.port))
	if err != nil {
		l.close()
		return nil, err
	}
	l.tcp = append(l.tcp, t6)
	return l, nil
}

func (l *dnsListeners) serve(ctx context.Context, p *dnsProxy) {
	for _, u := range l.udp {
		go p.serveUDP(ctx, u)
	}
	for _, t := range l.tcp {
		go p.serveTCP(ctx, t)
	}
	go func() {
		<-ctx.Done()
		l.close()
	}()
}

func (l *dnsListeners) close() {
	for _, u := range l.udp {
		_ = u.Close()
	}
	for _, t := range l.tcp {
		_ = t.Close()
	}
}

func ptr[T any](v T) *T { return &v }
