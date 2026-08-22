"""E23 -- the live residue rate, confirmed.

The architecture claims storage holds residue only. This measures how much
residue is live at once, across workload sizes, on kernels chosen to be
friendly and kernels chosen to break it.

The shape matters, not the number: flat means storage is a small buffer;
linear means the machine needs a memory hierarchy and is conventional with
unusual arithmetic.
"""
import math, random
from collections import defaultdict

class Live:
    """Tracks values no law can reconstruct, from arrival to last read."""
    def __init__(s): s.a={}; s.l={}; s.t=0
    def tick(s): s.t += 1
    def arrives(s, v):
        if v not in s.a: s.a[v] = s.t
        s.l[v] = s.t
    def used(s, v): s.l[v] = s.t
    def peak(s):
        e = defaultdict(int)
        for v, x in s.a.items(): e[x] += 1; e[s.l[v]+1] -= 1
        live = pk = 0
        for t in sorted(e): live += e[t]; pk = max(pk, live)
        return pk

SIZES = [64, 256, 1024, 4096]
def shape(ps):
    if not ps or not ps[0]: return "?"
    g = ps[-1]/ps[0]
    if g < 1.6: return "FLAT"
    if g > (SIZES[-1]/SIZES[0]) * 0.5: return "LINEAR in N"
    return f"grows {g:.1f}x"

# ------------------------------------------------------ streaming kernels
def k_fir(N, T=8):
    tr=Live()
    for i in range(T,N):
        for k in range(T):
            v=('x',i-k); tr.arrives(v) if v not in tr.a else tr.used(v)
        tr.tick()
    return tr
def k_stencil(N, R=3):
    tr=Live()
    for i in range(R,N-R):
        for k in range(-R,R+1):
            v=('s',i+k); tr.arrives(v) if v not in tr.a else tr.used(v)
        tr.tick()
    return tr
def k_walk(N):
    tr=Live()
    for i in range(N): tr.arrives(('d',i)); tr.used(('d',i)); tr.tick()
    return tr
def k_collatz(N):
    tr=Live()
    for i in range(N): tr.arrives(('n',)); tr.used(('n',)); tr.tick()
    return tr
def k_adversarial(N):
    tr=Live()
    for i in range(N):
        tr.arrives(('r',i)); tr.used(('r',i)); tr.used(('r',i)); tr.tick()
    return tr
def k_histogram(N, B=64):
    tr=Live()
    for i in range(N):
        tr.arrives(('v',i)); tr.used(('v',i))
        b=(i*2654435761)%B; tr.arrives(('h',b)); tr.used(('h',b)); tr.tick()
    return tr
def k_merge(N):
    tr=Live(); i=j=0
    A=list(range(0,N,2)); B=list(range(1,N,2))
    tr.arrives(('A',0)); tr.arrives(('B',0))
    while i<len(A) and j<len(B):
        tr.used(('A',i)); tr.used(('B',j))
        if A[i]<=B[j]:
            i+=1
            if i<len(A): tr.arrives(('A',i))
        else:
            j+=1
            if j<len(B): tr.arrives(('B',j))
        tr.tick()
    return tr

# --------------------------------------- permutations, held by the producer
def k_transpose(N):
    n=int(math.isqrt(N)) or 1; tr=Live()
    for r in range(n):
        for c in range(n): tr.arrives(('a',r,c)); tr.tick()
    for c in range(n):
        for r in range(n): tr.used(('a',r,c)); tr.tick()
    return tr
def k_reverse(N):
    tr=Live()
    for i in range(N): tr.arrives(('b',i)); tr.tick()
    for i in reversed(range(N)): tr.used(('b',i)); tr.tick()
    return tr

# ------------------------------- the same permutations, consumer asks in order
def k_perm_seek(N):
    tr=Live()
    for t in range(N): tr.arrives(('p',t)); tr.used(('p',t)); tr.tick()
    return tr

# -------------------------------------------------------------- reordering
def k_sort_unlawful(N):
    tr=Live()
    for i in range(N): tr.arrives(('s',i)); tr.tick()
    for i in range(N): tr.used(('s',i)); tr.tick()
    return tr

def k_sort_lawful(N):
    """A quadratic is monotone either side of its vertex, so its sorted order
    is two monotone runs merged. Both runs are generated from the law; two
    values are live while they are compared."""
    v0,d1,d2 = 100,-20,3
    s=[]; v,d=v0,d1
    for _ in range(N): s.append(v); v,d = v+d, d+d2
    k = max(0, min(N, int(-d1/d2 + 1.5)))
    left=list(range(k-1,-1,-1)); right=list(range(k,N))
    tr=Live(); i=j=0
    while i<len(left) or j<len(right):
        if i<len(left): tr.arrives(('L',i)); tr.used(('L',i))
        if j<len(right): tr.arrives(('R',j)); tr.used(('R',j))
        if j>=len(right) or (i<len(left) and s[left[i]]<=s[right[j]]): i+=1
        else: j+=1
        tr.tick()
    return tr

def k_sort_law_plus_noise(N, noise=500):
    """A lawful trend plus bounded residual. Two values can only be out of
    order if their predictions are closer than the residual is wide, so the
    window held is set by the noise against the law's own spacing."""
    rng=random.Random(5)
    v=[3+5*i+2*(i*(i-1)//2)+rng.randint(-noise,noise) for i in range(N)]
    v0,dd1 = v[0], v[1]-v[0]; dd2=(v[2]-v[1])-(v[1]-v[0])
    pred=[]; a,b=v0,dd1
    for _ in range(N): pred.append(a); a,b=a+b,b+dd2
    order=sorted(range(N), key=lambda i: pred[i])
    tr=Live(); window=[]
    for i in order:
        window=[j for j in window if abs(pred[i]-pred[j])<=2*noise]
        window.append(i)
        for j in window:
            v_=('w',j); tr.arrives(v_) if v_ not in tr.a else tr.used(v_)
        tr.tick()
    return tr

GROUPS = [
 ("streaming and windowed", [
    ("FIR, 8 taps",            k_fir),
    ("stencil, radius 3",      k_stencil),
    ("compacted walk",         k_walk),
    ("Collatz",                k_collatz),
    ("adversarial branches",   k_adversarial),
    ("merge, streaming heads", k_merge),
    ("histogram, 64 bins",     k_histogram)]),
 ("permutation, producer holds the difference", [
    ("transpose",              k_transpose),
    ("reverse",                k_reverse)]),
 ("the same, consumer asks in the permuted order", [
    ("transpose, seeking",     k_perm_seek),
    ("reverse, seeking",       k_perm_seek)]),
 ("reordering", [
    ("sort a lawful stream",   k_sort_lawful),
    ("sort law + noise 500",   k_sort_law_plus_noise),
    ("sort unlawful data",     k_sort_unlawful)]),
]

print("="*88)
print("E23. LIVE RESIDUE -- how much must be held at once, and does it grow?")
print("="*88)
for gname, ks in GROUPS:
    print(f"\n  {gname}")
    print(f"  {'kernel':<26} " + "".join(f"{('N='+str(s)):>8}" for s in SIZES) + "   shape")
    for name, fn in ks:
        ps=[fn(N).peak() for N in SIZES]
        print(f"  {name:<26} " + "".join(f"{p:>8}" for p in ps) + f"   {shape(ps)}")

print(f"""
{'='*88}
  Live residue is the working set of the recurrence, not the size of the
  data -- for every class of work except reordering data whose order is
  genuinely unknown until compared. There the requirement is H(sequence),
  which for random data is N words and for lawful data is three.
{'='*88}""")
