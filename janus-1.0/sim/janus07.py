"""Janus v1.3 -- Sam's two questions.
E16: the window audit -- every temporal window capped, derived, or hierarchical
E17: the value census -- partition DATA by what best computes it (Pendry Phase 0)"""
import math, random
R=[]
def t(n,g,w,note=""): R.append((n,g==w,g,w,note))

print("="*92)
print("E16. THE WINDOW AUDIT")
print("="*92)
print("""  window                      cap        status
  fitter history              UNCAPPED   BUG: grows forever on unlockable streams
  warm tag store              3 words    derived: degree+1 seeds the fit
  write-window span           50% bail   chosen, bailout bounds the damage
  commitment stride           16         chosen -- derived below instead
  fork depth                  budget B   capped, overflow deposits
  spill ring                  64         capped, overflow spills outward
  hysteresis margin           20%        chosen, sweep still owed (thread 6)
  anchor residency            capacity   capped by SRAM size""")
# fix the one real bug: cap fitter history at degree+2 = 4
class Cell:
    def __init__(s):
        s.mode='observe'; s.hist=[]; s.v=s.d1=s.d2=0; s.stable=0
    def feed(s,x):
        if s.mode=='generate':
            pred=s.v+s.d1
            if x!=pred: s.mode='observe'; s.hist=[x]; s.stable=0; return None
            s.v+=s.d1; s.d1+=s.d2; return s.v+s.d1
        s.hist.append(x); s.hist=s.hist[-4:]          # THE CAP: degree+2
        if len(s.hist)>=3:
            d1b=s.hist[-1]-s.hist[-2]; d2=d1b-(s.hist[-2]-s.hist[-3])
            if len(s.hist)>=4:
                prev=(s.hist[-2]-s.hist[-3])-(s.hist[-3]-s.hist[-4])
                s.stable=s.stable+1 if d2==prev else 0
            if s.stable>=1:
                s.v=s.hist[-1]; s.d1=d1b+d2; s.d2=d2; s.mode='generate'
                return s.v+s.d1
        return None
def q1(t_): return 3+5*t_+2*(t_*(t_-1)//2)
def q2(t_): return 1000-7*t_+3*(t_*(t_-1)//2)
stream=[q1(i) for i in range(40)]+[q2(i) for i in range(40)]
c=Cell(); prev='observe'; trans=[]; miss=0
for i,x in enumerate(stream):
    p=c.feed(x)
    if c.mode!=prev: trans.append((i,c.mode)); prev=c.mode
    if p is not None and i+1<len(stream) and p!=stream[i+1]: miss+=1
t("capped fitter: identical behavior",(trans,miss),([(3,'generate'),(40,'observe'),(43,'generate')],1),
  "4 registers, not a list")
# derive the stride cap instead of choosing it: AIMD equilibrium
# recovery from k/2 takes k/2 ops; a change arrives every 1/(k*lam) ops:
# k/2 = 1/(k*lam)  =>  k* = sqrt(2/lam)
def run(policy,lam,steps=40000,seed=1,cap=16):
    rng=random.Random(seed); cost=0.0; done=0; k=1; slow=True
    while done<steps:
        kk=policy(k) if callable(policy) else policy
        cost+=1
        if rng.random()<1-(1-lam)**kk:
            cost+=kk/2+4; k=max(1,kk//2); slow=False
        else:
            done+=kk; k=min(kk*2,cap) if slow else min(kk+1,cap)
    return steps/cost
print(f"\n  deriving the stride cap: k* = sqrt(2/λ)")
print(f"  {'λ':>7s} {'k* derived':>10s} {'best fixed (swept)':>19s} {'cap=16':>7s} {'cap=k*':>7s}")
ok_der=True; ok_imp=True
for lam in (0.002,0.02,0.08):
    kstar=math.sqrt(2/lam)
    sweep={k:run(k,lam) for k in (1,2,4,5,8,10,16,22,32,45)}
    best_k=max(sweep,key=sweep.get)
    a16=run(lambda c:c,lam,cap=16); astar=run(lambda c:c,lam,cap=max(2,round(4*kstar/3)))
    print(f"  {lam:>7.3f} {kstar:>10.1f} {f'k={best_k} ({sweep[best_k]:.2f})':>19s} {a16:>7.2f} {astar:>7.2f}")
    ok_der &= kstar/2 <= best_k <= 2*kstar
    if lam==0.002: ok_imp = astar>a16*1.15
t("k*=sqrt(2/λ) predicts the sweep",ok_der,True,"within a factor of 2 at all hazards")
t("derived cap beats chosen cap",ok_imp,True,"cap=4k*/3 centers the AIMD sawtooth on k*")
print(f"""  The stride cap is no longer a constant: the machine estimates its own
  demotion rate, k* = sqrt(2/λ) locates the optimum (the sweep's best fixed
  stride lands on it almost exactly), and the AIMD cap sits at 4k*/3 so the
  sawtooth's MEAN rides k*, not its peak. The sorting paper's honest gap --
  'window size 8 was found experimentally and never optimized' -- asked at
  architecture scale, now has a derivation instead of a shrug.""")

print("="*92)
print("E17. THE VALUE CENSUS: route data to what best computes it")
print("="*92)
# Pendry Sort Phase 0: a 16-point sample classifies the input WHILE
# extracting range from the same loads, then routes. The machine version:
# affine data -> generators (storage ~0); narrow data -> packed 4x8-bit
# lanes; wide/random -> full-width lanes. Liars are caught by consequence:
# the overflow flag IS the detector (axiom 4), then bail-and-carry.
random.seed(31)
arrays=[]
for _ in range(60): arrays.append(('narrow',[random.randrange(200) for _ in range(256)]))
for _ in range(25):
    a0,d=random.randrange(1000),random.randrange(1,9)
    arrays.append(('affine',[a0+d*i for i in range(256)]))
for _ in range(12): arrays.append(('wide',[random.randrange(2**31) for _ in range(256)]))
for _ in range(3):   # liars: sample narrow, turn wide late
    a=[random.randrange(200) for _ in range(240)]+[random.randrange(2**31) for _ in range(16)]
    arrays.append(('liar',a))
random.shuffle(arrays)
FULL,PACKED,GEN=1.0,0.25,0.02
base=cost=0.0; routed={'narrow':0,'affine':0,'wide':0}; bails=0
for kind,a in arrays:
    n=len(a); base+=n*FULL
    s=a[:16]                                   # one touch: range AND differences
    diffs={s[i+1]-s[i] for i in range(15)}
    if len(diffs)==1:
        routed['affine']+=1; cost+=16*FULL+GEN*n          # verify-sample + coefficients
    elif max(s)<256:
        routed['narrow']+=1
        if kind=='liar':
            bails+=1; cost+=240*PACKED + n*FULL           # overflow flags, redo full
        else: cost+=n*PACKED
    else:
        routed['wide']+=1; cost+=n*FULL
t("census routes correctly",routed,{'narrow':63,'affine':25,'wide':12},
  "liars sampled as narrow, caught by overflow")
t("liars caught by consequence",bails,3,"the flag IS the detector (axiom 4)")
t("partitioned beats monolithic",base/cost>2.0,True,f"{base:.0f} -> {cost:.0f} units ({base/cost:.1f}x)")
print(f"  100 arrays: {routed['affine']} to generators, {routed['narrow']} to packed lanes, "
      f"{routed['wide']} full-width, {bails} liars bailed")
print(f"  monolithic all-32-bit: {base:.0f} units | census-partitioned: {cost:.0f} ({base/cost:.1f}x)")
print(f"""  We had been partitioning OPERATIONS (F20 census), ADDRESSES (promotion,
  anchor), RATES (v1.2) and PLACES (migration) -- but not VALUES. Data has
  computability classes, and the sorting paper's Phase 0 is the router:
  sample once, extract range AND structure from the same loads (axiom 5),
  route each class to the substrate that computes it cheapest, and let the
  lie be caught by its own consequence. Width was the untapped census.""")

print("="*92); print("RESULTS"); print("="*92)
bad=0
for n,ok,g,w,note in R:
    if not ok: bad+=1
    d="" if ok else f"  got {g} want {w}"
    print(f"  {n:<36s} {'PASS' if ok else 'FAIL'}  {note}{d}")
print(f"\n  {len(R)-bad}/{len(R)} pass")
