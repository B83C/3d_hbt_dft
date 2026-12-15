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

## Cost on 24 dies (`matrix_cost.py`, `matrix_cost.txt`)

Per tap 0.83 GE; periphery about 11 GE per column (precharge, keeper, sense inverter, MISR bit) and 7 GE per row
(shift-register bit and row buffer), grid R x C >= taps with R <= 128 and C chosen to minimise periphery. With a
matrix, observation needs no dedicated scan cells (only control does).

| Pooled over 24 dies | Taps | GE per signal | Stuck-at test coverage (relative) |
|---|---|---|---|
| XOR taps at the per-die budget (as now) | 32,197 | 1.58 | 97.5-99.6 % |
| Matrix, same taps | 32,197 | **1.23 (-22 %)**, periphery 0.11 | same |
| Matrix, full rule 1 + 2 set (no budget) | about 70,000 | **1.55** (about the XOR figure), periphery 0.17 | **99.9-100 % on every die** |

So the matrix either cuts area by about a fifth at the same coverage, or reaches essentially full stuck-at
coverage at today's area: the tap budget (rule 3) stops being needed. In % of logic at the target (5 M gates,
500 k signals): about 12.3 % at the budget, 15.5 % with the full rule-1 set (from 15.8 % for XOR in this
accounting; the headline 16.3 % counts observation cells from the stuck-at runs, which this script estimates as
total minus control cells).

## Test time and wiring

- Rows per pattern: 21-128 row reads (about 2.5 ns each at ss), against a scan shift of flops / chains cycles per
  pattern. Small for most dies (1-128 k flip-flops); significant only where a die has few flip-flops (jpeg d1: 17
  flip-flops, 100 rows; aes d1: 209, 24).
- Wiring: R row lines across the die width and C column lines across its height: 5-670 mm per die (bp_quad 670 mm
  on a 2.5 mm die), 2-15 % of one metal layer's tracks (jpeg d1 15 %). Stubs from each tap to its row and column
  and the routed cost are not modelled.

## Prior art and novelty

- **CrossCheck** (Gheewala, DAC 1989, doi 10.1145/74382.74509; also ITC 1989, CompCon 1990, ATS 1992): test points
  designed into library cells, read through an on-chip grid of orthogonal probe and sense lines, so ATPG reduces to
  "providing control only". That is the same idea in 2D, about 35 years old. About 60 citing papers (mostly
  1990-1995), e.g. matrix-based delay testing (ITC 1993) and probe-point insertion for at-speed test (VTS 1992).
  We have not read the full CrossCheck paper: from the abstract its test points connect cell nodes to sense lines
  (analogue measurement too); a gate-isolated 2T read port that only loads the net is our choice, not checked
  against their circuit.
- No 3D or pre-bond use of matrix observation turned up (web and OpenAlex searches). Honest claim: applying
  CrossCheck-style matrix readout to pre-bond observation of cross-die nets, with the read port and costs measured
  here, is new as far as we found; the circuit idea itself is not.
