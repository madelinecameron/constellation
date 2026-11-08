// Package webhooks provides HMAC signature verification for inbound webhooks.
//
// All comparisons use hmac.Equal to avoid timing attacks. Use the
// provider-specific helpers when available — they handle the quirks of each
// provider's signature scheme — and fall back to VerifyHMAC for ad-hoc cases.
package webhooks

import (
	"crypto/hmac"
	"crypto/sha1"
	"crypto/sha256"
	"crypto/sha512"
	"encoding/hex"
	"hash"
	"strconv"
	"strings"
	"time"
)

// Algorithm identifies the hash function for HMAC.
type Algorithm int

const (
	SHA256 Algorithm = iota
	SHA512
	SHA1
)

func (a Algorithm) hasher() func() hash.Hash {
	switch a {
	case SHA512:
		return sha512.New
	case SHA1:
		return sha1.New
	default:
		return sha256.New
	}
}

// ComputeHMAC returns the lowercase hex HMAC of body keyed by secret.
func ComputeHMAC(secret, body []byte, algo Algorithm) string {
	h := hmac.New(algo.hasher(), secret)
	h.Write(body)
	return hex.EncodeToString(h.Sum(nil))
}

// VerifyHMAC verifies a hex HMAC signature in constant time.
//
// If the signature header is prefixed (e.g. "sha256=abcd..."), pass the prefix
// so it gets stripped before comparison.
func VerifyHMAC(secret, body []byte, signature, prefix string, algo Algorithm) bool {
	if signature == "" {
		return false
	}
	if prefix != "" && strings.HasPrefix(signature, prefix) {
		signature = signature[len(prefix):]
	}
	expected := ComputeHMAC(secret, body, algo)
	return hmac.Equal([]byte(expected), []byte(strings.ToLower(signature)))
}

// VerifyGitHub verifies a GitHub webhook signature from the X-Hub-Signature-256
// header (form: "sha256=<hex>"). The prefix is required — GitHub always sends
// it; refusing bare hex prevents accidentally accepting a downgraded scheme.
func VerifyGitHub(secret, body []byte, signatureHeader string) bool {
	if !strings.HasPrefix(signatureHeader, "sha256=") {
		return false
	}
	return VerifyHMAC(secret, body, signatureHeader, "sha256=", SHA256)
}

// VerifyStripe verifies a Stripe webhook from the Stripe-Signature header
// (form: "t=<unix_ts>,v1=<hex>,..."). The signed payload is "<unix_ts>.<body>".
// Tolerance defaults to 5 minutes when zero.
func VerifyStripe(secret, body []byte, signatureHeader string, tolerance time.Duration) bool {
	if signatureHeader == "" {
		return false
	}
	if tolerance == 0 {
		tolerance = 5 * time.Minute
	}

	parts := map[string]string{}
	for _, piece := range strings.Split(signatureHeader, ",") {
		kv := strings.SplitN(strings.TrimSpace(piece), "=", 2)
		if len(kv) != 2 {
			continue
		}
		if _, ok := parts[kv[0]]; !ok {
			parts[kv[0]] = kv[1]
		}
	}

	tsStr, ok := parts["t"]
	if !ok {
		return false
	}
	sig, ok := parts["v1"]
	if !ok {
		return false
	}
	ts, err := strconv.ParseInt(tsStr, 10, 64)
	if err != nil {
		return false
	}
	if abs(time.Now().Unix()-ts) > int64(tolerance.Seconds()) {
		return false
	}
	payload := append([]byte(tsStr+"."), body...)
	expected := ComputeHMAC(secret, payload, SHA256)
	return hmac.Equal([]byte(expected), []byte(sig))
}

// VerifySlack verifies a Slack webhook signature.
//
// Slack sends:
//   - X-Slack-Request-Timestamp -> pass as `timestamp` (unix seconds, as string)
//   - X-Slack-Signature ("v0=<hex>") -> pass as `signatureHeader`
//
// The signed string is "v0:<timestamp>:<raw body>". Tolerance defaults to 5 minutes.
func VerifySlack(signingSecret, body []byte, timestamp, signatureHeader string, tolerance time.Duration) bool {
	if signatureHeader == "" {
		return false
	}
	if tolerance == 0 {
		tolerance = 5 * time.Minute
	}
	ts, err := strconv.ParseInt(timestamp, 10, 64)
	if err != nil {
		return false
	}
	if abs(time.Now().Unix()-ts) > int64(tolerance.Seconds()) {
		return false
	}
	base := append([]byte("v0:"+timestamp+":"), body...)
	expected := "v0=" + ComputeHMAC(signingSecret, base, SHA256)
	return hmac.Equal([]byte(expected), []byte(signatureHeader))
}

func abs(n int64) int64 {
	if n < 0 {
		return -n
	}
	return n
}
