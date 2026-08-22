// janus_innov -- the cell with no modes.
//
// The two-face cell alternates: fit until the law is known, then generate
// until it breaks. That structure needs a mode bit, a sample counter, two
// comparators and two data paths, and it is not what the founding principle
// says. "Every unit is an observer and an actor at the same time" does not
// mean alternately.
//
// This one only ever generates. Each sample it predicts, subtracts to get
// the part it did not predict, and folds that back into the law. When the
// law is right the correction is zero and the machine adds nothing to
// nothing, three times, forever.
//
//   pred = v + d1
//   e    = x - pred          <- the innovation: what was not predicted
//   v   <- x                 <- a wire, because pred + e IS x
//   d1  <- d1 + d2 + 2e
//   d2  <- d2 + e
//
// The gains are not chosen. a=1 zeroes the position error in one step; the
// remaining error matrix [[1-b,1],[-c,1]] is nilpotent exactly when b=2 and
// c=1. Convergence is then exact in three samples, from any state, for any
// quadratic. Doubling is a shift, so there are no multipliers.
//
// Prior art named honestly: this is an alpha-beta-gamma tracker with
// deadbeat gains, and e is what the tracking literature has called the
// innovation since the 1960s. "Cost tracks surprise" and "work is
// proportional to the innovation" are the same sentence.
module janus_innov #(parameter W=32, parameter Q=2)(
    input clk, input rst_n, input valid,
    input signed [W-1:0] x,
    output locked, output demote,
    output signed [W-1:0] pred, output pred_valid
);
    reg signed [W-1:0] v, d1, d2;
    reg [1:0] quiet;                 // consecutive samples with nothing new

    wire signed [W-1:0] p = v + d1;
    wire signed [W-1:0] e = x - p;
    wire surprised = |e;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin v<=0; d1<=0; d2<=0; quiet<=0; end
        else if (valid) begin
            v  <= x;                              // pred + e, which is x
            d1 <= d1 + d2 + {e[W-2:0],1'b0};      // + 2e, a shift
            d2 <= d2 + e;
            quiet <= surprised ? 2'd0 : (quiet==Q[1:0] ? quiet : quiet+2'd1);
        end
    end

    assign locked     = (quiet == Q[1:0]);
    assign demote     = locked && valid && surprised;
    assign pred       = p;
    assign pred_valid = locked;
endmodule
