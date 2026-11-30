# Placed timing results (wn, sky130, OpenROAD placement + repair)

Period = target minus worst slack after placement, repair and legalization. Changes are relative to No DFT on the same design, density and corner. Tri-state cell area is added by hand.


**b17, k=16, ss_100C_1v60**: 959 cross-die nets; unplaced critical path crosses the bond 10 times. Base period 18.71 ns, area 108,301 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 21.16 ns | +13.1 % | +15.6 % |
| Tri-state + buffer tap | 18.49 ns | -1.1 % | +12.8 % |
| Small tri-state + buffer tap | 18.36 ns | -1.9 % | +8.8 % |
| Control: series MUX | 20.92 ns | +11.8 % | +7.3 % |
| Control: tri-state | 18.80 ns | +0.5 % | +9.5 % |
| Observe: XOR tap | 18.24 ns | -2.5 % | +9.8 % |
| Observe: buffer tap | 18.22 ns | -2.6 % | +3.8 % |

**b17, k=16, tt_025C_1v80**: 959 cross-die nets; unplaced critical path crosses the bond 10 times. Base period 9.72 ns, area 106,790 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 11.20 ns | +15.2 % | +14.4 % |
| Tri-state + buffer tap | 9.77 ns | +0.4 % | +12.4 % |
| Small tri-state + buffer tap | 9.67 ns | -0.6 % | +7.3 % |
| Control: series MUX | 11.11 ns | +14.3 % | +8.2 % |
| Control: tri-state | 9.83 ns | +1.1 % | +6.6 % |
| Observe: XOR tap | 9.57 ns | -1.5 % | +6.6 % |
| Observe: buffer tap | 9.68 ns | -0.5 % | +3.2 % |

**b17, k=1024, ss_100C_1v60**: 3084 cross-die nets; unplaced critical path crosses the bond 18 times. Base period 18.86 ns, area 108,360 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 24.86 ns | +31.8 % | +56.6 % |
| Tri-state + buffer tap | 19.11 ns | +1.3 % | +45.4 % |
| Small tri-state + buffer tap | 19.39 ns | +2.8 % | +26.5 % |
| Control: series MUX | 24.63 ns | +30.6 % | +30.2 % |
| Control: tri-state | 19.11 ns | +1.3 % | +30.8 % |
| Observe: XOR tap | 18.71 ns | -0.8 % | +31.9 % |
| Observe: buffer tap | 18.75 ns | -0.6 % | +13.5 % |

**b17, k=1024, tt_025C_1v80**: 3084 cross-die nets; unplaced critical path crosses the bond 18 times. Base period 9.77 ns, area 106,177 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 13.26 ns | +35.7 % | +59.0 % |
| Tri-state + buffer tap | 10.14 ns | +3.8 % | +42.5 % |
| Small tri-state + buffer tap | 10.11 ns | +3.4 % | +25.8 % |
| Control: series MUX | 13.10 ns | +34.0 % | +29.7 % |
| Control: tri-state | 10.06 ns | +2.9 % | +28.8 % |
| Observe: XOR tap | 10.09 ns | +3.2 % | +29.4 % |
| Observe: buffer tap | 9.96 ns | +1.9 % | +13.8 % |

**b20, k=16, ss_100C_1v60**: 458 cross-die nets; unplaced critical path crosses the bond 9 times. Base period 19.71 ns, area 46,405 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 23.52 ns | +19.3 % | +16.9 % |
| Tri-state + buffer tap | 20.59 ns | +4.4 % | +14.8 % |
| Small tri-state + buffer tap | 20.50 ns | +4.0 % | +8.4 % |
| Control: series MUX | 23.18 ns | +17.6 % | +6.0 % |
| Control: tri-state | 19.96 ns | +1.3 % | +9.8 % |
| Observe: XOR tap | 20.40 ns | +3.5 % | +10.8 % |
| Observe: buffer tap | 19.67 ns | -0.2 % | +4.5 % |

**b20, k=16, tt_025C_1v80**: 458 cross-die nets; unplaced critical path crosses the bond 9 times. Base period 10.18 ns, area 45,771 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 12.02 ns | +18.1 % | +17.0 % |
| Tri-state + buffer tap | 10.59 ns | +4.0 % | +15.3 % |
| Small tri-state + buffer tap | 10.38 ns | +1.9 % | +9.0 % |
| Control: series MUX | 11.76 ns | +15.5 % | +5.1 % |
| Control: tri-state | 10.34 ns | +1.5 % | +10.0 % |
| Observe: XOR tap | 10.41 ns | +2.2 % | +10.4 % |
| Observe: buffer tap | 10.28 ns | +0.9 % | +2.1 % |

**b20, k=1024, ss_100C_1v60**: 1724 cross-die nets; unplaced critical path crosses the bond 24 times. Base period 19.87 ns, area 46,774 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 28.11 ns | +41.4 % | +72.2 % |
| Tri-state + buffer tap | 20.63 ns | +3.8 % | +52.0 % |
| Small tri-state + buffer tap | 20.37 ns | +2.5 % | +34.0 % |
| Control: series MUX | 27.31 ns | +37.4 % | +35.9 % |
| Control: tri-state | 20.43 ns | +2.8 % | +37.0 % |
| Observe: XOR tap | 20.75 ns | +4.4 % | +35.6 % |
| Observe: buffer tap | 19.88 ns | +0.0 % | +15.8 % |

**b20, k=1024, tt_025C_1v80**: 1724 cross-die nets; unplaced critical path crosses the bond 24 times. Base period 10.37 ns, area 44,767 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 14.82 ns | +42.9 % | +77.5 % |
| Tri-state + buffer tap | 10.86 ns | +4.8 % | +54.8 % |
| Small tri-state + buffer tap | 10.71 ns | +3.3 % | +36.5 % |
| Control: series MUX | 14.06 ns | +35.6 % | +41.9 % |
| Control: tri-state | 10.69 ns | +3.1 % | +41.6 % |
| Observe: XOR tap | 10.54 ns | +1.6 % | +37.7 % |
| Observe: buffer tap | 10.47 ns | +0.9 % | +17.1 % |

**b22, k=16, ss_100C_1v60**: 514 cross-die nets; unplaced critical path crosses the bond 3 times. Base period 16.90 ns, area 67,218 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 17.60 ns | +4.2 % | +17.2 % |
| Tri-state + buffer tap | 16.39 ns | -3.0 % | +12.9 % |
| Small tri-state + buffer tap | 16.50 ns | -2.4 % | +13.3 % |
| Control: series MUX | 17.53 ns | +3.7 % | +10.6 % |
| Control: tri-state | 16.63 ns | -1.6 % | +8.6 % |
| Observe: XOR tap | 17.06 ns | +1.0 % | +8.3 % |
| Observe: buffer tap | 16.44 ns | -2.7 % | +5.8 % |

**b22, k=16, tt_025C_1v80**: 514 cross-die nets; unplaced critical path crosses the bond 3 times. Base period 8.80 ns, area 66,462 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 9.30 ns | +5.7 % | +15.0 % |
| Tri-state + buffer tap | 8.87 ns | +0.8 % | +12.4 % |
| Small tri-state + buffer tap | 8.73 ns | -0.8 % | +8.9 % |
| Control: series MUX | 9.26 ns | +5.2 % | +7.6 % |
| Control: tri-state | 8.79 ns | -0.0 % | +8.9 % |
| Observe: XOR tap | 8.82 ns | +0.2 % | +10.8 % |
| Observe: buffer tap | 8.70 ns | -1.1 % | +5.7 % |

**b22, k=1024, ss_100C_1v60**: 2394 cross-die nets; unplaced critical path crosses the bond 17 times. Base period 17.74 ns, area 68,498 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 25.63 ns | +44.5 % | +69.4 % |
| Tri-state + buffer tap | 18.01 ns | +1.5 % | +48.7 % |
| Small tri-state + buffer tap | 17.81 ns | +0.4 % | +32.8 % |
| Control: series MUX | 24.73 ns | +39.4 % | +38.4 % |
| Control: tri-state | 17.48 ns | -1.5 % | +38.1 % |
| Observe: XOR tap | 17.73 ns | -0.0 % | +33.4 % |
| Observe: buffer tap | 17.43 ns | -1.7 % | +10.1 % |

**b22, k=1024, tt_025C_1v80**: 2394 cross-die nets; unplaced critical path crosses the bond 17 times. Base period 9.02 ns, area 67,442 µm².

| Scheme | Period | Period change | Area change |
|---|---|---|---|
| MUX + XOR (papers 11/13) | 13.69 ns | +51.8 % | +67.7 % |
| Tri-state + buffer tap | 9.82 ns | +8.9 % | +43.0 % |
| Small tri-state + buffer tap | 9.48 ns | +5.1 % | +25.5 % |
| Control: series MUX | 13.22 ns | +46.6 % | +37.4 % |
| Control: tri-state | 9.50 ns | +5.4 % | +36.2 % |
| Observe: XOR tap | 9.52 ns | +5.6 % | +31.9 % |
| Observe: buffer tap | 9.26 ns | +2.7 % | +11.9 % |

## Average over b17, b20, b22

| Density | Corner | Scheme | Mean period change | Range | Mean area change |
|---|---|---|---|---|---|
| k=16 | tt_025C_1v80 | MUX + XOR (papers 11/13) | +13.0 % | +5.7 to +18.1 % | +15.5 % |
| k=16 | tt_025C_1v80 | Tri-state + buffer tap | +1.7 % | +0.4 to +4.0 % | +13.4 % |
| k=16 | tt_025C_1v80 | Small tri-state + buffer tap | +0.2 % | -0.8 to +1.9 % | +8.4 % |
| k=16 | tt_025C_1v80 | Control: series MUX | +11.7 % | +5.2 to +15.5 % | +6.9 % |
| k=16 | tt_025C_1v80 | Control: tri-state | +0.9 % | -0.0 to +1.5 % | +8.5 % |
| k=16 | tt_025C_1v80 | Observe: XOR tap | +0.3 % | -1.5 to +2.2 % | +9.2 % |
| k=16 | tt_025C_1v80 | Observe: buffer tap | -0.2 % | -1.1 to +0.9 % | +3.7 % |
| k=16 | ss_100C_1v60 | MUX + XOR (papers 11/13) | +12.2 % | +4.2 to +19.3 % | +16.6 % |
| k=16 | ss_100C_1v60 | Tri-state + buffer tap | +0.1 % | -3.0 to +4.4 % | +13.5 % |
| k=16 | ss_100C_1v60 | Small tri-state + buffer tap | -0.1 % | -2.4 to +4.0 % | +10.2 % |
| k=16 | ss_100C_1v60 | Control: series MUX | +11.0 % | +3.7 to +17.6 % | +8.0 % |
| k=16 | ss_100C_1v60 | Control: tri-state | +0.1 % | -1.6 to +1.3 % | +9.3 % |
| k=16 | ss_100C_1v60 | Observe: XOR tap | +0.6 % | -2.5 to +3.5 % | +9.6 % |
| k=16 | ss_100C_1v60 | Observe: buffer tap | -1.8 % | -2.7 to -0.2 % | +4.7 % |
| k=1024 | tt_025C_1v80 | MUX + XOR (papers 11/13) | +43.5 % | +35.7 to +51.8 % | +68.0 % |
| k=1024 | tt_025C_1v80 | Tri-state + buffer tap | +5.8 % | +3.8 to +8.9 % | +46.8 % |
| k=1024 | tt_025C_1v80 | Small tri-state + buffer tap | +3.9 % | +3.3 to +5.1 % | +29.3 % |
| k=1024 | tt_025C_1v80 | Control: series MUX | +38.7 % | +34.0 to +46.6 % | +36.3 % |
| k=1024 | tt_025C_1v80 | Control: tri-state | +3.8 % | +2.9 to +5.4 % | +35.5 % |
| k=1024 | tt_025C_1v80 | Observe: XOR tap | +3.5 % | +1.6 to +5.6 % | +33.0 % |
| k=1024 | tt_025C_1v80 | Observe: buffer tap | +1.8 % | +0.9 to +2.7 % | +14.3 % |
| k=1024 | ss_100C_1v60 | MUX + XOR (papers 11/13) | +39.2 % | +31.8 to +44.5 % | +66.0 % |
| k=1024 | ss_100C_1v60 | Tri-state + buffer tap | +2.2 % | +1.3 to +3.8 % | +48.7 % |
| k=1024 | ss_100C_1v60 | Small tri-state + buffer tap | +1.9 % | +0.4 to +2.8 % | +31.1 % |
| k=1024 | ss_100C_1v60 | Control: series MUX | +35.8 % | +30.6 to +39.4 % | +34.9 % |
| k=1024 | ss_100C_1v60 | Control: tri-state | +0.9 % | -1.5 to +2.8 % | +35.3 % |
| k=1024 | ss_100C_1v60 | Observe: XOR tap | +1.2 % | -0.8 to +4.4 % | +33.7 % |
| k=1024 | ss_100C_1v60 | Observe: buffer tap | -0.8 % | -1.7 to +0.0 % | +13.1 % |
