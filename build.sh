#!/usr/bin/env bash
# Usage: bash build.sh /path/to/gpui old
set -euo pipefail
out=$(cd "$(dirname "$0")" && pwd)
cd "$1"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/target}"
export CARGO_PROFILE_RELEASE_LTO=off CARGO_PROFILE_RELEASE_DEBUG=0
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16 CARGO_INCREMENTAL=0
cargo tree --locked -p gpui -e normal,build,features --features bench-support >"$out/$2.features"
if grep 'feature "test-support"' "$out/$2.features"; then
    echo "Unexpected test-support dependency" >&2
    exit 1
fi
cargo build --locked --release -p gpui --features bench-support --lib
python3 "$out/link.py" "$2"
