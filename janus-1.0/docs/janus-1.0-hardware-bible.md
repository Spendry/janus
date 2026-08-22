# Janus 1.0, the road to hardware

**From one verified lane to a machine that runs a program on a die.**

Companion to `janus-1.0.md`, which is frozen and contains every source. This
document is not frozen: it is the working plan, and it changes when a
measurement says it should.

License: CC BY 4.0

---

## 0. What exists, stated exactly

One lane. Ten mechanisms, thirteen benches, and physical verification:

| | |
|---|---|
| Flattened | 7,471 cells |
| Bench | 22/22 |
| sky130 | DRC, LVS ("circuits match uniquely") and antenna, all pass |
| Timing | closes at 10 ns; misses 9 by 0.345 |
| **Fmax** | **100 MHz**, typical corner, 10% I/O reservation |
| Mechanism layer | 74% more silicon than the fitter, **zero cost in clock** |

Independently reproduced: 65 Python checks, all RTL benches under two
different simulators, gate counts under a third party's yosys.

**What does not exist.** No memory of any kind. No second lane. No allocator.
No translation at the boundary. No bus. No way to be given work. There is no program model in hardware, only a stream arriving on a port. The lane is one
execution unit of a machine that needs eight cores.

Calling it a CPU would be false. Calling it the hardest part might be true.

---

## 1. The rule that governs every step below

> **No mechanism may add a read, write, or fetch on a path that scales with
> work rather than with surprise.**
>
> A fix that moves the bottleneck rather than removing it has failed, however
> elegant. F16 says the bottleneck reappears one level up unless the fix is
> applied recursively; this is that finding pointed forward instead of
> backward.

Every phase below has a gate, and every gate is a measurement that can fail.
This rule is the one that can fail silently, so it gets checked explicitly
at each phase: **where did the reads go, and do they scale with the work or
with the surprise in it?**

---

## 2. The phases

Ordered by dependency, not by preference. Each states what it needs, what it
produces, and what would falsify it.

| Phase | Work | Gate that can fail |
|---|---|---|
| **A** | Tiny Tapeout: one lane subset on real silicon | Their CI accepts it; the die measures three current states |
| **B** | The residue tier, the smallest thing that can hold surprise | Held bytes per unit of work stays flat as the workload grows |
| **C** | Multi-lane fabric with the heat allocator | E18's hot test in RTL, three seeds, churn 0, sublinear area in N |
| **D** | The boundary: ingestion and output | Static coverage measured at rate on real input |
| **E** | The polychronous bus | Crossings cost zero stalls between generated schedules |
| **F** | FPGA: the whole machine, running | The lock/demote/re-lock sequence on a logic analyser |
| **G** | The per-cycle race | Cycles per element measured on both machines, same kernel |
| **H** | Silicon: a shuttle with a complete lane | Current draw tracks surprise, not activity |

---

## 3. Phase A · silicon, early and small

**Why first.** Everything after this is bigger and slower to build. Getting a
die back teaches things no simulator will, and it teaches them while the
design is still small enough to change. It also converts the project from
"verified in software" to "exists," which is a different kind of claim.

**What goes on it.** Cell + window + stride, roughly 3,200 cells, three to
four tiles. The cell is the thesis; the stride unit shows commitment depth
governing itself from the cell's own signals; the window shows coherence in
two registers. Together they demonstrate lock, hold, demote, re-lock, and a
governor that halves itself on betrayal.

**The wrapper problem.** Tiny Tapeout gives 8 input pins, 8 output, 8
bidirectional. A 32-bit stream does not fit. The answer is a serial shift
front end: four cycles in, one word presented, status shifted out. That is an
afternoon of RTL and one bench, and the bench's acceptance is that the E1
script still runs correctly through the narrowed interface: lock at 3, one miss at 40, re-lock at 43.

**Write the measurement plan before the die exists**, so the result cannot be
chosen afterwards. Current draw in three states:

- **observing**, the cell fitting, no law yet
- **locked**, the cell generating, predictions correct
- **demoting**, the cycle of the miss

The architecture predicts locked is cheapest per useful output and the
demote cycle is the expensive one. **If locked and observing cost the same,
the central claim is wrong on silicon**, and that is worth knowing on a
£100 shuttle rather than a £100,000 one.

**Cost.** Free to submit; roughly $150–300 for the shuttle when it runs.

---

## 4. Phase B · the residue tier

The hardest question in the project, and the one that decides whether any of
this is different from a conventional machine.

**The problem, stated honestly.** Shannon says surprising bits must arrive at
least once. The architecture's claim was never "no storage". It was **no closed-form value may transit storage; storage holds residue only**. So
something must hold residue, and the question is what, and how much.

**What has already been ruled out by measurement.** Phase-as-storage: a value
held in the relative phase of coprime counters. It works, with 102,102 recoveries exact after arbitrary delays, and it fails the rule in section 1. Writing
jams the schedule the counters were keeping, so it can only hold a constant
set at start; and reading requires CRT reconstruction at 1,259 cells and
depth 91, five times the adder it was meant to serve. **Tested and closed.**

**What the tier must satisfy**, in order of importance:

1. **Held bytes scale with surprise, not with work.** A workload twice as
   long must not need twice the residue held, unless it is twice as
   surprising. This is the rule of section 1 applied to storage, and it is
   the measurable that decides whether the tier is a memory hierarchy in
   disguise.
2. **No closed-form value enters it.** Anything a generator can produce must
   never be written. The census already classifies streams; the tier refuses
   what the census says is computable.
3. **A read must not traverse an address decoder scaled to the workload.**
   Whatever the structure is, lookup cost must be bounded by the residue
   count rather than by the address space.

**How to find out how big it needs to be, before building anything.** J6
already measures static coverage per kernel, 42.9% to 71.4%, with every
address closing and no fetched value closing. The complement of that is the
residue rate. Run the five kernels again and record, per cycle, **how many
distinct unfetchable values are live at once**. That number, not the address
space, is the tier's size. It is a Python experiment and it costs an evening.

**The gate.** Live residue per unit of work stays flat as the workload grows.
If it grows linearly, the tier is a cache with a new name and the
architecture has quietly become conventional.

---

## 5. Phase C · the fabric

N lanes, one residue tier, one memory controller, and the attention economy
allocating lanes by heat.

**What exists in Python and not in RTL.** Heat-based allocation (E7–E9), node
sliding under contention, and the hysteresis margin derived in E20 at m = 2.6 × j_eff, applied **at the eviction decision**, which is where E18
found it has to live.

**Acceptance is E18, in hardware.** Regime shift at cycle 300, settled by 700,
**churn 0**, zero functional errors, three seeds. That bench exists in Python
and its numbers are known, which makes it a genuine acceptance test rather
than a demonstration.

**The gate that can fail:** area must scale **sublinearly in N**, because the
residue tier and the controller are shared. If allocation logic grows faster
than lanes, the fabric has a ceiling and the chip sketch needs revising
before anything else is built on it.

**Sizing questions the measurements already raised.** The deposit ring is
2,674 cells at depth 16, the second-largest thing in a lane, and depth 16 was chosen for a bench, not derived. And the seam checker probably belongs
**beside the residue tier rather than inside a lane**, because a seam check is
a property of a stored region, not of an execution unit. Both are decided by
measurement in this phase, not by argument.

---

## 6. Phase D · the boundary

Ingestion and output, which is where the von Neumann bottleneck would
otherwise reappear.

**Why they are cores and not blocks.** Everything arriving from outside is in
the outside's basis. Translating it inside the compute lanes would tax every
lane with work that has nothing to do with the computation, which is F16's higher level exactly. Giving translation its own silicon is the structural answer.

**Ingestion** runs in hardware what J6 does in software: census the stream,
attempt a generator on each classified run, and hand the fabric coefficients plus a surprise map rather than raw values. The lanes then never see
untranslated data.

**Output** is the reverse and simpler: expand generated cones at the rate the
outside accepts. It is the only place in the machine where a closed-form
value is deliberately materialised in full.

**The gate, and it is a real risk:** ingestion must keep up with input rate.
If it cannot, it becomes the bottleneck the architecture exists to delete,
and the honest response is to say so rather than to widen it and hope.

---

## 7. Phase E · the bus

Between core kinds, and the place the clocking corollary is either true or
not.

**The claim under test.** Crossings between generated schedules are
congruences, not synchronisations: only surprise pays synchronisation. E10
measured 500 transfers across a 4:1 boundary at zero stalls against GALS's
1,500.

**The gate:** zero arbitration stalls between units whose schedules are
computable by each other. Any nonzero number is a real finding and goes in
the paper rather than being tuned away.

---

## 8. Phase F · FPGA

A **ULX3S ECP5-85F (~$100)** and the OSS CAD Suite. The whole machine, or as
much of it as fits.

**What it is:** an emulation. The fabric caps the clock and remaps the logic,
so it proves correctness and gives an Fmax for this fabric and nothing about
silicon. **What it is worth:** the lock, demote and re-lock sequence on a $10 logic analyser, the machine metabolising surprise on a device that can be
poked, in front of someone who does not believe it.

---

## 9. Phase G · the per-cycle race

The first head-to-head where neither number is a model.

1. The adversarial-branch kernel, Janus's best row at 6.6× modelled.
2. On the FPGA: a hardware cycle counter, start to done, 100K iterations.
3. On an x86: the same kernel in C, `perf stat -e cycles`, same iterations,
   same random bits, verified same output value.
4. Report **cycles per element for both**, clocks stated separately.

This compares per-cycle work, not wall clock, because the FPGA's clock is
fabric-limited and claiming otherwise would be dishonest. Cycles per element
is the architecture's claim in its purest form.

**And the honest framing**, which matters more than the number: the goal is
not to win. It is to show that a machine with no fetch loop, no program
counter and no conventional memory hierarchy can run a real workload at all,
and to state exactly what it cost. A loss with a clear mechanism is a better
result than a win nobody can reproduce.

---

## 10. Phase H · silicon

A shuttle with a complete lane, or as much of the fabric as fits.

**The measurement, again written first:** current draw must track surprise
rather than activity. A locked lane generating correct predictions should
draw less than an observing lane fitting, per useful output. If it does not,
the law is wrong on silicon and the project has learned the most important
thing it could learn.

---

## 11. What would falsify the whole thing

Stated plainly, because a claim that cannot lose is not a claim.

**The residue tier grows with work.** If Phase B measures live residue
scaling linearly with workload length, the machine needs a memory hierarchy
and the architecture is a conventional one with unusual arithmetic.

**Ingestion cannot keep up.** If Phase D's translation is slower than the
input, the bottleneck has moved to the boundary and been renamed.

**The bus stalls.** If Phase E finds crossings costing synchronisation, the
clocking corollary is false and polychrony buys nothing.

**Current does not track surprise.** If Phase A or H finds locked and
observing costing the same, the founding law does not hold in silicon.

Any one of those is worth publishing. Three of them are cheap to test.

---

## 12. The order of the work remaining

Cheapest first:

1. **The residue-rate experiment** (Phase B, section 4). Python only, and it
   sizes the hardest unbuilt thing in the project.
2. **The Tiny Tapeout wrapper** (Phase A). RTL and a bench.
3. **Submit** to the next shuttle. Free, and the die arrives while the fabric
   is being built.
4. Then Phase C, which is the largest single piece of work remaining.

---

Released under CC BY 4.0.
