`timescale 1ns/1ps
module tb_tmc;
    reg clk=0, rst_n=0, req_valid=0;
    reg [1:0] req_bank; reg [7:0] req_row;
    wire gr_valid; wire [15:0] gr_fin, dbg_now;
    janus_tmc dut(.clk(clk),.rst_n(rst_n),.req_valid(req_valid),
        .req_bank(req_bank),.req_row(req_row),
        .gr_valid(gr_valid),.gr_fin(gr_fin),.dbg_now(dbg_now));
    always #5 clk=~clk;
    integer errors, i, b, r, gap;
    integer nf [0:3]; integer orow [0:3]; integer ov [0:3];
    integer m_start, m_lat, m_fin, seed;
    initial begin
        errors=0; seed=42;
        for (i=0;i<4;i=i+1) begin nf[i]=0; ov[i]=0; orow[i]=0; end
        #12 rst_n=1;
        for (i=0;i<60;i=i+1) begin
            gap = $unsigned($random(seed))%3;
            repeat(gap) @(negedge clk);
            @(negedge clk);
            b = $unsigned($random(seed))%4;
            r = $unsigned($random(seed))%8;      // few rows: exercise open-row hits
            req_valid=1; req_bank=b[1:0]; req_row=r[7:0];
            #3;
            // reference model, same closed form, computed independently
            m_lat  = (ov[b] && orow[b]==r) ? 5 : 15;
            m_start= (dbg_now > nf[b]) ? dbg_now : nf[b];
            m_fin  = m_start + m_lat;
            if (gr_fin !== m_fin[15:0]) begin errors=errors+1;
                $display("FAIL req %0d bank %0d: fin=%0d model=%0d",i,b,gr_fin,m_fin); end
            nf[b]=m_fin; orow[b]=r; ov[b]=1;
            @(posedge clk); #1; req_valid=0;
        end
        // one directed check: back-to-back same row must pay only tCAS
        @(negedge clk); req_valid=1; req_bank=0; req_row=7; #3;
        m_fin = ((dbg_now>nf[0])?dbg_now:nf[0]) + ((ov[0]&&orow[0]==7)?5:15);
        nf[0]=m_fin; orow[0]=7; ov[0]=1;
        @(posedge clk); #1; req_valid=0;
        @(negedge clk); req_valid=1; req_bank=0; req_row=7; #3;
        if (gr_fin !== (((dbg_now>nf[0])?dbg_now:nf[0])+5)) begin
            errors=errors+1; $display("FAIL open-row hit not tCAS"); end
        @(posedge clk); #1; req_valid=0;
        if (errors==0) $display("PASS  61 requests, closed-form completions match the model, open-row hit pays tCAS. 61 tests, 0 errors.");
        else $display("%0d errors",errors);
        $finish;
    end
endmodule
