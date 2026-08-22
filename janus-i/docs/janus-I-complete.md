# Janus-I, complete

**An architecture derived by removing things, measured, and closed.**

This supersedes `janus-I-findings.md`, `janus-E23-live-residue.md` and
`janus-E24-E26-laws-and-innovation.md`. It is the whole line, end to end,
including the framing error found at the end of it.

Work carried out 2026-08-18 and 2026-08-19. Environment: Icarus Verilog,
Yosys 0.52, OpenLane 2 via Nix, sky130 PDK, WSL2 Ubuntu. Every number below
was produced by a tool with no stake in the answer.

License: CC BY 4.0

---

## Summary

Janus 1.0 was a working lane: ten mechanisms, 7,471 cells, 100 MHz on
sky130, DRC/LVS/antenna clean. This line took that lane apart and asked, at
each step, whether the step was doing something the architecture required or
something a CPU usually has.

Six organs became three. The cell got 45% smaller and 11% faster. Buffers
between units turned out to be unnecessary rather than merely reducible. All
four falsification conditions were measured and none of them falsified the architecture. One of them refined its founding law.

Then a real program was tested, and the line's most important result was a
correction to its own framing.

| | cells | Fmax | die area |
|---|---|---|---|
| **receive** `janus_innov.v` | 1,250 | 111 MHz | 36,296 µm² |
| **transform** `law_alu.v` | 1,010 | 111 MHz | pad-limited |
| **emit** `janus_emit.v` | 894 | 111 MHz | 32,411 µm² |
| a minimal lane | **3,154** | 111 MHz | |
| (Janus 1.0's cell alone) | 2,293 | 100 MHz | |

---

## 1. The cell, whittled

Five forms of the same detector, built and measured at 32 bits. Each watches
a stream, decides whether it obeys a quadratic law, and reports when it stops.

| | cells | depth |
|---|---|---|
| the cell as originally built | 2,293 | 42 |
| shared state (running differences) | 1,607 | 42 |
| shared state and shared units | 1,400 | 45 |
| **the innovation form** | **1,250** | **41** |

**Where the waste was.** The original kept both three history samples and three generator coefficients. Those are the same three numbers, a value and a first difference and a second difference, and keeping both is the founding principle
("observer and actor at the same time") implemented as two machines with two
sets of registers. Removing the copy gave back 30% at no cost in depth.

**Where sharing did not pay.** Muxing one add/sub unit between the faces
saved a further 13% and cost **three levels of depth**, because an 8-bit mux
costs about what an 8-bit adder costs. "Sharing only pays when the shared thing is much larger than the selector."

---

## 2. The innovation form

The two-face cell alternates: fit until the law is known, then generate until
it breaks. That needs a mode bit, a sample counter, two comparators and two data paths, and it is not what "observer and actor at the same time" says.

This one only ever generates:

```
pred = v + d1
e    = x − pred          the part that was not predicted
v   <- x                 a wire, because pred + e is x
d1  <- d1 + d2 + 2e      doubling is a shift
d2  <- d2 + e
```

**The gains are derived, not chosen.** a=1 zeroes the position error in one
step; what remains is a 2×2 error matrix, nilpotent exactly when b=2 and c=1.
Convergence is then exact in three samples, from any initial state, for any quadratic. 2,000 random cases, all exact.

**Acceptance, the same one the two-face cell was held to:** locks at sample 3,
predicts every sample exactly through 39, one miss at the world change at 40,
re-locks at 44.

**Prior art, named.** An alpha-beta-gamma tracker with deadbeat gains, and `e`
is what that literature has called the innovation since the 1960s. "Cost
tracks surprise" and "work is proportional to the innovation" are the same
sentence, and one of them has sixty years of mathematics behind it. **The
estimator was never the novel part.** A tracker uses the innovation to refine
an estimate; this uses it to decide whether to fetch at all.

**And the law becomes physical.** When `e` is zero, three adders add zero and
no bits toggle.

---

## 3. What an operation is, when the operand is a law

A lawful stream is three numbers, and a linear operation on the stream is the
same operation on those three numbers. Verified elementwise in Verilog for
add, offset and negate:

| N elements | elementwise ops | ops on the law |
|---|---|---|
| 8 | 16 | 4 |
| 1,024 | 2,048 | 4 |
| 1,000,000 | 2,000,000 | 4 |

Memory traffic: elementwise reads N and writes N; the law version reads three
and writes three. **It is not that the transfer got faster. There is no
transfer.**

**Which is why there is no instruction fetch**, not because instructions are generated, but because there are almost none. Ten operations per element over
a million elements is ten million instructions conventionally and **ten** in
law form.

> The instruction count is O(operations), not O(operations × data).

---

## 4. Three verbs, and the organs that turned out not to exist

An earlier draft had six organs. Three were CPU habits.

**Receive and hold are one.** A cell receiving a stream is already holding its state. **The law file is the cells.**

**Compute and decide are one.** The innovation is the correction and the
surprise signal at once. A data-dependent branch is a stream whose innovation
never settles, which the cell already reports.

**And nothing needs a buffer.** A producer at 2 cycles per result feeding a
consumer at 6 normally needs a queue: measured, the depth reached 120 entries
in 360 cycles and was still growing. Hand over the law instead and the depth
is **zero, for any mismatch.** That deletes elastic buffers, skid buffers,
inter-organ FIFOs and credit-based flow control.

> **receive → transform → emit.** Nothing else is an organ.

**The three, measured.** Receive: 1,250 cells, 196 flip-flops, depth 41,
closes at 9 ns, 36,296 µm², 13.0 mW. Transform: 1,010 cells without a multiply. With one it is 10,238, ten times the rest of the ALU, so one
shared multiplier for a fabric is defensible and one per lane is not. Emit:
894 cells, depth 19, delivers at the consumer's rate with zero buffer, and
reaches an arbitrary time by walking rather than multiplying.

---

## 5. The four falsification conditions

### E23 · live residue

| Kernel | N=64 | N=4096 | |
|---|---|---|---|
| FIR, 8 taps | 8 | **8** | flat |
| stencil, radius 3 | 7 | **7** | flat |
| merge, streaming heads | 3 | **3** | flat |
| histogram, 64 bins | 2 | **65** | bounded by bins |
| transpose / reverse, as issued | 64 | **4,096** | linear |
| transpose / reverse, consumer seeks | 1 | **1** | flat |
| sort a lawful stream | 2 | **2** | flat |
| sort a lawful trend + noise ±500 | 3 | **3** | flat |
| sort genuinely unlawful data | 64 | **4,096** | linear |

> **Live residue is the working set of the recurrence, not the size of the
> data.**

Transpose and reverse are not storage problems. They change the order, and an order is a law. They cost storage only because the producer insisted on
emitting in its own order. The storage trades for jumps: reverse's mean jump
is 1 (a bidirectional walker suffices), transpose's is 61 (**permutation work
requires the evaluator; streaming work does not**).

Sort moved too. A quadratic is monotone either side of its vertex, so its
sorted order is two monotone runs and their split point, functions of `d1` and `d2` rather than of any value. It survives noise: ±5,000 residual still holds
four values at N=4,096.

**The bound was not beaten; it was charged correctly.** An earlier draft said
"N values' worth of information", which assumed independence, the exact assumption this architecture rejects. The requirement is **H(sequence)**.

### E24 · live laws

| Workload at N=16,384 | instances | distinct | **held** |
|---|---|---|---|
| nested loop | 256 | 256 | **2** |
| tiled traversal | 1,024 | 1,024 | **2** |
| constant string | 4,499 | 42 | **42** |
| random | 256 | 256 | **256** |

A tiled traversal reads as 1,024 laws and holds two, because a nested loop's
inner coefficients are themselves polynomial in the outer index. **This
recursion works where the residual cascade failed**, and the difference is
stateable: loop coefficients are polynomial, a sinusoid's residual is not.

### E25 · the innovation rate

**Rate is the wrong metric.** A quadratic with ±3 dither surprises on 95.2%
of samples and is nearly free. **Cost is rate × width**, the entropy rate of what the law missed:

| Stream | rate | width | **bits/sample** | vs raw |
|---|---|---|---|---|
| exact quadratic | 0.0% | 0.0b | **0.00** | 0% |
| nested loop indices | 4.7% | 10.6b | **0.49** | 3.1% |
| sinusoid | 71.5% | 2.0b | **1.43** | 10% |
| quadratic + noise ±3 | 95.2% | 4.6b | **4.42** | 18.5% |
| english text bytes | 100% | 8.0b | **8.04** | **124%** |
| uniform random | 100% | 21.8b | **21.76** | **109%** |

> "Cost tracks surprise" is about how much, not how often.

**And the last two rows name a failure mode.** Text and random data cost more than raw: a wrong prediction makes the residual wider than the value it
replaced. **The machine must be able to give up**, and the threshold is now a number: stop fitting when cost per sample exceeds raw width.

Three further readings come free from the same subtraction: the width sizes
the residue store per stream while running; the sign says which way the world
moved; the sign pattern separates a law that is merely offset from one that
is structurally wrong.

### E26 · a real program

Python standard-library routines, instrumented. **Read as issued, every one
is worse than not fitting:**

| Workload | basis | cost/sample | vs raw |
|---|---|---|---|
| bisect.insort | index stream | 11.42b | **102%** |
| matrix multiply | address stream | 11.95b | **119%** |
| JSON document | byte stream | 8.40b | **128%** |
| linked list walk | as allocated | 13.81b | **115%** |
| JSON document | id field values | **0.00b** | 0% |
| linked list walk | after compaction | **0.00b** | 0% |

Same data, different basis, and the difference is everything. Compaction
turns 13.81 bits a sample into zero.

**And the matrix multiply was two laws braided:**

| | cost/sample | vs raw |
|---|---|---|
| interleaved, as issued | 11.95b | 119% |
| A's addresses alone | **0.55b** | 5.5% |
| B's addresses alone | **1.03b** | 10.3% |

---

## 6. The separator

**S1 · what it must detect.** A braid announces itself in the sign agreement
of the innovation, at the braid's period:

| stream | p2 | p3 | verdict |
|---|---|---|---|
| braided, period 2 | **0.94** | 0.08 | braid of 2 |
| braided, period 3 | 0.33 | **1.00** | braid of 3 |
| one law change | 0.00 | 0.00 | genuine surprise |
| genuinely random | 0.59 | 0.49 | no period |

Bounded: 16 lags, a 64-sample window, both constants. Cost: a shift register of sign bits and an XNOR per lag, about 150 cells.

**S2 · built to its bar.** Told nothing about the loop structure, the
separator found period 2 and took matrix multiply from **119.5% of raw to
7.9%**, against a bar of 10%. A three-way braid recovered to **exactly zero**.

The clause that makes it safe: **keep the split only if it paid.** A separator
that always splits turns one law into `p` worse ones. This one split twice out
of seven cases and declined five times.

**S3 · E26 re-run with it in front.**

| workload | was | now | verdict |
|---|---|---|---|
| matrix multiply | 119.5% | **7.9%** | separated |
| bisect.insort | 101.9% | 101.9% | declined |
| json bytes | 128.1% | 128.1% | declined |
| linked list scattered | 115.4% | 115.4% | declined |

**One of four.** The separator fired once and declined five times, and every decline was correct. It invented structure nowhere.

**The stated bar was malformed** ("the four rows drop below 100% and bisect stays honestly above", and bisect is one of the four), and that error is
recorded rather than quietly rewritten. **The honest result: the separator
repairs braided streams and nothing else.**

---

## 7. The framing error, which is the line's most important finding

Three of the four foreign-program failures are not braids. JSON needs to
arrive as fields rather than bytes. The linked list needs to arrive compacted.
Bisect is data-dependent and no separation touches it.

**And the braid itself is an artifact.** Matrix multiplication does not
interleave two address streams. A von Neumann core does, because it has one
channel and serialises two independent walks onto it. We then built a
detector to un-serialise what needn't have been serialised.

> **This machine was tested on programs compiled for a different machine.**

The same question, stated natively, has no braid to find:

```
foreign:  for i, for j, for k: C[i][j] += A[i][k]*B[k][j]
          -> 65,536 addresses on one channel, braided
          -> a separator, then two fits, to recover what the compiler knew

native:   A is a plane, addr(i,k) = 32i + k
          B is a plane, addr(k,j) = 32k + j
          the product is a fold over their shared index
          -> three laws stated once. Nothing transmitted. No braid exists.
```

Nobody feeds C to a quantum computer and calls the failure a hardware
problem. **The separator is a compatibility mechanism, not an architectural one**. It is worth having, because every program that exists today is foreign and
a machine that runs only native code is a machine with no code. But it is not
where the architecture's claim lives.

---

## 8. What is left undone

**S4 · the separator in RTL.** Designed and specified, not built.

**S5 · the slow corner.** Every timing figure here is typical-corner.
`ss_100C_1v60` reads about −7 ns and barely moves with the period, which is
the signature of a corner being checked rather than optimised. Nothing
here should be quoted as silicon-ready.

**The residue store.** Specified by E23: a register file of a few entries for streaming work, sized by the deepest recurrence window, plus a spill path
proportional to the unlawful fraction. Not built.

**The fabric, the anchor, the bus, and any way to be given work.** Janus-I is
one execution unit, not a CPU.

**And the parking lot**, set aside under the discipline: the rate-stack as a
classifier rather than a compressor; hierarchical law-of-laws beyond two
levels; reading the stream twice, which nothing in this line touched and
which remains sound.

---

## 9. Mechanisms tested and closed

Recorded because a failed pointer still points somewhere, and three of these
led directly to results that stood.

**Phase as storage.** A value in the relative phase of coprime counters:
102,102 exact recoveries after arbitrary delays, and it fails the standing rule, since writing jams the schedule, reading needs CRT reconstruction at 1,259
cells and depth 91.

**The decaying trace.** Order encoded in decay, read from a known response.
To distinguish N orders a trace needs N states; decay makes them cheap to
write without reducing the count. **But its reasoning, that we know how we will react to what we receive, produced the lawful sort**, where the machine
knows the data's own law and not merely its response to it.

**The residual cascade.** Levels fitting each other's residuals. Span goes
435 → 3,152 → 23,452: a chain of deadbeat correctors fed its own residual
**diverges**, because each level's overshoot is the next level's input.

**The decimated stack.** Level k sees every 2ᵏ-th sample. On friendly data:
435 → 431 → 437 → 499 → 1,150. Level 0 already absorbs everything a quadratic
can, and what remains is noise, which does not decimate away.

---

## 10. What this line established

**A machine that computes from laws can be small.** Three verbs, 3,154 cells,
111 MHz on a 130 nm process, half the silicon of the ten-mechanism lane it replaced, and faster.

**Its costs scale with surprise rather than with work**, measured across
fourteen kernels and four falsification conditions: live residue flat, live
laws flat, innovation cost equal to the entropy of what the law missed.

**And it cannot be judged on programs written for something else.** That is
the finding that closes this line and opens the next: the architecture's
claim was never that it emulates a von Neumann front end well. It is that a
question stated in laws does not need one.

Janus-I is frozen here. The work continues as **Vesta**, the same three verbs, inherited unchanged, and a language in which a question can be asked
so that the machine never has to guess what it was.


---

# Part S. The Source

The source is not reproduced here. It is in the repo, where it runs.

| Want to | Run |
|---|---|
| The experiments, E23 through E26 | `python3 janus-i/sim/janus13.py` through `janus17.py` |
| The separator re-run | `python3 janus-i/sim/janus17_s3.py` |
| A verb against its bench | `iverilog -g2012 -o tb janus-i/rtl/janus_innov.v janus-i/rtl/tb_innov.v && ./tb` |
| Reproduce a synthesis number | the matching directory under `janus-i/configs/`, through OpenLane on sky130 |

`janus-i/rtl/` holds the three verbs, `janus_innov.v`, `law_alu.v` and
`janus_emit.v`, plus `law_alu_reg.v`, which is the ALU sitting between two law
registers and is what `configs/ol-law_reg/` synthesises.
