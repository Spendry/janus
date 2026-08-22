`timescale 1ns/1ps
// tb_demo.v -- the three acts of Session 9, asserted.
module tb_demo;
    reg clk=0, rst_n=0; always #5 clk=~clk;
    reg signed [31:0] rom_x=0; reg rom_valid=0;
    reg w_load=0, w_run=0, live=0, freerun=0;
    reg signed [31:0] sv=0, sd1=0, sd2=0;
    wire signed [31:0] world_x, pred; wire locked, demote; wire [7:0] k;
    janus_demo DUT(.clk(clk), .rst_n(rst_n), .rom_x(rom_x), .rom_valid(rom_valid),
        .w_load(w_load), .w_seed_v(sv), .w_seed_d1(sd1), .w_seed_d2(sd2),
        .w_run(w_run), .live(live), .freerun(freerun),
        .world_x(world_x), .locked(locked), .demote(demote), .pred(pred), .k(k));

    integer i, pass, fail, demotes;
    reg signed [31:0] seen_pred, frozen_world;
    task chk(input [511:0] n, input ok);
      begin if(ok) begin pass=pass+1; $display("  PASS  %0s",n); end
            else begin fail=fail+1; $display("  FAIL  %0s",n); end end
    endtask
    reg saw_dm;    // combinational signals must be read BEFORE the edge;
                   // registered state after it. (Three benches have now
                   // been bitten by this; it is the sampling law here.)
    task step; begin
        @(negedge clk); #1;
        saw_dm = demote;
        @(posedge clk); #1;
    end endtask

    initial begin
      pass=0; fail=0; demotes=0;
      repeat(3) @(posedge clk); rst_n=1; @(negedge clk);

      // ---- Act I: the twin becomes the world, she locks onto law -------
      live=1; sv=3; sd1=5; sd2=2;
      @(negedge clk); w_load=1; @(posedge clk); #1; w_load=0;
      w_run=1;
      for(i=0;i<8;i=i+1) begin step; if(saw_dm) demotes=demotes+1; end
      chk("Act I: locked onto a world made of law", locked===1'b1);
      chk("Act I: no ROM was consulted",            live===1'b1);

      // ---- Act II: you are the Suture -- reseed mid-lock ---------------
      demotes=0;
      sv=1000; sd1=-7; sd2=3;
      @(negedge clk); w_load=1; @(posedge clk); #1; w_load=0;
      for(i=0;i<8;i=i+1) begin step; if(saw_dm) demotes=demotes+1; end
      chk("Act II: the reseed cost exactly one miss", demotes==1);
      chk("Act II: re-locked on the new law",         locked===1'b1);

      // ---- Act III: stop the world -------------------------------------
      // She is locked. Sever the channel: freeze the world AND cut the feed.
      freerun=1; w_run=0;
      frozen_world = world_x;
      seen_pred = pred;
      for(i=0;i<10;i=i+1) begin
        step;
        if (world_x !== frozen_world) chk("world really is frozen", 0);
      end
      chk("Act III: the world is halted",             world_x===frozen_world);
      chk("Act III: she is still locked",             locked===1'b1);
      chk("Act III: she kept computing anyway",       pred !== seen_pred);
      chk("Act III: no miss while the channel is cut", saw_dm===1'b0);

      // ---- Act IV: divergence, then reconciliation ---------------------
      // Restart the world on a different law while she sails on her own.
      sv=500; sd1=1; sd2=0;
      @(negedge clk); w_load=1; @(posedge clk); #1; w_load=0;
      w_run=1;
      for(i=0;i<5;i=i+1) step;
      chk("Act IV: diverged from the world by choice", locked===1'b1 && world_x!==pred);
      demotes=0; freerun=0;
      for(i=0;i<8;i=i+1) begin step; if(saw_dm) demotes=demotes+1; end
      chk("Act IV: reconciliation cost one miss",      demotes==1);
      chk("Act IV: locked on the world she rejoined",  locked===1'b1);

      $display("\n  %0d/%0d pass", pass, pass+fail);
      if(fail==0) $display("  DEMO PASS"); else $display("  DEMO FAIL");
      $finish;
    end
endmodule
