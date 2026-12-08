"""Shared type names for the netlist, partition and fault-simulation scripts.

These are plain aliases: they document what a str, int or tuple means, and let a type checker
(pyright, see pyrightconfig.json) catch a mix-up, but change nothing at run time.
"""
from typing import Any, Union

Net = str
"""A net name in a .bench netlist. A gate is named after the net it drives, so a gate name is a Net too."""

GateType = str
"""Upper-case gate type as in .bench: AND, NAND, OR, NOR, XOR, XNOR, NOT, BUFF, VDD, GND."""

Gate = tuple[GateType, list[Net]]
"""(type, input nets). Constants are ("VDD", []) and ("GND", [])."""

Gates = dict[Net, Gate]
"""Output net -> gate. Insertion order is the file order, which partition files rely on."""

Bench = tuple[list[Net], list[Net], Gates]
"""What parse_bench returns: (inputs, outputs, gates)."""

DieId = int
"""0 or 1."""

Partition = dict[str, Any]
"""Net or gate -> DieId, plus one special key "__outdie__" -> dict[Net, DieId] giving the die of
each pseudo output's flip-flop (read_partition). Typed loosely because of that extra key."""

Mask = int
"""Bit p is set for pattern p. Python ints are unbounded, so one Mask covers any number of patterns."""

Val = tuple[Mask, Mask]
"""Three-valued, bit-parallel net value (one, zero): the patterns where the net is 1, and where it
is 0. A bit clear in both is X."""

StuckAt = int
"""0 or 1, the value a fault forces."""

StemFault = tuple[Net, StuckAt]
"""(net, value): the net itself stuck."""

BranchFault = tuple[Net, int, StuckAt]
"""(gate, input pin index, value): one fan-out branch stuck, the other branches of the net intact."""

Fault = Union[StemFault, BranchFault]
"""Tell the two apart by length: 2 for a stem, 3 for a branch."""

Cone = set[int]
"""Topological positions (SparseDie.idx) of the die gates in a fan-in or fan-out cone."""

Witness = tuple[Net, ...]
"""Up to two observation points a node reaches (SparseDie.select_observed)."""
