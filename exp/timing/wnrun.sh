#!/usr/bin/env bash
# Run a command inside the Difetto/LibreLane Nix shell on wn, from ~/research/dft/exp/timing.
cd ~/git/difetto && exec nix develop --command bash -c "cd ~/research/dft/exp/timing && $*" 2>&1 | grep -v -E '^(unpacking|warning: )'
