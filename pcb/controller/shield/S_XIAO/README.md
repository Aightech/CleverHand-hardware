# S_XIAO — XIAO ESP32-S3 shield

Controller shield for the v2 CleverHand bus. A Seeed XIAO ESP32-S3 replaces the Teensy of `S_TEENSY4` on the same 18-way cable, and a LiPo plug with an on/off switch lets the bracelet run without a wire.

![top](plots/S_XIAO_top.png) ![bottom](plots/S_XIAO_bottom.png)

**Status: v1.1, not built or tested yet.** Design notes: [S_XIAO v1.1 design](../../../../docs/superpowers/specs/2026-12-25-s-xiao-v1.1-design.md).

## Board

- 20 × 27 mm, 2 layers, 0.8 mm. The XIAO is soldered flat on the back, every other part is on the front.
- Use the XIAO ESP32-S3 or ESP32-S3 Sense. The Plus has its battery pads elsewhere and does not fit.
- Hand-soldered, not in the BOM / CPL: `U2` (XIAO), `J1` and `J3` (2.54 mm surface-mount headers).

## Pinout

| XIAO | Signal | FPC1 pin | | XIAO | Signal | FPC1 pin |
| :-: | --- | :-: | --- | :-: | --- | :-: |
| `D0` | `A0` | 5 | | `D7` | `IO1` | 13 |
| `D1` | `A1` | 6 | | `D8` | `SCLK` | 12 |
| `D2` | `A2` | 7 | | `D9` | `POCI` | 10 |
| `D3` | `A3` (or Sync, `JP2`) | 8 | | `D10` | `PICO` | 11 |
| `D4` | `SDA` | 15 | | `3V3` | `+3.3V` | 2 |
| `D5` | `SCL` | 16 | | `GND` | `GND` | 3 |
| `D6` | `A4` (or `IO2`, `JP1`) | 9 | | | | |

FPC1 pin 14 is `IO2`, pin 18 is the electrode reference (`REF`), pins 1, 4 and 17 are not used.

| Header | Pin 1 | Pin 2 |
| --- | --- | --- |
| `J1` | `Vcc`: the XIAO's 5V pin, not the battery | `REF` |
| `J3` | `Sync` | `GND` |

## Jumpers

| `JP2` (`D3`) | `JP1` (`D6`) | Modules | Freed |
| --- | --- | :-: | --- |
| 1-2 (default, `a3`) | 1-2 (default, `a4`) | 31 | none |
| 1-2 | 2-3 (`IO2`) | 15 | `IO2` |
| 2-3 (`Sync`) | either | 7 | Sync (and `IO2` if `JP1` is on 2-3) |

Cut the 1-2 bridge before bridging 2-3, and set the same address pins in the firmware (`CLVHD_ADDRESS_PINS`).

## Battery

- `J4` (Molex Pico-EZmate) takes a 1S LiPo. **Check the polarity of the plug against the `+` and `-` marks before connecting it.**
- `SW1`: `1` = on, `0` = off. Leave it on for a full charge over USB-C.
- The `BAT+` / `BAT-` slots connect to the XIAO's battery pads, after the switch. Never connect a battery there while another one is on `J4`.
- The XIAO supplies at most 650 mA on 3.3 V from a battery. With 13 modules, turn the module LEDs off or dim them (power budget in the design notes).

## Schematic

![schematic](plots/S_XIAO.svg)
