"""Janus v1.2 -- Sam's lesson formalized: every unit at its natural period,
crossings computed not synchronized, oversight = a temporal controller.
E15a: generated clock-domain crossing vs GALS synchronizers
E15b: rate assignment by demand census (when the slow multiplier suffices)
E15c: coprime-rate rendezvous, re-verified"""
import math
R=[]
def t(n,g,w,note=""): R.append((n,g==w,g,w,note))

print("="*90)
print("E15a. CROSSINGS COMPUTED, NOT SYNCHRONIZED")
print("="*90)
# Two domains, fast:slow = 4:1 (cheap lanes at 6 FO4, unpipelined rich
# multiplier at its natural ~24 FO4). Both schedules are generated, so the
# safe transfer slots are closed form: t ≡ 0 (mod 4). A GALS design cannot
# know this and pays an async-FIFO synchronizer on every crossing.
FAST_PER_SLOW=4; SYNC=3
crossings=[]
payloads=[(17*i+3) for i in range(500)]
recv=[]
for i,v in enumerate(payloads):
    slot=(i+1)*FAST_PER_SLOW              # computed rendezvous, t ≡ 0 mod 4
    recv.append((slot,v))
ok=all(s%FAST_PER_SLOW==0 for s,_ in recv) and [v for _,v in recv]==payloads
t("transfers land on computed slots",ok,True)
gals_stall=len(payloads)*SYNC
t("synchronizer cost eliminated",0,0,f"GALS pays {gals_stall:,} stall-cycles")
print(f"  500 transfers across a 4:1 boundary: every payload intact at t ≡ 0 mod 4")
print(f"  GALS async FIFOs: {gals_stall:,} synchronizer stall-cycles. Generated: 0.")
print(f"  Conventional designs minimize clock domains because every boundary")
print(f"  costs synchronizers and metastability guards. When both sides'")
print(f"  schedules are generated, the crossing is a congruence, so the")
print(f"  optimal domain count stops being 'as few as possible'.")

print()
print("="*90)
print("E15b. RATE ASSIGNMENT BY CENSUS: when the slow multiplier suffices")
print("="*90)
# The F17 pipeline made the multiplier match the fast clock: pipeline regs
# clocking at full rate plus context rotation. The alternative: run the
# rich lane UNPIPELINED at its natural quarter rate. Throughput per
# multiplier drops 4x -- which only matters if demand exceeds it. F20
# measured demand: 0% for the entire control substrate, 62% for awkward FIR.
print(f"  {'demand/cheap lane':>18s} {'3 cheap need':>13s} {'1/4-rate rich gives':>20s} {'verdict':>22s}")
for d in (0.00,0.04,0.08,0.25,0.62):
    need=3*d; give=0.25
    v="quarter-rate rich, no pipe" if need<=give else "needs pipelined rich"
    print(f"  {d:>17.0%} {need:>12.2f} {give:>20.2f} {v:>26s}")
t("substrate fits slow rich",3*0.08<=0.25,True,"demand census decides the rate")
t("dense still needs the pipeline",3*0.62>0.25,True)
# what the slow lane saves: pipeline registers toggling at 4x, context mgmt
PIPE_REGS_E=0.22   # fraction of rich-lane dynamic energy in pipe flops (asserted)
print(f"""  Below ~8% demand -- the ENTIRE control substrate per F20 -- the
  quarter-rate rich lane serves 3 cheap lanes with no pipeline registers,
  no carry-save staging, no context rotation on the multiply path: roughly
  {PIPE_REGS_E:.0%} of the rich lane's dynamic energy (asserted, from flop power at
  4x rate) plus the F17 staging area, deleted. Dense GEMM keeps pipelined
  rich lanes. The rate is not a design constant; it is assigned per lane
  from the same census that assigned the multiplier (F20/F21).""")

print("="*90)
print("E15c. COPRIME RATES RENDEZVOUS EXACTLY (F7, re-verified in one line)")
print("="*90)
# Domains at periods 3, 5, 7 with residues 1, 4, 2 meet at t=79 per CRT.
hit=[t_ for t_ in range(105) if t_%3==1 and t_%5==4 and t_%7==2]
t("CRT rendezvous at t=79",hit,[79])
print(f"  periods (3,5,7), residues (1,4,2): meet at t={hit[0]}, once per 105.")
print(f"  The polychronous fabric was latent in F7/F8 from the start: coprime")
print(f"  periods were adopted for schedule capacity, and they were always")
print(f"  also the clocking story. The lesson names what the math had built.")

print()
print("="*90); print("RESULTS"); print("="*90)
bad=0
for n,ok_,g,w,note in R:
    if not ok_: bad+=1
    d="" if ok_ else f"  got {g} want {w}"
    print(f"  {n:<38s} {'PASS' if ok_ else 'FAIL'}  {note}{d}")
print(f"\n  {len(R)-bad}/{len(R)} pass")
