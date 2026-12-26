"""Test ohne Unreal: Kein Turm, keine Mauer und keine Treppe des Schlossbergs schwebt, Hof, Waldweg und Bootsfahrt bleiben frei. Braucht bpy (pip install bpy).

  python Scripts/Tools/test_schlossberg.py
"""
import json
import math
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "..", "Blender"))
import bpy  # noqa: E402,F401
import bergschloss_bauteile as bs  # noqa: E402

RADIUS = {"Rundturm": 6.5, "Schlankturm": 3.5, "Himmelsturm": 13.5, "Krummturm": 5.4, "Kuppelturm": 9.7}
fehler = []


def main():
    with open(os.path.join(HIER, "..", "..", "Content", "Data", "World", "Benchmark_Hof.json"), encoding="utf-8") as f:
        teile = json.load(f)["gebaeude"]["schloss"]
    for t in teile:
        if t["teil"] not in RADIUS:
            continue
        (x, y, z), g = [v / 100 for v in t["ort"]], t.get("groesse", 1.0)
        if x > 40 and abs(y) < 20:   # Tortürme stehen auf dem Pflaster
            continue
        r = RADIUS[t["teil"]] * g
        tief = min(bs.hoehe(x + q * r * math.cos(a), -y + q * r * math.sin(a))[0] for q in (0.5, 1.0) for a in [k * math.pi / 8 for k in range(16)])
        if tief < z - 0.05:
            fehler.append("%s bei %s: Boden %.1f m unter dem Turmfuß" % (t["teil"], t["ort"], z - tief))
    for t in teile:   # Mauern: das Fundament reicht vorn bis in den Boden; Treppen: der Fuß steht auf dem Boden
        if t["teil"] not in ("Bastion", "Freitreppe"):
            continue
        (x, y, z), g, w = [v / 100 for v in t["ort"]], t.get("groesse", 1.0), math.radians(t.get("yaw", 0))
        b, vorn, fuss = (9.0, 1.0, z - 18 * g) if t["teil"] == "Bastion" else (12.0, 5.0, z - 0.4)
        for q in (-b, -b / 2, 0, b / 2, b):
            px, py = x + g * (q * math.cos(w) - vorn * math.sin(w)), y + g * (q * math.sin(w) + vorn * math.cos(w))
            boden = bs.hoehe(px, -py)[0]
            if boden < fuss:
                fehler.append("%s bei %s: %.1f m Luft unter dem Fuß" % (t["teil"], t["ort"], fuss - boden))
    frei = [(x, y, -1.0) for x in range(-46, 48, 3) for y in range(-36, 37, 3)] + [(x, y, -1.0) for x in range(49, 70, 3) for y in range(-90, 91, 5)]
    frei += [(x, y, -41.0) for x in range(-30, 31, 5) for y in range(350, 560, 10)]   # Bootsfahrt, See auf -40 m
    for x, y, grenze in frei:
        h = bs.hoehe(x, y)[0]
        if h > grenze:
            fehler.append("Berg ragt bei x %d, y %d heraus (%.1f m)" % (x, -y, h))
    print("\n".join(fehler) or "OK: %d Teile stehen fest, Hof, Waldrand und See sind frei" % len([t for t in teile if t["teil"] in RADIUS or t["teil"] in ("Bastion", "Freitreppe")]))
    sys.exit(bool(fehler))


main()
