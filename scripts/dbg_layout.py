"""Layout of DBG_DF40 (pcb/tool/adapter/DBG_DF40): DF40 debug breakout, H20 pass-through to two 1x10 2.54 mm rows.

usage: python3 scripts/dbg_layout.py [--force]  (rebuilds the board from the schematic: discards manual edits of the PCB;
       DBG_DF40 is in boards.HANDEDITED since its silkscreen was edited by hand, so --force is needed)

Geometry (top view, y down, DF40 centre = C):
  - DS (CN1) on the top face and DP (CN2) on the bottom face at the same X-Y, rotation 0: pad k of one over pad k of the other
    (same arrangement as EMG_DAQ_ADS1292); H20 pins 1..10 on the +y row, 11..20 on the -y row;
  - J1 (H20 1..10) on y = +7.62, J2 (H20 11..20) on y = -7.62 (rows 15.24 mm apart, fits a breadboard), from x = +18 mm:
    beyond the CTRL / EMG outlines, so the board can sit in-line in a stack with the headers outside it;
  - each connector fans out on its own copper layer (DS on F.Cu, DP on B.Cu) straight to the header pads, no vias:
    a pad drops to its lane (the leftmost pad takes the outermost lane), runs along x, then drops onto its header pad
    (45-degree chamfers: 0.3 mm at the connector, 1.0 mm at the header);
  - 2-layer 1.6 mm, 0.2 mm tracks, 0.15 mm clearance; H20 names on the front silkscreen, B20 names on the back.
"""
import json
import os
import re
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ctrl_layout as cl   # netlist(), load_fp()
import flex_layout as fl   # mm, V, text helpers
from boards import H20, B20, TPCB
from kicad_gen import pcb_header

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(REPO, "pcb", "tool", "adapter", "DBG_DF40")
NAME = "DBG_DF40"
REV = "1.0"
mm, V = fl.mm, fl.V
CX, CY = 20.0, 26.0              # DF40 centre on the page
HX0 = 18.0                       # first header column, from the DF40 centre
HY = 7.62                        # header rows at +-HY
LANE0, LANE_P = 2.4, 0.35        # first lane (from the DF40 centre) and lane pitch
TW = 0.2                         # track width
X_MIN, X_MAX = -5.0, HX0 + 9 * 2.54 + 2.5
Y_HALF = HY + 2.2


def P(x, y):
    return V(CX + x, CY + y)


def chamfer(pts, sizes):
    """45-degree chamfer of each inner corner of a right-angled path; sizes[i] for corner i+1 (capped at half of each leg)"""
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[i + 1]
        l1 = abs(bx - ax) + abs(by - ay); l2 = abs(cx - bx) + abs(cy - by)
        c = min(sizes[i - 1], l1 / 2, l2 / 2)
        u1 = ((bx - ax) / l1, (by - ay) / l1); u2 = ((cx - bx) / l2, (cy - by) / l2)
        out += [(bx - u1[0] * c, by - u1[1] * c), (bx + u2[0] * c, by + u2[1] * c)]
    return out + [pts[-1]]


def track(board, net, layer, pts):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a)); t.SetEnd(P(*b)); t.SetWidth(mm(TW)); t.SetLayer(layer); t.SetNet(net)
        board.Add(t)


def label(board, t, x, y, layer, size=0.7, rot=90, mirror=False):
    x_ = pcbnew.PCB_TEXT(board)
    x_.SetText(t); x_.SetPosition(P(x, y)); x_.SetLayer(layer)
    x_.SetTextSize(V(size, size)); x_.SetTextThickness(mm(0.12))
    x_.SetTextAngleDegrees(rot)
    if mirror: x_.SetMirrored(True)
    board.Add(x_)


def main():
    from boards import HANDEDITED
    if NAME in HANDEDITED and "--force" not in sys.argv:
        raise SystemExit(f"{NAME} is hand-edited ({HANDEDITED[NAME]}): not rebuilt (--force to rebuild anyway)")
    sch = os.path.join(D, NAME + ".kicad_sch"); pcbf = os.path.join(D, NAME + ".kicad_pcb")
    comps, pads = cl.netlist(sch)
    open(pcbf, "w").write(pcb_header(TPCB, NAME))   # fresh board from the template header: the layout is fully scripted
    board = pcbnew.LoadBoard(pcbf)

    # rules: 2-layer 1.6 mm
    ds = board.GetDesignSettings()
    board.SetCopperLayerCount(2)
    ds.SetBoardThickness(mm(1.6))
    ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(0.15)
    ds.m_MinSilkTextHeight = mm(0.5)
    dflt = ds.m_NetSettings.GetDefaultNetclass()
    dflt.SetTrackWidth(mm(TW)); dflt.SetClearance(mm(0.15))

    nets = {}
    def net(n):
        if n not in nets:
            ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); nets[n] = ni
        return nets[n]

    fps = {}
    for ref, c in comps.items():
        fp = cl.load_fp(c["fp"])
        fp.SetReference(ref); fp.SetValue(c["val"]); fp.Value().SetVisible(False)
        fp.Reference().SetTextSize(V(0.6, 0.6)); fp.Reference().SetTextThickness(mm(0.1))
        lib, fname = c["fp"].split(":")
        fp.SetFPID(pcbnew.LIB_ID(lib, fname))
        fp.SetPath(pcbnew.KIID_PATH("/" + c["ts"]))
        fp.SetSheetname(NAME); fp.SetSheetfile(NAME + ".kicad_sch")
        for fld in fp.GetFields():
            if fld.GetName() == "Datasheet": fld.SetText("" if c["ds"] == "~" else c["ds"])
            if fld.GetName() == "Description": fld.SetText(c["desc"])
        if c["lcsc"]:
            fld = pcbnew.PCB_FIELD(fp, fp.GetNextFieldOrdinal(), "LCSC"); fld.SetText(c["lcsc"]); fld.SetVisible(False)
            fld.SetLayer(pcbnew.F_Fab); fp.Add(fld)
        board.Add(fp); fps[ref] = fp
        for p in fp.Pads():
            n = pads.get((ref, p.GetNumber()))
            if n: p.SetNet(net(n))
        if ref.startswith("J"):   # hand-soldered rows: out of the BOM and the placement file
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.Reference().SetVisible(False)   # four parts, the silkscreen carries the pin names instead

    ds_, dp_ = fps["CN1"], fps["CN2"]
    ds_.SetPosition(P(0, 0)); ds_.SetOrientationDegrees(0)
    def padxy(fp, n):
        p = [q for q in fp.Pads() if q.GetNumber() == str(n)][0].GetPosition()
        return round(pcbnew.ToMM(p.x) - CX, 3), round(pcbnew.ToMM(p.y) - CY, 3)
    def aligned():   # pad k of the DP under pad k of the DS
        return all(abs(padxy(ds_, k)[0] - padxy(dp_, k)[0]) < 0.01 and padxy(ds_, k)[1] * padxy(dp_, k)[1] > 0 for k in range(1, 21))
    dp_.SetPosition(P(0, 0)); dp_.Flip(P(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for rot in (0, 180, 90, 270):
        dp_.SetOrientationDegrees(rot)
        if aligned(): break
    else:
        raise SystemExit("DS/DP pads not aligned in any rotation")
    assert padxy(ds_, 1)[1] > 0 and padxy(ds_, 1)[0] > padxy(ds_, 10)[0], "expected H20 1..10 on the +y row, pin 1 on the right"

    # headers: J1 = H20 1..10 on +HY (pin 10 at the first column), J2 = H20 11..20 on -HY (pin 11 at the first column)
    def hx(j1, k):
        return HX0 + ((10 - k) if j1 else (k - 1)) * 2.54
    for ref, y, j1 in (("J1", HY, True), ("J2", -HY, False)):
        fp = fps[ref]; fp.SetPosition(P(hx(j1, 1), y))
        for rot in (90, -90, 270, 0, 180):
            fp.SetOrientationDegrees(rot)
            if all(abs(padxy(fp, k)[0] - hx(j1, k)) < 0.01 and abs(padxy(fp, k)[1] - y) < 0.01 for k in range(1, 11)): break
        else:
            raise SystemExit(f"{ref}: no rotation gives the wanted pad order")

    # fan-out: DS on F.Cu, DP on B.Cu, same paths
    for fp, layer in ((ds_, pcbnew.F_Cu), (dp_, pcbnew.B_Cu)):
        for k in range(1, 21):
            px, py = padxy(fp, k)
            n = [q for q in fp.Pads() if q.GetNumber() == str(k)][0].GetNet()
            if k <= 10:
                lane = LANE0 + (k - 1) * LANE_P; hy = HY; x_h = hx(True, k)
            else:
                m = k - 10; lane = -(LANE0 + (10 - m) * LANE_P); hy = -HY; x_h = hx(False, m)
            track(board, n, layer, chamfer([(px, py), (px, lane), (x_h, lane), (x_h, hy)], (0.3, 1.0)))

    # GND pour on both faces: joins H20 GND pins 8 and 16 (through the header pads) and fills the free area
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(net("GND"))
        z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.3))
        o = z.Outline(); o.NewOutline()
        for x, y in ((X_MIN, -Y_HALF), (X_MAX, -Y_HALF), (X_MAX, Y_HALF), (X_MIN, Y_HALF)):
            q = P(x, y); o.Append(q.x, q.y)
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    # outline, rounded corners
    r = pcbnew.PCB_SHAPE(board); r.SetShape(pcbnew.SHAPE_T_RECTANGLE)
    r.SetStart(P(X_MIN, -Y_HALF)); r.SetEnd(P(X_MAX, Y_HALF)); r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(mm(0.1))
    r.SetCornerRadius(mm(1.0)); board.Add(r)

    # silkscreen: H20 names on the front, B20 names on the back, next to each header pad (between the rows)
    for k in range(1, 21):
        j1 = k <= 10; x = hx(j1, k if j1 else k - 10); y = (HY - 3.9) if j1 else -(HY - 3.9)
        label(board, H20[k - 1], x, y, pcbnew.F_SilkS)
        label(board, B20[k - 1], x, y, pcbnew.B_SilkS, mirror=True)
    label(board, f"DBG_DF40 v{REV}", 6.5, -HY - 0.4, pcbnew.F_SilkS, size=1.0, rot=0)
    label(board, "H20  DS top / DP bottom", 6.5, -HY + 1.1, pcbnew.F_SilkS, size=0.7, rot=0)
    label(board, "ClvHd  by adev 12/26", 6.5, HY + 0.4, pcbnew.F_SilkS, size=0.7, rot=0)
    label(board, f"DBG_DF40 v{REV}", 6.5, -HY - 0.4, pcbnew.B_SilkS, size=1.0, rot=0, mirror=True)
    label(board, "B20 names (under a bus board)", 6.5, HY + 0.4, pcbnew.B_SilkS, size=0.7, rot=0, mirror=True)

    # page and title block (the CleverHand drawing sheet is embedded after saving)
    tb = board.GetTitleBlock()
    tb.SetTitle("DBG_DF40 debug"); tb.SetRevision(REV); tb.SetCompany("Aightech"); tb.SetDate("2026-12-22")
    board.Save(pcbf)
    embed_sheet(pcbf)
    print("placed", sorted(fps), "board %.1f x %.1f mm" % (X_MAX - X_MIN, 2 * Y_HALF))


def embed_sheet(pcbf):
    """copy the CleverHand drawing sheet (embedded file) from EMG_DAQ_ADS1292 and point the project at it"""
    src = open(os.path.join(REPO, "pcb", "hmi", "submodule", "sensor", "EMG_DAQ_ADS1292", "EMG_DAQ_ADS1292.kicad_pcb")).read()
    i = src.index("\n\t(embedded_files"); depth = 0; j = i + 1
    while True:
        c = src[j]
        if c == "(": depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0: break
        j += 1
    block = src[i:j + 1]
    s = open(pcbf).read()
    if "(embedded_files" not in s:
        k = s.rstrip().rfind(")")
        s = s[:k].rstrip("\n") + block + "\n)\n"
    s = re.sub(r'\(paper "[^"]*"[^)]*\)', '(paper "User" 110 80)', s, count=1)
    # the template's 4-layer stackup survives SetCopperLayerCount(2): replace it with a 2-layer 1.6 mm one
    i = s.index("(stackup"); depth = 0; j = i
    while True:
        if s[j] == "(": depth += 1
        elif s[j] == ")":
            depth -= 1
            if depth == 0: break
        j += 1
    st = ('(stackup\n\t\t\t(layer "F.SilkS"\n\t\t\t\t(type "Top Silk Screen")\n\t\t\t)\n\t\t\t(layer "F.Paste"\n\t\t\t\t(type "Top Solder Paste")\n\t\t\t)\n'
          '\t\t\t(layer "F.Mask"\n\t\t\t\t(type "Top Solder Mask")\n\t\t\t\t(thickness 0.01)\n\t\t\t)\n'
          '\t\t\t(layer "F.Cu"\n\t\t\t\t(type "copper")\n\t\t\t\t(thickness 0.035)\n\t\t\t)\n'
          '\t\t\t(layer "dielectric 1"\n\t\t\t\t(type "core")\n\t\t\t\t(thickness 1.51)\n\t\t\t\t(material "FR4")\n\t\t\t\t(epsilon_r 4.5)\n\t\t\t\t(loss_tangent 0.02)\n\t\t\t)\n'
          '\t\t\t(layer "B.Cu"\n\t\t\t\t(type "copper")\n\t\t\t\t(thickness 0.035)\n\t\t\t)\n'
          '\t\t\t(layer "B.Mask"\n\t\t\t\t(type "Bottom Solder Mask")\n\t\t\t\t(thickness 0.01)\n\t\t\t)\n'
          '\t\t\t(layer "B.Paste"\n\t\t\t\t(type "Bottom Solder Paste")\n\t\t\t)\n\t\t\t(layer "B.SilkS"\n\t\t\t\t(type "Bottom Silk Screen")\n\t\t\t)\n'
          '\t\t\t(copper_finish "None")\n\t\t\t(dielectric_constraints no)\n\t\t)')
    s = s[:i] + st + s[j + 1:]
    open(pcbf, "w").write(s)
    pro = pcbf[:-len(".kicad_pcb")] + ".kicad_pro"
    j_ = json.load(open(pro))
    j_.setdefault("pcbnew", {}).setdefault("page_layout_descr_file", "")
    j_["pcbnew"]["page_layout_descr_file"] = "kicad-embed://DrawingSheet.kicad_wks"
    json.dump(j_, open(pro, "w"), indent=2)


if __name__ == "__main__":
    main()
