read_liberty $::env(LIB); read_verilog $::env(NET); link_design tt_um_hashinisraq_protoemu; read_sdc $::env(SDC)
set row [get_cells -hier -filter "ref_name == sg13cmos5l_dlhq_1"]
set d {}; foreach c $row { lappend d [get_pins [get_full_name $c]/D] }
puts "row latches [llength $row]"
report_checks -path_delay max -to $d -group_path_count 1536 -endpoint_path_count 1 -format end -digits 3 > r1b_row_d_setup_end.rpt
report_checks -path_delay max -to $d -group_path_count 1 -format full_clock_expanded -digits 3
