#!/bin/bash
# full rev G build (KiCad 7.0.x pcbnew Python API): project, board, silkscreen, checks, outputs
# library A_radar_top/lib and schematic are taken from rev F unchanged (schematic: revision + note 10 only)
set -e
S=$(dirname "$0"); D=${1:-A_radar_top}; F=${2:-../presence-sensor-revF/A_radar_top}
python3 $S/mkproj_G.py $F/presence-sensor-A.kicad_pro $D presence-sensor-A
python3 $S/build_pcb_G.py $D/presence-sensor-A.kicad_pcb $S/uu_F.json $D/lib/Prokopov.pretty
python3 $S/finish_G.py $D/presence-sensor-A.kicad_pcb
python3 $S/clrG.py $D/presence-sensor-A.kicad_pcb
python3 $S/xlayer.py $D/presence-sensor-A.kicad_pcb
python3 $S/export_F.py $D/presence-sensor-A.kicad_pcb $D/gerbers
