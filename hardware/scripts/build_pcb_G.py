#!/usr/bin/env python3
"""Presence sensor rev G - stage 1: outline, footprints, all copper, keep-outs (KiCad 7 pcbnew API).

Rules of rev F (user requirements):
  * every track 2.0 mm wide, every gap >= 2.0 mm (230 V - LV >= 5.0 mm, L - N >= 2.4 mm, inside K1 COM - coil 3.6 mm);
  * ring rule pad >= 1.8 x drill; copper - milled edge >= 0.5 mm;
  * four M3 holes in the corners, free for a screwdriver (no part body over the head);
  * no varistor; glass fuse 5x20 in a PTF/15B base.
Plan coordinates in mm, origin = top-left board corner; KiCad position = plan + (OX, OY).
Usage: build_pcb_F.py <out.kicad_pcb> <uuid-map.json> <Prokopov.pretty>"""
import sys, json, math, pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
from placeG import *

OUT, UUIDS, PL = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
OX, OY = 100.0, 100.0
KL = "/usr/share/kicad/footprints/"
def P(x, y): return VECTOR2I(FromMM(OX + x), FromMM(OY + y))

board = pcbnew.BOARD()
tb = board.GetTitleBlock()
tb.SetTitle("PROKOPOV Presence Sensor + Relay"); tb.SetDate("2026-11-23"); tb.SetRevision("G"); tb.SetCompany("prokopov.eu")
tb.SetComment(0, f"{W:g} x {H:g} mm, 2 layers, 1.6 mm FR-4, 35 um Cu, THT; LV tracks/gaps 0.5 mm; 230 V - LV >= 5 mm, L - N >= 2.4 mm")
board.GetDesignSettings().SetBoardThickness(FromMM(1.6))

NETS = {}
def net(name):
    if name not in NETS:
        ni = pcbnew.NETINFO_ITEM(board, name); board.Add(ni); NETS[name] = ni
    return NETS[name]
for n in ["+3V3_MCU", "+5V_PS1", "+5V_PSU", "GND", "L_F", "L_IN", "L_SW", "N", "RAD_OUT", "RAD_RX",
          "RAD_TX", "RELAY", "RLY_B", "RLY_C", "SCL", "SDA"]:
    net(n)

FPS = {}
def place(lib, name, nick, ref, value, x, y, rot, nets):
    fp = pcbnew.FootprintLoad(lib, name)
    assert fp is not None, (lib, name)
    fp.SetFPID(pcbnew.LIB_ID(nick, name))
    fp.SetReference(ref); fp.SetValue(value)
    fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(rot)
    if ref in UUIDS: fp.SetPath(pcbnew.KIID_PATH("/" + UUIDS[ref]))
    board.Add(fp)
    for p in fp.Pads():
        if p.GetNumber() in nets: p.SetNet(net(nets[p.GetNumber()]))
    FPS[ref] = fp
    return fp

def pad(ref, num):
    for p in FPS[ref].Pads():
        if p.GetNumber() == num:
            return (round(ToMM(p.GetPosition().x) - OX, 4), round(ToMM(p.GetPosition().y) - OY, 4))
    raise KeyError((ref, num))

TRIM = 0.5     # LV tracks end 0.5 mm before the pad centre (toward the track): at the pin the 2 mm track is then not wider
               # than the pad itself, so the gap to the neighbouring pins is the part's own pin-to-pin gap
def track(netname, layers, pts, w=2.0, trim=False):
    ends_pad = (isinstance(pts[0][0], str), isinstance(pts[-1][0], str))
    pts = [pad(*p) if isinstance(p[0], str) else p for p in pts]
    if trim:
        def cut(a, c):
            L = math.hypot(c[0] - a[0], c[1] - a[1])
            return a if L <= TRIM + 0.3 else (a[0] + (c[0] - a[0]) * TRIM / L, a[1] + (c[1] - a[1]) * TRIM / L)
        if ends_pad[0]: pts[0] = cut(pts[0], pts[1])
        if ends_pad[1]: pts[-1] = cut(pts[-1], pts[-2])
    for layer in layers:
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(P(*a)); t.SetEnd(P(*b)); t.SetWidth(FromMM(w))
            t.SetLayer(pcbnew.F_Cu if layer == "F" else pcbnew.B_Cu); t.SetNet(net(netname)); t.SetLocked(True)
            board.Add(t)

def keepout(name, pts, layers=("F", "B")):
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetZoneName(name)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for l in layers: ls.AddLayer(pcbnew.F_Cu if l == "F" else pcbnew.B_Cu)
    z.SetLayerSet(ls)
    o = z.Outline(); o.NewOutline()
    for x, y in pts:
        q = P(x, y); o.Append(q.x, q.y)
    board.Add(z)

def circle_pts(cx, cy, r, n=24):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

# ---------------------------------------------------------------- outline
e = pcbnew.PCB_SHAPE(board); e.SetShape(pcbnew.SHAPE_T_RECT)
e.SetStart(P(0, 0)); e.SetEnd(P(W, H)); e.SetLayer(pcbnew.Edge_Cuts); e.SetWidth(FromMM(0.1)); board.Add(e)

# ---------------------------------------------------------------- footprints
TB = "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
RAX = "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
CP5 = "CP_Radial_D5.0mm_P2.50mm"
DO41 = "D_DO-41_SOD81_P7.62mm_Horizontal"
LIBS = {
    "TB": (KL + "TerminalBlock_Phoenix.pretty", TB, "TerminalBlock_Phoenix"),
    "K": (KL + "Relay_THT.pretty", "Relay_SPDT_Finder_36.11", "Relay_THT"),
    "F": (PL, "Fuseholder_5x20mm_PTF15B_P22.6mm", "Prokopov"),
    "PS": (PL, "AD3W-HT_Horizontal", "Prokopov"),
    "RAD": (PL, "HMMD_Radar_Socketed", "Prokopov"),
    "XIAO": (PL, "XIAO_Socketed", "Prokopov"),
    "JST": (PL, "JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical_Pad1.4mm", "Prokopov"),
    "CP": (KL + "Capacitor_THT.pretty", CP5, "Capacitor_THT"),
    "CD": (KL + "Capacitor_THT.pretty", "C_Disc_D5.0mm_W2.5mm_P5.00mm", "Capacitor_THT"),
    "WIRE": (KL + "Connector_Wire.pretty", "SolderWire-0.5sqmm_1x02_P4.6mm_D0.9mm_OD2.1mm", "Connector_Wire"),
    "DO41": (KL + "Diode_THT.pretty", DO41, "Diode_THT"),
    "TO92": (KL + "Package_TO_SOT_THT.pretty", "TO-92_Inline_Wide", "Package_TO_SOT_THT"),
    "R": (KL + "Resistor_THT.pretty", RAX, "Resistor_THT"),
    "MH": (PL, "MountingHole_3.2mm_M3_Compact", "Prokopov"),
    "JP": (PL, "PinHeader_1x02_P2.54mm_Vertical_Pad1.8", "Prokopov"),
}
for ref, (kind, value, x, y, rot, nets) in PARTS.items():
    lib, name, nick = LIBS[kind]
    place(lib, name, nick, ref, value, x, y, rot, nets)

# ---------------------------------------------------------------- copper (hand-placed, locked)
LAY = {"F": ("F",), "B": ("B",), "FB": ("F", "B")}
for netname, lay, w, pts in MAINS:
    track(netname, LAY[lay], pts, w=w)
for netname, lay, pts in LV:
    track(netname, LAY[lay], pts, w=LV_W)
for netname, (x, y) in LV_VIAS:
    v = pcbnew.PCB_VIA(board); v.SetPosition(P(x, y)); v.SetWidth(FromMM(1.2)); v.SetDrill(FromMM(0.6))
    v.SetNet(net(netname)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); board.Add(v)

# ---------------------------------------------------------------- keep-outs
ps = FPS["PS1"].GetBoundingBox(False, False)
x0, y0, x1, y1 = ToMM(ps.GetLeft()) - OX, ToMM(ps.GetTop()) - OY, ToMM(ps.GetRight()) - OX, ToMM(ps.GetBottom()) - OY
x1 = PARTS["PS1"][2] - 2.2                 # the pin strip of PS1 stays reachable on top (pins are at the body edge)
keepout("PS1_KEEPOUT_F", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layers=("F",))     # no top copper under the AC/DC module
for h in ("H1", "H2", "H3", "H4"):
    c = FPS[h].GetPosition(); keepout("MH_" + h, circle_pts(ToMM(c.x) - OX, ToMM(c.y) - OY, HOLE_KEEP, 24))

pcbnew.SaveBoard(OUT, board)
print("saved", OUT, f"{W} x {H}")
