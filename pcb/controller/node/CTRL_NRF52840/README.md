# CTRL_NRF52840 — nRF52840 controller node

> **Status:** KiCad project created with a generated draft schematic (all parts placed with values and nets attached by labels, no wiring tidy-up, empty PCB). Generator: `scripts/boards.py`. Plots below appear after running the jobset.


Controller in node form factor on the DF40 stack joint: HMI submodules mate
under its bottom header (`CN2`, face H20), a bus board on its top receptacle
(`CN1`, face B20, populated only on a chain head) makes it the head of a chain. nRF52840 candidate of the nRF-versus-ESP32-S3 comparison
(autonomy, link throughput, SPI performance). See
[`docs/bus/interfaces.md`](../../../../docs/bus/interfaces.md).

## Function

```mermaid
flowchart LR
    M[nRF52840 module] -->|A0…A4, STOP_OUT| B[B20, bus face - top DS]
    M -->|CSB, AUX4…AUX7| H[H20, HMI face - bottom DP]
    M <-->|SPI, I²C, AUX0…AUX3| H
    M <-->|SPI, I²C| B
    BAT[LiPo] --> CHG[charger] --> LDO[3V3 LDO] --> M
    BAT --> G[fuel gauge] -->|I²C| M
    USB[USB-C] --> CHG
    USB <-->|USB FS| M
    M --> DAC[MCP4728 AREF DAC] --> B
    M --> LED[WS2812]
```

- **Mono role**: drives `CSB` directly; `SDA_L`/`SCL_L`, the fuel gauge and the `AREF` DAC on the module's second I²C controller (private bus); `DRDY`, `START`, `AUX6`, `AUX7` on GPIO; `VIN` fed from the battery (separate LiPo pouch on the JST SH lead).
- **Pin map rule (Nordic PS, pin assignments):** P0.02, P0.03, P0.09, P0.10, P0.28–P0.31, P1.01–P1.07 and P1.10–P1.15 are "low frequency I/O only" (signals up to 10 kHz). Only slow lines sit on them: `START`, `STOP_IN`, `STOP_OUT` (keep `t_enum` ≥ 50 µs on this board), `CHG_STAT`, `AUX6`, `A3`, `A4`, and `AUX0`…`AUX2` (flex decoder inputs, ≈ 6 kHz at 1 kSPS × 12, about 12 kHz at 2 kSPS: borderline). Fast lines use full-speed pins: SPI, `CLK`, `AUX3` (chain clock, P0.12), `SDA_L`/`SCL_L` (P0.05/P0.04), `A0`/`A1` (P0.00/P0.01: the 32 kHz crystal pins, no crystal fitted), `A2`, the LED. As a result the AUX lines have no analog input on this board.
- **Head role**: drives `A0…A4`, `STOP_OUT`, runs enumeration with `SCL` as
  GPIO clock (any pin can be TWI on nRF52). `STOP_IN` unused.
- **Radio**: BLE 5 (2M PHY) and USB FS for the wired reference.
- **Power**: single-cell LiPo, USB charge, gauge for the autonomy measurements.

## Key parts

| Function | Part | Notes |
| --- | --- | --- |
| MCU module | Raytac MDBT50Q-1MV2 (10.5 × 15.5 mm) | pre-certified, chip antenna; alternative Holyiot 18010 (~10 × 14 mm) if width is critical |
| LiPo charger | MCP73831T-2ACI/OT (as `MONO_CTRL`) | 500 mA max, SOT-23-5 |
| Fuel gauge | BQ27421YZFR-G1A (as `XIAO_COM`) + 10 mΩ sense (G1A uses external sense) | DSBGA-9 |
| 3V3 LDO | MIC5504-3.3YM5 (as `MONO_CTRL`) | 300 mA is enough for nRF + one node |
| USB-C receptacle | 16-pin USB 2.0 type C (e.g. HRO TYPE-C-31-M-12) | 5.1 kΩ CC pull-downs |
| USB ESD | USBLC6-2SC6 | SOT-23-6 |
| AREF DAC | MCP4728A0T-E/UN (as the shields) | optional, I²C |
| LED | WS2812C-2020-V1 | |
| Buttons | TS-1088R-02026 ×2 (reset, user) | |
| Battery connector | JST SH 1.0 mm 2-pin (SM02B-SRSS-TB) or PH 2.0 mm | |
| Programming | SWD pads (SWDIO, SWCLK, RESET) | Tag-Connect TC2030 footprint |

## Electrical schematic
![CTRL_NRF52840_sch](plots/CTRL_NRF52840.svg)

## PCB layout
| top | bottom |
| --- | --- |
| ![CTRL_NRF52840_pcb](plots/pcb_svg/CTRL_NRF52840-Front.svg) | ![CTRL_NRF52840_pcb](plots/pcb_svg/CTRL_NRF52840-Back.svg) |

## 3D model
[CTRL_NRF52840_3D](plots/CTRL_NRF52840_pcb.stl)
