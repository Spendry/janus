// janus_demo.v -- Session 9 as a module: the twin world, the feed
// selector, the free-run cell, and the stride unit riding her signals.
// Three acts are switch-operated: reseed the world (you are the hazard),
// sever the channel (she computes on), reconcile (one miss, and back).
`default_nettype none
module janus_demo #(parameter W=32) (
    input  wire                clk,
    input  wire                rst_n,
    // the stored world (a ROM, or anything)
    input  wire signed [W-1:0] rom_x,
    input  wire                rom_valid,
    // the generated world (the twin)
    input  wire                w_load,
    input  wire signed [W-1:0] w_seed_v,
    input  wire signed [W-1:0] w_seed_d1,
    input  wire signed [W-1:0] w_seed_d2,
    input  wire                w_run,
    // the two switches that make the show
    input  wire                live,      // 0 = watch the ROM, 1 = watch the twin
    input  wire                freerun,   // 1 = sever the channel
    output wire signed [W-1:0] world_x,
    output wire                locked,
    output wire                demote,
    output wire signed [W-1:0] pred,
    output wire [7:0]          k
);
    wire signed [W-1:0] twin_x;
    wire                twin_valid;
    janus_world #(.W(W)) WORLD (
        .clk(clk), .rst_n(rst_n),
        .load(w_load), .seed_v(w_seed_v), .seed_d1(w_seed_d1),
        .seed_d2(w_seed_d2), .run(w_run),
        .x(twin_x), .x_valid(twin_valid)
    );

    wire signed [W-1:0] feed_x  = live ? twin_x     : rom_x;
    wire                feed_ok = live ? twin_valid : rom_valid;
    assign world_x = feed_x;

    wire hold_i;
    janus_cell_fr #(.W(W)) CELL (
        .clk(clk), .rst_n(rst_n),
        .in_valid(feed_ok), .in_x(feed_x), .freerun(freerun),
        .locked(locked), .demote(demote),
        .pred_valid(), .pred(pred)
    );
    assign hold_i = locked & feed_ok & ~demote;

    janus_stride #(.KW(8)) STRIDE (
        .clk(clk), .rst_n(rst_n),
        .ev_valid(hold_i | demote), .miss(demote),
        .cap(8'd16), .k(k)
    );
endmodule
`default_nettype wire
