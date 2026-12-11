# Dump a placed Open3DBench DEF and its Liberty cells through OpenROAD (odb + OpenSTA), for def2bench.py.
# The DEF and LEF go through OpenROAD's LEF/DEF reader (Si2 reference parser), the Liberty file through
# OpenSTA; def2bench.py only reads the plain dump this writes.
#
# env: PLAT (nangate45_3D platform dir), DEF, LIB (Liberty for the standard cells), OUT (dump file)
# usage: openroad -no_init -no_splash -exit def_dump.tcl
#
# Dump, one record per line, fields separated by tabs:
#   L cell                  Liberty cell, followed by
#   P port dir clock func   its ports: direction (internal for ff/latch state), 1 if a clock pin,
#                           function ("" if none)
#   C inst master x y       component; x y empty if unplaced
#   N net                   signal net (power and ground nets are skipped), followed by its
#   T inst pin              instance pins and
#   B pin dir               top-level pins with their DEF direction
#   E                       end of dump (a truncated dump has none)
# load the technology and cell LEFs of both dies (masters end in _bottom / _upper), the SRAM
# macro LEFs, the Liberty file, then the placed DEF
set plat $::env(PLAT)
read_lef $plat/lef/NangateOpenCellLibrary.tech.lef
read_lef $plat/lef_bottom/NangateOpenCellLibrary.macro.mod.bottom.lef
read_lef $plat/lef_upper/NangateOpenCellLibrary.macro.mod.upper.lef
foreach f [lsort [concat [glob -nocomplain $plat/lef_bottom/fakeram*.lef] [glob -nocomplain $plat/lef_upper/fakeram*.lef]]] {
  read_lef $f
}
read_liberty $::env(LIB)
read_def $::env(DEF)

set fh [open $::env(OUT) w]
fconfigure $fh -buffering full -buffersize 1048576

# Liberty cells: every non-supply port with its direction, clock flag and function
foreach lc [get_lib_cells */*] {
  puts $fh "L\t[get_property $lc name]"
  set it [$lc liberty_port_iterator]
  while {[$it has_next]} {
    set p [$it next]
    set dir [get_property $p direction]
    if {$dir eq "power" || $dir eq "ground"} { continue }
    puts $fh "P\t[get_property $p name]\t$dir\t[get_property $p is_clock]\t[$p function]"
  }
  $it finish
}

# components with their master and placement
set block [ord::get_db_block]
foreach inst [$block getInsts] {
  set xy "\t"
  if {[$inst isPlaced]} {
    lassign [$inst getLocation] x y
    set xy "$x\t$y"
  }
  puts $fh "C\t[$inst getName]\t[[$inst getMaster] getName]\t$xy"
}
# signal nets with their instance pins and top-level pins
foreach net [$block getNets] {
  set st [$net getSigType]
  if {$st eq "POWER" || $st eq "GROUND"} { continue }
  puts $fh "N\t[$net getName]"
  foreach it [$net getITerms] {
    puts $fh "T\t[[$it getInst] getName]\t[[$it getMTerm] getName]"
  }
  foreach bt [$net getBTerms] {
    puts $fh "B\t[$bt getName]\t[$bt getIoType]"
  }
}
puts $fh "E"
close $fh
