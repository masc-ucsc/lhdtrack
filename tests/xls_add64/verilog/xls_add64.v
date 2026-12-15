module xls_add64(
  input wire clk,
  input wire [63:0] x,
  input wire [63:0] y,
  output wire [63:0] out
);
  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg [63:0] x__input_flop;
  reg [63:0] y__input_flop;
  always @ (posedge clk) begin
    x__input_flop <= x;
    y__input_flop <= y;
  end

  // ===== Pipe stage 1:
  wire [63:0] p1_add_24_comb;
  assign p1_add_24_comb = x__input_flop + y__input_flop;

  // Registers for pipe stage 1:
  reg [63:0] out__output_flop;
  always @ (posedge clk) begin
    out__output_flop <= p1_add_24_comb;
  end
  assign out = out__output_flop;
endmodule

