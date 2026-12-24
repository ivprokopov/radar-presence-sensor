#!/usr/bin/env python3
"""Rev G stage 3: silkscreen (top: what must be seen while assembling / wiring; bottom: legend), reference positions.
Usage: finish_F.py <board.kicad_pcb>"""
import sys, pcbnew
from pcbnew import FromMM, VECTOR2I
B = sys.argv[1]
b = pcbnew.LoadBoard(B)
OX = OY = 100.0
P = lambda x, y: VECTOR2I(FromMM(OX + x), FromMM(OY + y))
FP = {f.GetReference(): f for f in b.GetFootprints()}
F, BK = pcbnew.F_SilkS, pcbnew.B_SilkS

def text(s, x, y, size=1.0, layer=F, rot=0, thick=None, just=0):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(thick or max(0.12, size * 0.15)))
    t.SetTextAngleDegrees(rot)
    if just < 0: t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    if just > 0: t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    if layer == BK: t.SetMirrored(True)
    b.Add(t)

def ref(r, x, y, rot=0, size=0.9, visible=True):
    t = FP[r].Reference(); t.SetVisible(visible)
    t.SetPosition(P(x, y)); t.SetTextAngleDegrees(rot)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(0.14))

# PS1 pin names: move inside the module outline (they would fall on the board edge)
for g in FP["PS1"].GraphicalItems():
    if type(g).__name__ == "FP_TEXT" and g.GetText() in ("L", "N", "+", "-"):
        p = g.GetPos0(); g.SetPos0(VECTOR2I(p.x, FromMM(-2.6))); g.SetDrawCoord()
# module body outlines -> F.Fab only (low parts and tracks lie under the socketed modules)
for r in ("U1", "J2"):
    for g in list(FP[r].GraphicalItems()):
        if g.GetLayer() == F and type(g).__name__ == "FP_SHAPE":
            g.SetLayer(pcbnew.F_Fab)

for r, x, y, rot in [("U1", 16.0, 9.6, 0), ("J2", 44.0, 6.0, 0), ("J3", 7.6, 9.2, 90), ("C5", 9.0, 19.6, 0),
                     ("C1", 49.4, 11.0, 90), ("C2", 32.28, 15.4, 0), ("JP1", 59.3, 18.2, 90), ("R1", 38.0, 6.83, 90),
                     ("D2", 29.0, 28.2, 90), ("Q1", 32.0, 35.3, 0), ("R2", 34.6, 24.3, 90), ("R3", 40.4, 28.2, 90),
                     ("J5", 6.4, 34.4, 0), ("K1", 6.3, 40.0, 90), ("F1", 43.1, 48.6, 0), ("PS1", 52.0, 33.0, 0)]:
    ref(r, x, y, rot)
for h in ("H1", "H2", "H3", "H4", "J1", "J4"):
    ref(h, 0, 0, visible=False)

# terminals: top labels between the pad row and the terminal body edge, bottom labels under the pads
for s_, x in (("L'", 10.5), ("N", 15.58), ("N", 21.72), ("L", 26.8)):
    text(s_, x, 50.6, 1.0, thick=0.18)
    text(s_, x, 56.7, 1.0, layer=BK, thick=0.18)
text("OUT", 13.04, 58.9, 0.8, layer=BK); text("IN", 24.26, 58.9, 0.8, layer=BK)
text("230V~", 43.1, 53.6, 1.2, thick=0.2)
text("5V", 55.5, 16.96, 0.8, just=1); text("PS1", 55.5, 19.5, 0.8, just=1)
text("USB: OPEN", 62.4, 18.2, 0.8, rot=90)
# J3 / J5 pin names
for s_, y in (("3V3", 15.7), ("GND", 13.7), ("SCL", 11.7), ("SDA", 9.7)):
    text(s_, 4.9, y, 0.8, layer=BK, just=1)
text("+5V", 5.0, 31.6, 0.8, just=-1); text("GND", 5.0, 27.0, 0.8, just=-1)

# bottom legend (mirrored), free area right of the relay driver and K1
y = 36.8
for s_ in ["PRESENCE SENSOR + RELAY  rev G", "prokopov.eu", "XIAO C3/C5/C6/S3:", "D1 OT2  D2 RX  D3 TX", "D4 SDA  D5 SCL  D10 RELAY",
           "F1: T500mA 250V 5x20", "JP1 OPEN = 5V FROM J5 (USB)", "LOAD MAX 10 A  -  230V~ DANGER"]:
    text(s_, 35.0, y, 0.8, layer=BK, thick=0.13); y += 1.3
pcbnew.SaveBoard(B, b)
print("finished", B)
