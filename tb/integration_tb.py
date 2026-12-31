# This testbench is used to verify the functionality of the top level module conv_accelerator

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly, FallingEdge

# reference implementation of convolution for verification
def reference_convolution(image, kernel, width, height):
    output = []
    for r in range(height-2):
        for c in range(width-2):
            sum = 0
            for kr in range(3):
                for kc in range(3):
                    pix = image[(r+kr) * width + (c+kc)]
                    coeff = kernel[kr * 3 + kc]
                    sum += pix * coeff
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
    await FallingEdge(dut.clk)
    assert dut.output_out.value == 0, "Pixel out should be 0 after reset"
    assert dut.output_valid.value == 0, "Pixel valid out should be 0 after reset"

# Testbench for identity convolution functionality
@cocotb.test()
async def identity_integration_tb(dut):
    width = int(dut.W.value)
    height = int(dut.H.value)

    # Define input image and kernel
    image = [i for i in range(width * height)]
    coeffs = [0, 0, 0, 0, 1, 0, 0, 0, 0]
    kernel = [i*16 for i in coeffs]
    expected_output = reference_convolution(image, kernel, 5, 5)

    dut.rst.value = 1
    dut.pixel_valid.value = 0
    dut.pixel_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    packed_kernel = 0
    for coeff in kernel:
        packed_kernel = (packed_kernel << 8) | (coeff & 0xFF)

    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    dut.kernel_load.value = 1
    dut.kernel_in.value = packed_kernel

    actual_output = []

    for cycle in range(len(image) + 3):
        await FallingEdge(dut.clk)
        dut.kernel_load.value = 0

        if cycle < len(image):
            dut.pixel_in.value = image[cycle]
            dut.pixel_valid.value = 1
        else: 
            dut.pixel_in.value = 0
            dut.pixel_valid.value = 0

        await RisingEdge(dut.clk)
        await ReadOnly()

        if dut.output_valid.value == 1:
            actual_output.append(dut.output_out.value.to_signed())

    assert actual_output == expected_output, f"Expected output {expected_output}, but got {actual_output}"
