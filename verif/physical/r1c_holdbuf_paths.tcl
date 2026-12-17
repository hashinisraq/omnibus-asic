read_liberty $::env(LIB); read_verilog $::env(NET); link_design tt_um_hashinisraq_protoemu; read_spef $::env(SPEF); read_sdc $::env(SDC)
set wdl [get_cells -hier -filter "ref_name == sg13cmos5l_dllrq_1"]
set row [get_cells -hier -filter "ref_name == sg13cmos5l_dlhq_1"]
set rd {}; foreach c $row { lappend rd [get_pins [get_full_name $c]/D] }
set wd {}; foreach c $wdl { lappend wd [get_pins [get_full_name $c]/D] }
report_checks -path_delay min -from $wdl -to $rd -group_path_count 1536 -endpoint_path_count 1 -format full -digits 3 > rowpaths_full.rpt
report_checks -path_delay min -to $wd -group_path_count 16 -endpoint_path_count 1 -format full -digits 3 > wdlpaths_full.rpt
