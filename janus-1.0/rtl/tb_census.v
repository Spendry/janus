`timescale 1ns/1ps
module tb_census;
    reg clk=0, rst_n=0, new_array=0, in_valid=0, ovf=0;
    reg signed [31:0] in_x;
    wire cls_valid, bail; wire [1:0] cls;
    janus_census dut(.clk(clk),.rst_n(rst_n),.new_array(new_array),
        .in_valid(in_valid),.in_x(in_x),.ovf(ovf),
        .cls_valid(cls_valid),.cls(cls),.bail(bail));
    always #5 clk=~clk;
    integer errors, i;
    task feed16(input integer base, input integer stride, input integer wild);
        begin
            @(negedge clk); new_array=1; @(negedge clk); new_array=0;
            for (i=0;i<16;i=i+1) begin
                @(negedge clk); in_valid=1;
                in_x = base + stride*i + ((wild && i==7) ? 1000000 : 0);
                @(posedge clk); #1;
            end
            @(negedge clk); in_valid=0;
        end
    endtask
    initial begin
        errors=0;
        #12 rst_n=1;
        feed16(1000,7,0); #2;
        if (cls!==2'd2) begin errors=errors+1; $display("FAIL affine cls=%0d",cls); end
        feed16(30,3,0); #2;   // max 30+45=75 < 256, but stride constant -> affine wins
        if (cls!==2'd2) begin errors=errors+1; $display("FAIL affine2 cls=%0d",cls); end
        feed16(10,0,1); #2;   // constant with a wild spike: not affine, max huge
        if (cls!==2'd0) begin errors=errors+1; $display("FAIL wide cls=%0d",cls); end
        // narrow non-affine: alternate small values
        @(negedge clk); new_array=1; @(negedge clk); new_array=0;
        for (i=0;i<16;i=i+1) begin
            @(negedge clk); in_valid=1; in_x=(i%3==0)?5:((i%3==1)?90:40);
            @(posedge clk); #1;
        end
        @(negedge clk); in_valid=0; #2;
        if (cls!==2'd1) begin errors=errors+1; $display("FAIL narrow cls=%0d",cls); end
        // the liar: classified narrow, then the packed lane overflows
        if (bail!==0) begin errors=errors+1; $display("FAIL early bail"); end
        @(negedge clk); ovf=1; @(negedge clk); ovf=0; #2;
        if (bail!==1 || cls!==2'd0) begin errors=errors+1; $display("FAIL liar bail=%0d cls=%0d",bail,cls); end
        if (errors==0) $display("PASS  affine, narrow, wide, and the liar caught by its consequence. 6 tests, 0 errors.");
        else $display("%0d errors",errors);
        $finish;
    end
endmodule
