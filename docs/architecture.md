# Convolution Accelerator Architecture

This document contains the considerations and decisions I made for this project.

## Contents

- [Convolution Accelerator Architecture](#convolution-accelerator-architecture)
  - [Contents](#contents)
  - [Window Generator](#window-generator)
    - [Frame Buffer vs Line Buffers](#frame-buffer-vs-line-buffers)
    - [Shift Register Line Buffers vs Circular Line Buffers](#shift-register-line-buffers-vs-circular-line-buffers)
    - [Border Handling](#border-handling)
    - [Control Logic](#control-logic)
    - [Image Size](#image-size)
  - [Kernel Configuration](#kernel-configuration)
    - [Fixed vs. Configurable Kernel](#fixed-vs-configurable-kernel)
    - [Coefficient Representation](#coefficient-representation)
    - [Kernel Loading](#kernel-loading)
  - [Multiplication](#multiplication)
    - [Multipliers](#multipliers)
    - [Signed Arithmetic](#signed-arithmetic)
    - [Fixed-Point Arithmetic](#fixed-point-arithmetic)
    - [Pipelining \& Control Logic](#pipelining--control-logic)
  - [Adder Tree](#adder-tree)
    - [Summation Architectures](#summation-architectures)
    - [Intermediate Bit Widths](#intermediate-bit-widths)
    - [Pipeline Placement](#pipeline-placement)
  - [Convolution Engine Architecture](#convolution-engine-architecture)
  - [Output Formatting](#output-formatting)
  - [System Integration](#system-integration)
  - [Testing](#testing)
    - [CocoTB](#cocotb)
    - [Rising and Falling Edges](#rising-and-falling-edges)
    - [Reference Models](#reference-models)
  - [LLMs](#llms)

## Window Generator

The window generator module is the part of the accelerator that is responsible for convering a stream of individual 8-bit pixels into 3x3 windows that 9 parallel multipliers can consume.

### Frame Buffer vs Line Buffers

- Full Image Storage (frame buffer)
  - for an image of width W, the memory address of a pixel is: addr = rW + c
  - this approach allows easy random access to any pixel, straightforward boundary handling, arbitrary traversal order, and the image can be processed multiple times without retransmission
  - the main disadvantages of this approach are that it requires storage for the entire image, it introduces latency because it requires loading the complete frame before processing, and retrieving nine pixels simultaneously requires sufficient memory read bandwidth (HW memory has a limited number of read ports)
- Line Buffers
  - a line buffer stores one row of pixels and delays the input stream by one image width
  - for a 3x3 kernel, we need access to 3 image rows simultaneously (current and previous 2 rows)
  - if x[n] is our current pixel, we can obtain x[n] (curr row), x[n-W] (prev row), and x[n-2W] (row before prev)
  - the line buffers give us 3 vertically aligned pixels so we can use 2 horizontal delay registers for each row to retain the previous two columns
  - this approach allows us to reuse 6 pixels between horizontally adjacent valid windows within a row
  - this approach gives us a few advantages like only one location in each buffer needs to be updated per accepted pixel (only for circular line buffers), we can map more naturally to FPGA RAM or ASIC memory resources, and it scales better for wider images
  - the main disadvantages are that it requires address and wraparound logic, it has to account for memory read latency, and read before write behavior needs to be well defined
- Decision
  - For a 640 x 480 grayscale image, a full frame buffer requires 307,200 (640x480) Bytes whereas two line buffers and six horizontal delay registers require only 1,286 (2x640 + 6) Bytes.
  - In light of the memory savings, I think the best decision is to use line buffers.
    However, there are a couple ways to implement it.

### Shift Register Line Buffers vs Circular Line Buffers

- the first way is using shift registers
  - we simply use a chain of W 8b registers where simply shift every register down one when we accept a new pixel.
  - It's intuitive and simple to implement, but can consume lots of flip-flop area and switching power
- the second way is using a circular memory buffer
  - we similarly use W 8b registers and keep an address to tell us the current column
  - when we accept a new pixel, we read and replace the pixel at the current column address and then increment the address so it points to the new input value
  - it lets us only update one location in the buffer for each new pixel, and can map more naturally to FPGA RAM or ASIC memory, but it requires address and wraparound logic, must account for memory latency, and we need to be particular about read-before-write behavior.
- Decision
  - for my initial implementation of this accelerator, I will use shift register line buffers because it is more intuitive and preserves most of the performance improvements we gain from using line buffers over a frame buffer
  - in the future, I may implement a circular line buffer and document performance improvements, but for the first design, shift register line buffers work

### Border Handling

- Because our uses the 3x3 grid around each pixel, we can't generate a valid sum for the edge pixels. As a result, our output image will have dimensions (W-2) x (H-2), removing the outer ring of pixels
- The alternative is padding where missing edge pixels are replaced with zeros or replicated boundary pixels which would allow us to retain original image dimensions, but I choose the first option for simpified window generator logic since the reduction in output image dimensions is acceptable for our intended application

### Control Logic

- Flow Control
  - we need a signal to indicate when an incoming pixel should be accepted (we can call this `pixel_valid`) and that pixel can be called `pixel_in`
  - line buffers, horizontal shift registers, and position counters only advance when a valid pixel is accepted
  - our output window `window_out` is sent when `window_valid` indicates the pixels form a complete window
  - a ready signal is not necessary since the multiplier can accept a new window each cycle (due to parallel multipliers)
- Position Tracking
  - we maintain row and column counters to track incoming pixel position within the image, incrementing the counters on each accepted pixel
- Window Validity
  - we generate a valid window only when an accepted pixel has row and column indices greater than or equal to 2
  - propogate `window_valid` alongside corresponding window data
- Reset
  - we'll use an active-high synchronous reset to reset position counters and invalidate pending outputs
  - resetting the entire line buffer storage isn't necessary since new pixels will overwrite them

### Image Size

- our line buffer depth depends on the image width so we can either define the image dimensions as SystemVerilog parameters, or we can make the dimensions configurable at runtime
- for the initial design, we'll stick with elaboration-time parameters to reduce complexity and potentially make them runtime-configurable in the future

## Kernel Configuration

This section of the document outlines architecture decisions made regarding the kernel that will be sent as an input to the convolution multiplication operation. Since we're performing the multiplication operation on a 3x3 window of pixels sorted sorted left to right, top to bottom, we will store our kernel values in the same configuration.

### Fixed vs. Configurable Kernel

- Fixed Kernel: hardcode the coefficients as constants in the RTL, potentially allowing synthesis to optimize arithmetic, but the changing the filter would require resynthesis
- Configurable Kernel: coefficients are stored in registers and supplied externally, allowing different filters using the same hardware, but requiring storage and general-purpose multipliers
- Decision: I choose a kernel that can be configured at runtime so the accerator is general purpose and I can more easily test different filters by simply changing register values

### Coefficient Representation

- Unsigned Integer: allows for simple arithmetic, but lacks negative coefficient representation
- Signed Integer: supports filters like edge detection and sharpening, but can't represent fractional coefficients
- Floating Point: allows for a large dynamic range and precision, but introduces lots of hardware complexity
- Signed Fixed Point: supports negative and fractional coefficients with integer arithmetic, but with limited range and precision
- Decision: I choose to use an 8-bit signed fixed point with 4 fractional bits, giving our coefficients a range of -8 to 7.9375. This gives us the ability to represent negative numbers, and since coefficients don't need to have a very large magnitude, we can introduce fractional bits for higher precision (coefficient resolution is 2^-4 = 0.0625)

### Kernel Loading

- Since we're simulating the accelerator, we can easily supply all 9 coefficients at once in a 72-bit packed registers with the same configuration as win_gen's `window_out` meaning the pixel at `window_out[71:64]` is multiplied with `kernel_in[71:64]`
- Sequential loading would require 9 clock cycles to load the entire kernel, but using parallel loading, we can load the entire kernel in a single clock cycle
- We load all 9 coefficients simultaneously when `kernel_load` is asserted at a rising clock edge -> keep it constant throughout frame processing and load a new kernel after the pipeline has been drained
- Perform cross-correlation directly in hardware

## Multiplication

This section addresses how we handle the multiplication portion of the operation.

### Multipliers

- Serial: using just 1 multiplier, minimize area, but cook our throughput at a minimum of 9 cycles between accepted windows
- Partially Parallel: using more multipliers (e.g., 3) we can strike a compromise between area and throughput (using our 3 multiplier case, we'd need minimum 3 cycles between accepted windows)
- Fully Parallel: with 9 multipliers, we have higher area, but we maximize throughput to accept a new window as fast as every clock cycle
- Decision: Since our window generator can give us a new window each cycle and we're currently only simulating the accelerator, I choose the fully parallel option to maintain maximized throughput

### Signed Arithmetic

- The signedness and size of different parts of the operation are as follows
  - Pixel: 8-bit, unsigned integer
  - Kernel Coefficient: 8-bit, signed, fixed=point
- In order to preserve signed arithmetic, we must treat the pixel value as signed. Since pixel can be as large as 255 (all ones in binary), we must zero-extend it by one bit to maintain the value represented and allow us to perform signed arithmetic
- We end up with the following
  - Extended Pixel: 9-bit, signed integer
  - Product: 17-bit, signed fixed-point (same # of fractional bits as the kernel coefficient)
- I chose 17 bits because even though you could get away with storing the extremes of the operation within 16 bits, the general full-width multiplication rule is 9+8 bits (width of each value being multiplied)

### Fixed-Point Arithmetic

- When multiplying fixed-point numbers, the number of fractional bits in the product is the sum of the fractional bits in each of the operands (for us 0 + 4 = 4)
- We don't need to perform the division by 16 in hardware, we'll let Python perform the output formatting at the end

### Pipelining & Control Logic

- All 9 multipliers are combinational --> outputs are captured by pipeline registers are rising clock edge
- `window_valid` is registered alongside the products as `product_valid` (since we only have a valid product when we received a valid window)
- The multiplication stage has a latency of one clock cycle and an initiation interval of one clock cycle (a new operation can be started )

## Adder Tree

### Summation Architectures

- Sequential Accumulator: use one adder to accumulate 9 products
  - This approach has a short combinational path, requiring only 1 adder, but it requires a counter, multiplexer, and accumulator register. It take 9 accumulation cycles and can't keep up with the 9 parallel multipliers
- Linear Adder Chain: connect 8 combinational adders in series
  - This is very simple with an initiation interval of only 1 (when chain is followed by output reg and timing is met) and no intermediate pipeline registers are needed. It does however have a long arithmetic dependency chain, limited clock frequency (due to long combinational delay) and poor exploitation of available parallelism (summing N operands gives us an adder depth of O(N))
- Balanced Binary Adder Tree: perform independent additions simultaneously and recursively combine results
  - This approach uses the same number of binary adders as the linear chain with a significantly shorter combinational depth, easy pipelining, and it's pretty intuitive. However, we need to consider intermediate bit widths, unpaired operands need to be aligned across pipeline boundaries, and binary addition involves carry propogation
- Decision: I choose to use the Balanced Binary Adder Tree because it seems to take the best advantage of parallelism and pipelining
- I came across Carry-Save Adder Trees and a couple others like Wallace and Dadda Trees in my online perusing when I was trying to figure out how to structure my addition for this project, but for now, I will stick to the simpler balanced binary adder tree. I may look back at those in the future if I want to optimize this section further!

### Intermediate Bit Widths

- Since our product range is -32640 <= p <= 32385, our worst case final sum is -293760 <= s <= 291465
- This means our final result needs 20 signed bits with four fractional bits
- Theoretically, we could use different widths for each stage of the adder tree, but for the sake of simplicity/uniformity, we'll make the sums at each stage 20 bits wide

### Pipeline Placement

- I think the approach that makes the most sense to separate the adder tree levels with one pipeline register and then feed the result in a second pipeline register at the end
- The first stage would involve computing 4 sums from the original 9 products, and computing 2 sums from those 4, sending the extra original product into a register. This gives us two layers of addition in the first stage
- The second stage would add the two sums and then feed that into a final adder with the remaining original product. This gives us two layers of addition in the second stage, equally distributing the combinational delay between the two stages

## Convolution Engine Architecture

- using the following pipeline, we achieve a latency of 3 clock cycles, an initiation interval of 1 cycle, and our output width is 20 bits (signed, 4 fractional bits)

![conv core path](./conv_core_path.png)

## Output Formatting

## System Integration

## Testing

I am pretty new to writing tests for RTL so this moreso covers general testing practices. All tests are written in Python using cocotb and can be found in the [tb](../tb/) folder.

### CocoTB

I decided to use cocotb, a Python based library for writing my testbenches. I chose cocotb for two main reasons.

1. I've heard a lot about UVM and writing testbenches using SystemVerilog and I've heard it's pretty tedious and confusing. Given there's an entire career field in verification and UVM is universally not well liked, I figured I would get 80% of the functionality from cocotb with less headache
2. It's easy to use Python and cocotb to run demos by configuring feeding an image into the simulation and then getting the ouptut

### Rising and Falling Edges

- Falling Edges: drive input signals so they are stable before the next rising edge; use `await FallingEdge(dut.clk)` before changing input signals
- Rising Edge: the DUT samples its inputs and updates its sequential registers through nonblockig assignments
- Read-Only Phase: samples the DUT outputs after the RTL finished updating for that simulation timestep; use `await ReadOnly()` after `await RisingEdge(dut.clk)` to make sure all downstream HDL updates have completed

### Reference Models

- to test RTL, implement a reference model in Python that calculates the expected outputs independently of the RTL architecture
- compare the DUT outputs agains the expected values using assertions

## LLMs

As this was my first project in HDL, I utilized some AI tools to help me understand and debug my RTL and testbenches more efficiently. One issue I came across during this project was Copilot giving me terrible tab to complete suggestions when writing my testbench assertions. I spent a solid 15 minutes trying to figure out why my testbenches weren't being building correctly and it was because Copilot had written incorrect out variable names for the DUT (e.g., using `dut.kernel_valid.value` instead of `dut.kernel_load.value`). This is not particularly important to the project itself, but moreso me writing this so I remember to double check code produced by Copilot.
