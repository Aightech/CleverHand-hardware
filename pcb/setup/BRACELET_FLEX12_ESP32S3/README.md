# BRACELET_FLEX12_ESP32S3 — flex bracelet, 12 × ADS1292 + ESP32-S3

> **Status (2026-12-08):** boards reviewed and released (`FLEX_ADS12-v1.0`, `CTRL_ESP32S3-v1.0`, `EMG_DAQ_ADS1292-v1.3`), ready to order; see [Before ordering](#before-ordering). Versions are harmonized on v1.x from this first order (CTRL and flex v1.0, module v1.3); since the v0.2 / v1.1 review only the silkscreen and the drawing frames changed, the BOMs are the same.

Forearm bracelet of 12 EMG sensing modules (24 channels) on the `FLEX_ADS12` flex carrier, read by one `CTRL_ESP32S3` plugged on the carrier's tab. This is the "flex array" of the [v3 target setups](../../../docs/v3_iteration.md#target-setups-2026-11).

![BRACELET_FLEX12_ESP32S3](renders/BRACELET_FLEX12_ESP32S3.png)

Without the IDC headers and the module test pins:

![BRACELET_FLEX12_ESP32S3, no IDC, no module pins](renders/BRACELET_FLEX12_ESP32S3_noIDC_noADSpins.png)

## Bill of boards

| Board | Release | Qty | Mates on | Assembly options for this setup |
| --- | --- | :-: | --- | --- |
| [`FLEX_ADS12`](../../tool/carrier/FLEX_ADS12) | `FLEX_ADS12-v1.0` | 1 | — | `R2` fitted (oscillator on `CLK`), `R3`, `R4` DNP, `JP1` 1–2 (LEDs on `+3.3V`) (as released) |
| [`CTRL_ESP32S3`](../../controller/node/CTRL_ESP32S3) | `CTRL_ESP32S3-v1.0` | 1 | its `CN2` (bottom, H20) on the flex `CN1` (top of the tab) | as released |
| [`EMG_DAQ_ADS1292`](../../hmi/submodule/sensor/EMG_DAQ_ADS1292) | `EMG_DAQ_ADS1292-v1.3` | 12 | its `CN1` (top, H20) on the flex `CN2`…`CN13` (bottom face) | **first order: default BOM (internal clock, `R4` fitted)**; switch to the external clock by hand after the first tests (remove `R4`, fit `R24`, 0201 10k C106225; `R14` is already fitted); RLD: own RLD per module (`R10` fitted, `R23` open, default) or shared RLD (`R23` on all, `R10` on module 1 only) |

**Clock plan (decided 2026-12-08).** Only module 1's `DRDY` reaches the CTRL, so for synchronous sampling the 12 ADCs must run from the flex oscillator (the `_extclk` BOM of the module release: `R24` fitted, `R4` removed). The first order keeps the default internal clock so that every module can first be tested on its own: the modules then run at the same nominal rate but drift apart (each internal oscillator has its own tolerance), and reads of modules 2–12 timed on module 1's `DRDY` can occasionally tear (see [synchronous sampling](../../../docs/v3_iteration.md#target-setups-2026-11)). Once the modules work, rework them to the external clock (remove `R4`, fit `R24`) and switch the firmware settings (step 5). The flex oscillator stays fitted in both cases: with `CLK_EN` = 0 the modules' `CLK` pins are inputs and do not fight it.


## 3D model

The STEP files are attached to the GitHub release `BRACELET_FLEX12_ESP32S3-v0.1` (25 MB each, not stored in git):

| File | Content |
| --- | --- |
| `BRACELET_FLEX12_ESP32S3.step` | folded flex + CTRL + 12 modules, every part |
| `BRACELET_FLEX12_ESP32S3_noIDC.step` | without the IDC headers `J1`…`J13` of the flex |
| `BRACELET_FLEX12_ESP32S3_noADSpins.step` | without the 1.27 mm pins `J1`…`J8` of the modules |
| `BRACELET_FLEX12_ESP32S3_noIDC_noADSpins.step` | without both |

The flex is folded along its 38 `User.1` bend lines by flexviz; the CTRL and the modules are placed by fitting their DF40 pads onto the flex's (pad *k* on pad *k*, 2.0 mm stacking height, residual ≤ 0.19 mm from the different DS / DP row pitch). The module is stored once and instanced 12 times, identical part models are shared between the boards, and the files carry no pcurves.

Rebuild from the boards of the current checkout (kicad-cli 10, system `python3` with `pcbnew`, flexviz with its venv in `$FLEXVIZ`, default `~/dev/tools/flexviz`):

```
scripts/assembly/build_setup.sh /tmp/bracelet            # CTRL_ESP32S3
scripts/assembly/build_setup.sh /tmp/bracelet_nrf CTRL_NRF54L15
```

| Script | Does |
| --- | --- |
| `scripts/assembly/prep_boards.py` | copies of the three boards with absolute model paths, DNP and mated-module models hidden, the DF40 plug model on the flex `_MATE` footprints; `pads.json` with the DF40 joints |
| `scripts/assembly/build_setup_step.py` | the assembly: fold frames, DF40 pad fit, instancing, model sharing, `--exclude board:model-prefix` |
| `scripts/assembly/render_step.py` | three-view PNG |

## Signals between the boards

DF40 pad *k* mates pad *k* at every joint. On the flex `CN1` (CTRL side):

| Pad | CTRL net (ESP32-S3) | Flex use | Pad | CTRL net (ESP32-S3) | Flex use |
| :-: | --- | --- | :-: | --- | --- |
| 1 | `START` (GPIO35) | `START`, every module | 11 | `SDA_L` (GPIO34) | — |
| 2 | `CLK` (GPIO36) | off (`R3` DNP); the flex oscillator drives `CLK` | 12 | `SCL_L` (GPIO38) | — |
| 3 | `CSB` (GPIO37) | enable of both 74HC138 (`G2A`), 10k pull-up `R1` | 13 | `AUX0` (GPIO10, 330 Ω) | `DEC_A` |
| 4 | `PICO` (GPIO4) | SPI to every module | 14 | `AUX1` (GPIO8, 330 Ω) | `DEC_B` |
| 5 | `SCLK` (GPIO5) | SPI to every module | 15 | `AUX2` (GPIO9, 330 Ω) | `DEC_C` |
| 6 | `POCI` (GPIO6) | SPI from every module | 16 | `GND` | `GND` |
| 7 | `DRDY` (GPIO18) | `DRDY1` (module 1 only) | 17 | `SYS` | — |
| 8 | `GND` | `GND` | 18 | `AUX3` (GPIO39, 100 Ω) | `DEC_SEL` |
| 9 | `+3.3V` | `+3.3V`, modules, decoders, oscillator, LEDs | 19 | `AUX6` (GPIO40) | `LED_D1`, LED chain in |
| 10 | `AREF` | off (`R4` DNP) | 20 | `AUX7` (GPIO41) | — |

The GPIO numbers are the ones of the routed schematic and PCB of `CTRL_ESP32S3-v1.0` (checked on the netlist 2026-12-08); the CTRL README uses the same map.

Module *k* gets `CS`*k* from the decoders: `DEC_SEL` = 0 enables `U1` (`Y0`…`Y6` → `CS1`…`CS7`), `DEC_SEL` = 1 enables `U2` (`Y0`…`Y4` → `CS8`…`CS12`), both only while `CSB` is low.

| Module | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- |
| `DEC_SEL` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| `DEC_C B A` | 000 | 001 | 010 | 011 | 100 | 101 | 110 | 000 | 001 | 010 | 011 | 100 |

## Firmware

1. **Pins.** SPI2 through the GPIO matrix: `SCLK` GPIO5, MOSI GPIO4, MISO GPIO6, CS GPIO37 (`CSB`, hardware CS with ≥ 150 ns set-up: the 74HC138 at 3.3 V takes 60–100 ns). Outputs: `DEC_A` GPIO10, `DEC_B` GPIO8, `DEC_C` GPIO9, `DEC_SEL` GPIO39, `START` GPIO35 (low at boot, 100k pull-down). Input: `DRDY` GPIO18, falling edge. `CLK` GPIO36 stays an input (not connected through the flex). LED chain: RMT on GPIO40.
2. **Select a module** by writing `DEC_SEL` and `DEC_C B A` while `CSB` is high, then pulling `CSB` low (an ESP-IDF `pre_cb` on the SPI transaction can write the address). Never change the address while `CSB` is low: the decoder outputs glitch.
3. **Power-up.** Wait ≥ 200 ms (ADS1292 power-on reset, 2¹⁸ clock periods at 2 MHz is 131 ms). `PWDN`/`RESET` is tied high on the module, so reset each module with the `RESET` opcode (0x06), then `SDATAC` (0x11): the ADS1292 powers up in continuous-read mode. Keep 4 clock periods (2 µs) between the bytes of a command.
4. **Enumerate.** For *k* = 1…12, read `ID` (`RREG` 0x20 0x00) and expect 0x73 (ADS1292R). An empty slot reads a floating `POCI`: treat any other value as absent.
5. **Configure each present module** (one module at a time: the decoder selects one): `CONFIG2` with `PDB_REFBUF` = 1 and `CLK_EN` = 0, `CLK_EN` = 0 in every build (the shared `CLK` line is driven by the flex oscillator), `LOFF_STAT.CLK_DIV` = 0 with the internal 512 kHz clock (first order) or 1 with the external 2.048 MHz clock (after the rework), `CONFIG1` data rate, `CH1SET`/`CH2SET` gain and mux, `RLD_SENS` (own RLD on every module, or the leader / follower split of the shared RLD), `RESP` off, `GPIO` = 0x00 (both GPIOs as outputs, they are not connected).
6. **Start.** Send `RDATAC` (0x10) to every module, then raise `START`: all modules convert in step on the shared clock, and module 1's `DRDY` marks every sample. With the internal clock (first order) the modules start together but drift apart: only module 1's `DRDY` is wired, so expect a slowly varying lag and occasional torn reads on modules 2–12 (re-sync by toggling `START` now and then).
7. **Read.** On each `DRDY` falling edge, read 9 bytes (24-bit status + 2 × 24-bit channels) from every present module in turn, `CSB` high between modules. 12 × 72 bits at 4 MHz `SCLK` is about 220 µs plus about 2 µs per module of address set-up: fits 1 kSPS (period about 1 ms), tight at 2 kSPS. Keep `SCLK` ≤ 4 MHz: each SPI line carries about 0.7 m of flex copper and 12 loads. Check the status header (top nibble 0xC) and the lead-off bits.
8. **Rates.** The flex oscillator is 2.048 MHz (v0.2 BOM and later), so with the external clock every data rate is nominal (500 SPS exactly). With the internal clock (first order) each module runs at its own oscillator's rate, within its tolerance.
9. **Stream.** 24 channels × 24 bits × 1 kSPS ≈ 0.6 Mbit/s: Wi-Fi (TCP or UDP) or USB; BLE only at reduced rate or resolution.
10. **Fallback.** If module 1 is absent there is no `DRDY`: run the reads from a timer synchronised to the data rate, or move a populated module to slot 1.
11. **LEDs.** WS2812 protocol on GPIO40, 12 LEDs, module order. **Current rule:** either one LED on at a time (up to full brightness) or all LEDs at ≤ 10 % on every colour channel, never several bright LEDs at once (≤ 50 mA in total; enforce it in the LED driver, not in the callers). The LEDs run from the `+3.3V` of the ADCs, through one DF40 contact and thin flex tracks, and below the WS2812E's 3.7 V rating (see the FLEX_ADS12 README). With the flex's `VLED` option on an external supply (`JP1` 2–3, `TP1`/`TP2`), the LEDs leave the ADC supply and the rule can relax to what that supply carries.
12. **Power.** As for the CTRL alone: set the BQ25180 charge current (default 10 mA) and service or disable its I²C watchdog; enable pull-ups on `CHG_INT_N` (GPIO17) and `GG_ALRT_N` (GPIO21).

## Assembly

1. Fit the 24 inserts on the flex (not placed by JLC), then the IDC headers if the ribbon option is used.
2. Plug the 12 modules on the bottom face of the flex (`CN2`…`CN13`, pin-1 marks aligned), and screw each through its two holes into the inserts.
3. Plug the CTRL on the top of the tab (`CN1`).
4. Fold the flex into the bracelet along the bend lines.

## Before ordering

Reviewed on 2026-12-08 (`FLEX_ADS12-v1.0`, `EMG_DAQ_ADS1292-v1.3`, `CTRL_ESP32S3-v1.0`): ERC 0 errors and DRC 0 violations / 0 unconnected on all three, every LCSC part in stock, the DF40 pin maps match pin for pin between the CTRL, the flex and the modules. Fixed since the first review: the module BOM parts (`R8`/`R9` 200k C270357, `R12`/`R13` 51k C473471, `R14` 0603 C21189, `C2`/`C3` C52923, `C4`/`C23` C15525, `C8`/`C9` C66943) and edge clearance, the CTRL LDO (`U6` TPS74633PQWDRBRQ1, C2846784, replacing the out-of-stock WSON-6), `R3`/`R4` 22 Ω, `R16`/`R17`, crystal caps 12 pF, the flex oscillator (2.048 MHz C41371104, `R2` 33 Ω) and the `VLED` LED supply option.

When ordering:

- **Modules (×12):** default BOM / CPL of `EMG_DAQ_ADS1292-v1.3` (internal clock, see the clock plan above).
- **CTRL:** order with the JLC04081H-3313 stackup; parts on both faces (two-sided assembly). `AE1` (trace antenna), `J3`…`J6` and `TP1`…`TP5` have no LCSC part on purpose (copper only): JLC lists them as unmatched.
- **Flex:** specify the stiffeners (drawn on `Cmts.User`) and two-sided assembly; IDC headers and inserts are hand-fitted ([connectors to buy](../../tool/carrier/FLEX_ADS12/README.md#connectors-to-buy-hand-fitted)). The WS2812E LEDs are rated from 3.7 V and run at 3.3 V by default (expect weak blue/green; see the LED current rule), or from an external 3.7–4.4 V on the `VLED` pads (`JP1` 2–3).
- **All:** check the part rotations in JLC's placement preview, in particular the CTRL `U6` and `U1` (both on the back) and the flex `Y1`.
