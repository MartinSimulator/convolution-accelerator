SIM = icarus
TOPLEVEL_LANG = verilog

DUT ?= conv_accelerator
W ?= 5
H ?= 5

COCOTB_TOPLEVEL = $(DUT)

SIM_BUILD = sim_build/$(DUT)_$(W)x$(H)

ifeq ($(DUT),conv_accelerator)
	VERILOG_SOURCES = $(abspath ../src/win_gen.sv \
                                 ../src/conv_core.sv \
                                 ../src/conv_accelerator.sv)
	COCOTB_TEST_MODULES = integration_tb
else
	VERILOG_SOURCES = $(abspath ../src/$(DUT).sv)
	COCOTB_TEST_MODULES = $(DUT)_tb
endif

SIM_BUILD = sim_build/$(DUT)_$(W)x$(H)

ifneq ($(DUT),conv_core)
	COMPILE_ARGS += -P$(DUT).W=$(W) -P$(DUT).H=$(H)
endif

COMPILE_ARGS += -g2012

include $(shell cocotb-config --makefiles)/Makefile.sim
