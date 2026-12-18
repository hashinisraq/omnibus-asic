# R1c pre-route STA (OpenSTA, sandbox). Usage: sta -no_splash -exit r1c_sta.tcl with env
# LIB, NET, SDC, CORNER, OUT. Ideal clocks as in the flow before CTS.
set lib $::env(LIB); set net $::env(NET); set sdc $::env(SDC); set out $::env(OUT)
read_liberty $lib
read_verilog $net
link_design tt_um_hashinisraq_protoemu
read_spef $::env(SPEF)
read_sdc $sdc
set ff  [get_cells -hier -filter "ref_name == sg13cmos5l_dfrbpq_1"]
set wdl [get_cells -hier -filter "ref_name == sg13cmos5l_dllrq_1"]
set row [get_cells -hier -filter "ref_name == sg13cmos5l_dlhq_1"]
set icg [get_cells -hier -filter "ref_name == sg13cmos5l_lgcp_1"]
proc pins_of {cells pin} { set l {}; foreach c $cells { lappend l [get_pins [get_full_name $c]/$pin] }; return $l }
set wdl_d [pins_of $wdl D]; set row_d [pins_of $row D]; set icg_gate [pins_of $icg GATE]
puts "cells: dfrbpq_1 [llength $ff], dllrq_1 [llength $wdl], dlhq_1 [llength $row], lgcp_1 [llength $icg]"
set f [open $out/summary.txt w]
puts $f "cells: dfrbpq_1 [llength $ff], dllrq_1 [llength $wdl], dlhq_1 [llength $row], lgcp_1 [llength $icg]"
close $f
# 1. constraint completeness
report_worst_slack -max > $out/flow_calib.txt; report_worst_slack -min >> $out/flow_calib.txt; check_setup -verbose -unconstrained_endpoints -multiple_clock -no_clock -loops -generated_clocks > $out/check_setup.txt
report_clock_properties > $out/clocks.txt
# 2. the two same-edge hold checks, full detail (worst path per endpoint)
report_checks -path_delay min -to $wdl_d -group_path_count 16 -endpoint_path_count 1 -format full_clock_expanded -fields {slew cap input_pin} -digits 3 > $out/hold_ff_to_wdl.rpt
report_checks -path_delay min -from $wdl -to $row_d -group_path_count 1536 -endpoint_path_count 1 -format end -digits 3 > $out/hold_wdl_to_row_end.rpt
report_checks -path_delay min -from $wdl -to $row_d -group_path_count 1 -format full_clock_expanded -fields {slew cap input_pin} -digits 3 > $out/hold_wdl_to_row_worst.rpt
# setup of the same paths
report_checks -path_delay max -to $wdl_d -group_path_count 16 -endpoint_path_count 1 -format full_clock_expanded -digits 3 > $out/setup_ff_to_wdl.rpt
report_checks -path_delay max -from $wdl -to $row_d -group_path_count 1 -format full_clock_expanded -digits 3 > $out/setup_wdl_to_row_worst.rpt
report_checks -path_delay max -to $row_d -group_path_count 1536 -endpoint_path_count 1 -format end -digits 3 > $out/setup_row_d_end.rpt
# 3. clock-gating checks on the 96 gates
report_checks -path_delay max -to $icg_gate -group_path_count 96 -endpoint_path_count 1 -format end -digits 3 > $out/gating_setup_end.rpt
report_checks -path_delay min -to $icg_gate -group_path_count 96 -endpoint_path_count 1 -format end -digits 3 > $out/gating_hold_end.rpt
report_checks -path_delay min -to $icg_gate -group_path_count 1 -format full_clock_expanded -digits 3 > $out/gating_hold_worst.rpt
# 4. latch -> FF read paths (row Q launch)
report_checks -path_delay max -from $row -group_path_count 1 -format full_clock_expanded -digits 3 > $out/setup_row_to_ff_worst.rpt
report_checks -path_delay min -from $row -group_path_count 1 -format full_clock_expanded -digits 3 > $out/hold_row_to_ff_worst.rpt
# 5. whole design
report_worst_slack -max > $out/wns.txt; report_worst_slack -min >> $out/wns.txt
report_tns >> $out/wns.txt
report_checks -path_delay max -group_path_count 5 -format end -digits 3 > $out/top_setup.rpt
report_checks -path_delay min -group_path_count 5 -format end -digits 3 > $out/top_hold.rpt
# 6. sensitivity of the falling-edge race to gated-clock latency (row GATE later than wd_l GATE_N)
set row_g [pins_of $row GATE]
set f [open $out/skew_sweep.txt w]
foreach L {0.0 0.1 0.2 0.3 0.4 0.5 0.6 0.8 1.0 1.5 2.0} {
  set_clock_latency $L $row_g
  set p [find_timing_paths -path_delay min -from $wdl -to $row_d -group_path_count 1]
  set s [get_property [lindex $p 0] slack]
  puts $f "row GATE latency $L ns: worst wd_l -> row hold slack [format %.3f $s] ns"
}
set_clock_latency 0 $row_g
close $f
