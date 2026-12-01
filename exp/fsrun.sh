#!/usr/bin/env bash
# Run a command on the shared server fs inside nix-workstation. Everything it writes stays under
# /data/lawhy (admin rule: / , the home directory and /tmp share the system disk).
# usage: fsrun.sh "<command>"   (runs in /data/lawhy/dft/exp)
export D=/data/lawhy/dft
exec ~/.local/bin/nix-workstation --command bash -c '
  export TMPDIR=$D/.tmp TMP=$D/.tmp TEMP=$D/.tmp TEMPDIR=$D/.tmp
  export XDG_CACHE_HOME=$D/.cache CARGO_HOME=$D/.cargo
  export PATH=$D/tools/quaigh/target/release:$PATH PYTHONDONTWRITEBYTECODE=1
  cd $D/exp && eval "$0"' "$1"
