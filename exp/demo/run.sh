#!/usr/bin/env bash
# Build both Quaigh versions once, run the walkthrough, and open the page.
# usage: ./run.sh [--real] [--no-build] [--no-open]
#   --real      also compare the old and corrected converter on ibex die 1 (needs the local data files)
#   --no-build  skip building Quaigh; steps 7 and 8 are skipped if it is missing
set -eu
cd "$(dirname "$0")"
ROOT=$(cd ../.. && pwd); BIN=$ROOT/tools/demo-bin; SRC=$ROOT/tools/quaigh; BUILD=1; OPEN=1; ARGS=()
for a in "$@"; do case $a in --no-build) BUILD=0;; --no-open) OPEN=0;; --real) ARGS+=(--real);; *) echo "unknown option $a"; exit 2;; esac; done
STOCK=5b47ca6   # upstream commit our fork starts from
if [ $BUILD = 1 ]; then
  mkdir -p "$BIN"
  [ -d "$SRC/.git" ] || git clone -q -b x-support https://github.com/B83C/quaigh "$SRC"
  build() { # name, source folder
    echo "building $1 Quaigh (the first build takes a few minutes)..."
    # One target folder per version: with a shared one, cargo reuses the first build for both
    CARGO_TARGET_DIR=$BIN/target-$1 nice cargo build --release -j "${JOBS:-2}" --quiet --manifest-path "$2/Cargo.toml" 2> "$BIN/build-$1.log" \
      || { echo "build failed:"; tail -15 "$BIN/build-$1.log"; exit 1; }
    cp "$BIN/target-$1/release/quaigh" "$BIN/quaigh-$1"
  }
  [ -x "$BIN/quaigh-stock" ] || { rm -rf "$BIN/stock-src"; mkdir "$BIN/stock-src"; git -C "$SRC" archive $STOCK | tar x -C "$BIN/stock-src"; build stock "$BIN/stock-src"; }
  build fixed "$SRC"
  has_x() { "$BIN/quaigh-$1" atpg --help | grep -c -- --x-inputs || true; }
  [ "$(has_x stock)" = 0 ] && [ "$(has_x fixed)" != 0 ] || { echo "wrong Quaigh builds: delete $BIN and retry"; exit 1; }
fi
python3 -I walkthrough.py --stock "$BIN/quaigh-stock" --fixed "$BIN/quaigh-fixed" ${ARGS[@]+"${ARGS[@]}"}
if [ $OPEN = 1 ] && command -v xdg-open >/dev/null; then xdg-open out/index.html >/dev/null 2>&1 & fi
