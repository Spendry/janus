// janus_tmc.v -- the temporal memory controller. DRAM timing is affine
// law; only arrival is surprise. One decision per request, at accept:
// completion time computed in closed form, one per-bank countdown
// updated. No queue scan, no recurring arbitration. The completion time
// output is the whole point: a parked task wakes at a scheduled cycle.
module janus_tmc #(parameter NB=4, BW=2, RW=8, TW=16,
                   parameter tRP=5, tRCD=5, tCAS=5) (
    input clk, input rst_n,
    input req_valid, input [BW-1:0] req_bank, input [RW-1:0] req_row,
    output gr_valid,
    output [TW-1:0] gr_fin,               // closed-form completion time
    output [TW-1:0] dbg_now
);
    reg [TW-1:0] now;
    reg [TW-1:0] next_free [0:NB-1];
    reg [RW-1:0] open_row  [0:NB-1];
    reg          row_v     [0:NB-1];
    integer i;
    wire hit = row_v[req_bank] && (open_row[req_bank]==req_row);
    wire [TW-1:0] lat   = hit ? tCAS : (tRP+tRCD+tCAS);
    wire [TW-1:0] start = (now > next_free[req_bank]) ? now : next_free[req_bank];
    wire [TW-1:0] fin   = start + lat;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            now<=0;
            for (i=0;i<NB;i=i+1) begin next_free[i]<=0; row_v[i]<=0; open_row[i]<=0; end
        end else begin
            now<=now+1'b1;
            if (req_valid) begin
                next_free[req_bank]<=fin;
                open_row[req_bank]<=req_row;
                row_v[req_bank]<=1'b1;
            end
        end
    end
    assign gr_valid=req_valid; assign gr_fin=fin; assign dbg_now=now;
endmodule
