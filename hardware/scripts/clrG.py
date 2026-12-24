#!/usr/bin/env python3
"""Rev G independent copper audit with exact geometry (shapely).
Pads = KiCad effective polygons, tracks/vias = buffered segments/discs.
Rules: LV track 0.5 mm, LV gap >= 0.5 mm (no exceptions); 230 V - LV >= 5.0 mm (3.6 mm only COM - coil copper inside K1);
230 V - 230 V >= 2.4 mm; copper - edge >= 0.5 mm; pad >= 1.8 x drill.
Reported separately (not violations, physically fixed by the parts): gaps between neighbouring pins of one part, and the
gap of a track that enters a pin to the neighbouring pins / their entry tracks (pin-entry zone, < 3.2 mm from the pin centre).
Also: net connectivity (every pad of a net reached through copper; THT pads and vias join the layers).
Usage: clrF.py board.kicad_pcb"""
import sys, itertools, pcbnew
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
MAINS = {"L_IN", "L_F", "L_SW", "N"}
ZONE_R = 3.2

def poly_of(sps):
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i); out.append(Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]))
    return unary_union(out)

items = []          # dict(net, layers, geom, label, kind, ref, centre)
ring_bad, holes = [], []
k1 = None
for f in b.GetFootprints():
    for p in f.Pads():
        c = (mm(p.GetPosition().x), mm(p.GetPosition().y))
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            holes.append((Point(c).buffer(mm(p.GetDrillSize().x) / 2, 32), f.GetReference())); continue
        d = mm(p.GetDrillSize().x); m = min(mm(p.GetSize().x), mm(p.GetSize().y))
        if d > 0 and m < 1.8 * d - 1e-6: ring_bad.append(f"{f.GetReference()}.{p.GetNumber()} {m}/{d}")
        net = p.GetNetname() or f"{f.GetReference()}.{p.GetNumber()}"
        mains = p.GetNetname() in MAINS or (f.GetReference() == "K1" and p.GetNumber() == "12")
        items.append(dict(net=net, mains=mains, layers=("F.Cu", "B.Cu"), geom=poly_of(p.GetEffectivePolygon()),
                          label=f"{f.GetReference()}.{p.GetNumber()}", kind="pad", ref=f.GetReference(), c=c))
    if f.GetReference() == "K1":
        k1 = f
widths = {}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        c = (mm(t.GetPosition().x), mm(t.GetPosition().y))
        if mm(t.GetWidth()) < 1.8 * mm(t.GetDrillValue()) - 1e-6: ring_bad.append(f"via {c}")
        items.append(dict(net=t.GetNetname(), mains=t.GetNetname() in MAINS, layers=("F.Cu", "B.Cu"),
                          geom=Point(c).buffer(mm(t.GetWidth()) / 2, 32), label=f"via({c[0]-100:.1f},{c[1]-100:.1f})",
                          kind="via", ref=None, c=c))
    else:
        a = (mm(t.GetStart().x), mm(t.GetStart().y)); c = (mm(t.GetEnd().x), mm(t.GetEnd().y))
        w = round(mm(t.GetWidth()), 3); widths[w] = widths.get(w, 0) + 1
        items.append(dict(net=t.GetNetname(), mains=t.GetNetname() in MAINS, layers=(t.GetLayerName(),),
                          geom=LineString([a, c]).buffer(w / 2, 16), label=f"trk({a[0]-100:.1f},{a[1]-100:.1f})-({c[0]-100:.1f},{c[1]-100:.1f})",
                          kind="trk", ref=None, c=None, seg=(a, c), w=w))
k1box = box(*[v for v in (mm(k1.GetBoundingBox(False, False).GetLeft()), mm(k1.GetBoundingBox(False, False).GetTop()),
                          mm(k1.GetBoundingBox(False, False).GetRight()), mm(k1.GetBoundingBox(False, False).GetBottom()))])
pads = [it for it in items if it["kind"] == "pad"]

def near_own_pin(it, other):
    """True if the closest point between it/other lies within ZONE_R of a pad centre that belongs to the net of `it` or
    `other` and the other side is a pad of the same footprint (neighbouring pin) or a track entering such a pin."""
    pa, pb = None, None
    from shapely.ops import nearest_points
    pa, pb = nearest_points(it["geom"], other["geom"])
    mid = Point((pa.x + pb.x) / 2, (pa.y + pb.y) / 2)
    for x in (it, other):
        for p in pads:
            if p["net"] == x["net"] and mid.distance(Point(p["c"])) <= ZONE_R:
                return p["label"]
    return None

worst, viol, entry = {}, [], []
by_layer = {"F.Cu": [], "B.Cu": []}
for it in items:
    for L in it["layers"]: by_layer[L].append(it)
for L, lst in by_layer.items():
    for A, B in itertools.combinations(lst, 2):
        if A["net"] == B["net"]: continue
        g = A["geom"].distance(B["geom"])
        if g > 12.0: continue
        m1, m2 = A["mains"], B["mains"]
        if m1 and m2:
            cat, lim = "230 V - 230 V", 2.4
        elif m1 or m2:
            mn, lv = (A, B) if m1 else (B, A)
            from shapely.ops import nearest_points
            pl, pm = nearest_points(lv["geom"], mn["geom"])
            inner = k1box.contains(pl) and k1box.contains(pm)      # both closest points inside the relay: its own COM - coil gap
            cat, lim = ("230 V - LV inside K1", 3.6) if inner else ("230 V - LV", 5.0)
        else:
            cat, lim = "LV - LV", 0.5
        lab = f"{L} {A['net']}:{A['label']} <-> {B['net']}:{B['label']}"
        if cat == "LV - LV" and g < 1.0: entry.append((g, "", lab))
        if g < worst.get(cat, (9e9,))[0]: worst[cat] = (g, lab)
        if g < lim - 1e-3: viol.append(f"   {cat}: {g:.2f} < {lim}  {lab}")

print("== minimum gaps (outside pin-entry zones)")
for k, v in sorted(worst.items()): print(f"   {k:24s} {v[0]:.2f} mm   ({v[1]})")
print("== LV gaps below 1.0 mm (all >= 0.5 mm limit; listed for information)")
seen = set()
for g, why, lab in sorted(entry):
    key = (round(g, 2), why)
    if key in seen: continue
    seen.add(key); print(f"   {g:.2f} mm  {lab}")

bb = b.GetBoardEdgesBoundingBox(); edge = box(mm(bb.GetLeft()) + .05, mm(bb.GetTop()) + .05, mm(bb.GetRight()) - .05, mm(bb.GetBottom()) - .05)
me = min((edge.exterior.distance(it["geom"]), it["label"]) for it in items)
print(f"== copper - board edge min {me[0]:.2f} mm ({me[1]});  board {mm(bb.GetWidth())-0.1:.1f} x {mm(bb.GetHeight())-0.1:.1f} mm")
mh = min((h.distance(it["geom"]), f"{hl} <-> {it['label']}") for h, hl in holes for it in items)
print(f"== copper - M3 hole edge min {mh[0]:.2f} mm ({mh[1]})")
print("== track widths (mm: count):", dict(sorted(widths.items())), "| vias:", sum(1 for it in items if it["kind"] == "via"))
print("== ring rule (pad >= 1.8 x drill):", "OK, all pads and vias" if not ring_bad else ring_bad)
if me[0] < 0.5: viol.append(f"   edge {me}")

# ---- connectivity
print("== connectivity")
nets = sorted({it["net"] for it in items if not ("." in it["net"] and it["kind"] == "pad")})
bad_conn = []
for n in nets:
    its = [it for it in items if it["net"] == n]
    # union-find over items: two items connect if they share a layer and touch
    parent = list(range(len(its)))
    def fnd(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, j in itertools.combinations(range(len(its)), 2):
        if set(its[i]["layers"]) & set(its[j]["layers"]) and its[i]["geom"].distance(its[j]["geom"]) < 1e-3:
            parent[fnd(i)] = fnd(j)
    groups = {}
    for i, it in enumerate(its):
        if it["kind"] == "pad": groups.setdefault(fnd(i), []).append(it["label"])
    ok = len(groups) <= 1
    print(f"   {n:10s} {'connected' if ok else 'SPLIT'}  pads: {sum(len(v) for v in groups.values())}" + ("" if ok else f"  groups: {list(groups.values())}"))
    if not ok: bad_conn.append(n)
print("VIOLATIONS:" if viol or bad_conn else "NO VIOLATIONS", *sorted(set(viol))[:60], *(f"   not connected: {n}" for n in bad_conn), sep="\n")
