package satruntime

import (
	"context"
	"crypto/rand"
	"encoding/binary"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/netip"
	"slices"
	"strings"
	"sync"
	"time"

	"golang.org/x/net/dns/dnsmessage"
	"golang.org/x/time/rate"
)

const (
	// maxDNSQuery is the largest query the proxy accepts; a query for one
	// name, with EDNS, needs far less.
	maxDNSQuery = 512
	// maxDNSUDPReply is the largest UDP reply, for a client advertising an
	// EDNS buffer larger than the 512 bytes every client takes.
	maxDNSUDPReply = 1232
	// maxDNSTTL caps the TTL the connector is told, so it does not cache an
	// address for longer than the allowed sets keep it.
	maxDNSTTL = 300
	// maxCNAMEs bounds the CNAME chain followed from the queried name.
	maxCNAMEs = 8

	dnsQueriesPerSecond = 50
	dnsQueryBurst       = 100
	dnsMaxInflight      = 32
	dnsMaxTCPConns      = 16
	dnsTCPIdle          = 10 * time.Second
	dnsUpstreamTimeout  = 2 * time.Second
	dnsQueryTimeout     = 5 * time.Second
)

// metadataAddrs are cloud metadata services, never allowed, even when
// private addresses are.
var metadataAddrs = []netip.Addr{
	netip.MustParseAddr("169.254.169.254"),
	netip.MustParseAddr("fd00:ec2::254"),
	netip.MustParseAddr("100.100.100.200"),
}

var sharedAddrSpace = netip.MustParsePrefix("100.64.0.0/10")

// permittedAddr reports whether an egress host may resolve to a for the
// connector. Loopback, link-local, multicast, broadcast, unspecified,
// shared (carrier-grade NAT) and metadata addresses never may; private and
// unique local addresses only with private.
func permittedAddr(a netip.Addr, private bool) bool {
	a = a.Unmap()
	switch {
	case !a.IsGlobalUnicast(), a == netip.AddrFrom4([4]byte{255, 255, 255, 255}),
		slices.Contains(metadataAddrs, a), sharedAddrSpace.Contains(a):
		return false
	case a.IsPrivate():
		return private
	}
	return true
}

// exchangeFunc sends a query for name and type upstream and returns the
// parsed reply.
type exchangeFunc func(ctx context.Context, name dnsmessage.Name, typ dnsmessage.Type) (*dnsmessage.Message, error)

// dnsProxy is the only resolver the connector can reach. It answers A and
// AAAA queries for the egress hosts by asking the upstream resolvers as
// the runtime, allows the addresses it returns before replying, and
// answers NXDOMAIN for every other name, so the connector learns no
// address it cannot reach and cannot send data out in the names it looks
// up.
type dnsProxy struct {
	hosts    map[string]bool
	private  bool
	exchange exchangeFunc
	// allow adds a host's addresses to the allowed sets.
	allow   func(host string, addrs []netip.Addr) error
	limiter *rate.Limiter
	log     *slog.Logger
}

func newDNSProxy(hosts []string, private bool, exchange exchangeFunc, allow func(string, []netip.Addr) error, log *slog.Logger) *dnsProxy {
	p := &dnsProxy{
		hosts:    map[string]bool{},
		private:  private,
		exchange: exchange,
		allow:    allow,
		limiter:  rate.NewLimiter(dnsQueriesPerSecond, dnsQueryBurst),
		log:      log,
	}
	for _, h := range hosts {
		p.hosts[h] = true
	}
	return p
}

// hostName is name lowercased without its trailing dot.
func hostName(name dnsmessage.Name) string {
	return strings.ToLower(strings.TrimSuffix(name.String(), "."))
}

// answer returns the reply to query, or nil to send none. Over UDP a
// reply larger than the client takes is sent truncated, so it retries
// over TCP.
func (p *dnsProxy) answer(ctx context.Context, query []byte, udp bool) []byte {
	if len(query) > maxDNSQuery {
		return nil
	}
	var parser dnsmessage.Parser
	hdr, err := parser.Start(query)
	if err != nil || hdr.Response {
		return nil
	}
	maxSize := 65535
	if udp {
		maxSize = maxDNSQuery
	}
	questions, err := parser.AllQuestions()
	if err != nil {
		return reply(hdr, nil, dnsmessage.RCodeFormatError, nil, false, maxSize)
	}
	edns := false
	if parser.SkipAllAnswers() == nil && parser.SkipAllAuthorities() == nil {
		for {
			h, err := parser.AdditionalHeader()
			if err != nil {
				break
			}
			if h.Type == dnsmessage.TypeOPT {
				edns = true
				if udp {
					maxSize = min(max(int(h.Class), maxDNSQuery), maxDNSUDPReply)
				}
			}
			if parser.SkipAdditional() != nil {
				break
			}
		}
	}
	if !p.limiter.Allow() {
		return reply(hdr, questions, dnsmessage.RCodeRefused, nil, edns, maxSize)
	}
	if hdr.OpCode != 0 || len(questions) != 1 || questions[0].Class != dnsmessage.ClassINET {
		return reply(hdr, questions, dnsmessage.RCodeRefused, nil, edns, maxSize)
	}
	q := questions[0]
	host := hostName(q.Name)
	if !p.hosts[host] {
		return reply(hdr, questions, dnsmessage.RCodeNameError, nil, edns, maxSize)
	}
	if q.Type != dnsmessage.TypeA && q.Type != dnsmessage.TypeAAAA {
		return reply(hdr, questions, dnsmessage.RCodeSuccess, nil, edns, maxSize)
	}

	ctx, cancel := context.WithTimeout(ctx, dnsQueryTimeout)
	defer cancel()
	// The name upstream is the egress host itself, fully qualified, so no
	// search domain applies to it.
	name, err := dnsmessage.NewName(host + ".")
	if err != nil {
		return reply(hdr, questions, dnsmessage.RCodeRefused, nil, edns, maxSize)
	}
	up, err := p.exchange(ctx, name, q.Type)
	if err != nil {
		p.log.Warn("dns upstream", slog.String("name", host), slog.String("error", err.Error()))
		return reply(hdr, questions, dnsmessage.RCodeServerFailure, nil, edns, maxSize)
	}
	if up.RCode != dnsmessage.RCodeSuccess {
		return reply(hdr, questions, up.RCode, nil, edns, maxSize)
	}
	answers, addrs, err := p.follow(q, up.Answers)
	if err != nil {
		p.log.Warn("dns answer refused", slog.String("name", host), slog.String("error", err.Error()))
		return reply(hdr, questions, dnsmessage.RCodeRefused, nil, edns, maxSize)
	}
	if len(addrs) > 0 {
		if err := p.allow(host, addrs); err != nil {
			p.log.Error("allowing egress addresses", slog.String("error", err.Error()))
			return reply(hdr, questions, dnsmessage.RCodeServerFailure, nil, edns, maxSize)
		}
	}
	return reply(hdr, questions, dnsmessage.RCodeSuccess, answers, edns, maxSize)
}

// follow returns the records to answer q with: the CNAME chain from q's
// name, every name of which must be an egress host, and the first
// maxAddrsPerHost addresses of q's type at its end that the connector may
// reach.
func (p *dnsProxy) follow(q dnsmessage.Question, records []dnsmessage.Resource) ([]dnsmessage.Resource, []netip.Addr, error) {
	cnames := map[string]dnsmessage.Resource{}
	for _, r := range records {
		if r.Header.Class == dnsmessage.ClassINET && r.Header.Type == dnsmessage.TypeCNAME {
			cnames[hostName(r.Header.Name)] = r
		}
	}
	var out []dnsmessage.Resource
	name := hostName(q.Name)
	for range maxCNAMEs + 1 {
		r, ok := cnames[name]
		if !ok {
			break
		}
		target := hostName(r.Body.(*dnsmessage.CNAMEResource).CNAME)
		if !p.hosts[target] {
			return nil, nil, fmt.Errorf("%s is an alias of %s, which is not an egress host", name, target)
		}
		out = append(out, capTTL(r))
		name = target
	}
	if _, ok := cnames[name]; ok {
		return nil, nil, fmt.Errorf("CNAME chain from %s is longer than %d", hostName(q.Name), maxCNAMEs)
	}
	var addrs []netip.Addr
	for _, r := range records {
		if r.Header.Class != dnsmessage.ClassINET || r.Header.Type != q.Type || hostName(r.Header.Name) != name {
			continue
		}
		var a netip.Addr
		switch b := r.Body.(type) {
		case *dnsmessage.AResource:
			a = netip.AddrFrom4(b.A)
		case *dnsmessage.AAAAResource:
			a = netip.AddrFrom16(b.AAAA)
		default:
			continue
		}
		if !permittedAddr(a, p.private) {
			p.log.Warn("egress host resolved to an address it may not use", slog.String("name", name), slog.String("address", a.String()))
			continue
		}
		if len(addrs) == maxAddrsPerHost {
			p.log.Warn("egress host resolved to more addresses than are allowed; answering with the first", slog.String("name", name), slog.Int("max", maxAddrsPerHost))
			break
		}
		addrs = append(addrs, a.Unmap())
		out = append(out, capTTL(r))
	}
	return out, addrs, nil
}

func capTTL(r dnsmessage.Resource) dnsmessage.Resource {
	r.Header.TTL = min(r.Header.TTL, maxDNSTTL)
	return r
}

// reply builds a response to a query with hdr and questions. A reply
// larger than maxSize is sent without answers and truncated, which makes
// a UDP client retry over TCP.
func reply(hdr dnsmessage.Header, questions []dnsmessage.Question, rcode dnsmessage.RCode, answers []dnsmessage.Resource, edns bool, maxSize int) []byte {
	build := func(answers []dnsmessage.Resource, truncated bool) ([]byte, error) {
		b := dnsmessage.NewBuilder(nil, dnsmessage.Header{
			ID: hdr.ID, Response: true, OpCode: hdr.OpCode, RecursionDesired: hdr.RecursionDesired,
			RecursionAvailable: true, RCode: rcode, Truncated: truncated,
		})
		b.EnableCompression()
		if err := b.StartQuestions(); err != nil {
			return nil, err
		}
		for _, q := range questions {
			if err := b.Question(q); err != nil {
				return nil, err
			}
		}
		if err := b.StartAnswers(); err != nil {
			return nil, err
		}
		for _, r := range answers {
			var err error
			switch body := r.Body.(type) {
			case *dnsmessage.AResource:
				err = b.AResource(r.Header, *body)
			case *dnsmessage.AAAAResource:
				err = b.AAAAResource(r.Header, *body)
			case *dnsmessage.CNAMEResource:
				err = b.CNAMEResource(r.Header, *body)
			}
			if err != nil {
				return nil, err
			}
		}
		if edns {
			if err := b.StartAdditionals(); err != nil {
				return nil, err
			}
			var opt dnsmessage.ResourceHeader
			if err := opt.SetEDNS0(maxDNSUDPReply, dnsmessage.RCodeSuccess, false); err != nil {
				return nil, err
			}
			if err := b.OPTResource(opt, dnsmessage.OPTResource{}); err != nil {
				return nil, err
			}
		}
		return b.Finish()
	}
	msg, err := build(answers, false)
	if err == nil && len(msg) > maxSize {
		msg, err = build(nil, true)
	}
	if err != nil {
		return nil
	}
	return msg
}

// upstreamExchange asks the resolvers in order, over UDP and over TCP when
// a reply is truncated, until one answers with anything but a server
// failure.
func upstreamExchange(resolvers []netip.Addr) exchangeFunc {
	var servers []netip.AddrPort
	for _, r := range resolvers {
		servers = append(servers, netip.AddrPortFrom(r, dnsPort))
	}
	return upstreamExchangeOn(servers)
}

func upstreamExchangeOn(servers []netip.AddrPort) exchangeFunc {
	return func(ctx context.Context, name dnsmessage.Name, typ dnsmessage.Type) (*dnsmessage.Message, error) {
		var errs []error
		for _, s := range servers {
			server := s.String()
			msg, err := exchangeOnce(ctx, "udp", server, name, typ)
			if err == nil && msg.Truncated {
				msg, err = exchangeOnce(ctx, "tcp", server, name, typ)
			}
			if err == nil && msg.RCode != dnsmessage.RCodeServerFailure {
				return msg, nil
			}
			if err == nil {
				err = errors.New("server failure")
			}
			errs = append(errs, fmt.Errorf("%s: %w", server, err))
		}
		return nil, errors.Join(errs...)
	}
}

func exchangeOnce(ctx context.Context, network, server string, name dnsmessage.Name, typ dnsmessage.Type) (*dnsmessage.Message, error) {
	var idb [2]byte
	if _, err := rand.Read(idb[:]); err != nil {
		return nil, err
	}
	id := binary.BigEndian.Uint16(idb[:])
	q := dnsmessage.Message{
		Header:    dnsmessage.Header{ID: id, RecursionDesired: true},
		Questions: []dnsmessage.Question{{Name: name, Type: typ, Class: dnsmessage.ClassINET}},
	}
	query, err := q.Pack()
	if err != nil {
		return nil, err
	}
	ctx, cancel := context.WithTimeout(ctx, dnsUpstreamTimeout)
	defer cancel()
	conn, err := (&net.Dialer{}).DialContext(ctx, network, server)
	if err != nil {
		return nil, err
	}
	defer func() { _ = conn.Close() }()
	if dl, ok := ctx.Deadline(); ok {
		_ = conn.SetDeadline(dl)
	}
	buf := make([]byte, 65535)
	var n int
	if network == "tcp" {
		if _, err := conn.Write(binary.BigEndian.AppendUint16(nil, uint16(len(query)))); err != nil {
			return nil, err
		}
		if _, err := conn.Write(query); err != nil {
			return nil, err
		}
		var lb [2]byte
		if _, err := io.ReadFull(conn, lb[:]); err != nil {
			return nil, err
		}
		n = int(binary.BigEndian.Uint16(lb[:]))
		if _, err := io.ReadFull(conn, buf[:n]); err != nil {
			return nil, err
		}
	} else {
		if _, err := conn.Write(query); err != nil {
			return nil, err
		}
		if n, err = conn.Read(buf); err != nil {
			return nil, err
		}
	}
	var msg dnsmessage.Message
	if err := msg.Unpack(buf[:n]); err != nil {
		return nil, err
	}
	if !msg.Response || msg.ID != id || len(msg.Questions) != 1 || msg.Questions[0] != q.Questions[0] {
		return nil, errors.New("reply does not match the query")
	}
	return &msg, nil
}

func (p *dnsProxy) serveUDP(ctx context.Context, conn *net.UDPConn) {
	inflight := make(chan struct{}, dnsMaxInflight)
	for {
		buf := make([]byte, maxDNSQuery+1)
		n, from, err := conn.ReadFromUDPAddrPort(buf)
		if err != nil {
			if ctx.Err() != nil || errors.Is(err, net.ErrClosed) {
				return
			}
			continue
		}
		select {
		case inflight <- struct{}{}:
		default:
			continue
		}
		go func() {
			defer func() { <-inflight }()
			if msg := p.answer(ctx, buf[:n], true); msg != nil {
				_, _ = conn.WriteToUDPAddrPort(msg, from)
			}
		}()
	}
}

func (p *dnsProxy) serveTCP(ctx context.Context, lis net.Listener) {
	conns := make(chan struct{}, dnsMaxTCPConns)
	var wg sync.WaitGroup
	defer wg.Wait()
	for {
		conn, err := lis.Accept()
		if err != nil {
			if ctx.Err() != nil || errors.Is(err, net.ErrClosed) {
				return
			}
			continue
		}
		select {
		case conns <- struct{}{}:
		default:
			_ = conn.Close()
			continue
		}
		wg.Add(1)
		go func() {
			defer wg.Done()
			defer func() { <-conns }()
			defer func() { _ = conn.Close() }()
			p.serveConn(ctx, conn)
		}()
	}
}

// serveConn answers length-prefixed queries on conn until it is idle for
// dnsTCPIdle or sends a query larger than maxDNSQuery.
func (p *dnsProxy) serveConn(ctx context.Context, conn net.Conn) {
	for ctx.Err() == nil {
		_ = conn.SetDeadline(time.Now().Add(dnsTCPIdle))
		var lb [2]byte
		if _, err := io.ReadFull(conn, lb[:]); err != nil {
			return
		}
		n := int(binary.BigEndian.Uint16(lb[:]))
		if n > maxDNSQuery {
			return
		}
		query := make([]byte, n)
		if _, err := io.ReadFull(conn, query); err != nil {
			return
		}
		msg := p.answer(ctx, query, false)
		if msg == nil {
			return
		}
		if _, err := conn.Write(append(binary.BigEndian.AppendUint16(nil, uint16(len(msg))), msg...)); err != nil {
			return
		}
	}
}
