SIM = icarus
TOPLEVEL_LANG = verilog

VERILOG_SOURCES = $(abspath ../src/win_gen.sv)
COCOTB_TOPLEVEL = win_gen
COCOTB_TEST_MODULES = win_gen_tb

COMPILE_ARGS += -g2012

include $(shell cocotb-config --makefiles)/Makefile.sim
