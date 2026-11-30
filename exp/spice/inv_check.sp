* sanity: sky130 hd inverter fanout-4 delay, typical corner
.lib "PDK/libs.tech/ngspice/sky130.lib.spice" tt
.include "PDK/libs.ref/sky130_fd_sc_hd/spice/sky130_fd_sc_hd.spice"
Vdd VPWR 0 1.8
Vin a 0 PULSE(0 1.8 100p 20p 20p 1n 2n)
X1 a 0 0 VPWR VPWR b sky130_fd_sc_hd__inv_1
X2 b 0 0 VPWR VPWR c sky130_fd_sc_hd__inv_1
X3 c 0 0 VPWR VPWR d1 sky130_fd_sc_hd__inv_1
X4 c 0 0 VPWR VPWR d2 sky130_fd_sc_hd__inv_1
X5 c 0 0 VPWR VPWR d3 sky130_fd_sc_hd__inv_1
X6 c 0 0 VPWR VPWR d4 sky130_fd_sc_hd__inv_1
.tran 1p 3n
.meas tran tpd_fall TRIG v(b) VAL=0.9 RISE=1 TARG v(c) VAL=0.9 FALL=1
.meas tran tpd_rise TRIG v(b) VAL=0.9 FALL=1 TARG v(c) VAL=0.9 RISE=1
.end
