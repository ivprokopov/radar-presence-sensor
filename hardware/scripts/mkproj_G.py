"""Write .kicad_pro / .kicad_dru / lib tables for rev G (template: the rev F project file).
Net classes: Default 0.5 mm track / 0.5 mm gap; Mains 2.0 mm track / 2.4 mm gap.
Usage: mkproj_F.py <template.kicad_pro> <outdir> <name>"""
import sys, json, os
src_pro, outdir, name = sys.argv[1:4]
p = json.load(open(src_pro))
p["meta"]["filename"] = name + ".kicad_pro"
ns = p["net_settings"]; base = dict(ns["classes"][0])
def cls(nm, clearance, width, prio):
    c = dict(base); c.update(name=nm, clearance=clearance, track_width=width, via_diameter=1.2, via_drill=0.6, priority=prio)
    return c
ns["classes"] = [cls("Default", 0.5, 0.5, 2147483647), cls("Mains", 2.4, 2.0, 0)]
ns["netclass_patterns"] = [{"netclass": "Mains", "pattern": n} for n in ("L_IN", "L_F", "L_SW", "N")]
d = p["board"]["design_settings"]; r = d["rules"]
# fab limits: track 0.2, gap 0.2, copper-edge 0.5 (milled), ring >= 1.8 x drill (checked by clrF.py)
r.update(min_clearance=0.2, min_track_width=0.2, min_copper_edge_clearance=0.5, min_via_diameter=1.08, min_through_hole_diameter=0.6,
         min_via_annular_width=0.3, min_hole_clearance=0.25, min_hole_to_hole=0.25)
d["track_widths"] = [0.0, 0.5, 1.0, 2.0]
d["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 1.2, "drill": 0.6}]
for k in ("lib_footprint_issues", "lib_footprint_mismatch"): d["rule_severities"][k] = "ignore"
p["board"].get("ipc2581", {}).update(sch_revision="G")
json.dump(p, open(os.path.join(outdir, name + ".kicad_pro"), "w"), indent=2)
open(os.path.join(outdir, name + ".kicad_dru"), "w").write('''(version 1)
# Rev G: low-voltage copper 0.5 mm track / 0.5 mm gap (net class Default); 230 V nets: net class Mains.
# 230 V against every low-voltage net: >= 5 mm (reinforced insulation, 250 V, pollution degree 2, material group IIIb).
(rule "mains_to_low_voltage"
  (condition "A.NetClass == 'Mains' && B.NetClass != 'Mains'")
  (constraint clearance (min 5mm)))
# Different 230 V nets (L - N, L - L'): functional insulation; the terminal blocks themselves have 2.48 mm.
(rule "mains_to_mains"
  (condition "A.NetClass == 'Mains' && B.NetClass == 'Mains'")
  (constraint clearance (min 2.4mm)))
# Inside the Finder 36.11 the pin geometry itself gives 3.65 mm between COM (11) and the coil pins (Finder: basic
# insulation coil - contacts); only copper inside K1's own area may use it.
(rule "relay_coil_to_contacts"
  (condition "A.NetClass == 'Mains' && B.NetClass != 'Mains' && A.insideCourtyard('K1') && B.insideCourtyard('K1')")
  (constraint clearance (min 3.6mm)))
''')
open(os.path.join(outdir, "fp-lib-table"), "w").write('(fp_lib_table\n  (lib (name "Prokopov")(type "KiCad")(uri "${KIPRJMOD}/lib/Prokopov.pretty")(options "")(descr "Prokopov footprints (project copy)"))\n)\n')
open(os.path.join(outdir, "sym-lib-table"), "w").write('(sym_lib_table\n  (lib (name "Prokopov")(type "KiCad")(uri "${KIPRJMOD}/lib/Prokopov.kicad_sym")(options "")(descr "Prokopov library (project copy)"))\n)\n')
print("project written")
