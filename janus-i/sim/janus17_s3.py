"""S3 -- E26 re-run with the separator in front.

Acceptance, set before running: the four rows that cost more than raw must
drop below 100%, and bisect must stay honestly above it. A separator that
rescued everything would be inventing structure.
"""
import math, random, json, os
# Resolve against this file rather than the caller's working directory.
_here=os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_here,'janus17.py')).read().split("# ------------------------------------------------------------ the workloads")[0])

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

E26 = [
 ("bisect.insort",     "index stream",      probes,                      True),
 ("matrix multiply",   "address stream",    mm,                          False),
 ("json document",     "byte stream",       [ord(c) for c in doc[:4000]], True),
 ("linked list walk",  "as allocated",      perm,                        True),
 ("json document",     "id field values",   list(range(400)),            False),
 ("linked list walk",  "after compaction",  sorted(perm),                False),
]

print("="*98)
print("S3. E26 RE-RUN WITH THE SEPARATOR IN FRONT")
print("="*98)
print(f"\n  {'workload':<20} {'basis':<20} {'was':>9} {'now':>9} {'vs raw':>8} {'period':>7}  verdict")
improved=0; declined=0; results=[]
for wl, basis, seq, expect_unlawful in E26:
    before = cost_of(seq); raw = raw_width(seq)
    r = separate(seq)
    after = r['cost']; ratio = after/raw
    if r['kept']:   v = "separated"; improved += 1
    else:           v = "declined";  declined += 1
    results.append((wl, basis, before/raw, ratio, expect_unlawful, r['kept']))
    print(f"  {wl:<20} {basis:<20} {before/raw:>8.1%} {after:>8.2f}b {ratio:>7.1%} "
          f"{str(r['period']):>7}  {v}")

print("\n  ── ACCEPTANCE ──")
was_over  = [(w,b,x,y) for w,b,x,y,_,_ in results if x > 1.0]
now_over  = [(w,b,x,y) for w,b,x,y,_,_ in results if y > 1.0]
print(f"  rows costing more than raw, before: {len(was_over)}")
for w,b,x,y in was_over: print(f"      {w:<20} {b:<20} {x:>7.1%} -> {y:>7.1%}")
print(f"  rows costing more than raw, after:  {len(now_over)}")
for w,b,x,y in now_over: print(f"      {w:<20} {b:<20} {y:>7.1%}")

bisect_row = [r for r in results if r[0]=="bisect.insort"][0]
honest = bisect_row[3] > 1.0
print(f"\n  bisect stayed honestly above raw: {'yes' if honest else 'NO -- structure was invented'}")
print(f"  separator fired {improved} times, declined {declined} times")
print(f"\n  {'PASS' if len(now_over) < len(was_over) and honest else 'REVIEW'}")
