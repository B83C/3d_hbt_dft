#!/usr/bin/env bash
# Run a command on fs outside proot, with the Quaigh build's own libraries. nix-workstation runs
# everything in a shell through one proot process, which parallel jobs have to share. Nix is only
# needed to build. All files stay under /data/lawhy. usage: fsnative.sh "<command>"
export D=/data/lawhy/dft
export TMPDIR=$D/.tmp TMP=$D/.tmp TEMP=$D/.tmp TEMPDIR=$D/.tmp XDG_CACHE_HOME=$D/.cache
export PATH=$D/native:$PATH PYTHONDONTWRITEBYTECODE=1
cd $D/exp && eval "$1"
