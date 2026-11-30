# Placed timing of one DFT variant: floorplan, global placement, placement-based wire RC,
# repair (buffering + sizing) toward a target period, legalization, STA.
# Both dies are placed in one plane, so a cross-die net is a short wire plus the HB pad load
# (set in LOADS). Clock is ideal (no CTS), the same for every variant.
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
initialize_floorplan -utilization 40 -aspect_ratio 1 -core_space 5 -site unithd
make_tracks
place_pins -hor_layers met3 -ver_layers met2
global_placement -density 0.5
set_wire_rc -signal -layer met2
set_wire_rc -clock -layer met5
estimate_parasitics -placement
puts "PLACED_WNS [sta::worst_slack -max]"
repair_design
repair_timing -setup -setup_margin 0
detailed_placement
estimate_parasitics -placement
puts "POST_WNS [sta::worst_slack -max]"
report_design_area
exit
