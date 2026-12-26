#!/bin/sh
# Rebuild the 3D model of the sensing module mated under a controller (pcb/config_file/clvhd_stack.3dshapes/EMG_DAQ_ADS1292_mated.stpZ).
# The module board is exported with its parts, origin at its CN1 (DF40 receptacle, top face); a controller's CN2 (DF40 plug,
# bottom face) carries it as a second model with rotate (180 0 0) and offset z 2.8 = 2.0 mm stacking height + 0.8 mm board.
# Run again whenever the module layout changes.
set -e
cd "$(dirname "$0")/.."
M=pcb/hmi/submodule/sensor/EMG_DAQ_ADS1292/EMG_DAQ_ADS1292.kicad_pcb
OUT=pcb/config_file/clvhd_stack.3dshapes/EMG_DAQ_ADS1292_mated.stpZ
XY=$(python3 -c "
import re
t=open('$M').read()
f=[b for b in re.split(r'\n\t\(footprint ',t)[1:] if '\"Reference\" \"CN1\"' in b][0]
a=re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)',f); print(a.group(1)+'x'+a.group(2))")
TMP=$(mktemp -d)
kicad-cli pcb export step --subst-models --no-dnp -f --user-origin="${XY}mm" -o "$TMP/module.step" "$M"
gzip -9 -c "$TMP/module.step" > "$OUT"
rm -r "$TMP"
echo "wrote $OUT (origin at CN1 $XY)"
