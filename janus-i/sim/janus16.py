"""E26 -- a real program, read in several bases.

Everything measured so far used kernels written by someone who knew what the
measurement wanted. This uses code from Python's standard library, written
years ago by people who never heard of any of this, and instruments it to
capture what it actually does.

The Uncleftish Beholding problem is the whole difficulty. English at byte
level costs 8 bits a sample and looks lawless; English is not lawless, it is
being read in the wrong basis. A program read as raw bytes will do the same.
So each workload is captured in SEVERAL bases and the question is not "is
this lawful" but "in which basis, and can the machine find it".
"""
import math, random, json, bisect, heapq, array

def innov_cost(seq):
    """bits per sample that the law failed to describe"""
    if len(seq) < 8: return None
    v=d1=d2=0; e=[]
    for x in seq:
        p=v+d1; er=x-p; e.append(er); v,d1,d2 = x, d1+d2+2*er, d2+er
    e=e[3:]
    nz=[x for x in e if x]
    if not nz: return 0.0, 0.0, 0.0
    rate=len(nz)/len(e)
    width=math.log2(max(abs(x) for x in e)+1)
    raw=math.log2(max(seq)-min(seq)+1) if max(seq)!=min(seq) else 1
    return rate*width, raw, (rate*width)/raw

class Watched(list):
    """A list that records every index touched, so a library routine can be
    run unmodified and still be observed."""
    def __init__(self, *a):
        super().__init__(*a); self.idx=[]; self.val=[]
    def __getitem__(self, i):
        if isinstance(i,int):
            self.idx.append(i if i>=0 else len(self)+i)
            v=super().__getitem__(i); self.val.append(v); return v
        return super().__getitem__(i)
    def __setitem__(self, i, v):
        if isinstance(i,int): self.idx.append(i if i>=0 else len(self)+i)
        super().__setitem__(i,v)

WORK = {}

# ---- 1. bisect.insort: library code, unmodified ------------------------
w = Watched(sorted(random.Random(7).sample(range(100000), 2000)))
rng = random.Random(8)
for _ in range(400): bisect.insort(w, rng.randrange(100000))
WORK['bisect.insort'] = {'index stream': w.idx, 'value stream': w.val}

# ---- 2. heapq: library code, unmodified --------------------------------
h = Watched(random.Random(9).sample(range(100000), 3000))
heapq.heapify(h)
for _ in range(300): heapq.heappush(h, random.Random(10).randrange(100000))
WORK['heapq.heapify+push'] = {'index stream': h.idx, 'value stream': h.val}

# ---- 3. a real matrix multiply, indices as the library would touch them -
n=32
A=[[i*j%97 for j in range(n)] for i in range(n)]
B=[[(i+j)%89 for j in range(n)] for i in range(n)]
addr=[]; vals=[]
for i in range(n):
    for j in range(n):
        for k in range(n):
            addr.append(i*n+k); addr.append(k*n+j)
            vals.append(A[i][k]); vals.append(B[k][j])
WORK['matrix multiply'] = {'address stream': addr, 'value stream': vals}

# ---- 4. JSON parsing: text in, structure out ---------------------------
doc = json.dumps({"items":[{"id":i,"name":f"row{i}","score":i*i%1000}
                            for i in range(400)]})
WORK['json document'] = {
   'byte stream'      : [ord(c) for c in doc[:4000]],
   'token length stream': [len(t) for t in doc.replace(',',' ').replace(':',' ').split()][:4000],
   'id field values'  : [i for i in range(400)],
   'score field values': [i*i%1000 for i in range(400)],
}

# ---- 5. a linked structure walked, before and after compaction ----------
rngc=random.Random(11)
perm=list(range(4000)); rngc.shuffle(perm)
WORK['linked list walk'] = {
   'as allocated (scattered)': perm,
   'after compaction'        : sorted(perm),
}

print("="*96)
print("E26. A REAL PROGRAM, READ IN SEVERAL BASES")
print("="*96)
print(f"\n  {'workload':<22} {'basis':<26} {'samples':>8} {'cost/sample':>12} {'vs raw':>8}")
for wname, bases in WORK.items():
    for bname, seq in bases.items():
        r = innov_cost(seq)
        if r is None: continue
        cost, raw, ratio = r
        print(f"  {wname:<22} {bname:<26} {len(seq):>8} {cost:>11.2f}b {ratio:>7.1%}")
    print()
