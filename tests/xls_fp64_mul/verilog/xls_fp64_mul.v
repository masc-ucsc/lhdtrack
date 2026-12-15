module xls_fp64_mul(
  input wire clk,
  input wire [63:0] x,
  input wire [63:0] y,
  output wire [63:0] out
);
  // lint_off MULTIPLY
  function automatic [105:0] umul106b_53b_x_53b (input reg [52:0] lhs, input reg [52:0] rhs);
    begin
      umul106b_53b_x_53b = lhs * rhs;
    end
  endfunction
  // lint_on MULTIPLY

  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg [63:0] x__input_flop;
  reg [63:0] y__input_flop;
  always @ (posedge clk) begin
    x__input_flop <= x;
    y__input_flop <= y;
  end

  // ===== Pipe stage 1:
  wire [10:0] p1_x_bexp__2_comb;
  wire [10:0] p1_literal_791_comb;
  wire [10:0] p1_y_bexp__1_comb;
  wire p1_literal_793_comb;
  wire [51:0] p1_x_fraction__3_comb;
  wire [51:0] p1_y_fraction__3_comb;
  wire p1_eq_796_comb;
  wire p1_eq_797_comb;
  wire p1_literal_798_comb;
  wire [52:0] p1_x_fraction__4_comb;
  wire [52:0] p1_y_fraction__4_comb;
  wire p1_nor_801_comb;
  wire [11:0] p1_concat_802_comb;
  wire [11:0] p1_concat_803_comb;
  wire [105:0] p1_umul_804_comb;
  wire [105:0] p1_sign_ext_805_comb;
  wire [11:0] p1_add_806_comb;
  wire [105:0] p1_fraction_comb;
  wire [12:0] p1_concat_808_comb;
  wire [12:0] p1_literal_809_comb;
  wire p1_bit_slice_810_comb;
  wire [12:0] p1_exp_comb;
  wire [12:0] p1_sign_ext_812_comb;
  wire [11:0] p1_literal_813_comb;
  wire [105:0] p1_fraction__1_comb;
  wire [12:0] p1_exp__1_comb;
  wire [12:0] p1_fraction_shift__1_comb;
  wire p1_bit_slice_817_comb;
  wire p1_bit_slice_818_comb;
  wire p1_fraction__5_comb;
  wire [12:0] p1_exp__2_comb;
  wire [12:0] p1_literal_821_comb;
  wire [103:0] p1_bit_slice_822_comb;
  wire p1_fraction__4_comb;
  wire [102:0] p1_fraction__7_comb;
  wire p1_or_825_comb;
  wire p1_sle_826_comb;
  wire [104:0] p1_fraction__3_comb;
  wire [104:0] p1_concat_828_comb;
  wire [104:0] p1_sig_comb;
  wire [50:0] p1_bit_slice_830_comb;
  wire p1_lsb_comb;
  wire p1_sticky_comb;
  wire [51:0] p1_unrounded_frac_comb;
  wire p1_guard_comb;
  wire p1_or_835_comb;
  wire [10:0] p1_high_exp_comb;
  wire [51:0] p1_literal_837_comb;
  wire p1_and_reduce_838_comb;
  wire p1_do_round_up_comb;
  wire [12:0] p1_literal_840_comb;
  wire p1_eq_841_comb;
  wire p1_eq_842_comb;
  wire p1_eq_843_comb;
  wire p1_eq_844_comb;
  wire p1_rounding_carry__1_comb;
  wire [12:0] p1_add_846_comb;
  wire p1_and_847_comb;
  wire p1_and_848_comb;
  wire [12:0] p1_bexp_comb;
  wire [12:0] p1_literal_850_comb;
  wire p1_has_inf_arg_comb;
  wire p1_has_0_arg_comb;
  wire p1_sle_853_comb;
  wire p1_is_overflow_comb;
  wire p1_not_855_comb;
  wire p1_not_856_comb;
  wire [50:0] p1_literal_857_comb;
  wire p1_or_858_comb;
  wire p1_nor_859_comb;
  wire p1_nor_860_comb;
  wire p1_and_861_comb;
  wire [10:0] p1_bit_slice_862_comb;
  wire p1_nor_863_comb;
  wire [51:0] p1_concat_864_comb;
  wire p1_not_865_comb;
  wire p1_is_result_nan_comb;
  wire p1_x_sign__2_comb;
  wire p1_y_sign__2_comb;
  wire [10:0] p1_sel_869_comb;
  wire [10:0] p1_sign_ext_870_comb;
  wire [51:0] p1_rounded_frac__1_comb;
  wire [51:0] p1_sign_ext_872_comb;
  wire p1_not_873_comb;
  wire p1_result_sign_comb;
  wire p1_or_875_comb;
  wire [10:0] p1_result_exp__3_comb;
  wire [51:0] p1_result_fraction__1_comb;
  wire [51:0] p1_nan_fraction_comb;
  wire p1_result_sign__1_comb;
  wire [10:0] p1_result_exp__2_comb;
  wire [51:0] p1_result_fraction__2_comb;
  wire [63:0] p1_tuple_886_comb;
  assign p1_x_bexp__2_comb = x__input_flop[62:52];
  assign p1_literal_791_comb = 11'h000;
  assign p1_y_bexp__1_comb = y__input_flop[62:52];
  assign p1_literal_793_comb = 1'h1;
  assign p1_x_fraction__3_comb = x__input_flop[51:0];
  assign p1_y_fraction__3_comb = y__input_flop[51:0];
  assign p1_eq_796_comb = p1_x_bexp__2_comb == p1_literal_791_comb;
  assign p1_eq_797_comb = p1_y_bexp__1_comb == p1_literal_791_comb;
  assign p1_literal_798_comb = 1'h0;
  assign p1_x_fraction__4_comb = {p1_literal_793_comb, p1_x_fraction__3_comb};
  assign p1_y_fraction__4_comb = {p1_literal_793_comb, p1_y_fraction__3_comb};
  assign p1_nor_801_comb = ~(p1_eq_796_comb | p1_eq_797_comb);
  assign p1_concat_802_comb = {p1_literal_798_comb, p1_x_bexp__2_comb};
  assign p1_concat_803_comb = {p1_literal_798_comb, p1_y_bexp__1_comb};
  assign p1_umul_804_comb = umul106b_53b_x_53b(p1_x_fraction__4_comb, p1_y_fraction__4_comb);
  assign p1_sign_ext_805_comb = {106{p1_nor_801_comb}};
  assign p1_add_806_comb = p1_concat_802_comb + p1_concat_803_comb;
  assign p1_fraction_comb = p1_umul_804_comb & p1_sign_ext_805_comb;
  assign p1_concat_808_comb = {p1_literal_798_comb, p1_add_806_comb};
  assign p1_literal_809_comb = 13'h1c01;
  assign p1_bit_slice_810_comb = p1_fraction_comb[105];
  assign p1_exp_comb = p1_concat_808_comb + p1_literal_809_comb;
  assign p1_sign_ext_812_comb = {13{p1_nor_801_comb}};
  assign p1_literal_813_comb = 12'h000;
  assign p1_fraction__1_comb = p1_fraction_comb >> p1_bit_slice_810_comb;
  assign p1_exp__1_comb = p1_exp_comb & p1_sign_ext_812_comb;
  assign p1_fraction_shift__1_comb = {p1_literal_813_comb, p1_bit_slice_810_comb};
  assign p1_bit_slice_817_comb = p1_fraction__1_comb[0];
  assign p1_bit_slice_818_comb = p1_fraction_comb[0];
  assign p1_fraction__5_comb = p1_fraction__1_comb[1];
  assign p1_exp__2_comb = p1_exp__1_comb + p1_fraction_shift__1_comb;
  assign p1_literal_821_comb = 13'h0000;
  assign p1_bit_slice_822_comb = p1_fraction__1_comb[104:1];
  assign p1_fraction__4_comb = p1_bit_slice_817_comb | p1_bit_slice_818_comb;
  assign p1_fraction__7_comb = p1_fraction__1_comb[104:2];
  assign p1_or_825_comb = p1_fraction__5_comb | p1_bit_slice_817_comb | p1_bit_slice_818_comb;
  assign p1_sle_826_comb = $signed(p1_exp__2_comb) <= $signed(p1_literal_821_comb);
  assign p1_fraction__3_comb = {p1_bit_slice_822_comb, p1_fraction__4_comb};
  assign p1_concat_828_comb = {p1_literal_798_comb, p1_fraction__7_comb, p1_or_825_comb};
  assign p1_sig_comb = p1_sle_826_comb ? p1_concat_828_comb : p1_fraction__3_comb;
  assign p1_bit_slice_830_comb = p1_sig_comb[50:0];
  assign p1_lsb_comb = p1_sig_comb[52];
  assign p1_sticky_comb = |p1_bit_slice_830_comb;
  assign p1_unrounded_frac_comb = p1_sig_comb[103:52];
  assign p1_guard_comb = p1_sig_comb[51];
  assign p1_or_835_comb = p1_lsb_comb | p1_sticky_comb;
  assign p1_high_exp_comb = 11'h7ff;
  assign p1_literal_837_comb = 52'h0_0000_0000_0000;
  assign p1_and_reduce_838_comb = &p1_unrounded_frac_comb;
  assign p1_do_round_up_comb = p1_guard_comb & p1_or_835_comb;
  assign p1_literal_840_comb = 13'h0001;
  assign p1_eq_841_comb = p1_x_bexp__2_comb == p1_high_exp_comb;
  assign p1_eq_842_comb = p1_x_fraction__3_comb == p1_literal_837_comb;
  assign p1_eq_843_comb = p1_y_bexp__1_comb == p1_high_exp_comb;
  assign p1_eq_844_comb = p1_y_fraction__3_comb == p1_literal_837_comb;
  assign p1_rounding_carry__1_comb = p1_and_reduce_838_comb & p1_do_round_up_comb;
  assign p1_add_846_comb = p1_exp__2_comb + p1_literal_840_comb;
  assign p1_and_847_comb = p1_eq_841_comb & p1_eq_842_comb;
  assign p1_and_848_comb = p1_eq_843_comb & p1_eq_844_comb;
  assign p1_bexp_comb = p1_rounding_carry__1_comb ? p1_add_846_comb : p1_exp__2_comb;
  assign p1_literal_850_comb = 13'h07ff;
  assign p1_has_inf_arg_comb = p1_and_847_comb | p1_and_848_comb;
  assign p1_has_0_arg_comb = p1_eq_796_comb | p1_eq_797_comb;
  assign p1_sle_853_comb = $signed(p1_bexp_comb) <= $signed(p1_literal_821_comb);
  assign p1_is_overflow_comb = $signed(p1_bexp_comb) >= $signed(p1_literal_850_comb);
  assign p1_not_855_comb = ~p1_eq_841_comb;
  assign p1_not_856_comb = ~p1_eq_843_comb;
  assign p1_literal_857_comb = 51'h0_0000_0000_0000;
  assign p1_or_858_comb = p1_has_inf_arg_comb | p1_has_0_arg_comb | p1_sle_853_comb | p1_is_overflow_comb;
  assign p1_nor_859_comb = ~(p1_not_855_comb | p1_eq_842_comb);
  assign p1_nor_860_comb = ~(p1_not_856_comb | p1_eq_844_comb);
  assign p1_and_861_comb = p1_has_0_arg_comb & p1_has_inf_arg_comb;
  assign p1_bit_slice_862_comb = p1_bexp_comb[10:0];
  assign p1_nor_863_comb = ~(p1_eq_796_comb | p1_eq_797_comb | p1_sle_853_comb);
  assign p1_concat_864_comb = {p1_literal_857_comb, p1_do_round_up_comb};
  assign p1_not_865_comb = ~p1_or_858_comb;
  assign p1_is_result_nan_comb = p1_nor_859_comb | p1_nor_860_comb | p1_and_861_comb;
  assign p1_x_sign__2_comb = x__input_flop[63:63];
  assign p1_y_sign__2_comb = y__input_flop[63:63];
  assign p1_sel_869_comb = p1_is_overflow_comb ? p1_high_exp_comb : p1_bit_slice_862_comb;
  assign p1_sign_ext_870_comb = {11{p1_nor_863_comb}};
  assign p1_rounded_frac__1_comb = p1_unrounded_frac_comb + p1_concat_864_comb;
  assign p1_sign_ext_872_comb = {52{p1_not_865_comb}};
  assign p1_not_873_comb = ~p1_is_result_nan_comb;
  assign p1_result_sign_comb = p1_x_sign__2_comb ^ p1_y_sign__2_comb;
  assign p1_or_875_comb = p1_is_result_nan_comb | p1_has_inf_arg_comb;
  assign p1_result_exp__3_comb = p1_sel_869_comb & p1_sign_ext_870_comb;
  assign p1_result_fraction__1_comb = p1_rounded_frac__1_comb & p1_sign_ext_872_comb;
  assign p1_nan_fraction_comb = 52'h8_0000_0000_0000;
  assign p1_result_sign__1_comb = p1_not_873_comb & p1_result_sign_comb;
  assign p1_result_exp__2_comb = p1_or_875_comb ? p1_high_exp_comb : p1_result_exp__3_comb;
  assign p1_result_fraction__2_comb = p1_is_result_nan_comb ? p1_nan_fraction_comb : p1_result_fraction__1_comb;
  assign p1_tuple_886_comb = {p1_result_sign__1_comb, p1_result_exp__2_comb, p1_result_fraction__2_comb};

  // Registers for pipe stage 1:
  reg [63:0] out__output_flop;
  always @ (posedge clk) begin
    out__output_flop <= p1_tuple_886_comb;
  end
  assign out = out__output_flop;
endmodule

