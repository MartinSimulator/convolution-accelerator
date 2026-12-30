SIM = icarus
TOPLEVEL_LANG = verilog

DUT ?= conv_core

VERILOG_SOURCES = $(abspath ../src/$(DUT).sv)
COCOTB_TOPLEVEL = $(DUT)
COCOTB_TEST_MODULES = $(DUT)_tb

SIM_BUILD = sim_build/$(DUT)

COMPILE_ARGS += -g2012

include $(shell cocotb-config --makefiles)/Makefile.sim
