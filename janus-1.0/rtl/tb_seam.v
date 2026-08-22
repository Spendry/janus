`timescale 1ns/1ps
// tb_seam.v -- E21 in hardware. A 4,096-address region, a window repaired
// inside it, and the claim that four comparisons settle what a scan would
// take 4,096 to settle.
module tb_seam;
    localparam W=32, AW=16;
    reg clk=0, rst_n=0; always #5 clk=~clk;
    reg check=0;
    reg [AW-1:0] wlo=16'd1000, whi=16'd1040;
    reg signed [W-1:0] olm=0, mlm=0, nlo=0, mlo=0, nhi=0, mhi=0, ohp=0, mhp=0;
    wire vv, ok; wire [1:0] broken; wire [AW-1:0] cost;

    janus_seam #(.W(W),.AW(AW)) DUT (
        .clk(clk), .rst_n(rst_n), .check(check), .win_lo(wlo), .win_hi(whi),
        .old_at_lo_m1(olm), .mem_at_lo_m1(mlm),
        .new_at_lo(nlo),    .mem_at_lo(mlo),
        .new_at_hi(nhi),    .mem_at_hi(mhi),
        .old_at_hi_p1(ohp), .mem_at_hi_p1(mhp),
        .verdict_valid(vv), .region_ok(ok), .broken(broken), .cost(cost));

    integer errs; integer scan_cost;
    function integer law_old(input integer i); law_old = 3 + 5*i + 2*((i*(i-1))/2); endfunction
    function integer law_new(input integer i); law_new = 900 - 7*i + 3*((i*(i-1))/2); endfunction

    task present(input integer lo, input integer hi, input integer mis);
      begin
        olm = law_old(lo-1);  mlm = law_old(lo-1);
        nlo = law_new(lo);    mlo = law_new(lo + mis);   // mis shifts the repair
        nhi = law_new(hi);    mhi = law_new(hi + mis);
        ohp = law_old(hi+1);  mhp = law_old(hi+1);
      end
    endtask

    initial begin
        errs=0; scan_cost=4096;
        repeat(2) @(posedge clk); rst_n=1;

        // ---- a correct repair: both seams meet -----------------------
        @(negedge clk); present(1000,1040,0); check=1;
        @(posedge clk); #1; check=0;
        if (!vv)        begin errs=errs+1; $display("  FAIL no verdict"); end
        if (!ok)        begin errs=errs+1; $display("  FAIL good repair rejected"); end
        if (broken!==0) begin errs=errs+1; $display("  FAIL broken=%b",broken); end
        if (cost!==4)   begin errs=errs+1; $display("  FAIL cost=%0d want 4",cost); end

        // ---- a misaligned repair: the seams do not meet ---------------
        @(negedge clk); present(1000,1040,1); check=1;
        @(posedge clk); #1; check=0;
        if (ok)          begin errs=errs+1; $display("  FAIL misaligned repair accepted"); end
        if (broken===0)  begin errs=errs+1; $display("  FAIL no seam flagged"); end

        // ---- the same four comparisons on a much wider window ---------
        @(negedge clk); wlo=16'd100; whi=16'd3900; present(100,3900,0); check=1;
        @(posedge clk); #1; check=0;
        if (!ok)       begin errs=errs+1; $display("  FAIL wide window rejected"); end
        if (cost!==4)  begin errs=errs+1; $display("  FAIL wide window cost=%0d",cost); end

        $display("");
        $display("  region 4096 addresses:");
        $display("    scan would cost %0d comparisons", scan_cost);
        $display("    the seam check costs %0d, for any window width", cost);
        $display("    -> %0dx, and constant in the size of the repair", scan_cost/cost);
        if (errs==0)
            $display("PASS  seams accept a correct repair, reject a misaligned one, and cost four comparisons whether the window is 40 addresses or 3,800. 4 tests, 0 errors.");
        else
            $display("FAIL  %0d errors", errs);
        $finish;
    end
endmodule
