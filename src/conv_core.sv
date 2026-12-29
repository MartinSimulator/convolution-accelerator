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
    output logic output_valid,
    output logic signed [19:0] output_out
);

logic [71:0] kernel;

// zero extended pixels to 9 bits for signed multiplication
logic signed [8:0] pix1;
logic signed [8:0] pix2;
logic signed [8:0] pix3;
logic signed [8:0] pix4;
logic signed [8:0] pix5;
logic signed [8:0] pix6;
logic signed [8:0] pix7;
logic signed [8:0] pix8;
logic signed [8:0] pix9;
assign pix1 = {1'b0, window_in[71:64]};
assign pix2 = {1'b0, window_in[63:56]};
assign pix3 = {1'b0, window_in[55:48]};
assign pix4 = {1'b0, window_in[47:40]};
assign pix5 = {1'b0, window_in[39:32]};
assign pix6 = {1'b0, window_in[31:24]};
assign pix7 = {1'b0, window_in[23:16]};
assign pix8 = {1'b0, window_in[15:8]};
assign pix9 = {1'b0, window_in[7:0]};

// nine parallel multiplications of pixels with corresponding kernel coefficients
logic signed [16:0] prod1;
logic signed [16:0] prod2;
logic signed [16:0] prod3;
logic signed [16:0] prod4;
logic signed [16:0] prod5;
logic signed [16:0] prod6;
logic signed [16:0] prod7;
logic signed [16:0] prod8;
logic signed [16:0] prod9;
assign prod1 = pix1 * $signed(kernel[71:64]);
assign prod2 = pix2 * $signed(kernel[63:56]);
assign prod3 = pix3 * $signed(kernel[55:48]);
assign prod4 = pix4 * $signed(kernel[47:40]);
assign prod5 = pix5 * $signed(kernel[39:32]);
assign prod6 = pix6 * $signed(kernel[31:24]);
assign prod7 = pix7 * $signed(kernel[23:16]);
assign prod8 = pix8 * $signed(kernel[15:8]);
assign prod9 = pix9 * $signed(kernel[7:0]);

// products saved in registers for the second pipeline stage
logic signed [16:0] prod1_reg;
logic signed [16:0] prod2_reg;
logic signed [16:0] prod3_reg;
logic signed [16:0] prod4_reg;
logic signed [16:0] prod5_reg;
logic signed [16:0] prod6_reg;
logic signed [16:0] prod7_reg;
logic signed [16:0] prod8_reg;
logic signed [16:0] prod9_reg;

// sums for the first two levels of the adder tree
logic signed [19:0] s2_sum1;
logic signed [19:0] s2_sum2;
logic signed [19:0] s2_sum3;
assign s2_sum1 = ((prod1_reg + prod2_reg) + (prod3_reg + prod4_reg));
assign s2_sum2 = ((prod5_reg + prod6_reg) + (prod7_reg + prod8_reg));
assign s2_sum3 = prod9_reg;

// sums saved in registers for third pipeline stage
logic signed[19:0] s2_sum1_reg;
logic signed[19:0] s2_sum2_reg;
logic signed[19:0] s2_sum3_reg;

// sums for the final two levels of the adder tree
logic signed [19:0] s3_sum;
assign s3_sum = ((s2_sum1_reg + s2_sum2_reg) + s2_sum3_reg);

logic product_valid;
logic partial_valid;


always_ff @(posedge clk) begin

    if (rst) begin
        kernel <= 72'h0;
        output_out <= 20'h0;
        output_valid <= 1'h0;
        product_valid <= 1'b0;
        partial_valid <= 1'b0;
    end

    else begin

        if (kernel_load) kernel <= kernel_in;

        if (window_valid) begin
            prod1_reg <= prod1;
            prod2_reg <= prod2;
            prod3_reg <= prod3;
            prod4_reg <= prod4;
            prod5_reg <= prod5;
            prod6_reg <= prod6;
            prod7_reg <= prod7;
            prod8_reg <= prod8;
            prod9_reg <= prod9;
        end

        if (product_valid) begin
            s2_sum1_reg <= s2_sum1;
            s2_sum2_reg <= s2_sum2;
            s2_sum3_reg <= s2_sum3;
        end

        if (partial_valid) output_out <= s3_sum;

        product_valid <= window_valid;
        partial_valid <= product_valid;
        output_valid <= partial_valid;

    end

end



endmodule
`default_nettype wire