#!/bin/bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; cd "$HERE/.."
mkdir -p bin; CGO_ENABLED=0 go build -o bin/go-registry ./cmd/registry; echo "built bin/go-registry"
