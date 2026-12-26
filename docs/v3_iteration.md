# v3 iteration — work list

Goals of the iteration: an EMG + vibration mono node, an nRF52840 vs ESP32-S3
controller comparison, a smaller communication module with I²C bridge, and a
bus whose connector is separable from the communication logic (FPC vs IDC).
Bus-level decisions are tracked in [bus/README.md §8](bus/README.md#8-planned-changes-for-v3-decisions-and-open-points).

## Target setups (2026-11)

Four setups the v3 boards must combine into. Stacks are listed bottom → top: the
sensing module always sits at the bottom so its electrodes touch the skin, an
HMI feedback or I²C module goes above it, and the master (MCU or communication
module) above those.

| Setup | Stack (bottom → top) | Notes |
| --- | --- | --- |
| Standalone node | sensing module · MCU module | the MCU module is the master, its top DS unfitted; battery + charger on it, small enclosure; the sensing module runs its own RLD (`R10` fitted, `R23` open) |
| Node + I²C module | sensing module · I²C module (actuator or IMU) · MCU module | the I²C module on `SDA_L`/`SCL_L` (+ `AUX6`/`AUX7`); actuator current from `VIN` |
| Flex array ([`BRACELET_FLEX12_ESP32S3`](../pcb/setup/BRACELET_FLEX12_ESP32S3)) | up to 12 sensing modules + one MCU module on a flex carrier | the MCU module plugs on top at one end of the carrier, the sensing modules underneath; the flex routes the modules directly: one CS per module from two `74LVC138` driven by `AUX0`…`AUX3` (enable = `CSB`), shared SPI, `START` to all, `DRDY` from the first module only, `AREF` = shared RLD, one oscillator on the flex driving every `CLK` |
| Bus chain | each node: sensing module · communication module · bus board; head: sensing module · MCU module · bus board | one master per stack, so the head has **no** communication module: the MCU module drives `A0`…`A4`, `STOP_OUT` (B20) and its own sensing module's `CSB` (H20); every node runs its own RLD (`R10` fitted, `R23` open; no RLD over the cable) and the cable's `AREF` is a DAC reference or unused; conversions start on an I²C general call (`0x0A`) that raises every master's `START`, and the MCU reads all nodes a guard time after the head's `DRDY` (bus §5.5) |

![The four target setups](img/setups.svg)

The same setups with every line drawn:

![The four target setups, line by line](img/setups_lines.svg)

Signal-level views: [line matrix](img/line_matrix.svg), [line paths](img/line_paths.svg), [face maps](img/stack_pinout.svg), [B20 → H20 through the master](img/face_map.svg), [cable → B20](img/cable_map.svg), [ADS reference / RLD / clock options](img/ads_reference_rld.svg).

All diagrams are generated; re-run the scripts after any change to the face maps, the cable order or the module options:

- `scripts/bus_diagrams.py`: `stack_pinout`, `node_stacking`, `ads_reference_rld` (reads `B20`/`H20` from `scripts/boards.py`)
- `scripts/line_diagrams.py`: `line_matrix`, `line_paths`, `setups`, `setups_lines`, `face_map` (reads `B20`/`H20`), `cable_map`
- `scripts/enum_race_diagram.py docs/img/enum_race.svg`, `scripts/aref_diagram.py docs/img/aref_owner.svg`

**Synchronous sampling.** "Only the first module's `DRDY`" holds only if every
ADS converts from the same clock: a shared `START` aligns them once, separate
internal oscillators then drift apart (a slip every few hundred samples). The
ADS module selects its clock with `R4` (`CLKSEL` high, internal, default) or
`R24` + `R14` (`CLKSEL` low, external clock from H20 `CLK`). Clock sources: the
MCU module's timer on `CLK` in the standalone setups, the oscillator on the flex
in the flex array, and bus `AUX3` in the chain: the head drives it, each
communication module bridges its `AUX3-CLK` jumper to H20 `CLK`
([bus/README.md §8.12](bus/README.md#8-planned-changes-for-v3-decisions-and-open-points)).

Every new PCB folder follows the existing layout:
`NAME.kicad_pro/.kicad_sch/.kicad_pcb`, `description.yaml`, `README.md`,
`jobs.kicad_jobset` (copy of `scripts/jobs.kicad_jobset`), `plots/` (generated),
`jlcpcb/` (production files).

## A. KiCad projects / folders to create

All new boards use the **DF40 stack joint** (`docs/bus/interfaces.md`): receptacle
`DF40C(2.0)-20DS` on the top face, header `DF40C-20DP` on the bottom face, face
maps B20 (bus side) and H20 (HMI side). Standard folder content: `NAME.kicad_pro/.kicad_sch/.kicad_pcb`,
`description.yaml`, `README.md`, `jobs.kicad_jobset`, `plots/`, `jlcpcb/`.

| # | Path | Kind | Contents | Blocks |
| --- | --- | --- | --- | --- |
| A0 | `pcb/config_file/clvhd_stack.pretty` + `scripts/` | library & generator | `DF40C-20DP-0.4V_MATE` symbol + footprint (LCSC header renumbered to mate pin n with pin n, `scripts/df40_mate.py`); `B20`/`H20` maps and `stack_*()` helpers in `scripts/boards.py`; `scripts/check_stack.py` (netlist check), `scripts/sch_patch.py` (in-place patch of hand-edited sheets). **Done.** The old `CLVHD_STACK_3x10` stays for reference. | everything below |
| A1 | `pcb/hmi/communication/COM_MOD_PIC` | master | PIC16F13145 (CLB 5-bit decode, `CLBSWIN` address), PCA9306 + `SN74LVC1G04`, STOP in/out, WS2812 ×1–2, ICSP pads, DF40 master pair (DS = B20 top, DP = H20 bottom), `AUX3-CLK` jumper (open) to H20 `CLK`, 100 kΩ pull-down on H20 `START` | A0 |
| A2 | `pcb/hmi/communication/COM_MOD_PAK` | master | HC32L110 + SLG46826 on a private 2-wire link, PCA9306 + inverter, STOP in/out, WS2812, SWD pads, DF40 master pair, `AUX3-CLK` jumper (open) to H20 `CLK`, 100 kΩ pull-down on H20 `START` | A0 |
| A3 | `pcb/hmi/communication/BUS_FPC` | bus board | two `FPC-05F-18PH20` / `XF2J-1824` (IN, OUT mirrored), **v2 cable pinout**, DF40 header (B20) underneath, power bypass (`JP1`, `JP2`, wire pads `W1`–`W6`); `VIN` only on the `W5`/`W6` pads, never on an AUX line; 100 kΩ `STOP_IN` → cable 3V3 (bus 3V3 sense) | A0 |
| A4 | `pcb/hmi/communication/BUS_IDC` | bus board | one 2×9 1.27 mm IDC (mid-ribbon), same conductor order, 2-pin `STOP` neighbour link header, DF40 header (B20) underneath, power bypass (`JP2`, wire pads); `VIN` only on the `W5`/`W6` pads, never on an AUX line; 100 kΩ `STOP_IN` → cable 3V3 | A0, ribbon pitch choice |
| A5 | `pcb/controller/node/CTRL_NRF54L15` | master (mono + head) | Raytac AN54LV-15 (nRF54L15, consigned) as lyeons/device V6, placement draft 20 × 20 mm (`scripts/ctrl_layout.py`, DRC 0, no tracks); top face: the bus board's outline is a keep-out zone (parts ≤ 1.2 mm), radio module, USB-C and battery plug outside it; power block from lyeons (BQ25180 charger + power path, MAX17048 gauge, TPS7A0233 LDO, stack `VIN` = `SYS`), USB-C with a CH343P USB-UART bridge (console + MCUboot serial flashing, no auto-reset; `docs/img/nrf_usb_options.svg`), CC 5.1 kΩ, Pico-EZmate battery lead, DF40 pair (DS = B20 on top, chain head only; DP = H20 underneath), `AUX0`…`AUX3` through series resistors (330 Ω, 100 Ω on `AUX3`), bus 3V3 sense on B20-8 `STOP_IN` (GPIO + 1 MΩ pull-down), charger, gauge, DAC and H20 `SDA_L`/`SCL_L` on the second TWIM (private bus, P1.05/P1.04, 10 kΩ pull-ups), MCP4728 DAC with its `AREF` output through a 0 Ω not fitted by default (bus §3.5), WS2812E-1313, SWD pads; pin map follows the nRF54L15 port rules (README); draft schematic regenerated 2026-12 | A0 |
| A6 | `pcb/controller/node/CTRL_ESP32S3` | master (mono + head) | ESP32-S3FH4R2 chip-down, placement draft 20 × 27.2 mm (`scripts/ctrl_layout.py`, DRC 0, no tracks; the SWRA117D antenna and the USB-C do not fit 20 × 20: open decision); core, RF chain (TI SWRA117D PCB antenna + u.FL option, π 3.3 pF / 2.2 nH / 3.3 pF) and 2016 crystal copied from axonctrl SA_S3_RHD2132 (Wi-Fi validated); same power block, DF40 pair and bus features as A5 with a TPS74633 1 A LDO; USB-C with data (22 Ω, CC 5.1 kΩ); draft schematic regenerated 2026-12 | A0 |
| A7 | `pcb/hmi/submodule/feedback/VIB_DRV2625` | HMI (`H-i2c`) | DRV2625 on `SDA_L`/`SCL_L`, `EN` → NRST, LRA/ERM output header, DF40 H20 pair (DS top, DP bottom, all lines passed through) | A0 |
| A8 | `pcb/tool/adapter/ADPT_V2` | adapter | H20 receptacle on top, 1×8 1.27 mm v2 row underneath, for the existing v2 submodules (`H-v2`); `AREF` solder jumper, bridged (cut when the setup uses `AREF` as the RLD bus). **Draft schematic generated.** | A0 |
| A9 | `pcb/tool/carrier/FLEX_ADS12` | flex carrier, 12 × 1 forearm bracelet, one flex strip 197.5 × 30 mm, modules turned 90° at a 13 mm pitch, fixed length (**draft schematic + outline and part positions**, `scripts/flex_layout.py`; build options in `docs/img/flex_12x1.svg`) | 2-layer polyimide flex with an FR4 or steel stiffener under every DF40; 12 DF40 headers (`DP`, `clvhd_stack:DF40C-20DP-0.4V_MATE`) on the underside, one per sensing module (each module's top `DS` plugs into it), and one receptacle (`DS`) on top at one end of the carrier for the MCU module, so the CTRL's battery and USB-C stay off the skin area; two `74LVC138` (CS from `AUX0`…`AUX3`, enable = `CSB`), oscillator (512 kHz, or 2.048 MHz with `CLK_DIV`) on the shared `CLK`, `START` to all, `DRDY` from module 1 only, `AREF` bus for the shared RLD | A0, B1 |
| A10 | `pcb/controller/node/CTRL_XIAO` | master (mono only) | shield for any 14-pin Seeed XIAO (option A of `docs/img/xiao_options.svg`): XIAO soldered by its castellations on top, DF40 header (H20) underneath at the USB end, chip-antenna keep-out at the far end; 11 GPIO = SPI, CSB, DRDY, START, CLK, `SDA_L`/`SCL_L`, `AUX6`/`AUX7`; `AUX0`…`AUX3`, `AREF` open; battery plug on the XIAO's underside BAT pads (polarity to confirm per module), VIN jumper battery/3V3; draft schematic + placement 20.2 × 22.5 mm (DRC 0) | A0 |

Status: A1–A8 folders exist with `README.md`, `description.yaml`, `jobs.kicad_jobset`,
a `.kicad_pro`, an empty `.kicad_pcb` and a **generated draft schematic** (parts, values,
nets by labels, DF40 pair; ERC clean apart from pin-type warnings from LCSC symbols).
`COM_MOD_PAK` is being laid out by hand: its schematic was patched in place
(`scripts/sch_patch.py COM_MOD_PAK`), the PCB still needs *Update PCB from Schematic*
(re-link by reference) and `CN1` moved to `B.Cu`. Generator: `scripts/boards.py`.
Parts to source: [`v3_parts.md`](v3_parts.md).

**Controller decision (2026-12):** keep both CTRL boards, A5 (nRF54L15 module AN54LV-15, BLE; switched from the nRF52840 to reuse the lyeons block) and A6 (ESP32-S3 chip-down, Wi-Fi + BLE), and compare them on hardware. The required sample rate is still open: twelve modules need ≈ 0.58 Mbit/s at 1 kSPS (BLE is enough with a good central) and ≈ 1.15 Mbit/s at 2 kSPS (Wi-Fi or USB). Options and link budget: [`img/ctrl_options.svg`](img/ctrl_options.svg). Placement drafts (2026-12, schematics and layouts styled on lyeons/device V6 and SA_S3_RHD2132): [`img/ctrl_placement_3d.png`](img/ctrl_placement_3d.png); they supersede the E73-era budget in `img/ctrl_floorplan.svg`.

## B. Existing projects / files to edit

| # | Path | Change | Blocks |
| --- | --- | --- | --- |
| B1 | `pcb/hmi/submodule/sensor/EMG_DAQ_ADS1292` (in progress) | Port the `emgvib` front end (ADS1292R, RLD, TPS7A02, ESD/clamp, `electrodeFilter` sheet, pogo contacts). **Done in the schematic:** DF40 H20 pair (`H-spi`), ADS1293 leftovers removed, internal ADS clock with bus `CLK` on a 0 Ω option, RLD electrode 2 × 200 kΩ in series, C0G filter (470 pF / 4.7 nF), `extRef` → `RLDINV` selector (DNP). **PCB routed (2026-11)**; the H20 order was rearranged around this board (`interfaces.md` §4). Still to do: add `plots/`, `jlcpcb/` | A0 |
| B2 | `pcb/hmi/submodule/v2/emgvib` | Move to `pcb/.archived/emgvib` once B1 and A7 exist; delete `_autosave-*` | B1, A7 |
| B3 | `pcb/hmi/communication/XIAO_COM` | Re-run jobset to rename plots from `XIAO_ADAPTER_*`; fix title block. Optional rev 1.1: replace the 1×10 header by the DF40 master pair so it takes v3 HMI boards and a bus board | — |
| B4 | `pcb/hmi/communication/MONO_CTRL` | Optional rev: DF40 master pair instead of single pins; otherwise README note "v2 stack only" | — |
| B5 | `pcb/hmi/communication/MONO_CTRL`, `XIAO_COM` | Optional move to `pcb/controller/node/` next to A5/A6; update `location:` and README links | — |
| B6 | `pcb/hmi/communication/COM_MOD` | README: bus v2 reference design; in a v3 chain only with the v3 firmware (C1 `COM_MOD` build), limits in bus §4.2 (no shared clock, no `START`, submodule I²C on the shared bus); no hardware change | C1 |
| B7 | `pcb/controller/shield/S_XIAO`, `S_PICO`, `S_TEENSY4` | README note: usable as head of a v3 chain with updated controller firmware; no `AUX3` clock, no bus 3V3 sense, DAC on the shared bus (bus §4.2) | C3 |
| B8 | `pcb/tool/bridge/BUS_CONN` | Add the 2×9 IDC footprint variant next to the two FPC | A4 |
| B9 | `pcb/tool/flexBracelet` | Confirm pad set = 18-way v2 order; add the STOP break between node positions if the flex is used as the bus | — |
| B10 | v2 submodules (`EMG_DAQ_ADS1293`, `EMG_DAQ_ADS1298`, `EMG_INA331*`, `IMU_ICM2094`, `FES_AO4882`, `VIB_STSPIN240`) | **No change required**: they stack under a v3 master through `ADPT_V2` (`H-v2` profile). Optional on next spin: DF40 H20 pair (`DRDY` pin 7, `START` pin 1) | — |
| B11 | `docs/bus/README.md`, `docs/bus/interfaces.md` | Fill measured `t_sel` (§5.1), `t_enum` (§8.14) and `t_guard` (§8.15); close connector choice (§8.9) after A3/A4 tests; freeze IDC ribbon pitch | A3, A4 |
| B12 | `README.md` | Catalog table: add A1, A2, A5, A6, A7, B1 | boards |
| B13 | `scripts/extractJSON.py` | Still walks `../KiCad/`; point it to `../pcb/` | — |
| B14 | `scripts/bundles.json` | Bundles: "EMG+VIB mono node" (B1 + A7 + A5 or A6), "v3 chain node" (A1 or A2 + A3 or A4 + B1) | — |
| B15 | `docs/initialisation/README.md` | Add general-call re-enumeration and `0x08 + n` client address once in firmware | C1–C3 |

## C. Outside this repository

| # | Repo | Change |
| --- | --- | --- |
| C1 | `hc32l110_clvhd` | `set_address()` writes the SLG46826 LUTs over the private link (A2); enumeration per bus §4.2: `STOP_OUT`/`SDA` on `SCL` ↓, counter saturating at 32, no LED refresh until addressed (also reflash v2 `COM_MOD`); general-call re-enumeration (`0x06`) and synchronous start/stop (`0x0A`/`0x0C` drive H20 `START`, bus §5.5); client address `0x08 + n`; node LEDs driven locally, set over I²C (bus §6); a second build for the v2 `COM_MOD` (HC32L110 + 74HC688, no GreenPAK) so v2 nodes can join v3 chains |
| C2 | new PIC16F13145 firmware | Port of the enumeration state machine, CLB bitstream with `CLBSWIN` address, MSSP client, general-call `0x06`/`0x0A`/`0x0C` as C1, same register map as C1 |
| C3 | controller firmware (nRF / ESP) | Enumeration driver (`t_enum` phases, commit pulse, `EDGE_MAX`), synchronous start (`0x0A`) and read `t_guard` after the head's `DRDY`, bus outputs high-impedance until `STOP_IN` reads high (bus 3V3 sense), COM traffic and general calls only with `A0…A4 = 0` (bus §5.2), private second I²C bus for its own devices, select + `t_sel`, PCA9306-aware I²C access, USB/BLE/Wi-Fi transport for the comparison |
| C4 | shared register map | One document used by C1, C2, C3; includes the AUX routing registers of the COM (bus §8.13) |

## Suggested order

1. **A0** footprints and templates — done.
2. **B1** (sensing module, `EMG_DAQ_ADS1292`) — routed.
3. **A5 / A6** (MCU module): standalone node; validates the sensing module on hardware and heads every
   other setup. Give it a timer output on `CLK` and four GPIO on `AUX0`…`AUX3`.
4. **A7** (I²C module): node + I²C module.
5. **A9** (flex carrier): flex array, once the decoder and the oscillator are drawn.
6. **A1 / A2 + A4** (communication module + bus board): the bus chain, clock on `AUX3`.
7. **B11–B15** documentation and catalog as boards land.
