"""Rev G placement and hand routing (plan coordinates, mm, origin = top-left board corner).
Imported by build_pcb_G.py, finish_G.py and the audit.

Rules of rev G:
  * low-voltage (LV) copper: every track 0.5 mm, every gap >= 0.5 mm;
  * 230 V copper is NOT reduced: load path L -> COM, NO -> L', N - N 2.0 mm on both layers (10 A),
    230 V branch to the AC/DC module (< 0.1 A, after/before the T500mA fuse) 1.0 mm;
    230 V - LV >= 5.0 mm (3.6 mm only COM - coil inside K1), 230 V - 230 V >= 2.4 mm;
  * copper - milled edge >= 0.5 mm, pad >= 1.8 x drill, four M3 holes in the corners."""
W, H = 63.5, 60.0
HOLE_KEEP = 3.5                     # copper keep-out radius around the M3 holes (head / stand-off 6 mm + margin)
LV_W = 0.5                          # every low-voltage track
MAINS_LOAD_W = 2.0                  # 10 A path, both layers
MAINS_BRANCH_W = 1.0                # AD3W-HT branch
# ref: (lib kind, value, x, y, rotation, {pad: net})
PARTS = {
    # ---- 230 V (same topology as rev F)
    "K1":  ("K", "Finder 36.11.9.005.4011", 10.5, 32.0, 0, {"A1": "+5V_PSU", "A2": "RLY_C", "11": "L_IN", "14": "L_SW"}),
    "J4":  ("TB", "230VAC OUT L'/N", 10.5, 53.7, 0, {"1": "L_SW", "2": "N"}),
    "J1":  ("TB", "230VAC IN N/L", 21.72, 53.7, 0, {"1": "N", "2": "L_IN"}),
    "F1":  ("F", "T500mA 250V 5x20 in PTF/15B", 31.8, 51.4, 0, {"1": "L_IN", "2": "L_F"}),
    "PS1": ("PS", "AD3W-HT 5V 0.7A", 61.2, 44.4, 90, {"1": "L_F", "2": "N", "3": "+5V_PS1", "4": "GND"}),
    # ---- modules (on female headers)
    "U1":  ("XIAO", "XIAO ESP32-C3/C5/C6/S3", 11.0, 2.4, 0,
            {"5V": "+5V_PSU", "GND": "GND", "3V3": "+3V3_MCU", "D1": "RAD_OUT", "D2": "RAD_RX", "D3": "RAD_TX",
             "D4": "SDA", "D5": "SCL", "D10": "RELAY"}),
    "J2":  ("RAD", "Waveshare HMMD", 32.0, 13.18, 270, {"1": "+3V3_MCU", "2": "GND", "3": "RAD_TX", "4": "RAD_RX", "5": "RAD_OUT"}),
    # ---- low voltage
    "J3":  ("JST", "I2C (Gravity PH2.0)", 2.9, 15.7, 90, {"1": "+3V3_MCU", "2": "GND", "3": "SCL", "4": "SDA"}),
    "C5":  ("CP", "10uF 16V", 4.5, 20.4, 270, {"1": "+3V3_MCU", "2": "GND"}),
    "C1":  ("CP", "47uF 16V", 53.0, 11.0, 0, {"1": "+5V_PSU", "2": "GND"}),
    "C2":  ("CD", "100nF", 29.78, 17.4, 0, {"1": "+5V_PSU", "2": "GND"}),
    "JP1": ("JP", "JP 5V PS1", 57.0, 16.96, 0, {"1": "+5V_PSU", "2": "+5V_PS1"}),
    "R1":  ("R", "100k", 35.5, 3.02, 270, {"1": "RAD_OUT", "2": "GND"}),
    "D2":  ("DO41", "1N4007", 26.24, 24.38, 270, {"1": "+5V_PSU", "2": "RLY_C"}),
    "Q1":  ("TO92", "BC337-40", 29.5, 32.0, 0, {"1": "RLY_C", "2": "RLY_B", "3": "GND"}),
    "R2":  ("R", "1k", 32.04, 28.12, 90, {"1": "RLY_B", "2": "RELAY"}),
    "R3":  ("R", "10k", 37.12, 24.38, 270, {"1": "RLY_B", "2": "GND"}),
    "J5":  ("WIRE", "USB 5V +/-", 3.0, 31.6, 90, {"1": "+5V_PSU", "2": "GND"}),
    # ---- M3 holes in the corners
    "H1":  ("MH", "M3 nylon", 4.0, 4.0, 0, {}),
    "H2":  ("MH", "M3 nylon", W - 4.0, 4.0, 0, {}),
    "H3":  ("MH", "M3 nylon", 4.0, H - 4.0, 0, {}),
    "H4":  ("MH", "M3 nylon", W - 4.0, H - 4.0, 0, {}),
}

# ---- 230 V copper: (net, layers, width, points); ("REF", "pad") = pad centre
MAINS = [
    ("L_IN", "FB", MAINS_LOAD_W, [("K1", "11"), (16.5, 48.9), (26.8, 48.9), ("J1", "2")]),   # COM -> L in (between coil and contacts)
    ("L_SW", "FB", MAINS_LOAD_W, [("K1", "14"), ("J4", "1")]),                                # NO -> L' out
    ("N",    "FB", MAINS_LOAD_W, [("J4", "2"), ("J1", "1")]),                                 # N in -> N out
    ("L_IN", "F",  MAINS_BRANCH_W, [("J1", "2"), ("F1", "1")]),
    ("L_F",  "F",  MAINS_BRANCH_W, [("F1", "2"), (61.2, 51.4), ("PS1", "1")]),               # along the PS1 pin strip (right edge)
    ("N",    "B",  MAINS_BRANCH_W, [("J1", "1"), (21.72, 58.4), (49.5, 58.4), (49.5, 39.32), ("PS1", "2")]),  # under the terminals / F1 / PS1
]

# ---- low voltage, all 0.5 mm. Layer plan: under the XIAO the signals alternate F/B; band y 20-22.4 (B) carries GND and +5V
# to the left; the relay driver sits right of K1; +5V goes right on B (y 26.0, x 41, y 16.96) to JP1/C1.
LV = [
    # radar bundle and I2C (under the XIAO)
    ("RAD_OUT", "F", [("U1", "D1"), (23.7, 4.4), (29.5, 4.4), (30.88, 3.02), ("J2", "5"), ("R1", "1")]),
    ("RAD_RX",  "B", [("U1", "D2"), (21.16, 5.56), ("J2", "4")]),
    ("RAD_TX",  "F", [("U1", "D3"), (18.62, 8.1), ("J2", "3")]),
    ("SDA",     "B", [("U1", "D4"), (16.08, 6.6), (9.3, 6.6), (6.2, 9.7), ("J3", "4")]),
    ("SCL",     "F", [("U1", "D5"), (13.54, 11.7), ("J3", "3")]),
    # 3V3: XIAO -> radar (right) and -> J3 -> C5 (left)
    ("+3V3_MCU", "F", [("U1", "3V3"), (21.16, 14.6), (30.58, 14.6), ("J2", "1")]),
    ("+3V3_MCU", "F", [(21.16, 14.6), (6.0, 14.6), (4.9, 15.7), ("J3", "1")]),
    ("+3V3_MCU", "F", [("J3", "1"), (2.9, 18.8), ("C5", "1")]),
    # GND: XIAO -> radar -> R1; left bus J3 - C5 - J5; right: R1 -> C1 (B) and R1 -> C2 -> driver (F); C1 -> PS1 (F)
    ("GND", "B", [("U1", "GND"), (23.7, 10.64), ("J2", "2"), ("R1", "2")]),
    ("GND", "B", [("U1", "GND"), (23.7, 20.0), (6.6, 20.0)]),
    ("GND", "B", [("J3", "2"), (5.8, 13.7), (6.6, 14.5), (6.6, 22.9), ("C5", "2"), (3.0, 24.4), ("J5", "2")]),
    ("GND", "B", [("R1", "2"), (39.36, 14.5), (55.5, 14.5), ("C1", "2")]),
    ("GND", "F", [("R1", "2"), (39.0, 14.14), (39.0, 30.0), (37.12, 31.88), ("R3", "2")]),
    ("GND", "F", [("C2", "2"), (39.0, 17.4)]),
    ("GND", "F", [("Q1", "3"), ("R3", "2")]),
    ("GND", "F", [("C1", "2"), (61.2, 16.7), ("PS1", "4")]),
    # +5V_PSU: XIAO 5V -> D2 (B); left to K1 A1 and J5; C2; right to JP1 and C1
    ("+5V_PSU", "B", [("U1", "5V"), (26.24, 22.4), ("D2", "1")]),
    ("+5V_PSU", "B", [("U1", "5V"), ("C2", "1")]),
    ("+5V_PSU", "B", [(26.24, 22.4), (8.5, 22.4), (8.5, 31.6), ("J5", "1")]),
    ("+5V_PSU", "B", [(8.5, 31.6), ("K1", "A1")]),
    ("+5V_PSU", "B", [("D2", "1"), (27.86, 26.0), (39.6, 26.0), (41.0, 24.6), (41.0, 18.4), (42.44, 16.96), ("JP1", "1")]),
    ("+5V_PSU", "F", [("JP1", "1"), (53.0, 12.96), ("C1", "1")]),
    # PS1 + -> JP1 (bottom layer, left of the PS1 pin strip)
    ("+5V_PS1", "B", [("PS1", "3"), (58.6, 26.69), (57.0, 25.09), ("JP1", "2")]),
    # relay driver
    ("RELAY", "F", [("U1", "D10"), (18.62, 19.4), (19.62, 20.4), (31.94, 20.4), ("R2", "2")]),
    ("RLY_B", "F", [("R3", "1"), ("R2", "1"), ("Q1", "2")]),
    ("RLY_C", "F", [("K1", "A2"), ("D2", "2"), ("Q1", "1")]),
]
LV_VIAS = []
