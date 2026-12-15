module xls_capitalize(
  input wire clk,
  output wire [295:0] out
);
  wire [7:0] literal_50[0:36];
  assign literal_50[0] = 8'h45;
  assign literal_50[1] = 8'h4e;
  assign literal_50[2] = 8'h47;
  assign literal_50[3] = 8'h41;
  assign literal_50[4] = 8'h47;
  assign literal_50[5] = 8'h45;
  assign literal_50[6] = 8'h20;
  assign literal_50[7] = 8'h48;
  assign literal_50[8] = 8'h41;
  assign literal_50[9] = 8'h52;
  assign literal_50[10] = 8'h44;
  assign literal_50[11] = 8'h57;
  assign literal_50[12] = 8'h41;
  assign literal_50[13] = 8'h52;
  assign literal_50[14] = 8'h45;
  assign literal_50[15] = 8'h2d;
  assign literal_50[16] = 8'h41;
  assign literal_50[17] = 8'h43;
  assign literal_50[18] = 8'h43;
  assign literal_50[19] = 8'h45;
  assign literal_50[20] = 8'h4c;
  assign literal_50[21] = 8'h45;
  assign literal_50[22] = 8'h52;
  assign literal_50[23] = 8'h41;
  assign literal_50[24] = 8'h54;
  assign literal_50[25] = 8'h45;
  assign literal_50[26] = 8'h44;
  assign literal_50[27] = 8'h20;
  assign literal_50[28] = 8'h43;
  assign literal_50[29] = 8'h41;
  assign literal_50[30] = 8'h50;
  assign literal_50[31] = 8'h53;
  assign literal_50[32] = 8'h20;
  assign literal_50[33] = 8'h4c;
  assign literal_50[34] = 8'h4f;
  assign literal_50[35] = 8'h43;
  assign literal_50[36] = 8'h4b;

  // ===== Pipe stage 0:

  // Registers for pipe stage 0:
  reg [7:0] out__output_flop[0:36];
  always @ (posedge clk) begin
    out__output_flop[0] <= literal_50[0];
    out__output_flop[1] <= literal_50[1];
    out__output_flop[2] <= literal_50[2];
    out__output_flop[3] <= literal_50[3];
    out__output_flop[4] <= literal_50[4];
    out__output_flop[5] <= literal_50[5];
    out__output_flop[6] <= literal_50[6];
    out__output_flop[7] <= literal_50[7];
    out__output_flop[8] <= literal_50[8];
    out__output_flop[9] <= literal_50[9];
    out__output_flop[10] <= literal_50[10];
    out__output_flop[11] <= literal_50[11];
    out__output_flop[12] <= literal_50[12];
    out__output_flop[13] <= literal_50[13];
    out__output_flop[14] <= literal_50[14];
    out__output_flop[15] <= literal_50[15];
    out__output_flop[16] <= literal_50[16];
    out__output_flop[17] <= literal_50[17];
    out__output_flop[18] <= literal_50[18];
    out__output_flop[19] <= literal_50[19];
    out__output_flop[20] <= literal_50[20];
    out__output_flop[21] <= literal_50[21];
    out__output_flop[22] <= literal_50[22];
    out__output_flop[23] <= literal_50[23];
    out__output_flop[24] <= literal_50[24];
    out__output_flop[25] <= literal_50[25];
    out__output_flop[26] <= literal_50[26];
    out__output_flop[27] <= literal_50[27];
    out__output_flop[28] <= literal_50[28];
    out__output_flop[29] <= literal_50[29];
    out__output_flop[30] <= literal_50[30];
    out__output_flop[31] <= literal_50[31];
    out__output_flop[32] <= literal_50[32];
    out__output_flop[33] <= literal_50[33];
    out__output_flop[34] <= literal_50[34];
    out__output_flop[35] <= literal_50[35];
    out__output_flop[36] <= literal_50[36];
  end
  assign out = {out__output_flop[36], out__output_flop[35], out__output_flop[34], out__output_flop[33], out__output_flop[32], out__output_flop[31], out__output_flop[30], out__output_flop[29], out__output_flop[28], out__output_flop[27], out__output_flop[26], out__output_flop[25], out__output_flop[24], out__output_flop[23], out__output_flop[22], out__output_flop[21], out__output_flop[20], out__output_flop[19], out__output_flop[18], out__output_flop[17], out__output_flop[16], out__output_flop[15], out__output_flop[14], out__output_flop[13], out__output_flop[12], out__output_flop[11], out__output_flop[10], out__output_flop[9], out__output_flop[8], out__output_flop[7], out__output_flop[6], out__output_flop[5], out__output_flop[4], out__output_flop[3], out__output_flop[2], out__output_flop[1], out__output_flop[0]};
endmodule

