# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
# Gate-level SDF simulation (M2 G4), Icarus Verilog with specify / SDF annotation.
#   make NETLIST=<final/nl/*.nl.v> SDF=<prepared.sdf> SDF_CORNER=<name> MODELS=<dir>
# MODELS and SDF come from prep.py (run_gl_sdf.sh does all of it): the IHP sg13cmos5l cell
# models with timing checks removed, and the post-route SDF with interconnect folded into
# IOPATH. NOSDF=1 runs the same netlist without annotation (zero delay), as a reference.
# MON_SELFTEST=1 injects a 1 ns pulse into the monitored outputs (monitor sensitivity check).
SIM ?= icarus
TOPLEVEL_LANG ?= verilog
TOPLEVEL = tb
COCOTB_TEST_MODULES = test_gl_sdf
SIM_BUILD = sim_build/$(or $(SDF_CORNER),nosdf)
VERILOG_SOURCES = $(MODELS)/sg13cmos5l_udp.v $(MODELS)/sg13cmos5l_stdcell.v \
                  $(NETLIST) $(PWD)/tb_sdf.v
COMPILE_ARGS += -gspecify
ifneq ($(NOSDF),1)
COMPILE_ARGS += -DSDF_FILE=\"$(SDF)\"
endif
ifeq ($(MON_SELFTEST),1)
COMPILE_ARGS += -DMON_SELFTEST
endif
# GL_DUMP=<file.vcd> DUMP_T0=<ns> DUMP_T1=<ns>: debug waveform windows (tb_sdf.v), off by default.
ifneq ($(GL_DUMP),)
COMPILE_ARGS += -DGL_DUMP=\"$(GL_DUMP)\" -DDUMP_T0=$(DUMP_T0) -DDUMP_T1=$(DUMP_T1)
endif
export SDF_CORNER GLITCH_OUT MON_SELFTEST
include $(shell cocotb-config --makefiles)/Makefile.sim
