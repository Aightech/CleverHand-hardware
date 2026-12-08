# EMG ADS1292 Module
This module is a data acquisition module that embeds the ADS1292 analog front-end. It is responsible for acquiring the EMG signals from the electrodes.

> **Status (v3, routed 2026-11):** DF40 stack joint (`CN1` receptacle on top,
> `CN2` header underneath, face H20, `H-spi` profile). The H20 order was
> rearranged around this board so pins 1–7 follow the ADS1292R pins 16–22 (see
> [`docs/bus/interfaces.md`](../../../../../docs/bus/interfaces.md) §4). The
> ADS1292R runs on its internal clock; the bus `CLK` reaches its `CLK` pin
> through a 0 Ω option. RLD electrode behind 2 × 200 kΩ in series; C0G input
> filter (470 pF to GND, 4.7 nF differential).

## H20 lines used

| H20 pin | Line | Use |
| :-: | --- | --- |
| 1 | `START` | ADS1292R `START` (can be shared by every ADC of a setup) |
| 2 | `CLK` | optional external clock, through a 0 Ω option |
| 3 | `CSB` | chip-select (one ADC board per node) |
| 4, 5, 6 | `PICO`, `SCLK`, `POCI` | SPI |
| 7 | `DRDY` | ADS1292R data-ready (push-pull, not shared) |
| 8, 16 | `GND` | ground |
| 9 | `3V3` | supply of the local LDOs |
| 10 | `AREF` (`extRef`) | shared RLD: joins `RLDINV` of several boards through `R23` (DNP by default) |

`SDA_L`/`SCL_L`, `AUX0`…`AUX3`, `AUX6`, `AUX7` and `VIN` pass through unused.

## Reference and right-leg drive options

![Reference and RLD options](../../../../../docs/img/ads_reference_rld.svg)

| Use | Fit | Remove | Firmware |
| --- | --- | --- | --- |
| Two independent channels (default) | `R1`, `R7` | `R2`, `R5` | — |
| One common reference on `J1` | `R2`, `R5` | `R1`, `R7` | — |
| Single module, own RLD | `R10` | `R23` | RLD on |
| Shared RLD, first module (leader) | `R10`, `R23` | — | RLD on, `J2` on the skin |
| Shared RLD, other modules (followers) | `R23` | `R10` | RLD amplifier off, channels summed into RLD (`RLD_SENS`) |
| Internal clock (default) | `R4` | `R24` | `CLK_EN` = 0 if `CLK` is driven by another board |
| External clock from H20 `CLK` (synchronous modules) | `R24`, `R14` | `R4` | `CLK_DIV` to match 512 kHz / 2.048 MHz |

Several modules sampling together must share one clock (`R24` + `R14`): a shared
`START` alone does not keep separate internal oscillators in step.

## Electrical Schematic
![EMG_DAQ_ADS1292_sch](plots/EMG_DAQ_ADS1292.svg)

## PCB Layout
|top view|side view|
|---|---|
 | ![EMG_DAQ_ADS1292_pcb](plots/pcb_svg/EMG_DAQ_ADS1292-Front.svg) | ![EMG_DAQ_ADS1292_pcb](plots/pcb_svg/EMG_DAQ_ADS1292-Back.svg) |


## 3D Model
[EMG_DAQ_ADS1292_3D](plots/EMG_DAQ_ADS1292_pcb.stl)

## Used in

- [`BRACELET_FLEX12_ESP32S3`](../../../../setup/BRACELET_FLEX12_ESP32S3): flex bracelet, 12 sensing modules + CTRL_ESP32S3 on FLEX_ADS12 (bill of boards, assembly options, 3D model, firmware sequence).
