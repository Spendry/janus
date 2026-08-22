// janus_window.v -- the write window: fit-coherence in two registers.
// Tracks only min and max written address since the last refit. A read
// inside the window is stale (chase the anchor, refit); outside, the
// generated projection stands. If the window exceeds the bail fraction,
// demote everything -- the sorting paper's own bailout, in hardware.
module janus_window #(parameter AW=16, REGION=256, BAILNUM=1, BAILDEN=2) (
    input clk, input rst_n,
    input wr_valid, input [AW-1:0] wr_addr,
    input rd_valid, input [AW-1:0] rd_addr,
    input clear,
    output wvalid_o,
    output rd_stale,
    output bail
);
    reg wvalid; reg [AW-1:0] wlo, whi;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin wvalid<=0; wlo<=0; whi<=0; end
        else if (clear) wvalid<=0;
        else if (wr_valid) begin
            if (!wvalid) begin wvalid<=1; wlo<=wr_addr; whi<=wr_addr; end
            else begin
                if (wr_addr<wlo) wlo<=wr_addr;
                if (wr_addr>whi) whi<=wr_addr;
            end
        end
    end
    assign wvalid_o = wvalid;
    assign rd_stale = rd_valid && wvalid && (rd_addr>=wlo) && (rd_addr<=whi);
    assign bail     = wvalid && ((whi-wlo+1)*BAILDEN > REGION*BAILNUM);
endmodule
