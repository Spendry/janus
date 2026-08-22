// law_alu.v -- transform. One operation per stream, not one per element.
//
// If a stream is lawful it is three numbers, and a linear operation on the
// stream is the same operation on those three numbers. Scaling a law scales
// everything it describes; adding two laws adds the streams they describe.
// A million elements and three numbers cost the same here, which is the
// whole argument of the machine reduced to an ALU.
//
// The multiply is deliberately absent. Measured, a scale-by-constant unit is
// 10,238 cells against this one's 1,010 -- ten times the rest of the ALU for
// an operation whose frequency has never been measured. One shared multiplier
// for a fabric is defensible; one per lane, bought on a guess, is not.
`default_nettype none

module law_alu #(parameter W = 32)(
    input  wire [1:0]          op,      // 0 add laws, 1 offset, 2 negate, 3 pass
    input  wire signed [W-1:0] av, ad1, ad2,
    input  wire signed [W-1:0] bv, bd1, bd2,
    input  wire signed [W-1:0] k,
    output wire signed [W-1:0] rv, rd1, rd2
);
    assign rv  = (op==2'd0) ? av + bv   : (op==2'd1) ? av + k : (op==2'd2) ? -av  : av;
    assign rd1 = (op==2'd0) ? ad1 + bd1 :                       (op==2'd2) ? -ad1 : ad1;
    assign rd2 = (op==2'd0) ? ad2 + bd2 :                       (op==2'd2) ? -ad2 : ad2;
endmodule

`default_nettype wire
