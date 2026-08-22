// janus_census.v -- the value census: Pendry Sort's Phase 0 as a router.
// A 16-sample window extracts range AND structure from the same loads
// (axiom 5), then classifies: affine -> generators, narrow -> packed
// lanes, else full width. A late overflow flags a liar (axiom 4: the
// consequence is the detector) and forces the bail to full width.
module janus_census #(parameter W=32) (
    input clk, input rst_n,
    input new_array,                       // arm for a fresh array
    input in_valid, input signed [W-1:0] in_x,
    input ovf,                             // packed-lane overflow, later
    output reg cls_valid,                  // pulses after the 16th sample
    output reg [1:0] cls,                  // 2=affine 1=narrow 0=wide
    output reg bail                        // liar caught, redo full width
);
    reg [4:0] cnt;
    reg signed [W-1:0] prevx, dref, maxv;
    reg alldiff;
    wire signed [W-1:0] d = in_x - prevx;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            cnt<=0; prevx<=0; dref<=0; maxv<=0; alldiff<=1'b1;
            cls_valid<=0; cls<=0; bail<=0;
        end else begin
            cls_valid<=1'b0;
            if (new_array) begin
                cnt<=0; alldiff<=1'b1; maxv<=0; bail<=1'b0;
            end else if (in_valid && cnt<=5'd15) begin
                if (cnt!=0) begin
                    if (cnt==5'd1) dref<=d;
                    else if (d!=dref) alldiff<=1'b0;
                end
                prevx<=in_x;
                if (in_x>maxv) maxv<=in_x;
                if (cnt==5'd15) begin
                    cls_valid<=1'b1;
                    cls <= (alldiff && (d==dref)) ? 2'd2 :
                           (((in_x>maxv ? in_x : maxv) < 32'sd256) ? 2'd1 : 2'd0);
                end
                cnt<=cnt+1'b1;
            end
            if (ovf) begin bail<=1'b1; cls<=2'd0; end
        end
    end
endmodule
