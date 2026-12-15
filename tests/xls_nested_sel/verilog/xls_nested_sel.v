module xls_nested_sel(
  input wire clk,
  input wire [7:0] p,
  input wire [7:0] v,
  input wire [7:0] w,
  input wire [7:0] x,
  input wire [7:0] y,
  input wire [7:0] z,
  output wire [7:0] out
);
  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg [7:0] p__input_flop;
  reg [7:0] v__input_flop;
  reg [7:0] w__input_flop;
  reg [7:0] x__input_flop;
  reg [7:0] y__input_flop;
  reg [7:0] z__input_flop;
  always @ (posedge clk) begin
    p__input_flop <= p;
    v__input_flop <= v;
    w__input_flop <= w;
    x__input_flop <= x;
    y__input_flop <= y;
    z__input_flop <= z;
  end

  // ===== Pipe stage 1:
  wire [7:0] p1_literal_66_comb;
  wire [7:0] p1_literal_67_comb;
  wire p1_p_gt_32_comb;
  wire [7:0] p1_literal_71_comb;
  wire p1_p_eq_7_comb;
  wire [7:0] p1_sel_73_comb;
  wire [5:0] p1_bit_slice_75_comb;
  wire [5:0] p1_literal_76_comb;
  wire p1_p_eq_6_comb;
  wire [7:0] p1_sel_78_comb;
  wire p1_p_le_3_comb;
  wire [7:0] p1_sel_81_comb;
  wire [7:0] p1_sel_91_comb;
  assign p1_literal_66_comb = 8'h20;
  assign p1_literal_67_comb = 8'h07;
  assign p1_p_gt_32_comb = p__input_flop > p1_literal_66_comb;
  assign p1_literal_71_comb = 8'h06;
  assign p1_p_eq_7_comb = p__input_flop == p1_literal_67_comb;
  assign p1_sel_73_comb = p1_p_gt_32_comb ? y__input_flop : z__input_flop;
  assign p1_bit_slice_75_comb = p__input_flop[7:2];
  assign p1_literal_76_comb = 6'h00;
  assign p1_p_eq_6_comb = p__input_flop == p1_literal_71_comb;
  assign p1_sel_78_comb = p1_p_eq_7_comb ? x__input_flop : p1_sel_73_comb;
  assign p1_p_le_3_comb = p1_bit_slice_75_comb == p1_literal_76_comb;
  assign p1_sel_81_comb = p1_p_eq_6_comb ? w__input_flop : p1_sel_78_comb;
  assign p1_sel_91_comb = p1_p_le_3_comb ? v__input_flop : p1_sel_81_comb;

  // Registers for pipe stage 1:
  reg [7:0] out__output_flop;
  always @ (posedge clk) begin
    out__output_flop <= p1_sel_91_comb;
  end
  assign out = out__output_flop;
endmodule

