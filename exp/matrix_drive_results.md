# Control matrix: matrix bits that drive the TG injectors (stuck-at, 2026-12-16)

The observation matrix (`matrix_results.md`) reads tapped nets through 2T read ports. Here the same grid also
*drives* inbound nets: each control bit stores a value that drives the data input of one TG injector (TG on during
pre-bond test). Per pattern: write all rows (row line = write word line, data on write bitlines) -> capture -> read
all rows (the same row lines select the read ports). Stuck-at only; at-speed is parked.

## Cells (sky130, `layout/`)

| | Static 6T (`s6t.*`) | Dynamic 3T (`d3t.*`) |
|---|---|---|
| Circuit | cross-coupled inverters + 2 access NMOS to WBL / WBLB; Q drives the TG | access NMOS charges node S = gate of an inverter; the inverter drives the TG |
| Layout | 5 sites, 6.26 um2, **1.67 GE**; DRC clean apart from the tap / latch-up rules every library cell fails alone; extraction: 6 transistors, correct cross-coupling | 5 sites, 6.26 um2, **1.67 GE** (a mirrored 2-bit cell would be about 1.33 GE, not drawn); DRC clean likewise; extraction: 3 transistors |

A bare charge node driving the TG directly was rejected: through the on TG it would share its charge with the net
(5 fF pad + receiver gate), so the stored value would not survive; the inverter isolates it.

## SPICE, 64-cell column (`spice/matrix_drive.py`, raw `spice/matrix_drive_raw.txt`)

Write bitlines 100 fF; selected cell drives a TG into a 5 fF net with a nand2_1 receiver.

| | tt 27 C | ss 27 C | ff 85 C |
|---|---|---|---|
| Static: write (row rise to TG net crossing 0.9 V) | 91 ps | 126 ps | 77 ps |
| Static: read-phase disturb (row raised, write bitlines precharged high and floating), stored 0 peaks at | 0.29 V, holds | 0.28 V, holds | 0.32 V, holds |
| Dynamic: write a 1 | 337 ps, S = 1.13 V | 1,326 ps, S = 1.02 V | 144 ps, S = 1.27 V |
| Dynamic: read-phase disturb, stored 1 | holds | holds | holds |
| Dynamic: read-phase disturb, stored 0 | **corrupted (S -> 1.11 V)** | **corrupted (1.00 V)** | **corrupted (1.26 V)** |
| Dynamic: hold 10 us, stored 1 (row off, bitline at 0) | S 1.79 V | - | S 1.68 V |

- **Static 6T works** with the row line shared between write and read: writes in 77-126 ps, and a read-phase row
  raise disturbs a stored 0 by at most 0.32 V (SRAM-style read stability).
- **Dynamic 3T fails with a shared row line**: raising its row in the read phase connects S to the write bitline and
  overwrites a stored 0. It also writes a weak 1 (1.0-1.3 V, an NMOS threshold drop) and is slow at ss (1.3 ns). Hold
  is not the problem (10 us at ff 85 C droops 0.12 V). Making it work needs a separate write word line per row (one
  more row track and row driver) or a full pass gate (complementary row lines), which removes its area advantage,
  and at this cell size it has none (both 5 sites). **Static 6T is the choice.**
- Noise from the TG net: during pre-bond test the net is driven by the bit itself; post-bond the TG is off and the
  storage sees only the off-TG coupling. Not simulated further.

## Cost on 24 dies (`drive_cost.py` -> `drive_cost.jsonl`, static bit 1.67 GE)

Matrix observation on (same taps as today); control: TG 0.75 GE per inbound net plus, per variant, the control
cells. Write periphery: 9 GE per write column (column-data scan flip-flop 7 + two bitline drivers); rows shared
with the read matrix (at most 64).

| Variant (control) | GE per signal | % logic at the target | Coverage |
|---|---|---|---|
| Today: sharing onto existing scan cells, 2,957 dedicated scan cells (7 GE) | 1.236 | 12.4 % | today's |
| **A: the dedicated control cells become matrix bits (sharing kept)** | **1.104 (-11 %)** | **11.0 %** | today's (same control assignment) |
| C, share within 50 um, the rest as bits | 1.155 (-7 %) | 11.6 % | today's (sharing loses no coverage, `locality_results.md`) |
| C, share within 20 um | 1.255 (+2 %) | 12.6 % | today's |
| C, share within 10 um | 1.406 (+14 %) | 14.1 % | today's |
| B: one bit per inbound net, no sharing (no sharing wires) | 2.801 (+127 %) | 28.0 % | graded on 24 dies (`run_ctlown_fs.sh`, `ceil_res/own_vs_ceiling.jsonl`): -0.10 .. +0.00 points vs today, median -0.01; no die better |

- **A is the win**: 11.0 % of logic at the target with today's coverage. C at 50 um keeps sharing wires short (<= 50
  um) for 11.6 %. B is too expensive (105,368 bits at 1.67 GE) and buys no coverage: fully independent control
  of every inbound net changes coverage by -0.10 .. +0.00 points, confirming that disjoint-cone sharing loses
  nothing.
- Test time: per pattern, R row writes (R <= 64) and, for each row, its write columns' data loaded (W chains of the
  column-data scan flip-flops). With 8 chains, A adds R write cycles; it exceeds the scan shift only on aes d1 (22 vs
  14 cycles) and jpeg d1 (64 vs 58), as for the read matrix. B adds up to 896 cycles (jpeg d1) against a 58-cycle
  shift: test time dominated by the write phase.

## Prior art

Not new as an idea: **random-access scan** (Ando 1980 and later) makes scan cells individually addressable for
writing and reading; US 5,528,600 / 5,614,818 ("Testability circuits for logic arrays") address modules in rows and
columns to present data to test inputs; CrossCheck (Swan et al., ITC 1989) mentions signal injection through its
grid. Ours: a write-capable bit on a shared read/write grid driving off-path TG injectors for pre-bond control of
cross-die nets, with measured cell, SPICE and cost.
