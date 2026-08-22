// janus_fork.v -- fork/join: when the condition is late, act both ways.
// Two shadow paths advance from a common start; the arriving bit selects
// at the join. The losing path is discarded, never rolled back: no
// predictor, no flush, no replay machinery.
module janus_fork #(parameter W=32) (
    input clk, input rst_n,
    input start_valid, input signed [W-1:0] start_val,
    input step_valid,
    input signed [W-1:0] a0, input signed [W-1:0] a1,
    input cond_valid, input cond,
    output reg join_valid,
    output reg signed [W-1:0] join_val
);
    reg signed [W-1:0] p0, p1;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin p0<=0; p1<=0; join_valid<=0; join_val<=0; end
        else begin
            join_valid <= 1'b0;
            if (start_valid) begin p0<=start_val; p1<=start_val; end
            else if (step_valid) begin p0<=p0+a0; p1<=p1+a1; end
            if (cond_valid) begin
                join_val   <= cond ? p1 : p0;
                join_valid <= 1'b1;
            end
        end
    end
endmodule
