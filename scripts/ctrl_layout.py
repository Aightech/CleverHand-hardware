"""Draft placement of the two controller boards (docs/v3_iteration.md A5, A6): outline, stackup, rules, part positions, nets,
GND planes and keep-outs. No tracks. Re-running discards manual edits of the PCB.

usage: python3 scripts/ctrl_layout.py [--force] [CTRL_NRF54L15] [CTRL_ESP32S3] [CTRL_XIAO]
(boards listed in boards.HANDEDITED are skipped unless --force: the script rebuilds the PCB from scratch)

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
# Height budget in the stack zone (DF40C 2.0 mm stacking height = 2.0 mm between boards):
#  - bottom face over the sensing module: the module's tallest top part is the ADS1292 QFN (0.9 mm), so 0.8 mm keeps ~0.3 mm air;
#  - top face under the bus board (chain head): the bus board's underside is flat (DP header only), 1.2 mm as in interfaces.md §3.
MOD_MAX, BUS_MAX = 0.8, 1.2
HEIGHTS = (("R_0201", 0.3), ("C_0201", 0.3), ("R_0402", 0.4), ("C_0402", 0.55), ("L_0402", 0.55), ("L_0603", 0.9), ("D0402", 0.5),
           ("DSBGA", 0.5), ("TDFN", 0.75), ("X2SON", 0.4), ("WSON", 0.8), ("MSOP", 1.1), ("LED-SMD_4P-L1.3", 0.7), ("QFN-56", 0.9),
           ("CRYSTAL", 0.55), ("TestPoint", 0.05), ("DF40", 2.0), ("TYPE-C", 3.2), ("SW-SMD", 2.5), ("CONN-SMD_2P", 1.55),
           ("Raytac", 1.5), ("IPEX", 1.25), ("SWRA117D", 0.0), ("XIAO", 3.5), ("SolderJumper", 0.05),
           ("PinHeader_1x01", 0.0), ("SOT-363", 1.0), ("TQFN-16", 0.75))   # 1-pin headers used as test points: pads only, not fitted


def height(fpid):
    for k, h in HEIGHTS:
        if k in fpid: return h
    raise SystemExit(f"no height for {fpid}")
mm, V = fl.mm, fl.V

T, B = "top", "bottom"
# Same arrangement on both boards (coherence):
#  - DF40 pair 2.5 mm from the bottom edge, centred, turned 180 deg (module and bus-board zone = bottom 11 mm, x -8..8);
#  - top face outside the zone: the tall parts (USB-C, radio); top face in the zone (<= 1.2 mm): DS, DAC;
#  - bottom face in the zone (<= 0.8 mm): charger, gauge, LDO, AUX series R, pull-ups; the five debug pads in a row 6.4 mm above
#    the DF40 centre at x = -6, -3, 0, 3, 6 (CTRL_ESP32S3 is now laid out by hand, with its pads under the USB-C);
#  - bottom face outside the zone: battery plug, button; LED on the top-right strip beside the zone, visible in every setup.
BOARDS = {
    # ---------------------------------------------------------------- nRF54L15: 20 x 20 mm
    "CTRL_NRF54L15": dict(
        size=(20.0, 20.0), df=(0.0, 7.5),
        keepout=[(6.7, -9.0, 10.0, -3.8, "module antenna end (right edge): no copper on any layer (Raytac AN54LV-15)")],
        place={
            # top band: USB-C mouth on the top edge, module turned so its antenna end is on the right edge, DC/DC parts between them
            "J1": (-4.8, 0, "N", T), "U4": (5.4, -6.4, 270, T), "D2": (9.0, 0.6, 0, T),
            # DC/DC inductor and VDD caps: no room beside the module pads (USB-C legs on the left, battery plug and button under the
            # module), so they sit just under the module in the bus-board zone, ~5 mm from DCC/DECD/VDD: keep these traces wide and short
            "L1": (2.2, 0.2, 90, T), "C11": (3.9, 0.2, 90, T), "C10": (5.1, 0.2, 90, T), "C9": (6.1, 0.2, 90, T),
            # top, bus-board zone (<= 1.2 mm): DS, DAC
            "CN1": (0.0, 7.5, 180, T), "U6": (-5.6, 4.6, 0, T), "C14": (-5.6, 8.4, 0, T), "R16": (-2.9, 3.4, 90, T),
            # bottom band: battery plug under the module, button under the USB-C, VDD caps and USB passives
            "J2": (3.2, -7.4, 0, B), "SW1": (3.8, -3.2, 0, B),
            "R1": (-8.0, -1.9, 0, B), "R2": (-6.4, -1.9, 0, B), "D1": (-4.3, -1.9, 0, B), "C3": (-1.9, -1.9, 0, B),
            # bottom, module zone (<= 0.8 mm): pads, charger, gauge, LDO, AUX series R, pull-ups, DP
            "TP1": (-6.0, 1.1, 0, B), "TP2": (-3.0, 1.1, 0, B), "TP3": (0.0, 1.1, 0, B), "TP4": (3.0, 1.1, 0, B), "TP5": (6.0, 1.1, 0, B),
            "C8": (-7.3, 3.8, 90, B), "U3": (-5.6, 3.8, 0, B), "C7": (-3.9, 3.8, 90, B), "R5": (-5.6, 5.0, 0, B),
            "U5": (-5.6, 7.0, 0, B), "C12": (-3.7, 7.0, 90, B),
            "C2": (3.4, 3.8, 90, B), "U1": (5.0, 3.8, 0, B), "C1": (6.6, 3.8, 90, B), "C13": (8.9, 2.4, 90, B),
            "R8": (4.0, 6.6, 90, B), "R9": (5.3, 6.6, 90, B), "R10": (6.6, 6.6, 90, B), "R11": (7.9, 6.6, 90, B),
            "R13": (-7.4, 9.3, 0, B), "R12": (-5.6, 9.3, 0, B), "R15": (5.4, 9.3, 0, B), "R14": (7.2, 9.3, 0, B),
            "CN2": (0.0, 7.5, 180, B),
            # USB-UART bridge (CH343P 0.75 mm, dual NPN SOT-363 ~1 mm: both fit the 1.2 mm bus-board zone on top), between the
            # module and the DS, close to the USB-C data pins and to the nRF UART pins (P1.10/P1.11)
            "U2": (0.5, 3.6, 0, T), "C5": (3.0, 3.0, 90, T), "C6": (3.9, 3.0, 90, T), "C4": (4.8, 3.0, 90, T),
            "R3": (2.9, 4.9, 90, T), "R4": (4.1, 4.9, 90, T),
            "Q1": (6.6, 3.6, 0, T), "R6": (5.6, 5.5, 0, T), "R7": (7.4, 5.5, 0, T),
            # DAC test pins (1.27 mm through-hole, added on CTRL_ESP32S3): parked off the right edge until their spot is chosen
            # (no courtyard-clean spot free on both faces of the 20 x 20 board); pads only, a fitted header breaks the stack heights
            "J3": (12.5, -3.0, 0, B), "J4": (12.5, -0.5, 0, B), "J5": (12.5, 2.0, 0, B), "J6": (12.5, 4.5, 0, B),
        }),
    # ---------------------------------------------------------------- ESP32-S3: PCB antenna along the top edge, 20 x 27.2 mm
    "CTRL_ESP32S3": dict(
        size=(20.0, 27.2), df=(0.0, 11.1),
        keepout=[(-10.0, -13.6, 10.0, -7.4, "TI SWRA117D antenna: no copper pour, tracks or vias on any layer")],
        place={
            # top band: antenna along the top edge (feed top-right), USB-C mouth on the left edge, QFN turned 180 deg so LNA_IN
            # and VDD3P3 face the feed, pi-match beside the feed, crystal on the XTAL side
            "AE1": (6.3, -7.9, 0, T), "J1": (0, -2.3, "W", T), "U5": (2.0, -2.4, 180, T),
            "C8": (6.5, -5.9, 90, T), "L1": (7.7, -5.6, 90, T), "C9": (9.1, -5.9, 90, T),
            "Y1": (7.6, -2.3, 0, T), "C16": (6.6, 0.3, 0, T), "C17": (8.6, 0.3, 0, T), "D2": (9.0, 1.7, 0, T),
            # top, bus-board zone (<= 1.2 mm): DS, DAC
            "CN1": (0.0, 11.1, 180, T), "U3": (-5.6, 8.4, 0, T), "C5": (-5.6, 12.2, 0, T), "R6": (-2.9, 7.2, 90, T),
            # bottom band: decoupling under the QFN pins (as SA_S3), u.FL and its 0R under the feed, battery plug beside it,
            # button under the receptacle (between its legs and pegs), CC resistors behind the receptacle
            "L2": (3.6, -6.4, 0, B), "C10": (1.8, -6.4, 0, B), "C13": (5.0, -3.6, 90, B), "C14": (4.4, -1.4, 90, B), "C15": (3.7, -4.6, 90, B),
            "C12": (4.0, 1.0, 0, B), "C11": (-0.9, -3.8, 90, B), "C18": (0.4, 1.6, 0, B), "C19": (2.2, 1.6, 0, B),
            "RF1": (7.6, -5.1, 0, B), "R7": (5.5, -6.7, 0, B), "C21": (9.2, 3.4, 90, T), "J2": (7.35, 0.0, 270, B), "SW1": (-8.3, -2.3, 90, B),
            "R1": (-2.0, -6.0, 90, B), "R2": (-2.0, -4.2, 90, B), "R3": (-0.4, -6.0, 90, B), "R4": (-0.4, -1.2, 90, B),
            # bottom, module zone (<= 0.8 mm): pads, charger, gauge, LDO, AUX series R, pull-ups, reset RC, USB TVS, DP
            "TP1": (-6.0, 4.7, 0, B), "TP2": (-3.0, 4.7, 0, B), "TP3": (0.0, 4.7, 0, B), "TP4": (3.0, 4.7, 0, B), "TP5": (6.0, 4.7, 0, B),
            "C2": (-7.3, 7.0, 90, B), "U1": (-5.6, 7.0, 0, B), "C3": (-3.9, 7.0, 90, B), "R5": (-5.6, 8.2, 0, B),
            "U2": (-5.6, 10.2, 0, B), "C4": (-3.7, 10.2, 90, B),
            "C6": (2.5, 7.0, 90, B), "U4": (5.0, 7.0, 0, B), "C7": (7.3, 7.0, 90, B),
            "R8": (-1.6, 6.3, 0, B), "C20": (0.4, 6.3, 0, B), "R9": (-1.6, 7.4, 0, B), "D1": (0.4, 7.7, 90, B), "C1": (-1.6, 8.6, 0, B),
            "R10": (4.0, 10.0, 90, B), "R11": (5.3, 10.0, 90, B), "R12": (6.6, 10.0, 90, B), "R13": (7.9, 10.0, 90, B),
            "R14": (-7.4, 12.9, 0, B), "R15": (-5.6, 12.9, 0, B), "R16": (5.4, 12.9, 0, B), "R17": (7.2, 12.9, 0, B),
            "CN2": (0.0, 11.1, 180, B),
        }),
    # ---------------------------------------------------------------- XIAO shield: mono node, 20.2 x 22.5 mm (XIAO 17.8 x 21 + castellation pads)
    "CTRL_XIAO": dict(
        size=(20.2, 22.5), df=(0.0, -8.75), df_rot=0, head=False, overhang=1.3,
        vias=[(-6.5, -10.4), (6.5, -10.4), (-2.5, 6.6), (2.5, 6.6), (-3.6, 2.0), (0.6, 2.0)],   # GND stitching (tented, under the XIAO)
        # the XIAO nRF52840 / ESP32-C6 chip antenna sits at the end away from the USB-C: no copper under it on the shield, and the
        # stack (module below) at the USB end instead
        keepout=[(-10.1, 7.5, 10.1, 11.25, "under the XIAO's far end (onboard chip antenna on the nRF52840 / ESP32-C6): no copper on any layer")],
        place={
            # top: the XIAO, soldered by its castellations, USB-C over the top edge; its underside BAT pads land on the shield's
            "U1": (-8.915, 10.25, 0, T),
            # bottom, module zone (<= 0.8 mm): DP at the USB end, bus passives, 3V3 decoupling, VIN jumper
            "CN1": (0.0, -8.75, 0, B),
            "R1": (-6.0, -4.6, 0, B), "R2": (-6.0, -3.6, 0, B), "R3": (-6.0, -2.6, 0, B),
            "C1": (5.6, -4.4, 90, B), "C2": (6.8, -4.4, 90, B), "JP1": (0.0, -4.0, 0, B),
            # bottom, outside the module zone: battery plug, lead over the right edge (as on CTRL_ESP32S3)
            "J1": (6.4, 3.6, 270, B),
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
    fp.BuildCourtyardCaches()
    c = fp.GetCourtyard(side)
    if c.OutlineCount():
        bb = c.BBox()
    else:                                                   # no courtyard in the footprint: pads and body outline, no text
        bb = pcbnew.BOX2I()
        for p in fp.Pads(): bb.Merge(p.GetBoundingBox())
        for g in fp.GraphicalItems():
            if g.GetClass() != "PCB_TEXT" and g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab, pcbnew.F_SilkS, pcbnew.B_SilkS): bb.Merge(g.GetBoundingBox())
    return tuple(pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))


def face_mouth(fp, d):
    """turn a USB-C receptacle so its mouth (the side away from the signal pads) faces d ("W" = -x, "N" = -y), on either face"""
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        c = fp.GetPosition()
        ps = [q.GetPosition() for q in fp.Pads() if q.GetNumber() not in ("", "13", "14")]
        px = sum(q.x for q in ps) / len(ps) - c.x; py = sum(q.y for q in ps) / len(ps) - c.y
        if (d == "W" and px > abs(py)) or (d == "N" and py > abs(px)):   # signal pads opposite the mouth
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
        if rot in ("W", "N"):
            face_mouth(fp, rot)
            l, t, r, b = courtyard(fp)                 # mouth flush with the edge (0.6 mm overhang, as mid-mount receptacles)
            fp.Move(V(-W / 2 - 0.6 - l, 0) if rot == "W" else V(0, -H / 2 - 0.6 - t))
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
    for vx, vy in cfg.get("vias", ()):              # GND stitching vias (0.4/0.3 mm, as the rules)
        v = pcbnew.PCB_VIA(board); v.SetPosition(V(vx, vy)); v.SetWidth(mm(0.4)); v.SetDrill(mm(0.3)); v.SetNet(gnd); board.Add(v)
    for x0, y0, x1, y1, why in cfg["keepout"]:
        rule_area(board, x0, y0, x1, y1, why)
        fl.text(board, "KEEP-OUT", ((x0 + x1) / 2, (y0 + y1) / 2), pcbnew.Dwgs_User, 0.8)

    # ---- reference outlines: module under the bottom face, bus board over the top face (chain head)
    dfrot = cfg.get("df_rot", 180)
    my0 = dfy - (MOD_H - MOD_DF) if dfrot == 180 else dfy - MOD_DF   # 180: DF40 near the module's bottom edge; 0: near its top edge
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
    issues = []
    for a in sorted(boxes):
        sa, (l, t, r, b) = boxes[a]
        ov = cfg.get("overhang", 0.7)                 # receptacle mouths (and a XIAO's USB-C) may pass the top or left edge
        if l < -W / 2 - ov or r > W / 2 + 0.01 or t < -H / 2 - ov or b > H / 2 + 0.01:
            issues.append(f"{a} outside the outline")
        over = r > dfx - MOD_W / 2 and l < dfx + MOD_W / 2 and b > my0 and t < my0 + MOD_H
        h, lim = height(comps[a]["fp"]), (BUS_MAX if sa == T else MOD_MAX)
        if over and not a.startswith("CN") and h > lim and (sa == B or cfg.get("head", True)):   # no bus board above a mono-only shield
            issues.append(f"{a} ({h} mm) too tall for the {'bus board' if sa == T else 'sensing module'} zone ({lim} mm) on the {sa} face")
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
    import boards
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(BOARDS)
    for n in names:
        if n in boards.HANDEDITED and "--force" not in sys.argv:   # this script rebuilds the PCB from scratch
            print("hand-edited, skip", n, "-", boards.HANDEDITED[n], "(--force to rebuild anyway)"); continue
        build(n)
