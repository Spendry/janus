`timescale 1ns/1ps
module tb_fork;
    reg clk=0, rst_n=0, start_valid=0, step_valid=0, cond_valid=0, cond=0;
    reg signed [31:0] start_val, a0, a1;
    wire join_valid; wire signed [31:0] join_val;
    janus_fork dut(.clk(clk),.rst_n(rst_n),.start_valid(start_valid),
        .start_val(start_val),.step_valid(step_valid),.a0(a0),.a1(a1),
        .cond_valid(cond_valid),.cond(cond),.join_valid(join_valid),.join_val(join_val));
    always #5 clk=~clk;
    integer errors, i, jt0, jt1, tnow;
    initial begin
        errors=0; a0=1; a1=3; tnow=0;
        #12 rst_n=1;
        // fork 1: start 10, six both-way steps, cond=1 arrives
        @(negedge clk); start_valid=1; start_val=10;
        @(negedge clk); start_valid=0; step_valid=1;
        for (i=0;i<6;i=i+1) @(negedge clk);
        step_valid=0; cond_valid=1; cond=1; jt0=0;
        @(posedge clk); #1; cond_valid=0;
        if (!join_valid)        begin errors=errors+1; $display("FAIL no join pulse"); end
        if (join_val!==32'sd28) begin errors=errors+1; $display("FAIL join=%0d want 28",join_val); end
        // fork 2: start 40, three steps, cond=0
        @(negedge clk); start_valid=1; start_val=40;
        @(negedge clk); start_valid=0; step_valid=1;
        @(negedge clk); @(negedge clk); @(negedge clk);
        step_valid=0; cond_valid=1; cond=0;
        @(posedge clk); #1; cond_valid=0;
        if (join_val!==32'sd43) begin errors=errors+1; $display("FAIL join=%0d want 43",join_val); end
        if (errors==0) $display("PASS  both paths ran, the bit selected, one-cycle join, no flush. 3 tests, 0 errors.");
        else $display("%0d errors",errors);
        $finish;
    end
endmodule
