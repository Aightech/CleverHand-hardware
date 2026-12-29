---
name: verify
description: Use after changing anything under pcb/ in CleverHand-hardware (schematic, layout, shared library, description.yaml) or a script that writes boards, and before saying a board change is done, committing it, or preparing manufacturing files.
---

# Verify a board change

```bash
python3 scripts/verify.py                # boards that differ from HEAD (before a commit)
python3 scripts/verify.py --base main    # everything the branch changed
python3 scripts/verify.py COM_MOD S_XIAO # named boards
python3 scripts/verify.py --all          # every board, about 40 s; needed when pcb/config_file changed
```

It runs ERC, DRC with schematic / PCB parity, the DF40 stack pin check and the `description.yaml` rules on copies, and compares with the base revision. For any other `kicad-cli` command, work on your own copy of `pcb/`: in the source tree it rewrites `.kicad_prl` files.

## Reading the result

| Output | Meaning |
|---|---|
| `NEW ERRORS` (exit 1) | The change added them. Fix each one, or explain to the user why it is intended. |
| `NOT RUN` (exit 2) | That check did not happen. Report it as not run, never as passed. |
| `already there` | Old errors. Several boards have them, some layouts are unfinished. Give the count, do not fix them unasked. |
| `unconnected` | Pads of one net with no copper between them: a deleted or missing track. |
| `metadata` | `description.yaml` breaks a rule. If the file does not parse, its other fields are not checked at all. |
| `parity` | The PCB does not match the schematic: *Update PCB from Schematic* is still to do in KiCad. |
| `clearance` / `solder_mask_bridge` against a `Zone` | Usually stale copper fills. The user refills the zones (key B) in KiCad and saves; then run again. |
| `stack ... deviations` | DF40 pins that differ from the B20 / H20 face maps. Legitimate on some boards (unused pins, `SYS` for `VIN`, the flex carrier); check any new one against `docs/bus/interfaces.md`. |

A board that is not in the base must reach zero errors, apart from unfinished work the user knows about.

## What the script cannot see

1. Open the exported PDFs whose paths it prints: `_sch.pdf` for a schematic change, `_pcb.pdf` for a layout change. Look at what you changed. Error counts alone never prove a board.
2. If the change touches electrodes, RLD or `FES_AO4882` (current into skin): say what limits the current when any single part fails, and ask the user to review it.
3. If a face map, the cable order or a module option changed: regenerate the diagrams (commands in `docs/v3_iteration.md`) and update `docs/bus/`.
4. `readiness`: the script checks that the QC files exist, not that they report a pass. Read them.
5. ERC and DRC warnings are left out, except parity.
6. Noise, bandwidth, gain and drift are only proven by a measurement on a real board.

## Report

Per board: new, already there and gone counts, what you saw in the PDF, what was not run. Then the verdict: good to commit, not good to commit, or not proven, with the reason.
