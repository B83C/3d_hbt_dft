# Timing cost of pre-bond DFT on a real 3D placement (Open3DBench logic-on-logic, NanGate45_3D).
#
# env: PLAT (platform dir), DEF, SDC, VARIANT, INJ_FF (injector load, fF), TAP_FF (observation load, fF)
# VARIANT:
#   base      as placed
#   mux       MUX2_X1 on the receiving die after every hybrid-bond terminal (HBT), at the HBT's location,
#             functional input A, select tied to a test-select port held at 0 (papers 11/13 control)
#   inj       injector load on every cross-die net (real cell, see below)
#   tap       observation XOR leaf on every cross-die net (real cell, see below)
#   inj_tap   both loads
#   mux_tap   MUX control plus observation load (papers 11/13 in full)
# HBT cells are Open3DBench's ideal zero-delay terminals; signals cross BOT->TOP for HBT_BOTIN and
# TOP->BOT for HBT_TOPIN.
set plat $::env(PLAT)
read_lef $plat/lef/NangateOpenCellLibrary.tech.lef
read_lef $plat/lef_bottom/NangateOpenCellLibrary.macro.mod.bottom.lef
read_lef $plat/lef_upper/NangateOpenCellLibrary.macro.mod.upper.lef
read_liberty $plat/lib_upper/NangateOpenCellLibrary_typical.upper.lib
read_liberty $plat/lib_bottom/NangateOpenCellLibrary_typical.bottom.lib
read_def $::env(DEF)
read_sdc $::env(SDC)
source $plat/setRC.tcl

set variant $::env(VARIANT)
set block [ord::get_db_block]
set db [ord::get_db]
set inj_pf [expr {$::env(INJ_FF) / 1000.0}]
set tap_pf [expr {$::env(TAP_FF) / 1000.0}]

set hbts {}
foreach inst [$block getInsts] {
  set m [[$inst getMaster] getName]
  if {$m eq "HBT_BOTIN"} { lappend hbts [list $inst BOT TOP upper] }
  if {$m eq "HBT_TOPIN"} { lappend hbts [list $inst TOP BOT bottom] }
}
puts "HBT_COUNT [llength $hbts]"

if {[string match "mux*" $variant]} {
  set tnet [odb::dbNet_create $block dft_tsel]
  set bt [odb::dbBTerm_create $tnet dft_tsel]
  $bt setIoType INPUT
  set k 0
  foreach h $hbts {
    lassign $h inst in_pin out_pin die
    set oterm [$inst findITerm $out_pin]
    set rnet [$oterm getNet]
    if {$rnet eq "NULL"} { continue }
    set pre [odb::dbNet_create $block "dft_pre_$k"]
    $oterm disconnect
    $oterm connect $pre
    set mux [odb::dbInst_create $block [$db findMaster "MUX2_X1_$die"] "dft_mux_$k"]
    lassign [$inst getLocation] x y
    $mux setLocation $x $y
    $mux setPlacementStatus PLACED
    [$mux findITerm A] connect $pre
    [$mux findITerm B] connect $tnet
    [$mux findITerm S] connect $tnet
    [$mux findITerm Z] connect $rnet
    incr k
  }
  puts "MUX_INSERTED $k"
}

read_sdc $::env(SDC)
if {[string match "mux*" $variant]} {
  set_case_analysis 0 [get_ports dft_tsel]
  set_input_delay 0 -clock [lindex [all_clocks] 0] [get_ports dft_tsel]
}
# Load-only DFT as real cells (set_load on a net would replace the estimated wire capacitance):
#   inj  INV_X1 input (1.7 fF), a conservative stand-in for the ~0.5 fF pass-gate injector
#   tap  XOR2_X1 input A (2.2 fF), the observation compaction leaf; B tied to the test-select net
# Both sit at the HBT location on the sending half: physically one net with the receiving half.
if {[string match "*inj*" $variant] || [string match "*tap*" $variant]} {
  set tnet [$block findNet dft_tsel]
  if {$tnet eq "NULL"} {
    set tnet [odb::dbNet_create $block dft_tsel]
    set bt [odb::dbBTerm_create $tnet dft_tsel]
    $bt setIoType INPUT
  }
  set k 0
  foreach h $hbts {
    lassign $h inst in_pin out_pin die
    set snet [[$inst findITerm $in_pin] getNet]
    if {$snet eq "NULL"} { continue }
    set sdie [expr {$die eq "upper" ? "bottom" : "upper"}]
    lassign [$inst getLocation] x y
    if {[string match "*inj*" $variant]} {
      set c [odb::dbInst_create $block [$db findMaster "INV_X1_$sdie"] "dft_inj_$k"]
      $c setLocation $x $y
      $c setPlacementStatus PLACED
      [$c findITerm A] connect $snet
    }
    if {[string match "*tap*" $variant]} {
      set c [odb::dbInst_create $block [$db findMaster "XOR2_X1_$sdie"] "dft_tap_$k"]
      $c setLocation $x $y
      $c setPlacementStatus PLACED
      [$c findITerm A] connect $snet
      [$c findITerm B] connect $tnet
    }
    incr k
  }
  puts "LOAD_CELLS_AT $k"
  read_sdc $::env(SDC)
  if {[string match "mux*" $variant] || [$block findNet dft_tsel] ne "NULL"} {
    set_case_analysis 0 [get_ports dft_tsel]
    set_input_delay 0 -clock [lindex [all_clocks] 0] [get_ports dft_tsel]
  }
}

estimate_parasitics -placement
if {[info exists ::env(REPAIR)] && $::env(REPAIR) eq "1"} {
  # Resizing and buffering toward the SDC clock, without legalization: the 3D placement keeps both
  # dies in one plane, so detailed placement would push cells across dies. Positions stay as placed.
  puts "AREA_BEFORE [sta::format_area [rsz::design_area] 0]"
  repair_design
  if {[info exists ::env(REPAIR_FAST)] && $::env(REPAIR_FAST) eq "1"} {
    # sizing and pin swapping only, bounded passes: the full repair stalls on these 3D placements
    repair_timing -setup -setup_margin 0 -sequence "sizeup,swap" -max_passes 200
  } else {
    repair_timing -setup -setup_margin 0
  }
  estimate_parasitics -placement
  puts "AREA_AFTER [sta::format_area [rsz::design_area] 0]"
}
set clk [lindex [all_clocks] 0]
set period [get_property $clk period]
set wns [sta::worst_slack -max]
puts "PERIOD $period"
puts "WNS $wns"
puts "TNS [sta::total_negative_slack -max]"
puts "MIN_PERIOD [expr {$period - $wns}]"
# bond crossings on the worst path
set path [lindex [find_timing_paths -path_delay max -group_path_count 1] 0]
set n 0
set stages 0
foreach pt [get_property $path points] {
  set pin [get_property $pt pin]
  if {[string match "HBT_*" [get_full_name $pin]]} { incr n }
  incr stages
}
puts "CRIT_HBT [expr {$n / 2}]"
puts "CRIT_PINS $stages"
exit
