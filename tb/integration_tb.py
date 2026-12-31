# This testbench is used to verify the functionality of the top level module conv_accelerator

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly, FallingEdge

# reference implementation of convolution for verification
def reference_convolution(image, kernel):
    height = len(image)
    width = len(image[0])
    output = []

    for r in range(height-2):
        for c in range(width-2):
            sum = 0

            for kr in range(3):
                for kc in range(3):
                    sum += image[r+kr][c+kc] * kernel[kr][kc]
            output.append(sum)
    return output

# Testbench for reset functionality
@cocotb.test()
async def rst_tb(dut):

    dut.rst.value = 1
    dut.pixel_valid.value = 0
    dut.pixel_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await ReadOnly()
    assert dut.pixel_out.value == 0, "Pixel out should be 0 after reset"
    assert dut.pixel_valid_out.value == 0, "Pixel valid out should be 0 after reset"
    assert dut.kernel_out.value == 0, "Kernel out should be 0 after reset"
    assert dut.kernel_valid_out.value == 0, "Kernel valid out should be 0 after reset"

# Testbench for identity convolution functionality
@cocotb.test()
async def identity_integration_tb(dut):
    # Define input image and kernel
    image = [[i+j for i in range(5)] for j in range(5)]
    kernel = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
    expected_output = reference_convolution(image, kernel)

    dut.rst.value = 1
    dut.pixel_valid.value = 0
    dut.pixel_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    await RisingEdge(dut.clk)
    dut.rst.value = 0
    dut.kernel_load.value = 1
    dut.kernel_in.value = kernel
