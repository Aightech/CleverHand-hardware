# VIB_DRV2625 — haptic feedback submodule

> **Status:** KiCad project created with a generated draft schematic (all parts placed with values and nets attached by labels, no wiring tidy-up, empty PCB). Generator: `scripts/boards.py`. Plots below appear after running the jobset.


HMI submodule driving one LRA or ERM vibration motor with a DRV2625 (I²C,
built-in waveform library, closed-loop LRA auto-resonance). Taken from the
`emgvib` draft. `H-i2c` profile on the DF40 stack joint (receptacle on top,
header underneath, every H20 line passed through). See
[`docs/bus/interfaces.md`](../../../../docs/bus/interfaces.md).

## H20 lines used

| H20 pin | Line | Use |
| :-: | --- | --- |
| 8, 16 | `GND` | ground |
| 9, 17 | `3V3`, `VIN` | `3V3`: logic and pull-ups; `VIN`: driver supply (`DRV_VDD`) through a 0 Ω |
| 11, 12 | `SDA_L`, `SCL_L` | node-local I²C, fixed address 0x5A |
| 19 | `AUX6` | → `NRST` (enable convention) |
| 20 | `AUX7` | → `TRIG/INTZ` (interrupt convention) |

The driver supply `DRV_VDD` comes from `VIN` (battery / 5 V, H20 pin 17) through a fitted 0 Ω, so the motor current stays off the `3V3` rail (bus `README.md` §7). On a chain node whose bus board has no `VIN` wire, fit the 3V3 0 Ω instead (DNP by default), never both. Keep the motor current path short and decoupled.

## Key parts

| Function | Part | Package |
| --- | --- | --- |
| Haptic driver | DRV2625YFFR (as `emgvib`) — alternative DRV2605LYZFR (same footprint family, fixed library) | DSBGA-9 |
| Motor output | 2-pin 1.0 mm JST SH or solder pads | |
| Decoupling | 1 µF + 10 µF 0603 on VDD, 1 µF on REG | |
| Optional | TRIG/INTZ to `INT` (pin 6) for waveform trigger / interrupt | |

## Electrical schematic
![VIB_DRV2625_sch](plots/VIB_DRV2625.svg)

## PCB layout
| top | bottom |
| --- | --- |
| ![VIB_DRV2625_pcb](plots/pcb_svg/VIB_DRV2625-Front.svg) | ![VIB_DRV2625_pcb](plots/pcb_svg/VIB_DRV2625-Back.svg) |

## 3D model
[VIB_DRV2625_3D](plots/VIB_DRV2625_pcb.stl)
