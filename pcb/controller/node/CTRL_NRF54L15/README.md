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
    USB[USB-C] --> CHG[BQ25180 charger + power path]
    USB <-->|D+/D-| BR[CH343P USB-UART] <-->|UART P1.10/P1.11| M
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
- **USB**: the nRF54L15 has no USB, so a CH343P USB-UART bridge (WCH, 3 × 3 mm, no crystal) sits on the USB-C data lines: USB console (CDC serial) and flashing through MCUboot serial recovery / mcumgr. MCUboot goes in once over the SWD pads, which stay for debugging. Datasheet scheme 7.4: VDD5 = USB VBUS, V3 0.1 µF, VIO = board 3V3 (2 µA and no back-feed when USB is absent, so no battery drain); UD+/UD− straight to the connector (no series resistors, per the datasheet). UART on P1.10 (TX) / P1.11 (RX) through 330 Ω (radio-adjacent pins, < 1 MHz with 330 Ω per lyeons V6 notes). No auto-reset (DTR/RTS left unconnected): the nRF54L15 has no ROM serial bootloader, so updates go through mcumgr from the running app (which can also reboot into MCUboot recovery), and a dead app is recovered by holding USER (P0.02) at reset or over SWD. VIO has no cap of its own: it draws microamps and shares the board 3V3 decoupling. CC1/CC2 5.1 kΩ pull-downs and the VBUS TVS as before.
- **Power**: lyeons V6 block. BQ25180 (I²C-programmed charge current, power path), TS tied to 10 kΩ (the pouch has no NTC), MAX17048 ModelGauge (no sense resistor), TPS7A0233 200 mA LDO.

## Key parts

| Function | Part | LCSC | Notes |
| --- | --- | --- | --- |
| MCU module | Raytac AN54LV-15 (nRF54L15, 6.4 × 8.4 × 1.5 mm) | consigned | pre-certified; symbol/footprint in `pcb/config_file/clvhd_parts` (from lyeons) |
| DC/DC inductor | 4.7 µH 0603 between `DCC` and `DECD` | C114862 | + 4.7 µF (C23733) on VDD |
| Charger | BQ25180YBGR (DSBGA-8, 1.6 × 0.9 mm) | C3682423 | power path, I²C |
| Fuel gauge | MAX17048G+T10 (TDFN-8 2 × 2) | C2682616 | no sense resistor |
| 3V3 LDO | TPS7A0233PDQNR (1 × 1 mm) | C2860046 | 200 mA, enough for the nRF + one node |
| USB-C | TYPE-C16PIN2MD (6-pin, as SA_S3) | C2765186 | charging + USB-UART bridge |
| USB-UART bridge | CH343P (QFN-16 3 × 3) | C2846043 | console + MCUboot serial flashing |
| VBUS TVS | PGB1010402KR | C10676 | |
| Battery connector | Molex Pico-EZmate 78171-0002 | C505023 | 1.55 mm high, pouch on a lead |
| AREF DAC | MCP4728A0T-E/UN | C627341 | optional, trim undecided |
| LED | WS2812E-1313 | C5446700 | |
| Button | TS-1088R-02026 × 1 on P0.02 (`BTN`, user) | C455280 | reset by the NRESET pad / SWD |
| Programming | SWDIO, SWDCLK, NRESET, 3V3, GND pads | — | same pad order as CTRL_ESP32S3 (the ESP board places them under its USB-C) |

## Schematic layout

The shared blocks (USB-C without its data parts, charger, gauge, battery, AREF DAC with its test pins J3–J6, LED, AUX series resistors, pull-ups, stack joint, power flags, arrows) are copied from the hand-edited CTRL_ESP32S3 sheet, the style master since 2026-12-04 (`scripts/sch_transplant.py`), so both sheets share their drawing. The nRF-only blocks (TPS7A0233 regulator, AN54LV-15, debug pads and button) are drawn in the same frames and style. Regenerate with `python3 scripts/boards.py --overwrite CTRL_NRF54L15` after editing the ESP sheet.

The DAC test pins J3–J6 (1.27 mm through-hole, as on the ESP board) are parked just off the right edge of the placement draft: no courtyard-clean spot is free on both faces of the 20 × 20 board. Place them by hand (pads only: a fitted header breaks the stack heights).

## PCB placement draft

Generated by `scripts/ctrl_layout.py` (outline, stackup, rules, every part placed and netted, GND planes, keep-outs; no tracks yet). DRC with schematic parity: 0 violations, 0 footprint errors. Board 20 × 20 mm.

- Rules: 4-layer 0.8 mm (F signal / In1 GND / In2 GND / B signal), GND poured on all four layers; 0.1 mm min track and clearance, 0.4/0.3 mm vias, default track 0.127 mm, `power` class 0.25 mm (GND, +3.3V, +BATT, VBUS, SYS, DC/DC nets); 0.5 mm references; antenna on a board edge with a keep-out on every layer. Same values as both references.
- Same arrangement on both CTRL boards: DF40 pair 2.5 mm from the bottom edge, centred, turned 180°, so the 16 × 11 mm sensing module stays inside the outline. Height budget in that zone (DF40 2.0 mm stacking height): bottom face over the module ≤ 0.8 mm (the module's tallest top part is the ADS1292 QFN, 0.9 mm), top face under the bus board ≤ 1.2 mm; the script checks every part against its zone. Bottom, over the module: charger, gauge, LDO, AUX series and pull-up resistors, and the debug pads. Top, under the bus board: DS, DAC. Tall parts (USB-C, radio, button, battery plug) outside the zone; the LED on the top-right strip beside the zone, visible in every setup.
- One button and five debug pads on both CTRL boards, in the same order (two debug signals, reset, 3V3, GND). Here they sit in a row 6.4 mm above the DF40 centre at x = −6, −3, 0, 3, 6 mm; CTRL_ESP32S3 has its pads under its USB-C (it is programmed over USB), so the two boards do not share a pogo jig.
- Top band: USB-C with its mouth on the top edge, the AN54LV-15 turned so its antenna end is on the right edge (keep-out on every layer to the edge). Bottom band, under the module: battery plug (lead over the top edge) and the button; the receptacle's legs and pegs leave only thin strips under it.
- Compromise to review when routing: the DC/DC inductor and the VDD caps sit just under the module in the bus-board zone, about 5 mm from the DCC/DECD/VDD pads (no room beside the pads). Keep those traces wide and short, or move the button to free the area under the pads.

![placement, 3D](../../../../docs/img/ctrl_placement_3d.png)

## Electrical schematic
![CTRL_NRF54L15_sch](plots/CTRL_NRF54L15.svg)

## PCB layout
| top | bottom |
| --- | --- |
| ![CTRL_NRF54L15_pcb](plots/pcb_svg/CTRL_NRF54L15-Front.svg) | ![CTRL_NRF54L15_pcb](plots/pcb_svg/CTRL_NRF54L15-Back.svg) |

## 3D model
[CTRL_NRF54L15_3D](plots/CTRL_NRF54L15_pcb.stl)
