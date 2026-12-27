# Convolution Accelerator Architecture

This document contains the considerations and decisions I made for this project.

## Contents

- [Window Generator](#window-generator)
- [Kernel Configuration](#kernel-configuration)
- [Multiplication](#multiplication)
- [Adder Tree](#adder-tree)
- [Output Formatting](#output-formatting)
- [System Integration](#system-integration)

## Window Generator

The window generator module is the part of the accelerator that is responsible for convering a stream of individual 8-bit pixels into 3x3 windows that 9 parallel multipliers can consume.

### Frame Buffer vs Line Buffers

* Full Image Storage (frame buffer)
  - for an image of width W, the memory address of a pixel is: addr = rW + c
  - this approach allows easy random access to any pixel, straightforward boundary handling, arbitrary traversal order, and the image can be processed multiple times without retransmission
  - the main disadvantages of this approach are that it requires storage for the entire image, it introduces latency because it requires loading the complete frame before processing, and retrieving nine pixels simultaneously requires sufficient memory read bandwidth (HW memory has a limited number of read ports)
* Line Buffers
  - a line buffer stores one row of pixels and delays the input stream by one image width
  - for a 3x3 kernel, we need access to 3 image rows simultaneously (current and previous 2 rows)
  - if x[n] is our current pixel, we can obtain x[n] (curr row), x[n-W] (prev row), and x[n-2W] (row before prev)
  - the line buffers give us 3 vertically aligned pixels so we can use 2 horizontal delay registers for each row to retain the previous two columns
  - this approach allows us to reuse 6 pixels between horizontally adjacent valid windows within a row
  - this approach gives us a few advantages like only one location in each buffer needs to be updated per accepted pixel (only for circular line buffers), we can map more naturally to FPGA RAM or ASIC memory resources, and it scales better for wider images
  - the main disadvantages are that it requires address and wraparound logic, it has to account for memory read latency, and read before write behavior needs to be well defined
* Decision
  - For a 640 x 480 grayscale image, a full frame buffer requires 307,200 Bytes whereas two line buffers and six horizontal delay registers require only 1,286 Bytes.
  - In light of the memory savings, I think the best decision is to use line buffers.
However, there are a couple ways to implement it.

### Shift Register Line Buffers vs Circular Line Buffers
* the first way is using shift registers
  - we simply use a chain of W 8b registers where simply shift every register down one when we accept a new pixel. 
  - It's intuitive and simple to implement, but can consume lots of flip-flop area and switching power
* the second way is using a circular memory buffer
  - we similarly use W 8b registers and keep an address to tell us the current column
  - when we accept a new pixel, we read and replace the pixel at the current column address and then increment the address so it points to the new input value
  - it lets us only update one location in the buffer for each new pixel, and can map more naturally to FPGA RAM or ASIC memory, but it requires address and wraparound logic, must account for memory latency, and we need to be particular about read-before-write behavior.
* Decision
  - for my initial implementation of this accelerator, I will use shift register line buffers because it is more intuitive and preserves most of the performance improvements we gain from using line buffers over a frame buffer
  - in the future, I may implement a circular line buffer and document performance improvements, but for the first design, shift register line buffers work

## Kernel Configuration

## Multiplication

## Adder Tree

## Output Formatting

## System Integration
