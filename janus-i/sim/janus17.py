"""S2 -- the separator.

S1 established that a fixed-period braid announces itself in the sign
agreement of the innovation, at the braid's period, within a 64-sample
window. This builds the mechanism that acts on it.

Acceptance, set before building: matrix multiply's braided address stream
must recover to <=10% of raw WITHOUT being told the loop structure. The
separator sees only the numbers.
"""
import math

def innovation(seq):
    v=d1=d2=0; e=[]
    for x in seq:
        p=v+d1; er=x-p; e.append(er); v,d1,d2 = x, d1+d2+2*er, d2+er
    return e

def cost_of(seq):
    """bits per sample the law failed to describe"""
    if len(seq) < 8: return float('inf')
    e = innovation(seq)[3:]
    nz = [x for x in e if x]
    if not nz: return 0.0
    return len(nz)/len(e) * math.log2(max(abs(x) for x in e)+1)

def raw_width(seq):
    return math.log2(max(seq)-min(seq)+1) if max(seq)!=min(seq) else 1.0

# ------------------------------------------------------------- the detector
WINDOW   = 64      # samples of innovation examined
MAX_LAG  = 16      # longest braid considered
THRESH   = 0.80    # sign agreement above which a braid is declared

def detect_period(seq):
    """Sign agreement of the innovation with itself. Returns the smallest
    period that clears the threshold, or None. Constant work: a shift
    register of signs and one comparison per lag."""
    e = innovation(seq)[3:]
    if len(e) < 32: return None
    seg = e[:WINDOW] if len(e) >= WINDOW else e
    s = [1 if x>0 else (-1 if x<0 else 0) for x in seg]
    for p in range(2, MAX_LAG+1):
        pairs = [(a,b) for a,b in zip(s, s[p:]) if a and b]
        if len(pairs) < 8: continue
        if sum(1 for a,b in pairs if a==b)/len(pairs) >= THRESH:
            return p                          # smallest wins: 4 is 2 twice
    return None

def separate(seq):
    """Detect, split, and keep the split only if it actually paid. The last
    clause is the important one: a separator that always splits is worse
    than none, because it turns one law into p worse ones."""
    before = cost_of(seq)
    p = detect_period(seq)
    if p is None:
        return {'period': None, 'cost': before, 'lanes': [seq], 'kept': False}
    lanes = [seq[i::p] for i in range(p)]
    after = sum(cost_of(l) for l in lanes) / p
    if after < before * 0.9:
        return {'period': p, 'cost': after, 'lanes': lanes, 'kept': True}
    return {'period': p, 'cost': before, 'lanes': [seq], 'kept': False}

# ------------------------------------------------------------ the workloads
import random, json
n=32
mm=[]
for i in range(n):
    for j in range(n):
        for k in range(n): mm += [i*n+k, k*n+j]

rng=random.Random(7)
w=sorted(rng.sample(range(100000),2000)); probes=[]; rng2=random.Random(8)
for _ in range(400):
    v=rng2.randrange(100000); lo,hi=0,len(w)
    while lo<hi:
        m=(lo+hi)//2; probes.append(m)
        if w[m]<v: lo=m+1
        else: hi=m
    w.insert(lo,v)

doc=json.dumps({"items":[{"id":i,"name":f"row{i}","score":i*i%1000} for i in range(400)]})
perm=list(range(4000)); random.Random(11).shuffle(perm)
soa=[v for i in range(1500) for v in (i*12, i*12+4, i*12+8)]
three=[v for i in range(1500) for v in (i, 1000+7*i, 90000-3*i)]

CASES = [
  ("matrix multiply addrs",  mm),
  ("three-way braid",        three),
  ("struct-of-arrays walk",  soa),
  ("bisect probe indices",   probes),
  ("json bytes",             [ord(c) for c in doc[:4000]]),
  ("linked list scattered",  perm),
  ("a single lawful stream", [3+5*i+2*(i*(i-1)//2) for i in range(4000)]),
]

print("="*94)
print("S2. THE SEPARATOR -- detect, split, and keep the split only if it paid")
print("="*94)
print(f"\n  {'stream':<24} {'before':>9} {'period':>7} {'after':>9} {'vs raw':>8} {'kept':>6}")
for name, s in CASES:
    r = separate(s)
    raw = raw_width(s)
    print(f"  {name:<24} {cost_of(s):>8.2f}b {str(r['period']):>7} {r['cost']:>8.2f}b "
          f"{r['cost']/raw:>7.1%} {('yes' if r['kept'] else 'no'):>6}")

print("\n  ── ACCEPTANCE ──")
r = separate(mm)
raw = raw_width(mm)
ratio = r['cost']/raw
print(f"  matrix multiply, separator told nothing about the loop structure:")
print(f"    period found          {r['period']}")
print(f"    cost before          {cost_of(mm):.2f} bits/sample  ({cost_of(mm)/raw:.1%} of raw)")
print(f"    cost after           {r['cost']:.2f} bits/sample  ({ratio:.1%} of raw)")
print(f"    bar was <=10% of raw")
print(f"    {'PASS' if ratio <= 0.10 else 'FAIL'}")
