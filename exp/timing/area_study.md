# Area of pre-bond DFT per cross-die signal (sky130_fd_sc_hd)

Every cross-die signal needs one control element on the receiving die and one observation element on
the sending die. Sharing scan cells (paper 11, q signals per cell) saves flip-flops but not these per-signal
elements. Area therefore scales with the number of cross-die signals, whatever the scheme.

Cell data from the sky130_fd_sc_hd typical liberty (`cell_pins.txt`). One gate equivalent (GE) is a
nand2_1, 3.75 µm². The custom transmission gate is an estimate, not a library cell.

## Per-element cost

| Element | Role | Area (µm²) | GE | Load on the HB net (fF) | On functional path? |
| --- | --- | --- | --- | --- | --- |
| mux2_1 | control, papers 11/13 | 11.26 | 3.0 | 1.56 (A0 pin) | yes, in series |
| ebufn_1 | control, tri-state injector | 10.01 | 2.7 | 2.26 | no, load only |
| einvn_0 | control, smallest tri-state | 5.00 | 1.3 | 1.46 | no, load only |
| Custom transmission gate | control | about 3.75 alone (estimate); 2.82 in the drawn 4-bit cell | 1.0 / 0.75 | about 1 (from SPICE: +2.1 ps) | no, load only |
| xor2_1 | observation, compaction leaf | 8.76 | 2.3 | 4.38 | no, load only |
| buf_1 tap | isolates the XOR leaf | 3.75 | 1.0 | 2.10 | no, load only |

The transmission gate is two transistors, validated in SPICE (`../spice/README.md`): +2.1 ps post-bond, 3–16 pA
leakage, and fast pre-bond drive. In this library's 2.72 µm row and 0.46 µm site, a single-bit cell is limited by
pin access to about inv_1's size. A 4-bit cell sharing the enable pair, as multi-bit flip-flops do, would need about
7 sites, roughly 2.2 µm² per signal. **Drawn on 2026-12-14 (`../layout/`): 9 sites, 11.26 µm², 2.82 µm² or
0.75 GE per signal, DRC clean.** The pitch is about 2 sites per bit: contact, gate and contact on a diffusion of
its own, then the 0.27 µm diffusion gap to the next bit. The complementary enable pair is
shared by all injectors and not counted per signal.

## Per-signal totals

| Scheme | Control | Observation | GE per signal | Timing cost at about 0.1 nets per gate (placed) |
| --- | --- | --- | --- | --- |
| Papers 11/13 | mux2_1 | xor2_1 | 5.3 | +39 to +44 % |
| ebufn_1 + buffer tap | ebufn_1 | buf_1 + xor2_1 | 6.0 | +2 to +6 % |
| einvn_0 + buffer tap | einvn_0 | buf_1 + xor2_1 | 4.7 | +2 to +4 % |
| Lean: einvn_0 + XOR leaf | einvn_0 | xor2_1 | 3.7 | see placed "lean" run |
| Lean, 75 % observed | einvn_0 | 0.75 × xor2_1 | 3.1 | slightly below lean |
| Transmission gate + XOR leaf, 75 % observed | custom TG | 0.75 × xor2_1 | 2.8 | +2.1 ps per crossing (SPICE) |
| 4-bit TG cell + XOR leaf, 75 % observed | 4-bit TG cell | 0.75 × xor2_1 | 2.3 | as above; layout estimate |

## Scaled to the target (5 M gates, 500 k cross-die signals)

Per-signal cost × 500 k signals, against 5 M GE of logic:

| Scheme | Added GE | Relative to 5 M GE of logic |
| --- | --- | --- |
| Papers 11/13 | 2.7 M | about 53 % |
| einvn_0 + buffer tap | 2.4 M | about 47 % |
| Lean | 1.8 M | about 37 % |
| Lean, 75 % observed | 1.6 M | about 31 % |
| Transmission gate + XOR leaf, 75 % observed | 1.4 M | about 28 % |
| 4-bit TG cell + XOR leaf, 75 % observed | 1.2 M | about 23 % |

This assumes the target's "5 M gates" means NAND2 equivalents, and it counts logic only. Memories,
macros and routing make total die area larger, so the share of the whole die is smaller.

## What this means

- **At about 0.1 cross-die signals per gate, area is the main cost of any per-signal scheme.** Even the
  leanest standard-cell option adds roughly a third of the logic.
- **Observation dominates once control is a small injector.** The XOR leaf is about 2.3 GE, larger than any
  injector. Pruning to the 75 % largest-cone outputs (`../partial_results.md`) is the cheapest saving found so far.
- **The injector is now small; observation is the bulk.** With a TG injector, the XOR leaf is about 75 % of the
  per-signal area. A custom compaction cell is the remaining lever.
- **Cell design is the next lever.** A transistor-level XOR leaf (pass-transistor style, 4–6 devices) or an
  injector built into the bond-pad cell would cut the per-signal cost below what standard cells allow.
- **The tri-state advantage is timing, not area.** It removes the series MUX, which is what makes the papers'
  scheme cost 39–44 % of the clock period.
