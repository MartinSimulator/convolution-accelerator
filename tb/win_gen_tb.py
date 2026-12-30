# This testbench is for the window generator module

import cocotb
from random import Random
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly, FallingEdge

# Test the window generator with a normal image (no pixel_valid=0 in the middle of the image)
@cocotb.test()
async def feed_normal_image(dut):

    dut.rst.value = 1
    dut.pixel_valid.value = 0
    dut.pixel_in.value = 0

    width = int(dut.W.value)
    height = int(dut.H.value)

    # create reproducible pixel values without the repeating row pattern
    rng = Random(42)
    image = [[rng.randrange(256) for c in range(width)] for r in range(height)]

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    for r, row in enumerate(image):
        for c, pixel in enumerate(row):
            await FallingEdge(dut.clk)
            dut.pixel_in.value = pixel
            dut.pixel_valid.value = 1

            await RisingEdge(dut.clk)
            await ReadOnly()

            # check if the window_valid signal is correct
            expected_valid = r >= 2 and c >= 2
            assert dut.window_valid.value == expected_valid, f"Window valid signal is incorrect at pixel ({r}, {c}). Expected: {expected_valid}, Got: {dut.window_valid.value}"

            # check if the window output is correct
            if expected_valid:
                expected_pixels = [
                    image[r-2][c-2], image[r-2][c-1], image[r-2][c],
                    image[r-1][c-2], image[r-1][c-1], image[r-1][c],
                    image[r][c-2],   image[r][c-1],   image[r][c]
                ]
                expected_window = 0
                for pixel in expected_pixels:
                    expected_window = (expected_window << 8) | pixel

                actual_window = int(dut.window_out.value)
                assert actual_window == expected_window, f"Window mismatch at ({r}, {c}). Expected: {expected_window}, Got: {actual_window}"

    await FallingEdge(dut.clk)
    dut.pixel_valid.value = 0

    await RisingEdge(dut.clk)
    await ReadOnly()
    assert dut.window_valid.value == 0, f"Window valid signal should be 0 after all pixels are fed. Got: {dut.window_valid.value}"           
            
# Test the window generator with an image that has pixel_valid=0 in the middle of the image
@cocotb.test()
async def feed_normal_image_with_bubbles(dut):

    dut.rst.value = 1
    dut.pixel_valid.value = 0
    dut.pixel_in.value = 0

    width = int(dut.W.value)
    height = int(dut.H.value)

    # create reproducible pixel values without the repeating row pattern
    rng = Random(42)
    image = [[rng.randrange(256) for c in range(width)] for r in range(height)]

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # insert bubbles before startup, active windows, and a row boundary
    bubbles = {
        (0, 0),
        (2, 2),
        (2, min(3, width - 1)),
        (max(2, height // 2), max(2, width // 2)),
        (height - 1, 0),
        (height - 1, width - 1),
    }

    for r, row in enumerate(image):
        for c, pixel in enumerate(row):

            # if the current pixel is in the bubbles set, set pixel_valid to 0 for one cycle
            if (r, c) in bubbles:
                await FallingEdge(dut.clk)
                dut.pixel_valid.value = 0
                dut.pixel_in.value = 255 
                await RisingEdge(dut.clk)
                await ReadOnly()
                assert dut.window_valid.value == 0, f"Window valid signal should be 0 when pixel_valid=0 at pixel ({r}, {c}). Got: {dut.window_valid.value}"

            await FallingEdge(dut.clk)
            dut.pixel_in.value = pixel
            dut.pixel_valid.value = 1

            await RisingEdge(dut.clk)
            await ReadOnly()

            # check if the window_valid signal is correct
            expected_valid = r >= 2 and c >= 2
            assert dut.window_valid.value == expected_valid, f"Window valid signal is incorrect at pixel ({r}, {c}). Expected: {expected_valid}, Got: {dut.window_valid.value}"

            # check if the window output is correct
            if expected_valid:
                expected_pixels = [
                    image[r-2][c-2], image[r-2][c-1], image[r-2][c],
                    image[r-1][c-2], image[r-1][c-1], image[r-1][c],
                    image[r][c-2],   image[r][c-1],   image[r][c]
                ]
                expected_window = 0
                for pixel in expected_pixels:
                    expected_window = (expected_window << 8) | pixel

                actual_window = int(dut.window_out.value)
                assert actual_window == expected_window, f"Window mismatch at ({r}, {c}). Expected: {expected_window}, Got: {actual_window}"

    await FallingEdge(dut.clk)
    dut.pixel_valid.value = 0

    await RisingEdge(dut.clk)
    await ReadOnly()
    assert dut.window_valid.value == 0, f"Window valid signal should be 0 after all pixels are fed. Got: {dut.window_valid.value}"
