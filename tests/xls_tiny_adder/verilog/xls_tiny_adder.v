module xls_tiny_adder(
  input wire clk,
  input wire x,
  input wire y,
  output wire [1:0] out
);
  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg x__input_flop;
  reg y__input_flop;
  always @ (posedge clk) begin
    x__input_flop <= x;
    y__input_flop <= y;
  end

  // ===== Pipe stage 1:
  wire p1_literal_25_comb;
  wire [1:0] p1_lhs_comb;
  wire [1:0] p1_rhs_comb;
  wire [1:0] p1_add_34_comb;
  assign p1_literal_25_comb = 1'h0;
  assign p1_lhs_comb = {p1_literal_25_comb, x__input_flop};
  assign p1_rhs_comb = {p1_literal_25_comb, y__input_flop};
  assign p1_add_34_comb = p1_lhs_comb + p1_rhs_comb;

  // Registers for pipe stage 1:
  reg [1:0] out__output_flop;
  always @ (posedge clk) begin
    out__output_flop <= p1_add_34_comb;
  end
  assign out = out__output_flop;
endmodule

