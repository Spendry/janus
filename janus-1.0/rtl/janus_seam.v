// janus_seam.v -- verification by the boundaries, not by the interior.
//
// A generated region is described by a law. A write mutates a window inside
// it, the window is refitted to a new law, and the machine needs to know
// whether the region as a whole is still correctly described. That looks
// like a scan and is not: outside the window the old law still holds, inside
// it the new law was fitted to the data, and the only places nobody has
// checked are the two seams where they meet.
//
// Four comparisons, independent of how wide the window was. Pendry Sort's
// Phase 0 does the same thing to a repaired window in a sorted array, and
// for the same reason.
//
// The condition, which is not optional: this is sound only where the
// interior verifies itself. In Janus it does -- the cell locks on four
// agreeing samples and the miss detector checks every sample afterwards, so
// the interior is under continuous verification and the seams are the only
// unchecked part. Where that guarantee is absent, a corrupted interior
// address passes this check, by design.
`default_nettype none

module janus_seam #(
    parameter W  = 32,
    parameter AW = 16
)(
    input  wire                clk,
    input  wire                rst_n,

    input  wire                check,        // a repair has completed
    input  wire [AW-1:0]       win_lo,       // the repaired window
    input  wire [AW-1:0]       win_hi,

    // what the two laws say at the four addresses that matter, and what
    // memory actually holds there. The caller presents them; the generators
    // produce them in closed form, so no fetch is needed for the law side.
    input  wire signed [W-1:0] old_at_lo_m1, // old law at win_lo - 1
    input  wire signed [W-1:0] mem_at_lo_m1,
    input  wire signed [W-1:0] new_at_lo,    // new law at win_lo
    input  wire signed [W-1:0] mem_at_lo,
    input  wire signed [W-1:0] new_at_hi,    // new law at win_hi
    input  wire signed [W-1:0] mem_at_hi,
    input  wire signed [W-1:0] old_at_hi_p1, // old law at win_hi + 1
    input  wire signed [W-1:0] mem_at_hi_p1,

    output reg                 verdict_valid,
    output reg                 region_ok,    // both seams meet
    output reg  [1:0]          broken,       // which seam failed: lo, hi
    output reg  [AW-1:0]       cost          // comparisons spent
);
    wire lo_outer = (old_at_lo_m1 == mem_at_lo_m1);
    wire lo_inner = (new_at_lo    == mem_at_lo);
    wire hi_inner = (new_at_hi    == mem_at_hi);
    wire hi_outer = (old_at_hi_p1 == mem_at_hi_p1);

    wire lo_seam = lo_outer && lo_inner;
    wire hi_seam = hi_inner && hi_outer;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            verdict_valid <= 1'b0; region_ok <= 1'b0;
            broken <= 2'b00; cost <= {AW{1'b0}};
        end else begin
            verdict_valid <= check;
            if (check) begin
                region_ok <= lo_seam && hi_seam;
                broken    <= {~hi_seam, ~lo_seam};
                cost      <= {{(AW-3){1'b0}}, 3'd4};   // always four
            end
        end
    end
endmodule

`default_nettype wire
