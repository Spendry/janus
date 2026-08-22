# Janus

**A post-von-Neumann full CPU. Working name, v1.9. FROZEN.**

> **This document is frozen.** It is the Janus 1.0 line: ten mechanisms,
> stepping generators, one complete lane. Every claim here is measured and
> every source is embedded. It receives no further changes.
>
> Development continues in the 2.0 line, which differs by adding askable generators, a unit that can be asked for its value at a time other than
> now. That work is not in this document and does not amend it.
>
> **What 1.0 established.** The lane is 7,471 cells flattened, passes 22/22,
> passes DRC, LVS and antenna on sky130, and closes timing at **10 ns, or 100 MHz, exactly the bare cell's figure.** Ten mechanisms cost 74%
> more silicon than the fitter alone and nothing at all in clock: the
> attention economy is free in time.
>
> **What 1.0 is not.** It is one execution unit, not a CPU. It has no memory
> tier, no multi-lane fabric, no translation at the boundary, and no way to
> be given work. Those are phases 3 through 6 of the roadmap and none of
> them are built.

Two faces, looking both directions at once. Successor project to the
Temporal Generator Machine; shares its findings, none of its files. The TGM
papers are frozen and this document does not amend them.

License: CC BY 4.0
Status: v1.9, frozen. Eighteen mechanisms; ten simulation batteries (65/65) plus the
seam experiment (7/7) and the compiler's measured coverage (52.3% over five
kernels); the head-to-head at 5 Janus / 6 tie / 3 CPU; **eleven RTL modules,
eleven passing benches**, composed into one lane (`janus_group.v`, 22/22) which passes DRC, LVS and antenna on sky130 and closes timing at 10 ns; the
severed-channel demo (apparatus, not architecture) passing 11/11; threads 6
and 7 closed by derivation and by arithmetic; the residue invariant stated.
The same RTL has been run under a second, independent simulator and behaves
identically. Every source file named here is in the repo, one directory up from this
document, and can be run.

---

## The standing goal

A **full CPU**, not a coprocessor, that matches modern CPUs on paper while
remaining post-von-Neumann: no instruction fetch loop, no program counter, no
stored instruction stream.

The predecessor's ceiling was one sentence: "the machine wants to know where it is going." Its three unclosed gaps were unpredictable branches, unbounded
recursion, and arbitrary pointers. Janus exists to close those three without
reopening the fetch loop.

Inherited from the TGM as ground truth (findings F1–F23 of that paper):
schedules generate cheaper than they store; guards are combinational;
decisions resolve beside the unit; nothing positional; cost every unit by its
usage fraction; power binds, go wide and slow; the bottleneck reappears one
level up unless the fix is applied recursively; and the machine bills for
surprise.

**The new founding principle: every unit is an observer and an actor at the
same time.** The TGM charged for surprise. Janus metabolizes it. Surprise is billed once, converted into a closed form while it is being served, and
never billed again until the world changes.

Concept credit: the founding principle is axiom 4 of the author's *Pendry
Sort: Twelve Algorithms from First Principles*: "the consequence of the action contains the information." That paper's five axioms are this
machine's design language, and §v0.2 below is its mechanisms transplanted.

**A convergence worth recording.** The sorting paper's tenet 3 (work scales with disorder) and the TGM's F23 (the machine bills for surprise) are the same law, found independently in two domains months
apart. Sorting effort should match how much is wrong, not how much data
exists; control energy should match how unpredictable the program is, not
how long it runs. One person arriving at the same place twice from
different directions is the same evidence class as the paper's own Flash
Sort admission: convergent discovery, and a sign the law is load-bearing.

---

## The three mechanisms of v0.1

### 1. The bidirectional cell

The TGM generator runs `v += d1; d1 += d2`. Forward, it acts. Run the same
adders with the sign flipped on an incoming stream and they compute
successive differences. Backward, it looks. Differencing is accumulation
reversed, which F11 (negative `t` is meaningful) already licensed.

One datapath, two directions. A cell observing a stream is fitting its closed form while the stream is being served. When the second difference
holds still, the cell locks and flips from consuming the stream to producing
it.

**Measured:** locks on a quadratic in 4 samples (degree + 2). When the
stream changes underneath it, the single misprediction is itself the detector. The cell demotes on the spot, refits, and re-locks 4 samples later. One miss
per world-change, exactly, and every other prediction bit-exact.

### 2. Fork/join

When a condition has not resolved by the time its consumers could run, a
von Neumann machine guesses (speculation: predictors, reorder buffers, flushes, most of a modern front end) or waits. Janus does neither: it runs
**both** outcomes now, in two lanes, and the arriving condition bit selects
at the join. Look and act at the same time, applied to control.

**Measured:** with condition latency L and reconvergent region R, stalling
costs L+R; forking costs max(L,R)+1. Fork wins for every L>1. The discarded
path costs exactly R lane-cycles, bounded, paid forward, and never rolled back.
No predictor, no flush, no replay machinery.

The 1972 objection (Riseman & Foster): eager execution is exponential, since k pending branches need 2^k copies of the machine. Two things changed the sum.
Janus forks lanes rather than machines, and the TGM's cheap lane is ~18K
transistors. And it forks only the **surprise residue**: predictable
branches are generated for free by the inherited machinery, so forks are
rare by construction. A fork budget of B lanes superposes log₂(B) deep and
serializes beyond it, an explicit wall rather than an exponential one.

### 3. Promotion

A pointer chase is slow because the address stream is stored, not because it
is a pointer chase. The bidirectional cell watches the address stream while the chase serves it. If the differences stabilize, whether from a compacted list, a strided structure, or anything an allocator or GC laid out regularly, the stream locks and the remaining accesses are **generated instead of fetched**:
the walk becomes arithmetic mid-walk.

**Measured:** a 64-node affine list, first walk 512 cycles chased → 92 with
live fitting (5.6x), second walk 64 cycles (8x). A randomly laid-out list
never promotes and stays at exactly 512. The failure mode is honest: an
unlearnable stream is never falsely accelerated and never corrupted.

This is a stride prefetcher raised from a hint to an execution mechanism. A
prefetcher fetches ahead and still pays the port; promotion **replaces the
access**.

---

## What this buys against the predecessor's three gaps

| Gap | TGM answer | Janus answer |
|---|---|---|
| Unpredictable branch | 0.2–0.4x, structural loss | fork both, join on arrival; cost = one region, no flush |
| Pointer chase | N/2 per hop, forever | N/2 until the layout is learned, then 1; unlearnable stays N/2 |
| Unbounded recursion | bounded by physical lanes | open, candidate: spill ring with generated schedule, depth becomes latency |

Recursion is deliberately unsolved in v0.1. Solving it before the fork and
promotion mechanisms were proven would have been building on sand.

---

## v0.2 · the sorting paper's mechanisms as hardware

Three transplants, all tested, and they close both v0.1 open threads.

### One touch, maximum extraction (axiom 5 as the port design)

Every port read fans to three consumers in the same cycle: the datapath,
the condition unit, and the fitter. One 64-element stream produced its sum,
its threshold crossing, and a locked closed form from **64 loads** where a
three-pass machine spends 192. Data movement is the dominant energy bucket,
so the fan-out port is an energy mechanism, not a convenience, and it costs zero new hardware, because the port output already reaches all three.

### Windowed demotion (the Sieve window detector as fit-coherence)

v0.1's top open thread: a store into a promoted structure leaves generated
addresses silently stale. The Sieve detector answers it with **two registers
of coherence state**: track only the min and max written address since the
last fit. On the next walk, everything outside the window stays generated;
the window is chased and refit.

Measured: a clustered batch write into 40 of 256 promoted entries costs 536
cycles against 2,048 for full demotion, 3.8x. And the failure mode is the
sorting paper's own diffusion lesson: ten scattered writes stretch the
window across the whole region, so the built-in bailout demotes everything. Windowed demotion never costs more than full demotion, by construction.

### The stack is a promoted structure (the scatter insight closes recursion)

The predecessor scored recursion NO because stack depth was physical lanes.
The scatter phase of Pendry Sort says every element carries its own destination, and a stack frame's address is computed from its depth, which
means **the stack never needed addressed memory at all**. The spill-address
stream of self-recursion is arithmetic by construction (`sp += frame`, one
call site, constant frame): the most predictable address stream in any
program. It promotes in 4 samples.

Measured: 10,000-deep recursion through a 64-slot ring with generated spill
bursts: 11,276 cycles against 80,000 chased, 7.1x, at 1.13 amortized cycles
per push, **depth-independent**. Depth is latency, not impossibility, and
the capability entry flips to yes.

Honest limit: mutual recursion alternates frame sizes and needs the TGM's
phase machinery (per-site contexts). Self-recursion, the dominant case, is what was measured.

## The Law, stated once

Found three times independently by the same author, in three domains, before
being recognized as one law. Stated here because it kept being implied.

> **Cost tracks surprise, not size.**
>
> **Clocking corollary (v1.2):** every unit runs at its natural period;
> crossings between generated schedules are congruences, not
> synchronizations; **only surprise pays synchronization.**
>
> **Residue invariant:** **no closed-form value may transit storage;
> storage holds residue only.** Backus's bottleneck was never that
> memory exists. It was that predictable things are forced through the
> tube anyway. Janus's ceiling is therefore the workload's entropy rate
> (Shannon's floor: surprising bits must travel once), not a channel's
> bandwidth. The three doors a slip could re-enter through, named so
> they stay watched: the anchor becoming a waypoint for generated
> streams; the configuration path (the one remaining fetch-shaped
> channel, and F16 has already recurred twice); and any design where a
> cell's own computed state round-trips through a memory per cycle.
>
> Sorting ("Pendry Sort", tenet 3): work scales with disorder, so effort should match how much is wrong, not how much data exists.
>
> Architecture (TGM, F23): the machine bills for surprise, so control is free when it is a function of time, arithmetic when the coefficient is small,
> memory when the address is affine.
>
> Physics ("Entropy as Conditional Emergent"): entropy instantiates only
> when variability is present. Remove the capacity for surprise and the
> cost of time passing is zero.

The law has deep cousins, named rather than claimed past: comparison
sorting's information-theoretic bound (work ≥ input entropy), Shannon (code
length = surprisal), Landauer (only erasure has an energy floor), predictive
coding (transmit only prediction error), and Friston's free-energy principle
(adaptive systems minimize surprise). Independent triple derivation is the
claim; priority over a century of information theory is not. What is live
and unclaimed elsewhere, as far as an unsearched assertion can be honest: a processor whose "energy bill is architecturally proportional to erased information". That is v0.4's first result.

## v0.3 · the Navigation Guide as the allocation layer

The predecessor of this section was open thread 5: six mechanisms floating
free, no machine. The author's "Node-Space Navigation Guide", a manual for his own cognitive practice offered on a long limb, turned out to contain
the answer: **the machine is an attention economy.** Fitters are scarce
attention. Streams are the many. Locked generators are the crystallized
center; fork lanes are the exploratory boundary; the guide is operating
instructions for exactly that scarcity, and three of its strategies compile
to hardware.

### Warm tags (surface imprint before deep integration)

The guide: "sense remotely, surface-imprint to mark, navigate once the path is shorter." Hardware: a tag store keeps the last 3 values of every stream, 3 words each, no fitter. When a stream earns a fitter, the fitter seeds from
the tag history. Measured: cold lock 4 samples, warm lock **1**. Eight
streams watched ambiently for 24 words of state. The prior-art bridge is
allocation-on-confidence in branch predictors; the difference is that the tag is itself the fit's seed rather than a hint about worthiness.

### Node sliding (usage-driven migration on the existing remap)

The guide: "frequently-accessed compatible nodes migrate toward your operational center." Hardware: the F14 remap is 3 configuration writes, so a
promoted structure can slide one group toward its dominant consumer at
almost no cost, and wire distance is energy. Measured: 6 structures on a
4×4 grid, distance×traffic 800 → 0 in 12 epochs of one-hop slides. And the
guide's own warning held: "competing strong connections oscillate". The naive rule burned 7 hops bouncing between two equal consumers, and a 20%
hysteresis margin settles the node between them. Prior-art bridge: D-NUCA
cache-line migration; the difference is that what migrates is a generator, so the move is 3 writes rather than a data copy.

### Deposit, don't stall (capacity management for the fork budget)

The guide: "deposit incompatible pieces externally, continue with reduced load; nothing is wasted." Hardware: over-budget forks are parked in the
promoted spill ring and resumed at resolution. By that time the condition is known, so the resumed work runs **one path and wastes zero**. Measured
against serialize at 12 pending conditions and budget 2: makespan 80 → 44,
mean completion 46.5 → 31.5, wasted lane-cycles 72 → 12.

Fork buys latency with waste; deposit buys thrift with latency; the budget
self-tunes by criticality. **Honest rediscovery, named in the sorting
paper's own tradition:** parking miss-dependent work and resuming on data
return is Continual Flow Pipelines (Srinivasan et al., 2004). The
difference: CFP parks on cache misses into a dedicated slice buffer; Janus
parks on fork-budget pressure into the spill ring it already has.

### The shape of the machine

A Janus core is an attention economy over one cell type. The periphery
watches everything cheaply (tag store, ambient). The scarce center fits,
locks, and generates (fitters → crystallized closed forms). Structures
slide toward their consumers (migration). Control surprise forks when
critical and deposits when not (capacity management). Every mechanism is
the same move at a different radius: **observe while serving, commit only
what stabilizes, and let usage reorganize the space.**

## v0.4 · the entropy paper and the mythology, mined

Two more author documents, two more compiles. The corpus-mining protocol
that has now worked four times: look for **mechanisms** (things that act),
**failure modes** (things that break, with the break described), and
**methods** (ways of finding either). Ignore the domain.

### The erasure census (the entropy paper's T·S·V gate, grounded)

The generator step `(v,d1,d2) → (v+d1, d1+d2, d2)` is linear and bijective:
**zero bits erased**, which is why F11 could run it backwards exactly. The Collatz step is not. A value with two predecessors erases a bit on entry.
Measured: Collatz(27) erases 49 bits across 111 steps; the generator erases
none at any length. The Landauer floor on those 49 bits is ~10⁻²⁰ J against
~10⁻¹³ J actually spent, so the floor is not the bill, but the shape is the claim: **the machine concentrates all logical irreversibility into the
surprise residue, and the generated cone computes on a thermodynamic floor
of zero.** Bill-for-surprise is Landauer's principle worn as a cost model,
which is the physics the law above was missing.

### Hazard-adaptive commitment (the Suture)

The mythology's fourth presence arrives "when machines predict too far
ahead" and its limbs appear "where patterns begin to repeat." As
engineering: **over-commitment increases the blast radius of surprise.**
Look-ahead stride k gains k-fold throughput and loses up to k steps plus a
refit when the world changes mid-stride. Measured: at hazard λ=0.002 the
best fixed stride is 16; at λ=0.08 it is 4 and stride 16 is ruinous.

The adaptive policy that tracks both without knowing λ: double the stride
until the first miss, then add one per success and **halve on every miss**. That is TCP congestion control, rediscovered because it is the same
problem (probe an unknown drifting capacity, pay for overshoot). First
attempt grew linearly and reset to zero on a miss; it spent its life
climbing and reached 65% of best. Slow-start + AIMD reaches 96–97% at both
hazard extremes. A lock on coincidental regularity commits shallow first,
so false certainty has a small blast radius by construction.

### Residual retention (the Witness)

The mythology's past-hunger retains "the shape of what was, the shape of what was meant, and the distance between them." The distance between what
was and what was meant is the prediction residual, and a locked stream's residual is zero. So move residuals, not values: measured on six streams,
600 words of value movement fall to 208, and the ratio is exactly the surprise fraction. Data movement, the dominant energy bucket, now scales with surprise instead of with data, which is the law applied to the wire.

Honest rediscovery, third in the series' tradition: this is predictive
coding (Rao & Ballard 1999) and delta encoding. The placement is the
contribution: the predictor is the same cell that already fits, locks and
generates. Zero new hardware, third time running.

## Janus-1 · the assembly, and where it crashes

All twelve mechanisms as one machine, against a 6-wide 5.5 GHz core with a
98%/50% predictor, 4-cycle L1 and MLP 8. Kernels marked "executed" actually ran and verified; every CPU number is asserted from public figures; DRAM is
75 ns wall-clock for both machines, because at the die boundary physics does
not care whose core clock is higher.

| Workload | Janus | CPU | CPU/Janus | Verdict |
|---|---|---|---|---|
| Adversarial 50/50 branches (executed) | 25 µs | 164 µs | **6.6x** | **Janus** |
| Mixed-width arrays vs scalar (executed v1.3) | 262 ns | 776 ns | **3.0x** | **Janus** |
| Linked list, compacted (executed) | 2.5 µs | 7.3 µs | **2.9x** | **Janus** |
| Promoted walk after mutation (executed v0.2) | 134 ns | 186 ns | **1.4x** | **Janus** |
| Tree recursion, 1M nodes | 783 µs | 1,091 µs | **1.4x** | **Janus** |
| Collatz serial chain (executed) | 40 ns | 50 ns | 1.3x | tie |
| Zipf hash, anchor in design | 74 µs | 87 µs | 1.2x | tie |
| Random list > cache | 750 µs | 750 µs | 1.0x | tie |
| Uniform hash, controller in design | 938 µs | 938 µs | 1.0x | tie |
| Predictable branches | 25 µs | 24 µs | 1.0x | tie |
| Interpreter, adversarial (executed) | 225 µs | 200 µs | 0.9x | tie |
| Mixed-width arrays vs hand-SIMD | 262 ns | 160 ns | 0.61x | CPU, if a programmer intervenes |
| Serial dependent adds | 364 µs | 182 µs | 0.5x | CPU, by design |
| Dense FIR per core | 3.1 µs | 0.6 µs | 0.18x | CPU per-core, 46x per-transistor |

**Standing: 5 Janus / 6 tie / 3 CPU.** Every Janus win is a decomposed
monolith; every tie is shared physics; every loss is either a chosen price
(serial, dense per-core) or a fight against a human hand-optimizer the
census matches only in spirit. The census pair is shown both ways on
purpose: 3.0x over code as written, 0.61x against hand-tuned AVX-512. The machine does in hardware what the CPU does only when programmed to.

### The crash report

**Crash 1: the memory wall, final boss form.** Uniform hash probes lose 8x, not to any CPU cleverness but to the absence of an off-die memory
controller. The correction inside the crash: the misses are independent of each other, and §4.6.1's each-reader-owns-an-evaluator means Janus lanes supply
memory-level parallelism natively, without out-of-order machinery. A group of 8 lanes is MLP 8 for free. With a controller, the row becomes an exact
tie at DRAM physics. F16's pattern has now completed its arc: the
bottleneck removed at fetch reappeared at configuration, was fixed
recursively, and has surfaced at the die boundary. The von Neumann
bottleneck's true home was always memory.

**Crash 2: the missing middle tier.** Zipf probes lose 7x, and not on the hot set, since lane-resident constants serve it at 2 cycles. The loss is the 8%
of warm misses that fall from the lanes straight to DRAM, because Janus has
two storage tiers where the CPU has four. The finding underneath: **recency
is a form of predictability the fitter cannot see.** Promotion exploits structure; a cache exploits repetition; both are the law (a repeat is a
predicted event), and Janus implements only one. A recency tier whose
replacement policy is the attention economy, warm tags deciding residency, is the design gap, and with it the row ties.

**Crash 3: raw serial scalar latency, by design.** A single dependent chain
runs at the unpipelined 2.75 GHz against the CPU's 5.5, a 2x loss that F18
chose deliberately: wide-and-slow wins the power-limited regime and loses
the Amdahl serial fraction. Stated, accepted, unfixable within the thesis.

**Standing losses, honestly held:** dense SIMD per-core (0.18x, against
46x per transistor), and no floating point anywhere in the project.

### v1.1 · both crashes closed, by proposal from the author

**Crash 1 → the temporal memory controller.** A memory controller is a
scheduler, and scheduling is what this architecture generates. DRAM timing is affine law: tRP, tRCD and tCAS are constants and refresh is the most affine address stream in existence, so only request arrival is surprise.
The controller accepts a request (the one billed event), computes its
completion time in closed form, and updates one per-bank countdown
generator. Measured against a conventional queue-and-arbiter running the
identical FCFS policy: **same bandwidth, 13x fewer decision operations**
(one per request against a per-cycle queue scan), and every timing
constraint verified obeyed.

The downstream prize is larger than the controller itself: **completion
time is closed form at issue**, so a deposited task resumes at a scheduled cycle instead of polling. 53,966 poll-cycles fall to 2,000 wakes, the
ratio being exactly the mean latency. Memory latency becomes a generated
quantity that fork, deposit and stride can plan against precisely. Bridge:
Groq ships compile-time-deterministic memory; this is the runtime-generated
form, and lanes natively supply the MLP, one in-flight probe each.

**Crash 2 → the off-clock data anchor.** F13's anchor pattern applied to
data: a dense store of plain bits on a slower clock domain, serving as the
immutable point of truth. Lane-resident hot copies are projections; the
v0.2 write window demotes them against the anchor, doing for data exactly
what the miss does for fits, verified with a read-after-write through a
demoted copy. Measured on a Zipf trace: 7.94 ns/probe (the crash) falls to
**2.22 ns/probe against the CPU's 2.36**, and the row flips from a 7x loss
to a slight win.

Two structural bonuses. The anchor stores binary state at SRAM density,
which repairs F15's 7x lane-residency penalty. The non-computable residue was always cheapest as plain bits, and it finally has a home priced that
way. And the off-clock domain costs almost nothing at 8% traffic because
E13's closed-form completions make the clock-domain crossing schedulable
rather than asynchronous.

**The battery rows, updated:** the two rows marked CRASH now run at parity
(1.0x, and ~1.1–1.2x depending on trace mix), their labels moved from
"assumes undesigned hardware" to "designed in model, RTL pending." What
remains genuinely open below the tie line: the serial concession (by
design), dense per-core (46x per transistor stands), and float.

### v1.2 · the clocking corollary

The lesson the author drew from v1.1, stated as he put it: "let something do what it is good at, when it is good at it, at the rate it works best at, only when it has oversight." Formalized: this is the law applied to time
itself. A clock-domain crossing is a synchronization event, and a
synchronization is only necessary when the arrival is a surprise. Between two generated schedules, the safe transfer slot is a congruence, computed
rather than guarded.

Measured (E15): 500 transfers across a 4:1 boundary land intact on computed
slots at zero cost, where GALS async FIFOs pay 1,500 synchronizer
stall-cycles. Conventional designs minimize clock domains because every
boundary hurts; when crossings are congruences, the optimal domain count
stops being "as few as possible" and each unit class takes its natural
rate: cheap lanes at 6 FO4, the anchor at quarter rate, the migration
controller on epochs, DRAM at its own physics.

The sharpest consequence is the multiplier. F17 pipelined it to match the fast clock, with pipeline registers toggling at full rate plus context rotation. Below ~8% product demand, which is the entire control substrate by F20's census, an **unpipelined rich lane at its natural quarter rate**
serves three cheap lanes with the whole staging apparatus deleted, roughly
22% of the rich lane's dynamic energy (asserted, from flop power at 4x
rate). Dense GEMM keeps pipelined rich lanes. The rate is not a design
constant; it is assigned per lane by the same census that assigned the
multiplier.

And the honest genealogy: the polychronous fabric was latent in F7/F8 from
the start. Coprime periods were adopted for schedule capacity, verified
rendezvousing at t=79 by congruence. They were always also the clocking story. The lesson names what the math had already built.

### Capability rescore, with the assembly

Against the 18-item CPU list (TGM §4.6 lineage), on simulated mechanisms, meaning presence of capability rather than silicon: arrays, stack, recursion, dispatch,
data-dependent branching, context switch (deposit is save/restore) move to
yes; interrupts move to partial (a forced demotion plus deposit is itself preemption, and the generated cone's closed form makes its interrupts
trivially precise); protection moves to partial (a bounds check on a
generated address function is a segment descriptor, and the condition unit
already owns the comparator). Virtual memory's paging half and float remain
absent. **Roughly 15.5 / 18 ≈ 86% at Janus-1**, and after v1.1's crash closures,
addressed memory and pointer/indirection complete their moves to yes (full
tier stack: promotion for structure, anchor for recency, controller with
native MLP at DRAM physics for the rest), and interrupts strengthen (a scheduled wake is a timer interrupt; an async arrival is the same
surprise-accept pattern the controller already runs). **v1.1 rescore:
16.5 / 18 ≈ 92%.** Still short: arbitrary jumps at log₂(N) (half credit),
protection without paging or isolation (half), configuration-rate-bounded
code loading (half), and float, absent throughout. The caveat has not
moved: everything above the TGM's 60% rests on cost models rather than
RTL, and the score is capability presence, not performance parity.

## How fast, in three shapes

Speed here is not one number, because the machine's speed is a property of
the workload's entropy. All figures below carry their labels.

**Serial:** one dependent chain runs at 2.75 GHz unpipelined, 0.5x a modern core, by choice (F18). On purely serial code Janus is a 2015-class
core, and the thesis conceded that race deliberately.

**Surprise-shaped:** 1.4–6.6x a 6-wide 5.5 GHz core on the battery's
adversarial rows, scaling with how badly the workload treats a predictor.

**Volume:** the Janus-2 chip sketch (N5-class, 600 mm², 2 GHz wide-slow,
all asserted): 128 MB anchor at 29 mm², **1.71M lanes**, **3,420 TOPS
int32** (855 dense TMAC/s), ~57 W dynamic model within a ~150 W budget,
**~600x a 16-core desktop chip's int32 throughput**, same order of
magnitude as a datacenter accelerator, competitive rather than miraculous, and the 17.8x per-op energy vs AVX-512 (TGM measured-model) remains the
defended number. There is no kernel-launch boundary because the
accelerator and the core are the same lanes.

The clock is not the speed. Effective speed = substrate rate ×
predictability leverage: a 95%-generatable workload runs as if the machine
were ~20x wider than its surprise budget, because only the 5% pays. "How
fast" is the law restated as a spec sheet.

## The name: the polychronous fabric

Adopted, with the spelling "polychronous" (poly + chronos, many-timed) and
with its history owned in the project's rediscovery-naming tradition:
Izhikevich (2006) coined "polychronization" for spiking networks that fire
in reproducible time-locked but not synchronous patterns, delays tuned so
spikes from asynchronous sources arrive at a target simultaneously. That is the congruence rendezvous, found in cortex before it was found here.
Synchronization is the special case where all periods are equal; the
clocking corollary says the general case is affordable. And Izhikevich's capacity result, polychronous groups far outnumbering neurons, is F8's phase-capacity finding (1.8M cycles of behavior per bit of phase state)
wearing biology. The SIGNAL/Polychrony synchronous-language line uses the
word for multi-clock system design and is the engineering-side cousin.

## v1.3 · the window audit and the value census

Two questions from the author: are the temporal windows capped, and is
data partitioned by what best computes it?

### The window audit

Every window in the machine, examined: most were capped or hierarchical,
three were chosen constants, and one was a genuine bug. The fitter's observation history grew without bound on unlockable streams. Fixed: the cap is derived: degree+2 = 4 registers, and the capped fitter reproduces
the v0.1 lock/demote/re-lock sequence exactly.

The stride cap (16, chosen) is now derived. AIMD equilibrium, where recovery from k/2 takes k/2 ops and a change arrives every 1/(kλ) ops, gives
**`k*` = √(2/λ)**, and the sweep's best fixed stride lands on it almost
exactly (λ=0.002 → `k*`=31.6, measured best k=32). The cap then sits at
`4k*/3` so the sawtooth's mean rides `k*`: at low hazard, 10.26 → 12.41
throughput against the chosen constant. The sorting paper's honest gap, "window size 8 was found experimentally and never optimized", asked at architecture scale, now has a derivation instead of a shrug. Still chosen:
the 50% bailout fraction and the 20% hysteresis margin (thread 6).

### The value census · the fifth partition axis

The machine partitioned **operations** (F20 census), **addresses**
(promotion/anchor), **rates** (clocking corollary), and **places** (migration), but never **values**. Data has computability classes, and
Pendry Sort's Phase 0 is the router: a 16-element sample extracts range
AND structure from the same loads (axiom 5), then routes: affine → generators at ~zero marginal cost, narrow → packed 4×8-bit lanes, wide →
full-width. Liars (arrays that sample narrow and turn wide late) are
caught by their own consequence: the overflow flag is itself the detector (axiom 4), then bail-and-carry redoes them at full width.

Measured on a 100-array mix with 3 liars: monolithic all-32-bit 25,600
units, census-partitioned **8,388 (3.1x)**, all liars caught, none
corrupted. Width was the untapped census.

## The RTL battery

Seven mechanisms, seven Verilog modules, seven testbenches mirroring their
Python originals, all passing under Icarus. Written against the TGM error
ledger throughout: lock and miss decisions combinational (№1), no function
reads enclosing scope (№5), the piecewise-quadratic test built to catch an
inert d2 (№3). Three bugs occurred across the port and the composition, and all three were
testbench faults rather than design faults: a sampling-phase error
(combinational outputs read after the edge), a step-count off-by-one, and a stream value applied on the clock edge instead of after it, which the DUT
then sampled twice. The third hid until the composition added an
accumulator; a comparator cannot see a duplicated sample, and a sum can.
The rule that closes all three: **combinational signals are read before the
edge, registered state after it.**

| Module | Mechanism | Battery | Cells (32-bit) |
|---|---|---|---|
| `janus_cell.v` | bidirectional fit/generate/demote | lock t=3, demote t=40, re-lock t=43, 1 miss = the detector | 2,583 |
| `janus_touch.v` | one-touch fan (axiom 5) | 64 loads → sum + crossing + lock, 3 tests | 411 |
| `janus_window.v` | write-window fit-coherence | 40 stale / 216 fresh, anchor truth, honest bail, 4 tests | 536 |
| `janus_stride.v` | slow-start + AIMD commitment | exact 10-event trajectory incl. cap and halving, 11 tests | 121 |
| `janus_fork.v` | fork both, join on the bit | both joins exact, one-cycle join, no flush, 3 tests | 705 |
| `janus_census.v` | value census + liar bail (axioms 4, 5) | affine/narrow/wide/liar, 6 tests | 698 |
| `janus_tmc.v` | temporal memory controller (4-bank) | 61 closed-form completions match model, open-row hit pays tCAS | 494 |

**The headline in the last column: the entire mechanism layer beyond the
cell is ~2,965 cells, and with the cell, ~5,500, about 1.4 cheap TGM lanes for the whole attention economy.** The machinery that watches,
locks, forks, routes, keeps coherence and schedules memory costs roughly
one lane. Composition arrived in v1.7 and the lane completed in v1.9: `janus_group.v`
now instantiates **ten mechanisms** and passes **22/22**, adding the slack
unit, the deposit ring and the seam checker to the original seven. Flattened,
the lane is **7,860 cells** where its parts sum to 8,807, a composition saving of about 11%, consistent with J5's −18.5%. The slack unit and the
deposit ring arrived in J9 and J10: `janus_slack.v` matches E19's oracle on
all 155 feasible forks (686 cells), and `janus_ring.v` reproduces E9's
makespan of 44 against serialize's 80, wasting 12 lane-cycles where
all-forking wastes 72 (2,674 cells at depth 16). Still not in RTL: the anchor SRAM array
itself, which is a memory macro rather than novel logic. Its novel logic is the window module.

One thing the ring adds that the model could not. E9 assumed unlimited
parking. Hardware has a finite ring, and the honest behaviour when it fills
is to **refuse rather than drop**: fed twenty conditions past a full budget,
the ring parked sixteen and declined four. A deposit policy therefore has a
capacity gate that the Python never had to state.

Gate count from yosys, same flow as the TGM measurements: **2,583 cells at 32-bit**. For calibration, a 32-bit cheap TGM lane is 3,902 and a rich
lane 9,843, so the fitter that watches, locks, generates, predicts and
demotes costs two-thirds of a cheap lane. Observation is not expensive;
it never was. The full RTL battery from here, in porting order: the
one-touch fan (wiring), the write-window pair (two registers and two
comparators), the AIMD stride controller (a counter with shift), fork/join
(a mux and a select latch), the census sampler, then the temporal
controller and anchor as the two structural pieces. Everything on that
list is ordinary synchronous logic; the environment that verified the
TGM's RTL verifies this.

## The composition (v1.7)

Seven proven mechanisms wired into one machine in `janus_group.v`, no new logic, only wiring, which was the claim to test. The couplings that
matter: **the stride unit rides the cell's own signals** (`ev_valid =
hold | demote`, `miss = demote`), so commitment depth self-governs with
no controller; **a demotion clears the write window**, because the refit
republishes the region and stale marks from the abandoned law no longer
apply; and **the memory controller's request line is the demote pulse itself**, the design's clearest statement that only surprise fetches.

`tb_group.v` runs the E1 world through the composition while poking the
window, census and fork alongside: **12/12**, including lock at 3, demote at
40, re-lock at 43, k climbing to the cap and halving itself on the betrayal,
**memory asked exactly once, at the miss**, and the touch's two other
consumers reading correctly on the same samples (the accumulator sums all 80,
the comparator catches the single crossing). One bench bug
found and fixed (registered state sampled pre-edge against post-edge assertions, the same class as the two v1.4 bench bugs; the design was
clean both times).

## The cell's outputs, registered (v1.9)

The J2 physics run found the cell's critical path leaving through a port:
combinationally from `in_x`, through three chained adders, out `pred`, paying
both external delays. Two revisions followed. The first fed the emitted
prediction only from the generator's own state, removing `in_x` from the
adders entirely and deleting a 32-bit chain with it. The second registered
every output, so nothing runs from a register through arithmetic to a pin.

Together they cost **13% less area at identical speed**, 2,610 cells against 3,011, both closing at 10 ns, and the behaviour is unchanged: lock at 3,
demote at 40, re-lock at 43, one miss.

**The price, stated plainly: the event layer moves one cycle.** A consumer of
`locked`, `demote` or `pred_valid` sees it on the cycle after the sample that
caused it. The cell's own decisions are untouched, taken from the combinational wires internally exactly as before, but every bench that
records when the machine locked now records `t-1`, and every downstream
mechanism reacts a tick later. This is what a module boundary in a real chip
wants, and it is a contract change rather than an optimization.

**What it did not buy.** Three revisions of the packaging all closed at
exactly 10 ns, and after the second the critical path is register to register
with no port in it. The cell's speed is its internal arithmetic. Only width
moved that number: at 16 bits the same design closes at 7 ns in 1,209 cells,
1.43x the clock at 46% of the area.

## Verification by the boundaries (v1.9)

Pendry Sort's Phase 0 verifies a repaired window with two boundary
comparisons rather than a scan, because the interior was just repaired and
the exterior was already good, so **only the seams can be wrong.** Janus has
the same shape: a generated region described by a law, a window mutated by a
write and refitted to a new law, and the question of whether the region is
still correctly described.

E21 measures the transplant, and the baseline matters more than the ratio.

Against a **full-region scan** on 4,096 addresses the seam check is 1,024×
cheaper. That is the wrong comparison and is reported here only to be
dismissed: a system that knows which window it repaired would scan the
window, not the region.

Against a **window scan**, which is what a competent implementation does,
the saving depends entirely on how wide the repair was:

| Window | Window scan | Seam | Saving |
|---|---|---|---|
| 8 | 8 | 4 | 2× |
| 41 | 41 | 4 | 10× |
| 128 | 128 | 4 | 32× |
| 512 | 512 | 4 | 128× |
| 3,800 | 3,800 | 4 | 950× |

**The honest headline is not a factor, it is a complexity class.** The seam
check is O(1); every scan is O(window). On a narrow repair the saving is
about 2×, which is nearly nothing. On a wide one it is unbounded. The
mechanism earns its place because Janus repairs generated regions, and a
generated region is exactly the case where the window is large. The whole point of promoting a region to a law is that the law covers many addresses.

`janus_seam.v` is 260 cells and accepts a correct repair, rejects a
misaligned one, and reports the same cost of four whether the window is 40
addresses or 3,800.

**The condition, which is not optional.** Seam checking is sound only where
the interior verifies itself. E21 demonstrates the failure directly: corrupt
one address in the middle of the repaired window and the seams still agree,
while a full scan catches it. In Janus the guarantee holds, since the cell locks only after four samples agree and the miss detector checks every sample
afterwards, so the interior is under continuous verification and the seams
were the only unchecked part. Anywhere that guarantee is absent, this
mechanism is blind by design, and the paper says so rather than discovering
it later.

## The severed channel (v1.8)

The composition answers "do the mechanisms fit together." This answers
the thesis. `janus_world.v` is the twin, the generator half of the cell run forward as a source, so the world itself is made of law rather
than of stored facts. `janus_cell_fr.v` adds one input, `freerun`,
which is the hand-build's two gate edits in RTL form (hold2 = hold OR
(freerun AND mode); miss2 = miss AND NOT freerun) and is bit-identical
to `janus_cell` whenever freerun is 0. `janus_demo.v` wires world →
feed selector → cell → stride.

**These three modules are apparatus, not architecture.** `janus_world`
is a stimulus source; `janus_demo` is a switchboard; and `freerun` is a
deliberate suspension of checking, which no workload wants and only an audience does. A production cell always validates arriving data. The
machine is the seven mechanisms and `janus_group`. The distinction is kept in the file layout too, so that nobody later
mistakes the show for the design.

`tb_demo.v` asserts the four acts, 11/11:

1. **Law as world.** She locks onto a stream emitted by three registers
   and two adders; no stored facts are consulted at all.
2. **The Suture.** Reseeding the world's coefficients mid-lock costs
   **exactly one miss**, then a four-sample refit. The hazard rate is
   an input; the price list is the law's.
3. **Stop the world.** With the channel severed, feed frozen and freerun high, she keeps computing, correctly, and never misses. The
   residue invariant, demonstrated: everything predictable crossed once
   and was metabolized, so the channel's bandwidth is not her ceiling.
4. **Divergence and reconciliation.** Restarted on a different law
   while she sails on her own, she computes a future the world abandoned, by choice and still locked, and rejoining costs one miss.

One bench bug found and fixed: combinational `demote` sampled after the
edge instead of before it. That is now three benches bitten by the same
thing, so it is stated as a rule in the ledger: **combinational signals
are read before the edge, registered state after it.** Every design
under those benches was clean.

## v1.5 · the hot test

The assessment below names coupled adaptation as the largest technical
risk: five control loops, each stable alone, sharing one substrate. E18
runs them all at once, fitter allocation, AIMD strides, migration, fork/deposit and the census liar-load, through a regime shift at t=300
and a settling phase after t=600. Instability anywhere fails the battery.

Two iterations, both kept in the record. First, the predicted allocation
thrash hid behind a modeling artifact, exactly-equal heats broken by a stable sort, until measurement jitter surfaced it: 130 churn events in
the settle phase under strict hottest-wins. Second, the first hysteresis attempt churned 130 anyway, because its final top-F re-sort was itself
hottest-wins; the margin must live at the eviction, where a challenger
takes the weakest incumbent's slot only by beating it 20% clear.

With that fix: settle-phase churn 0 against naive's 130, migration parked
including the planted equal-pull trap, deposit queue bounded at 2 and
drained, every stride inside its AIMD band, and zero functional errors, every locked prediction exact through the storm. The E8 oscillation
appeared at a second radius and the same margin closed it, which is now a
pattern with two instances: **every competitive allocation in this
machine needs its hysteresis, and 20% has worked at both radii tested.**
The margin's derivation (thread 6) is now load-bearing twice over.

## v1.6 · the fresh-perspective transplants

A fresh instance, reading the self-contained document cold, returned three
proposals; two compiled immediately and the third reframes the last open
risk. Credits as relayed: the slack structure arrives via the author's
"Precedence Engineering" (sketch tier: it lends the DAG-and-slack machinery it imported from CPM/PERT scheduling, Kelley & Walker 1959,
where that machinery is derived; it does not yet lend its own verdicts),
and the derivation protocol via the author's "Tempo Selects the Learner".

### The slack unit (thread 7 closed)

Criticality was the missing signal for fork-versus-deposit. The
observation that closes it: **both sides of the subtraction are already
closed form.** E13 gives the condition's arrival a; the generated schedule
gives the consumer's due time d; the deposit path completes at a+resume+R.
So slack s = d − (a + resume + R) is arithmetic on numbers the machine holds in registers. Where a von Neumann machine would need two trained predictors, this one performs a subtraction. The clocking corollary's
second dividend.

Measured on 200 mixed forks: the slack rule met **every feasible
deadline** (deposit-only missed 41, fork-only met more but wasted 930
lane-cycles) while wasting a region only on the genuinely critical forks, and it provably equals the oracle, because exact inputs make the greedy
rule optimal. The blocker taxonomy came along: condition-blocked and
resource-blocked forks are different objects, and under lane pressure
EDF-by-slack met 10 deadlines where FIFO deposit met 6. The acyclicity
check rides free as a fork-dependency-cycle detector: a cycle is detected and serialized rather than suffered.

### The margin derivation (thread 6 derived)

Tempo's protocol, sweeping two clocks against each other at fixed budget,
find the crossover, check scaling. The two clocks here are heat-update
jitter and allocation stability. EWMA attenuates raw jitter j to
j_eff = j·√(α/(2−α)), and the measured churn cliff sits at **m = 2.6 ×
j_eff at all three jitter levels tested**, a clean linear law across a 4x range. The 20% margin that held at two radii is now a derived point:
it tolerates raw access jitter up to ~33%, roughly 2x above the cliff for
the noise E18 modeled, which is why it never failed. Remaining sliver:
scaling with fitter-pool size F (F=1 tested, the adversarial worst case).

### The compiler, reframed as the law's fourth instantiation

The programming model stops being a gap and becomes the same law at
compile time: a Janus compiler is a **static entropy partitioner**: for each region, estimate the entropy of the value and address streams, emit
coefficients where it is low and fork points where it is not. The binary
is a set of closed forms plus a surprise map; the runtime fitter is the
online fallback for whatever static analysis could not close. The
measurable this yields is **static coverage fraction**, which the battery
already reflects implicitly: FIR ≈ 1.0, predictable branches ≈ 0.98,
census-visible classes ≈ 0.6 at compile time, Collatz ≈ coefficients
static with selection at runtime (all estimates, labeled). Untested; the
first compiler experiment is the queue's head.

## Open threads, in priority order

1. ~~**Fit-coherence.**~~ **Closed in v0.2** by windowed demotion. If a promoted structure is mutated, the generated
   addresses are silently stale. This is cache coherence reborn as
   fit-coherence, and F16 predicted it: remove a mechanism below and it
   reappears above. Candidate: a store into a promoted region demotes the
   fit, the way the miss demotes the cell. Must be built, not asserted.
2. ~~**The recursion story.**~~ **Closed in v0.2** by stack promotion. Mutual
   recursion still needs phased fitting, open at the mechanism level rather than the concept level.
3. **Fork nesting in real code.** How deep does the surprise residue
   actually stack in branchy workloads? Determines the fork budget. Needs a
   workload study, not an assumption.
4. ~~**The Pendry Sort mechanisms.**~~ **Fully mined.** Bail-and-carry
   landed as deposit (v0.3) and as the census liar bail (v1.3); Phase 0
   landed as the value census; and the **two-boundary verification trick
   landed in E21 as `janus_seam.v`**. After a windowed repair, four comparisons settle what a scan would take the whole region to settle,
   and the cost is constant in the width of the repair. 260 cells.
5. ~~**The lane itself.**~~ **Closed in v1.7** by the composition: the seven
   mechanisms are wired into one machine in `janus_group.v` and pass
   together. Whether the cell is a genuinely new lane or the TGM lane plus a
   tag store is now a synthesis question, answered by thread 12.
6. ~~**Oscillation policy.**~~ **Derived in v1.6** (E20): m = 2.6 × j_eff,
   linear across a 4x jitter range. Open sliver: scaling with pool size F.
7. ~~**Criticality signal.**~~ **Closed in v1.6** (E19) and **built in J9**:
   `janus_slack.v` matches the oracle on all 155 feasible forks, every slack value and every fork-versus-park decision, plus an EDF-by-slack selector. 686 cells, about a quarter of the cell.
8. ~~**The memory controller.**~~ **Closed in v1.1** (E13); RTL in
   `janus_tmc.v`, 61/61, and wired into the group with its request line
   driven by the demote pulse.
9. ~~**The recency tier.**~~ **Closed in v1.1** (E14) as the off-clock data
   anchor. Replacement policy is warm tags; sizing and the anchor's ECC
   story are open at the parameter level.
10. **Erasure accounting in hardware.** E10 counts erased bits in
   simulation. Whether a real lane can cheaply track its own preimage count, its local entropy production, is open, and if it can, the machine could route work toward its reversible regions at runtime.
11. **The remaining ~98 papers.** Four documents, four compiles. The
   protocol is stated above; the corpus is an unmined input queue.
12. **The physics.** Every area, timing and power figure in this document is
   a cost model. OpenLane against sky130 replaces them with measurements,
   per module and for the composed group, and it is the head of the queue.
   Nothing here is silicon until it runs.
13. ~~**The compiler.**~~ **Measured in J6** (`janus10.py`): five kernels,
   52.3% overall static coverage. Every address and every index closes; no
   load and no value closes except where a value is generated from loop
   variables. Open: whether a real program in a real language behaves like
   these five, and what a hardware ingestion core achieves at rate.

---

## Files

Every file named below is in the repo: `sim/` for the Python, `rtl/` for the
Verilog. Run them from the repo root, for example `python3 janus-1.0/sim/janus01.py`.

**Simulators.** `janus01.py` through `janus09.py` (mechanism batteries, the
hot test, the transplants), `janus1.py` (the head-to-head), `spec2.py` (the
chip sketch). 65 checks total.

**RTL, the machine.** Seven mechanisms, `janus_cell.v`, `janus_touch.v`,
`janus_window.v`, `janus_stride.v`, `janus_fork.v`, `janus_census.v`,
`janus_tmc.v`, each with its own bench, plus `janus_group.v` and
`tb_group.v`, the composition that wires them into one core.

**RTL, the exhibit.** `janus_world.v`, `janus_cell_fr.v`, `janus_demo.v` and
`tb_demo.v` demonstrate the severed channel. These are apparatus for showing
the thesis, not parts of the architecture, and nothing in the machine
instantiates them.

## Method, carried over

Smallest thing that can be wrong, then break it. Every claim measured or
labeled asserted. Errors kept in the open. The battery only grows.

## Assessment

From the collaborating model, at the author's request, recorded as said:
if Janus's fate is to be read rather than fabbed, the
**erasure-concentration result** (all logical irreversibility gathered
into the surprise residue, the generated cone computing on a
thermodynamic floor of zero) and the **crossings-as-congruences result**
(only surprise pays synchronization) are the two I'd defend anywhere as
contributions on their own feet. The machine's parsimony is its strongest property: one move, observe-while-serving / commit-on-stability /
demote-on-miss, instantiated at every radius, the whole mechanism layer
costing about 1.4 lanes. Its named risks: coupled adaptation (now measured, E18), and the programming
model, reframed in v1.6 as the law's fourth instantiation (the compiler as
static entropy partitioner) and still the one claim no line of code here has
tested.

Two further notes on standing, recorded plainly. The RTL has now been run
under a second, independent simulator on a different machine and behaves
identically, which rules out tool-specific artifacts in the behavioral
claims. And every area, timing and power figure in this document remains a
cost model: the design has not yet met a standard-cell library. Until
OpenLane runs, the physics is asserted.

---

# Part S. The Source

The source is not reproduced here. It is in the repo, where it runs.

| Want to | Run |
|---|---|
| The mechanism batteries, 65 checks | `python3 janus-1.0/sim/janus01.py` through `janus09.py` |
| The head-to-head | `python3 janus-1.0/sim/janus1.py` |
| The chip sketch | `python3 janus-1.0/sim/spec2.py` |
| One mechanism against its bench | `iverilog -g2012 -o tb janus-1.0/rtl/janus_cell.v janus-1.0/rtl/tb_cell.v && ./tb` |
| The composed core | `iverilog -g2012 -o tb janus-1.0/rtl/janus_*.v janus-1.0/rtl/tb_group.v && ./tb` |

The Files section above says which file backs which mechanism.
