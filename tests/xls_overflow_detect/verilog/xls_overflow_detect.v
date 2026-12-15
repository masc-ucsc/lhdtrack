module xls_overflow_detect(
  input wire clk,
  input wire [15:0] x,
  input wire [15:0] y,
  output wire out
);
  // lint_off MULTIPLY
  function automatic [15:0] umul16b_8b_x_8b (input reg [7:0] lhs, input reg [7:0] rhs);
    begin
      umul16b_8b_x_8b = lhs * rhs;
    end
  endfunction
  // lint_on MULTIPLY

  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg [15:0] x__input_flop;
  reg [15:0] y__input_flop;
  always @ (posedge clk) begin
    x__input_flop <= x;
    y__input_flop <= y;
  end

  // ===== Pipe stage 1:
  wire p1_literal_968_comb;
  wire [16:0] p1_x_extended__1_comb;
  wire [16:0] p1_y_extended__1_comb;
  wire [7:0] p1_x0__1_comb;
  wire [7:0] p1_y0__1_comb;
  wire [16:0] p1_full_result_comb;
  wire [15:0] p1_x0y0__1_comb;
  wire [7:0] p1_y1__1_comb;
  wire [7:0] p1_x1__1_comb;
  wire [8:0] p1_bit_slice_979_comb;
  wire [7:0] p1_middle_bits_comb;
  wire [15:0] p1_x0y1__1_comb;
  wire [15:0] p1_x1y0__1_comb;
  wire [15:0] p1_x1y1__1_comb;
  wire p1_overflow_detected_comb;
  wire p1_or_reduce_985_comb;
  wire p1_or_reduce_986_comb;
  wire p1_or_reduce_987_comb;
  wire p1_or_reduce_988_comb;
  wire p1_overflow_comb;
  assign p1_literal_968_comb = 1'h0;
  assign p1_x_extended__1_comb = {p1_literal_968_comb, x__input_flop};
  assign p1_y_extended__1_comb = {p1_literal_968_comb, y__input_flop};
  assign p1_x0__1_comb = x__input_flop[7:0];
  assign p1_y0__1_comb = y__input_flop[7:0];
  assign p1_full_result_comb = p1_x_extended__1_comb + p1_y_extended__1_comb;
  assign p1_x0y0__1_comb = umul16b_8b_x_8b(p1_x0__1_comb, p1_y0__1_comb);
  assign p1_y1__1_comb = y__input_flop[15:8];
  assign p1_x1__1_comb = x__input_flop[15:8];
  assign p1_bit_slice_979_comb = p1_full_result_comb[16:8];
  assign p1_middle_bits_comb = p1_x0y0__1_comb[15:8];
  assign p1_x0y1__1_comb = umul16b_8b_x_8b(p1_x0__1_comb, p1_y1__1_comb);
  assign p1_x1y0__1_comb = umul16b_8b_x_8b(p1_x1__1_comb, p1_y0__1_comb);
  assign p1_x1y1__1_comb = umul16b_8b_x_8b(p1_x1__1_comb, p1_y1__1_comb);
  assign p1_overflow_detected_comb = |p1_bit_slice_979_comb;
  assign p1_or_reduce_985_comb = |p1_middle_bits_comb;
  assign p1_or_reduce_986_comb = |p1_x0y1__1_comb;
  assign p1_or_reduce_987_comb = |p1_x1y0__1_comb;
  assign p1_or_reduce_988_comb = |p1_x1y1__1_comb;
  assign p1_overflow_comb = p1_overflow_detected_comb | p1_or_reduce_985_comb | p1_or_reduce_986_comb | p1_or_reduce_987_comb | p1_or_reduce_988_comb;

  // Registers for pipe stage 1:
  reg out__output_flop;
  always @ (posedge clk) begin
    out__output_flop <= p1_overflow_comb;
  end
  assign out = out__output_flop;
endmodule

