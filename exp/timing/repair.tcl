# Repair one variant toward a target period; print the achieved minimum period and area.
# env: LIB PDKREF NETLIST LOADS PERIOD
read_liberty $::env(LIB)
read_lef $::env(PDKREF)/techlef/sky130_fd_sc_hd__nom.tlef
read_lef $::env(PDKREF)/lef/sky130_fd_sc_hd.lef
read_verilog $::env(NETLIST)
link_design top
create_clock -name clk -period $::env(PERIOD) [get_ports clk]
set_input_delay 0 -clock clk [delete_from_list [all_inputs] [get_ports clk]]
set_output_delay 0 -clock clk [all_outputs]
set_case_analysis 0 [get_ports dft_tsel]
source $::env(LOADS)
set_wire_rc -signal -resistance 0.0001 -capacitance 0.00001
set_wire_rc -clock -resistance 0.0001 -capacitance 0.00001
puts "PRE_WNS [sta::worst_slack -max]"
repair_design
repair_timing -setup -setup_margin 0
puts "POST_WNS [sta::worst_slack -max]"
report_design_area
exit
