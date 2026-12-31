#!/usr/bin/env bash
# Build a JLCPCB panel of a board with KiKit: panel board, gerber zip, SVG preview.
# Assembly: upload the single-board BOM / CPL of the board release, JLC maps them onto the panel.
#   usage: scripts/panel/panelize.sh OUTDIR [BOARD]          (BOARD default: EMG_DAQ_ADS1292)
# The panel layout comes from scripts/panel/<BOARD>_<layout>.json (KiKit preset).
# KiKit runs from a venv that sees the system pcbnew (KiCad 10); KIKIT_VENV overrides its location.
# EMG_DAQ_ADS1292_4x3: 4 x 3 boards, 5 mm tabs on the board sides only (top / bottom milled free,
# 1 mm mill radius), V-cuts 0.25 mm outside the board edge on the tabs (side test pins keep the
# 0.4 mm JLC copper-to-V-cut rule), 5 mm frame stretched to JLC's 70 x 70 mm V-cut minimum,
# 3 tooling holes 2 mm, 3 fiducials 1 mm at 3.85 mm from the edge, marking on the rails.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"; BOARD="${2:-EMG_DAQ_ADS1292}"
declare -A SRC=([EMG_DAQ_ADS1292]=pcb/hmi/submodule/sensor/EMG_DAQ_ADS1292)
declare -A LAYOUT=([EMG_DAQ_ADS1292]=4x3)
D="$ROOT/${SRC[$BOARD]}"; L="${LAYOUT[$BOARD]}"; NAME="${BOARD}_panel_$L"
VENV="${KIKIT_VENV:-$HOME/.cache/cleverhand-kikit}"
if [ ! -x "$VENV/bin/kikit" ]; then
  python3 -m venv --system-site-packages "$VENV"
  "$VENV/bin/pip" install -q "kikit==1.8.1"
fi
# 1. panel
"$VENV/bin/kikit" panelize -p :jlcTooling -p "$HERE/${BOARD}_$L.json" "$D/$BOARD.kicad_pcb" "$OUT/$NAME.kicad_pcb" 2>&1 \
  | grep -v -E "m_choices|Debug" || true
rm -f "$OUT/~$NAME.kicad_pro.lck"
python3 "$HERE/panel_cleanup.py" "$OUT/$NAME.kicad_pcb" 2>&1 | grep -v -E "m_choices|Debug|swig" || true
# 2. fab: gerbers + drill zip (KiKit, JLC naming)
"$VENV/bin/kikit" fab jlcpcb --no-drc "$OUT/$NAME.kicad_pcb" "$OUT/fab" 2>&1 | grep -v -E "m_choices|Debug|swig" || true
rm -f "$OUT/${NAME}_gerber.zip"; (cd "$OUT/fab/gerber" && zip -q -9 "$OUT/${NAME}_gerber.zip" *); rm -rf "$OUT/fab"   # flat zip, as JLC expects
# 3. preview
kicad-cli pcb export svg --mode-single -l Edge.Cuts,F.SilkS,F.Mask --exclude-drawing-sheet --fit-page-to-board \
  -o "$OUT/$NAME.svg" "$OUT/$NAME.kicad_pcb" >/dev/null 2>&1 || true
ls -1 "$OUT"
