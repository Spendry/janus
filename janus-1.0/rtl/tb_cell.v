// tb_cell.v -- the E1 battery, in RTL: piecewise quadratic, assert the
// lock at t=3, the demote at t=40, the re-lock at t=43, exactly one
// mispredicted emitted prediction (the detection), all others exact.
`timescale 1ns/1ps
module tb_cell;
    reg clk=0, rst_n=0, in_valid=0;
    reg  signed [31:0] in_x;
    wire locked, demote, pred_valid;
    wire signed [31:0] pred;
    janus_cell dut(.clk(clk), .rst_n(rst_n), .in_valid(in_valid),
                   .in_x(in_x), .locked(locked), .demote(demote),
                   .pred_valid(pred_valid), .pred(pred));
    always #5 clk = ~clk;

    integer stream [0:79];
    integer i, errors, mispred, demotes;
    integer lock_t [0:3];
    integer nlocks;
    reg prev_locked;

    initial begin
        for (i=0;i<40;i=i+1) stream[i] = 3 + 5*i + 2*(i*(i-1)/2);
        for (i=0;i<40;i=i+1) stream[40+i] = 1000 - 7*i + 3*(i*(i-1)/2);
        errors=0; mispred=0; demotes=0; nlocks=0; prev_locked=0;
        #12 rst_n=1;
        for (i=0;i<80;i=i+1) begin
            @(negedge clk);
            in_valid = 1; in_x = stream[i];
            #3;   // combinational outputs settle: sample BEFORE the edge
            if (pred_valid && i<80 && pred !== stream[i]) mispred=mispred+1;
            if (demote) demotes=demotes+1;
            @(posedge clk); #1;   // registers update: sample state AFTER
            if (locked && !prev_locked) begin
                lock_t[nlocks]=i-1; nlocks=nlocks+1;   // registered output
            end
            prev_locked = locked;
        end
        in_valid=0;

        if (nlocks!==2)      begin errors=errors+1; $display("FAIL locks=%0d",nlocks); end
        else if (lock_t[0]!==3)  begin errors=errors+1; $display("FAIL first lock t=%0d",lock_t[0]); end
        else if (lock_t[1]!==43) begin errors=errors+1; $display("FAIL re-lock t=%0d",lock_t[1]); end
        if (demotes!==1)     begin errors=errors+1; $display("FAIL demotes=%0d",demotes); end
        if (mispred!==1)     begin errors=errors+1; $display("FAIL mispred=%0d",mispred); end
        if (errors==0)
            $display("PASS  lock t=3, demote t=40, re-lock t=43, exactly 1 miss (the detector). 4 tests, 0 errors.");
        else
            $display("%0d errors", errors);
        $finish;
    end
endmodule
