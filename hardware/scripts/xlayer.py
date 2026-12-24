"""230 V vs LV distance projected through the board (ignores layers): min distance between any mains and LV copper."""
import sys, pcbnew
from shapely.geometry import LineString, Point
mm=pcbnew.ToMM; b=pcbnew.LoadBoard(sys.argv[1]); M={"L_IN","L_F","L_SW","N"}
it=[]
for t in b.GetTracks():
    a=(mm(t.GetStart().x),mm(t.GetStart().y)); c=(mm(t.GetEnd().x),mm(t.GetEnd().y))
    it.append((t.GetNetname() in M, LineString([a,c]).buffer(mm(t.GetWidth())/2), t.GetNetname(), t.GetLayerName()))
for f in b.GetFootprints():
    for p in f.Pads():
        if not p.GetNetname(): continue
        it.append((p.GetNetname() in M, Point(mm(p.GetPosition().x),mm(p.GetPosition().y)).buffer(mm(min(p.GetSize().x,p.GetSize().y))/2), f.GetReference()+"."+p.GetNumber(), "pad"))
best=min((A[1].distance(B[1]),A[2],A[3],B[2],B[3]) for A in it if A[0] for B in it if not B[0] and not B[2].startswith("K1."))
print("min 230V-LV, any layers (excl. K1 own pins):", best)
