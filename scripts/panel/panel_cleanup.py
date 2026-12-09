#!/usr/bin/env python3
"""Post-process a KiKit panel: drop the empty V-cut label texts KiKit leaves on Edge.Cuts
(JLC reads the V-cut lines from Edge.Cuts, a text there would be milled) and refill the zones.
   usage: panel_cleanup.py PANEL.kicad_pcb"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
n = 0
for d in list(b.GetDrawings()):
    if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.Edge_Cuts:
        b.Remove(d); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1])
print('removed %d text(s) from Edge.Cuts' % n)
