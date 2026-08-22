`timescale 1ns/1ps
// tb_law_alu.v -- an operation on a law must equal the same operation on
// every element of the stream it describes. That equality is the claim.
module tb_law_alu;
    localparam W=32;
    reg [1:0] op=0;
    reg signed [W-1:0] av=0,ad1=0,ad2=0, bv=0,bd1=0,bd2=0, k=0;
    wire signed [W-1:0] rv,rd1,rd2;
    law_alu #(.W(W)) DUT(.op(op),.av(av),.ad1(ad1),.ad2(ad2),
        .bv(bv),.bd1(bd1),.bd2(bd2),.k(k),.rv(rv),.rd1(rd1),.rd2(rd2));

    integer i, errs;
    reg signed [W-1:0] x [0:15];
    reg signed [W-1:0] y [0:15];
    reg signed [W-1:0] g [0:15];
    reg signed [W-1:0] vv, dd;

    task expand(input signed [W-1:0] v0, input signed [W-1:0] d10,
                input signed [W-1:0] d20);
      begin
        vv=v0; dd=d10;
        for (i=0;i<16;i=i+1) begin g[i]=vv; vv=vv+dd; dd=dd+d20; end
      end
    endtask

    initial begin
        errs=0;
        // two lawful streams
        expand(3,5,2);      for(i=0;i<16;i=i+1) x[i]=g[i];
        expand(100,-7,3);   for(i=0;i<16;i=i+1) y[i]=g[i];

        // ---- add two laws == add the streams elementwise ---------------
        op=2'd0; av=3; ad1=5; ad2=2; bv=100; bd1=-7; bd2=3; #1;
        expand(rv,rd1,rd2);
        for (i=0;i<16;i=i+1)
          if (g[i] !== x[i]+y[i]) begin
            errs=errs+1;
            if (errs<4) $display("  FAIL add i=%0d got %0d want %0d",i,g[i],x[i]+y[i]);
          end

        // ---- offset a law == add k to every element --------------------
        op=2'd1; av=3; ad1=5; ad2=2; k=1000; #1;
        expand(rv,rd1,rd2);
        for (i=0;i<16;i=i+1)
          if (g[i] !== x[i]+1000) begin errs=errs+1;
            if(errs<4) $display("  FAIL offset i=%0d",i); end

        // ---- negate a law == negate every element ----------------------
        op=2'd2; av=3; ad1=5; ad2=2; #1;
        expand(rv,rd1,rd2);
        for (i=0;i<16;i=i+1)
          if (g[i] !== -x[i]) begin errs=errs+1;
            if(errs<4) $display("  FAIL negate i=%0d",i); end

        $display("");
        $display("  three operations, each on three numbers, each equal to the");
        $display("  same operation on all 16 elements. At a million elements the");
        $display("  cost here is unchanged: three numbers in, three out.");
        if (errs==0)
            $display("PASS  add, offset and negate on a law agree with the stream elementwise. 3 tests, 0 errors.");
        else $display("FAIL  %0d errors", errs);
        $finish;
    end
endmodule
