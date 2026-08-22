# Janus 1.0

> Part of [Janus](../README.md), and of my [portfolio](https://github.com/Spendry/portfolio).

Frozen 2026-08-18. Ten mechanisms, stepping generators, one complete lane.

| | |
|---|---|
| Flattened | **7,471 cells** |
| Bench | **22/22** |
| sky130 | DRC, LVS ("circuits match uniquely") and antenna all pass |
| Timing | closes at 10 ns, which is exactly the bare cell's figure |

The attention economy costs 74% more silicon and nothing in clock. That is the
result this artifact exists to show: the mechanism layer is close to free in
time and is paid for in area.

Development stopped here. Janus-I takes this lane apart and asks what each
piece was doing.

## Read

| Document | What it is |
|---|---|
| [janus-1.0.md](docs/janus-1.0.md) | **The paper.** The architecture, the experiments, and the error record. |
| [janus-1.0-hardware-bible.md](docs/janus-1.0-hardware-bible.md) | The road from one verified lane to a die. A live plan rather than a frozen result, and it says so. Section 11 is what would falsify the whole thing. |

## Run

```
python3 janus-1.0/sim/janus01.py     # through janus09.py, the mechanism batteries
python3 janus-1.0/sim/janus1.py      # the head-to-head
iverilog -g2012 -o tb janus-1.0/rtl/janus_cell.v janus-1.0/rtl/tb_cell.v && ./tb
```

Python 3 and Icarus Verilog, run from the repo root. No other dependencies.

| Folder | What is in it |
|---|---|
| [`sim/`](sim/) | Thirteen simulators, 65 checks. `janus01.py` to `janus09.py` are the mechanism batteries and the transplants, `janus1.py` is the head-to-head, `spec2.py` is the chip sketch. |
| [`rtl/`](rtl/) | Seven mechanisms, each with its own bench, plus `janus_group.v` and `tb_group.v`, the composition that wires them into one core. `janus_world.v`, `janus_cell_fr.v` and `janus_demo.v` are the severed-channel exhibit: apparatus for showing the thesis, and nothing in the machine instantiates them. |
| [`docs/`](docs/) | The paper and the hardware plan. |

## Credit and license

Sammuel Pendry, developed with Claude (Anthropic). CC BY 4.0.
