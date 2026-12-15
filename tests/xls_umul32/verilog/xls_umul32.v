module xls_umul32(
  input wire clk,
  input wire [31:0] x,
  input wire [31:0] y,
  output wire [63:0] out
);
  // lint_off MULTIPLY
  function automatic [63:0] umul64b_32b_x_32b (input reg [31:0] lhs, input reg [31:0] rhs);
    begin
      umul64b_32b_x_32b = lhs * rhs;
    end
  endfunction
  // lint_on MULTIPLY

  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg [31:0] x__input_flop;
  reg [31:0] y__input_flop;
  always @ (posedge clk) begin
    x__input_flop <= x;
    y__input_flop <= y;
  end

  // ===== Pipe stage 1:
  wire [63:0] p1_umul_33_comb;
  assign p1_umul_33_comb = umul64b_32b_x_32b(x__input_flop, y__input_flop);

  // Registers for pipe stage 1:
  reg [63:0] out__output_flop;
  always @ (posedge clk) begin
    out__output_flop <= p1_umul_33_comb;
  end
  assign out = out__output_flop;
endmodule

