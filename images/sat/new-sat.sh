#!/usr/bin/env bash
# Usage: new-sat.sh <sat-name> [connector]
#
# Writes sats/<sat-name>/sat.yaml for the connector named connector-<connector>
# (default: the sat name). `make image-<sat-name>` then lists the connector's
# capabilities in it.
set -euo pipefail

name=$1
connector=${2:-$name}
connector=connector-${connector#connector-}

if [[ ! $name =~ ^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$ ]]; then
	echo "sat name $name is not a lowercase DNS label" >&2
	exit 2
fi

shopt -s nullglob
dirs=(connectors/*/"$connector")
if ((${#dirs[@]} != 1)); then
	echo "found ${#dirs[@]} connectors named $connector under connectors/; pass CONNECTOR=<name>, e.g. CONNECTOR=google-drive" >&2
	exit 2
fi
svc=$(basename "$(dirname "${dirs[0]}")")
provider=${connector#connector-}
provider=${provider//-/_}

mkdir -p "sats/$name"
cat >"sats/$name/sat.yaml" <<EOF
name: $name
version: 0.1.0
description: >-
  TODO: what this sat lets an agent do, and what it cannot.

connector:
  svc: $svc
  name: $connector
  provider: $provider
  image: ghcr.io/clawband/$connector

# Uncomment the capabilities this sat exposes; anything not listed is denied.
# The effects are guessed from the names, so check each one. Pins narrow the
# arguments a call may use; see sats/github-issues/sat.yaml.
capabilities:
  # @capabilities@

credentials:
  # - kind: oauth2        # or api_key, which takes no scopes
  #   provider: google
  #   scopes: []

egress:
  # - api.example.com

limits:
  ratePerMinute: 60
  memory: 256Mi
  cpu: 500m
EOF
echo "wrote sats/$name/sat.yaml for ${dirs[0]}" >&2
