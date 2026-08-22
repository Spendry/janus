// janus_ring.v -- the deposit ring: capacity management for the fork budget.
//
// A fork the machine cannot afford has two bad options and one good one. It
// can wait for a free fork pair, which serializes; it can fork anyway and
// blow the budget; or it can be PARKED -- its generator state written to the
// ring, its lane released -- and resumed once the condition is known. The
// resumed work then runs ONE path instead of two, because by resolution
// there is nothing left to speculate about.
//
// That is the whole trade. Forking buys latency and pays a wasted region.
// Depositing buys throughput and wastes nothing: the parked work was never
// speculative, it was merely deferred.
//
// What gets parked is a generator -- base, stride, curvature -- so a park is
// three register writes rather than a data copy. The ring holds those
// triples and the deadline each one is working toward.
`default_nettype none

module janus_ring #(
    parameter W    = 32,
    parameter TW   = 16,
    parameter D    = 8,             // ring depth
    parameter AW   = 3              // log2(D)
)(
    input  wire                clk,
    input  wire                rst_n,

    // the fork budget: how many lanes may speculate at once
    input  wire [AW:0]         budget,
    input  wire [AW:0]         in_flight,     // lanes currently forked

    // a fork arrives
    input  wire                req_valid,
    input  wire signed [W-1:0] gen_v,         // its generator: base,
    input  wire signed [W-1:0] gen_d1,        //   stride,
    input  wire signed [W-1:0] gen_d2,        //   curvature
    input  wire [TW-1:0]       due,

    output wire                take_fork,     // room in the budget: fork it
    output wire                take_park,     // no room: deposit it
    output wire                ring_full,     // no room anywhere: must stall

    // a condition resolves; the oldest matching parked fork wakes
    input  wire                resolve,
    output reg                 wake_valid,
    output reg  signed [W-1:0] wake_v,
    output reg  signed [W-1:0] wake_d1,
    output reg  signed [W-1:0] wake_d2,
    output reg  [TW-1:0]       wake_due,

    output wire [AW:0]         occupancy
);
    reg signed [W-1:0] r_v   [0:D-1];
    reg signed [W-1:0] r_d1  [0:D-1];
    reg signed [W-1:0] r_d2  [0:D-1];
    reg        [TW-1:0] r_due[0:D-1];
    reg [AW:0] head, tail;                    // one bit wider: full vs empty

    wire [AW:0] used = head - tail;
    assign occupancy = used;
    assign ring_full = (used == D[AW:0]);

    wire room_to_fork = (in_flight < budget);
    assign take_fork  = req_valid &&  room_to_fork;
    assign take_park  = req_valid && !room_to_fork && !ring_full;

    wire pop = resolve && (used != 0);

    integer i;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            head <= 0; tail <= 0; wake_valid <= 1'b0;
            wake_v <= 0; wake_d1 <= 0; wake_d2 <= 0; wake_due <= 0;
        end else begin
            if (take_park) begin
                r_v  [head[AW-1:0]] <= gen_v;
                r_d1 [head[AW-1:0]] <= gen_d1;
                r_d2 [head[AW-1:0]] <= gen_d2;
                r_due[head[AW-1:0]] <= due;
                head <= head + 1'b1;
            end
            wake_valid <= pop;
            if (pop) begin
                wake_v   <= r_v  [tail[AW-1:0]];
                wake_d1  <= r_d1 [tail[AW-1:0]];
                wake_d2  <= r_d2 [tail[AW-1:0]];
                wake_due <= r_due[tail[AW-1:0]];
                tail <= tail + 1'b1;
            end
        end
    end
endmodule

`default_nettype wire
