# 4-bit transmission-gate injector cell (sky130_fd_sc_hd)

Drawn to replace the 0.6 GE layout estimate in `../timing/area_study.md`.

- `gen_tg4.py` writes `tg4.mag` (magic, `magscale 1 2`). Usage: `gen_tg4.py tg4.mag 91 190 828`: first bit at
  x = 0.455 µm, bit pitch 0.95 µm, cell width 4.14 µm.
- Four pass gates, each an nfet and a pfet at W/L = 0.42/0.15 µm (as in `../spice/`) between `IN<i>` and `OUT<i>`.
  All nfet gates are on one poly strip, `EN`; all pfet gates on another, `ENB`. Pins are on li1. The rails and
  height (2.72 µm) are those of the library, so the cell abuts standard cells.
- `drc.tcl` runs magic's full DRC, then extracts `tg4.spice`; `drc.txt` is the result. Only the well-tap and
  latch-up rules (nwell.4, LU.2, LU.3) remain, which the library's `einvn_0` also fails on its own: rows get
  their taps from `tapvpwrvgnd` cells.
- `tg4.gds` is the GDS; `tg4.png` is rendered from it by `render.py` (klayout).

| | Value |
|---|---|
| Size | 9 sites × 1 row = 4.14 × 2.72 µm = 11.26 µm² |
| Per bit | 2.82 µm² = 0.75 GE (nand2_1 = 3.75 µm²) |
| Junction per device | ad = as = 0.1113 µm², pd = ps = 1.37 µm |
| Delay added to a functional crossing, disabled (SPICE, extracted junctions) | +2.1 ps tt, +3.3 ps ss |

The pitch is about 2 sites per bit: each bit needs contact, gate and contact on its own diffusion, plus the
0.27 µm diffusion spacing to the next bit. EN and ENB contacts take the first site. Not done: LEF/Liberty views,
an 8-bit variant (same area per bit, since the pitch sets it), and a stacked layout with two bits per column.
