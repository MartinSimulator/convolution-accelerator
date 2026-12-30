/*
Convolution Accelerator 
 * This is the top level module for the convolution accelerator
 * It instantiates the window generator and convolution core modules and connects the entire pipeline

MODULE INPUTS:
    clk: 1-bit clock signal
    rst: 1-bit reset signal (active high synchronous)
    pixel_in: 8-bit unsigned pixel input
    pixel_valid: 1-bit signal indicating if the pixel input is valid
    kernel_in: 72-bit signed coefficient input representing the 3x3 kernel (left to right, top to bottom)
    kernel_load: 1-bit write enable for the kernel register (when high, load kernel)

MODULE OUTPUTS:
    output_out: 20-bit signed fixed-point output (16 integer bits, 4 fractional bits)
    output_valid: 1-bit signal indicating if the pixel output is valid
*/

`timescale 1ns/1ps
`default_nettype none

module conv_accelerator #(
    parameter int W = 640,
    parameter int H = 480
)(
    input logic clk, rst, pixel_valid, kernel_load,
    input logic [7:0] pixel_in,
    input logic [71:0] kernel_in,

    output logic signed [19:0] output_out,
    output logic output_valid
);

// win_gen output ports
logic [71:0] window;
logic window_valid;

win_gen #(
    .W  (W),
    .H  (H)
) window_generator (
    .clk            (clk),
    .rst            (rst),
    .pixel_in       (pixel_in),
    .pixel_valid    (pixel_valid),
    .window_out     (window),
    .window_valid   (window_valid)
);

conv_core convolution_core(
    .clk            (clk),
    .rst            (rst),
    .window_valid   (window_valid),
    .kernel_load    (kernel_load),
    .window_in      (window),
    .kernel_in      (kernel_in),
    .output_valid   (output_valid),
    .output_out     (output_out)
);

endmodule
`default_nettype wire
