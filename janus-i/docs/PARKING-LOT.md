# Janus-I, the parking lot

Set aside under the discipline: nothing enters a work list mid-flight, and
ideas that surface during a gate wait until it closes. These waited, and then
the line closed around them.

Recorded because a mechanism nobody wrote down is a mechanism that gets
reinvented badly.

---

## Unbuilt work, specified

**S4 · the separator in RTL.** `janus17.py` is measured and bounded: 16 lags,
a 64-sample window, both constants. In hardware it is a shift register of
sign bits and one XNOR per lag, roughly 150 cells against the cell's 1,250.
It repairs braided streams to 7.9% of raw and correctly declines everything
else.

**Why it stopped:** the separator is a compatibility mechanism. It rescues one
of four foreign-program failure modes, and the other three need a different
basis rather than de-braiding. Building it in silicon would be building
silicon for a path that was closed.

**If it is ever wanted:** the acceptance is its Python behaviour reproduced exactly: period 2 found on matrix multiply, three-way braid to zero, five
declines out of seven cases.

**S5 · the slow corner.** Every timing number in Janus-I is typical-corner.
`ss_100C_1v60` reads about −7 ns and barely moves with the period, which is
the signature of a corner being checked rather than optimised. One
OpenLane run per verb with the PnR corner set to `ss` would give a guaranteed
frequency.

**Why it stopped:** deferred to Vesta, which inherits the same three verbs. A
slow-corner number measured here would have to be measured again there.

**The residue store.** Specified by E23 and not built: a register file of a
few entries for streaming work, sized by the deepest recurrence window, plus
a spill path proportional to the unlawful fraction. The sizing rule exists;
the RTL does not.

---

## Mechanisms tried and closed

Kept because a failed pointer still points somewhere, and three of these led
to results that stood.

**Phase as storage.** A value held in the relative phase of coprime counters. Works, with 102,102 exact recoveries after arbitrary delays. Fails the standing
rule: writing jams the schedule the counters were keeping, and reading needs
CRT reconstruction at 1,259 cells and depth 91.

**The decaying trace.** Arrival order encoded in decay, read from a known
response. To distinguish N orders a trace needs N states; decay makes them
cheap to write without reducing the count. **Its reasoning survived**: knowing how we will react to what we receive produced the lawful sort, where
the machine knows the data's own law rather than merely its response to it.

**The residual cascade.** Levels fitting each other's residuals. Span goes
435 → 3,152 → 23,452. A chain of deadbeat correctors fed its own residual
diverges: each level's overshoot is the next level's input and nothing damps
it. Closed structurally, not by tuning.

**The decimated stack.** Level k sees every 2ᵏ-th sample. On friendly data:
435 → 431 → 437 → 499 → 1,150. Level 0 already absorbs everything a quadratic
can; what remains is noise, and noise does not decimate away.

---

## Live ideas, untested

**The rate-stack as a classifier.** Closed as compression, possibly alive as
classification: running cells at several rates tells you at what scale a
stream is lawful. The machine has a census doing that by other means, so the
question is whether a rate-stack classifies multi-rate structure better.
Untested.

**Hierarchical law-of-laws beyond two levels.** E24 showed two levels work, since a nested loop's inner coefficients are polynomial in the outer index, so 1,024
law instances hold as two. Whether a third level pays on real structure was
never measured.

**Reading the stream twice.** Pass one fits the law; pass two measures the
exact residual against it, so nothing surprising is lost to a first-pass
estimate. At 1,250 cells a lane this costs less than one conventional cache
miss. **Nothing in the entire line touched this idea, and it remains sound.**

---

## The one that changed everything

**Programs written for this machine.** Janus-I was tested on code compiled for
von Neumann cores, and the braid it struggled with was an artifact of a core
with one channel serialising two independent walks. Nobody feeds C to a
quantum computer and calls the failure a hardware problem.

That is not parked. It is why this directory is frozen and Vesta exists.
