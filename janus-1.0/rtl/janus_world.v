// janus_world.v -- the twin. The same generator half of janus_cell, run
// forward as a source: v += d1; d1 += d2. Seeded on load, stepped on
// run. This is the world made of law rather than of stored facts, and
// it exists so the channel between world and machine can be severed on
// camera while computation continues.
`default_nettype none
module janus_world #(parameter W=32) (
    input  wire                clk,
    input  wire                rst_n,
    input  wire                load,      // take the seeds
    input  wire signed [W-1:0] seed_v,
    input  wire signed [W-1:0] seed_d1,
    input  wire signed [W-1:0] seed_d2,
    input  wire                run,       // advance one step per clock
    output wire signed [W-1:0] x,         // the emitted stream
    output wire                x_valid
);
    reg signed [W-1:0] v, d1, d2;
    reg                live;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            v <= 0; d1 <= 0; d2 <= 0; live <= 1'b0;
        end else if (load) begin
            v <= seed_v; d1 <= seed_d1; d2 <= seed_d2; live <= 1'b1;
        end else if (run && live) begin
            v  <= v + d1;
            d1 <= d1 + d2;
        end
    end
    assign x       = v;
    assign x_valid = live;
endmodule
`default_nettype wire
