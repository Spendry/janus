// janus_cell_fr.v -- janus_cell plus one input: freerun. While freerun
// is high and she is locked, she stops consulting the world entirely --
// misses are ignored and the generator advances every clock regardless
// of in_valid. This is the residue invariant made switchable: the
// channel can be cut and the computation continues, because everything
// predictable already crossed once and was metabolized.
// Identical to janus_cell in every respect when freerun = 0.
`default_nettype none
module janus_cell_fr #(parameter W=32) (
    input  wire                clk,
    input  wire                rst_n,
    input  wire                in_valid,
    input  wire signed [W-1:0] in_x,
    input  wire                freerun,
    output wire                locked,
    output wire                demote,
    output wire                pred_valid,
    output wire signed [W-1:0] pred
);
    reg                mode;
    reg signed [W-1:0] h1, h2, h3;
    reg        [2:0]   cnt;
    reg signed [W-1:0] v, d1, d2;

    wire signed [W-1:0] d1b = in_x - h3;
    wire signed [W-1:0] d1a = h3   - h2;
    wire signed [W-1:0] d2c = d1b  - d1a;
    wire signed [W-1:0] pd2 = d1a  - (h2 - h1);

    wire can_lock  = (!mode) && in_valid && (cnt >= 3'd3) && (d2c == pd2);
    wire miss_raw  =  mode  && in_valid && (in_x != v + d1);
    wire miss      =  miss_raw && !freerun;              // miss2
    wire hold      = (mode && in_valid && !miss_raw) || (freerun && mode); // hold2
    wire step_gen  =  hold;                              // generator advances

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            mode <= 1'b0; cnt <= 3'd0;
            h1 <= 0; h2 <= 0; h3 <= 0; v <= 0; d1 <= 0; d2 <= 0;
        end else if (mode) begin
            if (miss) begin
                mode <= 1'b0; h3 <= in_x; cnt <= 3'd1;
            end else if (step_gen) begin
                v  <= v + d1;
                d1 <= d1 + d2;
            end
        end else if (in_valid) begin
            if (can_lock) begin
                mode <= 1'b1; v <= in_x; d1 <= d1b + d2c; d2 <= d2c;
            end else begin
                h1 <= h2; h2 <= h3; h3 <= in_x;
                cnt <= (cnt == 3'd7) ? 3'd7 : cnt + 3'd1;
            end
        end
    end

    assign locked     = mode;
    assign demote     = miss;
    assign pred_valid = hold | can_lock;
    assign pred       = hold ? (v + d1) + (d1 + d2)
                             : in_x + d1b + d2c;
endmodule
`default_nettype wire
