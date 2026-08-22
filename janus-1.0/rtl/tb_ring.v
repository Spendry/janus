`timescale 1ns/1ps
// tb_ring.v -- E9's scenario in hardware: twelve unresolved conditions, a
// fork budget of two. The model said deposit beats serialize on makespan
// (80 -> 44) and wastes 12 lane-cycles where all-forking wastes 72. The
// ring must place the same twelve the same way and give back what it held.
module tb_ring;
    localparam W=32, TW=16, D=16, AW=4;
    localparam L=12, RG=6, PARK=2, RESUME=2;
    reg clk=0, rst_n=0; always #5 clk=~clk;
    reg [AW:0] budget=2, in_flight=0;
    reg req_valid=0, resolve=0;
    reg signed [W-1:0] gv=0, gd1=0, gd2=0;
    reg [TW-1:0] due=0;
    wire take_fork, take_park, ring_full, wake_valid;
    wire signed [W-1:0] wake_v, wake_d1, wake_d2;
    wire [TW-1:0] wake_due;
    wire [AW:0] occ;

    janus_ring #(.W(W),.TW(TW),.D(D),.AW(AW)) DUT (
        .clk(clk), .rst_n(rst_n), .budget(budget), .in_flight(in_flight),
        .req_valid(req_valid), .gen_v(gv), .gen_d1(gd1), .gen_d2(gd2), .due(due),
        .take_fork(take_fork), .take_park(take_park), .ring_full(ring_full),
        .resolve(resolve), .wake_valid(wake_valid),
        .wake_v(wake_v), .wake_d1(wake_d1), .wake_d2(wake_d2), .wake_due(wake_due),
        .occupancy(occ));

    integer i, errs, forked, parked, woken;
    integer fin, makespan, total, arr;
    integer seen_v [0:11];

    initial begin
        errs=0; forked=0; parked=0; woken=0; makespan=0; total=0;
        repeat(2) @(posedge clk); rst_n=1;

        // ---- twelve conditions arrive, budget two --------------------
        for (i=0;i<12;i=i+1) begin
            @(negedge clk);
            req_valid=1; gv=100+i; gd1=i; gd2=2; due=200+i;
            in_flight = (i<2) ? i[AW:0] : budget;    // first two fill the budget
            #1;
            arr = i*2;
            if (take_fork) begin
                forked=forked+1;
                fin = arr + ((L>RG)?L:RG) + 1;        // forked: two paths
            end else if (take_park) begin
                parked=parked+1;
                fin = arr + PARK + L + RESUME + RG;   // parked: one path
            end else begin
                errs=errs+1; fin=0;
                $display("  FAIL i=%0d neither forked nor parked", i);
            end
            if (fin > makespan) makespan = fin;
            total = total + fin;
            @(posedge clk);
        end
        req_valid=0; #1;

        if (forked!==2)  begin errs=errs+1; $display("  FAIL forked=%0d want 2",forked); end
        if (parked!==10) begin errs=errs+1; $display("  FAIL parked=%0d want 10",parked); end
        if (occ!==10)    begin errs=errs+1; $display("  FAIL occupancy=%0d want 10",occ); end
        if (makespan!==44) begin errs=errs+1; $display("  FAIL makespan=%0d want 44 (E9)",makespan); end

        // ---- conditions resolve; parked work wakes, oldest first ------
        for (i=0;i<10;i=i+1) begin
            @(negedge clk); resolve=1; @(posedge clk); #1;
            if (!wake_valid) begin errs=errs+1; $display("  FAIL no wake at %0d",i); end
            else begin
                if (wake_v !== 100+2+i) begin
                    errs=errs+1;
                    $display("  FAIL wake %0d gave v=%0d want %0d", i, wake_v, 100+2+i);
                end
                if (wake_d2 !== 2) errs=errs+1;       // the generator came back whole
                woken=woken+1;
            end
        end
        @(negedge clk); resolve=0; @(posedge clk); #1;
        if (occ!==0) begin errs=errs+1; $display("  FAIL ring not drained: %0d",occ); end

        // ---- a ring that is genuinely too small must say so -----------
        // E9's model assumed unlimited parking. Hardware does not have it,
        // and the honest behaviour is to refuse rather than to drop work.
        begin : smallring
            integer j, stalls;
            stalls=0;
            for (j=0;j<20;j=j+1) begin
                @(negedge clk);
                req_valid=1; gv=500+j; in_flight=budget; #1;
                if (!take_fork && !take_park) stalls=stalls+1;
                @(posedge clk);
            end
            req_valid=0; #1;
            if (stalls!==4) begin
                errs=errs+1;
                $display("  FAIL stalls=%0d want 4 (16 parked, 4 refused)", stalls);
            end else
                $display("  finite ring: 16 parked, %0d refused rather than dropped", stalls);
        end

        $display("");
        $display("  12 conditions, fork budget 2, ring depth 16:");
        $display("    forked %0d, parked %0d, woken %0d, ring drained to %0d", forked,parked,woken,occ);
        $display("    makespan %0d, mean completion %0.1f", makespan, total/12.0);
        $display("    wasted lane-cycles: this ring %0d, all-forking %0d", forked*RG, 12*RG);
        if (errs==0)
            $display("PASS  makespan 44 as E9, every condition placed, woken oldest-first with generators intact, %0d wasted lane-cycles where all-forking wastes %0d, and a full ring refuses rather than drops. 6 tests, 0 errors.", forked*RG, 12*RG);
        else
            $display("FAIL  %0d errors", errs);
        $finish;
    end
endmodule
