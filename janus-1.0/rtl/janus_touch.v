// janus_touch.v -- one touch, maximum extraction (axiom 5 as a port).
// One input port fans to three consumers in the same cycle: accumulator
// (datapath), threshold comparator (condition), and the bidirectional
// cell (fitter). Nothing is read twice; the fan is wiring, not hardware.
module janus_touch #(parameter W=32) (
    input clk, input rst_n, input in_valid,
    input signed [W-1:0] in_x,
    input signed [W-1:0] thresh,
    output reg signed [W-1:0] acc,
    output reg [7:0] crossings,
    output locked,
    output demote,                         // the miss must not be swallowed:
                                           // it drives stride, window and fetch
    output signed [W-1:0] pred,
    output pred_valid
);
    reg below;
    wire now_below = (in_x < thresh);
    janus_cell #(.W(W)) fit(.clk(clk), .rst_n(rst_n), .in_valid(in_valid),
        .in_x(in_x), .locked(locked), .demote(demote), .pred_valid(pred_valid), .pred(pred));
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin acc<=0; crossings<=0; below<=1'b1; end
        else if (in_valid) begin
            acc <= acc + in_x;
            if (below && !now_below) crossings <= crossings + 1;
            below <= now_below;
        end
    end
endmodule
