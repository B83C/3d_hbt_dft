# Matrix (2T read-port) observation instead of XOR taps (2026-12-15)

Stuck-at observation only. Each tapped outbound net drives the gate of a 2T read port (as an 8T-SRAM read
port): M1 gate = tapped net, M2 gate = row select (RWL), in series from the column bitline (RBL) to ground. A column
has a precharge PMOS, a weak keeper and a sense inverter feeding a MISR bit (or a capture flip-flop); rows are
selected one-hot by a shift register. After each capture the scan state is held and the R rows are read in turn,
C column bits per read into a C-bit MISR. Every tap is observed every pattern, so coverage equals XOR-tree
observation of the same taps, less MISR aliasing (about 2^-C). No ATPG restriction is needed.

A 1T crosspoint (net on the gate, row and column on source and drain) was rejected: it has sneak paths (column j
-> a tap that is on in an unselected row -> column k -> the selected row), so a read depends on other taps.

## Circuit (sky130, `spice/matrix_read.py`, raw `spice/matrix_read_raw.txt`)

| | tt 27 C | ss 27 C | ff 85 C |
|---|---|---|---|
| Delay added to a functional cross-die net by one read-port gate (TG injector for comparison) | +1.9 ps (+2.1) | +2.8 ps (+3.3) | - |
| Read time, 64-cell column (RWL rise to sense output) | 1.36 ns | 2.05 ns | 1.10 ns |
| Read time, 128-cell column | 1.54 ns | 2.33 ns | 1.24 ns |
| Read 0 with every other cell's net at 1 (worst leakage), bitline after 50 ns, 64 and 128 cells | >= 1.7999 V | >= 1.7999 V | >= 1.7999 V |

Bitline wire 100 fF (500 um at 0.2 fF/um), precharge PMOS W 1.0, keeper W/L 0.42/1.0, sense inv_1, read ports W/L
0.42/0.15 with the drawn junctions. Leakage is negligible (under 0.2 mV droop over 50 ns at ff 85 C); taller
columns are likely fine but only 64 and 128 were simulated, so the cost model caps columns at 128 cells.

## Cell (`layout/rp2.*`, `gen_rp2.py`)

Two taps per cell sharing a ground contact (RBLa - RWLa - NETa - GND - NETb - RWLb - RBLb on one diffusion), 5 sites,
6.26 um2: **3.13 um2 = 0.83 GE per tap** against 2.34 GE for the xor2_1 leaf. DRC clean apart from the tap and
latch-up rules every library cell fails on its own; extraction gives two series chains with the right gates. The
upper (n-well) half of the row is empty; a denser variant could use it for PMOS read ports on low-precharged
bitlines (not drawn).

## Denser cell with PMOS ports (not pursued)

Idea: put PMOS read ports in the empty n-well half on bitlines precharged low, about 4 taps per 5 sites. Two findings
(`spice/matrix_read.py pmos`, raw `spice/matrix_read_p_raw.txt`):
- **Geometry.** The PMOS strip's four gate lines and contact pads would share the row's middle with the NMOS strip's:
  a 54-unit pad on an 84-86-unit gate pitch needs two staggered heights per strip, and poly contacts must stay
  0.235 um from p-diffusion, which leaves no room for a second pad set in a 2.72 um row. The best arrangement is the
  PMOS strip beside the NMOS one: 4 taps in 9 sites, 0.75 GE per tap instead of 0.83 (-10 %). Not drawn.
- **Speed.** 64-cell column, minimum PMOS ports (W/L 0.42/0.15, two in series), NMOS precharge to ground and weak
  NMOS keeper: holding a 0 is fine at all corners, but reading a 1 does not complete within 6.75 ns at tt or ss and
  takes 4.6 ns at ff 85 C (NMOS ports: 1.1-2.1 ns). A weaker keeper (L 2 um) gives 5.5 ns at tt and still no read
  at ss within the window. Wider PMOS ports would fix the speed but eat the area gain.

## Cost on 24 dies (single area model: `area_model.py` -> `am64.jsonl`, `am128.jsonl`)

Per tap 0.83 GE (drawn cell). Periphery from sky130 cells: per column 11.34 GE (sense inv_1 1.0, precharge +
keeper about 1.0, MISR bit = sdfxtp_1 7.0 + xor2_1 2.34), per row 7.34 GE (row shift-register bit dfxtp_1 5.34 +
buf_4 row driver 2.0); grid R x C >= taps, R <= the column height (64 cells by default for slow-corner margin,
2.05 vs 2.33 ns; 128 as a variant), C chosen to minimise cost. Observation needs no dedicated scan cells; control
does (2,957 cells, 0.18 GE per signal). The model recomputes each die's taps and dedicated cells and checks them
against the stuck-at run: equal on all 24 dies.

| Pooled over 24 dies (113,504 signals) | Taps | GE per signal, 64-cell columns | 128-cell | % logic | Stuck-at test coverage (relative, graded) |
|---|---|---|---|---|---|
| XOR taps at the per-die budget (today) | 32,197 | 1.589 | - | 15.9 % | 97.56-99.55 %, median 98.08 % |
| (a) Matrix, same taps | 32,197 | **1.236 (-22 %)** | 1.232 | 12.4 % | **identical to today** (same tap set on every die) |
| (b) Matrix, every rule 1 + 2 tap (no budget) | 68,376 | **1.572 (-1 %)** | 1.552 | 15.7 % | **99.88-100 %, median 99.99 %** (tap set equals the flip-flop-rule runs') |

Coverage checks: (a) uses the per-die tap sets of today's runs (taps equal on all dies), so its coverage is today's
XOR coverage; (b) uses exactly the taps the flip-flop-rule runs observed (equal on all dies), whose coverage was
graded against the undivided design. Both less MISR aliasing (about 2^-C per pattern).

So the matrix either cuts the stuck-at area by about a fifth at the same coverage, or reaches essentially full
stuck-at coverage at today's area; the tap budget (rule 3) is then not needed.

**Stuck-at only.** The matrix readout is static: rows are read after the capture, so it cannot sample a net at the
capture edge and does not observe transition (launch-on-capture) faults. At-speed observation stays on XOR taps
and scan cells (`tf_res/o3d/README.md`).

## Prior art and novelty

- **CrossCheck** (Swan, Trivedi and Wharton, "Crosscheck - A Practical Solution for ASIC Testability", ITC 1989,
  paper 39.2, Crosscheck Technology Inc.; `prebond-papers/22-*`, read in full; related: Gheewala, DAC 1989, doi
  10.1145/74382.74509, abstract only). A grid of probe (row) and sense (column) lines is built into the gate-array
  base; every cell node gets "a very small transistor" whose gate is the probe line and which passes the node's
  value onto the sense line when the row is selected. Readout selects probe lines one at a time, loads the sense
  values into a signature register and clocks it. Taps on every cell node, about 10 % area on gate arrays, and
  claimed no performance overhead. **The grid, the row-by-row readout and the signature compaction are CrossCheck's.**
- Our differences:
  1. **Node-on-gate 2T read port.** CrossCheck puts the node on the source/drain of its pass transistor, so when
     probed the node sees diffusion load and charge sharing with the sense line. Ours puts the node only on a gate
     (as an 8T-SRAM read port): no charge sharing, isolated from the bitline; measured +1.9 ps (tt) / +2.8 ps (ss)
     per tapped net.
  2. **Selective taps.** Only cross-die outbound nets, and only the sink-most ones (rule 1), not every cell node.
  3. **Pre-bond 3D use with measured cost**: drawn cell (0.83 GE per tap), periphery, and GE per cross-die signal
     on 24 dies, against XOR-tree taps.
- About 60 papers cite CrossCheck (mostly 1990-1995, e.g. matrix-based delay testing, ITC 1993; probe-point
  insertion for at-speed test, VTS 1992). No 3D or pre-bond use of matrix observation turned up (web and OpenAlex).
  Honest claim: the circuit concept and readout flow are not new; the read-port choice, the rule-1 tap selection
  and the pre-bond application with measured cost are.
