set lib $::env(LIB)
read_liberty $lib
read_lef $::env(PDKREF)/techlef/sky130_fd_sc_hd__nom.tlef
read_lef $::env(PDKREF)/lef/sky130_fd_sc_hd.lef
read_verilog chip_work/b20_k16_base.v
link_design top
create_clock -name clk -period 6.0 [get_ports clk]
set_input_delay 0 -clock clk [delete_from_list [all_inputs] [get_ports clk]]
set_output_delay 0 -clock clk [all_outputs]
report_worst_slack -max -digits 4
set_wire_rc -signal -resistance 0.0001 -capacitance 0.00001
set_wire_rc -clock -resistance 0.0001 -capacitance 0.00001
repair_design
repair_timing -setup -setup_margin 0
report_worst_slack -max -digits 4
report_design_area
exit
