# CTRL_ESP32S3 — ESP32-S3 controller node

> **Status:** KiCad project created with a generated draft schematic (all parts placed with values and nets attached by labels, no wiring tidy-up, empty PCB). Generator: `scripts/boards.py`. Plots below appear after running the jobset.


Same role and DF40 stack joint as `CTRL_NRF54L15`, with a chip-down ESP32-S3 for the Wi-Fi / BLE / USB comparison. The ESP32-S3 core, RF chain and crystal are copied from axonctrl `SA_S3_RHD2132` (Wi-Fi validated 2026-01); the power block is the lyeons V6 one shared with `CTRL_NRF54L15`. Target outline: smaller than 20 × 20 mm. See [`docs/bus/interfaces.md`](../../../../docs/bus/interfaces.md).

## Function

Same block diagram as `CTRL_NRF54L15` with the ESP32-S3FH4R2 in place of the nRF module and a USB-C with data; the S3 GPIO matrix routes SPI, I²C and the `SCL`-as-clock enumeration trick to any pin.

- **Radio**: Wi-Fi (TCP streaming of a full chain) and BLE 5. TI SWRA117D inverted-F PCB trace antenna (15.7 × 6.1 mm, on the board edge, keep-out on all layers), π-match 3.3 pF shunt / 2.2 nH series / 3.3 pF shunt as SA_S3. u.FL option: fit the 0 Ω (not fitted by default) and cut the antenna feed.
- **USB**: native USB on GPIO19/20 through 22 Ω, CC1/CC2 5.1 kΩ pull-downs on the CC pins (SA_S3 placed them on SBU1/SBU2 by mistake; not copied), TVS on VBUS.
- **Power**: BQ25180 charger + power path, MAX17048 gauge, TPS74633 1 A LDO (`U6`) from `SYS` (Wi-Fi TX peaks ≈ 350 mA, as SA_S3). Stack `VIN` = `SYS`. The LiPo is a separate pouch on a Pico-EZmate lead.
- **Schematic checklist (Espressif HW design guidelines):** `VDD_SPI` is a supply output feeding the in-package flash/PSRAM: decoupled with 0.1 µF + 1 µF, not tied to the 3.3 V rail. `VDD3P3` (pins 2–3, RF/analog) through 2.2 nH + 100 nF as SA_S3. GPIO33–GPIO37 are free with the FH4R2's quad in-package PSRAM. Strapping: `GPIO0` = `BTN`, 10k pull-up + the board's only button (boot at reset, user afterwards), `GPIO45`/`GPIO46` left open; `GPIO3` carries `SCLK` (an output; the JTAG-select strap is only read when its eFuse is burnt). Pin map optimised on 2026-12-06 for the shortest via-to-destination distances over the hand-placed fan-out vias (179 → 136 mm in total), with these rules: `AUX0`…`AUX2` on ADC1 (GPIO9, GPIO10, GPIO8); GPIO0, USB (GPIO19/20), UART0 (GPIO43/44), the in-package flash/PSRAM pins and the GPIO45/46 straps untouched; `STOP_IN` (GPIO15) and `START` (GPIO18) kept, already routed to their pull-downs; everything else through the GPIO matrix (SPI ≤ 40 MHz, the ADS1292 needs ≤ 20 MHz). Map: `A2` GPIO1, `POCI` GPIO2, `SCLK` GPIO3, `A4` GPIO4, `DRDY` GPIO5, `STOP_OUT` GPIO6, `AUX6` GPIO7, `AUX2` GPIO8, `AUX0` GPIO9, `AUX1` GPIO10, `SCL` GPIO11, `LED_DI` GPIO12, `SDA` GPIO13, `AUX3` (chain clock) GPIO14, `STOP_IN` GPIO15, `CHG_INT_N` GPIO16, `A3` GPIO17, `START` GPIO18, `GG_ALRT_N` GPIO21, `SDA_L` GPIO34, `CSB` GPIO35, `PICO` GPIO36, `A1` GPIO37, `SCL_L` GPIO38, `A0` GPIO39, `AUX7` GPIO40, `CLK` GPIO41. `CHG_INT_N` and `GG_ALRT_N` are now on RTC pins (deep-sleep wake possible). 40 MHz 2016 crystal with 12 pF load caps (C85890; the crystal's CL is 9 pF: 2 × (9 − about 3 pF stray) ≈ 12 pF, changed from SA_S3's 10 pF on 2026-12-08), no series inductor (as SA_S3).
- **B20 pin order (CN1, top DS) differs from the rest of the stack (2026-12-06, trial on this board only):** reordered so that every net shared with H20 sits on the B20 pad directly above its H20 pad (pad k over pad k), one straight via each: 1 `A0`, 2 `A1`, 3 `A2`, 4 `PICO`, 5 `SCLK`, 6 `POCI`, 7 `A3`, 8 `A4`, 9 `3V3`, 10 `AREF`, 11 `SDA`, 12 `SCL`, 13 `AUX0`, 14 `AUX1`, 15 `AUX2`, 16 `GND`, 17 `VIN` (= `SYS`), 18 `AUX3`, 19 `STOP_IN`, 20 `STOP_OUT` (see `docs/img/b20_h20_superposition.svg`). `B20` in `scripts/boards.py`, the bus boards (BUS_FPC, BUS_IDC), COM_MOD_PIC/PAK and CTRL_NRF54L15 still use the old order: this board does not mate with them until the new order is propagated. H20 is unchanged.

## Key parts

| Function | Part | LCSC | Notes |
| --- | --- | --- | --- |
| SoC | ESP32-S3FH4R2 (4 MB flash + 2 MB PSRAM in package) | C3013940 | QFN-56 7 × 7 |
| Crystal | 40 MHz 2016 (as SA_S3) | C37635335 | 12 pF load caps (CL 9 pF) |
| Antenna | TI SWRA117D PCB trace (`RF_Antenna:Texas_SWRA117D_2.4GHz_Right`) + u.FL BWIPX-1-001E (not fitted) | C496552 | π-match C76906 / C91240 |
| Charger | BQ25180YBGR | C3682423 | power path, I²C |
| Fuel gauge | MAX17048G+T10 | C2682616 | |
| 3V3 LDO | TPS74633PQWDRBRQ1 (`U6`, VSON-8 3 × 3, 1 A) | C2846784 | same die as SA_S3's WSON-6 TPS74633PQWDRVRQ1 (C2876216, out of stock on 2026-12-08) |
| USB-C | TYPE-C16PIN2MD (6-pin) | C2765186 | USB 2.0 data |
| VBUS TVS | PGB1010402KR | C10676 | |
| Battery connector | Molex Pico-EZmate 78171-0002 | C505023 | |
| AREF DAC | MCP4728A0T-E/UN | C627341 | optional, trim undecided |
| IMU | ICM-42670 6-axis (`U4`, value `ICM-42670-L`, LGA-14 2.5 × 3 mm) | C49073546 | I²C 0x69 (`AP_AD0` high, `AP_CS` high = I²C); `INT2` → GPIO44, `INT1` not connected, `FSYNC` to GND; 100 nF on `VDD` and `VDDIO` (`C23`, `C24`) |
| LED, button | WS2812E-1313, TS-1088R-02026 × 1 on GPIO0 (boot strap at reset, user button afterwards, as SA_S3) | C5446700, C455280 | reset: CHIP_PU RC + RST pad |
| Programming | USB (native: flashing, console and reset); TX, RX, RST (CHIP_PU), 3V3, GND pads for a test jig only (since v1.1 the RX pad `TP2` is the IMU interrupt: do not drive it) | — | pads moved under the USB-C (hand layout): not at the CTRL_NRF54L15 position, so no shared pogo jig |

## GPIO map (routed board, from the netlist, 2026-12-09, v1.1)

| GPIO | Net | GPIO | Net |
| --- | --- | --- | --- |
| 0 | `BTN` (boot strap, user button) | 17 | `CHG_INT_N` (BQ25180 INT) |
| 1 / 2 / 3 | `A0` / `A1` / `A2` | 18 | `DRDY` |
| 4 | `PICO` (MOSI) | 19 / 20 | USB D− / D+ |
| 5 | `SCLK` | 21 | `GG_ALRT_N` (MAX17048 ALRT) |
| 6 | `POCI` (MISO) | 34 / 38 | `SDA_L` / `SCL_L` (local I²C: charger, gauge, DAC, IMU) |
| 7 | `A3` | 35 | `START` |
| 8 / 9 / 10 | `AUX1` / `AUX2` / `AUX0` (330 Ω series) | 36 | `CLK` |
| 11 | `A4` | 37 | `CSB` |
| 12 / 13 | `SCL` / `SDA` (stack I²C, `CN1`) | 39 | `AUX3` (100 Ω series) |
| 14 | `LED_DI` (on-board WS2812E) | 40 / 41 | `AUX6` / `AUX7` |
| 15 / 16 | `STOP_OUT` / `STOP_IN` | 43 | `U0TXD` (pad `TP1`) |
| | | 44 | IMU `INT2` (net `U0RXD`, pad `TP2`) |

Not connected: GPIO33, GPIO42 (MTMS), GPIO45, GPIO46. `ESP32S3_pin_matrix.csv` / `.xlsx` are the original allocation study, made before the routing optimised the pin map: use this table, not the matrix's `G*` picks.

### Local I²C bus (`SDA_L` GPIO34, `SCL_L` GPIO38, 10 kΩ pull-ups `R14`/`R15`)

| Address | Device |
| --- | --- |
| 0x36 | MAX17048 fuel gauge (`U2`) |
| 0x60 | MCP4728 DAC (`U3`, A0 variant, default address bits 000) |
| 0x69 | ICM-42670 IMU (`U4`, `AP_AD0` high) |
| 0x6A | BQ25180 charger (`U1`) |

No conflicts. The bus also leaves on `CN2` pins 11/12: nothing on the mating board may use these addresses. 10 kΩ is right for 100 kHz; use 4.7 kΩ or 2.2 kΩ for 400 kHz.

**IMU firmware notes:** the interrupt is on IMU pin `INT2` (route the wanted source, data-ready / FIFO watermark / wake-on-motion, to INT2 in the IMU's interrupt-source registers; keep pin 9 in its default INT2 function). GPIO44 is the UART0 RX pin: move the ESP-IDF console to USB (`CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG`) and configure GPIO44 as a plain input. GPIO44 is not an RTC pin, so the IMU can wake the ESP32 from light sleep but not from deep sleep. Supply: about 0.55 mA with accel + gyro in low-noise mode, a few µA asleep (off after power-up).

## Schematic layout

The sheet follows the two reference sheets (lyeons/device V6, SA_S3_RHD2132): one dashed, titled frame per function (teal = power, dark red = regulators, green = MCU/RF, black = connectors and programming, blue = peripherals), the power chain down the left column (USB-C → charger → gauge → battery, red power-flow arrows to the LDO and the MCU), the MCU in the middle, the stack joint and bus parts on the right.

## PCB placement draft

Generated by `scripts/ctrl_layout.py` (outline, stackup, rules, every part placed and netted, GND planes, keep-outs; no tracks yet). DRC with schematic parity: 0 violations, 0 footprint errors. Board 20 × 27.2 mm: the SWRA117D PCB antenna (15.7 × 6.1 mm plus its keep-out) takes the top 6.2 mm and the USB-C needs 9 mm between it and the module zone, so this board does not fit 20 × 20 (open decision: PCB antenna, chip antenna or u.FL only).

- Rules: 4-layer 0.8 mm (F signal / In1 GND / In2 GND / B signal), GND poured on all four layers; 0.1 mm min track and clearance, 0.4/0.3 mm vias, default track 0.127 mm, `power` class 0.25 mm (GND, +3.3V, +BATT, VBUS, SYS, DC/DC nets); 0.5 mm references; antenna on a board edge with a keep-out on every layer. Same values as both references.
- Same arrangement on both CTRL boards: DF40 pair 2.5 mm from the bottom edge, centred, turned 180°, so the 16 × 11 mm sensing module stays inside the outline. Height budget in that zone (DF40 2.0 mm stacking height): bottom face over the module ≤ 0.8 mm (the module's tallest top part is the ADS1292 QFN, 0.9 mm), top face under the bus board ≤ 1.2 mm; the script checks every part against its zone. Bottom, over the module: charger, gauge, LDO, AUX series and pull-up resistors, and the debug pads. Top, under the bus board: DS, DAC. Tall parts (USB-C, radio, button, battery plug) outside the zone; the LED on the top-right strip beside the zone, visible in every setup.
- **Stackup (2026-12-07): order as JLCPCB JLC04081H-3313** (select it explicitly, it is not JLC's default 0.8 mm stack): 0.035 Cu / 0.0994 3313 prepreg (εr 4.1) / 0.0152 Cu / 0.45 core (εr 4.6) / 0.0152 Cu / 0.0994 3313 / 0.035 Cu, entered in Board Setup. RF feed (`Net-(AE1-A)`) 0.15 mm on F.Cu with a 0.2 mm gap to the GND pour ≈ 50 Ω grounded coplanar, enforced by `CTRL_ESP32S3.kicad_dru`. U5 exposed pad: paste as a 3 × 3 grid of 1.35 mm windows (≈ 50 %, board-level edit of the footprint; the 13 GND vias are tented on the back).
- One button on both boards. The debug pads keep the same order on both (two debug signals, reset, 3V3, GND), but on this board they sit under the USB-C (hand layout, 2026-12-04): the native USB already flashes, logs and resets the ESP32-S3, so the pads only serve a test jig.
- **Hand-edited since 2026-12-04** (schematic: DAC test pins J3–J6; layout: 20.1 × 20.1 mm, below): `scripts/boards.py` and `scripts/ctrl_layout.py` skip this board unless `--force`. The placement notes in this section describe the generated draft, not the current layout.
- RF corner, as SA_S3: the left-feed SWRA117D along the top edge, feed at the top-right; the QFN turned 180° so `LNA_IN` and `VDD3P3` face the feed; π-match beside the feed; u.FL and its 0 Ω under the feed on the bottom face; 2016 crystal on the XTAL side of the QFN; decoupling and the VDD3P3 2.2 nH on the bottom face under the QFN pins (as SA_S3).
- USB-C mouth on the left edge, with the button between its legs and pegs on the bottom face; battery plug on the bottom face, lead over the right edge.

![placement, 3D](../../../../docs/img/ctrl_placement_3d.png)

## Electrical schematic
![CTRL_ESP32S3_sch](plots/CTRL_ESP32S3.svg)

## PCB layout
| top | bottom |
| --- | --- |
| ![CTRL_ESP32S3_pcb](plots/pcb_svg/CTRL_ESP32S3-Front.svg) | ![CTRL_ESP32S3_pcb](plots/pcb_svg/CTRL_ESP32S3-Back.svg) |

## 3D model
[CTRL_ESP32S3_3D](plots/CTRL_ESP32S3_pcb.stl)

## Later: external power module (option B chosen, 2026-12-08)

![Power module options](../../../../docs/img/power_module_options.svg)

A separate module could take over charging, gauging and the battery, stacked on the top DF40 (`CN1`, B20 face), which already carries `SDA`/`SCL`, `SYS` (pin 17), `3V3` and `GND`. USB 5 V (`VBUS`) exists only on this board's USB-C, so it needs pads here. Chosen split (B): the module feeds `SYS` and this board keeps its LDO; this board gets `VBUS` + `GND` pads (+ a `SYS` pad, since `SYS` peaks about 0.5 A, above one DF40 contact), and `U1`/`U2` become DNP in that build. The module brings its own I²C pull-ups (this board has none on `SDA`/`SCL`). Alternative (A): the module regulates 3V3; this board is then ordered with `U6` DNP and takes 3V3 on `TP4` / `CN1` pin 9. `U6` must not stay fitted in that build: with `SYS` low the TPS746 pulls its output to ground through 95 Ω, and the module's 3V3 would feed back into `SYS` through its pass transistor; two LDOs on one rail also share the load unpredictably.

**Pads (2026-12-08, on the bottom face):** `J7` `VBUS` (1.5 × 3 mm, out to the module's charger), `J9` `SYS` (1.5 × 3 mm, in from the module; also the wire source for the flex's `VLED` pad `TP1`), `J8` `CHG_INT_N` (1 × 2 mm, GPIO17, the module's open-drain alert; free when `U1` is DNP), plus the debug pads `TP4` `+3.3V` and `TP5` `GND` (1 mm). All copper only (excluded from BOM and CPL). The bottom face sits 2 mm above the flex tab in the bracelet: solder the wires before plugging the CTRL in.

**Builds:** standalone (all fitted); B (`U1`, `U2` DNP, module on `J7`/`J9`/`J8` + `CN1` I²C); A (B + `U6` DNP, module 3V3 on `TP4`). Diagram: [`ctrl_power_module_jumpers.svg`](../../../../docs/img/ctrl_power_module_jumpers.svg).

## Used in

- [`BRACELET_FLEX12_ESP32S3`](../../../setup/BRACELET_FLEX12_ESP32S3): flex bracelet, 12 sensing modules + CTRL_ESP32S3 on FLEX_ADS12 (bill of boards, assembly options, 3D model, firmware sequence).
