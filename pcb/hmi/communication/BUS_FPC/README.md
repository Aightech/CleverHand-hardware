# BUS_FPC — bus board, FPC variant

> **Status:** KiCad project created with a generated draft schematic (all parts placed with values and nets attached by labels, no wiring tidy-up, empty PCB). Generator: `scripts/boards.py`. Plots below appear after running the jobset.


Passive board that gives a master (COM module or CTRL node) access to the bus
through two 18-way 0.5 mm FPC connectors, IN and OUT, exactly as `COM_MOD` v2
did. It sits on top of the master: its bottom DF40 header (`CN1`, face B20)
mates the master's top receptacle.

## Mapping

| Cable pin (v2 order) | Line | B20 pin |
| :-: | --- | :-: |
| 1 | `AUX1` | 16 (`AUX0`) |
| 2 | `3V3` | 2, through `JP2` (bypass) |
| 3, 19, 20 | `GND` | 1 |
| 4 | `AUX3` | 18 (`AUX2`) |
| 5–9 | `A0…A4` | 3–7 |
| 10 | `POCI` | 14 |
| 11 | `PICO` | 13 |
| 12 | `SCLK` | 12 |
| 13 | `STOP` (v2 `IO1`) | IN → 8 (`STOP_IN`), OUT ← 9 (`STOP_OUT`) |
| 14 | `IO2` | 19 (`AUX3`) |
| 15 | `SDA` | 10 |
| 16 | `SCL` | 11 |
| 17 | `AUX2` | 17 (`AUX1`) |
| 18 | `extRef` | 15 (`AREF`) |
| — | `VIN` | 20, to wire pads `W5`/`W6` only (no cable conductor) |

`STOP` is the only line that does not pass straight through: IN goes to the
master, OUT comes back from it. The OUT connector is pin-reversed so a
same-side FFC links OUT to the next node's IN. Existing v2 controller shields
and v2 `COM_MOD` nodes share this cable pinout.

## Key parts

| Function | Part | Qty |
| --- | --- | :-: |
| FPC connector 18-way 0.5 mm, bottom contact | FPC-05F-18PH20 (as `COM_MOD`) or Omron XF2J-1824-12A (as `BUS_CONN`) | 2 |
| Stack header | Hirose DF40C-20DP-0.4V(51), `clvhd_stack:DF40C-20DP-0.4V_MATE` footprint, bottom face | 1 |
| Power bypass | `JP1` IN→OUT `3V3` link, `JP2` cable→DF40 `3V3` tap (bridged solder jumpers); wire pads `W1`/`W2` `3V3`, `W3`/`W4` `GND`, `W5`/`W6` `VIN` (2.0 mm PTH) | 2 + 6 |
| Test pads | `STOP_IN`, `STOP_OUT` | 2 |
| Bus 3V3 sense | 100 kΩ `STOP_IN` → `3V3_IN`: at the chain head, where `STOP_IN` is unused, the CTRL reads it to know the chain's 3V3 is on | 1 |

No active parts. Optional 100 nF on `3V3` at each connector. For a long chain, cut
`JP1` on every bus board and feed `3V3`/`GND` by thick wires on the pads (see
`docs/bus/interfaces.md` §8).

## Electrical schematic
![BUS_FPC_sch](plots/BUS_FPC.svg)

## PCB layout
| top | bottom |
| --- | --- |
| ![BUS_FPC_pcb](plots/pcb_svg/BUS_FPC-Front.svg) | ![BUS_FPC_pcb](plots/pcb_svg/BUS_FPC-Back.svg) |
