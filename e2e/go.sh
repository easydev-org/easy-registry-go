#!/bin/bash
# Real `go` CLI e2e: pull a module through the single-protocol go-proxy registry,
# assert the CAS grew (cached) and the module downloaded.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BIN="${REGISTRY_BIN:-$HERE/../bin/go-registry}"
BASE="${BASE:-http://127.0.0.1:18080}"
DATA="$(mktemp -d)"; W="$(mktemp -d)"
trap 'kill ${REG:-0} 2>/dev/null; rm -rf "$DATA" "$W"' EXIT
"$BIN" -listen "${BASE#http://}" -data "$DATA" -self-base "$BASE" -upstream-proxy "${HTTPS_PROXY:-}" >/tmp/go-e2e.log 2>&1 &
REG=$!
for i in $(seq 1 30); do curl -sf "$BASE/healthz" >/dev/null 2>&1 && break; sleep 0.5; done
cd "$W"
export GOPROXY="$BASE/artifacts/go" GOSUMDB=off GOMODCACHE="$W/mc"
before=$(find "$DATA/blobs" -type f 2>/dev/null | wc -l)
timeout 90 go mod download rsc.io/quote@v1.5.2 2>&1 | tail -3
after=$(find "$DATA/blobs" -type f 2>/dev/null | wc -l)
[ "$after" -gt "$before" ] && echo "go OK (cas $before->$after)" || { echo "go FAIL (cas $before->$after)"; exit 1; }
