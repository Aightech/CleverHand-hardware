# ADPT_V2 — DF40 stack joint to v2 submodule row

> **Status:** KiCad project created with a generated draft schematic (all parts placed with values and nets attached by labels, no wiring tidy-up, empty PCB). Generator: `scripts/boards.py`. Plots below appear after running the jobset.


Passive adapter that lets an existing v2 submodule (single 1.27 mm pin row,
`H-v2` profile) sit under a v3 master. The top face carries the DF40
receptacle of the H20 face (see
[`docs/bus/interfaces.md`](../../../../docs/bus/interfaces.md)); the v2 board
solders on a 1×8 1.27 mm row on the bottom face. There is no header
underneath: the v2 board is the last board of the stack.

## Mapping

| H20 pin | Line | v2 row pin |
| :-: | --- | :-: |
| 1, 3 | `GND` | 2 |
| 2 | `3V3` | 1 |
| 9 | `CLK` | 3 |
| 7 | `POCI` | 4 |
| 6 | `PICO` | 5 |
| 5 | `SCLK` | 6 |
| 8 | `CSB` | 7 |
| 10 | `AREF` (v2 `extRef`) | 8 |

`VIN`, `SDA_L`/`SCL_L` and `AUX0`…`AUX7` are left open: v2 boards have no
local I²C and no AUX lines; the master polls them.

## Key parts

| Function | Part | Qty |
| --- | --- | :-: |
| DF40 receptacle, 2.0 mm stacking | Hirose DF40C(2.0)-20DS-0.4V(51), LCSC C597932 | 1 |
| v2 row | 1×8 1.27 mm PTH (loose pins or a cut strip) | 1 |

Outline 15 × 11 mm; the DF40 sits at the same off-centre position as on every
v3 board, the v2 row where row A columns 2–9 of the old 3×10 field were.

## Electrical schematic
![ADPT_V2_sch](plots/ADPT_V2.svg)

## PCB layout
| top | bottom |
| --- | --- |
| ![ADPT_V2_pcb](plots/pcb_svg/ADPT_V2-Front.svg) | ![ADPT_V2_pcb](plots/pcb_svg/ADPT_V2-Back.svg) |
