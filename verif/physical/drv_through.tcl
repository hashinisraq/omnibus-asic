# Worst setup and hold slack of the paths through each listed net or port (used for the DRV severity).
# Usage: LIB= NET= SPEF= SDC= NETS=<file, one name per line> OUT= sta -no_splash -exit drv_through.tcl
read_liberty $::env(LIB)
read_verilog $::env(NET)
link_design tt_um_hashinisraq_protoemu
read_spef $::env(SPEF)
read_sdc $::env(SDC)
set_propagated_clock [get_clocks {clk}]
set fo [open $::env(OUT) w]
puts $fo "calib worst max [format %.3f [sta::worst_slack -max]] min [format %.3f [sta::worst_slack -min]]"
set fh [open $::env(NETS)]
foreach n [split [read $fh] "\n"] {
  if {$n eq ""} continue
  set e [string map {[ \\[ ] \\]} $n]
  set nn [get_nets -quiet $e]
  if {[llength $nn] == 0} { set nn [get_ports -quiet $n] }
  if {[llength $nn] == 0} { puts $fo "$n NOTFOUND"; continue }
  set r {}
  foreach d {max min} {
    set p [find_timing_paths -through $nn -path_delay $d -group_path_count 1]
    if {[llength $p]} { lappend r [format %.3f [get_property [lindex $p 0] slack]] } else { lappend r none }
  }
  puts $fo "$n [lindex $r 0] [lindex $r 1]"
}
close $fo
