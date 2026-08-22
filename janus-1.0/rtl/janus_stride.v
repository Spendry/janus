// janus_stride.v -- hazard-adaptive commitment: slow-start + AIMD.
// Double until the first miss, then add one per success; halve on every
// miss, never zero. The cap arrives as an input so the machine can set it
// from its own hazard estimate (k* = sqrt(2/lambda), cap = 4k*/3).
module janus_stride #(parameter KW=8) (
    input clk, input rst_n,
    input ev_valid, input miss,
    input [KW-1:0] cap,
    output reg [KW-1:0] k
);
    reg slow;
    wire [KW-1:0] grown = slow ? (k<<1) : (k+1'b1);
    wire [KW-1:0] capd  = (grown>cap) ? cap : grown;
    wire [KW-1:0] halved= (k>>1)==0 ? {{(KW-1){1'b0}},1'b1} : (k>>1);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin k<=1; slow<=1'b1; end
        else if (ev_valid) begin
            if (miss) begin k<=halved; slow<=1'b0; end
            else k<=capd;
        end
    end
endmodule
