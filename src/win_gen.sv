/* 
Window Generator
* This module takes in a stream of pixels and generates a 3x3 window for the convolution operation
* Pixels arrive left to right, top to bottom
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
    parameter int W = 640,
    parameter int H = 480
)(
    input logic clk, rst, pixel_valid,
    input logic [7:0] pixel_in,
    output logic [71:0] window_out,
    output logic window_valid
);

// declare the line buffers
logic [7:0] lb1 [0:W-1];
logic [7:0] lb2 [0:W-1];

// declare pointers for border checking
logic [$clog2(W):0] col_ptr;
logic [$clog2(H):0] row_ptr;

// declare delay registers
logic [7:0] lb2_delay2;
logic [7:0] lb2_delay1;
logic [7:0] lb1_delay2;
logic [7:0] lb1_delay1;
logic [7:0] curr_row_delay2;
logic [7:0] curr_row_delay1;

always_ff @(posedge clk) begin

    if (rst) begin 
        window_out <= 72'b0;
        window_valid <= 1'b0;
        col_ptr <= 0;
        row_ptr <= 0;
    end

    // received a valid pixel
    else if (pixel_valid) begin

        // set window_valid to 1 if a complete window exists
        if ((col_ptr >= 2) && (row_ptr >= 2)) window_valid <= 1;
        else window_valid <= 0;

        // increment pointers
        if (col_ptr == W-1) begin 
            col_ptr <= 0; 
            if (row_ptr == H-1) row_ptr <= 0;
            else row_ptr <= row_ptr+1; 
        end
        else col_ptr <= col_ptr+1;


        // shift horizontal pixel history
        lb2_delay1 <= lb2[W-1];
        lb2_delay2 <= lb2_delay1;
        lb1_delay1 <= lb1[W-1];
        lb1_delay2 <= lb1_delay1;
        curr_row_delay1 <= pixel_in;
        curr_row_delay2 <= curr_row_delay1;

        // add new pixel and shift registers
        lb1[0] <= pixel_in;
        lb2[0] <= lb1[W-1];
        for (int i=1; i<W; i++) begin
            lb1[i] <= lb1[i-1];
            lb2[i] <= lb2[i-1];
        end

        // update window_out using delay registers, line buffers, and pixel_in
        // build the window_out placing the oldest (leftmost & topmost) pixel at the MSB and newest at the LSB
        window_out[71:64] <= lb2_delay2;
        window_out[63:56] <= lb2_delay1;
        window_out[55:48] <= lb2[W-1];
        window_out[47:40] <= lb1_delay2;
        window_out[39:32] <= lb1_delay1;
        window_out[31:24] <= lb1[W-1];
        window_out[23:16] <= curr_row_delay2;
        window_out[15:8] <= curr_row_delay1;
        window_out[7:0] <= pixel_in;
        
    end

    // no valid input pixel
    else window_valid <= 1'b0;

end

endmodule
`default_nettype wire