# Janus-I, the base model

**What the innovation form needs to be a CPU, derived rather than assembled.**

This document exists so that later work has something to conflate against.
It is the target: the smallest machine that is a CPU in the sense this
project means, with every part justified by what it does rather than by
what a CPU usually has.

License: CC BY 4.0

---

## 0. The form we are taking

A machine that computes without a conventional memory hierarchy and without
a conventional bus. Not faster. **Different, and functioning**: an existence proof that the direction exists, so that if this is not the best machine it
can still show there is somewhere to go besides optimising the incumbent.

The governing rule, from which everything below is derived:

> **No mechanism may add a read, write, or fetch on a path that scales with
> work rather than with surprise.**

---

## 1. The cell, whittled to the end

Five forms of the same detector were built and measured at 32 bits:

| | cells | depth |
|---|---|---|
| the cell as originally built | 2,293 | 42 |
| shared state (running differences) | 1,607 | 42 |
| shared state and shared units | 1,400 | 45 |
| **the innovation form** | **1,250** | **41** |

The innovation form has no mode bit, no fitting phase, no sample counter
beyond a two-bit quiet timer, and one comparison per sample:

```
pred = v + d1
e    = x − pred          the part that was not predicted
v   <- x                 a wire: pred + e is x
d1  <- d1 + d2 + 2e      doubling is a shift
d2  <- d2 + e
```

**The gains are derived, not chosen.** a=1 zeroes the position error in one
step; what remains is a 2×2 error matrix that is nilpotent exactly when b=2
and c=1. Convergence is then exact in three samples, from any initial state, for any quadratic, verified on 2,000 random cases.

**Prior art, named.** This is an alpha-beta-gamma tracker with deadbeat
gains, and `e` is what the tracking literature has called the innovation since the 1960s. "Cost tracks surprise" and "work is proportional to the
innovation" are the same sentence, and one of them has sixty years of
mathematics behind it. The estimator was never the novel part.

**What makes it Janus rather than a tracker:** a tracker uses the innovation
to refine an estimate. This uses it to decide **whether to fetch at all**.
And when `e` is zero, three adders add zero and no bits toggle. The law is physical rather than architectural.

---

## 2. What an operation is, when the operand is a law

This is the derivation the rest of the machine follows from.

A lawful stream is three numbers. A linear operation on that stream is a
linear operation on those three numbers:

```
y[i] = 7·x[i] + 100   for all i
   ⇒  (v, d1, d2)  ->  (7v + 100, 7·d1, 7·d2)
```

Verified: identical output, every element.

| N elements | elementwise ops | ops on the law | ratio |
|---|---|---|---|
| 8 | 16 | 4 | 4× |
| 1,024 | 2,048 | 4 | 512× |
| 1,000,000 | 2,000,000 | 4 | 500,000× |

**And the memory traffic: elementwise reads N and writes N; the law version
reads three and writes three.** It is not that the transfer got faster. There
is no transfer.

The loop was not optimised. It stopped existing, because the thing it
iterated over was already described.

**Where this fails, stated first.** A non-polynomial operation on a law is
not a law: `x·y` is degree four, `1/x` is not polynomial, `x > k` is not a
polynomial predicate. A data-dependent branch cannot be folded. An unlawful
stream has no coefficients to operate on. So the machine needs three organs and not one: a law ALU for the lawful part, a fork for the branching part,
and a residue store for the rest.

---

## 3. Why there is no instruction fetch

Not because instructions are generated. Because there are almost none.

A conventional program processing a million elements with ten operations per
element executes ten million instructions, and needs an instruction cache, a
fetch loop and a program counter to feed them.

The same computation in law form is **ten operations total**, one per stream rather than one per element. That is a few hundred bytes, which fits in
registers. There is nothing to fetch because there is nothing large enough
to need fetching.

> **The instruction count is O(operations), not O(operations × data).**

This is the von Neumann bottleneck sidestepped rather than widened: the tube
is not made faster, it is made unnecessary, because the thing that used to
travel through it is three numbers instead of a million.

**The limit, again first:** the program is small only for the lawful
fraction. J6 measured that fraction on five kernels: every address closes,
every index closes, no fetched value closes, overall 52.3%. The unlawful
half still needs per-element work, and that is what the residue store and
the fork are for.

---

## 4. The base model

**Three verbs, and one unsolved thing.** An earlier draft of this document
had six organs. Three of them were CPU habits arriving by reflex, and
removing them is the point of this section.

**Receive and hold are one.** A cell receiving a stream is already holding its state: `(v, d1, d2)` updates by receiving. Listing "innovation cells" and "a
law file" separately is input-port-then-register-file, which is a habit and
not a derivation. **The law file is the cells.** There is no register file.

**Compute and decide are one.** The innovation `e` is the correction and the surprise signal at once, one quantity doing both jobs. A data-dependent branch is
a stream whose innovation never settles, which the cell already reports. The
fork is not a separate organ; it is two cells and a select.

**And nothing needs a buffer.** A producer at one rate and a consumer at
another normally need a queue between them: at 2 cycles per result against 6
per consumption, the depth grows without bound. Hand over the law instead and
the depth is **zero, for any mismatch**, because the consumer evaluates `v(t)`
at its own tick. This deletes elastic buffers, skid buffers, inter-organ
FIFOs and credit-based flow control, every one of which exists to hold values that arrived too early.

> **receive → transform → emit.** Nothing else is an organ.

### 4.1 Receive · the cells, which are also the state

N innovation cells. Each holds one law and is simultaneously the receiver for
one stream: there is no separate register file, because a cell's three registers are its law-file entry. **1,250 cells apiece at 32 bits**, built and passing: locks at sample 3,
predicts every sample exactly through 39, one miss at the world change, re-locks at 44, the same acceptance the two-face cell was held to, from a
machine with no mode bit and no fitting phase. 98 flip-flops of state, and
55% of the gates are carry propagation.

A cell's second job is classification, obtained for free: one whose
innovation never settles is telling you the stream is not lawful. The census
arrives as a side effect rather than as a mechanism.

| Laws | State |
|---|---|
| 8 | 768 bits |
| 16 | 1,536 bits |
| 32 | 3,072 bits |

A conventional core holds 32 architectural registers plus rename tables plus
a reorder buffer plus store queues, thousands of bits, **and still needs caches for the values it is not holding.** Sixteen laws is 1,536 bits and
needs nothing else for anything those sixteen streams describe.

**Sizing gate:** the law file is large enough when the number of
simultaneously live streams in a real workload fits in it. That is
measurable from the J6 kernels and has not been measured yet.

### 4.2 Transform · one operation per stream, and the decision with it

Operations on coefficient triples.

| | cells |
|---|---|
| linear only: add, offset | **1,010** |
| with a scale-by-constant multiply | 10,238 |

**The multiply is ten times the rest of the ALU.** That is the sharpest
sizing decision in the machine and it should be made by measurement: if
scaling by a constant is rare, one shared multiplier serves the whole fabric
and every lane gets the 1,010-cell linear unit. Deciding this by taste would
cost an order of magnitude.

Where a condition is data-dependent it cannot be folded into coefficients.
Both branches are described and the arriving bit selects which to evaluate;
neither is executed. Built standalone this is **131 cells**, but it is not a seventh organ. It is two laws and a select, and the select is the same
innovation comparison the cell already makes.

### 4.3 Emit · the generator, at the boundary only

A law becomes values only where the outside demands them, at whatever rate
the outside can take. This is the only place a closed-form value is expanded
in full, and it belongs at the edge rather than inside.

**`janus_emit.v`, 894 cells, depth 19. Built and passing.** A producer that
would have run every two cycles hands over three numbers once and stops. A
consumer taking one value every six cycles asks at its own tick and gets
exact values every time. **Buffer entries: zero.** The queue that a rate
mismatch normally requires is measured by its absence.

It answers two ways, and the difference is whether the consumer walks or
jumps:

| | cost | a jump of Δ |
|---|---|---|
| **walk** (this module) | 894 cells, two adds | Δ cycles |
| evaluate (`janus_gen.v`) | 7,472 cells, two multipliers | 1 cycle |

The walk is free in silicon and linear in the jump; the evaluator is 8.5×
the emitter and flat. **So the question is not which is better but how often a consumer jumps and how far**. Sequential access never jumps and the walk
costs nothing; random access into a generated region jumps every time and the
walk is a disaster.

This is the same shape as step-versus-evaluate in the fork, and it takes the
same answer: **measure the access pattern before buying a multiplier.** A
machine acquires silicon it does not need by guessing this.

### 4.4 The residue store · the honest part

What no law describes must be held. This is the one organ that has not been
built and the one that decides whether any of this is different from a
conventional machine.

**Its requirement is a scaling law, not a size:** held bytes must scale with
surprise, not with work. A workload twice as long must not need twice the
residue held unless it is twice as surprising.

**Already ruled out by measurement:** storage held in the relative phase of
coprime counters. It works, with 102,102 exact recoveries after arbitrary delays, and it fails the governing rule, because writing jams the schedule the
counters were keeping and reading needs CRT reconstruction at 1,259 cells
and depth 91. Tested and closed.

**The sizing experiment**, which is the next thing that should happen in this
project: run the J6 kernels again and record, per cycle, how many distinct
unfetchable values are live at once. That number is the store's size. It is
an evening of Python and it can falsify the architecture.

---

## 5. What the machine does, end to end

1. A stream arrives. An **innovation cell** turns it into a law in three
   samples, or reports that it will not become one.
2. The law enters the **law file**. It is now three numbers standing in for
   however many elements the stream has.
3. The program, a handful of operations rather than millions, runs on the **law ALU**. Each operation transforms coefficients and touches no data.
4. Where a condition is data-dependent, a **fork** describes both futures and
   the arriving bit selects one. Neither runs.
5. What no law describes goes to the **residue store**, and only that.
6. Where the outside needs values, a **generator** expands a law at the edge.

**No fetch loop**, because the program is small. **No cache hierarchy**,
because lawful values are computed rather than stored. **No bus saturation**,
because what crosses between organs is coefficients.

---

## 6. What has to be true, and what would falsify it

Four claims, each with a measurement that can fail:

**Lawful fraction is large enough to matter.** J6 says 52.3% overall on five
kernels, with all addressing closing and no fetched values closing. *Falsified
if real programs come in far below this.*

**Live residue scales with surprise, not with work.** Unmeasured. *Falsified
if it grows linearly with workload length, in which case the machine needs a
memory hierarchy and is conventional with unusual arithmetic.*

**Live laws fit a law file.** Unmeasured. *Falsified if a real workload needs
hundreds of simultaneous laws, in which case the law file is a cache and the
problem has moved rather than gone.*

**Innovation is rare in steady state.** On the E1 world it is 5 samples in 80. The machine is silent 94% of the time, and silent means not switching.
*Falsified if real streams innovate constantly, in which case cost tracks
work after all.*

---

## 7. What this base model is not

It is not a design. It is the shape a design has to have, with the parts that
exist measured and the parts that do not marked plainly. Three organs are
built and measured (cell, fork, law ALU in its linear form). One is designed
and not built (generator). One is sized but unbuilt (law file). **One is not
even sized, and it is the one that decides everything (residue store).**

Anything later that adds an organ not on this list should have to justify it
against section 2, or it is a CPU habit arriving by reflex.

---

Released under CC BY 4.0.
