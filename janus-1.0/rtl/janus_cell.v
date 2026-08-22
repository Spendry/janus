// janus_cell_v5.v -- every output registered. Behaviour identical, the
// event layer delayed one cycle. See tb_cell.
// janus_cell.v -- the bidirectional cell, Janus's core primitive.
// Forward (locked): v += d1; d1 += d2 -- the TGM generator, acting.
// Backward (observing): successive differences of the incoming stream --
// the same arithmetic with the sign flipped, looking.
// Locks when the second difference repeats; a miss while locked demotes
// on the spot. Observation window: 4 registers (degree+2), per the v1.3
// window audit. Lock and miss decisions are combinational (error ledger 1).
module janus_cell #(parameter W=32) (
    input                 clk,
    input                 rst_n,
    input                 in_valid,
    input  signed [W-1:0] in_x,
    output                locked,
    output                demote,          // one-cycle pulse: the miss
    output                pred_valid,
    output signed [W-1:0] pred             // prediction of the NEXT sample
);
    reg               mode;                // 0 observe, 1 generate
    reg signed [W-1:0] h1, h2, h3;        // last three prior samples
    reg        [2:0]   cnt;               // prior samples held (saturates)
    reg signed [W-1:0] v, d1, d2;

    // all decision arithmetic on wires from registered state + current input
    wire signed [W-1:0] d1b = in_x - h3;
    wire signed [W-1:0] d1a = h3   - h2;
    wire signed [W-1:0] d2c = d1b  - d1a;
    wire signed [W-1:0] pd2 = d1a  - (h2 - h1);

    wire can_lock = (!mode) && in_valid && (cnt >= 3'd3) && (d2c == pd2);
    wire miss     =  mode  && in_valid && (in_x != v + d1);
    wire hold     =  mode  && in_valid && !miss;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            mode <= 1'b0; cnt <= 3'd0;
            h1 <= 0; h2 <= 0; h3 <= 0; v <= 0; d1 <= 0; d2 <= 0;
        end else if (in_valid) begin
            if (mode) begin
                if (miss) begin            // the consequence contains the information
                    mode <= 1'b0;
                    h3   <= in_x;          // hist = [x]
                    cnt  <= 3'd1;
                end else begin
                    v  <= v + d1;
                    d1 <= d1 + d2;
                end
            end else begin
                if (can_lock) begin
                    mode <= 1'b1;
                    v    <= in_x;
                    d1   <= d1b + d2c;
                    d2   <= d2c;
                end else begin
                    h1  <= h2; h2 <= h3; h3 <= in_x;
                    cnt <= (cnt == 3'd7) ? 3'd7 : cnt + 3'd1;
                end
            end
        end
    end

    // The emitted prediction is registered and fed only from the generator's
    // own state. Two things left the critical path with this change. The old
    // form ran combinationally from the in_x port through three chained
    // adders to the pred port -- a port-to-port path paying both external
    // delays -- and its lock-cycle branch was the only reason in_x reached
    // the adders at all. Now in_x reaches comparators and the h-chain only.
    //
    // The cost: on the cycle she locks, no prediction is emitted. She still
    // locks at the same sample and every later prediction is unchanged; the
    // consumer simply receives the first generated value one cycle later.
    wire signed [W-1:0] pred_next = (v + d1) + (d1 + d2);   // v' + d1'
    wire                pv_next   = hold;

    reg signed [W-1:0] pred_q;
    reg                pv_q;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin pred_q <= 0; pv_q <= 1'b0; end
        else        begin pred_q <= pred_next; pv_q <= pv_next; end
    end

    // Every output is a flop. Before this, `demote` ran from the d1 register
    // through a 32-bit add and a 32-bit inequality straight out the pin --
    // combinational logic ending at a port, paying the external delay, and
    // the longest path in the cell once the prediction chain was registered.
    //
    // Nothing about what the machine does changes. The event layer moves one
    // tick: a consumer of demote, locked or pred_valid sees it on the cycle
    // after the sample that caused it, not on the same cycle. The cell's own
    // decisions are unaffected -- they are taken from the combinational
    // wires internally, exactly as before.
    reg locked_q, demote_q;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin locked_q <= 1'b0; demote_q <= 1'b0; end
        else        begin locked_q <= mode;  demote_q <= miss;  end
    end

    assign locked     = locked_q;
    assign demote     = demote_q;
    assign pred_valid = pv_q;
    assign pred       = pred_q;
endmodule
