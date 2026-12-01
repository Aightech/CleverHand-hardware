"""Draft placement of the two controller boards (docs/v3_iteration.md A5, A6): outline, stackup, rules, part positions, nets,
GND planes and keep-outs. No tracks. Re-running discards manual edits of the PCB.

usage: python3 scripts/ctrl_layout.py [CTRL_NRF54L15] [CTRL_ESP32S3]

Board rules copied from the two proven references (lyeons/device V6, axonctrl SA_S3_RHD2132, both 4-layer 0.8 mm):
  - stackup F.Cu signal / In1.Cu GND / In2.Cu GND / B.Cu signal, 0.8 mm; GND poured on all four layers;
  - 0.1 mm min track and clearance, 0.4/0.3 mm through vias; default track 0.127 mm, power 0.25 mm;
  - the antenna on a board edge with a keep-out on every layer (no copper pour, tracks or vias);
  - ICs on the top face, passives on both faces, test pads on the bottom face, rounded outline.

Stack geometry (docs/bus/interfaces.md §3), top view, board centre at (0, 0), y down:
  - the DF40 pair (DS top = B20, DP bottom = H20) sits 2.5 mm from the bottom edge, turned 180 deg, so the 16 x 11 mm
    sensing module underneath stays inside the outline;
  - bottom face over the module: flat parts only (0201/0402, pads), the module's own top parts share the 2.0 mm gap;
  - top face over the bus board (chain head; assumed to mirror the module outline until BUS_FPC is laid out):
    parts <= 1.2 mm only. The radio, USB-C, buttons and the battery plug sit outside both outlines.
"""
import math
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flex_layout as fl   # geometry helpers (outline, text, keying marks)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPLIBS = {"00_lcsc": "/home/adev/KICAD/kicad_libs/easyeda_library/00_lcsc.pretty",
          "clvhd_stack": os.path.join(REPO, "pcb", "config_file", "clvhd_stack.pretty"),
          "clvhd_parts": os.path.join(REPO, "pcb", "config_file", "clvhd_parts.pretty")}
MOD_W, MOD_H, MOD_DF = 16.0, 11.0, 2.5     # sensing module outline and its DF40 centre from the 16 mm edge
mm, V = fl.mm, fl.V

T, B = "top", "bottom"
BOARDS = {
    # ---------------------------------------------------------------- nRF54L15: 20 x 21 mm (the USB-C needs 9 mm beside the module outline)
    "CTRL_NRF54L15": dict(
        size=(20.0, 21.0), df=(0.0, 8.0),
        keepout=[(3.4, -10.5, 8.6, -7.3, "module antenna: no copper on any layer (Raytac AN54LV-15)")],
        place={
            # top, outside the bus board: radio module on the top-right edge (antenna end out), battery plug, button, power
            "U5": (6.0, -6.0, 0, T), "J2": (0.0, -7.9, 180, T), "SW1": (-8.3, -5.6, 90, T),
            "D2": (1.3, -2.6, 0, T), "C11": (1.3, -3.9, 0, T),
            "U4": (-5.5, -5.8, 0, T), "C6": (-5.5, -7.0, 0, T), "C7": (-5.5, -4.5, 0, T),
            # top, under the bus board (<= 1.2 mm): charger and gauge, DC/DC parts next to DCC/DECD, DS, DAC, AUX series R, pull-ups
            # (the USB-C legs and pegs come through at x = -7.9 / -4.25 / -3.7: the rows keep clear of them)
            "C1": (-8.3, 0.8, 90, T), "U1": (-6.6, 0.7, 0, T), "C3": (-4.9, 0.8, 90, T), "C2": (-3.7, 0.8, 90, T), "R3": (-6.6, 1.8, 0, T),
            "U2": (-1.4, 0.8, 0, T), "C4": (0.3, 0.8, 90, T),
            "L1": (7.8, 0.3, 0, T), "C8": (4.6, 0.3, 0, T), "C9": (4.6, 1.5, 0, T), "C10": (6.2, 1.5, 0, T),
            "U3": (-5.6, 5.4, 0, T), "C5": (-5.6, 9.1, 0, T), "R4": (-2.8, 4.2, 90, T),
            "CN1": (0.0, 8.0, 180, T),
            "R5": (4.8, 3.3, 0, T), "R6": (4.8, 4.5, 0, T), "R7": (4.8, 5.7, 0, T), "R8": (4.8, 6.9, 0, T),
            "R9": (7.6, 3.3, 0, T), "R10": (7.6, 4.3, 0, T), "R11": (7.6, 5.3, 0, T), "R12": (7.6, 6.3, 0, T),
            # bottom: USB-C on the left edge (mouth out), CC resistors and TVS, DP, SWD pads over the module (flat)
            "J1": (-6.3, -5.3, "W", B), "R1": (-0.8, -8.6, 0, B), "R2": (-0.8, -7.6, 0, B), "D1": (-0.8, -6.3, 0, B),
            "CN2": (0.0, 8.0, 180, B),
            "TP1": (-5.0, 1.6, 0, B), "TP2": (-2.5, 1.6, 0, B), "TP3": (0.0, 1.6, 0, B), "TP4": (2.5, 1.6, 0, B), "TP5": (5.0, 1.6, 0, B),
        }),
    # ---------------------------------------------------------------- ESP32-S3: PCB antenna along the top edge, 20 x 27.4 mm
    "CTRL_ESP32S3": dict(
        size=(20.0, 27.4), df=(0.0, 11.2),
        keepout=[(-10.0, -13.7, 10.0, -7.5, "TI SWRA117D antenna: no copper pour, tracks or vias on any layer")],
        place={
            # top, RF corner: left-feed antenna along the top edge, feed at the top-right; QFN turned 180 deg so LNA_IN (pin 1)
            # and VDD3P3 (pins 2-3) face the feed; one row of 0201/0402 in the 1.7 mm band between the QFN and the antenna
            "AE1": (6.3, -8.0, 0, T),
            "U5": (1.6, -1.4, 180, T),
            "C10": (0.0, -6.45, 0, T), "L2": (1.9, -6.45, 0, T), "C8": (3.85, -6.45, 0, T), "L1": (5.6, -6.45, 0, T),
            "C9": (7.4, -6.45, 0, T), "R7": (8.9, -6.45, 0, T),
            # crystal on the XTAL side (pins 53/54, right after the turn), VDD3P3_CPU and VDDA 100 nF decoupling, LED
            "Y1": (7.5, -3.0, 90, T), "C16": (7.5, -5.1, 0, T), "C17": (7.5, -0.9, 0, T),
            "C12": (6.1, 0.6, 0, T), "C15": (6.1, 1.6, 0, T), "D2": (8.8, 1.7, 0, T), "C21": (9.0, 0.3, 0, T),
            # top-left, outside the bus board: user button, LDO, VDDA bulk (10 uF, 1 uF) and VDD3P3_RTC decoupling
            # (the USB-C shell legs and pegs come through at x = -7.9 / -4.25 / -3.7: nothing on top over them)
            "SW3": (-8.4, -3.05, 90, T),
            "C14": (-2.6, -5.0, 90, T), "C11": (-2.6, -3.4, 90, T), "C13": (-3.0, -1.6, 90, T),
            "U4": (-5.0, -3.5, 0, T), "C6": (-4.8, -1.6, 0, T), "C7": (-6.3, -0.4, 90, T),
            # top, under the bus board (<= 1.2 mm): charger, gauge, VDD_SPI, reset RC, DAC, AUX series R, pull-ups, DS
            "C18": (-1.6, 3.0, 0, T), "C19": (-1.6, 3.9, 0, T),
            "C1": (0.3, 3.6, 90, T), "U1": (2.2, 3.6, 0, T), "C3": (3.9, 3.6, 90, T), "C2": (5.1, 3.6, 90, T), "R5": (2.2, 4.7, 0, T),
            "U2": (7.0, 3.8, 0, T), "C4": (9.0, 3.8, 90, T),
            "R8": (-3.6, 3.2, 0, T), "C20": (-3.6, 4.1, 0, T), "R9": (-5.5, 3.2, 0, T), "R10": (-5.5, 4.1, 0, T),
            "U3": (-5.8, 8.2, 0, T), "C5": (-5.8, 12.2, 0, T), "R6": (-3.0, 7.2, 90, T),
            "R11": (5.2, 6.4, 0, T), "R12": (5.2, 7.6, 0, T), "R13": (5.2, 8.8, 0, T), "R14": (5.2, 10.0, 0, T),
            "R15": (7.8, 6.2, 0, T), "R16": (7.8, 7.2, 0, T), "R17": (7.8, 8.2, 0, T), "R18": (7.8, 9.2, 0, T),
            "CN1": (0.0, 11.2, 180, T),
            # bottom: USB-C on the left edge, CC/data resistors behind it, u.FL under the feed, battery plug, reset and boot
            "J1": (-6.3, -2.4, "W", B),
            "R1": (-2.05, -6.6, 90, B), "R2": (-2.05, -5.0, 90, B), "R3": (-2.05, -3.4, 90, B), "R4": (-2.05, -1.8, 90, B), "D1": (1.3, 1.5, 0, B),
            "SW1": (1.3, -5.4, 0, B), "SW2": (1.3, -1.2, 0, B),
            "RF1": (7.0, -5.4, 0, B), "J2": (7.4, 0.3, 270, B),
            "CN2": (0.0, 11.2, 180, B),
            "TP1": (-3.0, 5.5, 0, B), "TP2": (3.0, 5.5, 0, B),
        }),
}


def netlist(sch):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "n.xml")
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, sch], check=True, capture_output=True)
        root = ET.parse(out).getroot()
    comps = {}
    for c in root.iter("comp"):
        fields = {f.get("name"): (f.text or "") for f in c.iter("field")}
        dnp = any(p.get("name") == "dnp" for p in c.iter("property"))
        comps[c.get("ref")] = dict(val=c.findtext("value"), fp=c.findtext("footprint"), ts=c.findtext("tstamps"), lcsc=fields.get("LCSC", ""),
                                   ds=c.findtext("datasheet") or "", desc=fields.get("Description", ""), dnp=dnp)
    pads = {}
    for n in root.iter("net"):
        name = n.get("name")
        if name.startswith(("unconnected-(", "Net-(")): name = name.replace("/", "{slash}")   # auto names: KiCad escapes pin-name slashes (schematic parity)
        for node in n.iter("node"):
            pads[(node.get("ref"), node.get("pin"))] = name
    return comps, pads


def load_fp(fpid):
    lib, name = fpid.split(":")
    fp = pcbnew.FootprintLoad(FPLIBS.get(lib, f"/usr/share/kicad/footprints/{lib}.pretty"), name)
    if fp is None:
        raise SystemExit(f"footprint not found: {fpid}")
    return fp


def courtyard(fp):
    side = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    c = fp.GetCourtyard(side)
    bb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False)
    return tuple(pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))


def face_west(fp):
    """turn a USB-C receptacle so its mouth (the side away from the signal pads) faces -x, whatever face it is on"""
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        c = fp.GetPosition()
        ps = [q.GetPosition() for q in fp.Pads() if q.GetNumber() not in ("", "13", "14")]
        px = sum(q.x for q in ps) / len(ps) - c.x; py = sum(q.y for q in ps) / len(ps) - c.y
        if px > abs(py):                     # signal pads east of the centre -> mouth west
            return rot
    raise SystemExit("USB-C orientation not found")


def rule_area(board, x0, y0, x1, y1, name):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    z.SetLayerSet(pcbnew.LSET.AllCuMask())
    z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(mm(x), mm(y))
    board.Add(z)


def gnd_zone(board, net, layer, w, h):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(net)
    z.SetLocalClearance(mm(0.15)); z.SetMinThickness(mm(0.1))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.15)); z.SetThermalReliefSpokeWidth(mm(0.2))
    o = z.Outline(); o.NewOutline()
    for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        o.Append(mm(x), mm(y))
    board.Add(z)


def setup_rules(board):
    ds = board.GetDesignSettings()
    board.SetCopperLayerCount(4)
    ds.SetBoardThickness(mm(0.8))
    ds.m_TrackMinWidth = mm(0.1); ds.m_MinClearance = mm(0.1)
    ds.m_ViasMinSize = mm(0.4); ds.m_MinThroughDrill = mm(0.3)
    ds.m_MinSilkTextHeight = mm(0.5)                   # 0.5 mm references, as on the two references
    ns = ds.m_NetSettings
    dflt = ns.GetDefaultNetclass()
    dflt.SetTrackWidth(mm(0.127)); dflt.SetClearance(mm(0.1)); dflt.SetViaDiameter(mm(0.4)); dflt.SetViaDrill(mm(0.3))


def project_rules(pro):
    """the rules live in the .kicad_pro (board setup): same values as lyeons/device and SA_S3_RHD2132"""
    import json
    j = json.load(open(pro))
    r = j["board"]["design_settings"]["rules"]
    r.update(min_clearance=0.1, min_track_width=0.1, min_via_diameter=0.4, min_through_hole_diameter=0.3,
             min_copper_edge_clearance=0.2, min_text_height=0.5, min_hole_clearance=0.2)
    base = j["net_settings"]["classes"][0]
    base.update(name="Default", track_width=0.127, clearance=0.1, via_diameter=0.4, via_drill=0.3)
    power = dict(base, name="power", track_width=0.25, priority=0)
    j["net_settings"]["classes"] = [base, power]
    j["net_settings"]["netclass_patterns"] = [{"netclass": "power", "pattern": p} for p in ("GND", "+3.3V", "+BATT", "VBUS", "/SYS", "/DCC", "/DECD", "/VDD3P3")]
    json.dump(j, open(pro, "w"), indent=2)


def build(name):
    cfg = BOARDS[name]
    prj = os.path.join(REPO, "pcb", "controller", "node", name)
    sch, pcb = os.path.join(prj, name + ".kicad_sch"), os.path.join(prj, name + ".kicad_pcb")
    comps, pads = netlist(sch)
    project_rules(os.path.join(prj, name + ".kicad_pro"))
    import kicad_gen, boards
    open(pcb, "w").write(kicad_gen.pcb_header(boards.TPCB, name))
    board = pcbnew.LoadBoard(pcb)
    setup_rules(board)
    W, H = cfg["size"]
    dfx, dfy = cfg["df"]

    nets = {}
    def net(n):
        if n not in nets:
            nets[n] = pcbnew.NETINFO_ITEM(board, n); board.Add(nets[n])
        return nets[n]

    place = {k: v for k, v in cfg["place"].items() if v}
    missing = sorted(set(comps) - set(place)); extra = sorted(set(place) - set(comps))
    if missing: print("  not placed:", missing)
    if extra: print("  placed but not in the schematic:", extra)
    boxes = {}
    for ref, c in sorted(comps.items()):
        if ref not in place: continue
        x, y, rot, side = place[ref]
        fp = load_fp(c["fp"])
        fp.SetReference(ref); fp.SetValue(c["val"])
        fp.Value().SetVisible(False)                   # small boards: reference only, 0.5 mm (as on both references)
        fp.Reference().SetTextSize(V(0.5, 0.5)); fp.Reference().SetTextThickness(mm(0.08))
        lib, fname = c["fp"].split(":")
        fp.SetFPID(pcbnew.LIB_ID(lib, fname))
        fp.SetPath(pcbnew.KIID_PATH("/" + c["ts"]))
        fp.SetSheetname(name); fp.SetSheetfile(name + ".kicad_sch")
        for fld in fp.GetFields():
            if fld.GetName() == "Datasheet": fld.SetText("" if c["ds"] == "~" else c["ds"])
            if fld.GetName() == "Description": fld.SetText(c["desc"])
        if c["lcsc"]:
            fld = pcbnew.PCB_FIELD(fp, fp.GetNextFieldOrdinal(), "LCSC"); fld.SetText(c["lcsc"]); fld.SetVisible(False)
            fld.SetLayer(pcbnew.F_Fab); fp.Add(fld)
        board.Add(fp)
        fp.SetPosition(V(x, y))
        if side == B:
            fp.SetLayerAndFlip(pcbnew.B_Cu)
        if rot == "W":
            face_west(fp)
            l, t, r, b = courtyard(fp)                 # mouth flush with the left edge (0.6 mm overhang, as mid-mount receptacles)
            fp.Move(V(-W / 2 - 0.6 - l, 0))
        else:
            fp.SetOrientationDegrees(rot)
        if c["dnp"] and hasattr(fp, "SetDNP"): fp.SetDNP(True)
        fp.SetExcludedFromBOM(False)                   # every generated symbol is in the BOM (schematic parity)
        tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
        fp.SetAttributes((fp.GetAttributes() & ~(pcbnew.FP_SMD | pcbnew.FP_THROUGH_HOLE)) | (pcbnew.FP_THROUGH_HOLE if tht else pcbnew.FP_SMD))
        for p in fp.Pads():
            n = pads.get((ref, p.GetNumber()))
            if n: p.SetNet(net(n))
        boxes[ref] = (side, courtyard(fp))
        if ref.startswith("CN"):                      # keying marks (interfaces §3): pin-1 dot and arrow on the connector's face
            silk = pcbnew.F_SilkS if side == T else pcbnew.B_SilkS
            p1 = [p for p in fp.Pads() if p.GetNumber() == "1"][0].GetPosition()
            q = (pcbnew.ToMM(p1.x), pcbnew.ToMM(p1.y))
            fl.dot(board, (q[0] + (q[0] - x) * 0.45, q[1] + (q[1] - y) * 0.9), silk)
            fl.arrow(board, (x, y - 4.2 if side == T else y - 4.2), rot, silk)

    # ---- outline, planes, keep-outs
    pts = [(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)]
    fl.rounded_outline(board, pts, [1.0] * 4, pcbnew.Edge_Cuts)
    gnd = net("GND")
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        gnd_zone(board, gnd, layer, W, H)
    for x0, y0, x1, y1, why in cfg["keepout"]:
        rule_area(board, x0, y0, x1, y1, why)
        fl.text(board, "KEEP-OUT", ((x0 + x1) / 2, (y0 + y1) / 2), pcbnew.Dwgs_User, 0.8)

    # ---- reference outlines: module under the bottom face, bus board over the top face (chain head)
    my0 = dfy - (MOD_H - MOD_DF)          # turned 180 deg: the DF40 is near the bottom edge of the module outline
    fl.rect(board, (dfx - MOD_W / 2, my0), (dfx + MOD_W / 2, my0 + MOD_H), pcbnew.B_Fab, 0.12)
    fl.text(board, "sensing module below: flat parts only", (dfx, my0 + 1.2), pcbnew.B_Fab, 0.7, mirror=True)
    fl.rect(board, (dfx - MOD_W / 2, my0), (dfx + MOD_W / 2, my0 + MOD_H), pcbnew.Dwgs_User, 0.12)
    fl.text(board, "bus board above (chain head, assumed 16 x 11): parts <= 1.2 mm", (dfx, my0 + 0.6), pcbnew.Dwgs_User, 0.6)
    fl.dimension(board, (-W / 2, -H / 2), (W / 2, -H / 2), -3)
    fl.dimension(board, (W / 2, -H / 2), (W / 2, H / 2), -3)
    fl.text(board, name, (0, H / 2 - 0.9), pcbnew.B_SilkS, 0.8, mirror=True)

    # ---- fill the GND planes, then report overlaps and zone violations
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.Save(pcb)
    tall = {"J1", "J2", "SW1", "SW2", "SW3", "U5", "RF1", "Y1"} if name == "CTRL_ESP32S3" else {"J1", "J2", "SW1", "U5"}
    if name == "CTRL_ESP32S3": tall -= {"U5", "Y1"}          # QFN 0.9 mm, 2016 crystal 0.5 mm
    issues = []
    for a in sorted(boxes):
        sa, (l, t, r, b) = boxes[a]
        if l < -W / 2 - 0.7 or r > W / 2 + 0.01 or t < -H / 2 - 0.01 or b > H / 2 + 0.01:
            issues.append(f"{a} outside the outline")
        if a in tall and r > dfx - MOD_W / 2 and l < dfx + MOD_W / 2 and b > my0 and t < my0 + MOD_H:
            issues.append(f"{a} (tall) over the module/bus-board outline on the {sa} face")
        for c in sorted(boxes):
            if c <= a: continue
            sc, (l2, t2, r2, b2) = boxes[c]
            if sa == sc and l < r2 - 0.02 and l2 < r - 0.02 and t < b2 - 0.02 and t2 < b - 0.02:
                issues.append(f"{a}/{c} courtyards overlap ({sa})")
    holes = []                                         # through-holes (USB-C legs and pegs, antenna GND via) reach both faces
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetDrillSizeX() > 0:
                bb = p.GetBoundingBox()
                holes.append((fp.GetReference(), *(pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))))
    for a in sorted(boxes):
        sa, (l, t, r, b) = boxes[a]
        for h, hl, ht, hr, hb in holes:
            if h != a and l < hr + 0.2 and hl - 0.2 < r and t < hb + 0.2 and ht - 0.2 < b:
                issues.append(f"{a} ({sa}) over a through-hole of {h}")
    print(f"{name}: {W:g} x {H:g} mm, {len(boxes)} parts placed, {len(nets)} nets")
    for i in issues: print("  !", i)
    return pcb


if __name__ == "__main__":
    for n in (sys.argv[1:] or BOARDS):
        build(n)
