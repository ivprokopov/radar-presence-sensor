"""Compare schematic netlist (kicad-cli export) with the pad nets of the board."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sx import parse, find
import pcbnew
nl = parse(open(sys.argv[1]).read())
sch = {}
for net in find(find(nl,'nets')[0],'net'):
    name = [i for i in net if isinstance(i,list) and i[0]=='name'][0][1].lstrip('/')
    for nd in find(net,'node'):
        ref=[i for i in nd if i[0]=='ref'][0][1]; pin=[i for i in nd if i[0]=='pin'][0][1]
        sch[(ref,pin)] = name
comp = {}
for c in find(find(nl,'components')[0],'comp'):
    ref=find(c,'ref')[0][1]; comp[ref]=(find(c,'value')[0][1], find(c,'footprint')[0][1] if find(c,'footprint') else '')
b = pcbnew.LoadBoard(sys.argv[2]); pcb={}; pfp={}
for f in b.GetFootprints():
    pfp[f.GetReference()]=(f.GetValue(), f.GetFPID().GetUniStringLibId())
    for p in f.Pads():
        if p.GetNumber(): pcb[(f.GetReference(),p.GetNumber())]=p.GetNetname()
bad=0
for k in sorted(set(sch)|set(pcb)):
    a=sch.get(k); c=pcb.get(k)
    an = '' if (a is None or a.startswith('unconnected-')) else a
    if an != (c or ''): print("MISMATCH",k,"sch:",a,"pcb:",c); bad+=1
for r in sorted(set(comp)|set(pfp)):
    if comp.get(r)!=pfp.get(r): print("COMP DIFF",r,comp.get(r),pfp.get(r)); bad+=1
print(f"compared {len(set(sch)|set(pcb))} pins, {len(set(comp)|set(pfp))} components, nets in schematic: {len(set(sch.values()))}; differences: {bad}")
