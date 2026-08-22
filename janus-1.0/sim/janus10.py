"""J6 -- the static entropy partitioner.

The law's fourth instantiation: before anything runs, decide which work is
closed form and which is surprise. The compiler emits coefficients where the
entropy is low and a fork point where it is not; what it cannot close becomes
the runtime fitter's job.

The measurable is STATIC COVERAGE FRACTION: of the operations a kernel
actually executes, what share was already closed at compile time.

Method discipline: the partitioner sees only the program's structure. It
never inspects a runtime value. Coverage is then measured by executing the
kernel and tagging each executed operation with the class its site was
assigned statically. A partitioner that peeked would score itself.
"""
from dataclasses import dataclass, field

# ---------------------------------------------------------------- the IR
# Deliberately small. An expression is a tree; a statement list is a body.
@dataclass(frozen=True)
class Const:  v: int
@dataclass(frozen=True)
class Var:    n: str                       # a loop variable
@dataclass(frozen=True)
class Load:   arr: str; idx: object        # a read from outside
@dataclass(frozen=True)
class Bin:    op: str; a: object; b: object
@dataclass(frozen=True)
class Acc:    n: str                       # an accumulator carried across iterations

@dataclass
class Loop:   var: str; lo: int; hi: int; body: list
@dataclass
class Assign: dest: str; expr: object
@dataclass
class Store:  arr: str; idx: object; expr: object
@dataclass
class If:     cond: object; then: list; els: list = field(default_factory=list)

# ------------------------------------------------- static classification
CLOSED, FORK, RESIDUE = 'closed', 'fork', 'residue'

def affine_in_loops(e, loops):
    """True when e is a polynomial in loop variables with constant
    coefficients -- i.e. a generator can produce it without being told."""
    if isinstance(e, Const): return True
    if isinstance(e, Var):   return e.n in loops
    if isinstance(e, Load):  return False          # outside data: surprise
    if isinstance(e, Acc):   return False          # carried state: not static
    if isinstance(e, Bin):
        if e.op in ('+','-'):  return affine_in_loops(e.a,loops) and affine_in_loops(e.b,loops)
        if e.op == '*':
            # constant times affine stays affine; affine times affine is
            # polynomial, still closed form for a generator with curvature
            return affine_in_loops(e.a,loops) and affine_in_loops(e.b,loops)
        return False                                # /, %, comparisons: no
    return False

def classify_expr(e, loops):
    if affine_in_loops(e, loops): return CLOSED
    return RESIDUE

def classify_cond(c, loops):
    """A condition on loop variables is decided at compile time. A condition
    on loaded data is where the machine must fork."""
    return CLOSED if affine_in_loops(c, loops) else FORK

def partition(body, loops=frozenset(), sites=None):
    """Walk the program, assign every operation site a class. Returns a dict
    keyed by site id."""
    if sites is None: sites = {}
    for st in body:
        sid = id(st)
        if isinstance(st, Loop):
            sites[sid] = ('loop', CLOSED)          # bounds are constants
            partition(st.body, loops | {st.var}, sites)
        elif isinstance(st, Assign):
            sites[sid] = ('assign', classify_expr(st.expr, loops))
        elif isinstance(st, Store):
            aidx = classify_expr(st.idx, loops)     # the ADDRESS
            aval = classify_expr(st.expr, loops)    # the VALUE
            sites[sid] = ('store', aidx, aval)
        elif isinstance(st, If):
            sites[sid] = ('if', classify_cond(st.cond, loops))
            partition(st.then, loops, sites)
            partition(st.els,  loops, sites)
    return sites

# ------------------------------------------------------------ execution
class Machine:
    """Executes the IR and counts operations by the class its site was
    given statically. Address arithmetic and value arithmetic are counted
    separately, because the architecture's whole point is that they can be
    closed independently."""
    def __init__(self, sites, arrays, loops=frozenset()):
        self.sites, self.arrays, self.loops = sites, arrays, loops
        self.env, self.acc = {}, {}
        self.n = {CLOSED:0, FORK:0, RESIDUE:0}
        self.detail = {}

    def tally(self, cls, kind, k=1):
        self.n[cls]+=k
        self.detail[(kind,cls)] = self.detail.get((kind,cls),0)+k

    def ev(self, e, cls, kind):
        """Evaluate, charging each arithmetic node to the site's class."""
        if isinstance(e, Const): return e.v
        if isinstance(e, Var):   return self.env[e.n]
        if isinstance(e, Acc):   return self.acc.get(e.n,0)
        if isinstance(e, Load):
            # A load has two halves and they close independently. The address
            # can be generated -- that is the architecture's central claim --
            # while the datum arriving is irreducible surprise. Charging the
            # address arithmetic to the value's class would hide exactly the
            # thing being measured.
            acls = classify_expr(e.idx, self.loops)
            i = self.ev(e.idx, acls, 'address')
            self.tally(acls, 'address')
            self.tally(RESIDUE, 'load')
            a = self.arrays[e.arr]
            return a[i % len(a)]
        if isinstance(e, Bin):
            a=self.ev(e.a,cls,kind); b=self.ev(e.b,cls,kind)
            self.tally(cls, kind)
            if e.op=='+': return a+b
            if e.op=='-': return a-b
            if e.op=='*': return a*b
            if e.op=='/': return a//b if b else 0
            if e.op=='%': return a%b if b else 0
            if e.op=='<': return 1 if a<b else 0
            if e.op=='>': return 1 if a>b else 0
            if e.op=='==':return 1 if a==b else 0
        raise ValueError(e)

    def run(self, body):
        for st in body:
            s = self.sites[id(st)]
            if isinstance(st, Loop):
                self.loops = self.loops | {st.var}
                for v in range(st.lo, st.hi):
                    self.env[st.var]=v
                    self.tally(CLOSED,'index')       # the loop's own counter
                    self.run(st.body)
            elif isinstance(st, Assign):
                cls = s[1]
                self.acc[st.dest] = self.ev(st.expr, cls, 'value')
            elif isinstance(st, Store):
                _, aidx, aval = s
                i = self.ev(st.idx, aidx, 'address')
                v = self.ev(st.expr, aval, 'value')
                self.tally(aidx,'address')           # the store's address
                arr = self.arrays.setdefault(st.arr, [0]*4096)
                arr[i % len(arr)] = v
            elif isinstance(st, If):
                cls = s[1]
                c = self.ev(st.cond, cls, 'branch')
                self.tally(cls,'branch')
                self.run(st.then if c else st.els)

def coverage(body, arrays):
    sites = partition(body)
    m = Machine(sites, dict(arrays))
    m.run(body)
    tot = sum(m.n.values())
    return m.n, tot, (m.n[CLOSED]/tot if tot else 0), m.detail

# --------------------------------------------------------- five kernels
def K_fir(N=256, T=8):
    """FIR filter. Addresses are affine, taps are constants, but every value
    comes from outside. The architecture's prediction: the control and
    address layer closes completely; the data layer does not close at all."""
    body=[]
    inner=[]
    for k in range(T):
        inner.append(Assign('s', Bin('+', Acc('s'),
                     Bin('*', Const(3+k), Load('x', Bin('-', Var('i'), Const(k)))))))
    body.append(Loop('i', T, N, [Assign('s', Const(0))] + inner +
                                [Store('y', Var('i'), Acc('s'))]))
    return body, {'x':[(i*7)%251 for i in range(N)], 'y':[0]*N}

def K_collatz(N=64):
    """Collatz. The coefficients are static (n/2, 3n+1) but which one applies
    is decided by the value, every step. A fork point per iteration."""
    body=[Loop('i',0,N,[
        If(Bin('==', Bin('%', Acc('n'), Const(2)), Const(0)),
           [Assign('n', Bin('/', Acc('n'), Const(2)))],
           [Assign('n', Bin('+', Bin('*', Const(3), Acc('n')), Const(1)))]),
        Store('trace', Var('i'), Acc('n'))])]
    return body, {'trace':[0]*N}

def K_compacted(N=512):
    """A list walk after compaction. The whole point of compaction is that the
    address stream became affine; this measures whether the partitioner sees
    that."""
    body=[Loop('i',0,N,[
        Store('out', Bin('+', Bin('*', Const(4), Var('i')), Const(64)),
                     Bin('+', Load('data', Var('i')), Const(1)))])]
    return body, {'data':[i%97 for i in range(N)], 'out':[0]*4096}

def K_adversarial(N=256):
    """Branches a predictor cannot learn: the condition is a hash of the data.
    Every iteration is a fork."""
    body=[Loop('i',0,N,[
        If(Bin('>', Bin('%', Load('r', Var('i')), Const(7)), Const(3)),
           [Store('a', Var('i'), Bin('+', Load('r', Var('i')), Const(11)))],
           [Store('a', Var('i'), Bin('-', Load('r', Var('i')), Const(5)))])])]
    return body, {'r':[(i*2654435761)%1013 for i in range(N)], 'a':[0]*N}

def K_mixedwidth(N=256):
    """Three arrays whose values live in different ranges. Addresses close;
    the width census is what decides how the values are carried."""
    body=[Loop('i',0,N,[
        Store('nar', Var('i'), Bin('+', Load('n', Var('i')), Const(1))),
        Store('wid', Var('i'), Bin('*', Load('w', Var('i')), Const(3))),
        Store('gen', Bin('+', Bin('*', Const(2), Var('i')), Const(5)),
                     Bin('+', Bin('*', Const(9), Var('i')), Const(2)))])]
    return body, {'n':[i%200 for i in range(N)],
                  'w':[(i*104729)%2**20 for i in range(N)],
                  'nar':[0]*N,'wid':[0]*N,'gen':[0]*4096}

KERNELS = [('FIR', K_fir), ('Collatz', K_collatz), ('compacted list', K_compacted),
           ('adversarial branches', K_adversarial), ('mixed-width arrays', K_mixedwidth)]

if __name__ == '__main__':
    print(f"{'kernel':<22} {'closed':>8} {'fork':>7} {'residue':>8} {'total':>8} {'coverage':>9}")
    tot_c=tot_a=0
    rows=[]
    for name, fn in KERNELS:
        body, arrays = fn()
        n, tot, cov, detail = coverage(body, arrays)
        tot_c += n[CLOSED]; tot_a += tot
        rows.append((name,n,tot,cov,detail))
        print(f"{name:<22} {n[CLOSED]:>8} {n[FORK]:>7} {n[RESIDUE]:>8} {tot:>8} {cov:>8.1%}")
    print(f"{'—— all five ——':<22} {tot_c:>8} {'':>7} {'':>8} {tot_a:>8} {tot_c/tot_a:>8.1%}")
    print("\nby operation kind:")
    kinds=sorted({k for _,_,_,_,d in rows for (k,c) in d})
    print(f"  {'kernel':<22} " + " ".join(f"{k:>18}" for k in kinds))
    for name,n,tot,cov,detail in rows:
        cells=[]
        for k in kinds:
            c=detail.get((k,CLOSED),0); f=detail.get((k,FORK),0); r=detail.get((k,RESIDUE),0)
            t=c+f+r
            cells.append(f"{(c/t if t else 0):>17.0%}" + " ")
        print(f"  {name:<22} " + " ".join(cells))
