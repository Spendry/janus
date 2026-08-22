"""Janus v0.2 -- the Pendry Sort axioms as hardware mechanisms.
E4: one-touch port (axiom 5)
E5: windowed demotion, fit-coherence via the Sieve window detector
E6: the stack as a promoted structure (unbounded recursion)
Plus the v0.1 battery, which must stay green."""
import random
R=[]
def t(n,g,w,note=""): R.append((n,g==w,g,w,note))

# ---- the bidirectional cell from v0.1, unchanged -------------------------
class Cell:
    def __init__(s):
        s.mode='observe'; s.hist=[]; s.v=s.d1=s.d2=0; s.stable=0
    def feed(s,x):
        if s.mode=='generate':
            pred=s.v+s.d1
            if x!=pred: s.mode='observe'; s.hist=[x]; s.stable=0; return None
            s.v+=s.d1; s.d1+=s.d2; return s.v+s.d1
        s.hist.append(x)
        if len(s.hist)>=3:
            d1b=s.hist[-1]-s.hist[-2]; d2=d1b-(s.hist[-2]-s.hist[-3])
            if len(s.hist)>=4:
                prev=(s.hist[-2]-s.hist[-3])-(s.hist[-3]-s.hist[-4])
                s.stable=s.stable+1 if d2==prev else 0
            if s.stable>=1:
                s.v=s.hist[-1]; s.d1=d1b+d2; s.d2=d2; s.mode='generate'
                return s.v+s.d1
        return None

print("="*88)
print("E4. ONE TOUCH, MAXIMUM EXTRACTION (axiom 5 as a port)")
print("="*88)
# One stream, three consumers: accumulator, condition unit, fitter.
# The port output FANS; nothing is read twice.
stream=[100+7*i for i in range(64)]
touches=0; acc=0; crossings=0; c=Cell(); lock_at=None
THRESH=250
prev_below=True
for i,x in enumerate(stream):
    touches+=1                    # ONE load
    acc+=x                        # consumer 1: datapath
    below = x<THRESH              # consumer 2: condition unit
    if prev_below and not below: crossings+=1
    prev_below=below
    c.feed(x)                     # consumer 3: fitter
    if lock_at is None and c.mode=='generate': lock_at=i
t("one touch serves 3 consumers",touches,len(stream),"vs 3 passes = 192 loads")
t("accumulate correct",acc,sum(stream))
t("threshold crossing found",crossings,1)
t("fitter locked from same loads",lock_at,3)
print(f"  {touches} loads produced: sum={acc}, {crossings} threshold crossing, fit locked at t={lock_at}")
print(f"  a three-pass machine loads 192 times for the same three answers.")
print(f"  Data movement is the dominant energy bucket, so the fan-out port is")
print(f"  an energy mechanism, not a convenience. Zero new hardware: the port")
print(f"  output already reaches the datapath, condition unit and cell.")

print()
print("="*88)
print("E5. WINDOWED DEMOTION: the Sieve window detector as fit-coherence")
print("="*88)
# A promoted region. Writes land. Track ONLY min and max written address:
# two registers of coherence state. On the next walk, addresses outside
# [wlo,whi] stay generated; inside are chased and refit.
N=256; HOP=8
def walk_cost(dirty_lo,dirty_hi,bail_frac=0.5):
    span=dirty_hi-dirty_lo+1 if dirty_hi>=dirty_lo else 0
    if span> bail_frac*N:               # Pendry bailout: window too big, demote all
        return N*HOP, "bailed to full demotion"
    return (N-span)*1 + span*HOP, f"generated {N-span}, chased {span}"

# clustered mutation: a batch write hit [100,140)
c1,how1=walk_cost(100,139)
full=N*HOP
t("clustered writes: window demotes",c1< full//3,True,how1)
# scattered mutation: 10 writes all over the region (disorder did NOT cluster)
random.seed(4); ws=sorted(random.sample(range(N),10))
c2,how2=walk_cost(ws[0],ws[-1])
t("scattered writes: bails honestly",c2,full,how2)
print(f"  clustered batch write [100,140): full demotion {full}c, windowed {c1}c ({full/c1:.1f}x) -- {how1}")
print(f"  10 scattered writes: window [{ws[0]},{ws[-1]}] covers the region -> {how2}")
print(f"  coherence state: TWO registers (min and max written address).")
print(f"  The failure mode is the sorting paper's own: when disorder does not")
print(f"  cluster, the window is the whole array -- so the bailout variant is")
print(f"  built in, and windowed demotion never costs more than full demotion.")

print()
print("="*88)
print("E6. THE STACK IS A PROMOTED STRUCTURE (unbounded recursion)")
print("="*88)
# Self-recursion: one call site, constant frame. The spill-address stream is
# arithmetic by construction: sp += frame. The most predictable address
# stream in any program. Depth is unbounded because generation does not care
# about depth (TGM F1: generator cost is flat in period).
FRAME=40; DEPTH=10_000; RING=64
c=Cell(); chase_cost=0; gen_cost=0; lock=None
sp=0
for d in range(DEPTH):
    sp+=FRAME
    if c.mode=='generate': gen_cost+=1
    else: chase_cost+=HOP
    c.feed(sp)
    if lock is None and c.mode=='generate': lock=d
spill_bursts = DEPTH//(RING//2)          # ring half-drains to outer store
burst_cost   = spill_bursts*4            # burst write at generated addresses
total = chase_cost+gen_cost+burst_cost
naive = DEPTH*HOP
t("spill stream promotes immediately",lock,3)
t("10,000-deep recursion, cheap",total< naive//5,True,f"{naive}c naive vs {total}c")
print(f"  depth {DEPTH:,}, ring of {RING}: promoted at depth {lock}")
print(f"  naive chased stack {naive:,}c | promoted {total:,}c ({naive/total:.1f}x)")
print(f"  push amortized: {total/DEPTH:.2f} cycles, depth-independent")
print(f"  The TGM scored recursion NO because depth was physical lanes. The")
print(f"  scatter insight flips it: a frame's address is computed from depth,")
print(f"  so the stack never needed addressed memory at all. Depth is latency,")
print(f"  not impossibility, and the capability entry flips to YES.")
print(f"  Honest limit: mutual recursion alternates frame sizes, which needs")
print(f"  the TGM's phase machinery (per-site contexts). Self-recursion, the")
print(f"  dominant case, promotes in {lock}+1 samples.")

print()
print("="*88)
print("V0.1 BATTERY STILL GREEN")
print("="*88)
import subprocess, os, sys
# Resolve against this file rather than the caller's working directory, and use
# the interpreter that is already running rather than assuming python3 is on PATH.
_here=os.path.dirname(os.path.abspath(__file__))
out=subprocess.run([sys.executable,os.path.join(_here,'janus01.py')],capture_output=True,text=True).stdout
line=[l for l in out.splitlines() if 'pass' in l][-1]
t("v0.1 battery",line.strip(),"8/8 pass")
print(f"  {line.strip()}")

print()
print("="*88); print("RESULTS"); print("="*88)
bad=0
for n,ok,g,w,note in R:
    if not ok: bad+=1
    d="" if ok else f"  got {g} want {w}"
    print(f"  {n:<36s} {'PASS' if ok else 'FAIL'}  {note}{d}")
print(f"\n  {len(R)-bad}/{len(R)} pass")
