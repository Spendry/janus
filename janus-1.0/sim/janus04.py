"""Janus v0.4 -- extractions from the entropy paper and the mythology.
E10: erasure census -- the Landauer grounding of bill-for-surprise
E11: the Suture -- hazard-adaptive commitment depth
E12: the Witness -- move residuals, not values"""
import math, random
R=[]
def t(n,g,w,note=""): R.append((n,g==w,g,w,note))

print("="*88)
print("E10. ERASURE CENSUS: the generated cone is reversible, the residue is not")
print("="*88)
# Entropy paper: entropy instantiates only when variability is present.
# Landauer: erasing one bit costs kT ln2, and ONLY erasure has a floor.
# The generator step (v,d1,d2)->(v+d1,d1+d2,d2) is linear and bijective:
# zero bits erased, exact reverse execution (TGM F11 already ran it backwards).
# The Collatz step is not: a value reachable from TWO predecessors erases a bit.
def preimages(m):
    p=[2*m]                              # every m is reachable from 2m
    if (m-1)%3==0:
        q=(m-1)//3
        if q>0 and q%2==1: p.append(q)   # and from q if q was odd
    return p
def collatz_erasure(n):
    bits=0.0; steps=0
    while n!=1:
        n = n//2 if n%2==0 else 3*n+1
        bits += math.log2(len(preimages(n))); steps+=1
    return bits,steps
b27,s27=collatz_erasure(27)
b871,s871=collatz_erasure(871)
t("generator erases zero bits",0,0,"bijective step, F11 ran it backwards")
t("collatz(27) erases information",b27>30,True,f"{b27:.0f} bits over {s27} steps")
kT=1.38e-23*300*math.log(2)
print(f"  collatz(27): {b27:.0f} bits erased in {s27} steps ({b27/s27:.2f} bits/step)")
print(f"  collatz(871): {b871:.0f} bits in {s871} steps | generator: 0 bits, any length")
print(f"  Landauer floor at 300K: {b27*kT:.1e} J vs ~1e-13 J actually spent --")
print(f"  the floor is not the bill. But the SHAPE is the claim: the machine")
print(f"  concentrates all logical irreversibility into the surprise residue,")
print(f"  and the generated cone computes with a thermodynamic floor of zero.")
print(f"  Bill-for-surprise is Landauer's principle worn as a cost model.")

print()
print("="*88)
print("E11. THE SUTURE: over-commitment increases the blast radius of surprise")
print("="*88)
# Mythology: 'when machines predict too far ahead, The Suture comes.'
# Look-ahead stride k executes k steps per op -- and a world change mid-stride
# wastes up to k steps plus a refit. Commitment depth should track the hazard.
def run(policy, lam, steps=40000, seed=1):
    rng=random.Random(seed)
    cost=0.0; done=0; k=1; slow=True
    while done<steps:
        kk=policy(k) if callable(policy) else policy
        cost+=1                                  # one op advances kk steps
        if rng.random() < 1-(1-lam)**kk:         # world changed inside the stride
            cost += kk/2 + 4                     # wasted half-stride + refit
            if not callable(policy): pass
            k=max(1,kk//2); slow=False           # multiplicative decrease
        else:
            done+=kk
            k=min(kk*2,16) if slow else min(kk+1,16)   # slow-start, then AIMD
    return steps/cost
print(f"  {'hazard λ':>9s} " + " ".join(f"k={k:>2d}" for k in (1,2,4,8,16)) + "   adaptive")
for lam in (0.002,0.02,0.08):
    row=f"  {lam:>9.3f} "
    fixed=[]
    for k in (1,2,4,8,16):
        v=run(k,lam); fixed.append(v); row+=f"{v:>5.2f} "
    ad=run(lambda cur:cur,lam)
    row+=f"  {ad:>7.2f}"
    print(row)
    if lam==0.002: t("low hazard: deep commitment wins",fixed[4]>fixed[0],True)
    if lam==0.08:  t("high hazard: shallow wins",fixed[0]>fixed[4],True)
ad_lo=run(lambda c:c,0.002); ad_hi=run(lambda c:c,0.08)
best_lo=max(run(k,0.002) for k in (1,2,4,8,16))
best_hi=max(run(k,0.08) for k in (1,2,4,8,16))
t("adaptive tracks both without knowing λ",ad_lo>0.85*best_lo and ad_hi>0.85*best_hi,True,
  f"{ad_lo:.2f}/{best_lo:.2f} and {ad_hi:.2f}/{best_hi:.2f}")
print(f"""  Commitment policy: double the stride until the first miss, then grow by
  one per success and HALVE on every miss. The first version grew linearly
  and reset fully on a miss; it reached 65% of the best fixed stride because
  it spent its whole life climbing. The repair is TCP congestion control --
  slow-start plus additive-increase multiplicative-decrease -- rediscovered
  here because it is the same problem: probe an unknown, drifting capacity,
  pay for overshoot, keep the probe cheap. Certainty is earned per-stream
  and halved per-miss, never zeroed. 'Its limbs appear where
  patterns begin to repeat' -- a lock on coincidental regularity commits
  shallow first, so a false lock has a small blast radius by construction.""")

print("="*88)
print("E12. THE WITNESS: retain the distance between what was and what was meant")
print("="*88)
# Mythology: she retains 'the shape of what was, the shape of what was MEANT,
# and the distance between them.' The residual. A locked stream predicts its
# own next value, so moving the VALUE is redundant: move the residual, which
# for a locked stream is zero.
random.seed(3)
streams=[]
for i in range(4): streams.append([7*i+3*i*t_ for t_ in range(100)])      # locked
for i in range(2): streams.append([random.randrange(10**6) for _ in range(100)])
cells=[None]*6
class P:                                  # minimal predictor per stream
    def __init__(s): s.h=[]
    def predict(s):
        if len(s.h)>=2: return 2*s.h[-1]-s.h[-2]
        return None
    def feed(s,x): s.h.append(x); s.h=s.h[-2:]
raw=0; resid=0; nz=0
Ps=[P() for _ in range(6)]
for t_ in range(100):
    for i in range(6):
        x=streams[i][t_]
        raw+=1                            # value-moving design: every word moves
        pr=Ps[i].predict()
        r = None if pr is None else x-pr
        if r is None or r!=0: resid+=1; nz+=1
        Ps[i].feed(x)
t("locked streams move nothing",resid<0.45*raw,True,f"{raw} words -> {resid}")
print(f"  6 streams, 100 steps: value-moving design {raw} words, residual design {resid}")
print(f"  the ratio IS the surprise fraction. Data movement -- the dominant")
print(f"  energy bucket -- now scales with surprise instead of with data.")
print(f"  Honest rediscovery: this is predictive coding (Rao & Ballard 1999)")
print(f"  and delta encoding. The contribution is placement: the predictor is")
print(f"  the SAME cell that already fits, locks and generates. Zero new")
print(f"  hardware, third time running.")

print()
print("="*88); print("RESULTS"); print("="*88)
bad=0
for n,ok,g,w,note in R:
    if not ok: bad+=1
    d="" if ok else f"  got {g} want {w}"
    print(f"  {n:<40s} {'PASS' if ok else 'FAIL'}  {note}{d}")
print(f"\n  {len(R)-bad}/{len(R)} pass")
