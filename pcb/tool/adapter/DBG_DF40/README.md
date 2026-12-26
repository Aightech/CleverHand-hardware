# DBG_DF40 — DF40 debug breakout

Passive debug board for the v3 DF40 stack joint: a DF40 receptacle (DS, `CN1`) on the top face and a DF40 header (DP, `CN2`) underneath, both on the H20 map and passed pin-to-pin (as an HMI board), with every pin also brought out on two 1×10 2.54 mm rows. Nothing on the board drives a line.

![top](plots/DBG_DF40_top.png) ![bottom](plots/DBG_DF40_bottom.png)

## Uses

- **In-line probe:** CTRL / DBG_DF40 / EMG module stacked; a logic analyser or scope on the rows while the stack runs.
- **CTRL alone:** plugs under a CTRL (its DP) or onto a flex slot (DP) with `CN1`, to probe or drive the H20 lines from the bench.
- **Module alone:** an EMG module plugs onto `CN2`; run it from an ESP32 / Pico devkit on jumper wires, one module at a time.
- **Breadboard:** the two rows are 15.24 mm (0.6") apart and straddle a breadboard's centre channel.

## Pinout

`J1` carries H20 pins 1–10, `J2` pins 11–20 (`J1` pin 1 = H20 1 = `START`, square pad). The front silkscreen gives the H20 names; the back gives the B20 names of the same pins, for use under a bus board (B20 face, `docs/bus/interfaces.md` §4).

| H20 pin | Net | Row | | H20 pin | Net | Row |
| :-: | --- | --- | --- | :-: | --- | --- |
| 1 | `START` | J1-1 | | 11 | `SDA_L` | J2-1 |
| 2 | `CLK` | J1-2 | | 12 | `SCL_L` | J2-2 |
| 3 | `CSB` | J1-3 | | 13 | `AUX0` | J2-3 |
| 4 | `PICO` | J1-4 | | 14 | `AUX1` | J2-4 |
| 5 | `SCLK` | J1-5 | | 15 | `AUX2` | J2-5 |
| 6 | `POCI` | J1-6 | | 16 | `GND` | J2-6 |
| 7 | `DRDY` | J1-7 | | 17 | `VIN` | J2-7 |
| 8 | `GND` | J1-8 | | 18 | `AUX3` | J2-8 |
| 9 | `3V3` | J1-9 | | 19 | `AUX6` | J2-9 |
| 10 | `AREF` | J1-10 | | 20 | `AUX7` | J2-10 |

## Board

- 48.4 × 19.6 mm, 2 layers, 1.6 mm. The DF40 pair sits at one end, the rows start 18 mm from it: beyond the CTRL and EMG outlines, so the board can sit in-line with the rows outside the stack.
- Each connector fans out on its own layer (DS on F.Cu, DP on B.Cu) straight to the row pads, no vias, 45° chamfered corners; 0.2 mm tracks, 0.15 mm clearance; GND poured on both faces.
- Stack height: one more DF40 pair (2.0 mm) plus the 1.6 mm board when used in-line.
- BOM / assembly: `CN1` (DF40C(2.0)-20DS-0.4V, C597932) on the top, `CN2` (DF40C-20DP-0.4V, C424637) on the bottom: two-sided assembly. `J1`/`J2` are hand-soldered 1×10 2.54 mm headers (not in the BOM / CPL); fit them pins down for a breadboard, pins up for clips.

## Generation

Schematic from `scripts/boards.py` (`dbg_df40`), layout from `scripts/dbg_layout.py` (placement, routing, pour, silkscreen, title block). The silkscreen was then edited by hand (2026-12-22), so the board is listed in `HANDEDITED`: the layout script only rebuilds it with `--force`, which discards those edits.
