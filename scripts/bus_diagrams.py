"""Draws the v3 bus diagrams in docs/img from the face maps in boards.py.
Usage: python3 scripts/bus_diagrams.py   (writes stack_pinout.svg, node_stacking.svg, bus_overview.svg, ads_reference_rld.svg)
Plain SVG, no dependency; re-run after any change to B20/H20 or to the ADS1292 option resistors."""
import os, sys
from html import escape
sys.path.insert(0, os.path.dirname(__file__))
from boards import B20, H20
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "img")

# ---- palette (same as the earlier hand-made diagrams)
PANEL = "#262626"; CELL = "#3a3a3a"; TXT = "#e8e8e8"; DIM = "#a8a8a8"; INK = "#111111"
COL = {"pwr": "#82b366", "vin": "#e3c800", "spi": "#d79b00", "adr": "#9673a6", "i2c": "#1ba1e2",
       "stp": "#bbbbbb", "ref": "#e51400", "aux": "#6c8ebf", "ctl": "#d16fb0", "adc": "#00b3a4", "nc": "#666666"}
LEGEND = [("pwr", "Power 3V3 / GND"), ("vin", "VIN (battery / 5 V, actuators)"), ("spi", "SPI SCLK PICO POCI"),
          ("adr", "Address A0…A4 (bus side only)"), ("i2c", "I²C: shared SDA/SCL, node-local SDA_L/SCL_L"),
          ("stp", "STOP in / out (chained)"), ("ref", "AREF: shared reference / RLD link"),
          ("aux", "AUX: AUX0…3 on the cable (AUX3 = chain CLK), AUX6/7 node-local"), ("ctl", "CSB, CLK (node-local)"),
          ("adc", "DRDY, START (node-local, ADC)")]
def group(n):
    if n in ("GND", "3V3"): return "pwr"
    if n == "VIN": return "vin"
    if n in ("SCLK", "PICO", "POCI"): return "spi"
    if n[0] == "A" and n[1:].isdigit(): return "adr"
    if n in ("SDA", "SCL", "SDA_L", "SCL_L"): return "i2c"
    if n.startswith("STOP"): return "stp"
    if n == "AREF": return "ref"
    if n.startswith("AUX"): return "aux"
    if n in ("CSB", "CLK"): return "ctl"
    if n in ("DRDY", "START"): return "adc"
    return "nc"

class Svg:
    def __init__(s, w, h, title):
        s.w, s.h, s.items = w, h, []
        s.text(w / 2, 34, title, 19, INK, "middle", bold=True)
    def add(s, x): s.items.append(x)
    def rect(s, x, y, w, h, fill, stroke="none", sw=1.5, rx=3, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')
    def text(s, x, y, t, size=12, fill=TXT, anchor="start", bold=False, italic=False):
        st = (' font-weight="bold"' if bold else "") + (' font-style="italic"' if italic else "")
        s.add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}"{st}>{escape(t)}</text>')
    def lines(s, x, y, ts, size=12, fill=TXT, step=None, **k):
        step = step or size * 1.45
        for i, t in enumerate(ts): s.text(x, y + i * step, t, size, fill, **k)
    def line(s, x1, y1, x2, y2, col, sw=2, dash=None, arrow=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#m{col[1:]})"' if arrow else ""
        s.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{sw}"{d}{m}/>')
    def path(s, d, col, sw=2, dash=None, arrow=False):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#m{col[1:]})"' if arrow else ""
        s.add(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}"{da}{m}/>')
    def panel(s, x, y, w, h, title, head="#dae8fc", stroke="#6c8ebf"):
        s.rect(x, y, w, h, PANEL, "#555", 1, 2)
        s.rect(x, y, w, 30, head, stroke, 1.5, 2)
        s.text(x + w / 2, y + 20, title, 14, INK, "middle")
    def box(s, x, y, w, h, t1, t2=None, fill=CELL, stroke="#777", col=TXT, size=13):
        s.rect(x, y, w, h, fill, stroke, 1.2)
        if t2 is None: s.text(x + w / 2, y + h / 2 + size * 0.35, t1, size, col, "middle")
        else:
            s.text(x + w / 2, y + h / 2 - 3, t1, size, col, "middle")
            s.text(x + w / 2, y + h / 2 + 12, t2, 10.5, DIM if col == TXT else col, "middle")
    def legend(s, x, y, keys=None, size=12, cols=1, colw=290):
        L = [l for l in LEGEND if keys is None or l[0] in keys]; per = -(-len(L) // cols)
        for i, (k, t) in enumerate(L):
            xx, yy = x + (i // per) * colw, y + (i % per) * 20
            s.line(xx, yy - 4, xx + 24, yy - 4, COL[k], 2.5, "6 3")
            s.text(xx + 32, yy, t, size, INK)
    def save(s, name):
        marks = "".join(f'<marker id="m{c[1:]}" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">'
                        f'<path d="M0,0 L7,3.5 L0,7 z" fill="{c}"/></marker>' for c in set(COL.values()) | {TXT, DIM})
        body = "\n".join(s.items)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" '
               f'font-family="Helvetica, Arial, sans-serif"><defs>{marks}</defs>'
               f'<rect width="{s.w}" height="{s.h}" fill="#ffffff"/>\n{body}\n</svg>\n')
        open(os.path.join(OUT, name), "w").write(svg); print("wrote", name)

# ======================================================================== stack_pinout
def face_grid(s, x, y, names, title, sub, cw=50, ch=46):
    """2 x 10 grid as seen from the top: row 1 = pins 1..10, row 2 = pins 20..11, so pin k sits above pin 21-k"""
    s.text(x, y - 12, title, 14, TXT, bold=True); s.text(x + 10 * (cw + 4) - 4, y - 12, sub, 11, DIM, "end")
    for col in range(10):
        for row, pin in ((0, col + 1), (1, 20 - col)):
            n = names[pin - 1]; c = COL[group(n)]
            cx, cy = x + col * (cw + 4), y + row * (ch + 6)
            s.rect(cx, cy, cw, ch, CELL, c, 2.2)
            s.text(cx + cw / 2, cy + ch / 2 + 2, n, 12 if len(n) < 7 else 9.5, TXT, "middle", bold=True)
            s.text(cx + cw - 4, cy + ch - 5, str(pin), 9, DIM, "end")

def stack_pinout():
    s = Svg(1240, 600, "DF40 stack joint — two 20-pin face maps, 0.4 mm pitch, receptacle on top, header underneath")
    s.panel(30, 60, 1180, 360, "Face maps (top view, pin 1 top-left; pin k faces pin 21 − k across the two rows)")
    face_grid(s, 60, 125, B20, "B20 — bus face", "bus board ↔ master (COM or CTRL)")
    face_grid(s, 650, 125, H20, "H20 — HMI face", "master ↔ HMI boards, passed through")
    s.lines(60, 255, ["Read only by the master: it decodes A0…A4 into CSB, bridges SDA/SCL",
                      "to SDA_L/SCL_L (PCA9306, EN = ¬CSB), regenerates STOP_IN → STOP_OUT",
                      "and copies power, SPI, AREF and AUX0…3 through to H20."], 12, DIM)
    # ADS1292R fan-out strip under H20
    s.text(650, 265, "Why this order: H20 pins 1–7 follow the ADS1292R pins 16–22", 12, TXT, bold=True)
    pins = [("START", 16), ("CLK", 17), ("CS", 18), ("DIN", 19), ("SCLK", 20), ("DOUT", 21), ("DRDY", 22)]
    for i, (n, p) in enumerate(pins):
        cx = 650 + i * 54 + 25
        s.line(cx, 279, cx, 306, COL[group(H20[i])], 2, None, False)
        s.text(cx, 320, f"{p} {n}", 10, DIM, "middle")
    s.rect(650, 328, 7 * 54 - 4, 22, "#4a4a4a", "#888", 1)
    s.text(650 + (7 * 54 - 4) / 2, 343, "ADS1292R QFN-32, pins 16 … 22 (straight traces, no via)", 11, TXT, "middle")
    s.lines(650, 372, ["SCLK (5) faces GND (16); DRDY (7) sits next to GND (8);",
                       "VIN (17) sits next to its return GND (16), away from the SPI row."], 12, DIM)
    s.lines(60, 330, ["Same X-Y on every board, pin-1 corners aligned in top view.",
                      "Header DP uses the renumbered clvhd_stack:DF40C-20DP-0.4V_MATE",
                      "footprint, so pin n mates pin n. Both connectors are not polarized:",
                      "keying comes from the off-centre position on the 15 × 11 mm outline."], 12, DIM)
    s.legend(40, 455, cols=2, colw=330)
    s.lines(720, 451, ["AUX0…AUX3 run on the bus cable; AUX6, AUX7 never leave the node.",
                       "DRDY and START are node-local and dedicated to the ADC board: START may be",
                       "shared by every ADC of a setup, DRDY is push-pull and never shared — a carrier",
                       "board or the bus/bridge board decides which module's DRDY is connected.",
                       "AREF is a shared reference line; ADS modules can tie their RLD through it.",
                       "CLK: a CTRL timer, a carrier oscillator, or bus AUX3 via the COM jumper."], 12, INK, 19)
    s.save("stack_pinout.svg")

# ======================================================================== node_stacking
def board(s, x, y, w, label, fill, stroke, h=16):
    s.rect(x, y, w, h, fill, stroke, 1.5, 2); s.text(x - 12, y + h - 3, label, 13, TXT, "end")
def conn(s, x, y, kind, face, up):
    """DS receptacle (on top of a board) or DP header (under a board); face colours the connector"""
    c = COL["spi"] if face == "B20" else COL["pwr"]
    if kind == "DS": s.rect(x, y - 9, 46, 9, "#555", c, 1.5, 1)
    else: s.rect(x + 4, y, 38, 9, "#777", c, 1.5, 1)

def node_stacking():
    s = Svg(1240, 760, "Node stacking — DF40 joints, the four ways to build a node, and the two bus cable variants")
    # ---------------- left: exploded node
    s.panel(30, 60, 540, 680, "Exploded node (side view)")
    X, W = 190, 300; cx = X + 70
    layers = [("bus board", "#ffcc80", "#d79b00", 120, (None, "DP")),
              ("master (COM / CTRL)", "#dae8fc", "#6c8ebf", 240, ("DS", "DP")),
              ("HMI feedback / I²C", "#d5e8d4", "#82b366", 360, ("DS", "DP")),
              ("HMI sensing (ADS1292)", "#d5e8d4", "#82b366", 480, ("DS", None))]
    faces = {120: ("B20", None), 240: ("B20", "H20"), 360: ("H20", "H20"), 480: ("H20", None)}
    for name, f, st, y, (top, bot) in layers:
        board(s, X, y, W, name, f, st)
        ft, fb = faces[y]
        if top: conn(s, cx, y, "DS", ft, True); s.text(cx + 54, y - 2, f"DS · {ft}", 10.5, DIM)
        if bot: conn(s, cx, y + 16, "DP", fb or ft, False); s.text(cx + 54, y + 26, f"DP · {fb or ft}", 10.5, DIM)
    for y1, y2, face in ((145, 231, "B20"), (265, 351, "H20"), (385, 471, "H20")):
        s.line(cx + 23, y1, cx + 23, y2, COL["spi"] if face == "B20" else COL["pwr"], 2, "4 3", True)
        s.text(cx - 8, (y1 + y2) / 2 + 4, f"{face} joint, 2.0 mm", 11, TXT, "end")
    # cable on the bus board
    s.line(X + W, 128, X + W + 30, 128, "#f0a30a", 5)
    s.text(X + W + 34, 132, "cable", 11, DIM)
    for i in range(7): s.add(f'<rect x="{X + 21 + i * 42}" y="496" width="8" height="6" fill="#e3c800"/>')
    s.text(X + W + 10, 504, "electrode pads", 10.5, DIM)
    s.line(X - 10, 512, X + W + 10, 512, "#c9a27e", 6); s.text(X + W + 16, 516, "skin", 11, DIM)
    s.lines(50, 580, ["receptacle (DS) on the top face, header (DP) underneath, same X-Y on every board;",
                      "the board below a joint sets its gap (2.0 mm DS: parts ≤ 1.2 mm underneath)",
                      "B20 between bus board and master, H20 below the master; an HMI board",
                      "passes all 20 H20 lines from DS to DP (a via per pad) and taps what it uses",
                      "the sensing board sits at the bottom: its electrode pads touch the skin;",
                      "feedback / I²C boards go between it and the master",
                      "boards unplug; corner inserts carry the load, not the joint"], 12, DIM, 19)
    # ---------------- right top: four builds
    s.panel(590, 60, 620, 320, "Four ways to build a node", "#fff2cc", "#d6b656")
    def mini(x, y, rows):
        for i, (t, f, st, bar) in enumerate(rows):
            yy = y + i * 46
            if bar: s.line(x - 30, yy + 8, x + 130, yy + 8, "#f0a30a", 5)
            s.rect(x, yy, 100, 16, f, st, 1.5, 2); s.text(x + 50, yy + 12, t, 11, INK, "middle")
            if i: s.rect(x + 30, yy - 30, 40, 30, "none", "#999", 1, 1, "3 2")
    BUS = ("bus board", "#ffcc80", "#d79b00", True); CT = ("CTRL", "#f8cecc", "#b85450", False)
    CO = ("COM", "#dae8fc", "#6c8ebf", False); HM = ("HMI", "#d5e8d4", "#82b366", False)
    mini(625, 110, [CT, HM, HM]); mini(780, 110, [BUS, CO, HM, HM]); mini(935, 110, [BUS, CT, HM])
    mini(1090, 110, [("CTRL or COM", "#dae8fc", "#6c8ebf", False), ("ADPT_V2", "#eeeeee", "#888", False), ("v2 board", "#d5e8d4", "#82b366", False)])
    for x, t in ((675, "mono node"), (830, "chain node"), (985, "chain head"), (1140, "legacy v2 board")):
        s.text(x, 315, t, 13, TXT, "middle", bold=True)
    s.lines(610, 340, ["dashed box = a DF40 joint · yellow bar = bus cable (18-way, v2 conductor order)",
                       "mono: CTRL drives CSB itself, its top DS unpopulated · head: STOP_IN unused · one master per stack"], 11, DIM)
    # ---------------- right bottom: cables
    s.panel(590, 400, 620, 340, "Chain along the bracelet — two cable variants, same protocol", "#f0a30a", "#d79b00")
    def nodes(y, label):
        s.text(610, y - 34, label, 13, TXT, bold=True)
        xs = [620, 765, 910, 1055]
        for i, x in enumerate(xs):
            s.rect(x, y, 110, 40, "#f8cecc" if i == 0 else "#dae8fc", "#b85450" if i == 0 else "#6c8ebf", 1.5, 3)
            s.text(x + 55, y + 25, "head" if i == 0 else f"node {i}", 13, INK, "middle")
        return xs
    xs = nodes(480, "FPC: IN/OUT connectors on the bus board, short FFC between nodes")
    for a, b in zip(xs, xs[1:]):
        s.line(a + 110, 492, b, 492, "#f0a30a", 5); s.line(a + 110, 510, b - 2, 510, COL["stp"], 2, "5 3", True)
    s.text(1170, 514, "STOP", 10, DIM)
    xs = nodes(610, "IDC: one continuous ribbon, one connector crimped per node")
    s.line(600, 655, 1190, 655, "#888", 6)
    for x in xs: s.line(x + 55, 650, x + 55, 662, "#bbb", 4)
    for a, b in zip(xs, xs[1:]):
        s.path(f"M{a + 90},{610} C{a + 110},{575} {b + 10},{575} {b + 30},{608}", COL["stp"], 2, "5 3", True)
    s.lines(610, 690, ["shared lines (A0…A4, SPI, I²C, AREF, AUX0…3, power) run the whole chain; STOP is",
                       "regenerated by every master. A ribbon cannot break STOP, hence the 2-pin link."], 11, DIM)
    s.save("node_stacking.svg")

# ======================================================================== bus_overview
def vtext(s, x, y, t, size=10, fill=DIM):
    s.add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="middle" transform="rotate(-90 {x} {y})">{escape(t)}</text>')

def bus_overview():
    s = Svg(1240, 860, "CleverHand bus v3 — lines, controller, nodes, and what each board does with them")
    LINES = [("3V3 / GND / VIN", "pwr", 120), ("SCLK / PICO / POCI", "spi", 160), ("A0 … A4", "adr", 200),
             ("SDA / SCL", "i2c", 240), ("STOP", "stp", 280), ("AREF  (shared ref / RLD)", "ref", 320), ("AUX0 … AUX3", "aux", 360)]
    s.panel(30, 60, 190, 360, "Controller (head)", "#f8cecc", "#b85450")
    s.box(45, 100, 160, 52, "MCU", "nRF52840 / ESP32-S3 / Teensy")
    s.lines(48, 175, ["drives A0…A4, SPI, STOP;", "I²C master (SCL = enum clock);", "reads AUX0 (data-ready)"], 11, DIM, 15)
    s.box(45, 235, 160, 40, "AREF DAC (optional)", size=12)
    s.box(45, 285, 160, 40, "3V3 / battery", size=12)
    s.lines(48, 350, ["chain head = CTRL + bus board,", "or a v2 shield on the cable;", "STOP_IN unused"], 11, DIM, 15)
    s.panel(235, 60, 150, 360, "Bus cable (18-way)", "#f0a30a", "#d79b00")
    NX = [400, 820]
    for (t, g, y) in LINES:
        s.text(310, y - 6, t, 11, COL[g], "middle")
        if g == "stp":   # STOP is cut by every master: one segment per hop
            for x1, x2 in ((205, NX[0]), (NX[0] + 395, NX[1]), (NX[1] + 395, 1215)):
                s.line(x1, y, x2, y, COL[g], 2, "7 4", True)
        else: s.line(205, y, 1215, y, COL[g], 2, "7 4", True)
    for k, x in enumerate(NX):
        s.panel(x, 60, 395, 770, f"Node {k + 1}")
        s.rect(x + 12, 96, 371, 24, "#dae8fc", "#6c8ebf", 1, 2); s.text(x + 197, 113, "bus board (passive) → B20 → master (COM, or CTRL as head)", 11, INK, "middle")
        # pass-through bundle on the left
        for i, (g, y) in enumerate((("pwr", 120), ("spi", 160), ("ref", 320), ("aux", 360))):
            xx = x + 22 + i * 11
            s.line(xx, y, xx, 558, COL[g], 1.6, "4 3", True)
        vtext(s, x + 66, 470, "pass-through: power, SPI, AREF, AUX0…3", 9.5)
        # master blocks
        s.box(x + 85, 420, 135, 46, "address decoder", "A0…A4 == n → CSB")
        s.box(x + 85, 480, 115, 46, "STOP regen.", "count, latch n", size=12)
        s.box(x + 248, 420, 135, 46, "I²C bridge PCA9306", "EN = ¬CSB")
        s.box(x + 275, 480, 108, 46, "MCU / logic", "I²C 0x08 + n, LED", size=12)
        s.line(x + 152, 200, x + 152, 418, COL["adr"], 2, None, True)
        s.line(x + 330, 240, x + 330, 418, COL["i2c"], 2, None, True)
        s.path(f"M{x},280 H{x + 78} V503 H{x + 83}", COL["stp"], 2, "5 3", True); s.text(x + 80, 274, "STOP_IN", 9.5, DIM)
        s.path(f"M{x + 200},503 H{x + 226} V280 H{x + 395}", COL["stp"], 2, "5 3"); s.text(x + 300, 274, "STOP_OUT", 9.5, DIM)
        # H20 strip and the node-local lines that start on the master (each in its own channel)
        s.rect(x + 12, 560, 371, 26, "#d5e8d4", "#82b366", 1, 2)
        s.text(x + 197, 578, "H20 → HMI boards (master's bottom header)", 12, INK, "middle")
        s.line(x + 212, 466, x + 212, 558, COL["ctl"], 2.2, None, True); s.text(x + 207, 550, "CSB", 10, COL["ctl"], "end")
        s.line(x + 262, 466, x + 262, 558, COL["i2c"], 2, "4 3", True); s.text(x + 266, 550, "SDA_L/SCL_L", 10, COL["i2c"])
        s.line(x + 360, 526, x + 360, 558, COL["adc"], 2, None, True); s.text(x + 364, 545, "START", 10, COL["adc"])
        # HMI boards
        s.box(x + 20, 610, 220, 62, "ADS1292R module (H-spi)", "CSB · SPI · START · DRDY · AREF → RLD", stroke=COL["adc"])
        s.box(x + 252, 610, 130, 62, "DRV2625 (H-i2c)", "SDA_L/SCL_L · AUX6/7")
        for i, g in enumerate(("ctl", "spi", "adc", "ref")):
            s.line(x + 70 + i * 34, 588, x + 70 + i * 34, 608, COL[g], 2, None, True)
        s.line(x + 317, 588, x + 317, 608, COL["i2c"], 2, "4 3", True)
        if k == 0:
            s.path(f"M{x + 12},573 H{x + 7} V362", COL["adc"], 2, None, True)
            s.text(x + 22, 700, "DRDY → master → AUX0 (COM diode, first node only)", 10.5, COL["adc"])
        else:
            s.text(x + 22, 700, "DRDY stays in the node (only the first node forwards it)", 10.5, DIM)
        s.box(x + 20, 720, 362, 34, "electrodes · CH1 · CH2 · REF · RLD (pads on the module)", size=11)
        s.text(x + 197, 790, "RLD leader: R10 + R23 fitted, drives the RLD electrode" if k == 0 else
               "RLD follower: R23 fitted, R10 removed, RLD amp off", 11, COL["ref"], "middle")
        s.text(x + 197, 808, "CLK: the head drives AUX3; JP1 (AUX3-CLK) on each COM feeds H20 CLK", 10.5, COL["ctl"], "middle")
    s.legend(40, 470, size=11)
    s.lines(40, 690, ["Selection: set A0…A4 = n with SPI and I²C idle,", "wait ≥ 1 µs, then talk to node n;",
                      "A0…A4 = 0 selects nobody.", "", "Enumeration: STOP is passed node to node;",
                      "each master latches its position n and", "answers on I²C at 0x08 + n."], 11, INK, 16)
    s.save("bus_overview.svg")

# ======================================================================== ads_reference_rld
def res(s, x, y, name, fitted, vertical=False, label_side="top"):
    c = "#e8e8e8" if fitted else "#8a8a8a"; dash = None if fitted else "3 2"
    if vertical:
        s.rect(x - 7, y, 14, 26, "#333", c, 1.5, 1, dash); s.text(x + 12, y + 17, name, 10.5, c)
    else:
        s.rect(x, y - 7, 30, 14, "#333", c, 1.5, 1, dash)
        s.text(x + 15, y - 11 if label_side == "top" else y + 20, name, 10.5, c, "middle")
def dot(s, x, y, c="#e8e8e8"): s.add(f'<circle cx="{x}" cy="{y}" r="3" fill="{c}"/>')

def ads_reference_rld():
    s = Svg(1240, 960, "EMG_DAQ_ADS1292 — reference and right-leg-drive options, and several modules sharing one RLD")
    W = "#bbbbbb"
    # ---------------- panel 1: inside one module
    s.panel(30, 60, 590, 560, "Inside one module: 0 Ω selectors (solid = fitted by default, dashed = DNP)")
    AX, AY, AW, AH = 330, 110, 110, 360
    s.rect(AX, AY, AW, AH, "#4a4a4a", "#aaa", 1.5); s.text(AX + AW / 2, AY + 22, "ADS1292R", 13, TXT, "middle", bold=True)
    L = {"IN1P": 150, "IN1N": 190, "IN2P": 270, "IN2N": 310}
    for n, y in L.items(): s.text(AX + 6, y + 4, n, 10.5, TXT)
    for n, y in (("RLDINV", 380), ("RLDOUT", 440)): s.text(AX + AW - 6, y + 4, n, 10.5, TXT, "end")
    for t, y in (("J6 CH1+", 150), ("J5 CH1−", 190), ("J4 CH2+", 270), ("J3 CH2−", 310)):
        s.box(45, y - 14, 74, 28, t, size=11.5); s.line(119, y, 135, y, W, 1.5)
    s.box(135, 130, 60, 200, "RC filter", "2×10k C0G", size=11)
    for y in (150, 270): s.line(195, y, AX, y, COL["spi"], 2)
    for y, r in ((190, "R1"), (310, "R7")):
        s.line(195, y, 230, y, W, 1.5); res(s, 230, y, r, True); s.line(260, y, AX, y, W, 1.5)
    for y, r in ((222, "R2"), (342, "R5")):        # J1 reference to IN1N / IN2N
        s.box(200, y - 10, 24, 20, "J1", size=10); s.line(224, y, 230, y, W, 1.5)
        res(s, 230, y, r, False, label_side="bottom"); s.path(f"M260,{y} H290 V{y - 32}", W, 1.5); dot(s, 290, y - 32)
    s.text(230, 382, "J1 = common reference pad", 10, DIM, "middle")
    # clock selection on the right side of the chip
    s.text(AX + AW - 6, 204, "CLKSEL", 10.5, TXT, "end"); s.text(AX + AW - 6, 294, "CLK", 10.5, TXT, "end")
    s.line(AX + AW, 200, 490, 200, W, 1.5); dot(s, 470, 200); res(s, 490, 200, "R4", True); s.line(520, 200, 530, 200, W, 1.5)
    s.text(534, 204, "VDDF", 10, DIM)
    s.line(470, 200, 470, 212, W, 1.5); res(s, 470, 212, "R24", False, True); s.line(470, 238, 470, 246, W, 1.5); s.text(470, 258, "GND", 10, DIM, "middle")
    s.line(AX + AW, 290, 500, 290, COL["ctl"], 2); res(s, 500, 290, "R14", True); s.line(530, 290, 590, 290, COL["ctl"], 2)
    s.text(600, 310, "CLK (H20 pin 2)", 10, COL["ctl"], "end")
    # RLD on the right side of the chip
    s.line(AX + AW, 380, 590, 380, COL["ref"], 2); dot(s, 470, 380, COL["ref"])
    res(s, 520, 380, "R23", False)
    s.text(600, 400, "AREF (H20 pin 10)", 10, COL["ref"], "end")
    s.line(470, 380, 470, 392, W, 1.5); res(s, 470, 392, "R10", True, True)
    s.rect(452, 418, 36, 10, "#333", "#999", 1.2); s.line(470, 418, 470, 428, W, 1.5)
    s.text(496, 427, "R11 1M ∥ C12 (feedback)", 9.5, DIM)
    s.line(AX + AW, 440, 540, 440, W, 1.5); dot(s, 470, 440); s.line(470, 428, 470, 440, W, 1.5)
    s.path("M540,440 V500 H520", W, 1.5); res(s, 490, 500, "R9 200k", True, label_side="bottom")
    s.line(490, 500, 470, 500, W, 1.5); res(s, 440, 500, "R8 200k", True, label_side="bottom"); s.line(440, 500, 420, 500, W, 1.5)
    s.box(372, 488, 48, 24, "J2", size=11); s.text(396, 528, "RLD pad", 10, DIM, "middle")
    s.lines(50, 556, ["R1, R7: each channel has its own negative electrode (default).",
                      "R2, R5 fitted and R1, R7 removed: both negatives on J1, one reference point.",
                      "R10 closes this module's RLD loop · R23 joins RLDINV to the shared AREF line.",
                      "R4: internal oscillator (default) · R24 + R14 (R4 out): external clock from CLK."], 11.5, DIM, 18)
    # ---------------- panel 2: fitting options
    s.panel(640, 60, 570, 560, "Fitting options", "#fff2cc", "#d6b656")
    rows = [("Use", "fit", "remove", "firmware"),
            ("two independent channels (default)", "R1, R7", "R2, R5", "—"),
            ("one common reference on J1", "R2, R5", "R1, R7", "—"),
            ("single module, own RLD", "R10", "R23", "RLD on"),
            ("shared RLD — first module (leader)", "R10, R23", "—", "RLD on, J2 on skin"),
            ("shared RLD — other modules (followers)", "R23", "R10", "RLD off, RLD_SENS on"),
            ("internal clock (default)", "R4", "R24", "—"),
            ("shared external clock (in step)", "R24, R14", "R4", "CLK_DIV as needed")]
    xs = [655, 905, 975, 1050]
    for i, r in enumerate(rows):
        y = 112 + i * 44
        if i: s.rect(650, y - 26, 550, 40, "#303030" if i % 2 else PANEL, "none")
        for j, tx in enumerate(r): s.text(xs[j], y, tx, 12, TXT if i else "#ffd966", bold=(i == 0))
    s.lines(655, 460, ["Followers: R10 removed, so their own RLDOUT no longer drives",
                       "their RLDINV; their channels' common mode is summed on the shared",
                       "RLDINV node (AREF) and only the leader's amplifier drives the body.",
                       "Only the leader's RLD pad (J2) touches the skin.",
                       "",
                       "AREF stays free for other uses: leave R23 open on any board",
                       "that uses the line for something else (e.g. a CTRL's AREF DAC).",
                       "Modules read on one DRDY must share one clock (R24 + R14)."], 12, DIM, 19)
    # ---------------- panel 3: several modules
    s.panel(30, 640, 1180, 300, "Several modules — on a carrier PCB, or one per node along the bus", "#d5e8d4", "#82b366")
    MX = [130, 450, 770]
    s.line(110, 690, 1020, 690, COL["ref"], 2.5); s.text(1030, 694, "AREF = shared RLDINV", 11.5, COL["ref"])
    s.line(110, 710, 1020, 710, COL["adc"], 2); s.text(1030, 714, "START, shared by all", 11.5, COL["adc"])
    s.line(110, 730, 1020, 730, COL["ctl"], 2); s.text(1030, 734, "CLK, one source", 11.5, COL["ctl"])
    for i, x in enumerate(MX):
        lead = i == 0
        s.rect(x, 750, 260, 76, "#3a3a3a", COL["ref"] if lead else "#888", 2)
        s.text(x + 130, 772, "ADS1292 module " + ("1 — leader" if lead else f"{i + 1} — follower"), 13, TXT, "middle", bold=True)
        s.text(x + 130, 792, "R10 + R23 fitted · RLD on · J2 on skin" if lead else "R23 fitted · R10 removed · RLD off", 11, DIM, "middle")
        s.text(x + 130, 812, "DRDY connected · own CS · R24 + R14" if lead else "DRDY not connected · own CS · R24 + R14", 11, DIM, "middle")
        s.line(x + 200, 690, x + 200, 748, COL["ref"], 2.5); dot(s, x + 200, 690, COL["ref"])
        s.line(x + 225, 710, x + 225, 748, COL["adc"], 2, None, True); dot(s, x + 225, 710, COL["adc"])
        s.line(x + 245, 730, x + 245, 748, COL["ctl"], 2, None, True); dot(s, x + 245, 730, COL["ctl"])
    s.path(f"M{MX[0]},788 H62", COL["adc"], 2, None, True); s.text(64, 780, "DRDY", 11, COL["adc"])
    s.line(MX[0] + 60, 826, MX[0] + 60, 852, "#e3c800", 2.5, None, True); s.text(MX[0] + 68, 848, "RLD electrode", 10.5, "#e3c800")
    s.lines(60, 885, ["Flex carrier: one CS per module from two 74LVC138 on AUX0…AUX3, START and CLK (oscillator on the flex) to all, DRDY from module 1 only.",
                      "Bus chain: one module per node; AREF runs on the cable (shared RLD); the head's own module is the leader; CLK rides on bus AUX3 (COM jumper AUX3-CLK)."], 12, TXT, 20)
    s.save("ads_reference_rld.svg")

# ======================================================================== modules and setups
ROLE = {"hmi": ("#d5e8d4", "#82b366"), "master": ("#dae8fc", "#6c8ebf"), "ctrl": ("#f8cecc", "#b85450"),
        "bus": ("#ffcc80", "#d79b00"), "carrier": ("#e1d5e7", "#9673a6")}

def chips(s, x, y, names, w_max, size=10):
    """coloured line chips, wrapped to w_max; returns the y below the last row"""
    cx, cy = x, y
    for n in names:
        w = 9 + len(n) * 6.2
        if cx + w > x + w_max: cx, cy = x, cy + 20
        g = n.split("…")[0].rstrip("0123456789") or n
        c = COL[group(n if not n.startswith("A0") else "A0")] if group(n) != "nc" else (COL[group(g + "0")] if group(g + "0") != "nc" else COL["nc"])
        s.rect(cx, cy, w, 16, CELL, c, 1.5, 2); s.text(cx + w / 2, cy + 12, n, size, TXT, "middle")
        cx += w + 5
    return cy + 38

def mini_board(s, x, y, w, label, role, top=None, bot=None, h=14, dnp_top=False):
    f, st = ROLE[role]
    s.rect(x, y, w, h, f, st, 1.5, 2); s.text(x + w / 2, y + h - 3, label, 10.5, INK, "middle")
    cx = x + w / 2 - 20
    if top:
        c = COL["spi"] if top == "B20" else COL["pwr"]
        s.rect(cx, y - 8, 40, 8, "#555", c, 1.4, 1, "3 2" if dnp_top else None)
        s.text(cx + 46, y - 1, top + (" (unfitted)" if dnp_top else ""), 9.5, DIM)
    if bot:
        c = COL["spi"] if bot == "B20" else COL["pwr"]
        s.rect(cx + 4, y + h, 32, 8, "#777", c, 1.4, 1); s.text(cx + 46, y + h + 8, bot, 9.5, DIM)

def stack_side(s, x, y, w, layers, gap=46):
    """layers top -> bottom: (label, role, top_face, bottom_face, dnp_top); returns y of the bottom board"""
    for i, (lab, role, tf, bf, dt) in enumerate(layers):
        yy = y + i * gap
        mini_board(s, x, yy, w, lab, role, tf, bf, 16, dt)
        if i: s.text(x - 8, yy - 12, "H20" if tf == "H20" else tf or "", 9.5, DIM, "end")
    return y + (len(layers) - 1) * gap

def skin(s, x, y, w):
    for i in range(int(w // 40)): s.add(f'<circle cx="{x + 20 + i * 40}" cy="{y}" r="4" fill="#e3c800"/>')
    s.line(x - 10, y + 12, x + w + 10, y + 12, "#c9a27e", 6); s.text(x + w + 16, y + 16, "skin", 10, DIM)

def setup_stacks():
    s = Svg(1240, 570, "Standalone node, and node + I²C module (side view, sensing module at the bottom)")
    MCU = ("MCU module (CTRL)", "ctrl", "B20", "H20", True); SEN = ("sensing module (ADS1292)", "hmi", "H20", "H20", False)
    for k, (title, layers, notes) in enumerate((
        ("Standalone node", [MCU, SEN],
         ["MCU module is the master: CSB, SPI, START, CLK on H20, reads DRDY", "battery + charger on the MCU module, USB-C for charge / data",
          "sensing module runs its own RLD: R10 fitted, R23 open", "clock: internal (R4), or the MCU module's timer (R24 + R14)",
          "top DS of the MCU module unfitted; small enclosure"]),
        ("Node + I²C module (actuator or IMU)", [MCU, ("I²C module (DRV2625 / IMU)", "hmi", "H20", "H20", False), SEN],
         ["I²C module on SDA_L / SCL_L (the MCU module's I²C), EN / INT on AUX6 / AUX7", "actuator current from VIN (battery)",
          "sensing module at the bottom: its electrodes touch the skin", "the I²C module passes every H20 line through",
          "check the 2.0 mm gap for the I²C module's tallest part"]))):
        x = 30 + k * 600
        s.panel(x, 60, 580, 490, title, "#dae8fc", "#6c8ebf")
        s.rect(x + 60, 110, 380, 70 + len(layers) * 46, "none", "#aaa", 1.2, 14, "6 4"); s.text(x + 450, 124, "enclosure", 10, DIM)
        s.rect(x + 330, 130, 90, 26, "#555", "#999", 1, 3); s.text(x + 375, 147, "LiPo", 11, TXT, "middle")
        yb = stack_side(s, x + 100, 160, 220, layers)
        skin(s, x + 100, yb + 50, 220)
        joints = ["CSB SPI START DRDY CLK"] if len(layers) == 2 else ["all H20 lines", "CSB SPI START DRDY CLK"]
        for j, jt in enumerate(joints): s.text(x + 452, 160 + j * 46 + 30, jt, 10, COL["ctl"])
        s.lines(x + 30, 430, notes, 12, TXT, 21)
    s.save("setup_stacks.svg")

def setup_flex():
    s = Svg(1240, 560, "Flex array — 12 sensing modules and one MCU module on a flex carrier (top view)")
    s.panel(30, 60, 1180, 480, "The flex routes every module directly: no communication module, no bus board", *ROLE["carrier"])
    s.rect(50, 130, 1140, 210, "#3b3242", "#9673a6", 2, 18)
    s.rect(70, 160, 120, 150, "#f8cecc", "#b85450", 2, 3); s.text(130, 192, "MCU module", 13, INK, "middle", bold=True)
    s.lines(80, 222, ["CSB, SPI, START,", "AUX0…3, DRDY"], 10.5, INK, 15)
    s.rect(80, 262, 100, 20, "#ddd", "#888", 1, 2); s.text(130, 276, "2 × 74LVC138", 10, INK, "middle")
    s.rect(80, 286, 100, 18, "#ddd", "#888", 1, 2); s.text(130, 299, "oscillator", 10, INK, "middle")
    AX = [215 + i * 76 for i in range(12)]
    rows = [("spi", 236, "SPI"), ("adc", 252, "START"), ("ctl", 268, "CLK"), ("ref", 284, "AREF")]
    for g, yy, lab in rows:
        s.line(190, yy, AX[-1] + 66, yy, COL[g], 2.2); s.text(AX[-1] + 72, yy + 4, lab, 10, COL[g])
    for i, x in enumerate(AX):
        lead = i == 0
        s.rect(x, 160, 64, 56, "#d5e8d4", COL["ref"] if lead else "#82b366", 2 if lead else 1.4, 3)
        s.text(x + 32, 182, f"ADS {i + 1}", 11.5, INK, "middle", bold=True)
        s.text(x + 32, 198, "leader" if lead else "follower", 9, INK, "middle")
        for j, (g, yy, _) in enumerate(rows): s.line(x + 10 + j * 14, 216, x + 10 + j * 14, yy, COL[g], 1.2); dot(s, x + 10 + j * 14, yy, COL[g])
        s.line(x + 60, 216, x + 60, 322, COL["ctl"], 1.2, "2 2")
    s.line(130, 304, 130, 322, COL["ctl"], 1.5); s.line(130, 322, AX[-1] + 60, 322, COL["ctl"], 1.5, "2 2")
    s.text(640, 334, "CS1 … CS12: one decoder output per module", 10, COL["ctl"], "middle")
    s.path(f"M{AX[0]},190 H192", COL["adc"], 2, None, True); s.text(196, 152, "DRDY: module 1 only → MCU", 10.5, COL["adc"])
    s.lines(60, 380, ["• CS: AUX0…AUX2 drive the address inputs of both 74LVC138; AUX3 picks the decoder (G2B of the first, G1 of the second);",
                      "  CSB (active low) enables both → up to 16 chip-selects, 12 used. AUX3 is free here: the flex is not part of a bus chain.",
                      "• START from the MCU module to every sensing module; DRDY read from module 1 only: valid because all take the same CLK (R24 + R14, R4 out).",
                      "• The oscillator on the flex drives CLK: 512 kHz (CLK_DIV = 0) or 2.048 MHz (CLK_DIV = 1).",
                      "• AREF joins RLDINV of every module (R23 fitted on all): module 1 keeps R10 and drives its RLD electrode; the others remove R10, RLD off.",
                      "• Stiffener under each DF40 receptacle; the MCU module plugs with its bottom DP; 3V3 and GND from it (12 modules ≈ tens of mA)."], 12, TXT, 22)
    s.save("setup_flex.svg")

def setup_chain():
    s = Svg(1240, 690, "Bus chain — one sensing module per node, the MCU module heads the chain")
    s.panel(30, 60, 1180, 610, "Head: bus board · MCU module · sensing module — no communication module (one master per stack)", "#fff2cc", "#d6b656")
    NX = [70, 360, 650, 940]
    s.line(50, 128, 1190, 128, "#888", 6); s.text(1190, 118, "ribbon (18 conductors)", 10, DIM, "end")
    for i, x in enumerate(NX):
        head = i == 0
        s.text(x + 110, 105, "head" if head else f"node {i}" if i < 3 else "node n", 13, TXT, "middle", bold=True)
        s.line(x + 110, 128, x + 110, 140, "#bbb", 4)
        layers = [("bus board (ribbon)", "bus", None, "B20", False),
                  ("MCU module", "ctrl", "B20", "H20", False) if head else ("communication module", "master", "B20", "H20", False),
                  ("sensing module, RLD " + ("leader" if head else "follower"), "hmi", "H20", "H20", False)]
        yb = stack_side(s, x, 150, 220, layers)
        skin(s, x, yb + 46, 220)
        if i < 3:
            s.path(f"M{x + 200},150 C{x + 240},96 {NX[i + 1] - 20},96 {NX[i + 1] + 20},148", COL["stp"], 2, "5 3", True)
    rows = [("adr", "A0…A4", "the MCU sets n to select node n; A0…A4 = 0 plus its own CSB reaches the head's sensing module"),
            ("spi", "SPI", "shared on the ribbon; only the selected node's sensing module drives POCI"),
            ("ctl", "AUX3 → CLK", "the MCU drives its timer on H20 CLK and on AUX3; each communication module bridges JP1 (AUX3-CLK)"),
            ("adc", "START", "the MCU drives its node; each communication module drives its own (sync over AUX1 broadcast, bus §8.4)"),
            ("adc", "DRDY", "the head's sensing module goes straight to the MCU; remote nodes do not forward DRDY (all on one clock)"),
            ("ref", "AREF", "shared RLD on the ribbon: head's sensing module = leader (R10 + R23), the others = followers (R23, no R10)"),
            ("i2c", "SDA / SCL", "shared; each communication module bridges to its node (PCA9306) and answers at 0x08 + n"),
            ("stp", "STOP", "regenerated by every master; on the IDC bus it leaves the ribbon: 2-pin neighbour link (dashed arcs)"),
            ("pwr", "3V3 / GND", "from the MCU module's battery; long chains: bus-board bypass (wire pads), VIN strap on AUX2")]
    for k, (g, name, txt) in enumerate(rows):
        yy = 410 + k * 28
        s.line(60, yy - 4, 90, yy - 4, COL[g], 3); s.text(100, yy, name, 12, COL[g], bold=True); s.text(230, yy, txt, 12, TXT)
    s.save("setup_chain.svg")

if __name__ == "__main__":
    stack_pinout(); node_stacking(); bus_overview(); ads_reference_rld()
    setup_stacks(); setup_flex(); setup_chain()
