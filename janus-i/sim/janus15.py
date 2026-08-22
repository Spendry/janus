"""E25 -- the innovation rate, and the three other things the innovation
already knows.

The machine computes e = x - pred every cycle and reads one bit of it: is it
zero. That signal carries more. How large it is bounds the residue's width.
Its sign says which way the world moved. Its sign PATTERN says whether the
law is merely offset or structurally wrong. All four come free, from a
subtraction already being performed.
"""
import math, random

def innov(seq):
    """The deadbeat corrector, returning the whole innovation stream."""
    v=d1=d2=0; out=[]
    for x in seq:
        p=v+d1; e=x-p; out.append(e)
        v,d1,d2 = x, d1+d2+2*e, d2+e
    return out

def analyse(name, seq, warm=3):
    e = innov(seq)[warm:]
    n = len(e)
    nz = [x for x in e if x != 0]
    rate = len(nz)/n if n else 0
    width = math.log2(max(abs(x) for x in e)+1) if any(e) else 0
    # sign pattern: how often does the sign flip?
    signs = [1 if x>0 else (-1 if x<0 else 0) for x in nz]
    flips = sum(1 for a,b in zip(signs, signs[1:]) if a*b < 0)
    flipr = flips/(len(signs)-1) if len(signs)>1 else 0
    bias  = sum(signs)/len(signs) if signs else 0
    return rate, width, flipr, bias

rng = random.Random(41)
N = 4000
STREAMS = {
 "exact quadratic":      [3+5*i+2*(i*(i-1)//2) for i in range(N)],
 "quadratic, one change":[3+5*i+2*(i*(i-1)//2) if i<N//2 else 900-7*i+3*(i*(i-1)//2) for i in range(N)],
 "linear addresses":     [1000+4*i for i in range(N)],
 "nested loop indices":  [(i//64)*1024 + (i%64)*4 for i in range(N)],
 "quadratic + small noise":[3+5*i+2*(i*(i-1)//2)+rng.randint(-3,3) for i in range(N)],
 "quadratic + big noise": [3+5*i+2*(i*(i-1)//2)+rng.randint(-500,500) for i in range(N)],
 "sinusoid":             [int(10000*math.sin(i/50)) for i in range(N)],
 "english text bytes":   [ord(c) for c in ("the quick brown fox jumps over the lazy dog. "*100)[:N]],
 "uniform random":       [rng.randint(0,10**6) for i in range(N)],
}

print("="*94)
print("E25. THE INNOVATION RATE -- and three things read from the same signal")
print("="*94)
print(f"\n  {'stream':<26} {'surprise':>9} {'residue':>9} {'sign':>8} {'bias':>7}   reading")
print(f"  {'':<26} {'rate':>9} {'bits':>9} {'flips':>8} {'':>7}")
for name, s in STREAMS.items():
    r, w, f, b = analyse(name, s)
    if r < 0.01:      read = "lawful; the machine is idle"
    elif r > 0.95 and f > 0.4:  read = "structurally wrong, not offset"
    elif r > 0.95:    read = "no law at this rate"
    elif b > 0.5 or b < -0.5:   read = "law is biased; a correction would fix it"
    else:             read = "lawful with residue"
    print(f"  {name:<26} {r:>8.1%} {w:>8.1f}b {f:>7.2f} {b:>+7.2f}   {read}")

print(f"""
{'='*94}
  Four readings, one subtraction. The machine already computes e; taking one
  bit of it and discarding the rest is the kind of waste this project exists
  to notice.

  SURPRISE RATE answers the falsification condition: does cost track work or
  surprise? On lawful streams the machine is idle almost always, and idle
  here means three adders adding zero and nothing toggling.

  RESIDUE BITS sizes the store directly. It was going to be guessed; the
  innovation measures it, per stream, while running.

  SIGN FLIPS separate two failures that look identical through a one-bit
  lens. A law that is merely offset produces a consistent sign and can be
  corrected. A law that is structurally wrong produces alternating signs and
  needs a different order, a different rate, or a fork.

  BIAS says which of those two it is, and by how much.
{'='*94}""")
