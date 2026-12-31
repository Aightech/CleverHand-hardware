"""ESP32-S3FH4R2 pin compatibility matrix for CTRL_ESP32S3: rows = signals (destinations), columns = ESP32-S3 GPIOs.

G = compatible, Y = possible but better avoided, R = not possible; * = current assignment (read from the PCB).
Writes pcb/controller/node/CTRL_ESP32S3/ESP32S3_pin_matrix.csv (codes) and .xlsx (colours, via -> nearest destination
straight distance in mm where the pin has a fan-out via, a comment with the reason on every Y/R cell).

Rules (Espressif ESP32-S3 datasheet and hardware design guidelines, this board's nets):
  - GPIO26..32: in-package flash / quad PSRAM (SPICS1 = PSRAM CS): R for everything.
  - GPIO19/20: native USB D-/D+: R for anything else; D-/D+ only there.
  - GPIO0 strap (low at reset = download mode): the boot button BTN; Y for other signals, R for nets pulled low (START, STOP_IN).
  - GPIO45 strap (VDD_SPI voltage, must be low at reset for the 3.3 V in-package flash): R for nets pulled high, Y otherwise.
  - GPIO46 strap (must not be high while GPIO0 is low for download): Y for everything.
  - GPIO3 strap (JTAG source, read only if its eFuse is burnt): no restriction.
  - GPIO43/44 = UART0 (ROM boot log, UART download): U0TXD/U0RXD there; Y for other signals; U0TXD/U0RXD elsewhere Y.
  - AUX0..AUX2 need an ADC: ADC1 = GPIO1..10 G, ADC2 = GPIO11..20 Y (unusable while Wi-Fi is on), no ADC R.
  - BTN, CHG_INT_N, GG_ALRT_N: deep-sleep wake needs an RTC GPIO (GPIO0..21): Y elsewhere. BTN off GPIO0 loses the boot button.
  - everything else (SPI <= 40 MHz, I2C, LEDC clock, RMT LED, interrupts) through the GPIO matrix on any free GPIO: G.
"""
import csv, math, os, sys
import pcbnew
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D = os.path.join(ROOT, "pcb", "controller", "node", "CTRL_ESP32S3")
SPECIAL = {"XTAL_32K_P": 15, "XTAL_32K_N": 16, "MTCK": 39, "MTDO": 40, "MTDI": 41, "MTMS": 42, "U0TXD": 43, "U0RXD": 44,
           "SPICS1": 26, "SPIHD": 27, "SPIWP": 28, "SPICS0": 29, "SPICLK": 30, "SPIQ": 31, "SPID": 32, "SPICLK_N": 48, "SPICLK_P": 47}
ALT = {0: "strap", 3: "strap", 45: "strap", 46: "strap", 15: "XTAL_32K_P", 16: "XTAL_32K_N", 19: "USB D-", 20: "USB D+",
       26: "PSRAM CS", 39: "MTCK", 40: "MTDO", 41: "MTDI", 42: "MTMS", 43: "U0TXD", 44: "U0RXD", 47: "SPICLK_P", 48: "SPICLK_N"}
for g in range(27, 33): ALT[g] = "flash"
for g in range(1, 11): ALT.setdefault(g, "ADC1")
for g in range(11, 21): ALT.setdefault(g, "ADC2")
GROUPS = [("Boot, USB, UART0", ["BTN", "D-", "D+", "U0TXD", "U0RXD"]),
          ("ADS SPI and control", ["CSB", "SCLK", "PICO", "POCI", "DRDY", "START", "CLK"]),
          ("Bus (B20 / H20)", ["A0", "A1", "A2", "A3", "A4", "STOP_OUT", "STOP_IN", "SDA", "SCL",
                               "AUX0_MCU", "AUX1_MCU", "AUX2_MCU", "AUX3_MCU", "AUX6", "AUX7"]),
          ("Private I2C, power, LED", ["SDA_L", "SCL_L", "CHG_INT_N", "GG_ALRT_N", "LED_DI"])]
PULL_UP = {"BTN", "SDA", "SCL", "SDA_L", "SCL_L", "CHG_INT_N", "GG_ALRT_N"}
PULL_DOWN = {"START", "STOP_IN"}
WAKE = {"BTN", "CHG_INT_N", "GG_ALRT_N"}
ADC = {"AUX0_MCU", "AUX1_MCU", "AUX2_MCU"}


def rate(sig, g):
    """('G'|'Y'|'R', reasons)"""
    why = []
    def bad(c, r): why.append((c, r))
    if 26 <= g <= 32: bad("R", "in-package flash / PSRAM pin")
    if g in (19, 20) and sig not in ("D-", "D+"): bad("R", "native USB pin")
    if sig == "D-" and g != 19: bad("R", "USB D- is fixed on GPIO19")
    if sig == "D+" and g != 20: bad("R", "USB D+ is fixed on GPIO20")
    if g == 0 and sig != "BTN":
        bad("R" if sig in PULL_DOWN else "Y", "GPIO0 strap: low at reset = download mode" + (" (net pulled low)" if sig in PULL_DOWN else "; keep it for the boot button"))
    if g == 45: bad("R" if sig in PULL_UP else "Y", "GPIO45 strap (VDD_SPI voltage): must be low at reset for the 3.3 V in-package flash" + (" (net pulled high)" if sig in PULL_UP else ""))
    if g == 46: bad("Y", "GPIO46 strap: must not be high while GPIO0 is low (download)")
    if g in (43, 44) and sig not in ("U0TXD", "U0RXD"): bad("Y", "UART0: ROM boot log / UART download port, loses the console pads")
    if sig == "U0TXD" and g != 43: bad("Y", "ROM boot log and UART download stay on GPIO43")
    if sig == "U0RXD" and g != 44: bad("Y", "ROM UART download stays on GPIO44")
    if sig == "BTN" and g != 0: bad("Y", "button works, but no boot (download) button any more (esptool can still enter it over USB)")
    if sig in ADC:
        if 11 <= g <= 20: bad("Y", "ADC2: not usable while Wi-Fi is on")
        elif not 1 <= g <= 10: bad("R", "no ADC on this pin (AUX0..2 need ADC1, GPIO1..10)")
    if sig in WAKE and g > 21: bad("Y", "not an RTC GPIO: no deep-sleep wake")
    code = "R" if any(c == "R" for c, _ in why) else "Y" if why else "G"
    return code, [r for c, r in why if c == code or code == "R"]


def board_data():
    b = pcbnew.LoadBoard(os.path.join(D, "CTRL_ESP32S3.kicad_pcb"))
    mm = pcbnew.ToMM
    P = lambda o: (mm(o.x), mm(o.y))
    U = b.FindFootprintByReference("U5")
    gpio, current, via = {}, {}, {}
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    for p in U.Pads():
        f = p.GetPinFunction().rsplit("_", 1)[0]
        g = int(f[4:]) if f.startswith("GPIO") else SPECIAL.get(f)
        if g is None: continue
        gpio[g] = p.GetNumber()
        current[p.GetNetname()] = g
        vs = [v for v in vias if v.GetNetname() == p.GetNetname() and math.dist(P(v.GetPosition()), P(p.GetPosition())) < 4]
        if vs: via[g] = P(min(vs, key=lambda v: math.dist(P(v.GetPosition()), P(p.GetPosition()))).GetPosition())
    dest = {}
    for f in b.GetFootprints():
        if f.GetReference() == "U5": continue
        for q in f.Pads(): dest.setdefault(q.GetNetname(), []).append(P(q.GetPosition()))
    return gpio, current, via, dest


def main():
    gpio, current, via, dest = board_data()
    cols = sorted(gpio)
    sigs = [s for _, ss in GROUPS for s in ss]
    fill = {"G": PatternFill("solid", fgColor="C6EFCE"), "Y": PatternFill("solid", fgColor="FFEB9C"), "R": PatternFill("solid", fgColor="FFC7CE")}
    F = lambda size=9, **k: Font(name="Arial", size=size, **k)
    thick = Side(style="medium", color="000000")

    with open(os.path.join(D, "ESP32S3_pin_matrix.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["signal \\ pin"] + [f"GPIO{g} (pad {gpio[g]}{', ' + ALT[g] if g in ALT else ''})" for g in cols])
        for s in sigs:
            w.writerow([s] + [rate(s, g)[0] + ("*" if current.get(s) == g else "") for g in cols])
        w.writerow([])
        w.writerow(["G = compatible, Y = possible but better avoided, R = not possible, * = current assignment; reasons in ESP32S3_pin_matrix.xlsx"])

    wb = Workbook(); ws = wb.active; ws.title = "Matrix"
    ws["A1"] = "CTRL_ESP32S3: ESP32-S3FH4R2 pin compatibility (rows = signals, columns = GPIOs)"; ws["A1"].font = F(bold=True, size=11)
    ws["A2"] = ("Colour: green compatible, yellow possible but better avoided, red not possible (comment = reason). Number = straight distance "
                "in mm from the pin's fan-out via to the nearest destination pad (blank: no via on that pin). Outlined bold = current assignment.")
    ws["A2"].font = F(italic=True)
    hr = 4
    ws.cell(hr, 1, "signal \\ GPIO").font = F(bold=True)
    ws.cell(hr + 1, 1, "pad").font = F(bold=True)
    ws.cell(hr + 2, 1, "function").font = F(bold=True)
    for j, g in enumerate(cols, start=2):
        for r, v in ((hr, f"GPIO{g}"), (hr + 1, int(gpio[g])), (hr + 2, ALT.get(g, ""))):
            c = ws.cell(r, j, v); c.font = F(bold=(r == hr)); c.alignment = Alignment(horizontal="center", text_rotation=90 if r == hr + 2 else 0)
        ws.column_dimensions[ws.cell(hr, j).column_letter].width = 6.2
    ws.column_dimensions["A"].width = 16
    ws.row_dimensions[hr + 2].height = 62
    r = hr + 3
    for title, ss in GROUPS:
        ws.cell(r, 1, title).font = F(bold=True, italic=True); r += 1
        for s in ss:
            ws.cell(r, 1, s).font = F(bold=True)
            for j, g in enumerate(cols, start=2):
                code, why = rate(s, g)
                d = min((math.dist(via[g], p) for p in dest.get(s, [])), default=None) if g in via else None
                c = ws.cell(r, j, round(d, 1) if d is not None else None)
                c.fill = fill[code]; c.alignment = Alignment(horizontal="center"); c.number_format = "0.0"
                cur = current.get(s) == g
                c.font = F(bold=cur)
                if cur: c.border = Border(left=thick, right=thick, top=thick, bottom=thick)
                if why: c.comment = Comment("; ".join(why), "pin matrix", width=260, height=70)
            r += 1
    ws.freeze_panes = ws.cell(hr + 3, 2)

    lg = wb.create_sheet("Rules")
    lg["A1"] = "Rules behind the colours"; lg["A1"].font = F(bold=True, size=11)
    for i, line in enumerate(__doc__.split("Rules (")[1].split("\n")[1:], start=3):
        if line.strip(): lg.cell(i, 1, line.strip(" -")).font = F()
    lg.cell(i + 2, 1, "Distances and the current assignment are read from CTRL_ESP32S3.kicad_pcb; regenerate with scripts/esp_pin_matrix.py.").font = F(italic=True)
    lg.cell(i + 3, 1, "Sources: Espressif ESP32-S3 datasheet (strapping pins, GPIO and RTC GPIO tables, ADC) and ESP32-S3 hardware design guidelines.").font = F(italic=True)
    lg.column_dimensions["A"].width = 140
    wb.save(os.path.join(D, "ESP32S3_pin_matrix.xlsx"))
    print("wrote", os.path.join(D, "ESP32S3_pin_matrix.csv"), "and .xlsx:", len(sigs), "signals x", len(cols), "GPIOs")


if __name__ == "__main__":
    main()
