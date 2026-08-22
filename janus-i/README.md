# Janus-I

> Part of [Janus](../README.md), and of my [portfolio](https://github.com/Spendry/portfolio).

Frozen 2026-08-19. Three verbs, derived by removing things, measured on sky130.

| Verb | File | Cells | Fmax |
|---|---|---|---|
| receive | `janus_innov.v` | 1,250 | 111 MHz |
| transform | `law_alu.v` | 1,010 | 111 MHz |
| emit | `janus_emit.v` | 894 | 111 MHz |
| **a minimal lane** | | **3,154** | **111 MHz** |

Against Janus 1.0's cell alone, 2,293 cells at 100 MHz: **45% smaller and 11%
faster, doing the same job**. Six organs became three, and buffers between
units turned out to be unnecessary rather than merely reducible.

Every number here was produced by a tool with no stake in the answer: Yosys
0.52 and OpenLane 2 on the sky130 PDK.

## Read

| Document | What it is |
|---|---|
| [janus-I-complete.md](docs/janus-I-complete.md) | **The paper.** The whole line end to end, including the framing error found at the end of it. |
| [janus-I-base-model.md](docs/janus-I-base-model.md) | The model the line started from. |
| [PARKING-LOT.md](docs/PARKING-LOT.md) | Mechanisms specified and not built, recorded so they do not get reinvented badly. |

## Run

```
python3 janus-i/sim/janus13.py       # through janus17.py, the experiments
python3 janus-i/sim/janus17_s3.py    # the separator re-run
iverilog -g2012 -o tb janus-i/rtl/janus_innov.v janus-i/rtl/tb_innov.v && ./tb
```

Each directory under [`configs/`](configs/) reproduces one synthesis number
through OpenLane on sky130.

## Two things to read before quoting a number

**Every timing figure here is typical corner.** The slow corner,
`ss_100C_1v60`, was never run as the place-and-route target, so nothing here
should be quoted as silicon-ready.

**The line closed on a framing error it found in itself.** Section 7 of the
paper: this machine was tested on programs compiled for a different machine,
and the separator built to cope with that is a compatibility mechanism rather
than an architectural one. The work continues as Vesta, which inherits the
three verbs unchanged.

## Credit and license

Sammuel Pendry, developed with Claude (Anthropic). CC BY 4.0.
