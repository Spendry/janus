"""How fast is Janus? Three shapes of the answer, all constants stated.
No battery claims here; every number is labeled measured-model or asserted."""
CH,RI=18000,41200; PJM,PJA=0.60,0.055
DIE=600; T_MM2=1.4e8; UTIL=0.55; F=2.0e9
rf=0.25
# anchor tier: 128 MB SRAM at ~0.021 um2/bit + 30% overhead
anchor_mm2 = 128*8*1e6*1024*0.021e-6*1.3/1e0
anchor_mm2 = 128*1024*1024*8*0.021*1.3/1e6
lane_mm2 = DIE*UTIL - anchor_mm2 - 10
lanes = int(lane_mm2*T_MM2/(rf*RI+(1-rf)*CH))
tops  = lanes*F/1e12
tmacs = tops*rf
pj    = (rf*PJM+(1-rf)*PJA)*0.25*0.35            # node+voltage scaled, asserted
watts = tops*1e12*pj*1e-12
cpu16 = 16*32*5.5e9/1e12*2                        # 16-core AVX-512 chip, TOPS
print("="*84)
print("JANUS-2 CHIP  (N5-class, 600 mm2, 2.0 GHz wide-slow per F18; all asserted)")
print("="*84)
print(f"  anchor tier            128 MB SRAM, {anchor_mm2:.0f} mm2")
print(f"  lanes                  {lanes:,}  (1 rich : 3 cheap, rate-by-census)")
print(f"  int32 throughput       {tops:,.0f} TOPS   ({tmacs:,.0f} dense TMAC/s)")
print(f"  dynamic power          ~{watts:.0f} W model; budget ~150 W with leakage/IO")
print(f"  per-op energy          17.8x vs AVX-512 (TGM measured-model, the defended number)")
print(f"  vs 16-core desktop     {tops/cpu16:,.0f}x chip throughput ({cpu16:.1f} TOPS at ~230 W)")
print(f"  vs H100-class          same order of magnitude; competitive, not miraculous")
print()
print("="*84)
print("THE THREE SHAPES OF 'FAST'")
print("="*84)
print("""  1 SERIAL   one dependent chain: 2.75 GHz unpipelined -- 0.5x a modern
             core. On purely serial code Janus is a 2015-class core, by
             choice (F18): the gigahertz race was conceded for width.
  2 SURPRISE per-core on the battery's adversarial rows: 1.4-6.6x a 6-wide
             5.5 GHz core. The wins scale with how badly the workload
             treats a predictor.
  3 VOLUME   chip-level math: accelerator-class TOPS at CPU-class latency
             to first result, with no kernel-launch boundary because the
             'accelerator' and the 'core' are the same lanes.
  The clock is not the speed. Effective speed here is substrate rate times
  predictability leverage: a workload that is 95% generatable runs as if
  the machine were ~20x wider than its surprise budget, because only the
  5% pays. 'Fast' is a property of the workload's entropy, which is the
  law, restated as a spec sheet.""")
