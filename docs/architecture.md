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
  - [Multiplication](#multiplication)
  - [Adder Tree](#adder-tree)
  - [Output Formatting](#output-formatting)
  - [System Integration](#system-integration)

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
  - For a 640 x 480 grayscale image, a full frame buffer requires 307,200 Bytes whereas two line buffers and six horizontal delay registers require only 1,286 Bytes.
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

This section of the document outlines architecture decisions made regarding the kernel that will be sent as an input to the convolution multiplication operation

### Fixed vs. Configurable Kernel

- Fixed Kernel: hardcode the coefficients as constants in the RTL, potentially allowing synthesis to optimize arithmetic, but the changing the filter would require resynthesis
- Configurable Kernel: coefficients are stored in registers and supplied externally, allowing different filters using the same hardware, but requiring storage and general-purpose multipliers
- Decision: I choose a kernel that can be configured at runtime so the accerator is general purpose and I can more easily test different filters by simply changing register values

### Coefficient Representation

- Unsigned Integer: allows for simple arithmetic, but lacks negative coefficient representation
- Signed Integer: supports filters like edge detection and sharpening, but can't represent fractional coefficients
- Floating Point: allows for a large dynamic range and precision, but introduces lots of hardware complexity
- Signed Fixed Point: supports negative and fractional coefficients with integer arithmetic, but with limited range and precision
- Decision: I choose to use an 8-bit signed fixed point with 4 fractional bits, giving our coefficients a range of -8 to 7.9375. This gives us the ability to represent negative numbers, and since coefficients don't need to have a very large magnitude, we can introduce fractional bits for higher precision.

## Multiplication

## Adder Tree

## Output Formatting

## System Integration
