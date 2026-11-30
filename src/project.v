`default_nettype none
// 9-bit DBI encoder with selectable (accurate / approximate) voter, single file.


// ---- accurate_majority ----
module accurate_majority(
    input  wire [8:0] d,
    output reg        inv_flag
);
    integer i;
    reg [3:0] count;
    always @* begin
        count = 4'd0;
        for (i = 0; i < 9; i = i + 1)
            count = count + d[i];
        inv_flag = (count >= 4'd5);
    end
endmodule

// ---- conv_nand ----
module conv_nand(
    input  wire [8:0] d,
    output wire       inv_flag
);
    wire aoi1, aoi2, aoi3, aoi4;
    assign aoi1 = ~((d[3]&d[2]) | (d[1]&d[0]));
    assign aoi2 = ~((d[4]&d[3]) | (d[2]&d[1]));
    assign aoi3 = ~((d[7]&d[6]) | (d[5]&d[4]));
    assign aoi4 = ~((d[8]&d[7]) | (d[6]&d[5]));
    assign inv_flag = ~((aoi1|aoi2) & (aoi3|aoi4));
endmodule

// ---- conv_nor ----
module conv_nor(
    input  wire [8:0] d,
    output wire       inv_flag
);
    wire aoi1, aoi2, aoi3, aoi4;
    assign aoi1 = ~((d[3]|d[2]) & (d[1]|d[0]));
    assign aoi2 = ~((d[4]|d[3]) & (d[2]|d[1]));
    assign aoi3 = ~((d[7]|d[6]) & (d[5]|d[4]));
    assign aoi4 = ~((d[8]|d[7]) & (d[6]|d[5]));
    assign inv_flag = ~((aoi1&aoi2) | (aoi3&aoi4));
endmodule

// ---- conv_aoi ----
module conv_aoi(
    input  wire [8:0] d,
    output wire       inv_flag
);
    wire aoi1, aoi2, aoi3, aoi4;
    assign aoi1 = ~((d[3]&d[2]) | (d[1]&d[0]));
    assign aoi2 = ~((d[4]&d[3]) | (d[2]&d[1]));
    assign aoi3 = ~((d[7]&d[6]) | (d[5]&d[4]));
    assign aoi4 = ~((d[8]&d[7]) | (d[6]&d[5]));
    assign inv_flag = ~((aoi1&aoi2) | (aoi3&aoi4));
endmodule

// ---- prop_aoi_1 ----
module prop_aoi_1(
    input  wire [8:0] d,
    output wire       inv_flag
);
    wire f1, f2, f3;
    wire a1, a2, b1, b2;
    wire aoi1, aoi2, aoi3, aoi4;

    assign a1 = (d[8]&d[7]) & (d[6]&d[5]);
    assign a2 = (d[4]|d[3]) | (d[2]|d[1]);
    assign f1 = a1 & (a2 | d[0]);

    assign aoi1 = ~((d[3]&d[2]) | (d[1]&d[0]));
    assign aoi2 = ~((d[4]&d[3]) | (d[2]&d[1]));
    assign aoi3 = ~((d[7]&d[6]) | (d[5]&d[4]));
    assign aoi4 = ~((d[8]&d[7]) | (d[6]&d[5]));
    assign f2 = ~((aoi1&aoi2) | (aoi3&aoi4));

    assign b1 = (d[0]&d[1]) & (d[2]&d[3]);
    assign b2 = (d[4]|d[5]) | (d[6]|d[7]);
    assign f3 = b1 & (b2 | d[8]);

    assign inv_flag = f1 | f2 | f3;
endmodule

// ---- prop_aoi_2 ----
module prop_aoi_2(
    input  wire [8:0] d,
    output wire       inv_flag
);
    wire aoi1, aoi2, aoi3, aoi4;
    wire f1, f2, f3;
    assign aoi1 = ~((d[3]&d[2]) | (d[1]&d[0]));
    assign aoi2 = ~((d[4]&d[3]) | (d[2]&d[1]));
    assign aoi3 = ~((d[7]&d[6]) | (d[5]&d[4]));
    assign aoi4 = ~((d[8]&d[7]) | (d[6]&d[5]));
    assign f2 = ~((aoi1&aoi2) | (aoi3&aoi4));
    assign f1 = ~(aoi1|aoi2);
    assign f3 = ~(aoi3|aoi4);
    assign inv_flag = f1 | f2 | f3;
endmodule

// ---- conv_nand_mod ----
module conv_nand_mod(
    input  wire [8:0] d,
    output wire       inv_flag
);
    wire f0_out, f1_out, f2_out;
    wire [8:0] d_pi1, d_pi2;
    assign d_pi1 = {d[4], d[3], d[5], d[8], d[0], d[6], d[2], d[1], d[7]};
    assign d_pi2 = {d[1], d[5], d[8], d[2], d[4], d[7], d[6], d[3], d[0]};
    conv_nand u0 (.d(d),     .inv_flag(f0_out));
    conv_nand u1 (.d(d_pi1), .inv_flag(f1_out));
    conv_nand u2 (.d(d_pi2), .inv_flag(f2_out));
    wire n1, n2, n3;
    assign n1 = ~(f0_out & f1_out);
    assign n2 = ~(f1_out & f2_out);
    assign n3 = ~(f0_out & f2_out);
    assign inv_flag = ~(n1 & n2 & n3);
endmodule

// ---- hybrid_f0_f1_fb ----
module hybrid_f0_f1_fb(
    input  wire [8:0] d,
    output wire       inv_flag
);
    wire f0_out, f1_out, fb_out;
    conv_nand u_f0 (.d(d), .inv_flag(f0_out));
    conv_nor  u_f1 (.d(d), .inv_flag(f1_out));
    conv_aoi  u_fb (.d(d), .inv_flag(fb_out));
    assign inv_flag = (f0_out & f1_out) | (f1_out & fb_out) | (f0_out & fb_out);
endmodule

// ---- hybrid_f0_f1_p1 ----
module hybrid_f0_f1_p1(
    input  wire [8:0] d,
    output wire       inv_flag
);
    wire f0_out, f1_out, p1_out;
    conv_nand  u0 (.d(d), .inv_flag(f0_out));
    conv_nor   u1 (.d(d), .inv_flag(f1_out));
    prop_aoi_1 u2 (.d(d), .inv_flag(p1_out));
    assign inv_flag = (f0_out == f1_out) ? f0_out : p1_out;
endmodule

// ---- hybrid_f0_f1_p2 ----
module hybrid_f0_f1_p2(
    input  wire [8:0] d,
    output wire       inv_flag
);
    wire f0_out, f1_out, p2_out;
    conv_nand  u0 (.d(d), .inv_flag(f0_out));
    conv_nor   u1 (.d(d), .inv_flag(f1_out));
    prop_aoi_2 u2 (.d(d), .inv_flag(p2_out));
    assign inv_flag = (f0_out == f1_out) ? f0_out : p2_out;
endmodule


// ---- DBI encoder pieces (converted from your .sv) ----
module xor_gen (
    input  wire [7:0] din,
    input  wire [8:0] prev_codeword,
    output wire [8:0] d
);
    assign d = { (din ^ prev_codeword[8:1]), prev_codeword[0] };
endmodule

module inv_logic (
    input  wire [7:0] din,
    input  wire       inv_flag,
    output wire [7:0] enc_data
);
    assign enc_data = inv_flag ? ~din : din;
endmodule

// DBI encoder with a selectable voter (replaces the fixed accurate_majority)
module dbi_enc_sel (
    input  wire       clk,
    input  wire       rst,        // active high, async
    input  wire [3:0] sel,
    input  wire [7:0] din,
    output wire [7:0] dout,
    output wire       inv_flag,
    output wire       acc_flag_next,   // accurate voter on current d (for comparison)
    output wire       sel_flag_next    // selected voter on current d
);
    reg  [8:0] codeword_reg;
    wire [8:0] d;
    wire [7:0] enc_data_next;

    xor_gen u_xor_gen (.din(din), .prev_codeword(codeword_reg), .d(d));

    wire [9:0] o;
    accurate_majority u_acc  (.d(d), .inv_flag(o[0]));
    conv_nand         u_nand (.d(d), .inv_flag(o[1]));
    conv_nor          u_nor  (.d(d), .inv_flag(o[2]));
    conv_aoi          u_aoi  (.d(d), .inv_flag(o[3]));
    prop_aoi_1        u_p1   (.d(d), .inv_flag(o[4]));
    prop_aoi_2        u_p2   (.d(d), .inv_flag(o[5]));
    conv_nand_mod     u_nmod (.d(d), .inv_flag(o[6]));
    hybrid_f0_f1_fb   u_hfb  (.d(d), .inv_flag(o[7]));
    hybrid_f0_f1_p1   u_hp1  (.d(d), .inv_flag(o[8]));
    hybrid_f0_f1_p2   u_hp2  (.d(d), .inv_flag(o[9]));

    assign sel_flag_next = (sel < 4'd10) ? o[sel] : 1'b0;
    assign acc_flag_next = o[0];

    inv_logic u_inv (.din(din), .inv_flag(sel_flag_next), .enc_data(enc_data_next));

    always @(posedge clk or posedge rst) begin
        if (rst) codeword_reg <= 9'd0;
        else     codeword_reg <= {enc_data_next, sel_flag_next};
    end

    assign dout     = codeword_reg[8:1];
    assign inv_flag = codeword_reg[0];
endmodule

// ---- Tiny Tapeout top ----
// ui_in[7:0]   = din
// uo_out[7:0]  = dout (registered encoded bus)
// uio_out[0]   = inv_flag (registered DBI flag)
// uio_in[4:1]  = voter select (0..9)
// uio_out[5]   = accurate voter's flag for the current word
// uio_out[6]   = selected XOR accurate (voter error this cycle)
module tt_um_approx_maj9 (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
    wire inv_flag, acc_n, sel_n;
    dbi_enc_sel u_enc (
        .clk(clk), .rst(~rst_n), .sel(uio_in[4:1]), .din(ui_in),
        .dout(uo_out), .inv_flag(inv_flag),
        .acc_flag_next(acc_n), .sel_flag_next(sel_n)
    );
    assign uio_out = {1'b0, sel_n ^ acc_n, acc_n, 4'b0000, inv_flag};
    assign uio_oe  = 8'b0110_0001;
    wire _unused = &{ena, uio_in[7:5], uio_in[0], 1'b0};
endmodule
