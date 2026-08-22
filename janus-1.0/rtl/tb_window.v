`timescale 1ns/1ps
module tb_window;
    reg clk=0, rst_n=0, wr_valid=0, rd_valid=0, clear=0;
    reg [15:0] wr_addr, rd_addr;
    wire wvalid_o, rd_stale, bail;
    janus_window dut(.clk(clk),.rst_n(rst_n),.wr_valid(wr_valid),.wr_addr(wr_addr),
        .rd_valid(rd_valid),.rd_addr(rd_addr),.clear(clear),
        .wvalid_o(wvalid_o),.rd_stale(rd_stale),.bail(bail));
    always #5 clk=~clk;
    integer i, errors, stale_n, fresh_n;
    // truth stores for the read-after-write check (E14 semantics)
    integer lane_copy [0:255]; integer anchor [0:255]; integer got;
    initial begin
        errors=0; stale_n=0; fresh_n=0;
        for (i=0;i<256;i=i+1) begin lane_copy[i]=7*i+3; anchor[i]=7*i+3; end
        #12 rst_n=1;
        // clustered batch write [100,140)
        for (i=100;i<140;i=i+1) begin
            @(negedge clk); wr_valid=1; wr_addr=i[15:0];
            anchor[i]=1000000+i;                 // anchor is the point of truth
        end
        @(negedge clk); wr_valid=0;
        // walk the region: count stale vs fresh, and verify values
        for (i=0;i<256;i=i+1) begin
            @(negedge clk); rd_valid=1; rd_addr=i[15:0]; #3;
            if (rd_stale) begin stale_n=stale_n+1; got=anchor[i]; end
            else          begin fresh_n=fresh_n+1; got=lane_copy[i]; end
            if (i>=100 && i<140) begin
                if (got!==1000000+i) begin errors=errors+1; $display("FAIL raw i=%0d",i); end
            end else if (got!==7*i+3) begin errors=errors+1; $display("FAIL fresh i=%0d",i); end
        end
        @(negedge clk); rd_valid=0;
        if (stale_n!==40 || fresh_n!==216) begin errors=errors+1;
            $display("FAIL stale=%0d fresh=%0d",stale_n,fresh_n); end
        if (bail!==0) begin errors=errors+1; $display("FAIL early bail"); end
        // scattered writes: stretch the window past half the region
        @(negedge clk); clear=1; @(negedge clk); clear=0;
        @(negedge clk); wr_valid=1; wr_addr=3;
        @(negedge clk); wr_addr=250;
        @(negedge clk); wr_valid=0; #3;
        if (bail!==1) begin errors=errors+1; $display("FAIL no bail on scatter"); end
        if (errors==0) $display("PASS  40 stale, 216 fresh, values via anchor, honest bail. 4 tests, 0 errors.");
        else $display("%0d errors",errors);
        $finish;
    end
endmodule
