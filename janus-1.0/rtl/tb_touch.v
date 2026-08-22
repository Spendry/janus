`timescale 1ns/1ps
module tb_touch;
    reg clk=0, rst_n=0, in_valid=0; reg signed [31:0] in_x;
    wire locked, pred_valid; wire signed [31:0] pred, acc; wire [7:0] crossings;
    janus_touch dut(.clk(clk),.rst_n(rst_n),.in_valid(in_valid),.in_x(in_x),
        .thresh(32'sd250),.acc(acc),.crossings(crossings),.locked(locked),
        .pred(pred),.pred_valid(pred_valid));
    always #5 clk=~clk;
    integer i, errors, ref_acc, lock_t;
    initial begin
        errors=0; ref_acc=0; lock_t=-1;
        #12 rst_n=1;
        for (i=0;i<64;i=i+1) begin
            @(negedge clk); in_valid=1; in_x=100+7*i; ref_acc=ref_acc+(100+7*i);
            @(posedge clk); #1;
            if (locked && lock_t<0) lock_t=i-1;   // registered output
        end
        in_valid=0; #10;
        if (acc!==ref_acc)   begin errors=errors+1; $display("FAIL acc=%0d ref=%0d",acc,ref_acc); end
        if (crossings!==1)   begin errors=errors+1; $display("FAIL crossings=%0d",crossings); end
        if (lock_t!==3)      begin errors=errors+1; $display("FAIL lock_t=%0d",lock_t); end
        if (errors==0) $display("PASS  64 loads: sum, 1 crossing, fit locked t=3. 3 tests, 0 errors.");
        else $display("%0d errors",errors);
        $finish;
    end
endmodule
