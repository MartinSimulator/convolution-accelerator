SIM = icarus
TOPLEVEL_LANG = verilog

DUT ?= win_gen

W ?= 5
H ?= 5

VERILOG_SOURCES = $(abspath ../src/$(DUT).sv)
COCOTB_TOPLEVEL = $(DUT)
COCOTB_TEST_MODULES = $(DUT)_tb

SIM_BUILD = sim_build/$(DUT)_$(W)x$(H)

ifneq ($(DUT),conv_core)
	COMPILE_ARGS += -P$(DUT).W=$(W) -P$(DUT).H=$(H)
endif

COMPILE_ARGS += -g2012

include $(shell cocotb-config --makefiles)/Makefile.sim
