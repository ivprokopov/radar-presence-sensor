#!/usr/bin/env python3
"""Render a KiCad board to PNG: tracks of both layers clearly visible (F.Cu red, B.Cu blue).
Usage: render.py board.kicad_pcb out.png [mode]   mode = both | F | B
"""
import sys, math, pcbnew
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon, FancyBboxPatch
from matplotlib.lines import Line2D
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]; mode = sys.argv[3] if len(sys.argv) > 3 else "both"
bb = b.GetBoardEdgesBoundingBox()
x0, y0, x1, y1 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
S = 0.16  # inch per mm
fig = plt.figure(figsize=((x1-x0+6)*S, (y1-y0+10)*S), dpi=200)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(x0-3, x1+3); ax.set_ylim(y1+3, y0-7); ax.set_aspect("equal"); ax.axis("off")
ax.add_patch(Rectangle((x0, y0), x1-x0, y1-y0, fc="#fbfbf7", ec="#555", lw=1.2, zorder=0))
CF, CB, CS, CSB = "#d42a2a", "#2a62c8", "#8a7a00", "#7a3fa0"
pt2 = lambda w: w * S * 72  # mm -> points
def seg(a, c, w, col, z, alpha=1.0):
    ax.add_line(Line2D([a[0], c[0]], [a[1], c[1]], lw=pt2(w), color=col, solid_capstyle="round", zorder=z, alpha=alpha))
show = {"both": ("F", "B"), "F": ("F",), "B": ("B",)}[mode]
for t in b.GetTracks():
    lay = "F" if t.GetLayer() == pcbnew.F_Cu else "B"
    if lay not in show: continue
    a = (mm(t.GetStart().x), mm(t.GetStart().y)); c = (mm(t.GetEnd().x), mm(t.GetEnd().y))
    seg(a, c, mm(t.GetWidth()), CF if lay == "F" else CB, 3 if lay == "F" else 2, 0.80 if mode == "both" else 0.95)
def draw_shape(g, col, z, lwmin=0.12):
    sh = g.GetShape(); w = max(mm(g.GetWidth()), lwmin)
    if sh == pcbnew.SHAPE_T_SEGMENT:
        seg((mm(g.GetStart().x), mm(g.GetStart().y)), (mm(g.GetEnd().x), mm(g.GetEnd().y)), w, col, z)
    elif sh == pcbnew.SHAPE_T_RECT:
        xa, ya, xb, yb = mm(g.GetStart().x), mm(g.GetStart().y), mm(g.GetEnd().x), mm(g.GetEnd().y)
        ax.add_patch(Rectangle((min(xa, xb), min(ya, yb)), abs(xb-xa), abs(yb-ya), fill=False, ec=col, lw=pt2(w), zorder=z))
    elif sh == pcbnew.SHAPE_T_CIRCLE:
        c = g.GetCenter(); r = mm(g.GetRadius())
        ax.add_patch(Circle((mm(c.x), mm(c.y)), r, fill=False, ec=col, lw=pt2(w), zorder=z))
    elif sh == pcbnew.SHAPE_T_ARC:
        c = g.GetCenter(); r = mm(g.GetRadius()); s = g.GetStart(); e = g.GetEnd(); m = g.GetArcMid()
        a0 = math.atan2(mm(s.y)-mm(c.y), mm(s.x)-mm(c.x)); a1 = math.atan2(mm(e.y)-mm(c.y), mm(e.x)-mm(c.x)); am = math.atan2(mm(m.y)-mm(c.y), mm(m.x)-mm(c.x))
        def norm(a): return (a - a0) % (2*math.pi)
        if norm(am) > norm(a1): a0, a1 = a1, a0
        span = (a1 - a0) % (2*math.pi); n = 24
        pts = [(mm(c.x)+r*math.cos(a0+span*i/n), mm(c.y)+r*math.sin(a0+span*i/n)) for i in range(n+1)]
        ax.add_line(Line2D([p[0] for p in pts], [p[1] for p in pts], lw=pt2(w), color=col, zorder=z))
    elif sh == pcbnew.SHAPE_T_POLY:
        ps = g.GetPolyShape().Outline(0); pts = [(mm(ps.CPoint(i).x), mm(ps.CPoint(i).y)) for i in range(ps.PointCount())]
        ax.add_patch(Polygon(pts, closed=True, fc=col, ec=col, lw=0.3, zorder=z, alpha=0.5))
def draw_text(t, col, z):
    p = t.GetPosition(); h = mm(t.GetTextSize().y)
    ax.text(mm(p.x), mm(p.y), t.GetShownText(), color=col, fontsize=pt2(h)*1.05, rotation=t.GetTextAngleDegrees(),
            ha="center", va="center", zorder=z, family="DejaVu Sans Mono", rotation_mode="anchor")
silk = [(pcbnew.F_SilkS, CS)] + ([(pcbnew.B_SilkS, CSB)] if mode in ("both", "B") else [])
for lay, col in silk:
    for f in b.GetFootprints():
        for g in f.GraphicalItems():
            if g.GetLayer() != lay: continue
            if type(g).__name__ == "FP_SHAPE": draw_shape(g, col, 5)
            elif type(g).__name__ == "FP_TEXT" and g.IsVisible(): draw_text(g, col, 7)
        r = f.Reference()
        if r.GetLayer() == lay and r.IsVisible(): draw_text(r, col, 7)
    for d in b.GetDrawings():
        if d.GetLayer() != lay: continue
        if d.GetClass() == "PCB_SHAPE": draw_shape(d, col, 5, 0.2)
        elif d.GetClass() == "PCB_TEXT": draw_text(d, col, 7)
for f in b.GetFootprints():
    for p in f.Pads():
        c = (mm(p.GetPosition().x), mm(p.GetPosition().y)); sx, sy = mm(p.GetSize().x), mm(p.GetSize().y); d = mm(p.GetDrillSize().x)
        ang = p.GetOrientationDegrees()
        if int(ang) % 180 == 90: sx, sy = sy, sx
        npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        col = "#b0b0b0" if npth else "#c9a227"
        if npth: ax.add_patch(Circle(c, d/2, fc="white", ec="#444", lw=0.8, zorder=8)); continue
        sh = p.GetShape()
        if sh == pcbnew.PAD_SHAPE_CIRCLE: ax.add_patch(Circle(c, sx/2, fc=col, ec="#6b5200", lw=0.4, zorder=8))
        elif sh == pcbnew.PAD_SHAPE_RECT: ax.add_patch(Rectangle((c[0]-sx/2, c[1]-sy/2), sx, sy, fc=col, ec="#6b5200", lw=0.4, zorder=8))
        else:
            r = min(sx, sy)/2 if sh == pcbnew.PAD_SHAPE_OVAL else min(sx, sy)*0.25
            ax.add_patch(FancyBboxPatch((c[0]-sx/2+r, c[1]-sy/2+r), sx-2*r, sy-2*r, boxstyle=f"round,pad={r}", fc=col, ec="#6b5200", lw=0.4, zorder=8))
        ax.add_patch(Circle(c, d/2, fc="white", ec="none", zorder=9))
tb = b.GetTitleBlock()
lab = {"both": "двата слоя: F.Cu (горен) – червено, B.Cu (долен) – синьо", "F": "само F.Cu (горен слой)", "B": "само B.Cu (долен слой), изглед отгоре (през платката)"}[mode]
ax.text(x0, y0-3.6, f"{tb.GetTitle()}  rev {tb.GetRevision()}  –  {lab}", fontsize=9, color="#222", va="center")
ax.text(x0, y0-1.3, f"платка {x1-x0-0.1:.1f} × {y1-y0-0.1:.1f} mm · НН писти и хлабини 0,5 mm · 230 V: 2,0 mm товар (двата слоя), 1,0 mm към PS1 · 230 V – НН ≥ 5 mm", fontsize=6.5, color="#444", va="center")
fig.savefig(out); print("png", out)
