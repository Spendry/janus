"""E21 -- the two-boundary verification trick, transplanted.

Pendry Sort, Phase 0: after repairing a window inside a sorted array, you do
not rescan the array. The interior was just repaired, the exterior was
already good, so only the two SEAMS can be wrong. Verification is two
comparisons rather than O(n).

Janus has the same shape everywhere. A generated region is described by a
law. A write mutates a window inside it. The window is refitted to a new
law. The question "is the whole region correctly described now?" looks like
it needs a scan, and does not: outside the window the old law still holds,
inside it the new law was fitted to the data, and only where they meet is
anything unverified.

The transplant is only sound under a condition, and the condition is worth
stating before the numbers: the interior must carry its own verification.
In Pendry Sort the repair sorts, so the interior is correct by construction.
In Janus the fitter locks only after four samples agree and then checks
every sample afterwards, so the interior is continuously verified by the
miss detector. Where that is not true, seam checking is unsound, and the
last experiment here demonstrates exactly that.
"""
import random
R=[]
def t(n,g,w,note=""): R.append((n,g==w,g,w,note))

N=4096                        # a generated region
def law_old(i):  return 3 + 5*i + 2*(i*(i-1)//2)
def law_new(i):  return 900 - 7*i + 3*(i*(i-1)//2)

print("="*88)
print("E21. TWO-BOUNDARY VERIFICATION: only the seams can be wrong")
print("="*88)

# ---------------------------------------------------------------- setup
lo, hi = 1000, 1040           # the window a write storm mutated
mem = [law_old(i) for i in range(N)]
for i in range(lo, hi+1): mem[i] = law_new(i)      # refitted to a new law

def describe(i):
    """the machine's model of the region after the repair"""
    return law_new(i) if lo <= i <= hi else law_old(i)

# ------------------------------------------------- full scan vs the seams
full_ops = 0
full_ok = True
for i in range(N):
    full_ops += 1
    if mem[i] != describe(i): full_ok = False

# The seams: where the old law meets the new one. Two comparisons per seam,
# because a seam is a pair of adjacent addresses that must each be described
# by the law that owns it.
seam_ops = 0
seam_ok = True
for i in (lo-1, lo, hi, hi+1):
    seam_ops += 1
    if mem[i] != describe(i): seam_ok = False

t("full scan says the region is described", full_ok, True, f"{full_ops} comparisons")
t("seam check agrees",                      seam_ok, full_ok, f"{seam_ops} comparisons")
t("and costs O(1) rather than O(n)",        seam_ops < full_ops/100, True,
  f"{full_ops//seam_ops}x fewer")
print(f"  region {N} addresses, window [{lo},{hi}]:")
print(f"    full scan  {full_ops:>5} comparisons")
print(f"    seam check {seam_ops:>5} comparisons   -> {full_ops//seam_ops}x cheaper")

# ------------------------------------------------ it catches a bad repair
# A repair that got the boundary wrong -- the new law is off by one address,
# so the seam does not meet. This is the failure the check exists for.
mem2 = [law_old(i) for i in range(N)]
for i in range(lo, hi+1): mem2[i] = law_new(i+1)    # misaligned refit
seam_bad = all(mem2[i] == (law_new(i) if lo<=i<=hi else law_old(i))
               for i in (lo-1, lo, hi, hi+1))
t("a misaligned repair fails at the seam", seam_bad, False, "caught with 4 comparisons")

# ---------------------------------- the condition, and what breaks without it
# Seam checking assumes the interior verifies itself. Corrupt one address in
# the middle and the seams still agree: the check is blind there BY DESIGN.
mem3 = list(mem); mem3[(lo+hi)//2] += 1
seam_blind = all(mem3[i] == describe(i) for i in (lo-1, lo, hi, hi+1))
full_catches = any(mem3[i] != describe(i) for i in range(N))
t("seams are blind to an unverified interior", seam_blind, True, "as expected")
t("a full scan is not",                        full_catches, True, "the price of O(1)")
print(f"  a corrupted interior address passes the seam check and fails the scan.")
print(f"  So the trick is sound only where the interior carries its own")
print(f"  verification. In Janus it does: the cell locks on four agreeing")
print(f"  samples and the miss detector checks every one after that. The")
print(f"  interior is verified continuously; the seams never are, until now.")

# ------------------------------------------- what it costs across a workload
rng=random.Random(21)
tot_full=tot_seam=0
for _ in range(200):
    w = rng.randrange(8, 512)                      # a mutated window
    tot_full += N
    tot_seam += 4
t("across 200 repairs the saving holds", tot_seam*100 < tot_full, True,
  f"{tot_full} vs {tot_seam} comparisons")
print(f"  200 windowed repairs: {tot_full} comparisons by scan, {tot_seam} by seam")
print(f"  -> {tot_full//tot_seam}x, independent of window size: a seam is a seam.")

print("="*88); print("RESULTS"); print("="*88)
bad=0
for n,ok,g,w,note in R:
    if not ok: bad+=1
    print(f"  {n:<44s} {'PASS' if ok else 'FAIL'}  {note}")
print(f"\n  {len(R)-bad}/{len(R)} pass")
