Area now counts every DFT cell: tri-state injectors (load-modelled in STA) and one XOR2 compaction leaf per
observed signal behind buffer taps. Means over b17, b20, b22.

| Density | Corner | Scheme | Period change | Area change |
|---|---|---|---|---|
| k=16 | tt | MUX + XOR (papers 11/13) | +13.0 % | +15.5 % |
| k=16 | tt | Control: series MUX | +11.7 % | +6.9 % |
| k=16 | tt | Control: tri-state (ebufn_1) | +0.9 % | +8.5 % |
| k=16 | tt | Observe: XOR leaf on the net | +0.3 % | +9.2 % |
| k=16 | tt | Observe: buffer tap + XOR leaf | -0.2 % | +11.5 % |
| k=16 | tt | ebufn_1 + buffer tap + XOR leaf | +1.7 % | +21.2 % |
| k=16 | tt | einvn_0 + buffer tap + XOR leaf | +0.2 % | +16.2 % |
| k=16 | ss | MUX + XOR (papers 11/13) | +12.2 % | +16.6 % |
| k=16 | ss | Control: series MUX | +11.0 % | +8.0 % |
| k=16 | ss | Control: tri-state (ebufn_1) | +0.1 % | +9.3 % |
| k=16 | ss | Observe: XOR leaf on the net | +0.6 % | +9.6 % |
| k=16 | ss | Observe: buffer tap + XOR leaf | -1.8 % | +12.4 % |
| k=16 | ss | ebufn_1 + buffer tap + XOR leaf | +0.1 % | +21.2 % |
| k=16 | ss | einvn_0 + buffer tap + XOR leaf | -0.1 % | +17.9 % |
| k=1024 | tt | MUX + XOR (papers 11/13) | +43.5 % | +68.0 % |
| k=1024 | tt | Control: series MUX | +38.7 % | +36.3 % |
| k=1024 | tt | Control: tri-state (ebufn_1) | +3.8 % | +35.5 % |
| k=1024 | tt | Observe: XOR leaf on the net | +3.5 % | +33.0 % |
| k=1024 | tt | Observe: buffer tap + XOR leaf | +1.8 % | +44.4 % |
| k=1024 | tt | ebufn_1 + buffer tap + XOR leaf | +5.8 % | +76.8 % |
| k=1024 | tt | einvn_0 + buffer tap + XOR leaf | +3.9 % | +59.4 % |
| k=1024 | ss | MUX + XOR (papers 11/13) | +39.2 % | +66.0 % |
| k=1024 | ss | Control: series MUX | +35.8 % | +34.9 % |
| k=1024 | ss | Control: tri-state (ebufn_1) | +0.9 % | +35.3 % |
| k=1024 | ss | Observe: XOR leaf on the net | +1.2 % | +33.7 % |
| k=1024 | ss | Observe: buffer tap + XOR leaf | -0.8 % | +42.4 % |
| k=1024 | ss | ebufn_1 + buffer tap + XOR leaf | +2.2 % | +78.0 % |
| k=1024 | ss | einvn_0 + buffer tap + XOR leaf | +1.9 % | +60.4 % |

## Lean variant (placed, all DFT cells counted)

Means over b17, b20, b22.

| Density | Corner | Scheme | Period change | Area change |
|---|---|---|---|---|
| k=16 | tt | MUX + XOR (papers 11/13) | +13.0 % | +15.5 % |
| k=16 | tt | einvn_0 + buffer tap + XOR leaf | +0.2 % | +16.2 % |
| k=16 | tt | Lean: einvn_0 + XOR leaf on the net | +1.0 % | +14.7 % |
| k=16 | ss | MUX + XOR (papers 11/13) | +12.2 % | +16.6 % |
| k=16 | ss | einvn_0 + buffer tap + XOR leaf | -0.1 % | +17.9 % |
| k=16 | ss | Lean: einvn_0 + XOR leaf on the net | +0.8 % | +13.4 % |
| k=1024 | tt | MUX + XOR (papers 11/13) | +43.5 % | +68.0 % |
| k=1024 | tt | einvn_0 + buffer tap + XOR leaf | +3.9 % | +59.4 % |
| k=1024 | tt | Lean: einvn_0 + XOR leaf on the net | +6.7 % | +49.3 % |
| k=1024 | ss | MUX + XOR (papers 11/13) | +39.2 % | +66.0 % |
| k=1024 | ss | einvn_0 + buffer tap + XOR leaf | +1.9 % | +60.4 % |
| k=1024 | ss | Lean: einvn_0 + XOR leaf on the net | +3.3 % | +49.2 % |
