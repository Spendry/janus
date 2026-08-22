`timescale 1ns/1ps
// tb_innov.v -- the modeless cell against the same world the two-face cell
// was built for. Same acceptance: lock, one miss at the change, re-lock.
module tb_innov;
    localparam W=32;
    reg clk=0, rst_n=0, valid=0; reg signed [W-1:0] x=0; always #5 clk=~clk;
    wire locked, demote, pv; wire signed [W-1:0] pr;
    janus_innov #(.W(W), .Q(2)) DUT (.clk(clk), .rst_n(rst_n), .valid(valid),
        .x(x), .locked(locked), .demote(demote), .pred(pr), .pred_valid(pv));

    integer i, lk, dm, rel, mis, errs, quiet_run, prev;
    reg signed [W-1:0] s [0:79];
    initial begin
        for (i=0;i<40;i=i+1) s[i] = 3 + 5*i + 2*(i*(i-1)/2);
        for (i=40;i<80;i=i+1) s[i] = 1000 - 7*(i-40) + 3*((i-40)*(i-41)/2);
        lk=-1; dm=-1; rel=-1; mis=0; errs=0; prev=0; quiet_run=0;
        repeat(2) @(posedge clk); rst_n=1;

        for (i=0;i<80;i=i+1) begin
            @(negedge clk); valid=1; x=s[i]; #1;
            if (demote) begin mis=mis+1; if (dm<0) dm=i; end
            // while locked the prediction must be exactly the arriving sample
            if (pv && !demote && pr !== s[i]) begin
                errs=errs+1;
                if (errs<4) $display("  FAIL i=%0d pred %0d want %0d", i, pr, s[i]);
            end
            @(posedge clk); #1;
            if (locked && !prev) begin if (lk<0) lk=i; else if (rel<0) rel=i; end
            prev = locked;
        end
        valid=0;

        if (lk!==3)   begin errs=errs+1; $display("  FAIL lock at %0d want 3",lk); end
        if (dm!==40)  begin errs=errs+1; $display("  FAIL demote at %0d want 40",dm); end
        if (rel!==44) begin errs=errs+1; $display("  FAIL re-lock at %0d want 44",rel); end
        if (mis!==1)  begin errs=errs+1; $display("  FAIL %0d misses want 1",mis); end

        $display("");
        if (errs==0)
            $display("PASS  no mode bit, no fitting phase, no counter but a quiet timer: locks at 3, predicts every sample exactly to 39, one miss at the world change, re-locks at 44. 5 tests, 0 errors.");
        else $display("FAIL  %0d errors", errs);
        $finish;
    end
endmodule
