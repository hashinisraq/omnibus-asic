# the 8 R1c fast-corner violators, identified by their startpoint Q nets and R1c endpoint D nets
read_liberty $::env(LIB); read_verilog $::env(NET); link_design tt_um_hashinisraq_protoemu
read_spef $::env(SPEF); read_sdc $::env(SDC)
set f [open $::env(OUT)/eight.txt w]
foreach {qnet} {u_core.sync1[11] u_core.sync1[6] u_core.sync1[9] h_data[0] h_eng[0] u_core.e_oe_own[15] {u_core.g_eng[1].u_eng.cfg[4][9]}} {
  set drv ""
  foreach p [get_pins -of_objects [get_nets $qnet]] { if {[get_property $p direction] == "output"} { set drv [get_property $p full_name] } }
  set inst [file dirname $drv]
  set paths [find_timing_paths -path_delay min -from [get_cells $inst] -group_path_count 3 -endpoint_path_count 1]
  foreach p $paths {
    set ep [get_property [get_property $p endpoint] full_name]
    puts $f "$qnet ($inst) -> $ep : hold slack [format %.3f [get_property $p slack]]"
  }
}
close $f
foreach {s e} {_63139_ _63119_ _63134_ _63114_ _63137_ _63117_ _62478_ _63159_ _62499_ _62690_ _62499_ _62697_ _62888_ _63093_ _64031_ _62704_} {
  if {[catch {report_checks -path_delay min -from [get_cells $s] -to [get_pins $e/D] -format full_clock_expanded -digits 3 >> $::env(OUT)/eight_r1c_pairs.rpt} err]} { puts "pair $s $e: $err" }
}
