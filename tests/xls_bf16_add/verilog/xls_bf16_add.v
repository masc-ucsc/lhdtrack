module xls_bf16_add(
  input wire clk,
  input wire [15:0] x,
  input wire [15:0] y,
  output wire [15:0] out
);
  function automatic [1:0] priority_sel_2b_2way (input reg [1:0] sel, input reg [1:0] case0, input reg [1:0] case1, input reg [1:0] default_value);
    begin
      casez (sel)
        2'b?1: begin
          priority_sel_2b_2way = case0;
        end
        2'b10: begin
          priority_sel_2b_2way = case1;
        end
        2'b00: begin
          priority_sel_2b_2way = default_value;
        end
        default: begin
          // Propagate X
          priority_sel_2b_2way = 2'dx;
        end
      endcase
    end
  endfunction
  function automatic priority_sel_1b_2way (input reg [1:0] sel, input reg case0, input reg case1, input reg default_value);
    begin
      casez (sel)
        2'b?1: begin
          priority_sel_1b_2way = case0;
        end
        2'b10: begin
          priority_sel_1b_2way = case1;
        end
        2'b00: begin
          priority_sel_1b_2way = default_value;
        end
        default: begin
          // Propagate X
          priority_sel_1b_2way = 1'dx;
        end
      endcase
    end
  endfunction

  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg [15:0] x__input_flop;
  reg [15:0] y__input_flop;
  always @ (posedge clk) begin
    x__input_flop <= x;
    y__input_flop <= y;
  end

  // ===== Pipe stage 1:
  wire [7:0] p1_y_bexp__2_comb;
  wire p1_literal_37025_comb;
  wire [7:0] p1_x_bexp__2_comb;
  wire [7:0] p1_y_bexpnot__1_comb;
  wire [8:0] p1_x_bexp_extended__2_comb;
  wire [8:0] p1_y_bexpnot_extended__1_comb;
  wire [8:0] p1_full_result_comb;
  wire p1_overflow_detected_comb;
  wire [6:0] p1_tuple_index_37032_comb;
  wire [6:0] p1_tuple_index_37033_comb;
  wire [7:0] p1_x_bexp__3_comb;
  wire [7:0] p1_literal_37035_comb;
  wire [7:0] p1_y_bexp__3_comb;
  wire p1_literal_37037_comb;
  wire [6:0] p1_x_fraction__1_comb;
  wire p1_ne_37039_comb;
  wire [6:0] p1_y_fraction__1_comb;
  wire p1_ne_37041_comb;
  wire p1_nc_comb;
  wire [7:0] p1_fraction_x_comb;
  wire [7:0] p1_sign_ext_37044_comb;
  wire [7:0] p1_fraction_y_comb;
  wire [7:0] p1_sign_ext_37046_comb;
  wire [7:0] p1_narrowed_result_comb;
  wire [7:0] p1_x_bexpor_mask__1_comb;
  wire [6:0] p1_literal_37049_comb;
  wire [7:0] p1_fraction_x__1_comb;
  wire [7:0] p1_fraction_y__1_comb;
  wire [2:0] p1_xddend_x__2_squeezed_const_lsb_bits_comb;
  wire [7:0] p1_result_comb;
  wire [7:0] p1_concat_37054_comb;
  wire p1_tuple_index_37055_comb;
  wire p1_tuple_index_37056_comb;
  wire [8:0] p1_wide_x__1_comb;
  wire [10:0] p1_wide_y_shift_bits_comb;
  wire [7:0] p1_shift_comb;
  wire [11:0] p1_literal_37060_comb;
  wire p1_xor_37061_comb;
  wire [8:0] p1_neg_37062_comb;
  wire [10:0] p1_shrl_37063_comb;
  wire [6:0] p1_not_37064_comb;
  wire [11:0] p1_shll_37065_comb;
  wire [8:0] p1_xddend_x__2_squeezed_comb;
  wire [1:0] p1_literal_37067_comb;
  wire [7:0] p1_bit_slice_37068_comb;
  wire [7:0] p1_concat_37069_comb;
  wire [7:0] p1_not_37070_comb;
  wire [7:0] p1_bit_slice_37071_comb;
  wire [9:0] p1_sign_ext_37072_comb;
  wire [9:0] p1_concat_37073_comb;
  wire [7:0] p1_nor_37074_comb;
  wire [9:0] p1_add_37075_comb;
  wire p1_bit_slice_37076_comb;
  wire p1_sticky_comb;
  wire [8:0] p1_bit_slice_37078_comb;
  wire [1:0] p1_bit_slice_37079_comb;
  wire p1_or_37080_comb;
  wire [11:0] p1_fraction_comb;
  wire p1_fraction__2_comb;
  wire [11:0] p1_neg_37083_comb;
  wire [11:0] p1_xbs_fraction__1_comb;
  wire p1_bit_slice_37087_comb;
  wire p1_bit_slice_37088_comb;
  wire p1_bit_slice_37089_comb;
  wire p1_bit_slice_37090_comb;
  wire p1_bit_slice_37086_comb;
  wire p1_bit_slice_37085_comb;
  wire p1_or_37095_comb;
  wire p1_nor_37096_comb;
  wire p1_nor_37097_comb;
  wire p1_not_37098_comb;
  wire p1_not_37099_comb;
  wire p1_bit_slice_37091_comb;
  wire p1_bit_slice_37092_comb;
  wire p1_not_37094_comb;
  wire p1_not_37093_comb;
  wire p1_nor_37105_comb;
  wire p1_and_37106_comb;
  wire p1_nor_37107_comb;
  wire p1_nor_37108_comb;
  wire p1_or_37100_comb;
  wire p1_nor_37101_comb;
  wire p1_nor_37103_comb;
  wire p1_nor_37104_comb;
  wire p1_nor_37102_comb;
  wire [1:0] p1_concat_37112_comb;
  wire [1:0] p1_concat_37113_comb;
  wire [1:0] p1_concat_37114_comb;
  wire [1:0] p1_concat_37115_comb;
  wire p1_nor_37109_comb;
  wire [1:0] p1_concat_37111_comb;
  wire [1:0] p1_concat_37110_comb;
  wire p1_not_37117_comb;
  wire p1_and_37118_comb;
  wire [1:0] p1_priority_sel_37120_comb;
  wire [1:0] p1_sel_37236_comb;
  wire p1_bit_slice_37116_comb;
  wire p1_nor_37123_comb;
  wire [2:0] p1_concat_37125_comb;
  wire [2:0] p1_concat_37124_comb;
  wire p1_bit_slice_37121_comb;
  wire p1_not_37122_comb;
  wire [2:0] p1_sel_37235_comb;
  wire [1:0] p1_literal_37126_comb;
  wire p1_nor_37127_comb;
  wire p1_nor_37128_comb;
  wire [1:0] p1_bit_slice_37130_comb;
  wire p1_and_37131_comb;
  wire [3:0] p1_concat_37133_comb;
  wire [3:0] p1_concat_37132_comb;
  wire p1_or_reduce_37134_comb;
  wire [2:0] p1_bit_slice_37135_comb;
  wire [9:0] p1_raw_norm_comb;
  wire [3:0] p1_init_shift_comb;
  wire p1_bit_slice_37138_comb;
  wire p1_or_37139_comb;
  wire p1_or_37140_comb;
  wire p1_or_reduce_37141_comb;
  wire [9:0] p1_shifted_norm_comb;
  wire p1_and_37143_comb;
  wire p1_and_37144_comb;
  wire p1_or_37145_comb;
  wire [8:0] p1_concat_37146_comb;
  wire [8:0] p1_literal_37147_comb;
  wire [6:0] p1_unrounded_frac_comb;
  wire p1_sel_37149_comb;
  wire p1_and_37150_comb;
  wire [8:0] p1_add_37151_comb;
  wire [5:0] p1_literal_37152_comb;
  wire p1_and_reduce_37153_comb;
  wire p1_do_round_up_comb;
  wire [7:0] p1_MAX_EXPONENT_comb;
  wire [9:0] p1_concat_37156_comb;
  wire [9:0] p1_concat_37157_comb;
  wire [8:0] p1_literal_37158_comb;
  wire p1_rounding_carry__1_comb;
  wire p1_eq_37160_comb;
  wire p1_eq_37161_comb;
  wire p1_eq_37162_comb;
  wire p1_eq_37163_comb;
  wire [9:0] p1_literal_37164_comb;
  wire p1_bit_slice_37165_comb;
  wire p1_bit_slice_37166_comb;
  wire [9:0] p1_yase_bexp__1_comb;
  wire [9:0] p1_yexp__2_comb;
  wire p1_not_37169_comb;
  wire p1_not_37170_comb;
  wire p1_x_sign__1_comb;
  wire p1_not_37172_comb;
  wire p1_not_37173_comb;
  wire p1_y_sign__1_comb;
  wire p1_eq_37175_comb;
  wire p1_nor_37176_comb;
  wire p1_nor_37177_comb;
  wire p1_and_37178_comb;
  wire p1_and_37179_comb;
  wire [9:0] p1_yexp__1_comb;
  wire [9:0] p1_literal_37181_comb;
  wire p1_nor_37182_comb;
  wire p1_nor_37183_comb;
  wire p1_and_37184_comb;
  wire p1_and_37185_comb;
  wire p1_fraction_is_zero_comb;
  wire p1_not_37187_comb;
  wire p1_is_operand_inf_comb;
  wire p1_sle_37189_comb;
  wire p1_is_overflow_comb;
  wire p1_has_pos_inf_comb;
  wire p1_has_neg_inf_comb;
  wire p1_nor_37193_comb;
  wire p1_or_37194_comb;
  wire p1_nor_37195_comb;
  wire p1_nor_37196_comb;
  wire p1_and_37197_comb;
  wire [1:0] p1_concat_37198_comb;
  wire p1_and_37199_comb;
  wire p1_not_37200_comb;
  wire [7:0] p1_bit_slice_37201_comb;
  wire p1_nor_37202_comb;
  wire [6:0] p1_concat_37203_comb;
  wire p1_not_37204_comb;
  wire p1_is_result_nan_comb;
  wire p1_result_sign_comb;
  wire p1_not_37207_comb;
  wire [7:0] p1_sel_37208_comb;
  wire [7:0] p1_sign_ext_37209_comb;
  wire [6:0] p1_rounded_frac_comb;
  wire [6:0] p1_sign_ext_37211_comb;
  wire p1_not_37212_comb;
  wire p1_result_sign__1_comb;
  wire p1_or_37214_comb;
  wire [7:0] p1_result_exp_comb;
  wire [6:0] p1_result_fraction__2_comb;
  wire [6:0] p1_FRACTION_HIGH_BIT_comb;
  wire p1_result_sign__2_comb;
  wire [7:0] p1_result_exponent__2_comb;
  wire [6:0] p1_result_fraction__3_comb;
  wire [15:0] p1_tuple_37225_comb;
  assign p1_y_bexp__2_comb = y__input_flop[14:7];
  assign p1_literal_37025_comb = 1'h0;
  assign p1_x_bexp__2_comb = x__input_flop[14:7];
  assign p1_y_bexpnot__1_comb = ~p1_y_bexp__2_comb;
  assign p1_x_bexp_extended__2_comb = {p1_literal_37025_comb, p1_x_bexp__2_comb};
  assign p1_y_bexpnot_extended__1_comb = {p1_literal_37025_comb, p1_y_bexpnot__1_comb};
  assign p1_full_result_comb = p1_x_bexp_extended__2_comb + p1_y_bexpnot_extended__1_comb;
  assign p1_overflow_detected_comb = p1_full_result_comb[8];
  assign p1_tuple_index_37032_comb = y__input_flop[6:0];
  assign p1_tuple_index_37033_comb = x__input_flop[6:0];
  assign p1_x_bexp__3_comb = p1_overflow_detected_comb ? p1_x_bexp__2_comb : p1_y_bexp__2_comb;
  assign p1_literal_37035_comb = 8'h00;
  assign p1_y_bexp__3_comb = p1_overflow_detected_comb ? p1_y_bexp__2_comb : p1_x_bexp__2_comb;
  assign p1_literal_37037_comb = 1'h1;
  assign p1_x_fraction__1_comb = p1_overflow_detected_comb ? p1_tuple_index_37033_comb : p1_tuple_index_37032_comb;
  assign p1_ne_37039_comb = p1_x_bexp__3_comb != p1_literal_37035_comb;
  assign p1_y_fraction__1_comb = p1_overflow_detected_comb ? p1_tuple_index_37032_comb : p1_tuple_index_37033_comb;
  assign p1_ne_37041_comb = p1_y_bexp__3_comb != p1_literal_37035_comb;
  assign p1_nc_comb = ~p1_overflow_detected_comb;
  assign p1_fraction_x_comb = {p1_literal_37037_comb, p1_x_fraction__1_comb};
  assign p1_sign_ext_37044_comb = {8{p1_ne_37039_comb}};
  assign p1_fraction_y_comb = {p1_literal_37037_comb, p1_y_fraction__1_comb};
  assign p1_sign_ext_37046_comb = {8{p1_ne_37041_comb}};
  assign p1_narrowed_result_comb = p1_full_result_comb[7:0];
  assign p1_x_bexpor_mask__1_comb = {8{p1_nc_comb}};
  assign p1_literal_37049_comb = 7'h00;
  assign p1_fraction_x__1_comb = p1_fraction_x_comb & p1_sign_ext_37044_comb;
  assign p1_fraction_y__1_comb = p1_fraction_y_comb & p1_sign_ext_37046_comb;
  assign p1_xddend_x__2_squeezed_const_lsb_bits_comb = 3'h0;
  assign p1_result_comb = p1_narrowed_result_comb ^ p1_x_bexpor_mask__1_comb;
  assign p1_concat_37054_comb = {p1_literal_37049_comb, p1_overflow_detected_comb};
  assign p1_tuple_index_37055_comb = x__input_flop[15:15];
  assign p1_tuple_index_37056_comb = y__input_flop[15:15];
  assign p1_wide_x__1_comb = {p1_literal_37025_comb, p1_fraction_x__1_comb};
  assign p1_wide_y_shift_bits_comb = {p1_fraction_y__1_comb, p1_xddend_x__2_squeezed_const_lsb_bits_comb};
  assign p1_shift_comb = p1_result_comb + p1_concat_37054_comb;
  assign p1_literal_37060_comb = 12'hfff;
  assign p1_xor_37061_comb = p1_tuple_index_37055_comb ^ p1_tuple_index_37056_comb;
  assign p1_neg_37062_comb = -p1_wide_x__1_comb;
  assign p1_shrl_37063_comb = p1_shift_comb >= 8'h0b ? 11'h000 : p1_wide_y_shift_bits_comb >> p1_shift_comb;
  assign p1_not_37064_comb = ~p1_y_fraction__1_comb;
  assign p1_shll_37065_comb = p1_shift_comb >= 8'h0c ? 12'h000 : p1_literal_37060_comb << p1_shift_comb;
  assign p1_xddend_x__2_squeezed_comb = p1_xor_37061_comb ? p1_neg_37062_comb : p1_wide_x__1_comb;
  assign p1_literal_37067_comb = 2'h0;
  assign p1_bit_slice_37068_comb = p1_shrl_37063_comb[10:3];
  assign p1_concat_37069_comb = {p1_literal_37025_comb, p1_not_37064_comb};
  assign p1_not_37070_comb = ~p1_sign_ext_37046_comb;
  assign p1_bit_slice_37071_comb = p1_shll_37065_comb[10:3];
  assign p1_sign_ext_37072_comb = {{1{p1_xddend_x__2_squeezed_comb[8]}}, p1_xddend_x__2_squeezed_comb};
  assign p1_concat_37073_comb = {p1_literal_37067_comb, p1_bit_slice_37068_comb};
  assign p1_nor_37074_comb = ~(p1_concat_37069_comb | p1_not_37070_comb | p1_bit_slice_37071_comb);
  assign p1_add_37075_comb = p1_sign_ext_37072_comb + p1_concat_37073_comb;
  assign p1_bit_slice_37076_comb = p1_shrl_37063_comb[0];
  assign p1_sticky_comb = p1_nor_37074_comb != p1_literal_37035_comb;
  assign p1_bit_slice_37078_comb = p1_add_37075_comb[8:0];
  assign p1_bit_slice_37079_comb = p1_shrl_37063_comb[2:1];
  assign p1_or_37080_comb = p1_bit_slice_37076_comb | p1_sticky_comb;
  assign p1_fraction_comb = {p1_bit_slice_37078_comb, p1_bit_slice_37079_comb, p1_or_37080_comb};
  assign p1_fraction__2_comb = p1_add_37075_comb[9];
  assign p1_neg_37083_comb = -p1_fraction_comb;
  assign p1_xbs_fraction__1_comb = p1_fraction__2_comb ? p1_neg_37083_comb : p1_fraction_comb;
  assign p1_bit_slice_37087_comb = p1_xbs_fraction__1_comb[11];
  assign p1_bit_slice_37088_comb = p1_xbs_fraction__1_comb[10];
  assign p1_bit_slice_37089_comb = p1_xbs_fraction__1_comb[9];
  assign p1_bit_slice_37090_comb = p1_xbs_fraction__1_comb[8];
  assign p1_bit_slice_37086_comb = p1_xbs_fraction__1_comb[6];
  assign p1_bit_slice_37085_comb = p1_xbs_fraction__1_comb[4];
  assign p1_or_37095_comb = p1_bit_slice_37087_comb | p1_bit_slice_37088_comb;
  assign p1_nor_37096_comb = ~(p1_bit_slice_37089_comb | p1_bit_slice_37090_comb);
  assign p1_nor_37097_comb = ~(p1_bit_slice_37087_comb | p1_bit_slice_37088_comb);
  assign p1_not_37098_comb = ~p1_bit_slice_37088_comb;
  assign p1_not_37099_comb = ~p1_bit_slice_37090_comb;
  assign p1_bit_slice_37091_comb = p1_xbs_fraction__1_comb[7];
  assign p1_bit_slice_37092_comb = p1_xbs_fraction__1_comb[5];
  assign p1_not_37094_comb = ~p1_bit_slice_37086_comb;
  assign p1_not_37093_comb = ~p1_bit_slice_37085_comb;
  assign p1_nor_37105_comb = ~(p1_or_37095_comb | p1_nor_37096_comb);
  assign p1_and_37106_comb = p1_nor_37097_comb & p1_nor_37096_comb;
  assign p1_nor_37107_comb = ~(p1_bit_slice_37087_comb | p1_not_37098_comb);
  assign p1_nor_37108_comb = ~(p1_bit_slice_37089_comb | p1_not_37099_comb);
  assign p1_or_37100_comb = p1_bit_slice_37091_comb | p1_bit_slice_37086_comb;
  assign p1_nor_37101_comb = ~(p1_bit_slice_37092_comb | p1_bit_slice_37085_comb);
  assign p1_nor_37103_comb = ~(p1_bit_slice_37091_comb | p1_bit_slice_37086_comb);
  assign p1_nor_37104_comb = ~(p1_bit_slice_37091_comb | p1_not_37094_comb);
  assign p1_nor_37102_comb = ~(p1_bit_slice_37092_comb | p1_not_37093_comb);
  assign p1_concat_37112_comb = {p1_nor_37105_comb, p1_and_37106_comb};
  assign p1_concat_37113_comb = {p1_nor_37107_comb, p1_literal_37025_comb};
  assign p1_concat_37114_comb = {p1_literal_37037_comb, p1_nor_37108_comb};
  assign p1_concat_37115_comb = {p1_nor_37097_comb, p1_nor_37107_comb};
  assign p1_nor_37109_comb = ~(p1_or_37100_comb | p1_nor_37101_comb);
  assign p1_concat_37111_comb = {p1_nor_37103_comb, p1_nor_37104_comb};
  assign p1_concat_37110_comb = {p1_literal_37037_comb, p1_nor_37102_comb};
  assign p1_not_37117_comb = ~p1_and_37106_comb;
  assign p1_and_37118_comb = p1_nor_37103_comb & p1_nor_37101_comb;
  assign p1_priority_sel_37120_comb = priority_sel_2b_2way(p1_concat_37112_comb, p1_concat_37113_comb, p1_concat_37114_comb, p1_concat_37115_comb);
  assign p1_sel_37236_comb = p1_nor_37109_comb ? p1_concat_37110_comb : p1_concat_37111_comb;
  assign p1_bit_slice_37116_comb = p1_xbs_fraction__1_comb[2];
  assign p1_nor_37123_comb = ~(p1_not_37117_comb | p1_and_37118_comb);
  assign p1_concat_37125_comb = {p1_and_37106_comb, p1_priority_sel_37120_comb};
  assign p1_concat_37124_comb = {p1_literal_37037_comb, p1_sel_37236_comb};
  assign p1_bit_slice_37121_comb = p1_xbs_fraction__1_comb[3];
  assign p1_not_37122_comb = ~p1_bit_slice_37116_comb;
  assign p1_sel_37235_comb = p1_nor_37123_comb ? p1_concat_37124_comb : p1_concat_37125_comb;
  assign p1_literal_37126_comb = 2'h2;
  assign p1_nor_37127_comb = ~(p1_bit_slice_37121_comb | p1_bit_slice_37116_comb);
  assign p1_nor_37128_comb = ~(p1_bit_slice_37121_comb | p1_not_37122_comb);
  assign p1_bit_slice_37130_comb = p1_xbs_fraction__1_comb[1:0];
  assign p1_and_37131_comb = p1_and_37106_comb & p1_and_37118_comb;
  assign p1_concat_37133_comb = {p1_literal_37025_comb, p1_sel_37235_comb};
  assign p1_concat_37132_comb = {p1_literal_37126_comb, p1_nor_37127_comb, p1_nor_37128_comb};
  assign p1_or_reduce_37134_comb = |p1_bit_slice_37130_comb;
  assign p1_bit_slice_37135_comb = p1_xbs_fraction__1_comb[2:0];
  assign p1_raw_norm_comb = p1_xbs_fraction__1_comb[11:2];
  assign p1_init_shift_comb = p1_and_37131_comb ? p1_concat_37132_comb : p1_concat_37133_comb;
  assign p1_bit_slice_37138_comb = p1_xbs_fraction__1_comb[1];
  assign p1_or_37139_comb = p1_bit_slice_37116_comb | p1_bit_slice_37076_comb | p1_sticky_comb;
  assign p1_or_37140_comb = p1_bit_slice_37121_comb | p1_or_reduce_37134_comb;
  assign p1_or_reduce_37141_comb = |p1_bit_slice_37135_comb;
  assign p1_shifted_norm_comb = p1_init_shift_comb >= 4'ha ? 10'h000 : p1_raw_norm_comb << p1_init_shift_comb;
  assign p1_and_37143_comb = p1_bit_slice_37089_comb & p1_bit_slice_37138_comb & p1_or_37139_comb;
  assign p1_and_37144_comb = p1_bit_slice_37116_comb & p1_or_37140_comb;
  assign p1_or_37145_comb = p1_bit_slice_37085_comb | p1_or_reduce_37141_comb;
  assign p1_concat_37146_comb = {p1_literal_37025_comb, p1_x_bexp__3_comb};
  assign p1_literal_37147_comb = 9'h001;
  assign p1_unrounded_frac_comb = p1_shifted_norm_comb[8:2];
  assign p1_sel_37149_comb = p1_bit_slice_37088_comb ? p1_and_37144_comb : p1_and_37143_comb;
  assign p1_and_37150_comb = p1_bit_slice_37121_comb & p1_or_37145_comb;
  assign p1_add_37151_comb = p1_concat_37146_comb + p1_literal_37147_comb;
  assign p1_literal_37152_comb = 6'h00;
  assign p1_and_reduce_37153_comb = &p1_unrounded_frac_comb;
  assign p1_do_round_up_comb = p1_bit_slice_37087_comb ? p1_and_37150_comb : p1_sel_37149_comb;
  assign p1_MAX_EXPONENT_comb = 8'hff;
  assign p1_concat_37156_comb = {p1_literal_37025_comb, p1_add_37151_comb};
  assign p1_concat_37157_comb = {p1_literal_37152_comb, p1_init_shift_comb};
  assign p1_literal_37158_comb = 9'h000;
  assign p1_rounding_carry__1_comb = p1_and_reduce_37153_comb & p1_do_round_up_comb;
  assign p1_eq_37160_comb = p1_x_bexp__3_comb == p1_MAX_EXPONENT_comb;
  assign p1_eq_37161_comb = p1_x_fraction__1_comb == p1_literal_37049_comb;
  assign p1_eq_37162_comb = p1_y_bexp__3_comb == p1_MAX_EXPONENT_comb;
  assign p1_eq_37163_comb = p1_y_fraction__1_comb == p1_literal_37049_comb;
  assign p1_literal_37164_comb = 10'h000;
  assign p1_bit_slice_37165_comb = p1_shrl_37063_comb[1];
  assign p1_bit_slice_37166_comb = p1_shrl_37063_comb[2];
  assign p1_yase_bexp__1_comb = p1_concat_37156_comb - p1_concat_37157_comb;
  assign p1_yexp__2_comb = {p1_literal_37158_comb, p1_rounding_carry__1_comb};
  assign p1_not_37169_comb = ~p1_eq_37160_comb;
  assign p1_not_37170_comb = ~p1_eq_37161_comb;
  assign p1_x_sign__1_comb = p1_overflow_detected_comb ? p1_tuple_index_37055_comb : p1_tuple_index_37056_comb;
  assign p1_not_37172_comb = ~p1_eq_37162_comb;
  assign p1_not_37173_comb = ~p1_eq_37163_comb;
  assign p1_y_sign__1_comb = p1_overflow_detected_comb ? p1_tuple_index_37056_comb : p1_tuple_index_37055_comb;
  assign p1_eq_37175_comb = p1_add_37075_comb == p1_literal_37164_comb;
  assign p1_nor_37176_comb = ~(p1_bit_slice_37165_comb | p1_bit_slice_37166_comb);
  assign p1_nor_37177_comb = ~(p1_bit_slice_37076_comb | p1_sticky_comb);
  assign p1_and_37178_comb = p1_eq_37160_comb & p1_eq_37161_comb;
  assign p1_and_37179_comb = p1_eq_37162_comb & p1_eq_37163_comb;
  assign p1_yexp__1_comb = p1_yase_bexp__1_comb + p1_yexp__2_comb;
  assign p1_literal_37181_comb = 10'h0ff;
  assign p1_nor_37182_comb = ~(p1_not_37169_comb | p1_not_37170_comb | p1_x_sign__1_comb);
  assign p1_nor_37183_comb = ~(p1_not_37172_comb | p1_not_37173_comb | p1_y_sign__1_comb);
  assign p1_and_37184_comb = p1_eq_37160_comb & p1_eq_37161_comb & p1_x_sign__1_comb;
  assign p1_and_37185_comb = p1_eq_37162_comb & p1_eq_37163_comb & p1_y_sign__1_comb;
  assign p1_fraction_is_zero_comb = p1_eq_37175_comb & p1_nor_37176_comb & p1_nor_37177_comb;
  assign p1_not_37187_comb = ~p1_fraction__2_comb;
  assign p1_is_operand_inf_comb = p1_and_37178_comb | p1_and_37179_comb;
  assign p1_sle_37189_comb = $signed(p1_yexp__1_comb) <= $signed(p1_literal_37164_comb);
  assign p1_is_overflow_comb = $signed(p1_yexp__1_comb) >= $signed(p1_literal_37181_comb);
  assign p1_has_pos_inf_comb = p1_nor_37182_comb | p1_nor_37183_comb;
  assign p1_has_neg_inf_comb = p1_and_37184_comb | p1_and_37185_comb;
  assign p1_nor_37193_comb = ~(p1_fraction_is_zero_comb | p1_not_37187_comb);
  assign p1_or_37194_comb = p1_is_operand_inf_comb | p1_fraction_is_zero_comb | p1_sle_37189_comb | p1_is_overflow_comb;
  assign p1_nor_37195_comb = ~(p1_not_37169_comb | p1_eq_37161_comb);
  assign p1_nor_37196_comb = ~(p1_not_37172_comb | p1_eq_37163_comb);
  assign p1_and_37197_comb = p1_has_pos_inf_comb & p1_has_neg_inf_comb;
  assign p1_concat_37198_comb = {p1_nor_37193_comb, p1_fraction_is_zero_comb};
  assign p1_and_37199_comb = p1_tuple_index_37055_comb & p1_tuple_index_37056_comb;
  assign p1_not_37200_comb = ~p1_y_sign__1_comb;
  assign p1_bit_slice_37201_comb = p1_yexp__1_comb[7:0];
  assign p1_nor_37202_comb = ~(p1_fraction_is_zero_comb | p1_sle_37189_comb);
  assign p1_concat_37203_comb = {p1_literal_37152_comb, p1_do_round_up_comb};
  assign p1_not_37204_comb = ~p1_or_37194_comb;
  assign p1_is_result_nan_comb = p1_nor_37195_comb | p1_nor_37196_comb | p1_and_37197_comb;
  assign p1_result_sign_comb = priority_sel_1b_2way(p1_concat_37198_comb, p1_and_37199_comb, p1_not_37200_comb, p1_y_sign__1_comb);
  assign p1_not_37207_comb = ~p1_has_pos_inf_comb;
  assign p1_sel_37208_comb = p1_is_overflow_comb ? p1_MAX_EXPONENT_comb : p1_bit_slice_37201_comb;
  assign p1_sign_ext_37209_comb = {8{p1_nor_37202_comb}};
  assign p1_rounded_frac_comb = p1_unrounded_frac_comb + p1_concat_37203_comb;
  assign p1_sign_ext_37211_comb = {7{p1_not_37204_comb}};
  assign p1_not_37212_comb = ~p1_is_result_nan_comb;
  assign p1_result_sign__1_comb = p1_is_operand_inf_comb ? p1_not_37207_comb : p1_result_sign_comb;
  assign p1_or_37214_comb = p1_is_result_nan_comb | p1_is_operand_inf_comb;
  assign p1_result_exp_comb = p1_sel_37208_comb & p1_sign_ext_37209_comb;
  assign p1_result_fraction__2_comb = p1_rounded_frac_comb & p1_sign_ext_37211_comb;
  assign p1_FRACTION_HIGH_BIT_comb = 7'h40;
  assign p1_result_sign__2_comb = p1_not_37212_comb & p1_result_sign__1_comb;
  assign p1_result_exponent__2_comb = p1_or_37214_comb ? p1_MAX_EXPONENT_comb : p1_result_exp_comb;
  assign p1_result_fraction__3_comb = p1_is_result_nan_comb ? p1_FRACTION_HIGH_BIT_comb : p1_result_fraction__2_comb;
  assign p1_tuple_37225_comb = {p1_result_sign__2_comb, p1_result_exponent__2_comb, p1_result_fraction__3_comb};

  // Registers for pipe stage 1:
  reg [15:0] out__output_flop;
  always @ (posedge clk) begin
    out__output_flop <= p1_tuple_37225_comb;
  end
  assign out = out__output_flop;
endmodule

