# This testbench is for the convolution core module

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly, FallingEdge

# Test the convolution core with an identity kernel
@cocotb.test()
async def test_identity_kernel(dut):

    dut.rst.value = 1
    dut.window_valid.value = 0
    dut.window_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    # wait for a few clock cycles to see that reset is asserted
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Output should be invalid during reset"
    assert int(dut.output_out.value) == 0, "Output should be zero during reset"

    # load the identity kernel with the center coefficient set to 1.0
    # coefficients have four fractional bits, so 1.0 is stored as 16
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    dut.kernel_in.value = 16 << 32
    dut.kernel_load.value = 1

    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Loading a kernel should not produce a valid output"

    # test every possible center pixel with different surrounding pixel values
    center_pixels = list(range(256))
    expected_outputs = [pixel << 4 for pixel in center_pixels]

    # feed one window per cycle, then allow the pipeline to drain
    for cycle in range(len(center_pixels) + 3):
        await FallingEdge(dut.clk)
        dut.kernel_load.value = 0
        dut.kernel_in.value = 0

        if cycle < len(center_pixels):
            pixels = [(cycle * 37 + i * 29 + 11) % 256 for i in range(9)]
            pixels[4] = center_pixels[cycle]

            # pack the window from top-left at the MSB to bottom-right at the LSB
            window = 0
            for pixel in pixels:
                window = (window << 8) | pixel

            dut.window_in.value = window
            dut.window_valid.value = 1
        else:
            dut.window_in.value = 0
            dut.window_valid.value = 0

        await RisingEdge(dut.clk)
        await ReadOnly()

        # an input reaches the output on the third rising edge, counting its accepting edge
        output_index = cycle - 2
        expected_valid = 0 <= output_index < len(expected_outputs)
        assert int(dut.output_valid.value) == int(expected_valid), (
            f"Output valid signal is incorrect at cycle {cycle}. "
            f"Expected: {expected_valid}, Got: {dut.output_valid.value}"
        )

        # the identity kernel preserves the center pixel with four fractional bits
        if expected_valid:
            expected_output = expected_outputs[output_index]
            actual_output = dut.output_out.value.to_signed()
            assert actual_output == expected_output, (
                f"Identity output is incorrect for center pixel {center_pixels[output_index]}. "
                f"Expected: {expected_output}, Got: {actual_output}"
            )

# Test the convolution core with a sharpening kernel
@cocotb.test()
async def test_sharpening_kernel(dut):

    dut.rst.value = 1
    dut.window_valid.value = 0
    dut.window_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    # wait for a few clock cycles to see that reset is asserted
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Output should be invalid during reset"
    assert int(dut.output_out.value) == 0, "Output should be zero during reset"

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    coefficients = [0, -1, 0, -1, 5, -1, 0, -1, 0]
    kernel_values = [coeff*16 for coeff in coefficients]
    packed_kernel = 0
    for coeff in kernel_values:
        packed_kernel = (packed_kernel << 8) | (coeff & 0xFF)
    dut.kernel_in.value = packed_kernel
    dut.kernel_load.value = 1

    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Loading a kernel should not produce a valid output"

    windows = [[100] * 9, [0, 0, 0, 0, 255, 0, 0, 0, 0],
    [0, 255, 0, 255, 0, 255, 0, 255, 0],
    [10, 20, 30, 40, 50, 60, 70, 80, 90]]
    expected_outputs = [sum(pixel*coeff for pixel, coeff in zip(pixel, kernel_values)) for pixel in windows]

    # feed one window per cycle, then allow the pipeline to drain
    for cycle in range(len(windows) + 3):
        await FallingEdge(dut.clk)
        dut.kernel_load.value = 0
        dut.kernel_in.value = 0

        if cycle < len(windows):
            pixels = windows[cycle]

            # pack the window from top-left at the MSB to bottom-right at the LSB
            window = 0
            for pixel in pixels:
                window = (window << 8) | pixel

            dut.window_in.value = window
            dut.window_valid.value = 1
        else:
            dut.window_in.value = 0
            dut.window_valid.value = 0

        await RisingEdge(dut.clk)
        await ReadOnly()

        # an input reaches the output on the third rising edge, counting its accepting edge
        output_index = cycle - 2
        expected_valid = 0 <= output_index < len(expected_outputs)
        assert int(dut.output_valid.value) == int(expected_valid), (
            f"Sharpening output is incorrect for window {output_index}. "
            f"Expected: {expected_valid}, Got: {dut.output_valid.value}"
        )

        if expected_valid:
            expected_output = expected_outputs[output_index]
            actual_output = dut.output_out.value.to_signed()
            assert actual_output == expected_output, (
                f"Sharpening output is incorrect for window {windows[output_index]}. "
                f"Expected: {expected_output}, Got: {actual_output}"
            )


# Test the convolution core with an asymmetric kernel
@cocotb.test()
async def test_asymmetric_kernel(dut):

    dut.rst.value = 1
    dut.window_valid.value = 0
    dut.window_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    # wait for a few clock cycles to see that reset is asserted
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Output should be invalid during reset"
    assert int(dut.output_out.value) == 0, "Output should be zero during reset"

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    coefficients = [1, 2, 0, -1, 0, -2, 0, -1, 3]
    kernel_values = [coeff*16 for coeff in coefficients]
    packed_kernel = 0
    for coeff in kernel_values:
        packed_kernel = (packed_kernel << 8) | (coeff & 0xFF)
    dut.kernel_in.value = packed_kernel
    dut.kernel_load.value = 1

    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Loading a kernel should not produce a valid output"

    windows = [[100] * 9, [0, 0, 0, 0, 255, 0, 0, 0, 0],
    [0, 255, 0, 255, 0, 255, 0, 255, 0],
    [10, 20, 30, 40, 50, 60, 70, 80, 90]]
    expected_outputs = [sum(pixel*coeff for pixel, coeff in zip(pixel, kernel_values)) for pixel in windows]

    # feed one window per cycle, then allow the pipeline to drain
    for cycle in range(len(windows) + 3):
        await FallingEdge(dut.clk)
        dut.kernel_load.value = 0
        dut.kernel_in.value = 0

        if cycle < len(windows):
            pixels = windows[cycle]

            # pack the window from top-left at the MSB to bottom-right at the LSB
            window = 0
            for pixel in pixels:
                window = (window << 8) | pixel

            dut.window_in.value = window
            dut.window_valid.value = 1
        else:
            dut.window_in.value = 0
            dut.window_valid.value = 0

        await RisingEdge(dut.clk)
        await ReadOnly()

        # an input reaches the output on the third rising edge, counting its accepting edge
        output_index = cycle - 2
        expected_valid = 0 <= output_index < len(expected_outputs)
        assert int(dut.output_valid.value) == int(expected_valid), (
            f"Asymmetric output is incorrect for window {output_index}. "
            f"Expected: {expected_valid}, Got: {dut.output_valid.value}"
        )

        if expected_valid:
            expected_output = expected_outputs[output_index]
            actual_output = dut.output_out.value.to_signed()
            assert actual_output == expected_output, (
                f"Assymetric output is incorrect for window {windows[output_index]}. "
                f"Expected: {expected_output}, Got: {actual_output}"
            )

# Test the convolution core with a fractional kernel
@cocotb.test()
async def test_fractional_kernel(dut):

    dut.rst.value = 1
    dut.window_valid.value = 0
    dut.window_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    # wait for a few clock cycles to see that reset is asserted
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Output should be invalid during reset"
    assert int(dut.output_out.value) == 0, "Output should be zero during reset"

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    kernel_values = [1, 2, 0, -1, 0, -2, 0, -1, 3]
    packed_kernel = 0
    for coeff in kernel_values:
        packed_kernel = (packed_kernel << 8) | (coeff & 0xFF)
    dut.kernel_in.value = packed_kernel
    dut.kernel_load.value = 1

    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Loading a kernel should not produce a valid output"

    windows = [[100] * 9, [0, 0, 0, 0, 255, 0, 0, 0, 0],
    [0, 255, 0, 255, 0, 255, 0, 255, 0],
    [10, 20, 30, 40, 50, 60, 70, 80, 90]]
    expected_outputs = [sum(pixel*coeff for pixel, coeff in zip(pixel, kernel_values)) for pixel in windows]

    # feed one window per cycle, then allow the pipeline to drain
    for cycle in range(len(windows) + 3):
        await FallingEdge(dut.clk)
        dut.kernel_load.value = 0
        dut.kernel_in.value = 0

        if cycle < len(windows):
            pixels = windows[cycle]

            # pack the window from top-left at the MSB to bottom-right at the LSB
            window = 0
            for pixel in pixels:
                window = (window << 8) | pixel

            dut.window_in.value = window
            dut.window_valid.value = 1
        else:
            dut.window_in.value = 0
            dut.window_valid.value = 0

        await RisingEdge(dut.clk)
        await ReadOnly()

        # an input reaches the output on the third rising edge, counting its accepting edge
        output_index = cycle - 2
        expected_valid = 0 <= output_index < len(expected_outputs)
        assert int(dut.output_valid.value) == int(expected_valid), (
            f"Fractional output is incorrect for window {output_index}. "
            f"Expected: {expected_valid}, Got: {dut.output_valid.value}"
        )

        if expected_valid:
            expected_output = expected_outputs[output_index]
            actual_output = dut.output_out.value.to_signed()
            assert actual_output == expected_output, (
                f"Fractional output is incorrect for window {windows[output_index]}. "
                f"Expected: {expected_output}, Got: {actual_output}" )

# Test the convolution core with the positive extreme kernel/pixel values
@cocotb.test()
async def test_positive_extreme(dut):

    dut.rst.value = 1
    dut.window_valid.value = 0
    dut.window_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    # wait for a few clock cycles to see that reset is asserted
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Output should be invalid during reset"
    assert int(dut.output_out.value) == 0, "Output should be zero during reset"

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    kernel_values = [127, 127, 127, 127, 127, 127, 127, 127, 127]
    packed_kernel = 0
    for coeff in kernel_values:
        packed_kernel = (packed_kernel << 8) | (coeff & 0xFF)
    dut.kernel_in.value = packed_kernel
    dut.kernel_load.value = 1

    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Loading a kernel should not produce a valid output"

    windows = [[255] * 9]
    expected_outputs = [sum(pixel*coeff for pixel, coeff in zip(pixel, kernel_values)) for pixel in windows]

    # feed one window per cycle, then allow the pipeline to drain
    for cycle in range(len(windows) + 3):
        await FallingEdge(dut.clk)
        dut.kernel_load.value = 0
        dut.kernel_in.value = 0

        if cycle < len(windows):
            pixels = windows[cycle]

            # pack the window from top-left at the MSB to bottom-right at the LSB
            window = 0
            for pixel in pixels:
                window = (window << 8) | pixel

            dut.window_in.value = window
            dut.window_valid.value = 1
        else:
            dut.window_in.value = 0
            dut.window_valid.value = 0

        await RisingEdge(dut.clk)
        await ReadOnly()

        # an input reaches the output on the third rising edge, counting its accepting edge
        output_index = cycle - 2
        expected_valid = 0 <= output_index < len(expected_outputs)
        assert int(dut.output_valid.value) == int(expected_valid), (
            f"Positive Extreme output is incorrect for window {output_index}. "
            f"Expected: {expected_valid}, Got: {dut.output_valid.value}"
        )

        if expected_valid:
            expected_output = expected_outputs[output_index]
            actual_output = dut.output_out.value.to_signed()
            assert actual_output == expected_output, (
                f"Positive Extreme output is incorrect for window {windows[output_index]}. "
                f"Expected: {expected_output}, Got: {actual_output}"
                )            

# Test the convolution core with the negative extreme kernel/pixel values
@cocotb.test()
async def test_negative_extreme(dut):

    dut.rst.value = 1
    dut.window_valid.value = 0
    dut.window_in.value = 0
    dut.kernel_load.value = 0
    dut.kernel_in.value = 0

    cocotb.start_soon(
        Clock(dut.clk, 10, unit="ns").start()
    )

    # wait for a few clock cycles to see that reset is asserted
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Output should be invalid during reset"
    assert int(dut.output_out.value) == 0, "Output should be zero during reset"

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    kernel_values = [-128, -128, -128, -128, -128, -128, -128, -128, -128]
    packed_kernel = 0
    for coeff in kernel_values:
        packed_kernel = (packed_kernel << 8) | (coeff & 0xFF)
    dut.kernel_in.value = packed_kernel
    dut.kernel_load.value = 1

    await RisingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.output_valid.value) == 0, "Loading a kernel should not produce a valid output"

    windows = [[255] * 9]
    expected_outputs = [sum(pixel*coeff for pixel, coeff in zip(pixel, kernel_values)) for pixel in windows]

    # feed one window per cycle, then allow the pipeline to drain
    for cycle in range(len(windows) + 3):
        await FallingEdge(dut.clk)
        dut.kernel_load.value = 0
        dut.kernel_in.value = 0

        if cycle < len(windows):
            pixels = windows[cycle]

            # pack the window from top-left at the MSB to bottom-right at the LSB
            window = 0
            for pixel in pixels:
                window = (window << 8) | pixel

            dut.window_in.value = window
            dut.window_valid.value = 1
        else:
            dut.window_in.value = 0
            dut.window_valid.value = 0

        await RisingEdge(dut.clk)
        await ReadOnly()

        # an input reaches the output on the third rising edge, counting its accepting edge
        output_index = cycle - 2
        expected_valid = 0 <= output_index < len(expected_outputs)
        assert int(dut.output_valid.value) == int(expected_valid), (
            f"Negative Extreme output is incorrect for window {output_index}. "
            f"Expected: {expected_valid}, Got: {dut.output_valid.value}"
        )

        if expected_valid:
            expected_output = expected_outputs[output_index]
            actual_output = dut.output_out.value.to_signed()
            assert actual_output == expected_output, (
                f"Negative Extreme output is incorrect for window {windows[output_index]}. "
                f"Expected: {expected_output}, Got: {actual_output}"
                )