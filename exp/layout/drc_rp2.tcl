drc style drc(full)
load rp2
select top cell
drc check
drc catchup
set n [drc listall count total]
puts "DRC_COUNT $n"
foreach {why boxes} [drc listall why] { puts "WHY: $why ([llength $boxes])"; foreach b [lrange $boxes 0 1] {puts "   $b"} }
extract all
ext2spice lvs
ext2spice
quit -noprompt
