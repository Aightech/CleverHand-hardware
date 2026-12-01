# CTRL_NRF54L15 — nRF54L15 controller node

> **Status:** KiCad project with a generated draft schematic (all parts placed with values and nets attached by labels, no wiring tidy-up, empty PCB). Generator: `scripts/boards.py`. Plots below appear after running the jobset. Renamed from `CTRL_NRF52840` (2026-12): the MCU is now the Raytac AN54LV-15 used on lyeons/device V6.

Controller in node form factor on the DF40 stack joint: HMI submodules mate under its bottom header (`CN2`, face H20), a bus board on its top receptacle (`CN1`, face B20, populated only on a chain head) makes it the head of a chain. BLE candidate of the nRF-versus-ESP32-S3 comparison (autonomy, link throughput, SPI performance). Target outline: smaller than 20 × 20 mm. See [`docs/bus/interfaces.md`](../../../../docs/bus/interfaces.md).

## Function

```mermaid
flowchart LR
    M[AN54LV-15 nRF54L15] -->|A0…A4, STOP_OUT| B[B20, bus face - top DS]
    M -->|CSB, CLK, START| H[H20, HMI face - bottom DP]
    M <-->|SPI, I²C, AUX0…AUX3| H
    M <-->|SPI, I²C| B
    USB[USB-C, charge only] --> CHG[BQ25180 charger + power path]
    BAT[LiPo pouch, Pico-EZmate] <--> CHG
    CHG -->|SYS| LDO[TPS7A0233 3V3] --> M
    CHG -->|SYS = VIN| H
    BAT --> G[MAX17048 gauge] -->|private I²C| M
    CHG -->|private I²C| M
    M --> DAC[MCP4728 AREF DAC, optional] --> B
    M --> LED[WS2812E-1313]
```

- **Mono role**: drives `CSB` directly; `SDA_L`/`SCL_L`, the charger, the gauge and the `AREF` DAC on the module's second TWIM (private bus); `DRDY`, `START`, `AUX6`, `AUX7` on GPIO; stack `VIN` = charger `SYS` output (battery, or USB when plugged).
- **Head role**: drives `A0…A4`, `STOP_OUT`, runs enumeration with `SCL` as GPIO clock. `STOP_IN` reads the bus 3V3 (1 MΩ pull-down).
- **Pin map rule (nRF54L15 PS, lyeons V6_NOTES):** SPIM00 only on its dedicated pins (P2.01 SCK, P2.02 SDO, P2.04 SDI, P2.05 CS). TWIM and PWM on port 1 only, every clock line on a clock pin: `CLK` P1.03 (PWM20), `SCL_L` P1.04, `SCL` P1.08. Port 2 has no GPIOTE/SENSE, so only outputs or polled lines sit there (`A0`…`A4`, `STOP_OUT`, `START`). Interrupt inputs on P0/P1: `DRDY` P1.00, `STOP_IN` P1.01, `AUX7` P0.01, button P0.02, `CHG_INT_N` P0.03, `GG_ALRT_N` P0.04. P1.09…P1.12 sit next to the radio and stay unused. P1.00/P1.01 are the 32 kHz crystal pins used as GPIO: LFCLK from the internal RC (`CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y`).
- **Radio**: BLE 6.0 (2M PHY), module antenna on the board edge with keep-out on all layers.
- **USB**: charge only (the nRF54L15 has no USB): VBUS, CC1/CC2 5.1 kΩ pull-downs, TVS. Firmware and logs over SWD/RTT.
- **Power**: lyeons V6 block. BQ25180 (I²C-programmed charge current, power path), TS tied to 10 kΩ (the pouch has no NTC), MAX17048 ModelGauge (no sense resistor), TPS7A0233 200 mA LDO.

## Key parts

| Function | Part | LCSC | Notes |
| --- | --- | --- | --- |
| MCU module | Raytac AN54LV-15 (nRF54L15, 6.4 × 8.4 × 1.5 mm) | consigned | pre-certified; symbol/footprint in `pcb/config_file/clvhd_parts` (from lyeons) |
| DC/DC inductor | 4.7 µH 0603 between `DCC` and `DECD` | C114862 | + 4.7 µF (C23733) on VDD |
| Charger | BQ25180YBGR (DSBGA-8, 1.6 × 0.9 mm) | C3682423 | power path, I²C |
| Fuel gauge | MAX17048G+T10 (TDFN-8 2 × 2) | C2682616 | no sense resistor |
| 3V3 LDO | TPS7A0233PDQNR (1 × 1 mm) | C2860046 | 200 mA, enough for the nRF + one node |
| USB-C | TYPE-C16PIN2MD (6-pin, as SA_S3) | C2765186 | charge only |
| VBUS TVS | PGB1010402KR | C10676 | |
| Battery connector | Molex Pico-EZmate 78171-0002 | C505023 | 1.55 mm high, pouch on a lead |
| AREF DAC | MCP4728A0T-E/UN | C627341 | optional, trim undecided |
| LED | WS2812E-1313 | C5446700 | |
| Button | TS-1088R-02026 (user) | C455280 | reset by SWD |
| Programming | SWDIO, SWDCLK, NRESET, 3V3, GND pads | — | pogo clip |

## Electrical schematic
![CTRL_NRF54L15_sch](plots/CTRL_NRF54L15.svg)

## PCB layout
| top | bottom |
| --- | --- |
| ![CTRL_NRF54L15_pcb](plots/pcb_svg/CTRL_NRF54L15-Front.svg) | ![CTRL_NRF54L15_pcb](plots/pcb_svg/CTRL_NRF54L15-Back.svg) |

## 3D model
[CTRL_NRF54L15_3D](plots/CTRL_NRF54L15_pcb.stl)
