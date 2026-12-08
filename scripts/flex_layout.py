"""Draft layout of the flex carrier FLEX_ADS12 (docs/v3_iteration.md A9): board outline, part positions, nets.

usage: python3 scripts/flex_layout.py --force
HAND-EDITED since 2026-12-07 (comb outline, IDC + LED per module, soldered inserts, hierarchical schematic): this script
no longer matches the board and refuses to run without --force, which would discard the layout.
Reads pcb/tool/carrier/FLEX_ADS12/FLEX_ADS12.kicad_sch (netlist through kicad-cli), writes FLEX_ADS12.kicad_pcb
with every footprint placed and netted (ratsnest only, no tracks), the Edge.Cuts outline, the outlines of the
sensing modules and of the CTRL on Dwgs.User, stiffener outlines on Cmts.User, and a pin-1 dot plus an orientation
arrow at every DF40 (keying rule, docs/bus/interfaces.md §3). Re-running discards manual edits of the PCB.

Geometry (mm, top view of the carrier, the modules hang underneath with their electrodes on the skin):
  - 12 sensing modules in one row (12 x 1), module 16 x 11 mm (routed EMG_DAQ_ADS1292: DF40 centred on the 16 mm side,
    2.5 mm from the edge, two 2.1 mm corner holes), turned 90 deg so the 11 mm side runs along the strip; pitch 13 mm
    (2 mm gap: the modules sit ~3.5 mm inside the flex, so a gap closes by ~1.2 mm on a forearm, radius ~40 mm);
    a 17 mm flex band over the connectors, with holes matching the modules' corner holes;
  - the CTRL plugs on the top face of a tab at the start of the band; fixed length (12 positions);
  - outline with rounded corners and filleted inner corners (tear relief where the band meets the tab), dimensioned
    on Dwgs.User.
"""
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import pcbnew

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRJ = os.path.join(REPO, "pcb", "tool", "carrier", "FLEX_ADS12")
SCH = os.path.join(PRJ, "FLEX_ADS12.kicad_sch")
PCB = os.path.join(PRJ, "FLEX_ADS12.kicad_pcb")
FPLIBS = {"00_lcsc": "/home/adev/KICAD/kicad_libs/easyeda_library/00_lcsc.pretty",
          "clvhd_stack": os.path.join(REPO, "pcb", "config_file", "clvhd_stack.pretty")}
STD_FP = "/usr/share/kicad/footprints"

# ---- geometry
PITCH, MW, MH = 13.0, 16.0, 11.0      # pitch along the strip; module 16 x 11 mm (unrotated frame)
MOD_ROT = 90                           # modules turned 90 deg: the 11 mm side along the strip
CONN = (8.0, 2.52)                     # DF40 centre from the module's top-left corner, unrotated frame (EMG_DAQ_ADS1292 PCB)
HOLES = ((2.0, 2.0), (14.0, 2.0)); HOLE_D = 2.1   # module corner holes (M2), repeated in the flex
BAND = (-8.5, 8.5)                     # y range of the flex band (covers the turned modules' corner holes)
TAB_X, TAB_Y = (-42.0, -2.0), (-15.0, 15.0)
R_OUT, R_IN = 1.0, 1.5                 # outer corner radius, inner fillet (tear relief) radius
CTRL_AT = (-22.0, 0.0)


def mm(v):
    return pcbnew.FromMM(v)


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def to_board(k, u, v):
    """point (u, v) of module k, unrotated module frame (top-left origin), to board coordinates.
    KiCad rotation by +90 deg (counter-clockwise on screen, y down): local (x, y) -> (y, -x) around the DF40 centre."""
    cx, cy = CONN[1] + (k - 1) * PITCH, 0.0     # DF40 centre, 2.52 mm from the module edge facing the CTRL
    du, dv = u - CONN[0], v - CONN[1]
    return (cx + dv, cy - du)


def module_slot(k):
    """module k (1..12): (left x, top y, rotation, DF40 centre) of the turned module"""
    c = to_board(k, *CONN)
    xs = [to_board(k, u, v)[0] for u in (0, MW) for v in (0, MH)]
    ys = [to_board(k, u, v)[1] for u in (0, MW) for v in (0, MH)]
    return min(xs), min(ys), MOD_ROT, c


BAND_END = module_slot(12)[0] + MH + 1.5          # just past module 12


PLACE = {   # ref -> (x, y, rot, side); the logic sits on the CTRL tab, under the CTRL (parts <= 1.2 mm in the 2.0 mm gap)
    "CN1": (CTRL_AT[0], CTRL_AT[1], 0, "top"),
    "U1": (-34.0, -9.0, 0, "top"), "C4": (-29.0, -12.5, 90, "top"),
    "U2": (-10.0, -9.0, 0, "top"), "C5": (-5.0, -12.5, 90, "top"),
    "Y1": (-34.0, 9.5, 0, "top"), "C3": (-29.5, 9.5, 90, "top"),
    "R2": (-24.0, 11.5, 90, "top"), "R3": (-21.0, 11.5, 90, "top"), "R4": (-18.0, 11.5, 90, "top"),
    "C1": (-12.0, 9.5, 90, "top"), "C2": (-9.0, 9.5, 90, "top"), "R1": (-6.0, 9.5, 90, "top"),
}
for k in range(1, 13):
    _, _, rot, (cx, cy) = module_slot(k)
    PLACE[f"CN{k + 1}"] = (cx, cy, rot, "bottom")


def netlist():
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "n.xml")
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, SCH],
                       check=True, capture_output=True)
        root = ET.parse(out).getroot()
    comps = {}
    for c in root.iter("comp"):
        fields = {f.get("name"): (f.text or "") for f in c.iter("field")}
        comps[c.get("ref")] = (c.findtext("value"), c.findtext("footprint"), c.findtext("tstamps"), fields.get("LCSC", ""),
                               c.findtext("datasheet") or "", fields.get("Description", ""))
    pads = {}
    for n in root.iter("net"):
        name = n.get("name")
        for node in n.iter("node"):
            pads[(node.get("ref"), node.get("pin"))] = name
    return comps, pads


def dnp_refs():
    t = open(SCH).read()
    out = set()
    for m in re.finditer(r'\(symbol\s*\(lib_id "[^"]+"\)[\s\S]*?\n\t\)', t):
        blk = m.group(0)
        if "(dnp yes)" in blk:
            r = re.search(r'\(property "Reference" "([^"]+)"', blk)
            if r: out.add(r.group(1))
    return out


def load_fp(fpid):
    lib, name = fpid.split(":")
    path = FPLIBS.get(lib, os.path.join(STD_FP, lib + ".pretty"))
    fp = pcbnew.FootprintLoad(path, name) if os.path.exists(os.path.join(path, name + ".kicad_mod")) else None
    if fp is None:   # repo copies of footprints missing from the system library (as for symbols, kicad_gen.py)
        path = os.path.join(REPO, "scripts", "lib_fallback", lib + ".pretty")
        fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit(f"footprint not found: {fpid} in {path}")
    return fp


def shape(board, kind, layer, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(kind)
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    board.Add(s)
    return s


def line(board, a, b, layer, width=0.1):
    s = shape(board, pcbnew.SHAPE_T_SEGMENT, layer, width)
    s.SetStart(V(*a)); s.SetEnd(V(*b))


def rect(board, a, b, layer, width=0.1):
    s = shape(board, pcbnew.SHAPE_T_RECT, layer, width)
    s.SetStart(V(*a)); s.SetEnd(V(*b))


def text(board, t, at, layer, size=1.5, mirror=False):
    x = pcbnew.PCB_TEXT(board)
    x.SetText(t); x.SetPosition(V(*at)); x.SetLayer(layer)
    x.SetTextSize(V(size, size)); x.SetTextThickness(mm(size * 0.15))
    if mirror: x.SetMirrored(True)
    board.Add(x)


def arrow(board, c, rot, layer, length=4.0):
    """orientation arrow, pointing along +x of the connector frame (rot in degrees)"""
    import math
    a = math.radians(rot)
    ux, uy = math.cos(a), -math.sin(a)          # KiCad: +x of the footprint, rotated counter-clockwise on screen
    px, py = -uy, ux
    cx, cy = c
    tail = (cx - ux * length / 2 + px * 3.6, cy - uy * length / 2 + py * 3.6)
    head = (cx + ux * length / 2 + px * 3.6, cy + uy * length / 2 + py * 3.6)
    line(board, tail, head, layer, 0.2)
    for s in (1, -1):
        wing = (head[0] - ux * 1.2 + s * px * 0.8, head[1] - uy * 1.2 + s * py * 0.8)
        line(board, head, wing, layer, 0.2)


def arc(board, a, mid, b, layer, width=0.1):
    s = shape(board, pcbnew.SHAPE_T_ARC, layer, width)
    s.SetArcGeometry(V(*a), V(*mid), V(*b))


def rounded_outline(board, pts, radii, layer):
    """closed outline through axis-aligned corners pts, each corner rounded with its radius (outer or inner fillet)"""
    import math
    n = len(pts)
    cuts = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        r = radii[i]
        d0 = (p0[0] - p1[0], p0[1] - p1[1]); l0 = math.hypot(*d0)
        d2 = (p2[0] - p1[0], p2[1] - p1[1]); l2 = math.hypot(*d2)
        a = (p1[0] + d0[0] / l0 * r, p1[1] + d0[1] / l0 * r)
        b = (p1[0] + d2[0] / l2 * r, p1[1] + d2[1] / l2 * r)
        c = (a[0] + b[0] - p1[0], a[1] + b[1] - p1[1])               # fillet centre (right angles only)
        m = (c[0] + (p1[0] - c[0]) / math.sqrt(2), c[1] + (p1[1] - c[1]) / math.sqrt(2))
        cuts.append((a, m, b))
    for i in range(n):
        a, m, b = cuts[i]
        arc(board, a, m, b, layer)
        line(board, b, cuts[(i + 1) % n][0], layer)


def dimension(board, a, b, height, layer=None):
    d = pcbnew.PCB_DIM_ALIGNED(board)
    d.SetLayer(layer if layer is not None else pcbnew.Dwgs_User)
    d.SetStart(V(*a)); d.SetEnd(V(*b)); d.SetHeight(mm(height))
    d.SetLineThickness(mm(0.1))
    d.SetUnitsMode(pcbnew.DIM_UNITS_MODE_MM); d.SetUnits(pcbnew.EDA_UNITS_MM)
    d.SetUnitsFormat(pcbnew.DIM_UNITS_FORMAT_BARE_SUFFIX); d.SetPrecision(pcbnew.DIM_PRECISION_X_X)
    board.Add(d)
    d.Update()


def dot(board, at, layer, r=0.35):
    s = shape(board, pcbnew.SHAPE_T_CIRCLE, layer, 0.3)
    s.SetStart(V(*at)); s.SetEnd(V(at[0] + r, at[1]))


def main():
    if "--force" not in sys.argv:
        sys.exit("FLEX_ADS12 is hand-edited (see boards.HANDEDITED): not regenerated; --force discards the layout")
    comps, pads = netlist()
    dnp = dnp_refs()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import kicad_gen, boards
    open(PCB, "w").write(kicad_gen.pcb_header(boards.TPCB, "FLEX_ADS12"))   # start from an empty board every run
    board = pcbnew.LoadBoard(PCB)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(0.2))
    board.SetCopperLayerCount(2)

    nets = {}
    def net(name):
        if name not in nets:
            n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
        return nets[name]

    for ref, (val, fpid, tstamp, lcsc, dsheet, desc) in sorted(comps.items()):
        if ref not in PLACE:
            print("not placed:", ref); continue
        x, y, rot, side = PLACE[ref]
        fp = load_fp(fpid)
        fp.SetReference(ref); fp.SetValue(val)
        lib, name = fpid.split(":")
        fp.SetFPID(pcbnew.LIB_ID(lib, name))                      # keep the library nickname (schematic parity)
        fp.SetPath(pcbnew.KIID_PATH("/" + tstamp))                 # link to the symbol, so Update PCB matches it
        fp.SetSheetname("FLEX_ADS12"); fp.SetSheetfile("FLEX_ADS12.kicad_sch")
        for fld in fp.GetFields():
            if fld.GetName() == "Datasheet": fld.SetText("" if dsheet == "~" else dsheet)
            if fld.GetName() == "Description": fld.SetText(desc)
        if lcsc:
            fld = pcbnew.PCB_FIELD(fp, fp.GetNextFieldOrdinal(), "LCSC"); fld.SetText(lcsc); fld.SetVisible(False)
            fld.SetLayer(pcbnew.F_Fab); fp.Add(fld)
        board.Add(fp)
        fp.SetPosition(V(x, y))
        if side == "bottom":
            fp.SetLayerAndFlip(pcbnew.B_Cu)
        fp.SetOrientationDegrees(rot)
        if ref in dnp and hasattr(fp, "SetDNP"): fp.SetDNP(True)
        for p in fp.Pads():
            n = pads.get((ref, p.GetNumber()))
            if n: p.SetNet(net(n))
        # keying marks at every DF40: pin-1 dot and orientation arrow on the connector's own face
        if ref.startswith("CN"):
            silk = pcbnew.F_SilkS if side == "top" else pcbnew.B_SilkS
            p1 = [p for p in fp.Pads() if p.GetNumber() == "1"][0].GetPosition()
            c = (pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y))
            q = (pcbnew.ToMM(p1.x), pcbnew.ToMM(p1.y))
            dot(board, (q[0] + (q[0] - c[0]) * 0.45, q[1] + (q[1] - c[1]) * 0.9), silk)
            arrow(board, c, rot, silk)

    # ---- outline (Edge.Cuts): the band plus a wider tab under the CTRL, and the modules' corner holes
    pts = [(TAB_X[0], TAB_Y[0]), (TAB_X[1], TAB_Y[0]), (TAB_X[1], BAND[0]), (BAND_END, BAND[0]),
           (BAND_END, BAND[1]), (TAB_X[1], BAND[1]), (TAB_X[1], TAB_Y[1]), (TAB_X[0], TAB_Y[1])]
    radii = [R_OUT, R_OUT, R_IN, R_OUT, R_OUT, R_IN, R_OUT, R_OUT]      # corners 3 and 6: inner fillets (tear relief)
    rounded_outline(board, pts, radii, pcbnew.Edge_Cuts)
    for k in range(1, 13):
        for hu, hv in HOLES:
            hx, hy = to_board(k, hu, hv)
            c = shape(board, pcbnew.SHAPE_T_CIRCLE, pcbnew.Edge_Cuts, 0.1)
            c.SetStart(V(hx, hy)); c.SetEnd(V(hx + HOLE_D / 2, hy))
    # ---- dimensions (Dwgs.User)
    dimension(board, (TAB_X[0], TAB_Y[1]), (BAND_END, TAB_Y[1]), 8)                 # overall length
    dimension(board, (TAB_X[1], BAND[1]), (BAND_END, BAND[1]), 7.5)                 # band length (below the module outlines)
    dimension(board, (BAND_END, BAND[0]), (BAND_END, BAND[1]), -6)                  # band width
    dimension(board, (TAB_X[0], TAB_Y[0]), (TAB_X[1], TAB_Y[0]), -5)                # tab width
    dimension(board, (TAB_X[0], TAB_Y[0]), (TAB_X[0], TAB_Y[1]), 6)                 # tab height
    x1, x2 = module_slot(1)[3][0], module_slot(2)[3][0]
    dimension(board, (x1, BAND[0]), (x2, BAND[0]), -4)                              # module pitch
    # ---- reference outlines (Dwgs.User): modules underneath, CTRL on top
    for k in range(1, 13):
        x, y, rot, (cx, cy) = module_slot(k)
        rect(board, (x, y), (x + MH, y + MW), pcbnew.Dwgs_User, 0.12)
        text(board, f"ADS{k}", (x + MH / 2, y + MW - 1.2), pcbnew.Dwgs_User, 0.9)
    rect(board, (CTRL_AT[0] - 15, CTRL_AT[1] - 17), (CTRL_AT[0] + 15, CTRL_AT[1] + 17), pcbnew.Dwgs_User, 0.12)
    text(board, "CTRL (top face, size TBD)", (CTRL_AT[0], CTRL_AT[1] - 15.5), pcbnew.Dwgs_User, 1.0)
    # ---- stiffeners (Cmts.User): one under every DF40, on the opposite face of the connector
    for ref, (x, y, rot, side) in PLACE.items():
        if ref.startswith("CN"):
            hx, hy = (4, 4.5) if rot in (90, 270) else (6, 4)      # stays clear of the corner holes (6 mm off-axis)
            rect(board, (x - hx, y - hy), (x + hx, y + hy), pcbnew.Cmts_User, 0.1)
    text(board, "Cmts.User: stiffener (FR4 0.2 mm or steel) under every DF40, on the face opposite the connector; the corner holes go through it",
         (75, 18.5), pcbnew.Cmts_User, 0.9)
    text(board, "FLEX_ADS12 draft, 12 x 1: 2-layer polyimide flex 0.2 mm; modules underneath (B.Cu DF40 headers), CTRL on top (F.Cu receptacle); fixed length, 12 positions",
         (75, -11.5), pcbnew.Dwgs_User, 0.9)

    board.Save(PCB)
    print("saved", PCB, "footprints:", len(board.GetFootprints()), "nets:", len(nets))


if __name__ == "__main__":
    main()
