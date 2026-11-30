
**b20_k16**: 458 cross-die nets. The base critical path crosses the bond 9 times in 34 stages.

| Scheme | Min period, unrepaired | Min period, repaired | Period increase | Area, repaired | Area increase |
|---|---|---|---|---|---|
| No DFT | 13.11 ns | 10.04 ns | +0.0 % | 42,476 µm² | +0.0 % |
| Control: tri-state injector | 13.36 ns | 10.23 ns | +1.8 % | 47,080 µm² | +10.8 % |
| Control: series MUX | 13.98 ns | 11.50 ns | +14.6 % | 47,678 µm² | +12.2 % |
| Observe: buffer tap | 13.35 ns | 10.12 ns | +0.8 % | 44,690 µm² | +5.2 % |
| Observe: XOR tap | 13.60 ns | 10.39 ns | +3.4 % | 46,870 µm² | +10.3 % |
| Tri-state + buffer tap | 13.60 ns | 10.39 ns | +3.4 % | 48,938 µm² | +15.2 % |
| MUX + XOR (papers 11/13) | 14.49 ns | 11.65 ns | +16.0 % | 52,474 µm² | +23.5 % |

**b20_k1024**: 1724 cross-die nets. The base critical path crosses the bond 24 times in 34 stages.

| Scheme | Min period, unrepaired | Min period, repaired | Period increase | Area, repaired | Area increase |
|---|---|---|---|---|---|
| No DFT | 14.57 ns | 10.59 ns | +0.0 % | 43,409 µm² | +0.0 % |
| Control: tri-state injector | 15.47 ns | 10.94 ns | +3.3 % | 61,190 µm² | +41.0 % |
| Control: series MUX | 16.48 ns | 14.32 ns | +35.3 % | 61,802 µm² | +42.4 % |
| Observe: buffer tap | 15.42 ns | 10.88 ns | +2.8 % | 50,445 µm² | +16.2 % |
| Observe: XOR tap | 16.33 ns | 11.20 ns | +5.7 % | 59,591 µm² | +37.3 % |
| Tri-state + buffer tap | 16.31 ns | 11.19 ns | +5.7 % | 67,755 µm² | +56.1 % |
| MUX + XOR (papers 11/13) | 18.21 ns | 14.83 ns | +40.1 % | 79,033 µm² | +82.1 % |
