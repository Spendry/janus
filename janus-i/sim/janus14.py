"""E24 -- the live law count, counted two ways.

A naive count treats every law instance as an entry: a nested loop whose
inner law changes each outer pass reads as one law per pass. That is a list,
and it is the wrong shape. In a polychronous machine a law followed by a
different law is not two items -- the succession itself can be lawful, and
then the pair is one thing at a slower rate.

So this counts twice: instances live, and DISTINCT laws live after asking
whether the sequence of laws is itself a law. The gap between the two
numbers is the whole point.
"""
import math, random
from collections import defaultdict

def fit(seq):
    """Exact quadratic fit from three samples, or None if the sequence does
    not obey one."""
    if len(seq) < 3: return None
    v0 = seq[0]; d1 = seq[1]-seq[0]; d2 = (seq[2]-seq[1]) - (seq[1]-seq[0])
    v,a = v0,d1
    for x in seq:
        if x != v: return None
        v,a = v+a, a+d2
    return (v0,d1,d2)

def law_of_laws(laws):
    """Is the succession of laws itself lawful? Each coefficient stream is
    checked independently: if all three obey a law, the whole family is one
    law at a slower rate."""
    if len(laws) < 3: return None
    cols = list(zip(*laws))
    fits = [fit(list(c)) for c in cols]
    return fits if all(f is not None for f in fits) else None

# ------------------------------------------------------------- workloads
def w_nested(N, inner=64):
    """y[i][j] = base(i) + stride(i)*j -- a nested loop, the commonest shape
    in any program. The inner law changes every outer pass."""
    laws=[]
    for i in range(N//inner):
        base   = 1000 + 37*i
        stride = 4 + 2*i
        laws.append((base, stride, 0))
    return laws

def w_matrix(N, n=64):
    """Row-major traversal of a matrix: each row is a law, and the rows'
    starting addresses are themselves a law."""
    return [(n*i, 1, 0) for i in range(N//n)]

def w_string(N):
    """A constant string ingested as bytes. Runs of repeated structure become
    laws; the question is how many DISTINCT ones."""
    text = ("the quick brown fox jumps over the lazy dog. " * 200)[:N]
    laws=[]; run=[ord(text[0])]
    for c in text[1:]:
        run.append(ord(c))
        if len(run)==3:
            f=fit(run)
            laws.append(f if f else ('residue', run[0]))
            run=[ord(c)]
    return laws

def w_random(N):
    """No structure at any level. The honest adversary."""
    rng=random.Random(31)
    return [(rng.randint(0,10**6), rng.randint(-99,99), rng.randint(-9,9))
            for _ in range(N//64)]

def w_tiled(N, tile=16):
    """Tiled traversal: a law per tile, tiles arranged lawfully, and the
    tiling itself repeating -- three levels."""
    laws=[]
    for t in range(N//(tile*tile)):
        for r in range(tile):
            laws.append((t*tile*tile + r*tile, 1, 0))
    return laws

WORK = [("nested loop",        w_nested),
        ("matrix row-major",   w_matrix),
        ("tiled traversal",    w_tiled),
        ("constant string",    w_string),
        ("random, no structure",w_random)]

SIZES=[256, 1024, 4096, 16384]
print("="*88)
print("E24. LIVE LAW COUNT -- as a list, and as a combination")
print("="*88)
print(f"\n  {'workload':<22} {'N':>7} {'instances':>11} {'distinct':>10} {'law-of-laws':>13} {'held':>6}")
for name, fn in WORK:
    for N in SIZES:
        laws = fn(N)
        inst = len(laws)
        distinct = len(set(laws))
        lol = law_of_laws([l for l in laws if isinstance(l,tuple) and len(l)==3
                           and all(isinstance(x,int) for x in l)])
        held = 2 if lol else distinct     # one law + one governing it
        tag = "yes" if lol else "no"
        print(f"  {name:<22} {N:>7} {inst:>11} {distinct:>10} {tag:>13} {held:>6}")
    print()
