# CTRL_XIAO — shield for a Seeed XIAO module

> **Status:** KiCad project with a generated draft schematic and a placement draft (`scripts/boards.py`, `scripts/ctrl_layout.py`; DRC with schematic parity: 0 violations, 0 footprint errors; no tracks yet). Option A of [`docs/img/xiao_options.svg`](../../../../docs/img/xiao_options.svg).

A mono-node controller built around any 14-pin Seeed XIAO (nRF52840, ESP32-S3, ESP32-C3, ESP32-C6, RP2040 ...), soldered flat by its castellations. The XIAO brings its own USB-C, LiPo charger, 3V3 LDO, LED and button, so the shield is only the H20 stack joint (DF40 header underneath, mating the HMI board below), the bus passives of the two CTRL boards and the battery plug. Board 20.2 × 22.5 mm (the XIAO is 17.8 × 21 mm). See [`docs/bus/interfaces.md`](../../../../docs/bus/interfaces.md).

## Function

The XIAO has 11 GPIO, one per H20 line it drives:

| XIAO pin | H20 line | Note |
| --- | --- | --- |
| D8 (SCK), D9 (MISO), D10 (MOSI) | `SCLK`, `POCI`, `PICO` | the XIAO's SPI pins |
| D4 (SDA), D5 (SCL) | `SDA_L`, `SCL_L` | the XIAO's I²C pins = node-local bus (haptic driver, IMU ...); 10 kΩ pull-ups on the shield |
| D0 | `DRDY` | interrupt |
| D1 | `CSB` | |
| D2 | `CLK` | ADC clock (PWM) |
| D3 | `START` | 100 kΩ pull-down until the firmware drives it (bus README §5.5) |
| D6, D7 | `AUX6`, `AUX7` | e.g. haptic EN / interrupt |
| 3V3 | `3V3` | from the XIAO's LDO; 10 µF + 100 nF on the shield |
| BAT+ / BAT− (underside pads) | battery plug | Molex Pico-EZmate, as on the CTRL boards |
| — | `VIN` | solder jumper: battery (default, like `SYS` on the CTRL boards) or 3V3; the XIAO's 5V pin is USB only, not connected |

Limits of this option (11 GPIO): mono node only (no B20 receptacle, so no chain head), `AUX0`…`AUX3` and `AREF` open (no `FLEX_ADS12` decoder, no AREF DAC: a module keeps its own RLD). The two CTRL boards cover the chain head and the flex carrier.

## Layout (placement draft)

- Same rules as the CTRL boards: 4-layer 0.8 mm, GND on all layers, 0.1/0.1 mm, 0.4/0.3 mm vias, 0.5 mm references; a few GND stitching vias under the XIAO (tented).
- Top: the XIAO only, its USB-C over the top edge. Its underside battery pads land on two shield pads (`clvhd_parts:XIAO-SMD-BAT` = the generic castellated footprint plus those pads; the generic footprint's copper keep-outs under the other underside pads are kept).
- The DF40 header sits at the USB end (sensing module underneath), so the XIAO's far end, where the nRF52840 and ESP32-C6 have their chip antenna, has a 3.75 mm copper keep-out on every layer.
- Bottom, over the module (≤ 0.8 mm): bus passives, 3V3 decoupling, VIN jumper. Bottom, outside it: battery plug, lead over the right edge (as on CTRL_ESP32S3).

**Check before plugging a battery:** BAT− is taken as the pad nearer the USB end (Seeed's ESP32-S3 wiki: "the negative terminal … closest to the USB port"); the nRF52840 and ESP32-C3 pads sit at the same place, but confirm the polarity on the module (or its back-side pinout image) before connecting a cell. The ESP32-C6 and RP2040 have their underside pads elsewhere: no battery through the shield with those.

## Key parts

| Function | Part | LCSC | Notes |
| --- | --- | --- | --- |
| MCU module | any 14-pin Seeed XIAO | — | soldered by its castellations; bought separately |
| Stack joint | DF40C-20DP-0.4V (H20) | C424637 | header underneath |
| Battery connector | Molex Pico-EZmate 78171-0002 | C505023 | to the XIAO's BAT pads |
| VIN select | 3-pad solder jumper | — | 1-2 battery (default), 2-3 3V3 |
| Passives | 10 kΩ × 2, 100 kΩ, 10 µF, 100 nF | | |

## Electrical schematic
![CTRL_XIAO_sch](plots/CTRL_XIAO.svg)

## PCB layout
| top | bottom |
| --- | --- |
| ![CTRL_XIAO_pcb](plots/pcb_svg/CTRL_XIAO-Front.svg) | ![CTRL_XIAO_pcb](plots/pcb_svg/CTRL_XIAO-Back.svg) |
