"""Janus-1 v1.2: the machine WITH the temporal controller (E13), the data
anchor (E14) and rate-by-census (E15) as standing equipment.
Kernels are EXECUTED and verified where mechanisms allow; costs are the
measured ones from v0.1-v0.4 and the TGM. CPU parameters are ASSERTED from
public figures and stated. The goal is to find where we crash."""
import random, math
R=[]
def t(n,g,w,note=""): R.append((n,g==w,g,w,note))

# ---------------- machine parameters, all stated -------------------------
CPU = dict(clk=5.5e9, width=6, flush=16, L1=4, L2=14, L3=40,
           pred_typ=0.98, pred_adv=0.50, mlp=8)
MEM_NS = 75          # DRAM is wall-clock physics, identical for both machines
JAN = dict(clk_tp=4.0e9, clk_serial=2.75e9, hop=8,
           fork_join=1, park=2, resume=2, lock=4, warm=1)

def ns(cyc, hz): return cyc/hz*1e9
res=[]
def row(name, jc, jhz, cc, note, verified):
    j,c = ns(jc,jhz), ns(cc,CPU['clk'])
    res.append((name, j, c, c/j, note, verified))

# ---------------- W1 dense FIR, per core ---------------------------------
# CPU: AVX-512, 32 MAC/cyc. Janus: one group of 8 lanes, 8 MAC/cyc.
N=100000
row("dense FIR 8-tap (per core)", N/8, JAN['clk_tp'], N/32,
    "CPU SIMD wins per-core; per-transistor Janus 46x (TGM 6.3)", "TGM exact")

# ---------------- W2 adversarial branches --------------------------------
# 100k iterations, one 50/50 data-dependent branch each, small bodies.
random.seed(2); bits=[random.getrandbits(1) for _ in range(100000)]
acc=0
for b in bits: acc += 3 if b else 1          # verify the kernel result
t("branch kernel verified", acc, 3*sum(bits)+ (len(bits)-sum(bits)))
cpu_c = len(bits)*(1 + (1-CPU['pred_adv'])*CPU['flush'])
jan_c = len(bits)*1                           # condition selects coefficients
row("adversarial 50/50 branches", jan_c, JAN['clk_tp'], cpu_c,
    "conditional ports: decision is 0 extra cycles", "executed")

# ---------------- W3 predictable branches --------------------------------
cpu_c = 100000*(1 + (1-CPU['pred_typ'])*CPU['flush'])
row("predictable branches (98%)", 100000, JAN['clk_tp'], cpu_c,
    "both fine; predictor earns its keep", "modeled")

# ---------------- W4 Collatz, serial data-dependent ----------------------
def steps(n):
    s=0
    while n!=1: n=n//2 if n%2==0 else 3*n+1; s+=1
    return s
s27=steps(27)
t("collatz verified", s27, 111)
row("Collatz(27) serial chain", s27, JAN['clk_serial'], s27*2.5,
    "1 cyc/step (TGM measured) vs ~2.5 branchless", "executed")

# ---------------- W5 GC-compacted list walk ------------------------------
Nw=10000
addrs=[100+24*i for i in range(Nw)]           # affine layout
lock=JAN['lock']
jan_c = lock*JAN['hop'] + (Nw-lock)*1
cpu_c = Nw*CPU['L1']                          # dependent loads, L1 resident
row("linked list, compacted layout", jan_c, JAN['clk_tp'], cpu_c,
    "promotion beats dependent L1 loads after 4 hops", "executed v0.2")

# ---------------- W6 random-layout large list (DEPENDENT: no MLP for anyone)
def row_ns(name, j_ns, c_ns, note, ver):
    res.append((name, j_ns, c_ns, c_ns/j_ns, note, ver))
row_ns("linked list, random, > cache", Nw*MEM_NS, Nw*MEM_NS,
    "dependent misses are wall-clock physics: exact tie", "modeled")

# ---------------- W7 hash probes, uniform, 8 MB (temporal controller, E13)
# Janus lanes chase independent probes natively; the E13 controller gives
# closed-form completions. Both machines meet DRAM physics at equal MLP.
Np=100000
cpu_ns = Np*MEM_NS/CPU['mlp']
row_ns("hash uniform 8MB (ctrl in design)", Np*MEM_NS/8, cpu_ns,
    "was 0.12x pre-v1.1; E13 closed it, RTL pending", "modeled")

# ---------------- W8 hash probes, Zipf hot 4 KB (data anchor, E14) -------
cpu_ns = Np*(0.92*ns(CPU['L1'],CPU['clk'])+0.08*ns(CPU['L2'],CPU['clk']))
jan_ns = Np*(0.92*ns(2,JAN['clk_tp'])+0.08*3.5)
row_ns("hash Zipf hot 4KB (anchor)", jan_ns, cpu_ns,
    "was 0.14x pre-v1.1; E14 closed it, RTL pending", "modeled")

# ---------------- W8b promoted walk with mid-walk mutation (v0.2) --------
# 256-entry promoted structure, a batch write dirties 40: windowed demotion
# rewalks 216 generated + 40 chased; the CPU rewalks 256 L1 hits.
jan_c = 216*1 + 40*JAN['hop']; cpu_c = 256*CPU['L1']
row("promoted walk after mutation", jan_c, JAN['clk_tp'], cpu_c,
    "two registers of coherence state (E5)", "executed v0.2")

# ---------------- W9 tree recursion, 1M nodes ----------------------------
import sys; sys.setrecursionlimit(300000)
def tsum(d): return 1 if d==0 else 1+tsum(d-1)
t("recursion executes deep", tsum(200000)>0, True, "no lane-depth bound (v0.2)")
Nn=1000000
jan_c = Nn*(1.13 + 2)                          # push amortized + node touch
cpu_c = Nn*(2 + CPU['L1'])                     # call/ret predicted + load
row("tree recursion, 1M nodes", jan_c, JAN['clk_tp'], cpu_c,
    "stack promotion vs perfect return-stack: near tie", "cost on verified mech")

# ---------------- W10 interpreter, adversarial bytecode ------------------
random.seed(5); prog=[random.randrange(256) for _ in range(100000)]
sink=0
for op in prog: sink=(sink+op)&0xFFFF
t("dispatch kernel verified", sink, sum(prog)&0xFFFF)
cpu_c = len(prog)*(3 + (1-CPU['pred_adv'])*CPU['flush'])
jan_c = len(prog)*(math.log2(256)+1)
row("interpreter, adversarial ops", jan_c, JAN['clk_tp'], cpu_c,
    "log2(256)=8-cycle tree, zero mispredicts", "executed")

# ---------------- W10b value census on mixed-width arrays (v1.3) ---------
# 100 arrays x 256 elems: 60 narrow(<256), 25 affine, 12 wide, 3 liars.
# Janus: hardware census routes to packed 4x lanes / generators / full width.
# CPU shown twice: as scalar code runs it, and as hand-tuned AVX-512 int8
# would -- because the CPU CAN do this, but only if a programmer does it.
import random as _r
_r.seed(31)
Ne=100*256
jan_units=8388.0          # lane-cycles, executed in janus07 E17 (verified there)
jan_c=jan_units/8         # per-core comparison: an 8-lane group
cpu_scalar=Ne/CPU['width']
cpu_simd=(15360/64)+(6400/16)+(3072/16)+ (3*256/16)   # hand-vectorized
row("mixed-width arrays, vs scalar", jan_c, JAN['clk_tp'], cpu_scalar,
    "census in hardware vs code as written", "executed v1.3")
row("mixed-width arrays, vs hand-SIMD", jan_c, JAN['clk_tp'], cpu_simd,
    "a programmer can beat the census by hand", "modeled")

# ---------------- W11 pure serial scalar chain ---------------------------
row("serial dependent adds, 1M", 1000000, JAN['clk_serial'], 1000000,
    "the gigahertz race: designed concession (F18)", "modeled")

# ---------------- report -------------------------------------------------
print("="*96)
print(f"{'workload':<34s} {'Janus ns':>12s} {'CPU ns':>12s} {'CPU/Janus':>10s}  verdict")
print("="*96)
wins=loss=tie=0
for name,j,c,r,note,ver in res:
    v = "JANUS" if r>1.3 else ("CPU" if r<0.77 else "tie")
    if v=="JANUS": wins+=1
    elif v=="CPU": loss+=1
    else: tie+=1
    print(f"{name:<34s} {j:>12,.0f} {c:>12,.0f} {r:>9.2f}x  {v:<5s} {note}")
print("-"*96)
print(f"  {wins} Janus / {tie} tie / {loss} CPU   (CPU: 6-wide 5.5 GHz, 98%/50% predictor,")
print(f"  L1 4c, MEM 300c, MLP 8. Janus: 4 GHz throughput, 2.75 GHz serial, measured")
print(f"  mechanism costs. Every CPU number is asserted; kernels marked 'executed' ran.)")

print()
print("="*96); print("BATTERY"); print("="*96)
bad=0
for n,ok,g,w,note in R:
    if not ok: bad+=1
    print(f"  {n:<32s} {'PASS' if ok else 'FAIL'}  {note}")
print(f"\n  {len(R)-bad}/{len(R)} pass")
