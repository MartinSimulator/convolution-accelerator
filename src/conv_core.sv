/*
Convolution Core (MAC)
 * This module computes the dot product of a 3x3 pixel window 
 * and a configurable 3x3 kernel using a pipelined MAC architecture

The datapath consists of three pipeline stages: 
    1. Nine parallel multiplications of pixels with corresponding kernel coefficients
    2. First two levels of the balanced adder tree
    3. Final two levels of the balanced adder tree

MODULE INPUTS:
    clk: 1-bit clock signal
    rst: 1-bit reset signal (active high synchronous)
    window_in: 72-bit unsigned pixel input representing the 3x3 window (left to right, top to bottom)
    window_valid: 1-bit signal indicating if the window input is valid
    kernel_in: 72-bit signed coefficient input representing the 3x3 kernel (left to right, top to bottom)
    kernel_load: 1-bit write enable for the kernel register (when high, load kernel_in, otherwise hold previous kernel)

MODULE OUTPUTS:
    pixel_out: 20-bit signed fixed-point output (16 integer bits, 4 fractional bits)
    pixel_valid: 1-bit signal indicating if the pixel output is valid
*/

`timescale 1ns/1ps
`default_nettype none

module conv_core(
    input logic clk, rst, window_valid, kernel_load,
    input logic [71:0] window_in,
    input logic [71:0] kernel_in,
    output logic pixel_valid,
    output logic [19:0] pixel_out
);





endmodule
`default_nettype wire