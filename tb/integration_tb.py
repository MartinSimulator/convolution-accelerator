# This testbench is used to verify the functionality of the top level module conv_accelerator

from random import Random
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
    image = [i%256 for i in range(width * height)]
    coeffs = [0, 0, 0, 0, 1, 0, 0, 0, 0]
    kernel = [i*16 for i in coeffs]
    expected_output = reference_convolution(image, kernel, width, height)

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

# Testbench for asymmetric kernel convolution functionality
@cocotb.test()
async def asymmetric_kernel_tb(dut):
    width = int(dut.W.value)
    height = int(dut.H.value)

    # Define input image and kernel
    rand = Random(42)
    image = [rand.randrange(256) for _ in range(width * height)]
    coeffs = [1, 2, 1, 4, -1, 0, -5, 5, 0]
    kernel = [i*16 for i in coeffs]
    expected_output = reference_convolution(image, kernel, width, height)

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

        # verify pipeline latency
        source_cycle = cycle - 3
        r,c = divmod(source_cycle, width)
        if (0 <= source_cycle < len(image) and r >= 2 and c >= 2):
            assert int(dut.output_valid.value) == 1, f"Output valid should be 1 at cycle {cycle} for source pixel ({r},{c})"

    assert actual_output == expected_output, f"Expected output {expected_output}, but got {actual_output}"

# Testbench for input with bubbles
@cocotb.test()
async def input_bubbles_tb(dut):
    width = int(dut.W.value)
    height = int(dut.H.value)

    # Define input image and kernel
    image = [i%256 for i in range(width * height)]
    coeffs = [0, 0, 0, 0, 1, 0, 0, 0, 0]
    kernel = [i*16 for i in coeffs]
    expected_output = reference_convolution(image, kernel, width, height)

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

        # insert bubbles in the input stream at cycles that are multiples of 10 or 7
        if (cycle % 10 == 0 or cycle % 7 == 0) and (cycle < len(image)):
            dut.pixel_valid.value = 0
            await RisingEdge(dut.clk)
            await ReadOnly()
            # check if the output is valid and capture it if it is
            if dut.output_valid.value == 1:
                actual_output.append(dut.output_out.value.to_signed())
            await FallingEdge(dut.clk)
        
        # provide the pixel input to the DUT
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

