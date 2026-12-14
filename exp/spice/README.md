# Circuit-level check of pre-bond injectors (sky130, ngspice 45, wn)

Script: `injector.py` (deck generator and runner). Raw rows: `injector_raw.txt`. Sanity check: `inv_check.sp`
gives a fanout-4 inverter delay of 37 ps falling and 74 ps rising, so sky130 device sizing is read correctly.

Net under test: die-A driver (buf_1 then buf_2), the hybrid-bond net with 5 fF of pad capacitance, and the
die-B receiver (nand2_1 then inv_1). The injector source is a buf_1 standing in for the scan cell.

| Injector | Structure |
| --- | --- |
| mux | sky130 mux2_1 in series before the receiver (papers 11 and 13) |
| einv | sky130 einvn_0 tri-state with its output on the net |
| tg | custom pass gate: one nfet and one pfet, both W/L = 0.42/0.15 µm, between the source and the net; the enable pair is shared by all injectors |

## Results

The tg rows use the junction geometry of the drawn 4-bit cell (`../layout/`, magic extraction: ad = as = 0.1113 µm²,
pd = ps = 1.37 µm). Before 2026-12-14 the deck gave the pass gate no junction area, which left out the diffusion
capacitance on the bond net: +1.0 / +1.5 ps instead of +2.1 / +3.3 ps.

| Corner | Injector | Post-bond delay, driver to receiver | Added | Disabled leakage | Net when wrongly enabled against the driver | Pre-bond delay, source to receiver |
| --- | --- | --- | --- | --- | --- | --- |
| tt | none | 168.6 ps | – | – | – | – |
| tt | mux | 282.7 ps | +114.1 ps | – | – | – |
| tt | einv | 171.4 ps | +2.8 ps | 9 pA | 0.02 V (driver holds 0 V) | 229.6 ps |
| tt | tg | 170.7 ps | +2.1 ps | 16 pA | 1.45 V (driver holds 1.8 V) | 177.5 ps |
| ss | none | 251.1 ps | – | – | – | – |
| ss | mux | 435.8 ps | +184.7 ps | – | – | – |
| ss | einv | 255.2 ps | +4.1 ps | 8 pA | 0.02 V (driver holds 0 V) | 353.5 ps |
| ss | tg | 254.4 ps | +3.3 ps | 3 pA | 1.50 V (driver holds 1.8 V) | 285.7 ps |

A receiver input left floating at mid-rail (0.9 V) draws 4.2 µA at tt and 1.1 µA at ss.

## Findings

- **The load-only model holds at circuit level.** A disabled injector adds 2–4 ps to a 170–250 ps cross-die path. A
  series MUX adds 114–185 ps, about 70 % of the path. This matches the STA and placed-timing trend.
- **The pass gate is the best injector.** It adds the least delay (+2.1 ps at tt, about 1 fF of off-state load),
  uses two transistors, and drives the net pre-bond fast enough for any scan clock.
- **Leakage is negligible.** At 3–16 pA per disabled injector, 500 k injectors leak at most about 8 µA.
- **Contention must be designed out.** The functional driver wins a wrong-enable fight, but with the pass gate the
  net degrades to about 1.45 V and static current flows. Test-enable needs a post-bond lock-out, such as a
  bond-detect signal or a one-time fuse.
- **Every inbound net must be driven during pre-bond test.** A floating receiver input at mid-rail draws about
  4 µA; across 250 k inbound signals that is about 1 A. Injectors must stay enabled throughout pre-bond test,
  which the scheme already requires for coverage.
