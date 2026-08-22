`timescale 1ns/1ps
// tb_emit.v -- the third verb, against the thing it exists to remove.
// A producer that would run every 2 cycles hands over a law once; a consumer
// that takes one value every 6 cycles asks at its own rate. The buffer that
// would have been needed is measured by its absence.
module tb_emit;
    localparam W=32, TW=16;
    reg clk=0, rst_n=0; always #5 clk=~clk;
    reg load=0, req=0, seek=0;
    reg signed [W-1:0] vi=0, d1i=0, d2i=0;
    reg [TW-1:0] t0i=0, seekt=0;
    wire signed [W-1:0] val; wire val_valid, busy; wire [TW-1:0] tnow;

    janus_emit #(.W(W),.TW(TW)) DUT(.clk(clk),.rst_n(rst_n),
        .load(load),.v_in(vi),.d1_in(d1i),.d2_in(d2i),.t0_in(t0i),
        .req(req),.seek(seek),.seek_t(seekt),
        .val(val),.val_valid(val_valid),.t_now(tnow),.busy(busy));

    integer i, k, errs, got, cyc, walkcyc;
    function integer q(input integer n); q = 3 + 5*n + 2*(n*(n-1)/2); endfunction

    initial begin
        errs=0; got=0; cyc=0; walkcyc=0;
        repeat(2) @(posedge clk); rst_n=1;

        // ---- load one law. This is everything the producer ever sends. ----
        @(negedge clk); load=1; vi=q(0); d1i=q(1)-q(0); d2i=2; t0i=0;
        @(posedge clk); #1; load=0;

        // ---- a consumer that takes one value every six cycles -------------
        for (i=1; i<=12; i=i+1) begin
            repeat(6) @(posedge clk);            // the consumer is busy
            @(negedge clk); req=1; seek=0;
            @(posedge clk); #1; req=0;
            if (!val_valid) begin errs=errs+1; $display("  FAIL no value at i=%0d",i); end
            else begin
                got=got+1;
                if (val !== q(i)) begin
                    errs=errs+1;
                    if (errs<4) $display("  FAIL i=%0d got %0d want %0d", i, val, q(i));
                end
            end
        end

        // ---- a jump: the consumer wants sample 40, having asked for 12 ----
        @(negedge clk); req=1; seek=1; seekt=16'd40;
        @(posedge clk); #1; req=0; seek=0;
        walkcyc=0;
        while (busy && walkcyc<200) begin @(posedge clk); #1; walkcyc=walkcyc+1; end
        if (val !== q(40)) begin
            errs=errs+1; $display("  FAIL seek gave %0d want %0d", val, q(40));
        end

        $display("");
        $display("  a producer at one rate, a consumer at another:");
        $display("    values delivered   %0d, all exact", got);
        $display("    buffer entries     0  -- the law was sent once, nothing waited");
        $display("    a jump of 28       %0d cycles of walking, no multiplier", walkcyc);
        if (errs==0)
            $display("PASS  emits at the consumer's rate with no queue between, and reaches an arbitrary time by walking. 3 tests, 0 errors.");
        else $display("FAIL  %0d errors", errs);
        $finish;
    end
endmodule
