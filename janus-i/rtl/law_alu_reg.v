// The ALU as it will actually sit: between two law registers. A bare
// combinational block has no timing of its own; what matters is the path
// from the register that feeds it to the register that catches it.
module law_alu_reg #(parameter W=32)(
    input clk, input rst_n, input en, input [1:0] op,
    input signed [W-1:0] av,ad1,ad2, bv,bd1,bd2, k,
    output reg signed [W-1:0] rv,rd1,rd2
);
    wire signed [W-1:0] wv,wd1,wd2;
    law_alu #(.W(W)) U(.op(op),.av(av),.ad1(ad1),.ad2(ad2),
        .bv(bv),.bd1(bd1),.bd2(bd2),.k(k),.rv(wv),.rd1(wd1),.rd2(wd2));
    always @(posedge clk or negedge rst_n)
      if(!rst_n) begin rv<=0; rd1<=0; rd2<=0; end
      else if(en) begin rv<=wv; rd1<=wd1; rd2<=wd2; end
endmodule
