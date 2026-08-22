`timescale 1ns/1ps
module tb_stride;
    reg clk=0, rst_n=0, ev_valid=0, miss=0; reg [7:0] cap;
    wire [7:0] k;
    janus_stride dut(.clk(clk),.rst_n(rst_n),.ev_valid(ev_valid),.miss(miss),.cap(cap),.k(k));
    always #5 clk=~clk;
    integer errors, i;
    reg [7:0] expect_k [0:9];
    reg m [0:9];
    initial begin
        errors=0; cap=16;
        // events:      s  s  s  s  s  M  s   s   M  s
        expect_k[0]=2;  m[0]=0;  expect_k[1]=4;  m[1]=0;
        expect_k[2]=8;  m[2]=0;  expect_k[3]=16; m[3]=0;
        expect_k[4]=16; m[4]=0;  expect_k[5]=8;  m[5]=1;
        expect_k[6]=9;  m[6]=0;  expect_k[7]=10; m[7]=0;
        expect_k[8]=5;  m[8]=1;  expect_k[9]=6;  m[9]=0;
        #12 rst_n=1;
        if (k!==1) begin errors=errors+1; $display("FAIL reset k=%0d",k); end
        for (i=0;i<10;i=i+1) begin
            @(negedge clk); ev_valid=1; miss=m[i];
            @(posedge clk); #1;
            if (k!==expect_k[i]) begin errors=errors+1;
                $display("FAIL step %0d k=%0d want %0d",i,k,expect_k[i]); end
        end
        ev_valid=0;
        if (errors==0) $display("PASS  slow-start doubles, AIMD adds and halves, cap holds. 11 tests, 0 errors.");
        else $display("%0d errors",errors);
        $finish;
    end
endmodule
