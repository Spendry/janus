// janus_slack.v -- criticality as a subtraction, not a prediction.
//
// A fork can be run now, paying a region of speculative work, or parked in
// the deposit ring until its condition arrives. Choosing between them needs
// to know whether parking still meets the consumer's deadline. On a machine
// whose schedules are generated, both sides of that question are already
// closed form: E13 makes the condition's arrival time a closed form, and the
// generated schedule makes the consumer's due time one too.
//
//     slack = due - (arrive + resume + region)
//
// slack >= 0: park it, waste nothing, still make the deadline.
// slack <  0: fork now, pay one region.
//
// A von Neumann machine would have to predict both terms and could be wrong
// about either. This one subtracts two numbers it already holds, so the rule
// equals the oracle whenever the inputs are exact -- which is the whole
// difference between a criticality heuristic and a criticality unit.
//
// The module also picks the most urgent of four pending forks, which is the
// primitive an EDF-by-slack scheduler needs: under lane pressure, serve the
// smallest slack first rather than the oldest request.
`default_nettype none

module janus_slack #(
    parameter TW = 16              // width of a time
)(
    input  wire                clk,
    input  wire                rst_n,

    // one fork under consideration
    input  wire                req_valid,
    input  wire [TW-1:0]       arrive,     // a, closed form from E13
    input  wire [TW-1:0]       due,        // d, from the generated schedule
    input  wire [TW-1:0]       resume,     // cost of waking a parked fork
    input  wire [TW-1:0]       region,     // R, cost of one speculative region

    output wire signed [TW:0]  slack,      // one bit wider: it may go negative
    output wire                fork_now,   // slack < 0
    output wire                deposit,    // slack >= 0

    // four pending forks, for EDF-by-slack under lane pressure
    input  wire [3:0]          pend_valid,
    input  wire signed [TW:0]  pend_s0,
    input  wire signed [TW:0]  pend_s1,
    input  wire signed [TW:0]  pend_s2,
    input  wire signed [TW:0]  pend_s3,
    output wire [1:0]          urgent,     // index of the smallest slack
    output wire                urgent_valid
);
    // ---- the subtraction ------------------------------------------------
    wire [TW+1:0] cost = {2'b0, arrive} + {2'b0, resume} + {2'b0, region};
    wire signed [TW+1:0] s_wide = $signed({2'b0, due}) - $signed(cost);
    assign slack    = s_wide[TW:0];
    assign fork_now = req_valid && s_wide[TW+1];        // sign bit: negative
    assign deposit  = req_valid && !s_wide[TW+1];

    // ---- the most urgent of four ----------------------------------------
    // A comparator tree, not a sort: only the minimum is ever needed.
    wire signed [TW:0] big = {1'b0, {TW{1'b1}}};        // stand-in for absent
    wire signed [TW:0] c0 = pend_valid[0] ? pend_s0 : big;
    wire signed [TW:0] c1 = pend_valid[1] ? pend_s1 : big;
    wire signed [TW:0] c2 = pend_valid[2] ? pend_s2 : big;
    wire signed [TW:0] c3 = pend_valid[3] ? pend_s3 : big;

    wire a01 = (c0 <= c1);
    wire a23 = (c2 <= c3);
    wire signed [TW:0] m01 = a01 ? c0 : c1;
    wire signed [TW:0] m23 = a23 ? c2 : c3;
    wire top = (m01 <= m23);

    assign urgent       = top ? (a01 ? 2'd0 : 2'd1)
                              : (a23 ? 2'd2 : 2'd3);
    assign urgent_valid = |pend_valid;
endmodule

`default_nettype wire
