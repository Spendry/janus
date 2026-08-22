// janus_emit -- the third verb. A law becomes values only here.
//
// The consumer asks; the emitter answers at the consumer's tick. Nothing is
// produced in advance, so nothing is buffered: the queue between a fast
// producer and a slow consumer exists to hold values that arrived early, and
// here none do. The producer handed over three numbers and stopped.
//
// Two answering strategies, and the difference is whether the consumer walks
// or jumps. Walking is two adds. Jumping is a multiply. Most consumers walk,
// so the walk is the fast path and the jump is allowed to cost.
//
//   STEP mode : the next value, one add-pair, one cycle.
//   SEEK mode : any value, by walking to it -- |dt| cycles, no multiplier.
//
// A third strategy exists and is deliberately not built here: evaluate the
// closed form directly with a multiplier, O(1) for any jump. It measured
// 4,311 cells against this module's few hundred, so it is worth having only
// where jumps are common and large. That is an access-pattern question, and
// guessing it is how a machine acquires a multiplier it does not need.
`default_nettype none

module janus_emit #(parameter W = 32, parameter TW = 16)(
    input  wire                clk,
    input  wire                rst_n,

    // load a law, valid from time t0
    input  wire                load,
    input  wire signed [W-1:0] v_in,
    input  wire signed [W-1:0] d1_in,
    input  wire signed [W-1:0] d2_in,
    input  wire [TW-1:0]       t0_in,

    // the consumer asks, at its own rate
    input  wire                req,        // give me one
    input  wire                seek,       // ...at this time instead of the next
    input  wire [TW-1:0]       seek_t,

    output wire signed [W-1:0] val,        // what the law says
    output reg                 val_valid,
    output wire [TW-1:0]       t_now,      // where the emitter has walked to
    output wire                busy        // walking; not ready to answer
);
    reg signed [W-1:0] v, d1, d2;
    reg [TW-1:0]       t;
    reg [TW-1:0]       target;
    reg                walking;

    wire ahead   = (target > t);
    assign busy  = walking && ahead;
    assign val   = v;
    assign t_now = t;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            v<=0; d1<=0; d2<=0; t<=0; target<=0; walking<=0; val_valid<=0;
        end else begin
            val_valid <= 1'b0;

            if (load) begin
                v <= v_in; d1 <= d1_in; d2 <= d2_in;
                t <= t0_in; target <= t0_in; walking <= 1'b0;
            end
            else if (walking) begin
                if (ahead) begin
                    v <= v + d1; d1 <= d1 + d2; t <= t + 1'b1;   // one step
                end else begin
                    walking <= 1'b0; val_valid <= 1'b1;           // arrived
                end
            end
            else if (req) begin
                if (seek) begin
                    target <= seek_t;
                    if (seek_t > t) walking <= 1'b1;
                    else            val_valid <= 1'b1;   // already there or behind
                end else begin
                    v <= v + d1; d1 <= d1 + d2; t <= t + 1'b1;
                    target <= t + 1'b1;
                    val_valid <= 1'b1;
                end
            end
        end
    end
endmodule

`default_nettype wire
