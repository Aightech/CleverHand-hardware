# CTRL_ESP32S3 — ESP32-S3 controller node

> **Status:** KiCad project created with a generated draft schematic (all parts placed with values and nets attached by labels, no wiring tidy-up, empty PCB). Generator: `scripts/boards.py`. Plots below appear after running the jobset.


Same role and DF40 stack joint as `CTRL_NRF54L15`, with a chip-down ESP32-S3 for the Wi-Fi / BLE / USB comparison. The ESP32-S3 core, RF chain and crystal are copied from axonctrl `SA_S3_RHD2132` (Wi-Fi validated 2026-01); the power block is the lyeons V6 one shared with `CTRL_NRF54L15`. Target outline: smaller than 20 × 20 mm. See [`docs/bus/interfaces.md`](../../../../docs/bus/interfaces.md).

## Function

Same block diagram as `CTRL_NRF54L15` with the ESP32-S3FH4R2 in place of the nRF module and a USB-C with data; the S3 GPIO matrix routes SPI, I²C and the `SCL`-as-clock enumeration trick to any pin.

- **Radio**: Wi-Fi (TCP streaming of a full chain) and BLE 5. TI SWRA117D inverted-F PCB trace antenna (15.7 × 6.1 mm, on the board edge, keep-out on all layers), π-match 3.3 pF shunt / 2.2 nH series / 3.3 pF shunt as SA_S3. u.FL option: fit the 0 Ω (not fitted by default) and cut the antenna feed.
- **USB**: native USB on GPIO19/20 through 22 Ω, CC1/CC2 5.1 kΩ pull-downs on the CC pins (SA_S3 placed them on SBU1/SBU2 by mistake; not copied), TVS on VBUS.
- **Power**: BQ25180 charger + power path, MAX17048 gauge, TPS74633 1 A LDO from `SYS` (Wi-Fi TX peaks ≈ 350 mA, as SA_S3). Stack `VIN` = `SYS`. The LiPo is a separate pouch on a Pico-EZmate lead.
- **Schematic checklist (Espressif HW design guidelines):** `VDD_SPI` is a supply output feeding the in-package flash/PSRAM: decoupled with 0.1 µF + 1 µF, not tied to the 3.3 V rail. `VDD3P3` (pins 2–3, RF/analog) through 2.2 nH + 100 nF as SA_S3. GPIO33–GPIO37 are free with the FH4R2's quad in-package PSRAM. Strapping: `GPIO0` pull-up + boot button, `GPIO45`/`GPIO46` left open; `GPIO3` carries `DRDY`. `AUX0`…`AUX2` on ADC1 (GPIO4–GPIO6); `AUX3` (chain clock) on GPIO40; `CHG_INT_N` GPIO39, `GG_ALRT_N` GPIO41. 40 MHz 2016 crystal with 10 pF load caps, no series inductor (as SA_S3).

## Key parts

| Function | Part | LCSC | Notes |
| --- | --- | --- | --- |
| SoC | ESP32-S3FH4R2 (4 MB flash + 2 MB PSRAM in package) | C3013940 | QFN-56 7 × 7 |
| Crystal | 40 MHz 2016 (as SA_S3) | C37635335 | 10 pF load caps |
| Antenna | TI SWRA117D PCB trace (`RF_Antenna:Texas_SWRA117D_2.4GHz_Right`) + u.FL BWIPX-1-001E (not fitted) | C496552 | π-match C76906 / C91240 |
| Charger | BQ25180YBGR | C3682423 | power path, I²C |
| Fuel gauge | MAX17048G+T10 | C2682616 | |
| 3V3 LDO | TPS74633PQWDRVRQ1 (WSON-6 2 × 2, 1 A) | C2876216 | as SA_S3 |
| USB-C | TYPE-C16PIN2MD (6-pin) | C2765186 | USB 2.0 data |
| VBUS TVS | PGB1010402KR | C10676 | |
| Battery connector | Molex Pico-EZmate 78171-0002 | C505023 | |
| AREF DAC | MCP4728A0T-E/UN | C627341 | optional, trim undecided |
| LED, buttons | WS2812E-1313, TS-1088R-02026 × 3 (boot, reset, user) | C5446700, C455280 | |
| Programming | USB (native), plus TX/RX pads | — | |

## Electrical schematic
![CTRL_ESP32S3_sch](plots/CTRL_ESP32S3.svg)

## PCB layout
| top | bottom |
| --- | --- |
| ![CTRL_ESP32S3_pcb](plots/pcb_svg/CTRL_ESP32S3-Front.svg) | ![CTRL_ESP32S3_pcb](plots/pcb_svg/CTRL_ESP32S3-Back.svg) |

## 3D model
[CTRL_ESP32S3_3D](plots/CTRL_ESP32S3_pcb.stl)
