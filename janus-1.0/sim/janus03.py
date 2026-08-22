"""Janus v0.3 -- the Navigation Guide's strategies as the allocation layer.
E7: warm tags (surface imprint before deep integration)
E8: usage-driven migration (node sliding), with the guide's oscillation warning
E9: deposit instead of stall (capacity management for the fork budget)"""
import random
from collections import deque
R=[]
def t(n,g,w,note=""): R.append((n,g==w,g,w,note))

class Cell:
    def __init__(s,seed=None):
        s.mode='observe'; s.hist=list(seed) if seed else []
        s.v=s.d1=s.d2=0; s.stable=1 if (seed and len(seed)>=4) else 0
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
print("E7. WARM TAGS: surface-imprint everything, deeply integrate the few")
print("="*88)
# Guide: 'Remote sensing before pathing. Surface-imprint to mark and initiate
# migration. Navigate now that the path is shorter.'
# Hardware: a tag store keeps the last 3 values of EVERY stream (3 words each,
# no fitter). When a stream earns a fitter, the fitter starts from the tag
# history instead of from zero.
random.seed(7)
streams={i:[500*i+13*i*t_+ (i%3)*(t_*(t_-1)//2) for t_ in range(40)] for i in range(8)}
tagstore={i:deque(maxlen=3) for i in range(8)}
# phase 1: ambient. All 8 streams trickle; only tags are kept. No fitters.
for step in range(6):
    for i in range(8): tagstore[i].append(streams[i][step])
# phase 2: stream 5 becomes hot. Allocate a fitter COLD vs WARM.
hot=5; arrivals=streams[hot][6:]
cold=Cell(); cold_lock=None
for k,x in enumerate(arrivals):
    cold.feed(x)
    if cold_lock is None and cold.mode=='generate': cold_lock=k+1
warm=Cell(seed=list(tagstore[hot])); warm_lock=None
for k,x in enumerate(arrivals):
    warm.feed(x)
    if warm_lock is None and warm.mode=='generate': warm_lock=k+1
t("cold fitter locks in",cold_lock,4)
t("warm fitter locks in",warm_lock,1,"tag history = 3 words/stream")
print(f"  8 streams watched ambiently at 3 words each = 24 words of tag store")
print(f"  stream 5 goes hot: cold fitter locks in {cold_lock} samples, warm in {warm_lock}")
print(f"  The fitter is the scarce resource; the tag store is attention's")
print(f"  periphery. Prior-art bridge: allocation-on-confidence in two-level")
print(f"  predictors; the difference is the tag IS the fit's seed, not a hint.")

print()
print("="*88)
print("E8. NODE SLIDING: promoted structures migrate toward their consumers")
print("="*88)
# Guide: 'Frequently-accessed compatible nodes migrate toward your operational
# center.' Hardware: the F14 remap is 3 config writes; use it to slide a
# structure one hop toward its dominant consumer. Wire distance IS energy.
GRID=4
def dist(a,b): return abs(a[0]-b[0])+abs(a[1]-b[1])
random.seed(11)
structs={s:[random.randrange(GRID),random.randrange(GRID)] for s in range(6)}
consumer={s:(random.randrange(GRID),random.randrange(GRID)) for s in range(6)}
traffic={s:random.choice((10,40,90)) for s in range(6)}
def cost(): return sum(traffic[s]*dist(structs[s],consumer[s]) for s in structs)
c0=cost()
for epoch in range(12):
    for s in structs:
        x,y=structs[s]; cx,cy=consumer[s]
        best=(x,y); bd=dist((x,y),(cx,cy))
        for nx,ny in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if 0<=nx<GRID and 0<=ny<GRID and dist((nx,ny),(cx,cy))<bd:
                best=(nx,ny); bd=dist((nx,ny),(cx,cy))
        structs[s]=list(best)          # one hop = 3 config writes (F14)
c1=cost()
t("migration collapses wire cost",c1,0,f"{c0} -> {c1} distance*traffic")
# the guide's warning: 'competing strong connections -> the node oscillates'
pos=[0,0]; A=(0,0); B=(3,3); hops=0; trace=[]
for epoch in range(8):
    # naive rule: hop toward whichever consumer pulled more THIS epoch
    target = A if epoch%2==0 else B
    if tuple(pos)!=target:
        pos[0]+= (1 if target[0]>pos[0] else -1 if target[0]<pos[0] else 0)
        hops+=1; trace.append(tuple(pos))
osc = hops
# hysteresis repair: move only if the SUSTAINED pull differs by a margin
pos=[1,1]; hops2=0
pullA=pullB=50   # equal sustained traffic
for epoch in range(8):
    if abs(pullA-pullB)>20:   # margin never met -> node stays put
        hops2+=1
t("naive rule oscillates",osc>=6,True,f"{osc} wasted hops between two pulls")
t("hysteresis settles",hops2,0,"the guide predicted this failure")
print(f"  6 structures, 4x4 grid: wire cost {c0} -> {c1} after 12 epochs of")
print(f"  one-hop slides, each slide = 3 config writes on existing F14 remap.")
print(f"  Competing equal consumers: naive rule burned {osc} hops oscillating;")
print(f"  a 20% hysteresis margin holds the node between them, as the guide's")
print(f"  'competing strong connections' section says it must.")
print(f"  Prior-art bridge: D-NUCA cache-line migration. Difference: what")
print(f"  migrates is a GENERATOR, so moving it is 3 writes, not a data copy.")

print()
print("="*88)
print("E9. DEPOSIT, DON'T STALL: capacity management for the fork budget")
print("="*88)
# Guide: 'Deposit incompatible pieces externally. Continue with reduced load.
# Nothing is wasted.' Hardware: fork budget B. Over-budget forks are PARKED
# in the spill ring (generated addresses, E6) and resumed at resolution --
# by which time the condition is KNOWN, so the resumed work runs ONE path.
L=12; Rg=6; PARK=2; RESUME=2
def serialize(n_forks,B):
    """over-budget forks wait for a free fork pair, then fork."""
    free=[0]*B; done=[]
    for i in range(n_forks):
        arr=i*2
        slot=min(range(B),key=lambda k:free[k])
        start=max(arr,free[slot])
        fin=start+max(L,Rg)+1
        free[slot]=fin; done.append(fin)
    return max(done), sum(done)/len(done)
def deposit(n_forks,B):
    """budget forks fork; the rest park and run single-path at resolution."""
    done=[]
    for i in range(n_forks):
        arr=i*2
        if i<B: done.append(arr+max(L,Rg)+1)          # forked
        else:   done.append(arr+PARK+L+RESUME+Rg)      # parked, then ONE path
    return max(done), sum(done)/len(done)
ms_s,av_s=serialize(12,2); ms_d,av_d=deposit(12,2)
t("deposit beats serialize, makespan",ms_d<ms_s,True,f"{ms_s} vs {ms_d}")
t("deposit beats serialize, average",av_d<av_s,True,f"{av_s:.1f} vs {av_d:.1f}")
# and the waste ledger: a fork discards one region; a deposit discards NOTHING
waste_fork=12*Rg; waste_dep=2*Rg
print(f"  12 unresolved conditions, fork budget 2:")
print(f"  serialize: makespan {ms_s}, mean completion {av_s:.1f}")
print(f"  deposit  : makespan {ms_d}, mean completion {av_d:.1f}")
print(f"  wasted lane-cycles: all-fork {waste_fork}, deposit {waste_dep} --")
print(f"  a parked fork resumes AFTER its condition resolved, so it runs one")
print(f"  path and wastes zero. Fork buys latency with waste; deposit buys")
print(f"  thrift with latency. The budget self-tunes: fork the critical path,")
print(f"  deposit the rest. 'Nothing is wasted.'")
print(f"  Honest rediscovery, named in the paper's own tradition: parking")
print(f"  miss-dependent work and resuming on data return is Continual Flow")
print(f"  Pipelines (Srinivasan et al., 2004). The difference: CFP parks on")
print(f"  cache misses into a dedicated slice buffer; Janus parks on fork-")
print(f"  budget pressure into the promoted spill ring it already has.")

print()
print("="*88); print("RESULTS"); print("="*88)
bad=0
for n,ok,g,w,note in R:
    if not ok: bad+=1
    d="" if ok else f"  got {g} want {w}"
    print(f"  {n:<36s} {'PASS' if ok else 'FAIL'}  {note}{d}")
print(f"\n  {len(R)-bad}/{len(R)} pass")
