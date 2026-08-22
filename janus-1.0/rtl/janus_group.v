// janus_group.v -- the composition. Seven proven mechanisms wired into
// one machine: the cell watches a stream; its own hold/demote signals
// govern the stride unit; the window guards the region it generates
// into; the census routes arriving arrays; the fork runs both futures
// of a late condition; the controller schedules the fetches that a
// demotion forces. Nothing here is new logic -- it is only wiring, and
// that is the point: the mechanisms were designed to compose.
`default_nettype none

module janus_group #(parameter W = 32, parameter AW = 16, parameter KW = 8)
(
    input  wire                clk,
    input  wire                rst_n,

    // the world
    input  wire                in_valid,
    input  wire signed [W-1:0] in_x,
    input  wire signed [W-1:0] thresh,      // the touch's condition consumer

    // the mutator (writes that may invalidate a generated region)
    input  wire                wr_valid,
    input  wire [AW-1:0]       wr_addr,
    input  wire                rd_valid,
    input  wire [AW-1:0]       rd_addr,
    input  wire                wr_clear,

    // census feed (arrays arriving for classification)
    input  wire                cen_new,
    input  wire                cen_valid,
    input  wire signed [W-1:0] cen_x,
    input  wire                cen_ovf,

    // fork (a late condition and its two futures)
    input  wire                fk_start,
    input  wire signed [W-1:0] fk_start_val,
    input  wire                fk_step,
    input  wire signed [W-1:0] fk_a0,
    input  wire signed [W-1:0] fk_a1,
    input  wire                fk_cond_valid,
    input  wire                fk_cond,
    input  wire [15:0]         fk_due,      // when the fork's consumer needs it
    input  wire [3:0]          fk_budget,   // how many lanes may speculate

    // the seam interface. Verification after a windowed repair is four
    // comparisons rather than a scan, and the lane cannot supply the
    // memory side itself: it has no anchor. The level above presents both
    // sides of each seam and the lane returns the verdict.
    input  wire signed [W-1:0] seam_old_lo, input wire signed [W-1:0] seam_mem_lo0,
    input  wire signed [W-1:0] seam_new_lo, input wire signed [W-1:0] seam_mem_lo1,
    input  wire signed [W-1:0] seam_new_hi, input wire signed [W-1:0] seam_mem_hi0,
    input  wire signed [W-1:0] seam_old_hi, input wire signed [W-1:0] seam_mem_hi1,

    // the machine's face
    output wire signed [W-1:0] acc,         // the touch's datapath consumer
    output wire [7:0]          crossings,
    output wire                locked,
    output wire                demote,
    output wire                hold,
    output wire signed [W-1:0] pred,
    output wire                pred_valid,
    output wire [KW-1:0]       k,          // commitment depth, self-governed
    output wire                rd_stale,   // read hits a mutated region
    output wire                win_bail,
    output wire                cls_valid,
    output wire [1:0]          cls,
    output wire                cen_bail,
    output wire                join_valid,
    output wire signed [W-1:0] join_val,
    output wire                mem_gr_valid,
    output wire [15:0]         mem_gr_fin, // closed-form completion time

    // the criticality unit and the deposit ring
    output wire signed [16:0]  slack,      // due - (arrival + resume + region)
    output wire                fork_now,   // negative slack: run it, pay a region
    output wire                park,       // non-negative: deposit it, waste nothing
    output wire                ring_full,
    output wire [3:0]          parked,     // how many are waiting
    output wire                wake_valid,
    output wire signed [W-1:0] wake_val,   // a woken fork's generator base

    output wire                seam_valid, // a verdict is ready
    output wire                seam_ok,    // both seams meet
    output wire [1:0]          seam_broken // which seam failed: lo, hi
);

    // ---- the input path: one touch, three consumers ---------------------
    // The port is read once. The accumulator, the threshold comparator and
    // the fitter all take it in the same cycle -- the fan is wiring, not
    // hardware (axiom 5). The cell lives inside this module.
    janus_touch #(.W(W)) TOUCH (
        .clk(clk), .rst_n(rst_n),
        .in_valid(in_valid), .in_x(in_x), .thresh(thresh),
        .acc(acc), .crossings(crossings),
        .locked(locked), .demote(demote),
        .pred(pred), .pred_valid(pred_valid)
    );

    // hold: a locked cycle that did NOT miss -- the success signal the
    // stride unit grows on. Pure gates from the cell's own outputs.
    assign hold = locked & in_valid & ~demote;

    // ---- the governor: k rides the cell's own signals -------------------
    // Every event is either a success (hold) or a betrayal (demote).
    janus_stride #(.KW(KW)) STRIDE (
        .clk(clk), .rst_n(rst_n),
        .ev_valid(hold | demote),
        .miss(demote),
        .cap(8'd16),
        .k(k)
    );

    // ---- coherence: the window guards the generated region --------------
    // A demotion clears it: the refit republishes the region, so stale
    // marks from the abandoned law no longer apply.
    janus_window #(.AW(AW)) WIN (
        .clk(clk), .rst_n(rst_n),
        .wr_valid(wr_valid), .wr_addr(wr_addr),
        .rd_valid(rd_valid), .rd_addr(rd_addr),
        .clear(wr_clear | demote),
        .wvalid_o(), .rd_stale(rd_stale), .bail(win_bail)
    );

    // ---- the router: arriving arrays get a computability class ----------
    janus_census #(.W(W)) CEN (
        .clk(clk), .rst_n(rst_n),
        .new_array(cen_new),
        .in_valid(cen_valid), .in_x(cen_x),
        .ovf(cen_ovf),
        .cls_valid(cls_valid), .cls(cls), .bail(cen_bail)
    );

    // ---- both futures, then the bit decides -----------------------------
    janus_fork #(.W(W)) FORK (
        .clk(clk), .rst_n(rst_n),
        .start_valid(fk_start), .start_val(fk_start_val),
        .step_valid(fk_step),
        .a0(fk_a0), .a1(fk_a1),
        .cond_valid(fk_cond_valid), .cond(fk_cond),
        .join_valid(join_valid), .join_val(join_val)
    );

    // ---- the memory controller ------------------------------------------
    // Only surprise fetches. A demotion is the one event that forces a
    // real memory request: the generated cone just died and the residue
    // must be re-read. So the request line IS the demote pulse -- the
    // clearest statement in the design that cost tracks surprise.
    janus_tmc MEM (
        .clk(clk), .rst_n(rst_n),
        .req_valid(demote),
        .req_bank(2'd0),
        .req_row(rd_addr[7:0]),
        .gr_valid(mem_gr_valid), .gr_fin(mem_gr_fin), .dbg_now()
    );

    // ---- criticality: a subtraction of two closed-form times -------------
    // The controller already computes when the data lands, in closed form and
    // at issue (E13). The consumer's deadline comes from the generated
    // schedule. So the question "can this fork wait?" is arithmetic on two
    // numbers the machine already holds, not a prediction that can be wrong.
    wire [15:0] resume_c = 16'd2;
    wire [15:0] region_c = 16'd6;
    wire [4:0]  nc_urgent_v;
    janus_slack #(.TW(16)) SLACK (
        .clk(clk), .rst_n(rst_n),
        .req_valid(fk_start),
        .arrive(mem_gr_fin),          // when the condition's data arrives
        .due(fk_due),                 // when its consumer needs the result
        .resume(resume_c), .region(region_c),
        .slack(slack), .fork_now(fork_now), .deposit(park),
        .pend_valid(4'b0), .pend_s0(17'sd0), .pend_s1(17'sd0),
        .pend_s2(17'sd0), .pend_s3(17'sd0),
        .urgent(nc_urgent_v[1:0]), .urgent_valid(nc_urgent_v[2])
    );

    // ---- the deposit ring ------------------------------------------------
    // A fork the budget cannot afford is parked rather than serialized, and
    // resumed when its condition resolves -- by which time there is nothing
    // left to speculate about, so the woken work runs one path. What gets
    // parked is the fork's own generator triple, so a park is three register
    // writes rather than a data copy.
    reg [3:0] in_flight;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)                        in_flight <= 4'd0;
        else if (fk_start && fork_now)     in_flight <= in_flight + 4'd1;
        else if (fk_cond_valid && |in_flight) in_flight <= in_flight - 4'd1;
    end

    wire signed [W-1:0] nc_wd1, nc_wd2;
    wire [15:0]         nc_wdue;
    wire [4:0]          parked_o;      // declared before use: an implicit
                                       // net here would be one bit wide
    janus_ring #(.W(W), .TW(16), .D(16), .AW(4)) RING (
        .clk(clk), .rst_n(rst_n),
        .budget({1'b0, fk_budget}), .in_flight({1'b0, in_flight}),
        .req_valid(fk_start), .gen_v(fk_start_val),
        .gen_d1(fk_a0), .gen_d2(fk_a1), .due(fk_due),
        .take_fork(), .take_park(), .ring_full(ring_full),
        .resolve(fk_cond_valid),
        .wake_valid(wake_valid), .wake_v(wake_val),
        .wake_d1(nc_wd1), .wake_d2(nc_wd2), .wake_due(nc_wdue),
        .occupancy(parked_o)
    );
    assign parked = parked_o[3:0];

    // ---- verification by the boundaries ---------------------------------
    // A repair finishes when the window clears -- an explicit clear, or a
    // demotion that republishes the region. At that moment the interior has
    // been refitted and the exterior was never touched, so the only unchecked
    // places are the two seams. Four comparisons, and the four does not grow
    // with how wide the repair was.
    wire [15:0] nc_seam_cost;
    janus_seam #(.W(W), .AW(16)) SEAM (
        .clk(clk), .rst_n(rst_n),
        .check(wr_clear | demote),
        .win_lo(16'd0), .win_hi(16'd0),        // the window's own registers
                                               // live in WIN; the seam unit
                                               // needs only the values
        .old_at_lo_m1(seam_old_lo), .mem_at_lo_m1(seam_mem_lo0),
        .new_at_lo(seam_new_lo),    .mem_at_lo(seam_mem_lo1),
        .new_at_hi(seam_new_hi),    .mem_at_hi(seam_mem_hi0),
        .old_at_hi_p1(seam_old_hi), .mem_at_hi_p1(seam_mem_hi1),
        .verdict_valid(seam_valid), .region_ok(seam_ok),
        .broken(seam_broken), .cost(nc_seam_cost)
    );

endmodule

`default_nettype wire
