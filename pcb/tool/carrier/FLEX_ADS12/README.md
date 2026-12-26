# FLEX_ADS12 — flex carrier for 12 sensing modules (A9)

> **Status: draft, hand-edited since 2026-12-07** (`HANDEDITED` in `scripts/boards.py`; `scripts/flex_layout.py` refuses to run without `--force`). Hierarchical schematic: the root holds the CTRL receptacle, clock and decoders, and the sub-sheet `FLEX_ADS12_module.kicad_sch` is one module position, instantiated 12 times. The comb outline and module 1–2 were drawn in KiCad; modules 3–12 are copies of module 2 (footprints, fan-out tracks, outline finger, drawings) at the 13 mm pitch. Schematic parity: 0 footprint errors. Routed so far (2026-12-07): every finger as module 1 (hand-routed: IDC, LED turned −90°, DF40 fan-out, neck columns in DF40 pin order with the LED data in/out columns on either side), copied to modules 2–12; the 8 bus lanes; the 12 CS lines (the decoders are turned 180° so their outputs face the spine, with C4/C5 beside their VCC pins); the LED chain from finger to finger along the spine. On modules 2–12 the bus vias of `START`…`POCI` sit 0.25 mm right of module 1's and `CS`*k* climbs a 45° diagonal between them (module 1's `CS1` leaves to the left instead); their `DRDY` only reaches the IDC, and `D12`'s data out only `J12`. Not yet routed: the CTRL tab (`CN1`, `J13`, decoder inputs, oscillator), `DRDY1` to the tab, the GND stitching vias (no pour yet).

A 2-layer polyimide flex that holds up to twelve `EMG_DAQ_ADS1292` sensing modules and one MCU module (`CTRL_NRF54L15` or `CTRL_ESP32S3`). It replaces the bus for a dense array: no bus board, no COM, no addressing protocol. See the "Flex array" setup in [`docs/v3_iteration.md`](../../../../docs/v3_iteration.md#target-setups-2026-11) and the joint rules in [`docs/bus/interfaces.md`](../../../../docs/bus/interfaces.md).

## Stack

- **Modules underneath:** one DF40 header per module on the bottom face (`clvhd_stack:DF40C-20DP-0.4V_MATE`, `CN2`…`CN13`); each module's top receptacle plugs into it, electrodes on the skin.
- **CTRL on top:** one DF40 receptacle (`CN1`) on the top face, on a wider tab at the end of the carrier; the CTRL's bottom header plugs into it. The decoders, the oscillator and the passives sit on that tab, under the CTRL (all ≤ 1.2 mm, inside the 2.0 mm gap).
- **Fixing:** two inserts soldered on 3 mm pads per module (`00_custom-footprints:insert_1.2mm`, `H1`…`H24`), 6 mm either side of the DF40 axis and 0.5 mm off it, matching the module's two Ø2.1 mm holes (dimensions rounded on `EMG_DAQ_ADS1292`, 2026-12-07); no holes in the flex.
- **Per module, on its finger:** a WS2812E-1313 LED (`D1`…`D12`) and a 2 × 9 1.27 mm SMD IDC header (`J1`…`J12`, ribbon option below).
- **LED current rule (firmware):** at any time, either **one LED on** (any colour, up to full brightness, ≤ 36 mA) or **all LEDs at ≤ 10 %** of full scale on each colour channel (≤ 12 × 3.6 mA ≈ 45 mA); never several LEDs bright at once. Total LED current stays ≤ 50 mA. Why: the LEDs run from the `+3.3V` that also feeds the 12 ADS1292 modules, through one DF40 contact (`CN1` pin 9, 0.3 A) and about 0.4 Ω of 0.25 mm flex track to module 12; 12 white LEDs at full scale draw about 430 mA, which would drop about 0.2 V at the far end and put the LEDs' PWM ripple on the ADC supply. The WS2812E-1313 is rated from 3.7 V: at 3.3 V expect dim blue and green.
- **LED supply option `VLED` (2026-12-08, [diagram](../../../../docs/img/flex_vled_option.svg)):** the 12 LED `VDD` pins (pin 4) sit on their own net `VLED`, chosen by the 3-pad solder jumper `JP1` on the back of the CTRL tab (bottom-right corner, outside the CTRL's footprint). Default, pads 1–2 bridged in copper: `VLED` = `+3.3V`, as before (the current rule above applies). External: cut the 1–2 trace, bridge 2–3, and solder a supply on the back-side pads `TP1` (`VLED_IN`) and `TP2` (`GND`), 1.5 × 1.5 mm, e.g. the `SYS` output of the future power module ([CTRL option B](../../../controller/node/CTRL_ESP32S3/README.md#later-external-power-module-option-b-chosen-2026-12-08)). Keep `VLED_IN` ≤ 4.4 V (the WS2812E needs VIH = 0.7 × VDD from the 3.3 V data line); 3.7–4.4 V puts the LEDs inside their rating. The LED current then leaves the ADC supply, so the current rule relaxes to what the feed can carry: `VLED` runs as a 0.4 mm B.Cu lane along the top of the spine (≈ 0.5 Ω over 153 mm at 18 µm copper, about 0.2 V drop at the full 430 mA) and one 0.3 mm B.Cu column up each neck to the LED. No bulk capacitor on `VLED` (the module's output capacitor serves). **`TP3` (`+3.3V`)** sits beside them: a wire from it to the CTRL's (or the module's) 3V3 runs in parallel with `CN1` pin 9, the only DF40 contact carrying `+3.3V` (0.3 A), for builds where the flex draws more (for example bright LEDs left on `+3.3V`); the `GND` return has two contacts (pins 8, 16) plus `TP2`. Same net at both ends, so no jumper is needed. `JP1` and `TP1`…`TP3` are copper only (not in the BOM or CPL), in the flat part of the tab above its fold line.
- **Main IDC:** a 2 × 15 1.27 mm SMD header (`J13`) at the top of the CTRL tab, above the CTRL's footprint: the start of one 30-way ribbon that feeds every module when the flex is cut (ribbon option below).
- **Stiffener** FR4 0.4 mm, outlines drawn on `User.2` (exported as `FLEX_ADS12-Stiffener.gbr` in the order gerbers).
- **Keying:** pin-1 dot and orientation arrow at every DF40 (silkscreen of the connector's face), per `interfaces.md` §3.

## Geometry (draft)

One row of twelve modules (12 × 1) for one forearm ring, option 1 of the build options (one flex strip, fixed length). Each module is 16 × 11 mm (`EMG_DAQ_ADS1292`: DF40 centred on the 16 mm side, 2.5 mm from the edge, two Ø2.1 mm corner holes). The modules are **turned 90°** so their 11 mm side runs along the strip, at a **13 mm pitch**: a 2 mm gap, because the modules sit about 3.5 mm inside the flex and each gap closes by about 1.2 mm on a forearm (radius ≈ 40 mm). Twelve modules span 156 mm, so the strip covers a little over half of a forearm's circumference; the ring does not need to close.

**Comb outline (2026-12-07, hand-drawn):** a 5.6 mm spine along the bottom edge (widened from 5 mm on 2026-12-07 for the CS bundle) and one 8 × 37 mm finger per module (DF40 and inserts at the bottom of the finger, LED above them, IDC at the top), at the 13 mm pitch; each finger joins the spine through a 3.75 mm neck with R1 fillets so the fingers bend independently around the forearm. The CTRL tab (19.5 × 42.6 mm since 2026-12-07: as tall as the fingers and 2.5 mm wider to the left, for the 2 × 15 main IDC `J13` above the CTRL's footprint) sits at the start of the spine; the spine ends 1.5 mm past finger 12 with R1 corners. Overall about 176 × 42.6 mm. Spine routing: the 8 bus lanes on B.Cu at the top of the spine, vias to F.Cu under each neck; below them `CS2`…`CS7` on F.Cu and `CS8`…`CS12` on B.Cu (0.127 mm on a 0.227 mm pitch, clear of a 0.5 mm via on the lowest bus lane); each B.Cu line moves to F.Cu through one via just before its own neck, and the next one steps up into the freed top slot, each CS*k* on top of the bundle at its neck and climbing a 45° diagonal, left of the bus vias, into the neck column 1.55 mm right of the DF40 pin row (the same shape on modules 2–12); `CS1`, the LED chain and (later) `DRDY1` along the neck side of the spine on F.Cu. On 2026-12-08 the 12 slot bottoms (tab–finger 1 to finger 11–12) moved up 0.8 mm (spine 6.4 mm wide between the necks, necks 2.2 mm long) to make room for the `VLED` lane above the bus vias; the neck fold lines (`User.1`) and the flat spine regions (`User.2`) moved with them. On 2026-12-08 (v0.3, released as v1.0 with the harmonized versions) the whole board moved by (+8, +88) mm to sit inside the CleverHand drawing frame (240 × 150 mm page, same title block as the other boards); the tab carries the Aightech logo, `ClvHd`, `FLEX_ADS12 v1.0` and `By adev 12/26` on the front silkscreen (as on the CTRL), and the `VLED` pads are labelled `JP1`, `3V3`, `VLED`, `GND`.

The earlier fixed dimensions (197.5 × 30 mm band, 24 Ø2.1 mm holes) are replaced by the comb above.

Other ways to build the same 12 × 1 bracelet (zig-zag panel, CTRL folded over the strip, identical segments with shifted chip-select lanes, rigid link boards, rigid-flex, bus chain) are compared in [`docs/img/flex_12x1.svg`](../../../../docs/img/flex_12x1.svg); this draft is option 1.

| Module | Connector | Notes |
| :-: | :-: | --- |
| 1 | `CN2` | RLD leader (`R10` + `R23`), its `DRDY` goes to the CTRL; nearest the CTRL tab |
| 2…12 | `CN3`…`CN13` | followers (`R23` only) |

Module *k*: `CN`*k*+1, `J`*k*, `D`*k*, `H`2*k*−1 (top insert), `H`2*k*; sheet instance `/module`*k*`/`.

## Signals

| Line | Source → destination |
| --- | --- |
| `CS1`…`CS12` (H20 `CSB` of each module) | two 74HC138: `AUX3` = 0 selects `CS1`…`CS7` on U1 with `AUX2..AUX0` = k − 1 (U1 `Y7` unused), `AUX3` = 1 selects `CS8`…`CS12` on U2 with `AUX2..AUX0` = k − 8 (pin swap for routing, 2026-12-07); CTRL `CSB` enables both (10 kΩ pull-up: every CS high until the CTRL drives it) |
| SPI | shared by all modules and the CTRL |
| `START` | CTRL → every module |
| `DRDY` | module 1 only → CTRL (valid because every ADC runs from the same clock) |
| `CLK` | carrier oscillator → every module through `R2` (33 Ω, fitted: damps the edges on about 0.6 m of flex track and 12 inputs); or the CTRL timer through `R3` (0 Ω, DNP) — never both |
| `AREF_RLD` | joins every module's `RLDINV` (`R23` fitted on all modules, `R10` on module 1 only); the CTRL's `AREF` stays off it (`R4`, 0 Ω, DNP) |
| `3V3`, `GND` | from the CTRL; twelve modules at a few mA each, far below one DF40 contact (0.3 A) |

| `LED_D1`…`LED_D13` | WS2812E chain: CTRL `AUX6` (`CN1` pin 19) → `D1` DI; `D`*k* DO → `D`*k*+1 DI; `D12` DO only reaches `J12` |
| `DRDY2`…`DRDY12` | each follower's DRDY pin to its own IDC only (not to the CTRL) |
Unused H20 lines towards the modules: `SDA_L`, `SCL_L`, `AUX0`…`AUX3`, `AUX6`, `AUX7`, `VIN`. The CTRL face now uses `AUX6` for the LED chain.

## Ribbon option (IDC per module)

If the flex is cut, each module can run from the shared ribbon of the main IDC `J13` (below) through its `J`*k* (2 × 9 1.27 mm SMD header), crimped on 18 of its wires. Every IDC carries the same shared lines; pin 11 carries that module's own CS and pin 14 its own DRDY (swapped from 14 / 11 on 2026-12-07, with LED data out and `GND` swapped on 16 / 17, for the routing).

| Pin | Line | Pin | Line |
| :-: | --- | :-: | --- |
| 1 | `3V3` | 2 | `GND` |
| 3 | `SCLK` | 4 | `GND` |
| 5 | `PICO` | 6 | `POCI` |
| 7 | `GND` | 8 | `CLK` |
| 9 | `GND` | 10 | `START` |
| 11 | `CS` (this module) | 12 | `AREF_RLD` |
| 13 | `GND` | 14 | `DRDY` (this module) |
| 15 | LED data in | 16 | `GND` |
| 17 | LED data out | 18 | `3V3` |

Conductor *n* = pin *n*, so `SCLK` and `CLK` each run between two `GND` conductors.

### Main IDC (`J13`, 2 × 15) and the shared ribbon

One 30-way 0.635 mm ribbon runs from `J13` past every module. Wires 1–18 follow the module IDC, carrying module 1's own lines (`CS1`, `DRDY1`, `LED_D1`); wires 19–29 carry `CS2`…`CS12` (`CS`*k* on wire 17 + *k*); wire 17 is not connected at `J13` and wire 30 is `GND`. Each module's 18-way connector is crimped on wires 1–18, with wires 19–30 split off and passed beside it. Hand-fitted, like `J1`…`J12`: see [Connectors to buy](#connectors-to-buy-hand-fitted).

| Pin | Line | Pin | Line |
| :-: | --- | :-: | --- |
| 1 | `3V3` | 2 | `GND` |
| 3 | `SCLK` | 4 | `GND` |
| 5 | `PICO` | 6 | `POCI` |
| 7 | `GND` | 8 | `CLK` |
| 9 | `GND` | 10 | `START` |
| 11 | `CS1` | 12 | `AREF_RLD` |
| 13 | `GND` | 14 | `DRDY1` |
| 15 | `LED_D1` | 16 | `GND` |
| 17 | — | 18 | `3V3` |
| 19 | `CS2` | 20 | `CS3` |
| 21 | `CS4` | 22 | `CS5` |
| 23 | `CS6` | 24 | `CS7` |
| 25 | `CS8` | 26 | `CS9` |
| 27 | `CS10` | 28 | `CS11` |
| 29 | `CS12` | 30 | `GND` |

Ribbon preparation before crimping module *k* ≥ 2 (between modules *k* − 1 and *k*):

- **CS:** cut wire 11 and lay wire 17 + *k* (`CS`*k*) into slot 11 for module *k*'s connector.
- **DRDY:** cut wire 14 on both sides of every module from 2 on; only module 1's `DRDY` may reach `J13` (the ADS1292 `DRDY` outputs must not be tied together).
- **LED chain:** cut wire 15 and lay wire 17 (module *k* − 1's data out) into slot 15; cut wire 17 after module 12. Without this, every LED gets `LED_D1` and the data outs fight on wire 17.

## Connectors to buy (hand-fitted)

The IDC headers are not placed by JLC. The footprints (`PinHeader_2x09/2x15_P1.27mm_Vertical_SMD`: 2.4 × 0.74 mm pads, rows 3.9 mm apart) match Harwin M50-360 and Samtec FTSH-DV land patterns; odd pins in one row.

| Item | Part | Source | Alternatives |
| --- | --- | --- | --- |
| `J1`…`J12` 2 × 9 male SMD header | XKB X1321WVS-2x09J-C40D53 | LCSC C2881914 | HCTL PZ127-2-09-S (C3975192); Samtec FTSH-109-01-L-DV(-K); Harwin M50-3600942 |
| `J13` 2 × 15 male SMD header | XKB X1321WVS-2x15J-C40D53 | LCSC C2881920 | HCTL PZ127-2-15-S (C3975198); Samtec FTSH-115-01-L-DV-K |
| Ready-made 18-way cable | Samtec FFSD-09-D-08.00-01-N (203 mm) | DigiKey | other FFSD-09-D lengths; mates with FTSH-style headers |
| Ready-made 30-way cable | Samtec FFSD-15-D-xx.xx-01-N | DigiKey | — |
| Loose IDC sockets (crimp your own) | 3M 45130-000000 (30-way), 3M 45118-000000 (18-way), series 451 | DigiKey | Würth 62703023121 (30-way) |
| 0.635 mm (0.025") flat ribbon | Würth 63913055721CAB (30-way, AWG 30, 1 m) | Würth / DigiKey | 3M 3754/30; 18-way: peel 2 wires off Würth 63912055721CAB (20-way) |

The ribbon must be 0.635 mm pitch (a 1.27 × 1.27 mm IDC socket takes 0.025" cable); 1.00 mm (3M 3625) and 1.27 mm (3M 3365) cables do not fit.

## Still to do

- Oscillator (2026-12-08): `Y1` = YXC O93EL89CEI-112YLC-2.048M (C41371104, 2520, drop-in for the footprint; pin 1 OE tied to VDD keeps it running; 35 mA max, ±50 ppm, 7 ms start-up; LCSC stock about 280). If it runs out: YXC OT32252.048MJBA4SL (C2831386, 3225, 5 mA, ±20 ppm, about 10 k in stock) on a 3225 footprint. ADS1292 with `CLK_DIV` = 1.
- Stiffener and coverlay specification with the flex supplier; confirm the 0.4 mm DF40 on a flex with the assembler.

## Used in

- [`BRACELET_FLEX12_ESP32S3`](../../../setup/BRACELET_FLEX12_ESP32S3): flex bracelet, 12 sensing modules + CTRL_ESP32S3 on FLEX_ADS12 (bill of boards, assembly options, 3D model, firmware sequence).
