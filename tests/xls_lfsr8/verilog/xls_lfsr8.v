module xls_lfsr8(
  input wire clk,
  input wire [7:0] n,
  output wire [7:0] out
);
  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg [7:0] n__input_flop;
  always @ (posedge clk) begin
    n__input_flop <= n;
  end

  // ===== Pipe stage 1:
  wire p1_bit_slice_189_comb;
  wire p1_bit_slice_190_comb;
  wire p1_bit_slice_191_comb;
  wire p1_bit_slice_192_comb;
  wire [6:0] p1_bit_slice_193_comb;
  wire p1_new_bit_comb;
  wire [7:0] p1_concat_198_comb;
  assign p1_bit_slice_189_comb = n__input_flop[3];
  assign p1_bit_slice_190_comb = n__input_flop[4];
  assign p1_bit_slice_191_comb = n__input_flop[5];
  assign p1_bit_slice_192_comb = n__input_flop[7];
  assign p1_bit_slice_193_comb = n__input_flop[6:0];
  assign p1_new_bit_comb = p1_bit_slice_189_comb ^ p1_bit_slice_190_comb ^ p1_bit_slice_191_comb ^ p1_bit_slice_192_comb;
  assign p1_concat_198_comb = {p1_bit_slice_193_comb, p1_new_bit_comb};

  // Registers for pipe stage 1:
  reg [7:0] out__output_flop;
  always @ (posedge clk) begin
    out__output_flop <= p1_concat_198_comb;
  end
  assign out = out__output_flop;
endmodule

