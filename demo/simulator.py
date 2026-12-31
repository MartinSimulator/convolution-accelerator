import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly

import os
import json
from pathlib import Path

@cocotb.test()
async def process_image(dut):

    data = json.loads(Path(os.environ["DEMO_INPUT"]).read_text())

    image = data["pixels"]
    kernel = data["kernel"]

    width = int(dut.W.value)
    height = int(dut.H.value)

    assert len(image) == width * height, "Image size does not match width and height"

    dut.rst.value = 1
    dut.pixel_valid.value = 0
    dut.pixel_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    packed_kernel = 0
    for coeff in kernel:
        packed_kernel = (packed_kernel << 8) | (coeff & 0xFF)

    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)

    dut.rst.value = 0
    dut.kernel_load.value = 1
    dut.kernel_in.value = packed_kernel

    await RisingEdge(dut.clk)

    result = []

    # Feed the image pixels into the DUT and collect the output
    for cycle in range(len(image) + 3):
        await FallingEdge(dut.clk)
        dut.kernel_load.value = 0

        if cycle < len(image):
            dut.pixel_valid.value = 1
            dut.pixel_in.value = image[cycle]
        else:
            dut.pixel_valid.value = 0
            dut.pixel_in.value = 0

        await RisingEdge(dut.clk)
        await ReadOnly()

        if dut.output_valid.value:
            result.append(dut.output_out.value.to_signed())

    # output should be one ring of pixels smaller than the input image
    assert len(result) == (width-2) * (height-2), "Output size does not match expected size"

    Path(os.environ["DEMO_OUTPUT"]).write_text(json.dumps(result))


