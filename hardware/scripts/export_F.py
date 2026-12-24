"""Gerber (RS-274X, Protel extensions) + Excellon drill (PTH/NPTH separate, mm) + drill maps. Usage: export_F.py board outdir"""
import sys, os, pcbnew
B, OUT = sys.argv[1], os.path.abspath(sys.argv[2])
os.makedirs(OUT, exist_ok=True)
b = pcbnew.LoadBoard(B)
pc = pcbnew.PLOT_CONTROLLER(b); po = pc.GetPlotOptions()
po.SetOutputDirectory(OUT); po.SetPlotFrameRef(False); po.SetUseGerberProtelExtensions(True)
po.SetUseGerberX2format(True); po.SetIncludeGerberNetlistInfo(True); po.SetCreateGerberJobFile(True)
po.SetSubtractMaskFromSilk(True); po.SetUseAuxOrigin(False); po.SetDrillMarksType(pcbnew.DRILL_MARKS_NO_DRILL_SHAPE)
for layer, name in [(pcbnew.F_Cu, "F_Cu"), (pcbnew.B_Cu, "B_Cu"), (pcbnew.F_Mask, "F_Mask"), (pcbnew.B_Mask, "B_Mask"),
                    (pcbnew.F_SilkS, "F_Silkscreen"), (pcbnew.B_SilkS, "B_Silkscreen"), (pcbnew.Edge_Cuts, "Edge_Cuts")]:
    pc.SetLayer(layer); pc.OpenPlotfile(name, pcbnew.PLOT_FORMAT_GERBER, name); pc.PlotLayer()
pc.ClosePlot()
dw = pcbnew.EXCELLON_WRITER(b); dw.SetMapFileFormat(pcbnew.PLOT_FORMAT_GERBER)
dw.SetOptions(False, False, pcbnew.VECTOR2I(0, 0), False); dw.SetFormat(True)
dw.CreateDrillandMapFilesSet(OUT, True, True)
print(sorted(os.listdir(OUT)))
