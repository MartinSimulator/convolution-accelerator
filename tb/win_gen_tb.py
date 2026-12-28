# This testbench is for the window generator module

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly, FallingEdge

@cocotb.test()
async def feed_normal_image(dut):
    width = int(dut.width.value)
    height = int(dut.height.value)

    # create an image with pixel values ranging from 0 to 255
    # [[0, 1, ..., 255, 0, ...], [128, 129, ..., 255, 0, ...], ... ]]
    image = [[(r*width+c)%256 for c in range(width)] for r in range(height)]

    dut.rst.value = 0
    dut.pixel_valid.value = 1
    dut.pixel_in.value = image[0][0]

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    for row in image:
        for pixel in row:
            await FallingEdge(dut.clk)
            dut.pixel_in.value = pixel
            dut.pixel_valid.value = 1

            await RisingEdge(dut.clk)
            await ReadOnly()
            
            
            
            
    