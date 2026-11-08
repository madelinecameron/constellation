// Package scrub provides helpers to strip credential-like fields from
// upstream responses before they reach an agent. The threat is privilege
// escalation: an agent granted a narrow capability shouldn't be able to
// read back the user's own API token or a sibling secret and then act
// outside the gateway with it.
//
// The rule for what to scrub lives in
// specs/connector-response-scrubbing.md — this package only provides the
// spelling so reviewers can grep "scrub." to find every redaction site.
package scrub

import "fmt"

// Drop returns a shallow copy of payload with the named keys removed.
// Operates only on map[string]any — other shapes pass through unchanged
// so callers can pipe lists / nils without special-casing.
func Drop(payload map[string]any, keys ...string) map[string]any {
	if payload == nil {
		return nil
	}
	drop := make(map[string]struct{}, len(keys))
	for _, k := range keys {
		drop[k] = struct{}{}
	}
	out := make(map[string]any, len(payload))
	for k, v := range payload {
		if _, skip := drop[k]; skip {
			continue
		}
		out[k] = v
	}
	return out
}

// Mask returns a shallow copy of payload with the named key replaced by
// a masked suffix. Use when the agent legitimately needs to recognize a
// value (e.g. to correlate which key was used) but must not be able to
// reuse it. For pure removal prefer Drop.
func Mask(payload map[string]any, key string, showLast int) map[string]any {
	if payload == nil {
		return nil
	}
	out := make(map[string]any, len(payload))
	for k, v := range payload {
		out[k] = v
	}
	v, ok := out[key]
	if !ok {
		return out
	}
	s, isStr := v.(string)
	if !isStr || len(s) <= showLast {
		out[key] = "***"
		return out
	}
	out[key] = fmt.Sprintf("***%s", s[len(s)-showLast:])
	return out
}
