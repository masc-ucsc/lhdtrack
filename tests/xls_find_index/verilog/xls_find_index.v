module xls_find_index(
  input wire clk,
  input wire [15:0] x,
  input wire [3:0] target,
  output wire [2:0] out
);
  wire [3:0] x_unflattened[0:3];
  assign x_unflattened[0] = x[3:0];
  assign x_unflattened[1] = x[7:4];
  assign x_unflattened[2] = x[11:8];
  assign x_unflattened[3] = x[15:12];

  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg [3:0] x__input_flop[0:3];
  reg [3:0] target__input_flop;
  always @ (posedge clk) begin
    x__input_flop[0] <= x_unflattened[0];
    x__input_flop[1] <= x_unflattened[1];
    x__input_flop[2] <= x_unflattened[2];
    x__input_flop[3] <= x_unflattened[3];
    target__input_flop <= target;
  end

  // ===== Pipe stage 1:
  wire [1:0] p1_literal_353_comb;
  wire [1:0] p1_literal_354_comb;
  wire [1:0] p1_literal_355_comb;
  wire [1:0] p1_literal_356_comb;
  wire [3:0] p1_array_index_357_comb;
  wire [3:0] p1_array_index_359_comb;
  wire [3:0] p1_array_index_360_comb;
  wire [3:0] p1_array_index_361_comb;
  wire p1_map_call_call__3_comb;
  wire p1_map_call_call__2_comb;
  wire p1_map_call_call__1_comb;
  wire p1_map_call_call_comb;
  wire [3:0] p1_concat_366_comb;
  wire [4:0] p1_one_hot_367_comb;
  wire [2:0] p1_encode_368_comb;
  wire p1_found_comb;
  wire [1:0] p1_bit_slice_370_comb;
  wire [1:0] p1_sign_ext_371_comb;
  wire [1:0] p1_index_comb;
  wire [2:0] p1_tuple_377_comb;
  assign p1_literal_353_comb = 2'h3;
  assign p1_literal_354_comb = 2'h2;
  assign p1_literal_355_comb = 2'h1;
  assign p1_literal_356_comb = 2'h0;
  assign p1_array_index_357_comb = x__input_flop[p1_literal_353_comb];
  assign p1_array_index_359_comb = x__input_flop[p1_literal_354_comb];
  assign p1_array_index_360_comb = x__input_flop[p1_literal_355_comb];
  assign p1_array_index_361_comb = x__input_flop[p1_literal_356_comb];
  assign p1_map_call_call__3_comb = p1_array_index_357_comb == target__input_flop;
  assign p1_map_call_call__2_comb = p1_array_index_359_comb == target__input_flop;
  assign p1_map_call_call__1_comb = p1_array_index_360_comb == target__input_flop;
  assign p1_map_call_call_comb = p1_array_index_361_comb == target__input_flop;
  assign p1_concat_366_comb = {p1_map_call_call__3_comb, p1_map_call_call__2_comb, p1_map_call_call__1_comb, p1_map_call_call_comb};
  assign p1_one_hot_367_comb = {p1_concat_366_comb[3:0] == 4'h0, p1_concat_366_comb[3] && p1_concat_366_comb[2:0] == 3'h0, p1_concat_366_comb[2] && p1_concat_366_comb[1:0] == 2'h0, p1_concat_366_comb[1] && !p1_concat_366_comb[0], p1_concat_366_comb[0]};
  assign p1_encode_368_comb = {p1_one_hot_367_comb[4], p1_one_hot_367_comb[2] | p1_one_hot_367_comb[3], p1_one_hot_367_comb[1] | p1_one_hot_367_comb[3]};
  assign p1_found_comb = p1_map_call_call_comb | p1_map_call_call__1_comb | p1_map_call_call__2_comb | p1_map_call_call__3_comb;
  assign p1_bit_slice_370_comb = p1_encode_368_comb[1:0];
  assign p1_sign_ext_371_comb = {2{p1_found_comb}};
  assign p1_index_comb = p1_bit_slice_370_comb & p1_sign_ext_371_comb;
  assign p1_tuple_377_comb = {p1_found_comb, p1_index_comb};

  // Registers for pipe stage 1:
  reg [2:0] out__output_flop;
  always @ (posedge clk) begin
    out__output_flop <= p1_tuple_377_comb;
  end
  assign out = out__output_flop;
endmodule

