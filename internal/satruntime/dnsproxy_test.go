package satruntime

import (
	"context"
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
	"testing"

	"golang.org/x/net/dns/dnsmessage"
	"golang.org/x/time/rate"
)

func TestPermittedAddr(t *testing.T) {
	for _, tt := range []struct {
		addr            string
		public, private bool
	}{
		{"192.0.2.1", true, true},
		{"2001:db8::1", true, true},
		{"::ffff:192.0.2.1", true, true},
		{"10.0.0.5", false, true},
		{"172.20.0.2", false, true},
		{"192.168.1.1", false, true},
		{"100.64.0.1", false, false},
		{"fd00::5", false, true},
		{"127.0.0.1", false, false},
		{"::ffff:127.0.0.1", false, false},
		{"::1", false, false},
		{"169.254.169.254", false, false},
		{"fd00:ec2::254", false, false},
		{"100.100.100.200", false, false},
		{"fe80::1", false, false},
		{"0.0.0.0", false, false},
		{"::", false, false},
		{"224.0.0.1", false, false},
		{"ff02::1", false, false},
		{"255.255.255.255", false, false},
	} {
		a := netip.MustParseAddr(tt.addr)
		if got := permittedAddr(a, false); got != tt.public {
			t.Errorf("permittedAddr(%s, false) = %v, want %v", a, got, tt.public)
		}
		if got := permittedAddr(a, true); got != tt.private {
			t.Errorf("permittedAddr(%s, true) = %v, want %v", a, got, tt.private)
		}
	}
}

// fakeUpstream answers every query with all its CNAME records and those of
// the queried type, whatever their names, and counts the queries it gets.
type fakeUpstream struct {
	mu      sync.Mutex
	records []dnsmessage.Resource
	rcode   dnsmessage.RCode
	err     error
	queries int
	names   []string
}

func (f *fakeUpstream) exchange(_ context.Context, name dnsmessage.Name, typ dnsmessage.Type) (*dnsmessage.Message, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.queries++
	f.names = append(f.names, name.String())
	if f.err != nil {
		return nil, f.err
	}
	m := &dnsmessage.Message{Header: dnsmessage.Header{Response: true, RCode: f.rcode}}
	for _, r := range f.records {
		if r.Header.Type == typ || r.Header.Type == dnsmessage.TypeCNAME {
			m.Answers = append(m.Answers, r)
		}
	}
	return m, nil
}

func rr(name string, typ dnsmessage.Type, body dnsmessage.ResourceBody) dnsmessage.Resource {
	return dnsmessage.Resource{
		Header: dnsmessage.ResourceHeader{Name: dnsmessage.MustNewName(name + "."), Type: typ, Class: dnsmessage.ClassINET, TTL: 600},
		Body:   body,
	}
}

func aRR(name, addr string) dnsmessage.Resource {
	return rr(name, dnsmessage.TypeA, &dnsmessage.AResource{A: netip.MustParseAddr(addr).As4()})
}

func aaaaRR(name, addr string) dnsmessage.Resource {
	return rr(name, dnsmessage.TypeAAAA, &dnsmessage.AAAAResource{AAAA: netip.MustParseAddr(addr).As16()})
}

func cnameRR(name, target string) dnsmessage.Resource {
	return rr(name, dnsmessage.TypeCNAME, &dnsmessage.CNAMEResource{CNAME: dnsmessage.MustNewName(target + ".")})
}

type proxyFixture struct {
	proxy    *dnsProxy
	upstream *fakeUpstream
	mu       sync.Mutex
	allowed  []netip.Addr
	hosts    []string
	allowErr error
}

func newProxyFixture(private bool, records ...dnsmessage.Resource) *proxyFixture {
	f := &proxyFixture{upstream: &fakeUpstream{records: records}}
	f.proxy = newDNSProxy([]string{"api.example.com", "cdn.example.com", "edge.example.com"}, private, f.upstream.exchange,
		func(host string, addrs []netip.Addr) error {
			f.mu.Lock()
			defer f.mu.Unlock()
			if f.allowErr != nil {
				return f.allowErr
			}
			f.hosts = append(f.hosts, host)
			f.allowed = append(f.allowed, addrs...)
			return nil
		}, slog.New(slog.DiscardHandler))
	return f
}

// query packs a query for name and typ, with an EDNS buffer of edns
// bytes unless it is zero.
func query(t *testing.T, name string, typ dnsmessage.Type, edns uint16) []byte {
	t.Helper()
	m := dnsmessage.Message{
		Header:    dnsmessage.Header{ID: 4242, RecursionDesired: true},
		Questions: []dnsmessage.Question{{Name: dnsmessage.MustNewName(name), Type: typ, Class: dnsmessage.ClassINET}},
	}
	if edns > 0 {
		var h dnsmessage.ResourceHeader
		if err := h.SetEDNS0(int(edns), dnsmessage.RCodeSuccess, false); err != nil {
			t.Fatal(err)
		}
		m.Additionals = []dnsmessage.Resource{{Header: h, Body: &dnsmessage.OPTResource{}}}
	}
	b, err := m.Pack()
	if err != nil {
		t.Fatal(err)
	}
	return b
}

// parsed is a reply's code, truncation and answers as strings.
type parsed struct {
	rcode     dnsmessage.RCode
	truncated bool
	answers   []string
}

func parse(t *testing.T, msg []byte) parsed {
	t.Helper()
	var m dnsmessage.Message
	if err := m.Unpack(msg); err != nil {
		t.Fatalf("unpacking reply: %v", err)
	}
	if !m.Response || m.ID != 4242 {
		t.Fatalf("reply header %+v", m.Header)
	}
	out := parsed{rcode: m.RCode, truncated: m.Truncated}
	for _, r := range m.Answers {
		var v string
		switch b := r.Body.(type) {
		case *dnsmessage.AResource:
			v = netip.AddrFrom4(b.A).String()
		case *dnsmessage.AAAAResource:
			v = netip.AddrFrom16(b.AAAA).String()
		case *dnsmessage.CNAMEResource:
			v = "cname " + hostName(b.CNAME)
		}
		out.answers = append(out.answers, fmt.Sprintf("%s %d %s", hostName(r.Header.Name), r.Header.TTL, v))
	}
	return out
}

func TestDNSProxyAnswers(t *testing.T) {
	A, AAAA, TXT := dnsmessage.TypeA, dnsmessage.TypeAAAA, dnsmessage.TypeTXT
	records := []dnsmessage.Resource{
		aRR("api.example.com", "192.0.2.1"),
		aRR("api.example.com", "192.0.2.2"),
		aaaaRR("api.example.com", "2001:db8::1"),
		cnameRR("cdn.example.com", "edge.example.com"),
		aRR("edge.example.com", "192.0.2.9"),
		cnameRR("edge.example.com", "elsewhere.example.net"),
		aRR("elsewhere.example.net", "198.51.100.1"),
	}
	for _, tt := range []struct {
		name     string
		qname    string
		typ      dnsmessage.Type
		records  []dnsmessage.Resource
		private  bool
		rcode    dnsmessage.RCode
		answers  []string
		allowed  []string
		upstream int
	}{
		{name: "allowed A", qname: "api.example.com.", typ: A, records: records[:3],
			answers: []string{"api.example.com 300 192.0.2.1", "api.example.com 300 192.0.2.2"},
			allowed: []string{"192.0.2.1", "192.0.2.2"}, upstream: 1},
		{name: "allowed AAAA", qname: "api.example.com.", typ: AAAA, records: records[:3],
			answers: []string{"api.example.com 300 2001:db8::1"}, allowed: []string{"2001:db8::1"}, upstream: 1},
		{name: "case and trailing dot", qname: "API.Example.COM.", typ: A, records: records[:1],
			answers: []string{"api.example.com 300 192.0.2.1"}, allowed: []string{"192.0.2.1"}, upstream: 1},
		{name: "other name", qname: "exfil-data.attacker.example.", typ: A, rcode: dnsmessage.RCodeNameError},
		{name: "subdomain of an egress host", qname: "x.api.example.com.", typ: A, rcode: dnsmessage.RCodeNameError},
		{name: "other type", qname: "api.example.com.", typ: TXT},
		{name: "CNAME to an egress host", qname: "cdn.example.com.", typ: A, records: records[3:5],
			answers: []string{"cdn.example.com 300 cname edge.example.com", "edge.example.com 300 192.0.2.9"},
			allowed: []string{"192.0.2.9"}, upstream: 1},
		{name: "CNAME out of the egress hosts", qname: "edge.example.com.", typ: A, records: records[5:],
			rcode: dnsmessage.RCodeRefused, upstream: 1},
		{name: "internal addresses dropped", qname: "api.example.com.", typ: A, records: []dnsmessage.Resource{
			aRR("api.example.com", "127.0.0.1"), aRR("api.example.com", "169.254.169.254"),
			aRR("api.example.com", "10.0.0.5"), aRR("api.example.com", "192.0.2.1"),
		}, answers: []string{"api.example.com 300 192.0.2.1"}, allowed: []string{"192.0.2.1"}, upstream: 1},
		{name: "private addresses allowed", qname: "api.example.com.", typ: A, private: true, records: []dnsmessage.Resource{
			aRR("api.example.com", "127.0.0.1"), aRR("api.example.com", "169.254.169.254"), aRR("api.example.com", "10.0.0.5"),
		}, answers: []string{"api.example.com 300 10.0.0.5"}, allowed: []string{"10.0.0.5"}, upstream: 1},
		{name: "metadata AAAA dropped", qname: "api.example.com.", typ: AAAA, private: true, records: []dnsmessage.Resource{
			aaaaRR("api.example.com", "fd00:ec2::254"),
		}, upstream: 1},
	} {
		t.Run(tt.name, func(t *testing.T) {
			f := newProxyFixture(tt.private, tt.records...)
			got := parse(t, f.proxy.answer(t.Context(), query(t, tt.qname, tt.typ, 0), true))
			if got.rcode != tt.rcode || !slices.Equal(got.answers, tt.answers) {
				t.Errorf("reply = %v %v, want %v %v", got.rcode, got.answers, tt.rcode, tt.answers)
			}
			var allowed []string
			for _, a := range f.allowed {
				allowed = append(allowed, a.String())
			}
			if !slices.Equal(allowed, tt.allowed) {
				t.Errorf("allowed %v, want %v", allowed, tt.allowed)
			}
			if f.upstream.queries != tt.upstream {
				t.Errorf("%d upstream queries, want %d", f.upstream.queries, tt.upstream)
			}
		})
	}
}

// An upstream answer may carry records for names the query did not ask
// about; only those of the queried name and its CNAME chain count.
func TestDNSProxyIgnoresOtherNames(t *testing.T) {
	f := newProxyFixture(false, aRR("other.example.com", "192.0.2.5"), aRR("api.example.com", "192.0.2.1"))
	got := parse(t, f.proxy.answer(t.Context(), query(t, "api.example.com.", dnsmessage.TypeA, 0), true))
	if !slices.Equal(got.answers, []string{"api.example.com 300 192.0.2.1"}) || fmt.Sprint(f.allowed) != "[192.0.2.1]" {
		t.Errorf("answers %v, allowed %v", got.answers, f.allowed)
	}
}

// The upstream query is for the egress host itself, lowercase and fully
// qualified, so no resolv.conf search domain applies to it, and the
// addresses are allowed for that host.
func TestDNSProxyQueriesUpstreamFullyQualified(t *testing.T) {
	f := newProxyFixture(false, aRR("api.example.com", "192.0.2.1"))
	parse(t, f.proxy.answer(t.Context(), query(t, "API.Example.com.", dnsmessage.TypeA, 0), true))
	if !slices.Equal(f.upstream.names, []string{"api.example.com."}) {
		t.Errorf("upstream queries = %q, want [api.example.com.]", f.upstream.names)
	}
	if !slices.Equal(f.hosts, []string{"api.example.com"}) {
		t.Errorf("allowed for hosts %q", f.hosts)
	}
}

// A host answering with more addresses than one host may hold gets the
// first maxAddrsPerHost allowed and answered.
func TestDNSProxyCapsAddressesPerHost(t *testing.T) {
	var records []dnsmessage.Resource
	for i := range maxAddrsPerHost + 36 {
		records = append(records, aRR("api.example.com", fmt.Sprintf("192.0.%d.%d", 2+i/250, 1+i%250)))
	}
	f := newProxyFixture(false, records...)
	got := parse(t, f.proxy.answer(t.Context(), query(t, "api.example.com.", dnsmessage.TypeA, 0), false))
	if len(got.answers) != maxAddrsPerHost || len(f.allowed) != maxAddrsPerHost {
		t.Errorf("%d answers and %d allowed, want %d", len(got.answers), len(f.allowed), maxAddrsPerHost)
	}
}

func TestDNSProxyCNAMELoop(t *testing.T) {
	f := newProxyFixture(false, cnameRR("api.example.com", "cdn.example.com"), cnameRR("cdn.example.com", "api.example.com"))
	if got := parse(t, f.proxy.answer(t.Context(), query(t, "api.example.com.", dnsmessage.TypeA, 0), true)); got.rcode != dnsmessage.RCodeRefused {
		t.Errorf("rcode = %v, want refused", got.rcode)
	}
}

func TestDNSProxyFailures(t *testing.T) {
	f := newProxyFixture(false, aRR("api.example.com", "192.0.2.1"))
	q := query(t, "api.example.com.", dnsmessage.TypeA, 0)

	f.upstream.rcode = dnsmessage.RCodeNameError
	if got := parse(t, f.proxy.answer(t.Context(), q, true)); got.rcode != dnsmessage.RCodeNameError || len(got.answers) > 0 {
		t.Errorf("upstream NXDOMAIN: %+v", got)
	}
	f.upstream.rcode = dnsmessage.RCodeSuccess
	f.upstream.err = errors.New("timeout")
	if got := parse(t, f.proxy.answer(t.Context(), q, true)); got.rcode != dnsmessage.RCodeServerFailure {
		t.Errorf("upstream error: %+v", got)
	}
	f.upstream.err = nil
	f.allowErr = errors.New("netlink: operation not permitted")
	if got := parse(t, f.proxy.answer(t.Context(), q, true)); got.rcode != dnsmessage.RCodeServerFailure || len(got.answers) > 0 {
		t.Errorf("allow error: %+v, want a server failure without the address", got)
	}
}

func TestDNSProxyRejectsMalformed(t *testing.T) {
	f := newProxyFixture(false, aRR("api.example.com", "192.0.2.1"))
	q := query(t, "api.example.com.", dnsmessage.TypeA, 0)

	if msg := f.proxy.answer(t.Context(), append(q, make([]byte, maxDNSQuery)...), true); msg != nil {
		t.Error("answered an oversized query")
	}
	if msg := f.proxy.answer(t.Context(), q[:5], true); msg != nil {
		t.Error("answered a truncated header")
	}
	resp := slices.Clone(q)
	resp[2] |= 0x80
	if msg := f.proxy.answer(t.Context(), resp, true); msg != nil {
		t.Error("answered a response")
	}

	for name, m := range map[string]dnsmessage.Message{
		"two questions": {Header: dnsmessage.Header{ID: 4242}, Questions: []dnsmessage.Question{
			{Name: dnsmessage.MustNewName("api.example.com."), Type: dnsmessage.TypeA, Class: dnsmessage.ClassINET},
			{Name: dnsmessage.MustNewName("cdn.example.com."), Type: dnsmessage.TypeA, Class: dnsmessage.ClassINET},
		}},
		"chaos class": {Header: dnsmessage.Header{ID: 4242}, Questions: []dnsmessage.Question{
			{Name: dnsmessage.MustNewName("api.example.com."), Type: dnsmessage.TypeA, Class: dnsmessage.ClassCHAOS},
		}},
		"update": {Header: dnsmessage.Header{ID: 4242, OpCode: 5}, Questions: []dnsmessage.Question{
			{Name: dnsmessage.MustNewName("api.example.com."), Type: dnsmessage.TypeA, Class: dnsmessage.ClassINET},
		}},
	} {
		b, err := m.Pack()
		if err != nil {
			t.Fatal(err)
		}
		if got := parse(t, f.proxy.answer(t.Context(), b, true)); got.rcode != dnsmessage.RCodeRefused {
			t.Errorf("%s: rcode %v, want refused", name, got.rcode)
		}
	}
	if f.upstream.queries != 0 {
		t.Errorf("%d upstream queries, want none", f.upstream.queries)
	}
}

func TestDNSProxyRateLimit(t *testing.T) {
	f := newProxyFixture(false, aRR("api.example.com", "192.0.2.1"))
	f.proxy.limiter = rate.NewLimiter(0, 2)
	var codes []dnsmessage.RCode
	for range 3 {
		codes = append(codes, parse(t, f.proxy.answer(t.Context(), query(t, "api.example.com.", dnsmessage.TypeA, 0), true)).rcode)
	}
	if want := []dnsmessage.RCode{dnsmessage.RCodeSuccess, dnsmessage.RCodeSuccess, dnsmessage.RCodeRefused}; !slices.Equal(codes, want) {
		t.Errorf("rcodes = %v, want %v", codes, want)
	}
}

func TestDNSProxyTruncatesUDP(t *testing.T) {
	var records []dnsmessage.Resource
	for i := range 40 {
		records = append(records, aRR("api.example.com", fmt.Sprintf("192.0.2.%d", i+1)))
	}
	f := newProxyFixture(false, records...)
	for _, tt := range []struct {
		name      string
		edns      uint16
		udp       bool
		truncated bool
	}{
		{"udp", 0, true, true},
		{"udp with edns", 1232, true, false},
		{"tcp", 0, false, false},
	} {
		got := parse(t, f.proxy.answer(t.Context(), query(t, "api.example.com.", dnsmessage.TypeA, tt.edns), tt.udp))
		if got.truncated != tt.truncated || (len(got.answers) == 0) != tt.truncated {
			t.Errorf("%s: truncated %v with %d answers, want truncated %v", tt.name, got.truncated, len(got.answers), tt.truncated)
		}
	}
}

// TestDNSProxyServes resolves through the proxy's sockets with Go's
// resolver, over UDP and TCP.
func TestDNSProxyServes(t *testing.T) {
	f := newProxyFixture(false, aRR("api.example.com", "192.0.2.1"), aaaaRR("api.example.com", "2001:db8::1"))
	lis, err := listenDNSProxy()
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(t.Context())
	defer cancel()
	lis.serve(ctx, f.proxy)
	server := fmt.Sprintf("127.0.0.1:%d", lis.port)
	for _, network := range []string{"udp", "tcp"} {
		r := &net.Resolver{PreferGo: true, Dial: func(ctx context.Context, _, _ string) (net.Conn, error) {
			return (&net.Dialer{}).DialContext(ctx, network, server)
		}}
		addrs, err := r.LookupNetIP(t.Context(), "ip", "api.example.com")
		slices.SortFunc(addrs, netip.Addr.Compare)
		if err != nil || fmt.Sprint(addrs) != "[192.0.2.1 2001:db8::1]" {
			t.Errorf("%s: lookup = %v, %v", network, addrs, err)
		}
		if _, err := r.LookupNetIP(t.Context(), "ip", "other.example.org"); err == nil || !strings.Contains(err.Error(), "no such host") {
			t.Errorf("%s: lookup of another name = %v, want no such host", network, err)
		}
	}
}

// TestUpstreamExchange queries a fake resolver that truncates over UDP,
// so the exchange retries over TCP.
func TestUpstreamExchange(t *testing.T) {
	udp, err := net.ListenUDP("udp4", &net.UDPAddr{IP: net.IPv4(127, 0, 0, 1)})
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = udp.Close() }()
	port := udp.LocalAddr().(*net.UDPAddr).Port
	tcp, err := net.Listen("tcp4", fmt.Sprintf("127.0.0.1:%d", port))
	if err != nil {
		t.Skipf("port %d taken for TCP: %v", port, err)
	}
	defer func() { _ = tcp.Close() }()

	respond := func(q []byte, truncated bool) []byte {
		var m dnsmessage.Message
		if err := m.Unpack(q); err != nil {
			t.Error(err)
			return nil
		}
		m.Response, m.Truncated = true, truncated
		if !truncated {
			m.Answers = []dnsmessage.Resource{aRR("api.example.com", "192.0.2.1")}
		}
		b, err := m.Pack()
		if err != nil {
			t.Error(err)
		}
		return b
	}
	go func() {
		buf := make([]byte, 512)
		for {
			n, from, err := udp.ReadFromUDPAddrPort(buf)
			if err != nil {
				return
			}
			_, _ = udp.WriteToUDPAddrPort(respond(buf[:n], true), from)
		}
	}()
	go func() {
		for {
			conn, err := tcp.Accept()
			if err != nil {
				return
			}
			var lb [2]byte
			if _, err := io.ReadFull(conn, lb[:]); err == nil {
				q := make([]byte, binary.BigEndian.Uint16(lb[:]))
				if _, err := io.ReadFull(conn, q); err == nil {
					r := respond(q, false)
					_, _ = conn.Write(append(binary.BigEndian.AppendUint16(nil, uint16(len(r))), r...))
				}
			}
			_ = conn.Close()
		}
	}()

	exchange := upstreamExchangeOn([]netip.AddrPort{netip.AddrPortFrom(netip.MustParseAddr("127.0.0.1"), uint16(port))})
	msg, err := exchange(t.Context(), dnsmessage.MustNewName("api.example.com."), dnsmessage.TypeA)
	if err != nil {
		t.Fatal(err)
	}
	if msg.Truncated || len(msg.Answers) != 1 {
		t.Errorf("reply = %+v, want the TCP answer", msg)
	}
}
