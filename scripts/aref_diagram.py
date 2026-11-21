"""Draw docs/img/aref_owner.svg: the two uses of AREF, why they clash, and the one-owner-per-setup rule.
usage: python3 scripts/aref_diagram.py docs/img/aref_owner.svg"""
import sys

W, H = 980, 930
INK, DIM = "#222", "#666"
C_AREF, C_DAC, C_RLD, C_BAD, C_OK, C_OPEN = "#7a4fb0", "#3a6ea5", "#5a9e4b", "#c0392b", "#2e8b3a", "#999"
out = []
def add(s): out.append(s)
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def text(x, y, s, size=12, fill=INK, anchor="start", weight="normal"):
    add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{esc(s)}</text>')
def line(x1, y1, x2, y2, c=INK, w=1.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{d}/>')
def rect(x, y, w, h, fill, stroke="none", op=1.0, rx=4, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}"{d}/>')
def box(x, y, w, h, title, lines, c):
    rect(x, y, w, h, c, c, 0.10)
    text(x + 10, y + 20, title, 13, c, weight="bold")
    for i, s in enumerate(lines): text(x + 10, y + 38 + 15 * i, s, 11, INK)
def link(x, y, label, state):
    """small vertical link (resistor / jumper) centred on x between y and y+26"""
    c = {"fit": C_OK, "open": C_OPEN, "cut": C_BAD}[state]
    rect(x - 7, y, 14, 26, "#fff", c, 1, 2, None if state == "fit" else "3 2")
    text(x + 12, y + 12, label, 11, INK, weight="bold")
    text(x + 12, y + 25, {"fit": "fitted", "open": "open (default)", "cut": "cut"}[state], 10, c, weight="bold")
def badge(x, y, n):
    add(f'<circle cx="{x}" cy="{y}" r="10" fill="{C_BAD}"/>'); text(x, y + 4, str(n), 12, "#fff", "middle", "bold")
def chip(x, y, s, c):
    w = 7 * len(s) + 14
    rect(x, y - 13, w, 18, c, c, 0.15, 9); text(x + w / 2, y, s, 11, c, "middle", "bold"); return w

add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">')
rect(0, 0, W, H, "#ffffff", rx=0)
text(24, 32, "AREF: one shared line, two incompatible uses", 19, INK, weight="bold")
text(24, 52, "v2 uses AREF as a DC reference set by the controller DAC; v3 ADS1292 modules use it to share one right-leg drive (RLD). Both on one line do not mix.", 12, DIM)

# ---------------- panel A: the clash
py = 70
rect(14, py, W - 28, 395, "#fbeeee", "#e3b5b0", rx=8)
text(28, py + 24, "A — the clash: everything fitted at once", 15, C_BAD, weight="bold")
ya = py + 205                                   # AREF wire
line(60, ya, 860, ya, C_AREF, 4)
text(64, ya - 8, "AREF", 13, C_AREF, weight="bold")
line(860, ya, 950, ya, C_AREF, 4, "8 5")
text(948, ya + 20, "cable to the", 10, DIM, "end"); text(948, ya + 33, "next nodes (FFC)", 10, DIM, "end")
# DAC (above)
box(40, py + 50, 180, 74, "CTRL: MCP4728 DAC", ["drives a fixed voltage,", "e.g. 1.65 V, low impedance"], C_DAC)
line(130, py + 124, 130, py + 160, C_DAC); link(130, py + 160, "0 Ω", "fit"); line(130, py + 186, 130, ya, C_DAC)
# two ADS modules (above)
for i, (x0, role) in enumerate(((380, "leader: R10 fitted, RLD amp on"), (620, "follower: RLD amp off"))):
    box(x0, py + 50, 220, 74, f"EMG_DAQ_ADS1292 #{i + 1}", ["RLDINV = RLD amplifier's", "summing node · " + role.split(':')[0]], C_RLD)
    line(x0 + 110, py + 124, x0 + 110, py + 160, C_RLD); link(x0 + 110, py + 160, "R23", "fit"); line(x0 + 110, py + 186, x0 + 110, ya, C_RLD)
# v2 reference user (below)
line(250, ya, 250, ya + 22, C_DAC); link(250, ya + 22, "extRef", "fit"); line(250, ya + 48, 250, ya + 66, C_DAC)
box(160, ya + 66, 200, 62, "v2 board via ADPT_V2", ["INA331 REF / ADS1293 RLDREF /", "STSPIN240 Vref, with 1 µF decoupling"], C_DAC)
# callouts
badge(105, py + 173, 1); badge(380, ya + 100, 2); badge(905, ya - 22, 3)
for i, (n, a, b) in enumerate((
    (1, "The DAC holds the summing node at its own voltage: the RLD loop", "loses control and stops rejecting common-mode noise."),
    (2, "The 1 µF decoupling a reference user puts on AREF lands on the", "summing node: the RLD loop slows down or oscillates."),
    (3, "In a bus chain the summing node would run the whole FFC, beside", "the AUX3 ADC clock and SDA, and pick up both."),
)):
    yy = ya + 40 + 40 * i
    badge(432, yy - 4, n); text(450, yy, a, 11.5, INK); text(450, yy + 15, b, 11.5, INK)

# ---------------- panel B: the rule
py = 480
rect(14, py, W - 28, 435, "#eef6ec", "#b5d6ad", rx=8)
text(28, py + 24, "B — the rule: one owner per setup; every link open by default (ADPT_V2: bridged, v2 behaviour)", 15, C_OK, weight="bold")
cards = [
    ("Setup uses AREF as a DC reference", C_DAC, [
        ("CTRL DAC 0 Ω", "fit"), ("ADPT_V2 AREF jumper", "bridged"), ("v2 extRef jumpers", "close on users"),
        ("ADS1292 R23", "open"), ("decoupling", "10 Ω + 1 µF per user")],
        ["v2 boards, INA331, STSPIN240 Vref,", "or any chain whose nodes need a bias"]),
    ("Setup uses AREF as the RLD bus", C_RLD, [
        ("CTRL DAC 0 Ω", "open"), ("ADPT_V2 AREF jumper", "cut"), ("leader ADS", "R10 + R23 fitted"),
        ("follower ADS", "R10 off, R23 fitted"), ("decoupling", "none on AREF")],
        ["one stack (sensing + I²C module + MCU)", "or the flex carrier (12 modules)"]),
    ("Bus chain", C_AREF, [
        ("every node's ADS", "R10 fitted, R23 open"), ("RLD", "own per node"), ("cable AREF", "DC ref or unused"),
        ("ADPT_V2 jumper", "as the cable use"), ("RLD over the cable", "never")],
        ["each node drives its own RL electrode", "no summing node leaves a stack"]),
]
cw, gap, x0 = 296, 14, 28
for i, (title, c, rows, foot) in enumerate(cards):
    x = x0 + i * (cw + gap); y = py + 44
    rect(x, y, cw, 300, "#fff", c, 1, 6)
    rect(x, y, cw, 30, c, c, 0.15, 6)
    text(x + 12, y + 20, title, 13, c, weight="bold")
    for j, (k, v) in enumerate(rows):
        yy = y + 62 + 38 * j
        text(x + 12, yy, k, 12, INK)
        good = v not in ("open", "cut", "never", "none on AREF")
        chip(x + 12, yy + 20, v, C_OK if good else (C_BAD if v in ("cut", "never") else C_OPEN))
    for j, s in enumerate(foot): text(x + 12, y + 262 + 15 * j, s, 11, DIM)
text(28, py + 372, "Each board declares in description.yaml   aref: none | ref-source | ref-user | rld", 12, INK, weight="bold")
text(28, py + 392, "A setup holds either ref-source / ref-user boards or rld boards, never both. Only the owner's links are fitted; every other board keeps its link open.", 11.5, INK)
text(28, py + 410, "Changing the use of AREF is a soldering job (0 Ω, solder jumper), never a firmware setting, so a wrong default cannot hurt the RLD loop.", 11.5, INK)
add("</svg>")
open(sys.argv[1], "w").write("\n".join(out))
