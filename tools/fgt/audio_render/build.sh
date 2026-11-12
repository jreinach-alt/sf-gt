#!/bin/sh
# Build fgt-render (the review renderer) against a clone of
# terrific-audio-driver at the vendored pin, 822164b.
#
#   tools/fgt/audio_render/build.sh <tad clone> <build dir>
#
# The crate is copied into <build dir> with the TAD_SRC placeholder in
# Cargo.toml replaced by the clone's absolute path, then built there, so the
# repository tree stays clean.  Prints the path of the binary.  Not part of
# the ROM build: the ROM embeds the checked-in export, never compiles Rust.
set -eu
[ $# -eq 2 ] || { echo "usage: $0 <tad clone> <build dir>" >&2; exit 2; }
tad=$(cd "$1" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$2/src"
out=$(cd "$2" && pwd)
sed "s#TAD_SRC#$tad#g" "$here/Cargo.toml" > "$out/Cargo.toml"
cp "$here/src/main.rs" "$out/src/main.rs"
cargo build --release --manifest-path "$out/Cargo.toml" >&2
echo "$out/target/release/fgt-render"
