#!/usr/bin/env bash
# Usage: list-capabilities.sh <image> <sat.yaml>
#
# Replaces the "# @capabilities@" line new-sat.sh writes with every capability
# the connector in <image> declares, commented out, and sets connector.provider
# to the provider they declare. Does nothing if the line is gone.
set -euo pipefail

image=$1
manifest=$2

grep -q '^  # @capabilities@$' "$manifest" || exit 0

caps=$(docker run --rm --network none --entrypoint python "$image" main.py --print-capabilities)

prefix='[Destructive — confirm with user before invoking] '
listing=$(jq -r --arg p "$prefix" '
	.capabilities | sort_by(.capabilityId)[] |
	(.description // "") as $raw |
	(if ($raw | startswith($p)) then "destructive"
	 elif (.capabilityId | test("\\.(get|list|search|read|query|find|fetch|download|export|describe|count)(_|$)")) then "read"
	 else "write" end) as $effect |
	"  # - name: \(.capabilityId)",
	"  #   effect: \($effect)",
	"  #   # \($raw | ltrimstr($p) | gsub("\\s+"; " ") | .[0:110])",
	(if (.requiredScopes // [] | length) > 0 then "  #   # scopes: \(.requiredScopes | join(" "))" else empty end)
' <<<"$caps")
provider=$(jq -r '[.capabilities[].provider | select(. != "")] | unique | if length == 1 then .[0] else "" end' <<<"$caps")

tmp=$(mktemp "$manifest.XXXXXX")
LISTING=$listing PROVIDER=$provider awk '
	$0 == "  # @capabilities@" { print ENVIRON["LISTING"]; next }
	ENVIRON["PROVIDER"] != "" && /^  provider: / && !done { print "  provider: " ENVIRON["PROVIDER"]; done = 1; next }
	{ print }
' "$manifest" >"$tmp"
mv "$tmp" "$manifest"
echo "listed $(jq '.capabilities | length' <<<"$caps") capabilities in $manifest; uncomment the ones to expose" >&2
