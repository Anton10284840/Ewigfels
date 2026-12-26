"""
Zauberbewegungen für den ganzen Körper: Ausholen, Gewicht verlagern, Auslösen, Nachschwingen, Finger.
  blender -b --factory-startup -P Scripts/Blender/zauber_gesten.py -- <Saved/Figur/SK_Body_Mittel.fbx> <ruhe.json> <Zielordner> [bild] [Geste …]
Schlüsselposen stehen unten in GESTEN (Meter, r = rechts, f = vorn, u = oben). Dazwischen rechnet das Skript weiche Kurven,
Arme und Beine über Zwei-Knochen-IK; Hüfte führt, Wirbelsäule, Hände und Finger ziehen nach. Auslösen ist immer bei LOS.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

LOS, BILDRATE = 0.30, 60

arg = sys.argv[sys.argv.index("--") + 1:]
koerper, ruhe_json, ziel, rest = arg[0], arg[1], arg[2], arg[3:]
os.makedirs(ziel, exist_ok=True)


def P(r, f, u):
    return Vector((-r, -f, u)) * 100


def V(r, f, u):
    return Vector((-r, -f, u)).normalized()


def huefte(r=0, f=0, u=0, dreh=0, neig=0):
    return (r, f, u, dreh, neig)


def hand(pos, finger, flaeche, krumm=0.3, spreiz=0.0, zeige=None, ellbogen=None):
    """finger = Richtung der Finger, flaeche = Richtung der Handfläche, krumm 0 gestreckt … 1 Faust."""
    return dict(pos=pos, finger=finger, flaeche=flaeche, krumm=krumm, spreiz=spreiz, zeige=krumm if zeige is None else zeige, ellbogen=ellbogen)


def spiegel(h):
    s = lambda v: None if v is None else (-v[0], v[1], v[2])
    return dict(h, pos=s(h["pos"]), finger=s(h["finger"]), flaeche=s(h["flaeche"]), ellbogen=s(h["ellbogen"]))


H = hand
# je Zeile: Zeit, Hüfte, Rumpf (Drehung nach rechts, Neigung nach vorn, Neigung nach rechts), rechte Hand, linke Hand, Fuß rechts (r, f), Fuß links (r, f)
RUHE = None
GESTEN = {
    # Stoß mit der flachen Hand: zurückziehen, ganzer Körper schiebt nach vorn
    "stiff": [
        (0.00, RUHE),
        (0.17, huefte(0.03, -0.09, -0.05, 14), (34, -4, 3), H((0.30, -0.10, 1.16), (0.1, 0.35, 0.9), (0, 1, 0), 0.55, 0.0), H((-0.12, 0.36, 1.24), (0.1, 0.9, 0.35), (0.6, 0.2, -0.6), 0.2, 0.2), (0.02, -0.07), (0.0, 0.10)),
        (LOS, huefte(0.0, 0.12, -0.07, -10), (-24, 13, -3), H((0.08, 0.50, 1.38), (0.0, 0.45, 0.9), (0, 1, -0.1), 0.0, 1.0), H((-0.26, -0.02, 1.06), (0, 0.8, -0.3), (0.9, 0, -0.2), 0.6), (0.02, -0.07), (0.0, 0.24)),
        (0.38, huefte(0.0, 0.15, -0.08, -13), (-29, 16, -4), H((0.06, 0.54, 1.40), (0.05, 0.30, 0.95), (0, 1, 0), 0.05, 0.9), H((-0.29, -0.08, 1.05), (0, 0.8, -0.3), (0.9, 0, -0.2), 0.65), (0.02, -0.07), (0.0, 0.24)),
        (0.62, huefte(0.0, 0.10, -0.05, -8), (-16, 9, -2), H((0.16, 0.42, 1.26), (0.1, 0.75, 0.45), (0, 0.7, -0.6), 0.25, 0.4), H((-0.27, 0.02, 1.02), (0, 0.6, -0.6), (0.9, 0, 0), 0.45), (0.02, -0.05), (0.0, 0.20)),
        (1.05, RUHE),
    ],
    # Überkopfwurf: weit ausholen, schleudern, Arm schwingt quer durch
    "rub": [
        (0.00, RUHE),
        (0.18, huefte(0.05, -0.11, -0.04, 24, -4), (40, -13, 9), H((0.34, -0.20, 1.66), (0.1, -0.7, 0.7), (-0.1, 0.4, 0.9), 0.5, 0.3, ellbogen=(1, -0.2, -0.1)), H((-0.16, 0.40, 1.42), (0, 0.95, 0.25), (0.5, 0, -0.8), 0.1, 0.5), (0.05, -0.12), (0.0, 0.10)),
        (LOS, huefte(-0.01, 0.14, -0.06, -16, 4), (-26, 17, -6), H((0.12, 0.44, 1.58), (0.0, 0.9, 0.3), (-0.1, 0.5, -0.85), 0.0, 1.0, ellbogen=(1, -0.1, 0.1)), H((-0.33, 0.05, 1.12), (-0.2, 0.7, -0.5), (0.8, 0, -0.4), 0.5), (0.05, -0.12), (-0.02, 0.27)),
        (0.41, huefte(-0.02, 0.19, -0.11, -26, 7), (-42, 27, -7), H((-0.16, 0.40, 1.02), (-0.35, 0.6, -0.7), (-0.4, -0.5, -0.6), 0.25, 0.5), H((-0.40, -0.12, 1.08), (-0.3, 0.5, -0.7), (0.8, 0, -0.2), 0.5), (0.03, -0.02), (-0.02, 0.27)),
        (0.66, huefte(-0.01, 0.13, -0.08, -16, 4), (-26, 17, -4), H((-0.06, 0.32, 0.94), (-0.2, 0.6, -0.75), (-0.7, -0.4, -0.4), 0.35, 0.2), H((-0.34, -0.03, 1.02), (-0.2, 0.5, -0.8), (0.9, 0, 0), 0.4), (0.03, -0.01), (-0.01, 0.22)),
        (1.15, RUHE),
    ],
    # schneller Peitschenhieb aus dem Handgelenk
    "flick": [
        (0.00, RUHE),
        (0.16, huefte(-0.03, -0.03, -0.03, -9), (-22, 2, -4), H((-0.12, 0.24, 1.30), (-0.8, 0.2, 0.55), (0, -1, 0.1), 0.5, 0.0, ellbogen=(0.8, 0.5, -0.1)), H((-0.27, 0.10, 1.02), (0, 0.7, -0.6), (0.9, 0, 0), 0.45), (0.0, 0.03), (0.0, 0.0)),
        (LOS, huefte(0.02, 0.07, -0.04, 7), (15, 8, 3), H((0.24, 0.46, 1.38), (0.1, 0.98, 0.15), (-0.2, 0.1, -0.95), 0.12, 0.6, 0.0), H((-0.30, 0.0, 1.05), (0, 0.6, -0.7), (0.9, 0, 0), 0.5), (0.0, 0.16), (0.0, -0.02)),
        (0.38, huefte(0.02, 0.08, -0.05, 11), (22, 9, 4), H((0.34, 0.42, 1.36), (0.45, 0.85, -0.1), (-0.1, 0.0, -1), 0.05, 0.7, 0.0), H((-0.31, -0.03, 1.05), (0, 0.6, -0.7), (0.9, 0, 0), 0.5), (0.0, 0.16), (0.0, -0.02)),
        (0.56, huefte(0.01, 0.05, -0.03, 6), (12, 5, 2), H((0.32, 0.30, 1.14), (0.3, 0.8, -0.4), (-0.4, 0.0, -0.9), 0.3, 0.2), H((-0.28, 0.02, 1.0), (0, 0.5, -0.8), (0.9, 0, 0), 0.4), (0.0, 0.12), (0.0, -0.01)),
        (0.92, RUHE),
    ],
    # Heben: in die Knie, Handfläche nach oben, der Körper zieht die Last hoch
    "lift": [
        (0.00, RUHE),
        (0.17, huefte(0.02, -0.07, -0.13, 10, 6), (18, 20, 3), H((0.24, 0.34, 0.84), (0.0, 0.9, -0.2), (0, 0.2, 1), 0.35, 0.6), H((-0.30, 0.14, 0.94), (-0.2, 0.8, -0.4), (0.4, 0, -0.9), 0.2, 0.5), (0.04, -0.05), (-0.03, 0.11)),
        (LOS, huefte(0.0, 0.03, -0.02, -2, -2), (-4, -4, 0), H((0.22, 0.42, 1.50), (0.0, 0.55, 0.8), (0, -0.45, 0.85), 0.3, 0.8), H((-0.34, 0.08, 1.00), (-0.3, 0.7, -0.5), (0.3, 0, -0.95), 0.15, 0.6), (0.04, -0.05), (-0.03, 0.11)),
        (0.44, huefte(0.0, 0.04, 0.0, -5, -4), (-9, -11, -2), H((0.24, 0.32, 1.74), (0.0, 0.2, 0.95), (0, -0.85, 0.4), 0.45, 0.8), H((-0.38, 0.02, 1.02), (-0.4, 0.6, -0.5), (0.2, 0, -0.95), 0.1, 0.7), (0.04, -0.05), (-0.03, 0.11)),
        (0.78, huefte(0.0, 0.02, -0.02, -2), (-3, -3, 0), H((0.26, 0.32, 1.40), (0.0, 0.6, 0.7), (-0.2, -0.5, 0.7), 0.4, 0.4), H((-0.32, 0.04, 1.0), (-0.2, 0.5, -0.8), (0.7, 0, -0.5), 0.3), (0.03, -0.04), (-0.02, 0.08)),
        (1.20, RUHE),
    ],
    # beide Fäuste über den Kopf, dann in den Boden
    "slam": [
        (0.00, RUHE),
        (0.18, huefte(0.0, -0.05, 0.02, 0, -6), (0, -20, 0), H((0.15, 0.02, 1.78), (-0.2, -0.5, 0.8), (-0.6, 0.6, 0.3), 0.8, 0.0, ellbogen=(1, 0.5, 0)), H((-0.15, 0.02, 1.78), (0.2, -0.5, 0.8), (0.6, 0.6, 0.3), 0.8, 0.0, ellbogen=(-1, 0.5, 0)), (0.05, -0.04), (-0.05, 0.08)),
        (LOS, huefte(0.0, 0.08, -0.24, 0, 14), (0, 40, 0), H((0.17, 0.46, 0.66), (0.0, 0.75, -0.6), (0, -0.3, -0.95), 0.05, 1.0), H((-0.17, 0.46, 0.66), (0.0, 0.75, -0.6), (0, -0.3, -0.95), 0.05, 1.0), (0.08, -0.10), (-0.08, 0.16)),
        (0.40, huefte(0.0, 0.09, -0.28, 0, 16), (0, 46, 0), H((0.21, 0.44, 0.58), (0.1, 0.8, -0.4), (0, -0.2, -1), 0.0, 1.0), H((-0.21, 0.44, 0.58), (-0.1, 0.8, -0.4), (0, -0.2, -1), 0.0, 1.0), (0.08, -0.10), (-0.08, 0.16)),
        (0.68, huefte(0.0, 0.06, -0.16, 0, 8), (0, 26, 0), H((0.27, 0.34, 0.82), (0.1, 0.7, -0.6), (-0.3, -0.2, -0.9), 0.3, 0.4), H((-0.27, 0.34, 0.82), (-0.1, 0.7, -0.6), (0.3, -0.2, -0.9), 0.3, 0.4), (0.07, -0.08), (-0.07, 0.13)),
        (1.25, RUHE),
    ],
    # greifen, Faust ballen, zu sich reißen
    "grab": [
        (0.00, RUHE),
        (0.15, huefte(0.0, 0.10, -0.05, -14), (-27, 14, -3), H((0.08, 0.50, 1.36), (0, 0.95, 0.2), (0, 0.4, -0.9), 0.15, 1.0), H((-0.30, -0.04, 1.06), (0, 0.7, -0.5), (0.9, 0, 0), 0.5), (0.0, 0.16), (0.0, -0.04)),
        (0.23, huefte(0.0, 0.11, -0.06, -14), (-26, 14, -3), H((0.09, 0.51, 1.37), (0, 0.9, 0.35), (-0.3, 0.3, -0.8), 1.0, 0.0), H((-0.30, -0.02, 1.08), (0, 0.8, -0.4), (0.9, 0, 0), 0.7), (0.0, 0.16), (0.0, -0.04)),
        (LOS, huefte(0.02, -0.02, -0.08, 8), (12, -2, 4), H((0.24, 0.24, 1.20), (-0.1, 0.8, 0.5), (-0.9, 0, 0.1), 1.0, 0.0), H((-0.18, 0.26, 1.18), (0.1, 0.9, 0.2), (0.6, 0, -0.7), 0.2, 0.4), (0.02, 0.10), (0.0, -0.04)),
        (0.40, huefte(0.04, -0.10, -0.10, 22), (33, -10, 6), H((0.34, -0.10, 1.10), (-0.1, 0.8, 0.5), (-0.95, 0, 0.2), 1.0, 0.0), H((-0.10, 0.36, 1.24), (0.1, 0.95, 0.2), (0.4, 0, -0.9), 0.1, 0.6), (0.03, 0.04), (0.0, -0.02)),
        (0.66, huefte(0.02, -0.05, -0.06, 12), (18, -4, 3), H((0.32, 0.0, 1.08), (0, 0.8, 0.2), (-0.95, 0, 0), 0.7), H((-0.18, 0.26, 1.12), (0, 0.8, -0.3), (0.7, 0, -0.6), 0.3), (0.03, 0.03), (0.0, 0.0)),
        (1.10, RUHE),
    ],
    # Arme weit auf, Hände schlagen zusammen, prallen auseinander
    "clap": [
        (0.00, RUHE),
        (0.18, huefte(0.0, -0.05, 0.0, 0, -4), (0, -13, 0), H((0.60, 0.10, 1.42), (0.7, 0.5, 0.3), (-0.5, 0.8, 0), 0.05, 0.9), H((-0.60, 0.10, 1.42), (-0.7, 0.5, 0.3), (0.5, 0.8, 0), 0.05, 0.9), (0.03, -0.06), (-0.03, 0.09)),
        (LOS, huefte(0.0, 0.07, -0.08, 0, 5), (0, 15, 0), H((0.035, 0.42, 1.30), (0, 0.8, 0.6), (-1, 0, 0), 0.0, 0.3), H((-0.035, 0.42, 1.30), (0, 0.8, 0.6), (1, 0, 0), 0.0, 0.3), (0.03, -0.06), (-0.03, 0.15)),
        (0.41, huefte(0.0, 0.05, -0.09, 0, 5), (0, 13, 0), H((0.26, 0.42, 1.28), (0.35, 0.85, 0.4), (-0.3, 0.9, -0.2), 0.05, 1.0), H((-0.26, 0.42, 1.28), (-0.35, 0.85, 0.4), (0.3, 0.9, -0.2), 0.05, 1.0), (0.03, -0.06), (-0.03, 0.15)),
        (0.68, huefte(0.0, 0.03, -0.05, 0, 2), (0, 6, 0), H((0.32, 0.32, 1.10), (0.2, 0.9, 0), (-0.6, 0.4, -0.6), 0.25, 0.5), H((-0.32, 0.32, 1.10), (-0.2, 0.9, 0), (0.6, 0.4, -0.6), 0.25, 0.5), (0.03, -0.05), (-0.02, 0.11)),
        (1.10, RUHE),
    ],
    # beide Hände an die Rippen, dann Stoß mit beiden Handballen
    "punch": [
        (0.00, RUHE),
        (0.18, huefte(0.02, -0.12, -0.08, 12), (22, 4, 2), H((0.27, -0.04, 1.08), (0.1, 0.4, 0.9), (-0.3, 0.9, 0.1), 0.6, 0.0), H((0.03, 0.10, 1.06), (-0.1, 0.4, 0.9), (0.3, 0.9, 0.1), 0.6, 0.0), (0.03, -0.10), (0.0, 0.10)),
        (LOS, huefte(0.0, 0.15, -0.09, -2), (-4, 16, 0), H((0.09, 0.52, 1.32), (0.25, 0.4, 0.88), (0, 1, 0), 0.0, 1.0), H((-0.09, 0.52, 1.32), (-0.25, 0.4, 0.88), (0, 1, 0), 0.0, 1.0), (0.03, -0.10), (0.0, 0.27)),
        (0.39, huefte(0.0, 0.18, -0.11, -3), (-5, 19, 0), H((0.10, 0.56, 1.33), (0.3, 0.25, 0.92), (0, 1, 0.1), 0.05, 1.0), H((-0.10, 0.56, 1.33), (-0.3, 0.25, 0.92), (0, 1, 0.1), 0.05, 1.0), (0.03, -0.10), (0.0, 0.27)),
        (0.66, huefte(0.0, 0.12, -0.07, 0), (-2, 10, 0), H((0.22, 0.40, 1.16), (0.1, 0.85, 0.3), (-0.3, 0.5, -0.7), 0.25, 0.4), H((-0.22, 0.40, 1.16), (-0.1, 0.85, 0.3), (0.3, 0.5, -0.7), 0.25, 0.4), (0.03, -0.07), (0.0, 0.22)),
        (1.12, RUHE),
    ],
    # sammeln am Herzen, dann mit zwei Fingern zeigen
    "twitch": [
        (0.00, RUHE),
        (0.17, huefte(0.02, -0.05, -0.04, 10), (20, 7, 4), H((0.03, 0.17, 1.30), (-0.75, 0.1, 0.6), (0, -1, 0), 0.45, 0.0, 0.2, ellbogen=(1, 0.2, 0)), H((-0.30, 0.06, 1.0), (-0.1, 0.6, -0.7), (0.9, 0, 0), 0.4), (0.02, -0.05), (0.0, 0.07)),
        (LOS, huefte(0.0, 0.08, -0.04, -9), (-20, 6, -2), H((0.13, 0.52, 1.42), (0, 1, 0.05), (-0.75, 0, -0.6), 0.85, 0.0, 0.0), H((-0.34, -0.02, 1.08), (-0.3, 0.7, -0.4), (0.7, 0, -0.6), 0.25, 0.5), (0.02, -0.05), (0.0, 0.18)),
        (0.37, huefte(0.0, 0.08, -0.04, -11), (-23, 5, -3), H((0.13, 0.49, 1.50), (0, 0.85, 0.5), (-0.75, 0, -0.5), 0.85, 0.0, 0.0), H((-0.36, -0.05, 1.10), (-0.3, 0.7, -0.4), (0.7, 0, -0.6), 0.2, 0.6), (0.02, -0.05), (0.0, 0.18)),
        (0.60, huefte(0.0, 0.05, -0.03, -6), (-12, 4, -1), H((0.20, 0.38, 1.24), (0, 0.95, 0.0), (-0.7, 0, -0.7), 0.55, 0.0, 0.3), H((-0.30, 0.02, 1.0), (-0.1, 0.5, -0.8), (0.9, 0, 0), 0.4), (0.02, -0.04), (0.0, 0.14)),
        (1.00, RUHE),
    ],
    # Schild halten: linker Arm stemmt sich dagegen, letzte Pose bleibt stehen
    "schild": [
        (0.00, RUHE),
        (0.09, huefte(0.02, -0.04, -0.05, 6), (12, 4, 0), H((0.26, 0.06, 1.10), (0, 0.7, 0.5), (-0.6, 0.5, -0.2), 0.5), H((-0.10, 0.20, 1.26), (0.5, 0.2, 0.8), (0.1, 1, 0), 0.4), (0.05, -0.08), (-0.02, 0.08)),
        (0.20, huefte(0.01, 0.03, -0.10, 16), (20, 14, 0), H((0.26, 0.16, 1.18), (-0.1, 0.6, 0.75), (-0.4, 0.8, 0), 0.3, 0.6), H((-0.12, 0.47, 1.34), (0.1, 0.25, 0.95), (0, 1, 0), 0.0, 1.0), (0.07, -0.16), (-0.02, 0.17)),
        (0.30, huefte(0.01, 0.01, -0.09, 16), (19, 11, 0), H((0.27, 0.13, 1.17), (-0.1, 0.6, 0.75), (-0.4, 0.8, 0), 0.35, 0.5), H((-0.13, 0.44, 1.32), (0.1, 0.3, 0.95), (0, 1, 0), 0.05, 0.9), (0.07, -0.16), (-0.02, 0.17)),
        (0.60, huefte(0.01, 0.015, -0.095, 16), (19, 11, 0), H((0.27, 0.13, 1.17), (-0.1, 0.6, 0.75), (-0.4, 0.8, 0), 0.35, 0.5), H((-0.13, 0.44, 1.32), (0.1, 0.3, 0.95), (0, 1, 0), 0.05, 0.9), (0.07, -0.16), (-0.02, 0.17)),
    ],
}


def gespiegelt(schluessel):
    aus = []
    for k in schluessel:
        if k[1] is None:
            aus.append(k)
            continue
        t, hu, ru, rh, lh, fr, fl = k
        aus.append((t, (-hu[0], hu[1], hu[2], -hu[3], hu[4]), (-ru[0], ru[1], -ru[2]), spiegel(lh), spiegel(rh), (-fl[0], fl[1]), (-fr[0], fr[1])))
    return aus


GESTEN["flick_L"] = gespiegelt(GESTEN["flick"])

# ---------------------------------------------------------------- Skelett
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=koerper)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
reihe, ELTERN = [], {}
stapel = [b for b in arm.data.bones if not b.parent]
while stapel:
    b = stapel.pop(0)
    reihe.append(b.name)
    ELTERN[b.name] = b.parent.name if b.parent else None
    stapel += list(b.children)
KINDER = {n: [k for k in reihe if ELTERN[k] == n] for n in reihe}


def nachfahren(n):
    aus = [n]
    for k in KINDER[n]:
        aus += nachfahren(k)
    return aus


BAUM = {n: nachfahren(n) for n in reihe}
BEZUG = {b.name: b.matrix_local.copy() for b in arm.data.bones}
daten = json.load(open(ruhe_json))


def ue(w):
    """Unreal (linkshändig, y vorn) -> Blender: y gespiegelt."""
    return Vector((w[0], -w[1], w[2])), Quaternion((w[6], -w[3], w[4], -w[5]))


RUHEPOSE = {}
for n in reihe:
    if n in daten["ruhe"]:
        (p, q), (_, q0) = ue(daten["ruhe"][n]), ue(daten["bezug"][n])
        RUHEPOSE[n] = Matrix.Translation(p) @ (q @ q0.inverted() @ BEZUG[n].to_quaternion()).to_matrix().to_4x4()
    else:
        RUHEPOSE[n] = RUHEPOSE[ELTERN[n]] @ BEZUG[ELTERN[n]].inverted() @ BEZUG[n] if ELTERN[n] else BEZUG[n].copy()
ort = lambda M, n: M[n].to_translation()
RVZ = {"r": Vector((1, 0, 0)), "l": Vector((-1, 0, 0))}      # nach innen


def handrahmen(M, s):
    d = (ort(M, "middle_01_" + s) - ort(M, "hand_" + s)).normalized()
    a = ort(M, "pinky_01_" + s) - ort(M, "index_01_" + s)
    n = d.cross(a).normalized()
    return d, n


VORZ = {s: 1 if handrahmen(BEZUG, s)[1].dot(RVZ[s]) > 0 else -1 for s in "rl"}


def basis(d, n):
    d = d.normalized()
    n = (n - d * n.dot(d)).normalized()
    return Matrix((d, n, d.cross(n))).transposed()


def ruhehand(s):
    d, n = handrahmen(RUHEPOSE, s)
    p = ort(RUHEPOSE, "hand_" + s) / 100
    z = lambda v: (-v.x, -v.y, v.z)
    return hand(z(p), z(d), z(n * VORZ[s]), 0.32, 0.0)


RUHEWERTE = (huefte(), (0, 0, 0), ruhehand("r"), ruhehand("l"), (0, 0), (0, 0))


def reihen(schluessel):
    """Schlüssel -> Name: [(t, Zahl)]"""
    aus = {}
    for k in schluessel:
        hu, ru, rh, lh, fr, fl = RUHEWERTE if k[1] is None else k[1:]
        w = {"hu%d" % i: x for i, x in enumerate(hu)}
        w.update({"ru%d" % i: x for i, x in enumerate(ru)})
        for s, h, stdell in (("r", rh, (0.75, -0.45, -0.75)), ("l", lh, (-0.75, -0.45, -0.75))):
            for f in ("pos", "finger", "flaeche"):
                w.update({f + s + str(i): x for i, x in enumerate(h[f])})
            w.update({"ell" + s + str(i): x for i, x in enumerate(h["ellbogen"] or stdell)})
            for f in ("krumm", "spreiz", "zeige"):
                w[f + s] = h[f]
        w.update({"fr0": fr[0], "fr1": fr[1], "fl0": fl[0], "fl1": fl[1]})
        for n, x in w.items():
            aus.setdefault(n, []).append((k[0], x))
    return aus


def kurve(pk, t):
    """Weich und ohne Überschwingen (PCHIP), an den Enden Tempo 0."""
    if t <= pk[0][0]:
        return pk[0][1]
    if t >= pk[-1][0]:
        return pk[-1][1]

    def m(i):
        if i in (0, len(pk) - 1):
            return 0.0
        h0, h1 = pk[i][0] - pk[i - 1][0], pk[i + 1][0] - pk[i][0]
        d0, d1 = (pk[i][1] - pk[i - 1][1]) / h0, (pk[i + 1][1] - pk[i][1]) / h1
        if d0 * d1 <= 0:
            return 0.0
        return 3 * (h0 + h1) / ((2 * h1 + h0) / d0 + (h1 + 2 * h0) / d1)
    i = max(j for j in range(len(pk) - 1) if pk[j][0] <= t)
    h = pk[i + 1][0] - pk[i][0]
    x = (t - pk[i][0]) / h
    return ((1 + 2 * x) * (1 - x) ** 2 * pk[i][1] + x * (1 - x) ** 2 * h * m(i) + x * x * (3 - 2 * x) * pk[i + 1][1] + x * x * (x - 1) * h * m(i + 1))


def drehe(M, n, R, punkt=None):
    p = ort(M, n) if punkt is None else punkt
    T = Matrix.Translation(p) @ R.to_matrix().to_4x4() @ Matrix.Translation(-p)
    for k in BAUM[n]:
        M[k] = T @ M[k]


def dreh(achse, grad):
    return Quaternion(achse, math.radians(grad))


X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def rumpfdrehung(dr, ne, ro):
    return dreh(Z, -dr) @ dreh(X, ne) @ dreh(Y, ro)


def zweiknochen(M, a, b, c, soll, pol):
    A, B0, C0 = ort(M, a), ort(M, b), ort(M, c)
    l1, l2 = (B0 - A).length, (C0 - B0).length
    d = soll - A
    L = min(max(d.length, abs(l1 - l2) + 1), (l1 + l2) * 0.992)
    d.normalize()
    q = (pol - d * pol.dot(d)).normalized()
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    B1 = A + d * x + q * math.sqrt(max(0, l1 * l1 - x * x))
    C1 = A + d * L
    alt = (B0 - A).cross(C0 - B0)
    neu = (B1 - A).cross(C1 - B1)
    drehe(M, a, (basis(B1 - A, neu) @ basis(B0 - A, alt).transposed()).to_quaternion())
    C2 = ort(M, c)
    drehe(M, b, (C2 - B1).rotation_difference(C1 - B1))


def pose(rh, t):
    w = lambda n, v=0.0: kurve(rh[n], t - v)
    M = {k: m.copy() for k, m in RUHEPOSE.items()}
    kopf0 = M["head"].to_quaternion()
    fuss = {s: (ort(M, "foot_" + s), M["foot_" + s].to_quaternion()) for s in "rl"}
    # Hüfte führt
    schub = P(w("hu0"), w("hu1"), w("hu2"))
    for k in BAUM["pelvis"]:
        M[k] = Matrix.Translation(schub) @ M[k]
    drehe(M, "pelvis", rumpfdrehung(w("hu3"), w("hu4"), 0))
    for i in range(1, 6):
        v = 0.008 * i
        drehe(M, "spine_0%d" % i, rumpfdrehung(w("ru0", v) / 5, w("ru1", v) / 5, w("ru2", v) / 5))
    # Blick bleibt fast am Ziel
    for n, a in (("neck_01", 0.3), ("neck_02", 0.35), ("head", 0.75)):
        r = kopf0 @ M["head"].to_quaternion().inverted()
        drehe(M, n, Quaternion().slerp(r, a))
    for s in "rl":
        vz = 0.0 if s == "r" else 0.015
        h = lambda n, v=0.0: Vector([w(n + s + str(i), vz + v) for i in range(3)])
        q = h("pos")
        # Hände gehen mit Schritt und Neigung mit, sonst stößt die Hand beim Vorbeugen gegen die Brust
        mit = (ort(M, "spine_05") - ort(RUHEPOSE, "spine_05")) * 0.85
        soll = P(*q) + Vector((mit.x, mit.y, mit.z * 0.5))
        # Schlüsselbein greift mit
        cl, ob = "clavicle_" + s, "upperarm_" + s
        zu = soll - ort(M, cl)
        r0 = (ort(RUHEPOSE, "hand_" + s) - ort(RUHEPOSE, cl))
        drehe(M, cl, Quaternion().slerp(r0.rotation_difference(zu), 0.16))
        zweiknochen(M, ob, "lowerarm_" + s, "hand_" + s, soll, V(*h("ell")))
        d0, n0 = handrahmen(M, s)
        d1, n1 = V(*h("finger", 0.02)), V(*h("flaeche", 0.02))
        R = (basis(d1, n1) @ basis(d0, n0 * VORZ[s]).transposed()).to_quaternion()
        # Verdrehung auf den Unterarm verteilen, sonst knickt das Handgelenk ein
        achse = (ort(M, "hand_" + s) - ort(M, "lowerarm_" + s)).normalized()
        tw = 2 * math.atan2(Vector((R.x, R.y, R.z)).dot(achse), R.w)
        tw = (tw + math.pi) % math.tau - math.pi
        for k in KINDER["lowerarm_" + s]:
            if "twist" in k:
                nah = (ort(M, k) - ort(M, "lowerarm_" + s)).dot(achse) / max(1e-3, (ort(M, "hand_" + s) - ort(M, "lowerarm_" + s)).length)
                drehe(M, k, Quaternion(achse, tw * min(1, max(0, nah)) * 0.9))
        drehe(M, "hand_" + s, R)
        # Finger
        d, n = handrahmen(M, s)
        n = n * VORZ[s]
        quer = d.cross(n).normalized()
        seite = (ort(M, "index_01_" + s) - ort(M, "pinky_01_" + s)).normalized()
        sp, kr, ze = w("spreiz" + s, vz + 0.03), w("krumm" + s, vz + 0.03), w("zeige" + s, vz + 0.03)
        for i, f in enumerate(("index", "middle", "ring", "pinky")):
            c = max(0.0, min(1.0, (ze if i == 0 else kr) + (i - 1.5) * 0.05))
            faecher = (1.5 - i) * (0.03 + 0.13 * sp)
            sum_ = 0.0
            for j, (g0, g1) in enumerate(((-6, 72), (6, 96), (5, 62))):
                k = "%s_0%d_%s" % (f, j + 1, s)
                sum_ += g0 + (g1 - g0) * c
                richt = Quaternion(quer, math.radians(sum_)) @ (d + seite * faecher * (1 - c)).normalized()
                if j < 2:
                    ist = ort(M, "%s_0%d_%s" % (f, j + 2, s)) - ort(M, k)
                    drehe(M, k, ist.rotation_difference(richt))
                else:
                    drehe(M, k, Quaternion(quer, math.radians(g0 + (g1 - g0) * c - 20)))
        drehe(M, "thumb_01_" + s, Quaternion(d, 0) if kr < 0.05 else Quaternion().slerp((ort(M, "thumb_02_" + s) - ort(M, "thumb_01_" + s)).rotation_difference(d * 0.6 + n * 0.8), 0.45 * kr))
        drehe(M, "thumb_02_" + s, Quaternion().slerp((ort(M, "thumb_03_" + s) - ort(M, "thumb_02_" + s)).rotation_difference(-seite), 0.55 * kr))
        # Beine: Füße bleiben am Boden, der Schritt hebt den Fuß kurz an
        p, rq = fuss[s]
        fx = "f" + s
        tempo = abs(w(fx + "1", -0.02) - w(fx + "1", 0.02))
        zf = p + P(w(fx + "0"), w(fx + "1"), min(0.07, tempo * 0.9))
        zweiknochen(M, "thigh_" + s, "calf_" + s, "foot_" + s, zf, V(0.12 if s == "r" else -0.12, 1, 0))
        drehe(M, "foot_" + s, rq @ M["foot_" + s].to_quaternion().inverted())
        for i, z in (("ik_hand_" + s, "hand_" + s), ("ik_foot_" + s, "foot_" + s)):
            M[i] = Matrix.Translation(ort(M, z)) @ (M[z].to_quaternion() @ RUHEPOSE[z].to_quaternion().inverted() @ RUHEPOSE[i].to_quaternion()).to_matrix().to_4x4()
    M["ik_hand_gun"] = M["ik_hand_r"].copy()
    return M


def setze(M, bild):
    for n in reihe:
        e = ELTERN[n]
        lok = (M[e].inverted() @ M[n]) if e else M[n]
        lok0 = (BEZUG[e].inverted() @ BEZUG[n]) if e else BEZUG[n]
        pb = arm.pose.bones[n]
        pb.rotation_mode = "QUATERNION"
        q = (lok0.inverted() @ lok)
        rot = q.to_quaternion()
        if pb.rotation_quaternion.dot(rot) < 0:
            rot.negate()
        pb.location, pb.rotation_quaternion = q.to_translation(), rot
        pb.keyframe_insert("location", frame=bild)
        pb.keyframe_insert("rotation_quaternion", frame=bild)


sc = bpy.context.scene
sc.render.fps = BILDRATE
nur = [g for g in rest if g != "bild"] or list(GESTEN)
if "bild" in rest:
    for teil in ("SK_ober_strickpulli", "SK_Kopf_01"):          # nur für die Vorschau
        vorher = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(os.path.dirname(koerper), teil + ".fbx"))
        for o in set(bpy.data.objects) - vorher:
            for m in o.modifiers if o.type == "MESH" else ():
                if m.type == "ARMATURE":
                    m.object = arm
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light, sc.display.shading.show_cavity = "STUDIO", True
    sc.render.resolution_x, sc.render.resolution_y = 300, 330
    kd = bpy.data.cameras.new("K")
    kam = bpy.data.objects.new("K", kd)
    sc.collection.objects.link(kam)
    sc.camera, kd.type, kd.ortho_scale = kam, "ORTHO", 2.15
info = {}
for g in nur:
    rh = reihen(GESTEN[g])
    dauer = GESTEN[g][-1][0]
    arm.animation_data_clear()
    arm.animation_data_create()
    arm.animation_data.action = bpy.data.actions.new("A_Zauber_" + g)
    letzte = round(dauer * BILDRATE)
    for b in range(letzte + 1):
        M = pose(rh, b / BILDRATE)
        setze(M, b)
        if b == round(LOS * BILDRATE):
            info[g] = [round(x, 1) for x in ort(M, "hand_r")] + [round(x, 1) for x in ort(M, "hand_l")]
    sc.frame_start, sc.frame_end = 0, letzte
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    arm.name = "Armature"                                       # sonst legt Unreal einen zusätzlichen Wurzelknochen an
    bpy.ops.export_scene.fbx(filepath=os.path.join(ziel, "A_Zauber_%s.fbx" % g), use_selection=True, object_types={"ARMATURE"}, add_leaf_bones=False,
                             bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True,
                             bake_anim_simplify_factor=0.0, primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False, armature_nodetype="NULL")
    print("GESTE", g, info[g], flush=True)
    if "bild" in rest:
        for i, t in enumerate((0.0, 0.10, 0.18, 0.24, 0.30, 0.38, 0.55, 0.8)):
            sc.frame_set(round(min(t, dauer) * BILDRATE))
            for k, (pos, dreh_) in enumerate((((-6, -0.25, 1.0), (math.pi / 2, 0, -math.pi / 2)), ((-3.6, 4.6, 2.0), (math.radians(80), 0, math.radians(218))))):
                kam.location, kam.rotation_euler = pos, dreh_
                sc.render.filepath = os.path.join(ziel, "bild", "%s_%d_%d.png" % (g, k, i))
                bpy.ops.render.render(write_still=True)
json.dump(info, open(os.path.join(ziel, "gesten.json"), "w"))
