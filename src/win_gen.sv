/* 
Window Generator
* This module takes in a stream of pixels and generates a 3x3 window for the convolution operation
* Pixels arive left to right, top to bottom
* Reset establishes the start of a frame, and every W x H accepted pixels start a new frame automatically

MODULE INPUTS:
    clk: 1-bit clock signal
    rst: 1-bit reset signal (active high synchronous)
    pixel_in: 8-bit unsigned pixel input
    pixel_valid: 1-bit signal indicating if the pixel input is valid (otherwise buffers/position counters hold)

MODULE OUTPUTS:
    window_out: 9 x 8-bit unsigned pixel output representing the 3x3 window (left to right, top to bottom)
    window_valid: 1-bit signal indicating if the window output is complete/valid
 */

`timescale 1ns/1ps
`default_nettype none

module win_gen #(
    parameter int H = 640,
    parameter int W = 480
)(
    input logic clk, rst, pixel_valid,
    input logic [7:0] pixel_in,
    output logic [71:0] window_out,
    output logic window_valid
);

logic [7:0] lb1 [0:W-1];
logic [7:0] lb2 [0:W-1];

always_ff @( clock ) begin
    if (rst) begin 
        window_out <= 72'b0;
        window_valid <= 1'b0;
        
    end
    else if (pixel_valid) begin
        lb1[0] <= pixel_in;
        lb2[0] <= lb1[W-1];
        for (int i=1; i<W; i++) begin
            lb1[i] <= lb1[i-1];
            lb2[i] <= lb2[i-1];
        end
    end
end





endmodule
`default_nettype wire