"""Janus v0.1 -- working name, two faces, looks both ways at once.
Three mechanisms, three experiments, pass/fail."""
R=[]
def t(n,g,w,note=""): R.append((n,g==w,g,w,note))

print("="*88)
print("E1. THE BIDIRECTIONAL CELL: generation and inference are one datapath")
print("="*88)
# Forward:  v += d1; d1 += d2            (TGM generator, unchanged)
# Backward: d1 = x(t)-x(t-1); d2 = d1(t)-d1(t-1)   (same adders, sign flipped)
class Cell:
    def __init__(s):
        s.mode='observe'; s.hist=[]; s.v=s.d1=s.d2=0; s.stable=0
    def feed(s,x):
        """Observe one sample WHILE it is being served. Returns prediction
        for the next sample once locked, else None."""
        if s.mode=='generate':
            pred = s.v + s.d1
            if x != pred:                       # world changed: demote, refit
                s.mode='observe'; s.hist=[x]; s.stable=0; return None
            s.v += s.d1; s.d1 += s.d2
            return s.v + s.d1
        s.hist.append(x)
        if len(s.hist)>=3:
            d1a=s.hist[-2]-s.hist[-3]; d1b=s.hist[-1]-s.hist[-2]
            d2=d1b-d1a
            if len(s.hist)>=4:
                d1c=s.hist[-2]-s.hist[-3]
                prev_d2=d1c-(s.hist[-3]-s.hist[-4])
                s.stable = s.stable+1 if d2==prev_d2 else 0
            if s.stable>=1:                     # d2 constant twice: lock
                s.v=s.hist[-1]; s.d1=d1b+d2; s.d2=d2
                s.mode='generate'
                return s.v + s.d1
        return None

# quadratic stream, then a DIFFERENT quadratic at t=40 (the world changes)
def q1(t): return 3 + 5*t + 2*(t*(t-1)//2)
def q2(t): return 1000 - 7*t + 3*(t*(t-1)//2)
stream=[q1(i) for i in range(40)]+[q2(i) for i in range(40)]
c=Cell(); prev='observe'; trans=[]; misses=0; total=0
for i,x in enumerate(stream):
    p=c.feed(x)
    if c.mode!=prev: trans.append((i,c.mode)); prev=c.mode
    if p is not None and i+1<len(stream):
        total+=1
        if p!=stream[i+1]: misses+=1
t("locks onto stream 1",trans[0],(3,'generate'),"4 samples = degree+2")
t("demotes when the world changes",trans[1],(40,'observe'),"the miss IS the detector")
t("re-locks on the new world",trans[2],(43,'generate'),"4 samples again")
t("exactly one miss, the detection",misses,1)
print(f"  transitions: {trans}")
print(f"  {total-misses}/{total} predictions exact; the single miss at t=39 is the")
print(f"  demotion trigger doing its job, not an error.")
print(f"  the fitter IS the generator with the adder sign flipped. Observation")
print(f"  and service are the same event: it looked while it acted.")

print()
print("="*88)
print("E2. FORK/JOIN: when the condition is late, act both ways now")
print("="*88)
# A branch whose condition arrives with latency L. Reconvergent region: R ops.
# Stall machine: wait L, then run the chosen side: L + R.
# Fork machine: run both sides now in 2 lanes; JOIN when the bit lands:
#              max(R, L) + 1, and one path of R lane-cycles is discarded.
print(f"  {'L (cond latency)':>17s} {'R (region)':>11s} {'stall':>7s} {'fork':>6s} {'saved':>7s} {'wasted lane-cyc':>16s}")
for L in (2,5,10,20):
    for Rr in (4,12):
        stall=L+Rr; fork=max(Rr,L)+1
        print(f"  {L:>17d} {Rr:>11d} {stall:>7d} {fork:>6d} {stall-fork:>7d} {Rr:>16d}")
t("fork beats stall whenever L>1",all(max(r,l)+1 < l+r for l in (2,5,10,20) for r in (4,12)),True)
print(f"""
  No predictor, no flush, no rollback: the wrong path is discarded, never
  undone. Cost is honest and bounded: one region of lane-cycles per fork.
  k unresolved conditions want 2^k lanes. With a fork budget of B lanes the
  machine superposes log2(B) deep and SERIALIZES beyond it -- the wall is
  explicit, not exponential. Riseman & Foster 1972 killed eager execution
  because it forked the whole machine on every branch. Forking only the
  surprise residue, in lanes that cost 18K transistors, is a different sum.""")

print("="*88)
print("E3. PROMOTION: a pointer walk that becomes a generator mid-walk")
print("="*88)
import random
random.seed(9)
N=64; HOP=8   # unscheduled ring access ~ N/2 = 8 cycles at ring 16
# affine layout: node i at a0 + s*i  (a compacted list, common after GC/alloc runs)
affine=[100+24*i for i in range(N)]
# adversarial layout: random
rnd=list(range(N)); random.shuffle(rnd); rnd=[100+24*j for j in rnd]
def walk(addrs):
    c=Cell(); cyc=0; served=0
    for a in addrs:
        p=None
        # the fitter observes the address stream WHILE the chase serves it
        if c.mode=='generate':
            pred=c.v+c.d1; cyc+=1        # generated hop: 1 cycle
        else:
            cyc+=HOP                     # chased hop: ring latency
        c.feed(a); served+=1
    return cyc
w_aff=walk(affine); w_rnd=walk(rnd)
pure_chase=N*HOP
t("affine walk accelerates",w_aff < pure_chase//3,True,f"{pure_chase} -> {w_aff} cycles")
t("random walk stays honest",w_rnd,pure_chase,"never falsely promotes")
# second visit: already locked
c=Cell()
for a in affine: c.feed(a)
w2 = N*1 if c.mode=='generate' else N*HOP
t("second walk fully generated",w2,N)
print(f"  affine list, first walk : {pure_chase} cycles chased -> {w_aff} with live fitting ({pure_chase/w_aff:.1f}x)")
print(f"  affine list, second walk: {w2} cycles ({pure_chase/w2:.1f}x)")
print(f"  random list             : {w_rnd} cycles, correctly never promoted")
print(f"""
  This is a stride prefetcher promoted from a hint to an execution mechanism:
  it does not fetch ahead, it REPLACES the access. And the failure mode is
  the right one -- an unlearnable stream stays exactly as slow as it was,
  never wrong. F23 still holds: surprise is billed. What changed is that the
  bill is now paid ONCE, because the machine metabolizes the surprise into a
  closed form while serving it.""")

print("="*88); print("RESULTS"); print("="*88)
bad=0
for n,ok,g,w,note in R:
    if not ok: bad+=1
    d="" if ok else f"  got {g} want {w}"
    print(f"  {n:<36s} {'PASS' if ok else 'FAIL'}  {note}{d}")
print(f"\n  {len(R)-bad}/{len(R)} pass")
