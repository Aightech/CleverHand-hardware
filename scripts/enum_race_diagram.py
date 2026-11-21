"""Draw docs/img/enum_race.svg: the STOP race in enumeration and the falling-edge fix."""
import sys  # usage: python3 scripts/enum_race_diagram.py docs/img/enum_race.svg

W, H = 980, 890
X0, S = 300, 13.0          # x of t=0 µs, px per µs
def x(t): return X0 + S * t
T0, T1 = -6, 50
INK, DIM, GRID = "#222", "#666", "#ddd"
C_SCL, C_STOP, C_ISR, C_OFF, C_BAD, C_OK = "#3a6ea5", "#d07a00", "#5a9e4b", "#c0392b", "#c0392b", "#2e8b3a"
out = []
def add(s): out.append(s)
def text(px, py, s, size=12, fill=INK, anchor="start", weight="normal", italic=False):
    st = ' font-style="italic"' if italic else ""
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    add(f'<text x="{px:.1f}" y="{py:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}"{st}>{s}</text>')
def line(x1, y1, x2, y2, c=INK, w=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w}"{d}/>')
def rect(px, py, w, h, fill, stroke="none", op=1.0, rx=3):
    add(f'<rect x="{px:.1f}" y="{py:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}"/>')
def wave(y, edges, start_high, c, label, sub=None):
    """digital trace: edges = list of times where the level toggles"""
    hi, lo = y - 12, y + 12
    lvl = start_high; pts = [(x(T0), hi if lvl else lo)]
    for t in edges:
        pts.append((x(t), hi if lvl else lo)); lvl = not lvl; pts.append((x(t), hi if lvl else lo))
    pts.append((x(T1), hi if lvl else lo))
    add(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" stroke="{c}" stroke-width="2.2"/>')
    text(X0 - 250, y + 4, label, 13, INK, weight="bold")
    if sub: text(X0 - 250, y + 19, sub, 11, DIM)
def marker(t, y, ok, msg, dy=-4, anchor="start", dx=8):
    c = C_OK if ok else C_BAD
    add(f'<circle cx="{x(t):.1f}" cy="{y:.1f}" r="5" fill="{c}"/>')
    text(x(t) + (dx if anchor == "start" else -dx), y + dy, msg, 12, c, anchor, "bold")
def axis(ytop, ybot):
    for t in (0, 10, 20, 30, 40):
        line(x(t), ytop, x(t), ybot, GRID, 1, "4 3")
    for t, s in ((0, "edge n (↑)"), (20, "edge n+1 (↑)")):
        text(x(t), ytop - 6, s, 11, DIM, "middle")
    text(x(10), ytop - 6, "↓", 11, DIM, "middle")
    for t in (0, 10, 20, 30, 40):
        text(x(t), ybot + 14, f"{t} µs", 10, DIM, "middle")

add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">')
rect(0, 0, W, H, "#ffffff", rx=0)
text(24, 32, "Enumeration: the STOP race between neighbouring nodes", 19, INK, weight="bold")
text(24, 52, "Node k has just received the token (its STOP_IN is low). On edge n it must latch address n and pass the token on; node k+1 must still count edge n.", 12, DIM)
SCL_EDGES = [0, 10, 20, 30, 40]

# ---------------- panel A
py = 80
rect(14, py, W - 28, 405, "#fbeeee", "#e3b5b0", rx=8)
text(28, py + 24, "A — today: hc32l110_clvhd reads and writes on the rising edge", 15, C_BAD, weight="bold")
axis(py + 56, py + 352)
y = py + 80;  wave(y, SCL_EDGES, False, C_SCL, "SCL", "controller, shared")
y = py + 130
text(X0 - 250, y + 4, "node k  (ISR)", 13, INK, weight="bold"); text(X0 - 250, y + 19, "rising-edge IRQ", 11, DIM)
rect(x(0.6), y - 13, S * 3.4, 26, C_ISR, op=0.85)
text(x(0.6) + S * 1.7, y + 4, "ISR", 11, "#fff", "middle", "bold")
text(x(4.4), y - 2, "reads STOP_IN = low → latch n, set_address(),", 11, INK)
text(x(4.4), y + 12, "release SDA, then STOP_OUT ← low  (≈ 3–4 µs)", 11, INK)
y = py + 185; wave(y, [4], True, C_STOP, "STOP_OUT k = STOP_IN k+1", "the token for node k+1")
line(x(4), py + 145, x(4), y - 14, C_STOP, 1, "3 2")
y = py + 245
text(X0 - 250, y + 4, "node k+1, usual case", 13, INK, weight="bold"); text(X0 - 250, y + 19, "IRQ served at once", 11, DIM)
rect(x(0.6), y - 13, S * 1.6, 26, C_ISR, op=0.85)
marker(1.4, y - 22, True, "reads STOP_IN high → counts edge n  ✓", dy=4, dx=10)
y = py + 305
text(X0 - 250, y + 4, "node k+1, LED being written", 13, INK, weight="bold"); text(X0 - 250, y + 19, "main loop in RGB_SetColor()", 11, DIM)
rect(x(-4), y - 13, S * 31, 26, C_OFF, op=0.18)
add(f'<rect x="{x(-4):.1f}" y="{y-13:.1f}" width="{S*31:.1f}" height="26" rx="3" fill="none" stroke="{C_OFF}" stroke-dasharray="5 3"/>')
text(x(-4) + 6, y + 4, "__disable_irq() while 24 bits go to the WS2812 (≈ 30 µs)", 11, C_OFF, weight="bold")
rect(x(27), y - 13, S * 1.6, 26, C_ISR, op=0.85)
marker(27.8, y - 22, False, "ISR runs late, reads STOP_IN low → latches n too", dy=4, anchor="end", dx=10)
text(x(27.8) - 10, y + 32, "= duplicate address; and edge n+1 (also inside the window) is lost", 11, C_BAD, "end", "bold")
text(28, py + 392, "The outcome depends on which ISR runs first in two different MCUs. The controller cannot prevent it by slowing SCL down: the gap is between node k's write and node k+1's read.", 11.5, INK)

# ---------------- panel B
py = 500
rect(14, py, W - 28, 375, "#eef6ec", "#b5d6ad", rx=8)
text(28, py + 24, "B — fix: read on the rising edge, write STOP_OUT on the falling edge", 15, C_OK, weight="bold")
axis(py + 56, py + 280)
y = py + 80; wave(y, SCL_EDGES, False, C_SCL, "SCL", "controller, shared")
rect(x(0), py + 64, S * 10, 216, C_OK, op=0.07, rx=0)
text(x(0), py + 316, "shaded: SCL high time ≥ t_enum — every node reads STOP_IN inside it", 11, C_OK, "start", "bold")
y = py + 130
text(X0 - 250, y + 4, "node k  (ISR)", 13, INK, weight="bold"); text(X0 - 250, y + 19, "↑ IRQ reads, ↓ IRQ writes", 11, DIM)
rect(x(0.6), y - 13, S * 2.4, 26, C_ISR, op=0.85); text(x(0.6) + S * 1.2, y + 4, "↑", 12, "#fff", "middle", "bold")
text(x(0.6), y - 19, "latch n, STOP_OUT stays high", 11, INK)
rect(x(10.4), y - 13, S * 1.2, 26, C_ISR, op=0.85); text(x(10.4) + S * 0.6, y + 4, "↓", 12, "#fff", "middle", "bold")
text(x(12), y + 4, "only now STOP_OUT ← low", 11, INK)
y = py + 185; wave(y, [11], True, C_STOP, "STOP_OUT k = STOP_IN k+1", "the token for node k+1")
line(x(11), py + 145, x(11), y - 14, C_STOP, 1, "3 2")
y = py + 245
text(X0 - 250, y + 4, "node k+1", 13, INK, weight="bold"); text(X0 - 250, y + 19, "early or late, within t_enum", 11, DIM)
rect(x(0.6), y - 13, S * 1.4, 26, C_ISR, op=0.85)
rect(x(7.2), y - 13, S * 1.4, 26, C_ISR, op=0.55)
marker(7.9, y - 22, True, "reads STOP_IN high at any time while SCL is high → counts edge n  ✓", dy=4, dx=10)
text(28, py + 342, "Safe if every node's worst-case IRQ delay < t_enum (SCL high and low time). That bound is in the controller's hands: slowing SCL always makes it safe.", 11.5, INK)
text(28, py + 360, "With today's LED driver (IRQs off ≈ 30 µs per RGB_SetColor) that means t_enum > 30 µs, or no LED refresh while enumerating.", 11.5, INK)
add("</svg>")
open(sys.argv[1], "w").write("\n".join(out))
