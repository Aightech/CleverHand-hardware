"""General (board-independent) views of the CleverHand bus lines.

usage: python3 scripts/line_diagrams.py   (writes docs/img/line_matrix.svg, line_paths.svg and setups.svg)

line_matrix.svg : what each board role does with each line group (pass, regenerate, create, switch, drive, use)
line_paths.svg  : one small stack per line kind, tracing where the line goes
setups.svg      : the four target setups (standalone, node + I²C module, flex array, bus chain)
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boards import B20, H20

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "img")
INK, DIM, FAINT, GRID = "#222", "#666", "#aaa", "#e4e4e4"
# line-kind colours (shared with line_paths)
K_SHARED, K_CHAIN, K_LOCAL = "#3f8f4f", "#c0392b", "#d07a00"
C_ADDR, C_I2C = "#7a4fb0", "#2f74c0"


class Svg:
    def __init__(s, w, h):
        s.w, s.h, s.items = w, h, []

    def add(s, x): s.items.append(x)

    def text(s, x, y, t, size=12, fill=INK, anchor="start", bold=False):
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        w = ' font-weight="bold"' if bold else ""
        s.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{w}>{t}</text>')

    def rect(s, x, y, w, h, fill, stroke="none", rx=4, op=1.0, sw=1.2, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" '
              f'fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(s, x1, y1, x2, y2, c=INK, w=2, dash=None, cap="butt"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w}" stroke-linecap="{cap}"{d}/>')

    def poly(s, pts, c, w=2.5, dash=None, fill="none"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        p = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        s.add(f'<polyline points="{p}" fill="{fill}" stroke="{c}" stroke-width="{w}" stroke-linejoin="round"{d}/>')

    def circle(s, x, y, r, fill, stroke="none", sw=1.6):
        s.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def arrow(s, x, y, dx, dy, c, size=6):
        """arrow head at (x, y) pointing along (dx, dy) (unit-ish)"""
        import math
        n = math.hypot(dx, dy); ux, uy = dx / n, dy / n
        px, py = -uy, ux
        a = (x - ux * size + px * size * 0.6, y - uy * size + py * size * 0.6)
        b = (x - ux * size - px * size * 0.6, y - uy * size - py * size * 0.6)
        s.add(f'<polygon points="{x:.1f},{y:.1f} {a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f}" fill="{c}"/>')

    def save(s, name):
        body = "\n".join(s.items)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" '
               f'font-family="Helvetica, Arial, sans-serif">\n<rect width="{s.w}" height="{s.h}" fill="#ffffff"/>\n{body}\n</svg>\n')
        open(os.path.join(OUT, name), "w").write(svg)
        print("wrote", name)


# ---------------------------------------------------------------------------------------------- icons
def icon(s, kind, x, y, c):
    """18 px icon centred vertically on y, starting at x"""
    if kind == "pass":          # straight copper
        s.line(x, y, x + 18, y, c, 3)
    elif kind == "regen":       # in -> box -> out
        s.line(x, y, x + 5, y, c, 2); s.rect(x + 5, y - 5, 8, 10, "#fff", c, 1, sw=1.6); s.line(x + 13, y, x + 18, y, c, 2)
        s.arrow(x + 18, y, 1, 0, c, 4)
    elif kind == "create":      # diamond: a new line starts here
        s.add(f'<polygon points="{x+9},{y-7} {x+16},{y} {x+9},{y+7} {x+2},{y}" fill="{c}"/>')
    elif kind == "switch":      # bus switch: open contact
        s.line(x, y, x + 6, y, c, 2); s.line(x + 6, y, x + 13, y - 6, c, 2); s.line(x + 13, y, x + 18, y, c, 2)
        s.circle(x + 6, y, 1.8, c); s.circle(x + 13, y, 1.8, c)
    elif kind == "drive":       # source: filled dot with outgoing stub
        s.circle(x + 6, y, 5, c); s.line(x + 11, y, x + 18, y, c, 2); s.arrow(x + 18, y, 1, 0, c, 4)
    elif kind == "use":         # consumer: hollow dot
        s.line(x, y, x + 7, y, c, 2); s.arrow(x + 8, y, 1, 0, c, 4); s.circle(x + 13, y, 5, "#fff", c)
    elif kind == "none":
        s.line(x + 4, y, x + 14, y, FAINT, 1.5)


# ---------------------------------------------------------------------------------------------- matrix
COLS = [("Bus cable", "between nodes"), ("Bus board", "passive, B20 below it"),
        ("COM", "chain-node master"), ("CTRL", "mono node or chain head"), ("HMI board", "H20 on both faces")]

# (line, colour, kind-band, [(icon, text) per column])
ROWS = [
    ("Shared bus lines — one copper net along the whole chain", K_SHARED, [
        ("3V3 · GND", INK, [("pass", "shared"), ("pass", "IN→OUT + tap (JP1/JP2)"), ("pass", "through"),
                            ("drive", "regulator (head)"), ("use", "powers itself, passes")]),
        ("SCLK · PICO · POCI", INK, [("pass", "shared"), ("pass", "through"), ("pass", "through"),
                                     ("drive", "SPI master"), ("use", "selected board drives POCI")]),
        ("A0 … A4", C_ADDR, [("pass", "shared"), ("pass", "through"), ("use", "decoded → CSB, stops here"),
                             ("drive", "address (head)"), ("none", "not on H20")]),
        ("SDA · SCL", C_I2C, [("pass", "shared"), ("pass", "through"), ("use", "I²C client 0x08 + n"),
                              ("drive", "I²C master + pull-ups"), ("none", "not on H20")]),
        ("AREF", INK, [("pass", "shared"), ("pass", "through"), ("pass", "through"),
                       ("drive", "DAC, DNP link"), ("use", "one owner per setup")]),
        ("AUX0 … AUX3", INK, [("pass", "shared"), ("pass", "through"), ("pass", "through"),
                              ("drive", "GPIO / timer (AUX3)"), ("use", "as declared")]),
    ]),
    ("Chained line — cut and rebuilt at every node", K_CHAIN, [
        ("STOP", K_CHAIN, [("regen", "one segment per hop"), ("regen", "IN → B20-8, B20-9 → OUT"),
                           ("regen", "count, latch n, rebuild"), ("drive", "STOP_OUT (head)"), ("none", "not on H20")]),
    ]),
    ("Node-local lines — stay inside the stack, never on the cable", K_LOCAL, [
        ("CSB", C_ADDR, [("none", ""), ("none", ""), ("create", "from A0…A4"), ("create", "GPIO"),
                         ("use", "SPI chip select")]),
        ("SDA_L · SCL_L", C_I2C, [("none", ""), ("none", ""), ("switch", "PCA9306, on while CSB low"),
                                  ("create", "2nd I²C bus (private)"), ("use", "local I²C devices")]),
        ("CLK", K_LOCAL, [("none", ""), ("none", ""), ("create", "from AUX3 (jumper)"), ("create", "timer"),
                          ("use", "ADC clock")]),
        ("START · DRDY", K_LOCAL, [("none", ""), ("none", ""), ("create", "START on general call"), ("create", "START out, DRDY in"),
                                   ("use", "ADS: START in, DRDY out")]),
        ("AUX6 · AUX7", K_LOCAL, [("none", ""), ("none", ""), ("create", "GPIO"), ("create", "GPIO"),
                                  ("use", "as declared")]),
        ("VIN", K_LOCAL, [("none", "not on v2 cable"), ("create", "wire pads W5/W6"), ("pass", "through"),
                          ("drive", "battery"), ("use", "actuators, LDOs")]),
    ]),
]

LEGEND = [("pass", "passes straight through"), ("regen", "regenerated (in ≠ out)"),
          ("create", "line starts on this board"), ("switch", "switched on and off"),
          ("drive", "drives / sources it"), ("use", "reads / consumes it"), ("none", "absent")]


def line_matrix():
    x0, lw, cw = 24, 168, 182
    rh, gh = 34, 30
    n_rows = sum(len(r) for _, _, r in ROWS)
    H = 120 + n_rows * rh + len(ROWS) * gh + 110
    W = x0 * 2 + lw + cw * len(COLS)
    s = Svg(W, H)
    s.text(x0, 34, "What each board does with each bus line", 19, bold=True)
    s.text(x0, 54, "Board roles, not specific boards: any COM, CTRL or HMI module follows its column. "
                   "Lines are grouped by kind: shared, chained, node-local.", 12, DIM)
    y = 84
    for i, (t, sub) in enumerate(COLS):
        cx = x0 + lw + i * cw
        s.rect(cx + 2, y, cw - 4, 40, "#f2f2f2", rx=5)
        s.text(cx + 12, y + 17, t, 13, bold=True); s.text(cx + 12, y + 32, sub, 10.5, DIM)
    y += 48
    for title, kc, rows in ROWS:
        s.rect(x0, y + 4, W - 2 * x0, gh - 6, kc, rx=4, op=0.12)
        s.rect(x0, y + 4, 5, gh - 6, kc, rx=1)
        s.text(x0 + 14, y + 22, title, 12.5, kc, bold=True)
        y += gh
        for name, nc, cells in rows:
            s.line(x0, y + rh, W - x0, y + rh, GRID, 1)
            s.rect(x0, y + 2, 5, rh - 4, kc, rx=1, op=0.5)
            s.text(x0 + 14, y + rh / 2 + 4.5, name, 13, nc, bold=True)
            for i, (ic, txt) in enumerate(cells):
                cx = x0 + lw + i * cw + 10
                icon(s, ic, cx, y + rh / 2, nc if nc != INK else "#444")
                s.text(cx + 26, y + rh / 2 + 4, txt, 11.5, INK if ic != "none" else DIM)
            y += rh
    y += 22
    s.text(x0, y, "Legend", 12, bold=True)
    for i, (ic, txt) in enumerate(LEGEND):
        cx = x0 + 70 + (i % 4) * 240; cy = y - 4 + (i // 4) * 24
        icon(s, ic, cx, cy, "#444"); s.text(cx + 26, cy + 4, txt, 11.5)
    s.text(x0, y + 58, "A chain node is bus board + COM + HMI boards; the head is bus board + CTRL + HMI boards; "
                       "a mono node is CTRL + HMI boards (no bus board).", 11.5, DIM)
    s.save("line_matrix.svg")


# ---------------------------------------------------------------------------------------------- paths
def mini_stack(s, x, y, title, sub, kc, draw):
    """one panel: bus board, master, two HMI boards; draw(s, geo) traces the line"""
    W, H = 300, 300
    s.rect(x, y, W, H, "#fafafa", "#dddddd", rx=8)
    s.rect(x, y, W, 4, kc, rx=2)
    s.text(x + 14, y + 26, title, 14, kc, bold=True)
    s.text(x + 14, y + 43, sub, 11, DIM)
    bx, bw = x + 70, 160
    geo = {"x": x, "bx": bx, "bw": bw, "cx": bx + bw / 2,
           "bus": y + 92, "mst": y + 152, "h1": y + 208, "h2": y + 256, "right": x + W - 12, "left": x + 12}
    labels = [("bus", "bus board"), ("mst", "master"), ("h1", "HMI"), ("h2", "HMI")]
    for k, lab in labels:
        s.rect(bx, geo[k] - 7, bw, 14, "#e9e9e9", "#bbbbbb", rx=3)
        s.text(bx + bw + 8, geo[k] + 4, lab, 10.5, DIM) if k != "bus" else None
    s.text(bx + bw / 2, geo["bus"] - 13, "bus board", 10.5, DIM, "middle")
    # cable stubs (grey, drawn under the line)
    s.line(geo["left"], geo["bus"], bx, geo["bus"], "#cccccc", 6, cap="round")
    s.line(bx + bw, geo["bus"], geo["right"], geo["bus"], "#cccccc", 6, cap="round")
    s.text(geo["left"], geo["bus"] + 22, "cable IN", 10, DIM); s.text(geo["right"], geo["bus"] + 22, "cable OUT", 10, DIM, "end")
    draw(s, geo)


def tap(s, x, y, c):
    s.circle(x, y, 4.5, "#fff", c, 2)


def p_shared(s, g):
    c = K_SHARED
    s.line(g["left"], g["bus"], g["right"], g["bus"], c, 3)
    s.line(g["cx"], g["bus"], g["cx"], g["h2"], c, 3)
    for k in ("mst", "h1", "h2"): tap(s, g["cx"] + 0, g[k], c)
    s.text(g["cx"] + 10, g["h2"] + 26, "every board may tap it", 10.5, c, "middle")


def p_address(s, g):
    a, l = C_ADDR, K_LOCAL
    s.line(g["left"], g["bus"], g["right"], g["bus"], a, 3)
    s.line(g["cx"] - 18, g["bus"], g["cx"] - 18, g["mst"] - 9, a, 3)
    s.add(f'<polygon points="{g["cx"]-18},{g["mst"]-11} {g["cx"]-6},{g["mst"]} {g["cx"]-18},{g["mst"]+11} {g["cx"]-30},{g["mst"]}" fill="{a}"/>')
    s.text(g["cx"] - 40, g["mst"] - 14, "A0…A4 == n ?", 10.5, a, "end")
    s.line(g["cx"] - 6, g["mst"], g["cx"] + 18, g["mst"], l, 3)
    s.line(g["cx"] + 18, g["mst"], g["cx"] + 18, g["h2"], l, 3)
    for k in ("h1", "h2"): tap(s, g["cx"] + 18, g[k], l)
    s.text(g["cx"] + 26, g["mst"] + 22, "CSB", 11, l, bold=True)


def p_i2c(s, g):
    b, l = C_I2C, K_LOCAL
    s.line(g["left"], g["bus"], g["right"], g["bus"], b, 3)
    s.line(g["cx"], g["bus"], g["cx"], g["mst"], b, 3)
    tap(s, g["cx"] - 22, g["mst"], b); s.line(g["cx"] - 17, g["mst"], g["cx"], g["mst"], b, 2)
    s.text(g["cx"] - 30, g["mst"] - 10, "client 0x08+n", 10, b, "end")
    # switch
    y = g["mst"] + 16
    s.line(g["cx"], g["mst"], g["cx"], y, b, 3); s.circle(g["cx"], y, 2.5, b)
    s.line(g["cx"], y, g["cx"] + 11, y + 13, b, 2.5); s.circle(g["cx"], y + 18, 2.5, l)
    s.text(g["cx"] + 14, y + 8, "on while CSB low", 10, b)
    s.line(g["cx"], y + 18, g["cx"], g["h2"], l, 3)
    for k in ("h1", "h2"): tap(s, g["cx"], g[k], l)
    s.text(g["cx"] - 10, g["h1"] - 12, "SDA_L/SCL_L", 10.5, l, "end", True)


def p_stop(s, g):
    c = K_CHAIN
    s.line(g["left"], g["bus"], g["cx"] - 20, g["bus"], c, 3)
    s.line(g["cx"] - 20, g["bus"], g["cx"] - 20, g["mst"] - 9, c, 3); s.arrow(g["cx"] - 20, g["mst"] - 9, 0, 1, c)
    s.rect(g["cx"] - 30, g["mst"] - 9, 60, 18, "#fff", c, 3, sw=2)
    s.text(g["cx"], g["mst"] + 4, "count", 10.5, c, "middle", True)
    s.line(g["cx"] + 20, g["mst"] - 9, g["cx"] + 20, g["bus"], c, 3)
    s.line(g["cx"] + 20, g["bus"], g["right"], g["bus"], c, 3); s.arrow(g["right"], g["bus"], 1, 0, c)
    # the break on the bus board
    s.line(g["cx"] - 8, g["bus"] - 9, g["cx"] + 8, g["bus"] + 9, c, 2)
    s.text(g["cx"], g["h1"] + 4, "never reaches the HMI boards", 10.5, DIM, "middle")


def p_local(s, g):
    l = K_LOCAL
    s.circle(g["cx"], g["mst"], 6, l)
    s.line(g["cx"], g["mst"], g["cx"], g["h2"], l, 3)
    for k in ("h1", "h2"): tap(s, g["cx"], g[k], l)
    s.text(g["cx"], g["bus"] + 40, "CSB, CLK, START, DRDY, AUX6/7: H20 only", 10.5, DIM, "middle")


def p_vin(s, g):
    l = K_LOCAL
    s.line(g["cx"], g["mst"], g["cx"], g["h2"], l, 3)
    for k in ("h1", "h2"): tap(s, g["cx"], g[k], l)
    s.circle(g["cx"], g["mst"], 6, l); s.text(g["cx"] + 12, g["mst"] + 22, "CTRL: battery", 10.5, l)
    s.line(g["cx"] - 40, g["bus"], g["cx"] - 40, g["mst"], l, 2, "4 3")
    s.rect(g["cx"] - 48, g["bus"] - 7, 16, 14, "#fff", l, 2, sw=1.6)
    s.text(g["cx"] - 32, g["bus"] + 36, "chain node: wire pads", 10, l)


def line_paths():
    W, H = 3 * 300 + 4 * 20, 2 * 300 + 3 * 20 + 90
    s = Svg(W, H)
    s.text(20, 34, "Where each kind of line goes in a node", 19, bold=True)
    s.text(20, 54, "Same node every time: bus board on top (cable in and out), the master (COM, or CTRL as head), "
                   "two HMI boards. One line kind per panel.", 12, DIM)
    panels = [
        ("Shared: power, SPI, AREF, AUX0…3", "one net from cable to the last HMI board", K_SHARED, p_shared),
        ("Address → chip select", "A0…A4 stop at the master; CSB starts there", C_ADDR, p_address),
        ("I²C → local segment", "shared bus above, switched local copy below", C_I2C, p_i2c),
        ("Chained: STOP", "cut on the bus board, rebuilt by the master", K_CHAIN, p_stop),
        ("Node-local: CLK, START, DRDY, AUX6/7", "start at the master, stay in the stack", K_LOCAL, p_local),
        ("VIN", "battery on a CTRL; on a chain node only from wire pads", K_LOCAL, p_vin),
    ]
    for i, (t, sub, kc, fn) in enumerate(panels):
        mini_stack(s, 20 + (i % 3) * 320, 76 + (i // 3) * 320, t, sub, kc, fn)
    s.save("line_paths.svg")


# ---------------------------------------------------------------------------------------------- setups
ROLE = {"ctrl": ("#c0392b", "#f6dcd9"), "com": ("#2f74c0", "#dbe8f7"), "bus": ("#b8860b", "#f7ebc6"),
        "sense": ("#3f8f4f", "#dcefdf"), "i2c": ("#6a9e3f", "#e8f3dc"), "flex": ("#7a4fb0", "#ece3f6")}


def brd(s, x, y, w, label, role, h=20, right=False):
    st, fi = ROLE[role]
    s.rect(x, y, w, h, fi, st, rx=4, sw=1.6)
    if right: s.text(x + w - 10, y + h / 2 + 4, label, 11, INK, "end", True)
    else: s.text(x + w / 2, y + h / 2 + 4, label, 11, INK, "middle", True)


def joint(s, x, y, label=None, dnp=False):
    """DF40 pair between two boards; y = top of the gap"""
    s.rect(x - 12, y, 24, 12, "#555" if not dnp else "#fff", "#555", rx=2, sw=1.2, dash="3 2" if dnp else None)
    if label: s.text(x + 16, y + 10, label, 9.5, DIM)


def skin(s, x, y, w, n=4):
    for i in range(n): s.circle(x + (i + 0.5) * w / n, y - 4, 3.5, "#c9a227")
    s.rect(x - 6, y, w + 12, 5, "#e2c4a8", rx=2)


def facts(s, x, y, rows, w=300):
    for i, (k, v) in enumerate(rows):
        s.text(x, y + i * 20, k, 11.5, INK, bold=True)
        s.text(x + 92, y + i * 20, v, 11.5, INK)


def panel(s, x, y, w, h, title, sub):
    s.rect(x, y, w, h, "#fafafa", "#dddddd", rx=8)
    s.text(x + 16, y + 26, title, 15, INK, bold=True)
    s.text(x + 16, y + 44, sub, 11, DIM)


def setups():
    W, H = 1200, 944
    s = Svg(W, H)
    s.text(24, 34, "The four target setups", 19, bold=True)
    s.text(24, 54, "Side views, sensing module at the bottom (electrodes on the skin), master on top. "
                   "One master per stack: a CTRL, or a COM in a chain node.", 12, DIM)
    # legend of roles
    lx = 24
    for role, lab in (("ctrl", "CTRL (MCU module)"), ("com", "COM (communication module)"), ("bus", "bus board"),
                      ("sense", "sensing module"), ("i2c", "I²C module"), ("flex", "flex carrier")):
        st, fi = ROLE[role]
        s.rect(lx, 66, 14, 12, fi, st, rx=2, sw=1.4); s.text(lx + 20, 76, lab, 11); lx += 30 + 7 * len(lab)
    s.rect(lx, 66, 14, 12, "#555", rx=2); s.text(lx + 20, 76, "DF40 joint", 11)

    # ---- 1 standalone
    x, y = 24, 92
    panel(s, x, y, 568, 240, "1 · Standalone node", "MCU module directly on the sensing module, battery-powered")
    bx = x + 40
    joint(s, bx + 100, y + 78, "top DS unfitted", dnp=True)
    brd(s, bx, y + 90, 200, "CTRL  ·  LiPo  ·  USB-C", "ctrl")
    joint(s, bx + 100, y + 116, "H20")
    brd(s, bx, y + 134, 200, "sensing module (ADS1292)", "sense")
    skin(s, bx, y + 172, 200)
    facts(s, x + 290, y + 86, [("master", "CTRL"), ("chip select", "CTRL GPIO on CSB"),
                               ("ADC clock", "internal, or CTRL timer on CLK"), ("RLD", "own (R10 fitted, R23 open)"),
                               ("power", "LiPo + charger on the CTRL")])
    s.text(x + 16, y + 224, "The smallest node: two boards, one joint, small enclosure.", 11, DIM)

    # ---- 2 node + I2C
    x = 608
    panel(s, x, y, 568, 240, "2 · Node + I²C module", "an actuator or IMU between the master and the sensing module")
    bx = x + 40
    joint(s, bx + 100, y + 78, "top DS unfitted", dnp=True)
    brd(s, bx, y + 90, 200, "CTRL  ·  LiPo", "ctrl")
    joint(s, bx + 100, y + 116, "H20")
    brd(s, bx, y + 134, 200, "I²C module (DRV2625 / IMU)", "i2c")
    joint(s, bx + 100, y + 160, "H20 (passed through)")
    brd(s, bx, y + 178, 200, "sensing module (ADS1292)", "sense")
    skin(s, bx, y + 216, 200)
    facts(s, x + 280, y + 86, [("master", "CTRL"), ("I²C module", "SDA_L/SCL_L, EN/INT on AUX6/7"),
                               ("actuator", "current from VIN (battery)"), ("sensing", "as in setup 1"),
                               ("check", "2.0 mm gap vs tallest part")])

    # ---- 3 flex array
    x, y = 24, 348
    panel(s, x, y, 1152, 270, "3 · Flex array", "up to 12 sensing modules and one MCU module on a flex carrier, no bus board, no COM")
    fx, fw = x + 40, 660
    brd(s, fx + 10, y + 70, 160, "CTRL", "ctrl")
    joint(s, fx + 90, y + 96, "H20")
    brd(s, fx, y + 114, fw, "flex carrier  ·  2 × 74LVC138  ·  oscillator", "flex", h=22)
    mods = [0, 1, 2, 3, None, 5]
    mw, gap = 66, 14
    x0 = fx + 190
    for i, m in enumerate(mods):
        mx = x0 + i * (mw + gap)
        if m is None:
            s.text(mx + mw / 2, y + 176, "…", 18, DIM, "middle", True); continue
        lab = "ADS 12" if i == 5 else f"ADS {m + 1}"
        joint(s, mx + mw / 2, y + 140)
        brd(s, mx, y + 158, mw, lab, "sense")
        skin(s, mx + 8, y + 196, mw - 16, 3)
    s.text(x0 + mw / 2, y + 226, "RLD leader", 10.5, K_SHARED, "middle", True)
    s.text(x0 + 1.5 * (mw + gap) + mw / 2, y + 226, "followers", 10.5, DIM, "middle")
    facts(s, x + 745, y + 74, [("master", "CTRL at one end of the carrier"),
                                ("chip select", "AUX0…3 + CSB → 74LVC138 → CS1…CS12"),
                                ("ADC clock", "one oscillator on the carrier → every CLK"),
                                ("sync", "START to all, DRDY from module 1 only"),
                                ("RLD", "shared on AREF: 1 leader, others followers"),
                                ("joints", "DP under the carrier per module, DS for the CTRL"),
                                ("build", "2-layer flex, stiffener under every DF40")])
    s.text(x + 16, y + 254, "The carrier replaces the bus: it routes every module directly, so no addressing protocol is involved.", 11, DIM)

    # ---- 4 bus chain
    x, y = 24, 634
    panel(s, x, y, 1152, 290, "4 · Bus chain", "one sensing module per node along the cable; the CTRL heads the chain")
    sx = [x + 40, x + 250, x + 520]
    names = ["head", "node 1", "node n"]
    cy = y + 82
    s.line(x + 30, cy, x + 690, cy, "#bbbbbb", 6, cap="round")
    for i, (bx, nm) in enumerate(zip(sx, names)):
        s.text(bx + 85, y + 72, nm, 12, INK, "middle", True)
        brd(s, bx, cy + 4, 170, "bus board", "bus")
        joint(s, bx + 85, cy + 30, "B20")
        brd(s, bx, cy + 48, 170, "CTRL  ·  LiPo" if i == 0 else "COM", "ctrl" if i == 0 else "com")
        joint(s, bx + 85, cy + 74, "H20")
        brd(s, bx, cy + 92, 170, "sensing module", "sense")
        skin(s, bx, cy + 130, 170)
        s.text(bx + 85, cy + 158, "own RLD", 10.5, K_SHARED, "middle", True)
    s.text(x + 455, cy + 70, "…", 22, DIM, "middle", True); s.text(x + 455, cy - 8, "bus cable (18-way)", 10.5, DIM, "middle")
    facts(s, x + 720, y + 74, [("masters", "CTRL at the head, a COM in every other node"),
                                ("address", "A0…A4 = n selects node n (COM → CSB)"),
                                ("enumeration", "STOP regenerated by each master (n ≤ 31)"),
                                ("I²C", "each COM switches its local segment"),
                                ("ADC clock", "CTRL timer on AUX3 → COM jumper → CLK"),
                                ("RLD", "per node (R10 fitted, R23 open)"),
                                ("start", "I²C general call 0x0A → every START"),
                                ("data ready", "head DRDY + guard time, then read all"),
                                ("power", "from the head; bypass wires on long chains")])
    s.text(x + 16, y + 274, "Bus board: two FPC (IN/OUT) or one IDC tap; with IDC, STOP takes a 2-pin link between neighbours.", 11, DIM)
    s.save("setups.svg")


# ---------------------------------------------------------------------------------------------- setups with line paths
L_SPI, L_CS, L_I2C, L_CLK, L_SYNC, L_STOP, L_RLD, L_PWR = (
    "#3f8f4f", "#7a4fb0", "#2f74c0", "#d07a00", "#16927f", "#c0392b", "#b03a7a", "#777777")


def lane(s, x, y1, y2, c, label=None, arrow="down", ly=None, dash=None, thru=(), lx=5):
    """vertical line x from y1 to y2 (y1 < y2); arrow 'down' | 'up' | 'both' | None; thru = y of boards crossed"""
    s.line(x, y1, x, y2, c, 2.4, dash)
    if arrow in ("down", "both"): s.arrow(x, y2, 0, 1, c, 6)
    if arrow in ("up", "both"): s.arrow(x, y1, 0, -1, c, 6)
    for ty in thru: s.circle(x, ty, 3.2, "#fff", c, 1.8)
    if label:
        s.text(x + lx, (ly if ly is not None else (y1 + y2) / 2 + 4), label, 10.5, c, "start" if lx > 0 else "end", True)


def hbus(s, x1, x2, y, c, label=None, dash=None):
    s.line(x1, y, x2, y, c, 2.2, dash)
    if label: s.text(x1 - 6, y + 4, label, 10, c, "end", True)


def drop(s, x, y1, y2, c):
    s.circle(x, y1, 2.6, c); s.line(x, y1, x, y2, c, 1.8); s.arrow(x, y2, 0, 1, c, 4.5)


def rld(s, x, y_board_bottom, y_skin, label="own RLD (R10)"):
    s.line(x, y_board_bottom, x, y_skin - 8, L_RLD, 2, "4 2"); s.arrow(x, y_skin - 8, 0, 1, L_RLD, 5)
    s.text(x + 6, y_skin - 10, label, 10, L_RLD, bold=True)


def setups_lines():
    W, H = 1200, 1450
    s = Svg(W, H)
    s.text(24, 34, "The four target setups — where the lines go", 19, bold=True)
    s.text(24, 54, "Side views, sensing module at the bottom (electrodes on the skin), master on top. "
                   "Arrows show who drives; a hollow dot is a board the line passes through.", 12, DIM)
    lx = 24
    for c, lab in ((L_SPI, "SPI"), (L_CS, "address / chip select"), (L_I2C, "I²C"), (L_CLK, "ADC clock"),
                   (L_SYNC, "START / DRDY"), (L_STOP, "STOP"), (L_RLD, "RLD / AREF"), (L_PWR, "power")):
        s.line(lx, 72, lx + 18, 72, c, 3); s.text(lx + 24, 76, lab, 11); lx += 44 + 6.6 * len(lab)

    # ---- 1 standalone
    x, y = 24, 92
    panel(s, x, y, 568, 330, "1 · Standalone node", "MCU module directly on the sensing module, battery-powered")
    bx, bw = x + 30, 500
    yc, ys = y + 76, y + 214
    joint(s, bx + bw - 40, yc - 12, "top DS unfitted", dnp=True)
    brd(s, bx, yc, bw, "CTRL  ·  LiPo  ·  USB-C", "ctrl")
    joint(s, bx + bw - 40, yc + 62, "H20")
    brd(s, bx, ys, bw, "sensing module (ADS1292)", "sense")
    t, b = yc + 20, ys
    lanes = [(L_SPI, "SPI", "both", None), (L_CS, "CSB", "down", None), (L_SYNC, "START", "down", None),
             (L_SYNC, "DRDY", "up", None), (L_CLK, "CLK (opt.)", "down", "5 3"), (L_PWR, "3V3", "down", None)]
    for i, (c, lab, ar, da) in enumerate(lanes):
        lane(s, bx + 30 + i * 66, t, b, c, lab, ar, ly=t + 44 + (i % 2) * 18, dash=da)
    skin(s, bx + 20, ys + 62, bw - 40, 6)
    rld(s, bx + 60, ys + 20, ys + 62)

    # ---- 2 node + I2C
    x = 608
    panel(s, x, y, 568, 330, "2 · Node + I²C module", "an actuator or IMU between the master and the sensing module")
    bx, bw = x + 30, 500
    yc, yi, ys = y + 76, y + 156, y + 236
    joint(s, bx + bw - 40, yc - 12, "top DS unfitted", dnp=True)
    brd(s, bx, yc, bw, "CTRL  ·  LiPo", "ctrl")
    joint(s, bx + bw - 15, yc + 40, "H20")
    brd(s, bx, yi, bw, "I²C module (DRV2625 / IMU)", "i2c", right=True)
    joint(s, bx + bw - 15, yi + 40, "H20")
    brd(s, bx, ys, bw, "sensing module (ADS1292)", "sense")
    t = yc + 20
    thr = [(L_SPI, "SPI", "both"), (L_CS, "CSB", "down"), (L_SYNC, "START", "down"), (L_SYNC, "DRDY", "up"),
           (L_CLK, "CLK", "down")]
    for i, (c, lab, ar) in enumerate(thr):
        lane(s, bx + 26 + i * 50, t, ys, c, lab, ar, ly=t + 34, thru=[yi + 10])
    loc = [(L_I2C, "SDA_L·SCL_L", "both"), (L_SYNC, "EN (AUX6)", "down"), (L_PWR, "VIN", "down")]
    for i, (c, lab, ar) in enumerate(loc):
        lane(s, bx + 280 + i * 80, t, yi, c, lab, ar, ly=t + 22 + (i % 2) * 18)
    skin(s, bx + 20, ys + 62, bw - 40, 6)
    rld(s, bx + 60, ys + 20, ys + 62)

    # ---- 3 flex array
    x, y = 24, 438
    panel(s, x, y, 1152, 410, "3 · Flex array", "up to 12 sensing modules and one MCU module on a flex carrier, no bus board, no COM")
    fx, fw = x + 30, 1090
    yc, yf, ym = y + 70, y + 170, y + 300
    bx, bw = fx + 10, 330
    brd(s, bx, yc, bw, "CTRL", "ctrl")
    joint(s, bx + bw - 15, yc + 40, "H20")
    st, fi = ROLE["flex"]
    s.rect(fx, yf, fw, 98, fi, st, rx=6, sw=1.6)
    s.text(fx + fw - 10, yf + 16, "flex carrier", 11, st, "end", True)
    s.rect(fx + 10, yf + 26, 110, 22, "#fff", L_CS, 3, sw=1.6); s.text(fx + 65, yf + 41, "2 × 74LVC138", 10.5, L_CS, "middle", True)
    s.rect(fx + 10, yf + 58, 110, 22, "#fff", L_CLK, 3, sw=1.6); s.text(fx + 65, yf + 73, "oscillator", 10.5, L_CLK, "middle", True)
    mw, gap = 92, 14
    x0 = fx + 380
    xb = fx + 140
    xe = x0 + 6 * (mw + gap) - gap
    buses = [(yf + 30, L_SPI, "SPI"), (yf + 44, L_SYNC, "START"), (yf + 58, L_CLK, "CLK"),
             (yf + 72, L_RLD, "AREF (RLD)"), (yf + 86, L_CS, "CS1…CS12")]
    for by, c, lab in buses:
        hbus(s, xb, xe, by, c, None, "5 3" if c == L_CS else None)
        s.text(xe + 8, by + 4, lab, 10, c, bold=True)
    s.poly([(fx + 120, yf + 37), (fx + 132, yf + 37), (fx + 132, yf + 86), (xb, yf + 86)], L_CS, 2)
    s.poly([(fx + 120, yf + 69), (fx + 128, yf + 69), (fx + 128, yf + 58), (xb, yf + 58)], L_CLK, 2)
    t = yc + 20
    lane(s, fx + 40, t, yf + 26, L_CS, "CSB + AUX0…3", "down", ly=t + 34)
    lane(s, fx + 150, t, yf + 30, L_SPI, "SPI", "both", ly=t + 34)
    lane(s, fx + 192, t, yf + 44, L_SYNC, "START", "down", ly=t + 58, thru=[yf + 30])
    lane(s, fx + 236, t, yf, L_PWR, "3V3", "down", ly=t + 34)
    for k, (by, c, _) in enumerate(buses[:2]): s.circle([fx + 150, fx + 192][k], by, 3, c)
    mods = [1, 2, 3, 4, None, 12]
    for i, m in enumerate(mods):
        mx = x0 + i * (mw + gap)
        if m is None:
            s.text(mx + mw / 2, ym + 14, "…", 20, DIM, "middle", True); continue
        joint(s, mx + mw - 12, ym - 14)
        brd(s, mx, ym, mw, f"ADS {m}", "sense")
        for k, (by, c, _) in enumerate(buses):
            drop(s, mx + 10 + k * 14, by, ym, c)
        if m == 1:
            s.poly([(mx + 80, ym), (mx + 80, yf + 94), (fx + 300, yf + 94)], L_SYNC, 2.4)
            lane(s, fx + 300, t, yf + 94, L_SYNC, "DRDY (module 1)", "up", ly=t + 72, thru=[yf + 30, yf + 44, yf + 58, yf + 72, yf + 86])
        skin(s, mx + 10, ym + 52, mw - 20, 3)
    rld(s, x0 + 20, ym + 20, ym + 52, "leader drives the RLD electrode (R10); followers R10 off, R23 on all")
    s.text(fx, y + 380, "The carrier replaces the bus: it routes every module directly, so no addressing protocol is involved.", 11, DIM)
    s.text(fx, y + 396, "Joints: a DP header under the carrier for each module, one DS on top for the CTRL at the end; 2-layer flex with a stiffener under every DF40.", 11, DIM)

    # ---- 4 bus chain
    x, y = 24, 864
    panel(s, x, y, 1152, 570, "4 · Bus chain", "one sensing module per node along the cable; the CTRL heads the chain")
    cy = y + 88
    s.rect(x + 20, cy - 6, 1112, 12, "#dddddd", rx=6)
    s.text(x + 1126, cy - 12, "bus cable (18-way)", 10.5, DIM, "end")
    stacks = [(x + 20, "head", "ctrl"), (x + 400, "node 1", "com"), (x + 780, "node n", "com")]
    s.text(x + 755, cy + 240, "…", 24, DIM, "middle", True)
    for bx, nm, role in stacks:
        bw = 330
        yb, ym, ys = cy + 30, cy + 170, cy + 330
        s.text(bx + bw / 2, cy - 12, nm, 12.5, INK, "middle", True)
        brd(s, bx, yb, bw, "bus board", "bus")
        joint(s, bx + bw - 6, yb + 40, "B20")
        brd(s, bx, ym, bw, "CTRL  ·  LiPo" if role == "ctrl" else "COM", role)
        joint(s, bx + bw - 6, ym + 40, "H20")
        brd(s, bx, ys, bw, "sensing module (ADS1292)", "sense")
        skin(s, bx + 20, ys + 62, bw - 40, 5)
        rld(s, bx + 40, ys + 20, ys + 62)
        # cable → bus board taps
        for k in (18, 68, 118, 178, 238, 298): s.line(bx + k, cy + 6, bx + k, yb, "#cfcfcf", 1.4)
        t1, b1, t2, b2 = yb + 20, ym, ym + 20, ys
        head = role == "ctrl"
        # address / CSB
        lane(s, bx + 18, t1, b1, L_CS, "A0…A4", "up" if head else "down", ly=t1 + 34)
        lane(s, bx + 18, t2, b2, L_CS, "CSB", "down", ly=t2 + 34)
        # SPI through
        lane(s, bx + 68, t1, b2, L_SPI, "SPI", "both", ly=t1 + 64, thru=[ym + 10])
        # I2C
        lane(s, bx + 118, t1, b1, L_I2C, "SDA·SCL", "up" if head else "both", ly=t1 + 34)
        # STOP
        if head:
            lane(s, bx + 178, t1, b1, L_STOP, "STOP", "up", ly=t1 + 64)
        else:
            lane(s, bx + 172, t1, b1, L_STOP, None, "down")
            lane(s, bx + 184, t1, b1, L_STOP, "STOP", "up", ly=t1 + 64)
        # clock
        lane(s, bx + 238, t1, b1, L_CLK, "AUX3", "up" if head else "down", ly=t1 + 34)
        lane(s, bx + 238, t2, b2, L_CLK, "CLK" if head else "CLK (JP1)", "down", ly=t2 + 64)
        # DRDY / START
        if head:
            lane(s, bx + 118, t2, b2, L_SYNC, "START", "down", ly=t2 + 34)
            lane(s, bx + 178, t2, b2, L_SYNC, "DRDY", "up", ly=t2 + 64)
        else:
            lane(s, bx + 118, t2, b2, L_SYNC, "START", "down", ly=t2 + 34)
        # power
        lane(s, bx + 298, t1, b2, L_PWR, "3V3", "up" if head else "down", ly=t1 + 94, thru=[ym + 10])
    s.text(x + 16, y + 504, "STOP is the only line that does not run straight along the cable: each bus board splits it into IN (down to the master) and OUT (back up).", 11, DIM)
    s.text(x + 16, y + 520, "START: every master raises its node's START on the I²C general call 0x0A, so all nodes start together; the head reads all nodes a guard time after its DRDY.", 11, DIM)
    s.text(x + 16, y + 536, "The head's I²C goes up to the shared bus as the I²C master; every COM answers as a client (0x08 + n) and switches its node's local segment.", 11, DIM)
    s.text(x + 16, y + 552, "Bus board: two FPC (IN/OUT) or one IDC tap; with IDC, STOP takes a 2-pin link between neighbours.", 11, DIM)
    s.save("setups_lines.svg")


# ---------------------------------------------------------------------------------------------- B20 -> H20 through the master
L_AUX = "#5a6f8f"


def net_col(n):
    if n in ("GND", "3V3", "VIN"): return L_PWR
    if n in ("SCLK", "PICO", "POCI"): return L_SPI
    if n[0] == "A" and n[1:].isdigit() or n == "CSB": return L_CS
    if n in ("SDA", "SCL", "SDA_L", "SCL_L"): return L_I2C
    if n.startswith("STOP"): return L_STOP
    if n == "AREF": return L_RLD
    if n == "CLK": return L_CLK
    if n in ("START", "DRDY"): return L_SYNC
    return L_AUX


def tbg(s, x, y, t, size, c, anchor="start"):
    """text on a white background (labels drawn over curves)"""
    w = 0.56 * size * len(t)
    x0 = x if anchor == "start" else x - w
    s.rect(x0 - 2, y - size + 1, w + 4, size + 3, "#ffffff", rx=2, op=0.9)
    s.text(x, y, t, size, c, anchor)


def pin_cell(s, x, y, pin, name, w=130, right=False):
    c = net_col(name)
    s.rect(x, y - 11, w, 22, "#fff", c, 3, sw=1.8)
    if right:
        s.text(x + 8, y + 4, str(pin), 10, DIM); s.text(x + w - 8, y + 4, name, 11.5, c, "end", True)
    else:
        s.text(x + 8, y + 4, name, 11.5, c, bold=True); s.text(x + w - 8, y + 4, str(pin), 10, DIM, "end")


def curve(s, x1, y1, x2, y2, c, w=2, dash=None):
    mx = (x1 + x2) / 2
    d = f' stroke-dasharray="{dash}"' if dash else ""
    s.add(f'<path d="M{x1:.1f},{y1:.1f} C{mx:.1f},{y1:.1f} {mx:.1f},{y2:.1f} {x2:.1f},{y2:.1f}" fill="none" stroke="{c}" stroke-width="{w}"{d}/>')


def face_map():
    W, H = 1040, 770
    s = Svg(W, H)
    s.text(24, 34, "What the master does between its two faces", 19, bold=True)
    s.text(24, 54, "B20 (top receptacle, from the bus board) on the left, H20 (bottom header, to the HMI boards) on the right. "
                   "Shown for a COM; the CTRL differences are listed below.", 12, DIM)
    y0, st = 120, 28
    xl, xr, cw = 40, 870, 130
    Y = lambda i: y0 + (i - 1) * st
    s.text(xl, y0 - 26, "B20 — bus face", 13, bold=True); s.text(xr + cw, y0 - 26, "H20 — HMI face", 13, INK, "end", True)
    s.rect(xl + cw + 20, y0 - 40, xr - xl - cw - 40, 20 * st + 50, "#f6f6f6", "#dddddd", rx=10)
    s.text((xl + xr + cw) / 2, y0 - 26, "master (COM)", 12, DIM, "middle", True)
    hpos = {}
    for i, n in enumerate(H20, 1): hpos.setdefault(n, []).append(i)
    xa, xb = xl + cw, xr
    # copper pass-through
    for i, n in enumerate(B20, 1):
        for j in hpos.get(n, []):
            curve(s, xa, Y(i), xb, Y(j), net_col(n), 2)
    # blocks
    bx, bw = xa + 70, 150
    def block(yt, yb, title, c):
        s.rect(bx, yt, bw, yb - yt, "#fff", c, 6, sw=2)
        s.text(bx + bw / 2, (yt + yb) / 2 + 4, title, 11.5, c, "middle", True)
    # address decoder: B20 3..7 -> H20 3 (CSB)
    block(Y(3) - 6, Y(7) + 6, "address decoder", L_CS)
    for i in range(3, 8): s.line(xa, Y(i), bx, Y(i), L_CS, 2)
    curve(s, bx + bw, Y(5), xb, Y(hpos["CSB"][0]), L_CS, 2.4)
    tbg(s, bx + bw + 8, Y(5) - 14, "CSB = (A == n)", 10, L_CS)
    # STOP
    block(Y(8) - 8, Y(9) + 8, "STOP: count, latch n", L_STOP)
    s.line(xa, Y(8), bx, Y(8), L_STOP, 2); s.arrow(bx, Y(8), 1, 0, L_STOP, 5)
    s.line(bx, Y(9), xa, Y(9), L_STOP, 2); s.arrow(xa, Y(9), -1, 0, L_STOP, 5)
    # I2C bridge
    block(Y(10) - 8, Y(11) + 8, "PCA9306, EN = ¬CSB", L_I2C)
    for i in (10, 11): s.line(xa, Y(i), bx, Y(i), L_I2C, 2)
    curve(s, bx + bw, Y(10), xb, Y(hpos["SDA_L"][0]), L_I2C, 2)
    curve(s, bx + bw, Y(11), xb, Y(hpos["SCL_L"][0]), L_I2C, 2)
    s.circle(bx - 30, Y(10), 4.5, "#fff", L_I2C, 2); s.circle(bx - 30, Y(11), 4.5, "#fff", L_I2C, 2)
    s.text(bx - 30, Y(10) - 12, "client 0x08 + n", 10, L_I2C, "middle")
    # H20-only lines start at the master
    src = {"START": "GPIO, raised on general call 0x0A", "CLK": "AUX3 jumper (COM) · timer (CTRL)",
           "DRDY": "read by the master (opt. → AUX0)", "AUX6": "GPIO", "AUX7": "GPIO"}
    for n, txt in src.items():
        j = hpos[n][0]; c = net_col(n)
        if n == "DRDY":
            s.line(xb - 60, Y(j), xb, Y(j), c, 2.4); s.arrow(xb - 60, Y(j), -1, 0, c, 5)
        else:
            s.add(f'<polygon points="{xb-60},{Y(j)-6} {xb-54},{Y(j)} {xb-60},{Y(j)+6} {xb-66},{Y(j)}" fill="{c}"/>')
            s.line(xb - 54, Y(j), xb, Y(j), c, 2.4)
        tbg(s, xb - 72, Y(j) + 4, txt, 10, c, "end")
    # AUX3 -> CLK jumper (dashed)
    curve(s, xa, Y(19), xb - 66, Y(hpos["CLK"][0]), L_CLK, 1.6, "4 3")
    for i, n in enumerate(B20, 1): pin_cell(s, xl, Y(i), i, n, cw)
    for j, n in enumerate(H20, 1): pin_cell(s, xr, Y(j), j, n, cw, right=True)
    yy = Y(20) + 50
    s.text(24, yy, "Plain curves: copper pass-through (GND reaches two H20 pins). Boxes: logic on the master. Diamonds: lines that start on the master. "
                   "Dashed: COM jumper AUX3 → CLK (open by default).", 11, DIM)
    s.text(24, yy + 18, "On a CTRL: A0…A4 and STOP_OUT are outputs (STOP_IN read as the bus 3V3 sense), SDA_L/SCL_L come from its second, private I²C bus, "
                        "and CSB, CLK come from its GPIO / timer.", 11, DIM)
    s.save("face_map.svg")


# ---------------------------------------------------------------------------------------------- cable -> bus board -> B20
# (cable pin, v2 name, stack line, B20 pin or None)
CABLE_ROWS = [(1, "AUX1", "AUX0", 16), (2, "3V3", "3V3", 2), (3, "GND", "GND", 1), (4, "AUX3", "AUX2", 18),
              (5, "A0", "A0", 3), (6, "A1", "A1", 4), (7, "A2", "A2", 5), (8, "A3", "A3", 6), (9, "A4", "A4", 7),
              (10, "POCI", "POCI", 14), (11, "PICO", "PICO", 13), (12, "SCLK", "SCLK", 12), (13, "STOP", "STOP", None),
              (14, "IO2", "AUX3", 19), (15, "SDA", "SDA", 10), (16, "SCL", "SCL", 11), (17, "AUX2", "AUX1", 17),
              (18, "extRef", "AREF", 15)]


def cable_map():
    W, H = 1100, 840
    s = Svg(W, H)
    s.text(24, 34, "Bus board: cable conductors to the B20 face", 19, bold=True)
    s.text(24, 54, "FPC bus board, one row per conductor. The cable keeps the v2 18-way order; the stack renames the four AUX lines. "
                   "The OUT connector is pin-reversed so a plain FFC links OUT to the next IN.", 12, DIM)
    y0, st = 128, 32
    Y = lambda i: y0 + (i - 1) * st
    xin, xout, cw = 40, 900, 150
    xb = 480
    s.rect(xin + cw + 30, y0 - 46, xout - xin - cw - 60, 18 * st + 58, "#f7ebc6", "#b8860b", rx=10, op=0.35)
    s.text(xin + cw + 44, y0 - 28, "bus board", 12, "#8a6d00", "start", True)
    s.text(xin, y0 - 28, "cable IN", 13, bold=True); s.text(xout + cw, y0 - 28, "cable OUT", 13, INK, "end", True)
    s.text(xb + 75, y0 - 28, "B20 (to the master)", 12, INK, "middle", True)
    for pin, v2, st_name, b in CABLE_ROWS:
        y = Y(pin); c = net_col(st_name)
        # IN cell: pin, v2 name
        s.rect(xin, y - 12, cw, 24, "#fff", c, 3, sw=1.8)
        s.text(xin + 8, y + 4, str(pin), 10, DIM); s.text(xin + 30, y + 4, v2, 11.5, c, bold=True)
        s.rect(xout, y - 12, cw, 24, "#fff", c, 3, sw=1.8)
        s.text(xout + cw - 8, y + 4, str(19 - pin), 10, DIM, "end"); s.text(xout + 8, y + 4, v2, 11.5, c, bold=True)
        if b is None:   # STOP: split
            s.line(xin + cw, y, xb, y, c, 2.4); s.arrow(xb, y, 1, 0, c, 5)
            s.line(xb + 150, y, xout, y, c, 2.4); s.arrow(xout, y, 1, 0, c, 5)
            s.rect(xb, y - 12, 150, 24, "#fff", c, 3, sw=1.8)
            s.text(xb + 75, y + 4, "B20-8 IN · B20-9 OUT", 10.5, c, "middle", True)
            continue
        if st_name == "3V3":
            jx = xb - 44
            s.poly([(xin + cw, y), (jx, y), (jx, y - 17), (xb + 190, y - 17), (xb + 190, y), (xout - 70, y)], c, 2.4)
            s.line(xout - 40, y, xout, y, c, 2.4); s.circle(jx, y, 3.5, c)
            s.rect(xout - 70, y - 7, 30, 14, "#fff", c, 2, sw=1.6); s.text(xout - 55, y + 4, "JP1", 9, c, "middle", True)
            s.line(jx, y, xb, y, c, 2.4)
            s.rect(xb - 36, y - 7, 30, 14, "#fff", c, 2, sw=1.6); s.text(xb - 21, y + 4, "JP2", 9, c, "middle", True)
        else:
            s.line(xin + cw, y, xout, y, c, 2.4)
        s.rect(xb, y - 12, 150, 24, "#fff", c, 3, sw=1.8)
        s.text(xb + 8, y + 4, f"B20-{b}", 10, DIM); s.text(xb + 142, y + 4, st_name, 11.5, c, "end", True)
        if v2 != st_name: s.text(xb - 8, y - 5, f"{v2} → {st_name}", 9.5, L_AUX, "end")
    # VIN: no conductor; wire pads only
    yv = Y(18) + 52
    c = L_PWR
    s.rect(xb, yv - 12, 150, 24, "#fff", c, 3, sw=1.8)
    s.text(xb + 8, yv + 4, "B20-20", 10, DIM); s.text(xb + 142, yv + 4, "VIN", 11.5, c, "end", True)
    s.line(xb + 150, yv, xb + 210, yv, c, 2); s.circle(xb + 216, yv, 6, "#fff", c, 2); s.circle(xb + 236, yv, 6, "#fff", c, 2)
    s.text(xb + 250, yv + 4, "W5/W6 wire pads", 10.5, c)
    s.text(xb - 12, yv + 4, "VIN has no cable conductor and is never strapped onto an AUX line: wire pads only", 10.5, c, "end")
    s.text(24, yv + 44, "STOP has no copper IN → OUT: the master rebuilds it (B20-8 in, B20-9 out). GND also on the shield tabs 19, 20.", 11, DIM)
    s.text(24, yv + 62, "3V3: JP1 links IN → OUT (cut it to take the cable out of the power path), JP2 taps the cable to the stack; "
                        "W1/W2 3V3 and W3/W4 GND wire pads for the bypass.", 11, DIM)
    s.text(24, yv + 80, "IDC bus board: one 2×9 connector crimped mid-ribbon, same conductor order, no OUT connector and no JP1; "
                        "STOP leaves the ribbon and uses a 2-pin link to the neighbour.", 11, DIM)
    s.save("cable_map.svg")


# ---------------------------------------------------------------------------------------------- AUX contention
def resistor(s, x, y, label, c=INK, w=44):
    """horizontal resistor box centred on (x, y)"""
    s.rect(x - w / 2, y - 8, w, 16, "#fff", c, 2, sw=2)
    s.text(x, y - 14, label, 11, c, "middle", True)


def driver(s, x, y, level, who, c):
    """push-pull output: box with the supply rail and a switch to it"""
    s.rect(x, y - 46, 150, 92, "#fff", c, 6, sw=2)
    s.text(x + 75, y - 28, who, 12, c, "middle", True)
    s.text(x + 75, y - 12, f"GPIO driving {level}", 11, INK, "middle")
    s.text(x + 75, y + 8, "≈ 30 Ω inside the pin", 10.5, DIM, "middle")
    s.text(x + 75, y + 30, "3.3 V rail" if level == "HIGH" else "GND", 11, INK, "middle", True)


def aux_contention():
    W, H = 1100, 800
    s = Svg(W, H)
    s.text(24, 34, "Why a series resistor on the CTRL's AUX0…AUX3 pins", 19, bold=True)
    s.text(24, 54, "At the head of a chain, the CTRL's AUX pins are wired straight onto cable lines shared by every node. "
                   "If any other board drives the same line the other way, two outputs fight.", 12, DIM)

    def scene(y, title, sub, with_r):
        s.rect(14, y, W - 28, 250, "#fbeeee" if not with_r else "#eef6ec", "#e3b5b0" if not with_r else "#b5d6ad", rx=8)
        s.text(28, y + 24, title, 15, K_CHAIN if not with_r else K_SHARED, bold=True)
        s.text(28, y + 42, sub, 11.5, DIM)
        yl = y + 130
        driver(s, 40, yl, "HIGH", "head CTRL", ROLE["ctrl"][0])
        driver(s, W - 190, yl, "LOW", "board in node k", ROLE["com"][0])
        x1, x2 = 190, W - 190
        if with_r:
            s.line(x1, yl, 250, yl, INK, 2.4); resistor(s, 272, yl, "330 Ω", K_SHARED); s.line(294, yl, x2, yl, INK, 2.4)
        else:
            s.line(x1, yl, x2, yl, INK, 2.4)
        s.rect(330, yl - 6, 440, 12, "#dddddd", rx=6, op=0.6)
        s.text(550, yl + 24, "AUX1 on the cable — shared by the whole chain", 11, DIM, "middle")
        c = K_CHAIN if not with_r else K_SHARED
        s.line(360, yl - 30, 740, yl - 30, c, 2.4); s.arrow(740, yl - 30, 1, 0, c, 7)
        if with_r:
            s.text(550, yl - 40, "I = 3.3 V / (30 + 330 + 30 Ω) ≈ 8 mA", 13, c, "middle", True)
            for i, t in enumerate(("Safe for both pins. The line sits near 0.3 V: the node wins, and the CTRL can see", "the conflict by reading its own pin back instead of being damaged by it.")):
                s.text(550, yl + 58 + 16 * i, t, 11.5, INK, "middle")
        else:
            s.text(550, yl - 40, "I = 3.3 V / (30 + 30 Ω) ≈ 55 mA", 13, c, "middle", True)
            for i, t in enumerate(("Above what a GPIO is rated for (typically 10–20 mA): the pins heat and can fail,", "the 3.3 V rail sags, and the line sits near 1.65 V, so nobody reads a valid level.")):
                s.text(550, yl + 58 + 16 * i, t, 11.5, INK, "middle")

    scene(72, "Without a resistor", "the CTRL drives AUX1 high while a board in some node drives it low", False)
    scene(336, "With 330 Ω in series at the CTRL pin", "same mistake, the current is limited", True)

    y = 604
    s.text(24, y, "When can it happen?", 14, bold=True)
    for i, t in enumerate((
        "• Two boards drive the same AUX line: the rule forbids it, but AUX lines have no fixed function and each board only declares its own use.",
        "• Power-up: before firmware runs, a board's pin may come up as an output in a default state.",
        "• A v2 shield or an older board at the other end of the cable with something wired on that conductor.")):
        s.text(24, y + 22 + 18 * i, t, 11.5, INK)
    s.text(24, y + 92, "The cost: slower edges", 14, bold=True)
    for i, t in enumerate((
        "330 Ω × about 300 pF (one metre of cable and 31 node loads) ≈ 0.1 µs rise time constant: invisible for GPIO-speed signals (decoder inputs, sync, DRDY).",
        "AUX3 carries the 512 kHz ADC clock (≈ 1 µs half-period): 0.1 µs still works, a lower 33–100 Ω keeps the edges sharper and still damps ringing on the long cable.")):
        s.text(24, y + 114 + 18 * i, t, 11.5, INK)
    s.save("aux_contention.svg")


# ---------------------------------------------------------------------------------------------- keying
def keying():
    W, H = 1160, 960
    s = Svg(W, H)
    s.text(24, 34, "Keying the DF40 joint: silkscreen arrows", 19, bold=True)
    s.text(24, 54, "The DF40 is not polarized. A board turned 180° still plugs in, and every pin then lands on another line.", 12, DIM)

    # ---- A: what a 180° turn connects
    y = 76
    s.rect(14, y, W - 28, 240, "#fbeeee", "#e3b5b0", rx=8)
    s.text(28, y + 24, "A — a board turned 180° plugs in: pin k lands on pin k + 10", 15, K_CHAIN, bold=True)
    s.text(28, y + 42, "Rows of the connector seen from the top: turning it half a turn swaps the two rows end for end.", 11.5, DIM)
    cw, ch = 46, 26
    def grid(x0, y0, names, title):
        s.text(x0, y0 - 8, title, 12, INK, bold=True)
        for col in range(10):
            for row, pin in ((0, col + 1), (1, 20 - col)):
                n = names[pin - 1]; c = net_col(n)
                cx, cy = x0 + col * (cw + 3), y0 + row * (ch + 3)
                s.rect(cx, cy, cw, ch, "#fff", c, 3, sw=1.6)
                s.text(cx + cw / 2, cy + 12, n, 9.5 if len(n) > 5 else 10.5, c, "middle", True)
                s.text(cx + cw / 2, cy + 23, str(pin), 8.5, DIM, "middle")
    grid(40, y + 74, B20, "B20 (bus face)")
    grid(40, y + 172, H20, "H20 (HMI face)")
    def bad(face):
        out = []
        for k in range(1, 11):
            a, b = face[k - 1], face[k + 9]
            if a == b: continue
            pw = {"GND", "3V3", "VIN"}
            if a in pw or b in pw: out.append((k, a, k + 10, b))
        return out
    xr = 560
    s.text(xr, y + 70, "Turned 180°, these pins meet (power on the wrong line):", 12, INK, bold=True)
    rows = [("B20", r) for r in bad(B20)] + [("H20", r) for r in bad(H20)]
    for i, (face, (k, a, k2, b)) in enumerate(rows):
        yy = y + 92 + i * 19
        s.text(xr, yy, face, 11, DIM, bold=True)
        s.text(xr + 40, yy, f"{a} ({k})", 11.5, net_col(a), bold=True)
        s.text(xr + 140, yy, "↔", 11.5, INK)
        s.text(xr + 165, yy, f"{b} ({k2})", 11.5, net_col(b), bold=True)
        hint = {"VIN": "battery voltage on a 3.3 V pin", "GND": "a signal shorted to ground", "3V3": "3.3 V forced onto a signal"}
        s.text(xr + 270, yy, hint.get(a if a in hint else b), 11, DIM)

    # ---- B: off-centre placement keys only if the outlines are held in line
    y = 332
    s.rect(14, y, W - 28, 290, "#fafafa", "#dddddd", rx=8)
    s.text(28, y + 24, "B — an off-centre connector alone does not key: it only works if something holds the outlines in line", 15, INK, bold=True)
    s.text(28, y + 42, "Top view. Lower board outline in grey, upper board in colour, connector as a dark bar.", 11.5, DIM)
    def board(x, y0, w, h, c, label, cx, cy, op=0.12, dash=None):
        s.rect(x, y0, w, h, c, c, 6, op=op, sw=1.8, dash=dash)
        s.rect(x + cx - 17, y0 + cy - 5, 34, 10, "#555", rx=2)
        if label: s.text(x + w / 2, y0 + h + 16, label, 11, INK, "middle")
    # 1: aligned, correct
    bx, by, bw, bh = 60, y + 62, 180, 120
    cx, cy = 130, 90
    board(bx, by, bw, bh, "#999999", None, cx, cy, op=0.08)
    board(bx, by, bw, bh, K_SHARED, None, cx, cy, op=0.10)
    s.text(bx + bw / 2, y + 252, "correct: outlines and connectors coincide", 11, INK, "middle")
    # 2: rotated, outlines held in line -> connectors miss
    bx2 = 420
    board(bx2, by, bw, bh, "#999999", None, cx, cy, op=0.08)
    board(bx2, by, bw, bh, K_SHARED, None, bw - cx, bh - cy, op=0.10, dash="6 3")
    s.text(bx2 + bw / 2, y + 252, "turned 180°, outlines held by the housing:", 11, INK, "middle")
    s.text(bx2 + bw / 2, y + 268, "the connectors no longer meet, it cannot plug in  ✓", 11, K_SHARED, "middle", True)
    # 3: rotated freely around the connector -> mates, outline sticks out
    bx3 = 780
    board(bx3, by, bw, bh, "#999999", None, cx, cy, op=0.08)
    rx, ry = bx3 + cx - (bw - cx), by + cy - (bh - cy)
    board(rx, ry, bw, bh, K_CHAIN, None, bw - cx, bh - cy, op=0.10, dash="6 3")
    s.text(bx3 + bw / 2 + 40, y + 252, "turned 180° with nothing holding it:", 11, INK, "middle")
    s.text(bx3 + bw / 2 + 40, y + 268, "it pivots on the connector and plugs in  ✗", 11, K_CHAIN, "middle", True)

    # ---- C: the rule: silkscreen arrows, free outlines
    y = 638
    s.rect(14, y, W - 28, 300, "#eef6ec", "#b5d6ad", rx=8)
    s.text(28, y + 24, "C — the rule: outlines stay free, every DF40 carries a pin-1 dot and an arrow", 15, K_SHARED, bold=True)
    s.text(28, y + 42, "Board size and shape depend on the project, so nothing mechanical keys the joint. "
                       "The silkscreen does: when the stack is right, every arrow points the same way in top view.", 11.5, DIM)
    def marked(x, y0, w, h, c, label, ax, ay, turned=False):
        s.rect(x, y0, w, h, c, c, 8, op=0.08, sw=1.6)
        dx = -1 if turned else 1
        s.rect(x + ax - 17, y0 + ay - 5, 34, 10, "#555", rx=2)
        px = x + ax - 21 if not turned else x + ax + 21
        s.circle(px, y0 + ay - 9, 3, INK)                       # pin-1 dot
        x1, x2 = x + ax - 18 * dx, x + ax + 18 * dx
        s.line(x1, y0 + ay + 18, x2, y0 + ay + 18, INK, 2.4); s.arrow(x2, y0 + ay + 18, dx, 0, INK, 7)
        if label: s.text(x + w / 2, y0 + h + 16, label, 11, INK, "middle")
    marked(40, y + 74, 200, 170, ROLE["sense"][0], "sensing module (16 × 11 mm)", 150, 120)
    marked(270, y + 64, 250, 190, ROLE["ctrl"][0], "CTRL (radio, USB-C, battery)", 120, 70)
    marked(550, y + 120, 220, 90, ROLE["bus"][0], "bus board (connector strip)", 150, 30)
    # stacked: right vs turned
    sx = 820
    s.text(sx, y + 84, "check before plugging", 12, INK, bold=True)
    s.rect(sx, y + 100, 190, 60, "#fff", "#cccccc", 6)
    s.line(sx + 30, y + 120, sx + 70, y + 120, INK, 2.4); s.arrow(sx + 70, y + 120, 1, 0, INK, 7)
    s.line(sx + 30, y + 140, sx + 70, y + 140, INK, 2.4); s.arrow(sx + 70, y + 140, 1, 0, INK, 7)
    s.text(sx + 84, y + 134, "same way:", 11, K_SHARED, bold=True); s.text(sx + 84, y + 150, "plug in ✓", 11, K_SHARED)
    s.rect(sx, y + 176, 190, 60, "#fff", "#cccccc", 6)
    s.line(sx + 30, y + 196, sx + 70, y + 196, INK, 2.4); s.arrow(sx + 70, y + 196, 1, 0, INK, 7)
    s.line(sx + 70, y + 216, sx + 30, y + 216, K_CHAIN, 2.4); s.arrow(sx + 30, y + 216, -1, 0, K_CHAIN, 7)
    s.text(sx + 84, y + 210, "opposite:", 11, K_CHAIN, bold=True); s.text(sx + 84, y + 226, "turn the board ✗", 11, K_CHAIN)
    s.text(sx, y + 262, "upper arrow: board above", 10.5, DIM); s.text(sx, y + 276, "lower arrow: board below", 10.5, DIM)
    s.save("keying.svg")


# ---------------------------------------------------------------------------------------------- power paths per configuration
P_BAT, P_33, P_ANA, P_EXT, P_OFF = "#d07a00", "#2f74c0", "#3f8f4f", "#7a4fb0", "#bbbbbb"


def pboard(s, x, y, w, h, role, label):
    st, fi = ROLE[role]
    s.rect(x, y, w, h, fi, st, rx=6, sw=1.6)
    s.text(x + 8, y + 13, label, 10.5, st, bold=True)


def chip(s, x, y, w, label, c, h=22):
    s.rect(x, y, w, h, "#fff", c, 3, sw=1.6)
    s.text(x + w / 2, y + h / 2 + 4, label, 10, c, "middle", True)


def pwire(s, pts, c, w=2.8, dash=None, end=True):
    s.poly(pts, c, w, dash)
    if end:
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        s.arrow(x2, y2, x2 - x1, y2 - y1, c, 6)


def ptext(s, x, y, t, c=INK, size=10.5, bold=False, anchor="start"):
    s.text(x, y, t, size, c, anchor, bold)


def ctrl_chips(s, x, y, w):
    """CTRL board power chain; returns (x of the LDO output, y of the chain line, x of VBAT)"""
    yy = y + 24
    chip(s, x + 10, yy, 50, "USB-C", "#555")
    chip(s, x + 76, yy, 80, "charger", P_BAT)
    chip(s, x + 172, yy, 50, "LiPo", P_BAT)
    chip(s, x + 238, yy, 62, "LDO 3V3", P_33)
    pwire(s, [(x + 60, yy + 11), (x + 76, yy + 11)], "#555", 2)
    pwire(s, [(x + 156, yy + 11), (x + 172, yy + 11)], P_BAT, 2.4)
    pwire(s, [(x + 222, yy + 11), (x + 238, yy + 11)], P_BAT, 2.4)
    if w > 360:
        chip(s, x + 318, yy, 80, "MCU + radio", P_33)
        pwire(s, [(x + 300, yy + 11), (x + 318, yy + 11)], P_33, 2.4)
    return x + 269, yy + 22, x + 197


def sense_chips(s, x, y, top_x):
    """sensing module: 3V3 in at top_x -> TPS7A02 -> AVDD, and DVDD direct"""
    yy = y + 20
    chip(s, top_x - 50, yy, 100, "TPS7A02", P_ANA)
    chip(s, top_x + 70, yy, 90, "ADS1292R", INK)
    pwire(s, [(top_x + 50, yy + 11), (top_x + 70, yy + 11)], P_ANA, 2.4)
    ptext(s, top_x + 54, yy - 2, "AVDD", P_ANA, 9.5, True)


def power_paths():
    W, H = 1200, 1530
    s = Svg(W, H)
    s.text(24, 34, "Power paths in each configuration", 19, bold=True)
    s.text(24, 54, "Where the current comes from and which joints it crosses. One DF40 contact carries 0.3 A, one cable conductor about 0.5 A.", 12, DIM)
    lx = 24
    for c, lab, d in ((P_BAT, "battery / VIN", None), (P_33, "3V3 (logic, LDO inputs)", None), (P_ANA, "local analog rail", None),
                      (P_EXT, "external supply (long chain)", None), (P_OFF, "not used / cut", "4 3")):
        s.line(lx, 72, lx + 22, 72, c, 3, d); ptext(s, lx + 28, 76, lab, INK, 11); lx += 60 + 6.4 * len(lab)

    # ---- 1 standalone
    x, y = 24, 92
    panel(s, x, y, 568, 340, "1 · Standalone node", "one source: the CTRL's LiPo, charged over USB-C")
    cx0 = x + 20
    pboard(s, cx0, y + 60, 528, 60, "ctrl", "CTRL")
    lo, ly, vb = ctrl_chips(s, cx0, y + 60, 528)
    pboard(s, cx0, y + 230, 528, 56, "sense", "sensing module")
    sense_chips(s, cx0, y + 230, lo)
    pwire(s, [(lo, ly), (lo, y + 250)], P_33)
    ptext(s, lo + 8, y + 170, "3V3 · H20-9", P_33, 10.5, True)
    ptext(s, lo + 8, y + 184, "one contact, a few mA", DIM, 10)
    s.line(vb, ly, vb, y + 230, P_OFF, 2, "4 3")
    ptext(s, vb - 8, y + 170, "VIN · H20-17", P_BAT, 10.5, True, "end")
    ptext(s, vb - 8, y + 184, "passes, unused here", DIM, 10, anchor="end")
    ptext(s, x + 16, y + 320, "The sensing module makes its own clean analog rail from 3V3 (TPS7A02).", DIM, 11)

    # ---- 2 node + I2C module
    x = 608
    panel(s, x, y, 568, 340, "2 · Node + I²C module", "same source; the actuator draws from VIN (battery), not 3V3")
    cx0 = x + 20
    pboard(s, cx0, y + 60, 528, 60, "ctrl", "CTRL")
    lo, ly, vb = ctrl_chips(s, cx0, y + 60, 528)
    pboard(s, cx0, y + 160, 528, 56, "i2c", "I²C module")
    chip(s, vb - 60, y + 180, 120, "DRV2625 + motor", P_BAT)
    pboard(s, cx0, y + 250, 528, 56, "sense", "sensing module")
    sense_chips(s, cx0, y + 250, lo)
    pwire(s, [(vb, ly), (vb, y + 180)], P_BAT)
    ptext(s, vb - 8, y + 150, "VIN · H20-17", P_BAT, 10.5, True, "end")
    pwire(s, [(lo, ly), (lo, y + 270)], P_33)
    s.circle(lo, y + 188, 3.5, "#fff", P_33, 1.8)
    ptext(s, lo + 8, y + 150, "3V3 · H20-9", P_33, 10.5, True)
    ptext(s, lo + 8, y + 240, "passed through", DIM, 10)
    ptext(s, x + 16, y + 320, "VIB_DRV2625: DRV_VDD from VIN through a 0R; a DNP 0R from 3V3 for chain nodes without a VIN wire.", DIM, 11)

    # ---- 3 flex array
    x, y = 24, 448
    panel(s, x, y, 1152, 290, "3 · Flex array", "one source: the CTRL at the end of the carrier; 3V3 spread to every module by the carrier")
    cx0 = x + 20
    pboard(s, cx0, y + 56, 420, 60, "ctrl", "CTRL")
    lo, ly, vb = ctrl_chips(s, cx0, y + 56, 420)
    st, fi = ROLE["flex"]
    s.rect(cx0, y + 150, 1110, 30, fi, st, 6, sw=1.6); ptext(s, cx0 + 10, y + 169, "flex carrier: 3V3 plane", st, 10.5, True)
    pwire(s, [(lo, ly), (lo, y + 165)], P_33, end=False)
    s.line(lo, y + 165, cx0 + 1066, y + 165, P_33, 3)
    ptext(s, lo + 8, y + 140, "3V3 · one H20 contact", P_33, 10.5, True)
    for i in range(6):
        mx = cx0 + 470 + i * 110
        if i == 4:
            ptext(s, mx + 45, y + 230, "…", DIM, 18, True, "middle"); continue
        pboard(s, mx, y + 205, 92, 50, "sense", f"ADS {12 if i == 5 else i + 1}")
        chip(s, mx + 8, y + 224, 76, "TPS7A02", P_ANA, 20)
        pwire(s, [(mx + 46, y + 165), (mx + 46, y + 224)], P_33, 2.2)
    ptext(s, x + 16, y + 274, "Twelve modules at a few mA each stay far below the 0.3 A of one DF40 contact.", DIM, 11)

    # ---- chain helpers
    def chain_stack(bx, yb, role, jp1="fit", jp2="fit", wpad=False, head=False):
        """bus board + master + sensing; returns dict of key points"""
        bw = 330
        pboard(s, bx, yb, bw, 58, "bus", "bus board")
        yl = yb + 32
        jx = bx + 110
        # IN -> junction -> JP1 -> OUT
        c_in = P_OFF if head else P_33
        s.line(bx, yl, jx, yl, c_in, 3, "4 3" if head else None)
        s.circle(jx, yl, 3.5, INK)
        c1 = P_33 if jp1 == "fit" else P_OFF
        s.line(jx, yl, bx + 220, yl, c1, 3, None if jp1 == "fit" else "4 3")
        chip(s, bx + 220, yl - 9, 36, "JP1" + (" ✂" if jp1 == "cut" else ""), INK if jp1 == "fit" else K_CHAIN, 18)
        s.line(bx + 256, yl, bx + bw, yl, c1, 3, None if jp1 == "fit" else "4 3")
        # W1/W2 pad
        s.line(jx, yl, jx + 40, yb + 14, INK, 1.4); s.circle(jx + 46, yb + 12, 6, "#fff", INK, 1.6)
        ptext(s, jx + 56, yb + 16, "W1/W2", DIM, 9.5)
        # JP2 down to the stack
        c2 = P_33 if jp2 == "fit" else P_OFF
        chip(s, jx - 18, yb + 40, 36, "JP2" + (" ✂" if jp2 == "cut" else ""), INK if jp2 == "fit" else K_CHAIN, 16)
        pboard(s, bx, yb + 90, bw, 50, role, "CTRL" if role == "ctrl" else "COM")
        pboard(s, bx, yb + 170, bw, 50, "sense", "sensing module")
        chip(s, jx - 50, yb + 190, 100, "TPS7A02", P_ANA, 20)
        return {"jx": jx, "yl": yl, "yb": yb, "bw": bw, "c2": c2}

    def chain(y, long_):
        X = [24 + 30, 24 + 420, 24 + 810]
        names = ["head", "node 1", "node n"]
        yb = y + (110 if long_ else 70)
        pts = []
        for i, (bx, nm) in enumerate(zip(X, names)):
            ptext(s, bx + 290, yb - 10, nm, INK, 12, True, "middle")
            head = i == 0
            k = chain_stack(bx, yb, "ctrl" if head else "com", jp2="cut" if (head and long_) else "fit", head=head)
            pts.append((bx, k))
            jx, yl = k["jx"], k["yl"]
            if head:
                chip(s, bx + 200, yb + 110, 50, "LiPo", P_BAT); chip(s, jx - 32, yb + 110, 64, "LDO 3V3", P_33)
                pwire(s, [(bx + 200, yb + 121), (jx + 32, yb + 121)], P_BAT, 2.4)
                # LDO -> own sensing module
                pwire(s, [(jx, yb + 132), (jx, yb + 190)], P_33)
                if long_:
                    s.line(jx, yb + 56, jx, yb + 110, P_OFF, 2.4, "4 3")
                    ptext(s, jx + 8, yb + 77, "JP2 cut: the CTRL powers only itself", K_CHAIN, 10, True)
                else:
                    pwire(s, [(jx, yb + 110), (jx, yb + 56)], P_33)
                    ptext(s, jx + 8, yb + 77, "B20-2: the whole chain, one contact (0.3 A)", P_33, 10, True)
            else:
                chip(s, jx - 40, yb + 110, 80, "COM MCU", P_33)
                pwire(s, [(jx, yb + 56), (jx, yb + 110)], P_33)
                pwire(s, [(jx, yb + 132), (jx, yb + 190)], P_33)
        # cable segments between bus boards
        for (bxa, ka), (bxb, kb) in zip(pts, pts[1:]):
            s.line(bxa + ka["bw"], ka["yl"], bxb, kb["yl"], P_33, 3.4)
        ptext(s, 24 + 414, pts[0][1]["yl"] + 18, "cable 3V3", P_33, 10, True, "middle")
        ptext(s, 24 + 765, pts[0][1]["yl"] + 52, "…", DIM, 20, True, "middle")
        return pts, yb

    # ---- 4 bus chain, short
    y = 754
    panel(s, 24, y, 1152, 330, "4 · Bus chain, short (default)", "one source: the head CTRL; 3V3 goes up through its top DF40, then along the cable to every node")
    chain(y, False)
    ptext(s, 40, y + 314, "Limit: everything crosses one DF40 contact (0.3 A) and the first cable conductor (≈ 0.5 A), so this holds for a handful of nodes.", DIM, 11)

    # ---- 5 bus chain, long
    y = 1100
    panel(s, 24, y, 1152, 410, "5 · Bus chain, long", "one source: an external 3V3 supply on the wire pads; at the head JP2 is cut so the CTRL never meets it")
    pts, yb = chain(y, True)
    # external supply and its wire to the head and to node n
    ex, ey = 24 + 470, y + 56
    s.rect(ex, ey, 200, 26, "#fff", P_EXT, 4, sw=1.8); ptext(s, ex + 100, ey + 17, "external 3V3 supply", P_EXT, 11, True, "middle")
    hx = pts[0][1]["jx"] + 46; nx = pts[2][1]["jx"] + 46
    pwire(s, [(ex, ey + 13), (hx, ey + 13), (hx, yb + 6)], P_EXT, 3)
    pwire(s, [(ex + 200, ey + 13), (nx, ey + 13), (nx, yb + 6)], P_EXT, 3, dash="6 3")
    ptext(s, nx + 8, ey + 30, "optional extra feed", P_EXT, 10)
    ptext(s, 40, y + 360, "GND gets a parallel wire and is never cut (the signals return through the cable). Actuators on chain nodes take VIN from the W5/W6 wire pads.", DIM, 11)
    ptext(s, 40, y + 378, "Back-powering: every bus board pulls STOP_IN up to the cable 3V3 (100k); the head CTRL reads it and keeps its bus outputs off until the chain is powered.", DIM, 11)
    s.save("power_paths.svg")


# ---------------------------------------------------------------------------------------------- bus 3V3 sensing at the head
def bus_sense():
    W, H = 1160, 470
    s = Svg(W, H)
    s.text(24, 34, "Back-powering: how the head CTRL can tell the chain's 3V3 is on", 19, bold=True)
    s.text(24, 54, "Long chain, head node, JP2 cut. B20-2 (3V3) is on the CTRL side of the cut, so it cannot show the cable's 3V3.", 12, DIM)
    def head(x, y, title, sub, ok):
        s.rect(x, y, 540, 380, "#eef6ec" if ok else "#fbeeee", "#b5d6ad" if ok else "#e3b5b0", rx=8)
        s.text(x + 14, y + 24, title, 14, K_SHARED if ok else K_CHAIN, bold=True)
        s.text(x + 14, y + 42, sub, 11, DIM)
        pboard(s, x + 20, y + 70, 500, 120, "bus", "head bus board")
        yl = y + 110; jx = x + 140
        s.line(x + 20, yl, x + 520, yl, P_33, 3); s.circle(jx, yl, 3.5, INK)
        ptext(s, x + 516, yl - 8, "3V3_IN = cable 3V3 (external supply)", P_33, 10, True, "end")
        chip(s, jx - 18, yl + 20, 36, "JP2 ✂", K_CHAIN, 16)
        s.line(jx, yl, jx, yl + 20, P_33, 2.4); s.line(jx, yl + 36, jx, y + 240, P_OFF, 2.4, "4 3")
        pboard(s, x + 20, y + 240, 500, 110, "ctrl", "head CTRL")
        chip(s, jx - 32, y + 270, 64, "LDO 3V3", P_33)
        ptext(s, jx + 8, y + 222, "B20-2 = CTRL's own 3V3", DIM, 10)
        chip(s, x + 330, y + 300, 120, "GPIO (sense)", INK)
        if ok:
            sx = x + 360
            s.line(sx, yl, sx, yl + 22, P_33, 2.4); chip(s, sx - 22, yl + 22, 44, "100k", P_33, 16)
            s.line(sx, yl + 38, sx, yl + 58, K_CHAIN, 2.4)
            s.line(x + 300, yl + 58, x + 420, yl + 58, K_CHAIN, 2.4)
            ptext(s, x + 296, yl + 62, "STOP_IN", K_CHAIN, 10, True, "end")
            ptext(s, x + 424, yl + 62, "(unused at the head)", DIM, 10)
            pwire(s, [(sx, yl + 58), (sx, y + 300)], K_CHAIN, 2.4)
            ptext(s, sx + 8, y + 230, "B20-8", K_CHAIN, 10, True)
            chip(s, x + 470, y + 300, 40, "1M", DIM, 22); s.line(x + 450, y + 311, x + 470, y + 311, DIM, 1.6)
            ptext(s, x + 34, y + 336, "Cable 3V3 on → STOP_IN high → firmware enables the bus outputs.", INK, 10.5)
        else:
            s.line(jx, y + 220, x + 330, y + 311, K_CHAIN, 1.6, "4 3")
            ptext(s, x + 34, y + 336, "Sensing B20-2 only sees the CTRL's own LDO: always on.", INK, 10.5)
    head(14, 72, "Sensing B20-2: does not work", "B20-2 is the stack side of JP2", False)
    head(606, 72, "Sensing STOP_IN: works", "100k pull-up from STOP_IN to 3V3_IN on every bus board, GPIO + 1M pull-down on the CTRL", True)
    s.save("bus_sense.svg")


# ---------------------------------------------------------------------------------------------- I2C segments
def i2c_segments():
    W, H = 1160, 900
    s = Svg(W, H)
    s.text(24, 34, "I²C: who sees what on the shared bus", 19, bold=True)
    s.text(24, 54, "The shared SDA/SCL runs along the whole chain. A COM's PCA9306 joins its node's local segment to it while that node is selected (CSB low).", 12, DIM)
    B, L = C_I2C, "#6aa0d8"

    def dev(x, y, name, addr, c=B, warn=False):
        s.rect(x, y, 112, 34, "#fff", K_CHAIN if warn else c, 4, sw=2 if warn else 1.6)
        s.text(x + 56, y + 14, name, 10.5, INK, "middle", True)
        s.text(x + 56, y + 28, addr, 10, K_CHAIN if warn else DIM, "middle", warn)

    def scene(y, title, sub, fixed):
        s.rect(14, y, W - 28, 390, "#eef6ec" if fixed else "#fbeeee", "#b5d6ad" if fixed else "#e3b5b0", rx=8)
        s.text(28, y + 24, title, 15, K_SHARED if fixed else K_CHAIN, bold=True)
        s.text(28, y + 42, sub, 11.5, DIM)
        ys = y + 120                      # shared bus
        s.line(40, ys, W - 40, ys, B, 4); ptext(s, W - 44, ys - 8, "shared SDA/SCL (whole chain)", B, 11, True, "end")
        # head CTRL
        hx = 40
        pboard(s, hx, y + 62, 300, 30, "ctrl", "head CTRL: I²C master")
        s.line(hx + 150, y + 92, hx + 150, ys, B, 3)
        if fixed:
            s.line(hx + 60, y + 92, hx + 60, y + 150, L, 3, "6 3")
            s.rect(hx + 10, y + 150, 300, 150, "#fff", L, 6, sw=1.4, dash="5 3")
            ptext(s, hx + 18, y + 166, "CTRL's 2nd I²C bus (private)", L, 10.5, True)
            dev(hx + 20, y + 178, "gauge + charger", "0x36 · 0x6A"); dev(hx + 150, y + 178, "MCP4728 DAC", "0x60")
            dev(hx + 20, y + 230, "head HMI device", "e.g. DRV2625 0x5A"); ptext(s, hx + 140, y + 252, "(H20 SDA_L/SCL_L)", DIM, 10)
            ptext(s, hx + 18, y + 290, "never sees enumeration or general calls", K_SHARED, 10.5, True)
        else:
            for i, (n, a, w) in enumerate((("gauge + charger", "0x36 · 0x6A", False), ("MCP4728 DAC", "0x60 · general call!", True),
                                           ("head HMI device", "on SDA_L = SDA", True))):
                dx = hx + 20 + i * 100 if False else hx + i * 120
                dev(dx, ys + 40, n, a, warn=w); s.line(dx + 56, ys, dx + 56, ys + 40, B, 2)
            ptext(s, hx, ys + 100, "Strapped to the shared bus: they see the enumeration", K_CHAIN, 10.5, True)
            ptext(s, hx, ys + 114, "pulses and every general call (0x06, 0x0A, 0x0C).", K_CHAIN, 10.5, True)
        # COM nodes
        for k, (nx, n, sel) in enumerate(((440, 16, True), (800, 3, False))):
            pboard(s, nx, y + 62, 300, 30, "com", f"node {n}: COM client 0x{8 + n:02X}" + ("  (selected)" if sel and not fixed else ""))
            s.line(nx + 60, y + 92, nx + 60, ys, B, 3)
            # bridge
            bx = nx + 200
            s.line(bx, ys, bx, ys + 30, B, 3)
            closed = sel and not fixed
            s.rect(bx - 40, ys + 30, 80, 24, "#fff", B, 4, sw=1.6)
            ptext(s, bx, ys + 46, "PCA9306 " + ("on" if (sel and not fixed) or (sel and fixed and False) else "off"), B, 10, True, "middle")
            c = B if closed else P_OFF
            s.line(bx, ys + 54, bx, ys + 84, c, 3, None if closed else "4 3")
            s.rect(nx + 60, ys + 84, 240, 110, "#fff", c, 6, sw=1.4, dash=None if closed else "5 3")
            ptext(s, nx + 68, ys + 100, f"node {n} local segment", c, 10.5, True)
            if n == 16:
                dev(nx + 80, ys + 112, "LIS3DH accel.", "0x18 = COM 16!" if not fixed else "0x18: no clash", warn=not fixed)
                dev(nx + 200, ys + 112, "DRV2625", "0x5A")
            else:
                dev(nx + 80, ys + 112, "DRV2625", "0x5A"); dev(nx + 200, ys + 112, "IMU", "0x68")
        if fixed:
            for i, t in enumerate(("Rule: talk to the COMs (and send general calls) only with A0…A4 = 0, so no local segment is connected;",
                                   "talk to node n's devices with A0…A4 = n. Then a local device may use any address, even 0x18.")):
                ptext(s, 440, y + 350 + 16 * i, t, INK, 11)
        else:
            for i, t in enumerate(("While node 16 is selected, its LIS3DH (0x18) and the COM of node 16 (0x08 + 16 = 0x18) answer together.",
                                   "General calls also reach the selected node's local devices.")):
                ptext(s, 440, y + 350 + 16 * i, t, INK, 11)

    scene(76, "A — today", "the head's own devices and its HMI segment sit on the shared bus; a selected node joins its segment to it", False)
    scene(484, "B — proposed", "the CTRL keeps its devices on a second, private I²C bus; COMs are only addressed while no node is selected", True)
    s.save("i2c_segments.svg")


# ---------------------------------------------------------------------------------------------- mixed v2/v3 chains
def mixed_chain():
    W, H = 1180, 760
    s = Svg(W, H)
    s.text(24, 34, "Mixing v2 boards into a v3 chain", 19, bold=True)
    s.text(24, 54, "Same 18-way cable, so v2 boards plug in. What still works, per feature. v2 COM_MOD: HC32L110 + 74HC688, shared SDA/SCL wired straight to its submodule row, no PCA9306.", 12, DIM)
    OK, MID, NO = K_SHARED, "#d07a00", K_CHAIN
    cols = [("v3 COM node", "reference"), ("v2 COM_MOD,", "current firmware"), ("v2 COM_MOD,", "reflashed (C1 build)"), ("v2 shield as head", "S_XIAO / S_PICO / S_TEENSY4")]
    rows = [
        ("Enumeration", [(OK, "✓"), (MID, "works, but its downstream neighbour can take its address (rising-edge race)"), (OK, "✓ falling-edge rule"), (OK, "✓ firmware: commit pulse")]),
        ("More than 31 nodes", [(OK, "inert overflow"), (NO, "counter wraps to 0: answers 'nobody'"), (OK, "✓"), (OK, "✓ firmware")]),
        ("I²C client address", [(OK, "0x08 + n"), (NO, "n (1…7 in the reserved range)"), (OK, "0x08 + n"), (OK, "—")]),
        ("Re-enumeration (0x06)", [(OK, "✓"), (NO, "general call off: power-cycle"), (OK, "✓"), (OK, "✓ firmware")]),
        ("Synchronous START (0x0A)", [(OK, "✓ drives H20 START"), (NO, "✗"), (MID, "no START on the v2 row"), (OK, "✓ firmware")]),
        ("Shared ADC clock (AUX3)", [(OK, "AUX3-CLK jumper"), (NO, "IO2 not routed to the stack"), (NO, "✗ hardware"), (NO, "IO2 = SYNC header, no timer")]),
        ("Local I²C isolation", [(OK, "PCA9306"), (NO, "submodule I²C on the shared bus"), (NO, "✗ hardware"), (NO, "shield DAC on the shared bus")]),
        ("Bus 3V3 sense / bypass", [(OK, "bus board"), (MID, "own FPCs, 3V3 straight through"), (MID, "same"), (NO, "no sense: back-powering possible")]),
        ("HMI boards", [(OK, "DF40 H20"), (MID, "v2 1.27 mm row only"), (MID, "same"), (OK, "—")]),
    ]
    x0, lw, cw, rh = 24, 200, 238, 44
    y = 80
    for i, (a, b) in enumerate(cols):
        cx = x0 + lw + i * cw
        s.rect(cx + 2, y, cw - 4, 40, "#f2f2f2", rx=5)
        s.text(cx + 12, y + 17, a, 12.5, bold=True); s.text(cx + 12, y + 32, b, 10.5, DIM)
    y += 48
    def wrap(t, n=34):
        out, cur = [], ""
        for w in t.split():
            if len(cur) + len(w) + 1 > n: out.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        return out + [cur]
    for name, cells in rows:
        s.line(x0, y + rh, W - x0, y + rh, GRID, 1)
        s.text(x0 + 6, y + rh / 2 + 4, name, 12.5, INK, bold=True)
        for i, (c, t) in enumerate(cells):
            cx = x0 + lw + i * cw + 10
            s.circle(cx + 5, y + rh / 2, 5, c)
            lines = wrap(t)
            for k, ln in enumerate(lines[:2]):
                s.text(cx + 16, y + rh / 2 + 4 + (k - (len(lines[:2]) - 1) / 2) * 13, ln, 10.5, INK)
        y += rh
    y += 24
    s.text(24, y, "What it means for a mixed chain", 14, bold=True)
    for i, t in enumerate((
        "• The controller has to know which nodes are v2 (address n, no general call) — it cannot tell from enumeration alone.",
        "• A v2 node's submodule I²C devices sit on the shared bus all the time: they see enumeration and general calls, and must not share an address with any",
        "  COM (0x09…0x27) or with another v2 node's devices. The A0…A4 = 0 rule (§5.2) does not protect them.",
        "• No shared clock and no START: a v2 node samples on its own clock, so its data cannot be aligned sample by sample with the v3 nodes.")):
        s.text(24, y + 22 + 18 * i, t, 11.5, INK)
    s.save("mixed_chain.svg")




# ---------------------------------------------------------------------------------------------- 12 x 1 forearm bracelet: build options
def flex_12x1():
    W, H = 1300, 1500
    s = Svg(W, H)
    s.text(24, 34, "12 × 1 forearm bracelet: build options", 19, bold=True)
    s.text(24, 54, "Top view, same scale everywhere (3 px per mm). Module 16 × 11 mm (EMG_DAQ_ADS1292), drawn unturned at a 20 mm pitch; the chosen draft (option 1) turns them 90° at 13 mm (156 mm). "
                   "Flex purple, rigid yellow, FFC grey.", 12, DIM)
    sc = 3.0
    MW, MH, P = 16.0, 11.0, 20.0
    FLEX, FLEX_ST = "#7a4fb0", "#5c3a8a"
    def mod(x, y, n=None, rot=False):
        w, h = (MH, MW) if rot else (MW, MH)
        s.rect(x, y, w * sc, h * sc, ROLE["sense"][1], ROLE["sense"][0], 2, sw=1)
        if n: s.text(x + w * sc / 2, y + h * sc / 2 + 4, str(n), 9.5, DIM, "middle")
    def flex(x, y, w, h, op=0.35, dash=None):
        s.rect(x, y, w, h, FLEX, FLEX_ST, 3, op=op, sw=1.3, dash=dash)
    def rigid(x, y, w, h):
        s.rect(x, y, w, h, ROLE["bus"][1], ROLE["bus"][0], 2, sw=1.2)
    def ffc(x, y, w, h=8):
        s.rect(x, y, w, h, "#cccccc", "#999999", 2, sw=1)
    def ctrl(x, y, w=30 * sc, h=34 * sc, dash=None):
        s.rect(x, y, w, h, ROLE["ctrl"][1], ROLE["ctrl"][0], 4, sw=1.4, dash=dash, op=0.9)
        s.text(x + w / 2, y + h / 2 + 4, "CTRL", 10.5, ROLE["ctrl"][0], "middle", True)
    def row(y, h, n, title, sub, notes, cost):
        s.rect(14, y, W - 28, h, "#fafafa", "#dddddd", rx=8)
        s.text(30, y + 24, f"{n} · {title}", 14, bold=True)
        s.text(30, y + 41, sub, 11, DIM)
        s.text(W - 30, y + 24, cost, 11.5, DIM, "end", True)
        for i, (c, t) in enumerate(notes):
            s.circle(906, y + 66 + i * 18 - 4, 4, c)
            s.text(916, y + 66 + i * 18, t, 11, INK)
    X = 40
    GOOD, MEH, BAD = K_SHARED, "#d07a00", K_CHAIN

    # 1 single strip
    y = 72
    row(y, 150, 1, "One flex strip (current draft)", "a 10 mm band over the 12 connectors, CTRL tab at the start · ≈ 285 × 30 mm",
        [(GOOD, "one part, simplest; small area (≈ 280 × 10 mm band)"),
         (GOOD, "cut marks between modules: shorten it for a thinner arm"),
         (MEH, "long and thin: poor panel use, check the fab's maximum length"),
         (BAD, "one defect scraps all 12 positions")], "cost: low–medium")
    yy = y + 62
    flex(X, yy - 6, 40 * sc, 30 * sc); ctrl(X + 5 * sc, yy - 8, 30 * sc, 34 * sc)
    flex(X + 40 * sc, yy + 2 * sc, 238 * sc, 10 * sc)
    for k in range(12): mod(X + 40 * sc + 2 * sc + k * P * sc, yy + 4 * sc, k + 1)

    # 2 zig-zag on the panel
    y = 238
    row(y, 190, 2, "Zig-zag on the panel, unfolded after assembly", "three runs of 4 joined by U-turns; the U-turns are opened (or folded flat) into one strip",
        [(GOOD, "panel ≈ 140 × 50 mm (with the CTRL tab) instead of 285 mm long"),
         (GOOD, "same circuit as 1; only the outline changes"),
         (MEH, "U-turn zones: no vias, no planes, hatched copper, curved traces"),
         (MEH, "the opened strip has two 180° turns to stretch out (or keep them as slack)")], "cost: low")
    yy = y + 58
    for r in range(3):
        ry = yy + r * 16 * sc
        flex(X + 54 * sc, ry, 80 * sc, 10 * sc)
        order = range(4) if r % 2 == 0 else range(3, -1, -1)
        for i, k in enumerate(order): mod(X + 54 * sc + 2 * sc + k * P * sc, ry + 1 * sc, r * 4 + i + 1)
        if r < 2:
            ux = X + 134 * sc if r % 2 == 0 else X + 44 * sc
            flex(ux, ry, 10 * sc, 26 * sc)
    flex(X + 40 * sc, yy, 14 * sc, 10 * sc)
    flex(X, yy - 6, 40 * sc, 30 * sc); ctrl(X + 5 * sc, yy - 8, 30 * sc, 34 * sc)
    s.text(X + 150 * sc, yy + 20, "U-turn", 10, FLEX_ST); s.text(X + 150 * sc, yy + 34, "fold zone", 10, FLEX_ST)

    # 3 CTRL folded over the strip
    y = 444
    row(y, 150, 3, "CTRL folded over the strip (uses the 3D freedom)", "a short flex neck folded 180°: the CTRL sits on top of modules 1–2 instead of sticking out",
        [(GOOD, "no tab beyond the ring: compact, nothing to catch"),
         (GOOD, "combines with 1, 2 or 4"),
         (MEH, "the neck must bend 180° with ≥ 1 mm radius: single copper layer there"),
         (MEH, "stack height over modules 1–2 grows by the CTRL (battery!)")], "cost: = base option")
    yy = y + 62
    flex(X + 40 * sc, yy + 2 * sc, 238 * sc, 10 * sc)
    for k in range(12): mod(X + 40 * sc + 2 * sc + k * P * sc, yy + 4 * sc, k + 1)
    flex(X + 10 * sc, yy + 2 * sc, 30 * sc, 10 * sc, dash="5 3")
    ctrl(X + 40 * sc, yy - 6, 30 * sc, 24 * sc + 12, dash="6 3")
    s.text(X + 2, yy + 46, "neck, folded", 10, FLEX_ST)

    # 4 identical segments + FFC
    y = 610
    row(y, 160, 4, "Identical segments of 4 (or 6), joined by FFC or board-to-board", "one short flex ordered 3 (or 2) times; small end board with the decoders and the oscillator",
        [(GOOD, "≈ 80 mm segments: tiny panels, a broken segment is swapped"),
         (GOOD, "drop or add a segment: 8, 12 or 16 modules"),
         (MEH, "shifted chip-select lanes keep the segments identical (see below)"),
         (BAD, "2 connectors per joint; a 24-way FFC between segments")], "cost: low")
    yy = y + 62
    rigid(X, yy, 20 * sc, 14 * sc); s.text(X + 10 * sc, yy + 25, "end", 9.5, "#8a6d00", "middle")
    for g in range(3):
        gx = X + 26 * sc + g * 84 * sc
        ffc(gx - 4 * sc, yy + 5 * sc, 6 * sc, 4 * sc)
        flex(gx + 2 * sc, yy + 2 * sc, 80 * sc, 10 * sc)
        for k in range(4): mod(gx + 4 * sc + k * P * sc, yy + 3 * sc, g * 4 + k + 1)

    # 5 rigid link boards
    y = 786
    row(y, 150, 5, "Rigid link board per module, FFC between them", "a ≈ 14 × 10 mm FR4 board: DF40 header + FFC in + FFC out; the cable sets the spacing",
        [(GOOD, "cheapest parts (rigid 2-layer + stock FFC), standard assembly"),
         (GOOD, "any arm size: change the cable length; any module count"),
         (MEH, "same lane shift as 4, one lane per board"),
         (BAD, "3 connectors per module: thicker, more contacts to fail")], "cost: lowest")
    yy = y + 62
    rigid(X, yy, 30 * sc, 14 * sc); s.text(X + 15 * sc, yy + 25, "end", 9.5, "#8a6d00", "middle")
    for k in range(12):
        kx = X + 34 * sc + k * P * sc * 0.97
        mod(kx, yy + 2 * sc, k + 1)
        rigid(kx + 1 * sc, yy + 3.5 * sc, 14 * sc, 8 * sc)
        if k < 11: ffc(kx + 15 * sc, yy + 6 * sc, 5 * sc, 2.5 * sc)

    # 6 rigid-flex
    y = 952
    row(y, 150, 6, "Rigid-flex", "a rigid island under each connector (replaces the stiffeners), flex hinges between them",
        [(GOOD, "most robust joint support, best for repeated wear"),
         (GOOD, "the CTRL can be a rigid island of the same part"),
         (BAD, "several times the price of a plain flex, longer lead time"),
         (MEH, "worth it once the layout is frozen, not for the first spin")], "cost: high")
    yy = y + 62
    flex(X + 40 * sc, yy + 4 * sc, 238 * sc, 6 * sc)
    for k in range(12):
        kx = X + 40 * sc + 2 * sc + k * P * sc
        rigid(kx - 2, yy + 2 * sc, 16 * sc + 4, 10 * sc); mod(kx, yy + 13 * sc, k + 1)
    rigid(X, yy - 6, 36 * sc, 28 * sc); s.text(X + 18 * sc, yy + 40, "CTRL island", 9.5, "#8a6d00", "middle")

    # 7 bus chain
    y = 1118
    row(y, 150, 7, "Bus chain (existing design)", "bus board + COM on every module, 18-way cable between nodes",
        [(GOOD, "already specified and partly drawn; no new board"),
         (MEH, "2 extra boards per module (bus board + COM): tallest stack"),
         (BAD, "12 COMs (MCU each): the most expensive per module"),
         (MEH, "only option that also runs long chains (> 12, up to 31)")], "cost: highest")
    yy = y + 62
    ctrl(X, yy - 4, 30 * sc, 30 * sc)
    for k in range(12):
        kx = X + 34 * sc + k * P * sc * 0.97
        mod(kx, yy + 2 * sc, k + 1)
        s.rect(kx + 1 * sc, yy + 0.5 * sc, 14 * sc, 6 * sc, ROLE["com"][1], ROLE["com"][0], 2, sw=1)
        if k < 11: ffc(kx + 15 * sc, yy + 2 * sc, 5 * sc, 2 * sc)

    # lane shift inset
    y = 1284
    s.rect(14, y, W - 28, 200, "#f6f2fb", "#d8c9ee", rx=8)
    s.text(30, y + 24, "Shifted chip-select lanes (options 4 and 5): every segment or link board is identical", 14, bold=True)
    s.text(30, y + 42, "Each board takes lane 1 for its own module(s) and passes the remaining lanes on, shifted down. Shared lines run straight through. "
                       "Cutting or unplugging at the far end just drops the last modules.", 11, DIM)
    for b in range(3):
        bx, by = 80 + b * 300, y + 62
        rigid(bx, by, 150, 112); s.text(bx + 75, by + 14, f"board {b + 1}", 10.5, "#8a6d00", "middle", True)
        for i in range(5):
            ly = by + 30 + i * 16
            lane = b + i + 1
            s.text(bx - 6, ly + 4, f"CS{lane}", 9.5, C_ADDR, "end")
            if i == 0:
                s.line(bx, ly, bx + 60, ly, ROLE["sense"][0], 2.2); s.line(bx + 60, ly, bx + 60, by + 112, ROLE["sense"][0], 2.2)
                s.arrow(bx + 60, by + 112, 0, 1, ROLE["sense"][0], 5)
            else:
                s.add(f'<path d="M{bx},{ly} C{bx + 75},{ly} {bx + 75},{ly - 16} {bx + 150},{ly - 16}" fill="none" stroke="{C_ADDR}" stroke-width="1.8"/>')
        s.text(bx + 66, by + 106, "own module", 9.5, ROLE["sense"][0])
    s.text(1000, y + 80, "Joint: 12 CS + SPI (3) + START", 11, INK)
    s.text(1000, y + 96, "+ CLK + DRDY + AREF_RLD + 3V3", 11, INK)
    s.text(1000, y + 112, "+ 2 GND ≈ 21 lines: 24-way FFC", 11, INK)
    s.text(1000, y + 136, "DRDY: solder jumper on the first", 11, INK)
    s.text(1000, y + 152, "module's board only", 11, INK)
    s.save("flex_12x1.svg")


# ---------------------------------------------------------------------------------------------- controller options
def ctrl_options():
    W, H = 1300, 1134
    s = Svg(W, H)
    s.text(24, 34, "Controller (CTRL): options", 19, bold=True)
    s.text(24, 54, "What drives a standalone node, heads a bus chain and sits on the flex tab: MCU + radio, USB, LiPo charger, fuel gauge, DF40 to the stack.", 12, DIM)
    GOOD, MEH, BAD = K_SHARED, "#d07a00", K_CHAIN

    # ---- data rate vs link
    y = 72
    s.rect(14, y, W - 28, 330, "#fafafa", "#dddddd", rx=8)
    s.text(30, y + 24, "1 · What the link has to carry: 12 modules × 2 channels × 24 bit", 14, bold=True)
    s.text(30, y + 41, "72 bytes per sample, before packet overhead. Link figures are typical application throughput, not radio data rates; they depend on the other end (phone, PC dongle).", 11, DIM)
    x0, x1, yy = 250, 1250, y + 70
    mx = 8.0                                   # Mbit/s at x1
    X = lambda v: x0 + (x1 - x0) * min(v, mx) / mx
    for t in (0, 1, 2, 4, 6, 8):
        s.line(X(t), yy - 8, X(t), y + 286, GRID, 1)
        s.text(X(t), y + 298, f"{t} Mbit/s", 10, DIM, "middle")
    need = [("500 SPS", 0.29), ("1 kSPS", 0.58), ("2 kSPS (EMG max useful)", 1.15)]
    for i, (lab, v) in enumerate(need):
        by = yy + i * 24
        s.text(x0 - 10, by + 13, "need · " + lab, 11, INK, "end", True)
        s.rect(x0, by, X(v) - x0, 16, C_ADDR, rx=2, op=0.8)
        s.text(X(v) + 6, by + 13, f"{v:.2f}", 10.5, C_ADDR, bold=True)
    links = [("BLE, nRF52840 → phone", 0.3, 0.8, MEH), ("BLE, nRF52840 → PC dongle, 2M PHY", 0.8, 1.3, MEH),
             ("BLE, ESP32-S3", 0.3, 0.7, BAD), ("Wi-Fi, ESP32-S3 (TCP)", 3.0, 8.0, GOOD), ("USB full speed (wired)", 5.0, 8.0, GOOD)]
    for i, (lab, a, b, c) in enumerate(links):
        by = yy + 84 + i * 24
        s.text(x0 - 10, by + 13, lab, 11, INK, "end")
        s.rect(X(a), by, X(b) - X(a), 16, c, rx=2, op=0.55)
        if b >= mx: s.text(X(a) + 8, by + 13, f"≈ {a:g}–{b:g}+ Mbit/s", 10.5, "#ffffff", bold=True)
        else: s.text(X(b) + 6, by + 13, f"≈ {a:g}–{b:g}", 10.5, c, bold=True)
    s.line(X(1.15), yy - 6, X(1.15), yy + 84 + 5 * 24, C_ADDR, 1.4, "5 3")
    s.text(30, y + 318, "Reading: BLE carries 12 modules up to ≈ 1 kSPS with a good central; 2 kSPS needs Wi-Fi, USB, or on-board compression / storage.", 11.5, INK, bold=True)

    # ---- options
    cards = [
        ("A · nRF52840 module", "Ebyte E73-2G4M08S1C (in stock, C356849, ≈ $7.3)", (18, 13), "#2f74c0",
         [(GOOD, "certified module, PCB antenna: no RF design"), (GOOD, "lowest power: BLE streaming at a few mA"),
          (MEH, "BLE only: ≈ 1 kSPS × 12 ceiling (see 1)"), (MEH, "18 × 13 mm module: board ≈ 20 × 24 mm"),
          (GOOD, "draft A5 exists (patched, generator in sync)")]),
        ("B · ESP32-S3 chip-down", "ESP32-S3FH4R2 (C3013940, ≈ $3) + 40 MHz crystal + chip antenna; board ≈ 16 × 20 mm (estimate)", (16, 20), "#c0392b",
         [(GOOD, "Wi-Fi: 12 modules at 2 kSPS with margin"), (GOOD, "cheapest silicon; draft A6 exists"),
          (BAD, "RF layout, π-match tuning, certification for a product"), (BAD, "Wi-Fi streaming ≈ 100 mA+: small LiPo lasts hours"),
          (MEH, "needs 4 layers for a clean RF ground")]),
        ("C · ESP32-S3 module", "ESP32-S3-MINI-1 (15.4 × 20.5 mm, antenna on module); stock and price to check", (15.4, 20.5), "#c0392b",
         [(GOOD, "Wi-Fi without RF design, certified"), (MEH, "larger than the chip-down board"),
          (BAD, "same Wi-Fi power as B"), (GOOD, "2-layer carrier is enough"), (MEH, "antenna end must overhang or stay clear of copper")]),
        ("D · XIAO plug-in", "Seeed XIAO nRF52840 or XIAO ESP32-S3 soldered on a thin DF40 adapter (XIAO_COM idea)", (21, 17.8), "#555555",
         [(GOOD, "fastest to a working bracelet: buy, solder, code"), (GOOD, "USB-C and LiPo charger already on the XIAO"),
          (MEH, "two boards stacked: thicker; XIAO_COM needs its DF40 rev (B3)"), (BAD, "not assembled by JLC: hand-soldered, per unit"),
          (MEH, "swap nRF ↔ ESP by swapping the XIAO: an easy comparison")]),
        ("E · Controller on the flex tab", "MCU (A or B) placed on the stiffened tab of FLEX_ADS12: no CTRL board, no DF40 for it", (40, 30), "#7a4fb0",
         [(GOOD, "thinnest and cheapest bracelet: one assembled part"), (GOOD, "the tab already carries the decoder and oscillator"),
          (BAD, "flex-only: standalone and chain heads still need a CTRL board"), (MEH, "RF part and USB-C on a flex: stiffener and keep-out"),
          (MEH, "a dead MCU scraps the whole strip")]),
        ("F · Keep two CTRL boards (A + B)", "the original plan: build both, compare autonomy, throughput, SPI timing on hardware", (18, 13), "#16927f",
         [(GOOD, "answers the BLE vs Wi-Fi question with data"), (GOOD, "same DF40 pinout: interchangeable on any setup"),
          (MEH, "two layouts, two firmwares (C3) to maintain"), (MEH, "pick one later; the other stays a variant"),
          (GOOD, "A and B drafts already generated")]),
    ]
    cw, chh = 412, 312
    for i, (t, sub, (bw, bh), c, notes) in enumerate(cards):
        cx, cy = 14 + (i % 3) * (cw + 15), 418 + (i // 3) * (chh + 14)
        s.rect(cx, cy, cw, chh, "#fafafa", "#dddddd", rx=8)
        s.rect(cx, cy, cw, 5, c, rx=2)
        s.text(cx + 14, cy + 26, t, 14, bold=True)
        lines, cur = [], ""
        for wd in sub.split():
            if len(cur) + len(wd) + 1 > 66: lines.append(cur); cur = wd
            else: cur = (cur + " " + wd).strip()
        lines.append(cur)
        for k, ln in enumerate(lines[:2]): s.text(cx + 14, cy + 44 + 14 * k, ln, 10.5, DIM)
        # size to scale (4 px / mm): the controller footprint next to a 16 x 11 mm sensing module
        sc = 4.0; fx, fy = cx + 20, cy + 82
        s.rect(fx, fy, bw * sc, bh * sc, "#ffffff", c, 4, sw=2)
        s.text(fx + bw * sc / 2, fy + bh * sc / 2 + 4, f"{bw:g} × {bh:g}", 10.5, c, "middle", True)
        mxx = fx + bw * sc + 18
        s.rect(mxx, fy, 16 * sc, 11 * sc, ROLE["sense"][1], ROLE["sense"][0], 3, sw=1.2)
        s.text(mxx + 8 * sc, fy + 11 * sc + 14, "module 16 × 11", 9.5, DIM, "middle")
        ny = cy + 82 + max(bh * sc, 60) + 26
        for k, (nc, nt) in enumerate(notes):
            s.circle(cx + 20, ny + k * 18 - 4, 4, nc); s.text(cx + 30, ny + k * 18, nt, 11, INK)
    s.save("ctrl_options.svg")


# ---------------------------------------------------------------------------------------------- CTRL 20 x 20 floorplans
def ctrl_floorplan():
    W, H = 1300, 1060
    s = Svg(W, H)
    s.text(24, 34, "CTRL in 20 × 20 mm: floorplan budget (to scale, 12 px per mm)", 19, bold=True)
    s.text(24, 54, "Top view of each face. The sensing module (16 × 11 mm) plugs under the bottom face: parts above it must stay ≤ 1.2 mm (2.0 mm DF40 gap); "
                   "tall parts go outside its outline.", 12, DIM)
    sc = 12.0
    TALL, LOW, KEEP = "#c0392b", "#3f8f4f", "#bbbbbb"
    def face(x0, y0, title, items, module=False, antenna=None, note=None, mod_at=(2, 9)):
        s.text(x0, y0 - 10, title, 13, bold=True)
        s.rect(x0, y0, 20 * sc, 20 * sc, "#ffffff", INK, 3, sw=1.6)
        if module:
            mx, my = mod_at
            s.rect(x0 + mx * sc, y0 + my * sc, 16 * sc, 11 * sc, ROLE["sense"][1], ROLE["sense"][0], 3, op=0.5, sw=1.2, dash="5 3")
            s.text(x0 + (mx + 8) * sc, y0 + (my + 10.3) * sc, "sensing module underneath: ≤ 1.2 mm", 9.5, ROLE["sense"][0], "middle")
        if antenna:
            ax, ay, aw, ah = antenna
            s.add(f'<rect x="{x0 + ax * sc}" y="{y0 + ay * sc}" width="{aw * sc}" height="{ah * sc}" fill="url(#hatch)" stroke="{KEEP}" stroke-width="1"/>')
            s.text(x0 + (ax + aw / 2) * sc, y0 + (ay + ah / 2) * sc + 4, "antenna keep-out", 9.5, DIM, "middle")
        for (lab, x, y, w, h, tall) in items:
            c = TALL if tall else LOW
            s.rect(x0 + x * sc, y0 + y * sc, w * sc, h * sc, "#ffffff", c, 2, sw=1.4)
            s.text(x0 + (x + w / 2) * sc, y0 + (y + h / 2) * sc + 3.5, lab, 9 if w * h < 12 else 10, c, "middle", True)
        if note: s.text(x0, y0 + 20 * sc + 18, note, 10.5, DIM)
    s.add('<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="#cccccc" stroke-width="2"/></pattern></defs>')

    # ---- nRF52840 (E73 module 18 x 13, courtyard 15 x 19.2)
    y = 100
    s.rect(14, y - 32, W - 28, 470, "#fafafa", "#dddddd", rx=8)
    s.text(30, y - 10, "A · CTRL_NRF52840", 15, "#2f74c0", True)
    face(40, y + 30, "top face", [
        ("E73 module (18 × 13), antenna end on the left", 0.4, 0.2, 19.2, 15.0, True),
        ("LDO", 0.4, 15.8, 3.5, 3.5, False), ("charger", 4.2, 15.8, 3.5, 3.5, False), ("gauge", 8.0, 16.5, 2.1, 2.1, False),
        ("LED", 10.4, 16.3, 2.8, 2.5, False), ("DS (head)", 14.0, 16.4, 5.6, 2.6, False)],
        antenna=(0.4, 0.2, 4.5, 15.0), note="top: the module fills it; DS only at a chain head")
    face(330, y + 30, "bottom face", [
        ("USB-C", 10.0, 0.3, 9.9, 8.4, True), ("JST SH", 4.9, 0.3, 4.8, 5.5, True), ("btn", 5.2, 6.0, 3.8, 3.0, True),
        ("ESD", 0.3, 15.6, 3.6, 3.4, True),
        ("DP → module", 9.2, 10.5, 5.6, 2.0, False), ("DAC", 16.0, 13.0, 3.5, 5.8, False), ("R sense", 4.6, 13.0, 3.7, 2.0, False),
        ("0402/0201 ×26", 4.6, 15.4, 10.8, 3.6, False)],
        module=True, mod_at=(4, 9), antenna=(0.0, 0.2, 4.5, 15.0), note="bottom: keep-out on the left, tall parts top-right, module flush right")
    nx = 640
    for i, (c, t) in enumerate((
        (GOOD := K_SHARED, "fits only with both faces full; no room for a second button or test points"),
        ("#d07a00", "antenna end on the left edge: a 4.5 mm strip without copper on both faces, and the module stays clear of it"),
        ("#d07a00", "chain head: the bus board covers the module (≈ 2 mm tall): needs the 3.5 mm DF40 receptacle"),
        (K_CHAIN, "≈ 594 mm² of courtyards for 800 mm² of board: < 75 % fill is hard to route"),
        (K_SHARED, "trims that help most: DAC off the board (21 mm²), battery on solder pads instead of JST SH (27 mm²),"),
        (K_SHARED, "  one side-push button instead of two (18 mm²), Tag-Connect pads instead of 3 test points"))):
        s.circle(nx + 5, y + 50 + i * 22 - 4, 4, c); s.text(nx + 15, y + 50 + i * 22, t, 11, INK)
    s.text(nx, y + 200, "Smaller nRF52840 module (needs a supplier outside JLC):", 11.5, INK, bold=True)
    s.text(nx, y + 218, "Raytac MDBT50Q-1MV2 10.5 × 15.5 mm, Holyiot 18010 ≈ 10 × 14 mm → frees ≈ 60 mm² on the top face.", 11, INK)

    # ---- ESP32-S3 chip-down
    y = 590
    s.rect(14, y - 32, W - 28, 470, "#fafafa", "#dddddd", rx=8)
    s.text(30, y - 10, "B · CTRL_ESP32S3", 15, "#c0392b", True)
    face(40, y + 30, "top face", [
        ("π + ant", 0.4, 0.4, 4.2, 3.0, False), ("LDO", 7.4, 0.4, 3.6, 3.7, True), ("charger", 11.4, 0.4, 3.6, 3.5, True), ("ESD", 15.4, 0.4, 3.6, 3.4, True),
        ("ESP32-S3 QFN-56", 6.0, 6.0, 7.5, 7.9, False), ("40 MHz", 0.8, 7.2, 4.4, 3.7, False), ("LED", 15.0, 6.5, 2.8, 2.5, False),
        ("gauge", 15.3, 10.0, 2.1, 2.1, False), ("decoupling ×14", 0.8, 15.0, 12.0, 3.0, False), ("DS (head)", 14.0, 15.4, 5.6, 2.6, False)],
        antenna=(0.0, 0.0, 6.5, 6.0), note="top: QFN, crystal, RF, the SOT-23 parts")
    face(330, y + 30, "bottom face", [
        ("USB-C", 10.0, 0.3, 9.9, 8.4, True), ("bat pads", 6.9, 0.6, 2.8, 2.6, False), ("btn", 6.4, 4.3, 3.4, 3.0, True),
        ("DP → module", 9.2, 10.5, 5.6, 2.0, False), ("DAC", 16.0, 13.0, 3.5, 5.8, False), ("0402/0201 ×20", 4.6, 13.4, 10.8, 5.0, False)],
        module=True, mod_at=(4, 9), antenna=(0.0, 0.0, 6.5, 6.0), note="bottom: keep-out top-left, USB-C top-right, battery on pads")
    for i, (c, t) in enumerate((
        (K_SHARED, "QFN chip-down is the smaller option: ≈ 418 mm² of courtyards"),
        ("#d07a00", "needs 4 layers: RF ground under the QFN and the antenna feed"),
        (K_CHAIN, "chip antenna keep-out (TDK datasheet) takes a corner of both faces"),
        ("#d07a00", "3 buttons (boot, reset, user) do not fit: one user button, boot + reset as pads (USB boot works without them)"),
        (K_SHARED, "trims applied here: battery on pads, one button; the DAC can still come off (21 mm²)"),
        ("#d07a00", "chain head: the SOT-23 parts (≈ 1.45 mm) must stay outside the bus board, or use the 3.5 mm DS")), ):
        s.circle(nx + 5, y + 50 + i * 22 - 4, 4, c); s.text(nx + 15, y + 50 + i * 22, t, 11, INK)
    s.text(40, H - 18, "Red outline: taller than 1.2 mm (must sit outside the module outline on the bottom face, or on the top face). Green: ≤ 1.2 mm. Positions are a sketch, not a placed layout.", 11, DIM)
    s.save("ctrl_floorplan.svg")


# ---------------------------------------------------------------------------------------------- XIAO shield options
def xiao_options():
    """CTRL_XIAO: a XIAO module (11 GPIO) on the DF40 stack; which lines it can drive, and the resulting board"""
    W, H = 1320, 720
    s = Svg(W, H)
    s.text(24, 34, "CTRL_XIAO: a XIAO shield on the DF40 stack. The XIAO has 11 GPIO (D0..D10); a full v3 controller drives ~25 lines.", 18, bold=True)
    s.text(24, 56, "The XIAO brings its own USB-C, charger, LDO, LED and button: the shield is only the stack joint, bus passives and pin routing.", 12, DIM)
    sc = 9.0
    GOOD, MEH, BAD = K_SHARED, "#d07a00", K_CHAIN
    def board(x0, y0, w, h, title, xiao_at, zone_at, ds):
        s.text(x0, y0 - 10, title, 13, bold=True)
        s.rect(x0, y0, w * sc, h * sc, "#ffffff", INK, 4, sw=1.6)
        zx, zy = zone_at
        s.rect(x0 + zx * sc, y0 + zy * sc, 16 * sc, 11 * sc, ROLE["sense"][1], ROLE["sense"][0], 3, op=0.5, sw=1.2, dash="5 3")
        s.text(x0 + (zx + 8) * sc, y0 + (zy + 10) * sc, "module below" + (" / bus board above" if ds else ""), 9.5, ROLE["sense"][0], "middle")
        xx, xy = xiao_at
        s.rect(x0 + xx * sc, y0 + xy * sc, 17.8 * sc, 21 * sc, "#eef3fb", "#2f74c0", 3, op=0.85, sw=1.4)
        s.text(x0 + (xx + 8.9) * sc, y0 + (xy + 10.5) * sc, "XIAO 21 x 17.8", 11, "#2f74c0", "middle", True)
        s.rect(x0 + (xx + 5.4) * sc, y0 + (xy - 1.2) * sc, 7 * sc, 3 * sc, "#cccccc", INK, 2, sw=1)
        s.text(x0 + w * sc / 2, y0 + h * sc + 18, f"{w:g} x {h:g} mm", 12, INK, "middle", True)
    cols = [
        ("A · mono shield (recommended)", GOOD, (20.0, 23.0), (1.1, 1.0), (2.0, 11.5), False, [
            "XIAO on top, right over the stack: board = XIAO outline",
            "H20 only (DP underneath, no DS): mono node on any HMI stack",
            "D8/D9/D10 SPI, D1 CSB, D0 DRDY, D3 START, D2 CLK",
            "D4/D5 SDA_L/SCL_L (node-local I2C), D6/D7 AUX6/AUX7",
            "AUX0..AUX3 not driven: no FLEX_ADS12 decoder",
            "parts: DF40 DP, 3 resistors, VIN jumper (3V3 | 5V)"]),
        ("B · mono + I2C expander", MEH, (20.0, 23.0), (1.1, 1.0), (2.0, 11.5), False, [
            "same board as A, plus a TCA6416A on SDA_L/SCL_L",
            "expander: AUX0..AUX3 (flex decoder), AUX6/AUX7",
            "frees D6/D7 for UART or a 2nd I2C",
            "decoder through I2C: ~50 us per module switch,",
            "  12 modules -> < ~1 kSPS on FLEX_ADS12",
            "parts: A + expander (needs an LCSC import)"]),
        ("C · chain head", BAD, (20.0, 34.0), (1.1, 1.0), (2.0, 22.5), True, [
            "bus board must plug on top: XIAO beside the stack",
            "board ~20 x 34 mm",
            "A0..A4, STOP_OUT/IN, AUX0..3, AUX6/7 through a 16-bit",
            "  expander: node addressing at I2C speed",
            "  (~50 us per node switch): slow chains only",
            "CTRL_NRF54L15 / CTRL_ESP32S3 already do this properly"]),
    ]
    for i, (title, c, size, xiao_at, zone_at, ds, notes) in enumerate(cols):
        x0 = 40 + i * 430
        board(x0, 100, size[0], size[1], title, xiao_at, zone_at, ds)
        for k, n in enumerate(notes):
            s.circle(x0 + 5, 100 + size[1] * sc + 52 + k * 20 - 4, 4, c if k < 3 else DIM)
            s.text(x0 + 15, 100 + size[1] * sc + 52 + k * 20, n, 11, INK)
    s.text(40, H - 20, "Blue: XIAO (USB-C at the top). Dashed: the 16 x 11 mm sensing module underneath (and the bus board above, for a chain head).", 11, DIM)
    s.save("xiao_options.svg")


# ---------------------------------------------------------------------------------------------- nRF USB options
def nrf_usb_options():
    """CTRL_NRF54L15 has no USB on its MCU: what a bridge on the USB-C data lines can add"""
    W, H = 1320, 640
    MEH, BAD = "#d07a00", K_CHAIN
    s = Svg(W, H)
    s.text(24, 34, "CTRL_NRF54L15: flashing and console over its USB-C (the nRF54L15 has no USB)", 18, bold=True)
    s.text(24, 56, "Today: USB-C charges only, firmware and logs go through the SWD pads with an external probe (J-Link, nRF DK, Pico debugprobe).", 12, DIM)
    def box(x, y, w, h, t, c, sub=None):
        s.rect(x, y, w, h, "#ffffff", c, 6, sw=1.6); s.text(x + w / 2, y + 22, t, 12.5, c, "middle", True)
        if sub: s.text(x + w / 2, y + 40, sub, 10.5, DIM, "middle")
    def arrow(x1, y1, x2, y2, t=None, c=INK):
        s.line(x1, y1, x2, y2, c, 2); s.arrow(x2, y2, x2 - x1, y2 - y1, c)
        if t: s.text((x1 + x2) / 2, (y1 + y2) / 2 - 6, t, 10.5, c, "middle")
    cols = [
        ("A · USB-UART bridge CH343P (recommended)", K_SHARED, [
            "3 x 3 mm QFN-16, no crystal, ~0.5 $, LCSC C2846043 (symbol in lyeons lib)",
            "console over USB (CDC serial), any baud up to 1 Mbit/s",
            "flashing over USB: MCUboot serial recovery / mcumgr (SMP)",
            "DTR/RTS -> NRESET + BTN (2 transistors, as ESP boards):",
            "  the host enters the bootloader by itself, no button press",
            "MCUboot goes in once over SWD; SWD pads stay for debug",
            "powered from VBUS only: zero drain on battery",
            "~25 mm2 (QFN + 4 caps + 2 R + dual transistor)"]),
        ("B · same with FT231XQ", MEH, [
            "4 x 4 mm QFN-20, ~2 $, in the LCSC library",
            "same function as A, FTDI drivers everywhere",
            "larger and dearer; no gain for this board"]),
        ("C · on-board debug probe", BAD, [
            "a small MCU running CMSIS-DAP (RP2040, SAMD11, CH32V)",
            "full SWD flashing of a blank chip + CDC console",
            "RP2040 + flash + crystal ~60 mm2: does not fit 20 x 20",
            "its own firmware to flash first"]),
    ]
    for i, (title, c, notes) in enumerate(cols):
        x0 = 30 + i * 430
        s.text(x0, 100, title, 13.5, c, bold=True)
        box(x0, 120, 90, 60, "USB-C", INK, "D+/D-")
        box(x0 + 140, 120, 110, 60, "bridge" if i < 2 else "probe MCU", c, "CH343P" if i == 0 else ("FT231XQ" if i == 1 else "CMSIS-DAP"))
        box(x0 + 290, 120, 100, 60, "nRF54L15", "#2f74c0", "AN54LV-15")
        arrow(x0 + 90, 150, x0 + 140, 150)
        arrow(x0 + 250, 140, x0 + 290, 140, "TX/RX" if i < 2 else "SWD", c)
        arrow(x0 + 250, 165, x0 + 290, 165, "RST/BTN" if i < 2 else "UART", c)
        for k, n in enumerate(notes):
            s.circle(x0 + 5, 214 + k * 20 - 4, 4, c if k < 3 else DIM); s.text(x0 + 15, 214 + k * 20, n, 11, INK)
    s.text(30, H - 50, "nRF side for A/B: UART on P1.10 (TX) / P1.11 (RX), the free pins next to the radio, through 1 k series resistors (slow edges, and no", 11, DIM)
    s.text(30, H - 32, "back-feeding the unpowered bridge on battery). DTR/RTS drive NRESET and BTN (P0.02) through a dual NPN, as on ESP32 dev boards.", 11, DIM)
    s.save("nrf_usb_options.svg")


if __name__ == "__main__":
    line_matrix()
    line_paths()
    setups()
    setups_lines()
    face_map()
    cable_map()
    aux_contention()
    keying()
    power_paths()
    bus_sense()
    i2c_segments()
    mixed_chain()
    flex_12x1()
    ctrl_options()
    ctrl_floorplan()
