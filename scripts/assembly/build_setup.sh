#!/usr/bin/env bash
# Build the BRACELET_FLEX12 setup STEP files and renders from the boards in this repository.
#   usage: scripts/assembly/build_setup.sh OUTDIR [CTRL_ESP32S3|CTRL_NRF54L15]
# Needs kicad-cli 10, system python3 with pcbnew, and flexviz (FLEXVIZ, default ~/dev/tools/flexviz)
# with its .venv (build123d / OCP, pyvista). See pcb/setup/BRACELET_FLEX12_ESP32S3/README.md.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"; CTRL="${2:-CTRL_ESP32S3}"
FLEXVIZ="${FLEXVIZ:-$HOME/dev/tools/flexviz}"; PY="$FLEXVIZ/.venv/bin/python"
W="$OUT/work"; mkdir -p "$W"
NAME="BRACELET_FLEX12_${CTRL#CTRL_}"

# 1. board copies with absolute model paths + DF40 joint data
python3 "$HERE/prep_boards.py" "$W" "$CTRL" 2>/dev/null | grep -v '^$' || true
org() { python3 -c "import json;p=json.load(open('$W/pads.json'))['$1']['$2']['pos'];print('%gx%gmm'%(p[0],p[1]))"; }

# 2. per-board STEP: module and CTRL with their origin on the mating connector, flex folded by flexviz
step() { rm -f "$2"; kicad-cli pcb export step --subst-models --no-dnp -f --user-origin="$3" -o "$2" "$1" >/dev/null 2>&1 || true
         [ -s "$2" ] || { echo "STEP export failed: $1" >&2; exit 1; }; }
step "$W/EMG_DAQ_ADS1292.kicad_pcb" "$W/EMG_DAQ_ADS1292.step" "$(org ads CN1)"
step "$W/$CTRL.kicad_pcb" "$W/$CTRL.step" "$(org ctrl CN2)"
"$PY" "$FLEXVIZ/plugins/com_github_aightech_flexviz/step_export_cli.py" "$W/FLEX_ADS12.kicad_pcb" "$W/FLEX_ADS12_folded.step" \
      --backend ocp --include-models >/dev/null

# 3. setup STEP variants
B="$PY $HERE/build_setup_step.py $W"
$B "$OUT/$NAME.step"
$B "$OUT/${NAME}_noIDC.step" --exclude flex:PinHeader_2x
$B "$OUT/${NAME}_noADSpins.step" --exclude ads:PinHeader_1x01
$B "$OUT/${NAME}_noIDC_noADSpins.step" --exclude flex:PinHeader_2x --exclude ads:PinHeader_1x01

# 4. renders
"$PY" "$HERE/render_step.py" "$OUT/$NAME.step" "$OUT/$NAME.png"
"$PY" "$HERE/render_step.py" "$OUT/${NAME}_noIDC_noADSpins.step" "$OUT/${NAME}_noIDC_noADSpins.png"
ls -la "$OUT"
