# Janus

> Part of my [portfolio](https://github.com/Spendry/portfolio).

An architecture whose cell observes the stream it is serving, commits to a law
when the stream holds still, and demotes when the law misses. One move,
instantiated at every radius. Two frozen artifacts, a day apart, and the second
one is the first one taken apart to find out what each piece was doing.

Both were carried to gates and to layout. **Yosys 0.52 and OpenLane 2 on the
sky130 open PDK**, DRC, LVS and antenna clean, and every number below came from
a tool with no stake in the answer.

| | [Janus 1.0](janus-1.0/) | [Janus-I](janus-i/) |
|---|---|---|
| Frozen | 2026-08-18 | 2026-08-19 |
| What it is | Ten mechanisms, one complete lane | Three verbs, derived by removing things |
| The cell | 2,293 cells at 100 MHz | **1,250 cells at 111 MHz** |
| Whole lane | 7,471 cells flattened | **3,154 cells** |
| Verification | 22/22 on the bench, DRC/LVS/antenna clean | 9/9 experiments, four falsification conditions measured |

**Janus-I's cell is 45% smaller and 11% faster than Janus 1.0's, doing the same
job.** That comparison is why both are in one repo: the second result has no
meaning without the first sitting next to it.

## Start here

Read [janus-i/](janus-i/) if you want the sharper result, and
[janus-1.0/](janus-1.0/) if you want the one that proves the architecture runs.
Each half carries its own README and its own paper, with the benches beside them.

## Run it

Python 3 and Icarus Verilog, from the repo root. No install step, no other
dependencies.

```
python3 janus-1.0/sim/janus01.py     # mechanism battery, 8/8
python3 janus-i/sim/janus13.py       # Janus-I experiments
iverilog -g2012 -o tb janus-1.0/rtl/janus_cell.v janus-1.0/rtl/tb_cell.v && ./tb
```

The OpenLane configurations under [janus-i/configs/](janus-i/configs/)
reproduce the synthesis numbers on sky130.

## What each half claims, and what it does not

Janus 1.0 shows the architecture works and pays for its mechanism layer in
area rather than in clock: the attention economy costs 74% more silicon and
nothing in time.

Janus-I shows the same job done by three organs instead of six, and it records
the thing that stopped the line. Section 7 of its paper: the machine was tested
on programs compiled for a different machine, and the separator built to cope
with that is a compatibility mechanism rather than an architectural one. The
work continues as Vesta.

**Every timing figure in both halves is typical corner.** The slow corner was
never run as the place-and-route target, so nothing here is silicon-ready, and
the paper says so rather than leaving it to be discovered.

## Credit and license

Sammuel Pendry, developed with Claude (Anthropic). CC BY 4.0.
