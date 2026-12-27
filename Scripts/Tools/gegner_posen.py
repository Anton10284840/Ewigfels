"""
Kampfbewegungen der menschlichen Gegner als Schlüsselposen -> Saved/Gegner/<Name>.json
  python Scripts/Tools/gegner_posen.py [vorschau.png] [Name …]      Einlesen in Unreal: Scripts/Python/build_gegner.py
Rechnet mit leute_posen.py. Die Stille Hand bewegt sich im Takt: Ruhe, dann ein kurzer, harter Ruck. Zeit des Treffers steht als release in anim_sets.mensch.
"""
import json
import sys
from pathlib import Path

import numpy as np

import leute_posen as lp
import treffer_posen as tp
from leute_posen import H
from treffer_posen import k

FEST = dict(fly=15, fry=-22, flx=2, frx=-4)
# Lauernde Grundstellung: linker Fuß vorn, linke Hand offen voraus, rechte Faust an der Brust
W = dict(z=83, neig=-7, beuge=9, kopf=-4, twist=16, kdreh=-16, **FEST)
L0, R0 = H(17, 36, 119, "stopp", .45), H(17, 15, 113, "innen", .75)


def w(t, **a):
    return k(t, **(W | a))


SCHLEIFEN = {
    "Lauern": (4.8, [
        w(0, L=L0, R=R0), w(1.1, z=81.5, px=3, kdreh=-20), w(1.2, z=81.5, px=3, kdreh=-9, seite=3), w(2.3, z=83, px=1, kdreh=-10, seite=3, L=H(18, 38, 122, "stopp", .35)),
        w(2.4, z=83, px=-1, kdreh=-17, seite=0), w(3.5, z=81.5, px=-3, twist=19, kdreh=-20, R=H(18, 14, 110, "innen", .85)), w(3.6, z=81.8, px=-3, twist=19, kdreh=-27, seite=-3), w(4.4, z=83, px=-1, kdreh=-24, seite=-2, L=L0, R=R0)]),
    "Benommen": (3.2, [
        k(0, z=82, neig=-14, beuge=26, kopf=24, px=5, kipp=4, fly=8, fry=-10, L=H(16, 20, 74, "haengt", .3), R=H(12, 19, 132, "gesicht", .4)), k(.9, z=79, neig=-6, beuge=20, kopf=30, px=-3, kipp=-3, twist=10, fly=8, fry=-10, L=H(24, 14, 80, "haengt", .2)),
        k(1.7, z=80, neig=-18, beuge=28, kopf=18, px=-6, kipp=-5, twist=14, seite=-6, fly=8, fry=-10, L=H(20, 26, 78, "haengt", .3)), k(2.5, z=78, neig=-9, beuge=22, kopf=28, px=3, kipp=3, twist=-4, fly=8, fry=-10, L=H(14, 22, 76, "haengt", .3))]),
}
EINMAL = {
    # Pausen im Stand: der Kopf ruckt wie ein Zeiger
    "Umschauen": [w(0, L=L0, R=R0), w(.45, kdreh=-4, twist=14), w(.55, kdreh=22, twist=22, kopf=-2), w(1.35, kdreh=24, twist=24, kopf=-3), w(1.45, kdreh=36, twist=26, kopf=1, seite=4), w(2.1, kdreh=36, twist=26, kopf=0, seite=4),
                  w(2.24, kdreh=-34, twist=2, px=-3), w(3.0, kdreh=-36, twist=0, px=-4), w(3.1, kdreh=-46, twist=-2, seite=-4, px=-4), w(3.7, kdreh=-45, twist=-2, seite=-4, px=-4), w(4.1, L=L0, R=R0)],
    "Kopfschief": [w(0, L=L0, R=R0), w(.5, z=85, neig=-2, beuge=4, twist=6, kdreh=-6, L=H(20, 14, 92, "haengt", .3), R=H(20, 12, 92, "haengt", .5)), w(.9, z=86, neig=0, beuge=2, twist=4, kdreh=-4, kopf=2), w(1.0, z=86, neig=0, beuge=2, twist=4, kdreh=-4, seite=9, kopf=4), w(1.9, z=86, neig=0, beuge=2, twist=4, kdreh=-3, seite=10, kopf=5),
                   w(2.0, z=86, neig=0, beuge=2, twist=4, kdreh=-6, seite=17, kopf=6), w(2.9, z=86, neig=0, beuge=2, twist=4, kdreh=-6, seite=17, kopf=6, L=H(20, 14, 92, "haengt", .3), R=H(20, 12, 92, "haengt", .5)), w(3.5, L=L0, R=R0)],
    "Handschuh": [w(0, L=L0, R=R0), w(.5, z=85, neig=-4, beuge=8, kopf=16, twist=4, kdreh=-4, L=H(6, 28, 116, "bauch", .3), R=H(-3, 31, 118, "innen", .5)), w(.9, z=85, neig=-4, beuge=8, kopf=20, twist=2, kdreh=-4, L=H(8, 28, 117, "bauch", .1), R=H(-6, 31, 118, "innen", .9)),
                  w(1.3, z=85, neig=-4, beuge=7, kopf=20, twist=8, kdreh=-6, L=H(9, 29, 119, "gesicht", .05), R=H(-1, 26, 112, "innen", .9)), w(1.8, z=85, neig=-3, beuge=5, kopf=16, twist=6, kdreh=-6, L=H(12, 30, 128, "gesicht", .1), R=H(12, 20, 108, "innen", .5)), w(2.0, z=85, neig=-3, beuge=5, kopf=16, twist=6, kdreh=-6, L=H(12, 30, 128, "gesicht", 1)),
                  w(2.5, z=85, neig=-3, beuge=5, kopf=10, twist=6, kdreh=-6, L=H(12, 30, 128, "gesicht", 1), R=H(12, 20, 108, "innen", .5)), w(3.0, L=L0, R=R0)],
    # Schläge: lang ausholen, kurz zuschlagen, ausschwingen. Treffer bei .62 / .58 / .70 / .66 / .80 s
    "Hieb": [w(0, L=L0, R=R0), w(.28, z=80, neig=1, twist=36, kdreh=-34, py=-7, R=H(33, -14, 146, "hol", .9), L=H(14, 42, 126, "stopp", .3)), w(.5, z=79, neig=4, beuge=2, twist=44, kdreh=-40, py=-9, fry=-22, R=H(34, -22, 160, "hol", 1), L=H(12, 44, 130, "stopp", .3)),
             w(.62, z=76, neig=-17, beuge=12, twist=-18, kdreh=12, py=13, fly=30, R=H(10, 54, 124, "schlag", 1), L=H(26, 10, 104, "innen", .6)), w(.72, z=74, neig=-24, beuge=18, twist=-38, kdreh=26, py=16, fly=30, R=H(-16, 46, 86, "schlag", 1), L=H(30, -2, 108, "innen", .6)),
             w(.92, z=75, neig=-22, beuge=17, twist=-38, kdreh=28, py=15, fly=30, R=H(-18, 40, 82, "schlag", 1), L=H(30, 0, 108, "innen", .6)), w(1.35, L=L0, R=R0)],
    "Rueckhand": [w(0, L=L0, R=R0), w(.26, z=80, twist=-26, kdreh=22, py=-4, R=H(-14, 24, 130, "bauch", .9), L=H(22, 24, 112, "stopp", .4)), w(.46, z=79, neig=-6, twist=-40, kdreh=36, py=-6, R=H(-22, 18, 138, "bauch", 1), L=H(28, 10, 108, "innen", .5)),
                  w(.58, z=77, neig=-12, twist=14, kdreh=-8, py=11, fly=27, R=H(22, 56, 134, "innen", 1), L=H(26, -2, 106, "innen", .6)), w(.68, z=77, neig=-10, twist=42, kdreh=-30, py=13, fly=27, R=H(56, 24, 128, "innen", 1), L=H(22, 6, 104, "innen", .6)),
                  w(.88, z=78, neig=-9, twist=40, kdreh=-32, py=12, fly=27, R=H(55, 16, 122, "innen", .9), L=H(20, 14, 106, "innen", .6)), w(1.3, L=L0, R=R0)],
    "Griff": [w(0, L=L0, R=R0), w(.35, z=74, neig=-12, beuge=18, kopf=-14, py=-10, twist=8, kdreh=-8, L=H(26, 14, 100, "stopp", .5), R=H(26, 10, 98, "stopp", .5)), w(.56, z=71, neig=-14, beuge=20, kopf=-16, py=-13, twist=6, kdreh=-6, L=H(32, 8, 98, "stopp", .35), R=H(32, 6, 96, "stopp", .35)),
              w(.70, z=78, neig=-24, beuge=4, kopf=-20, py=18, twist=0, kdreh=0, fly=36, L=H(12, 72, 132, "stopp", .15), R=H(12, 72, 130, "stopp", .15)), w(.80, z=77, neig=-24, beuge=6, kopf=-18, py=18, twist=0, kdreh=0, fly=36, L=H(7, 66, 128, "innen", 1), R=H(7, 66, 126, "innen", 1)),
              w(1.05, z=79, neig=-10, beuge=12, kopf=-6, py=8, twist=0, kdreh=0, fly=36, L=H(9, 36, 118, "innen", 1), R=H(9, 36, 116, "innen", 1)), w(1.5, L=L0, R=R0)],
    "Stoss": [w(0, L=L0, R=R0), w(.34, z=80, neig=2, twist=30, kdreh=-28, py=-7, R=H(20, -6, 124, "stopp", .5), L=H(10, 46, 134, "stopp", .15)), w(.54, z=79, neig=3, twist=34, kdreh=-32, py=-9, R=H(21, -10, 126, "stopp", .3), L=H(10, 47, 135, "stopp", .15)),
              w(.66, z=79, neig=-14, beuge=2, twist=-26, kdreh=22, py=12, fly=26, R=H(6, 74, 140, "stopp", 0), L=H(24, 6, 106, "innen", .7)), w(.95, z=80, neig=-12, beuge=2, twist=-24, kdreh=20, py=11, fly=26, R=H(6, 71, 139, "stopp", 0), L=H(24, 6, 106, "innen", .7)), w(1.4, L=L0, R=R0)],
    # Netz oder Fluch werfen: über dem Kopf schwingen, dann loslassen
    "Wurf": [w(0, L=L0, R=R0), w(.25, neig=0, twist=24, kdreh=-20, R=H(34, 0, 168, "innen", .9), L=H(12, 44, 128, "stopp", .2)), w(.42, neig=2, twist=30, kdreh=-26, R=H(10, -14, 186, "innen", .9)), w(.58, z=80, neig=5, twist=38, kdreh=-34, py=-8, R=H(36, -16, 172, "innen", .95), L=H(10, 48, 136, "stopp", .1)),
             w(.80, z=79, neig=-20, beuge=8, twist=-24, kdreh=18, py=13, fly=30, R=H(8, 66, 142, "stopp", 0), L=H(26, 4, 104, "innen", .5)), w(1.0, z=78, neig=-23, beuge=12, twist=-34, kdreh=26, py=14, fly=30, R=H(-6, 58, 108, "ab", .1), L=H(28, 0, 106, "innen", .5)), w(1.55, L=L0, R=R0)],
    # Beidhändiger Zauber. Freigabe bei .85 s
    "Beschwoeren": [w(0, L=L0, R=R0), w(.3, z=77, neig=-14, beuge=20, kopf=8, twist=0, kdreh=0, L=H(16, 28, 92, "auf", .5), R=H(16, 28, 92, "auf", .5)), w(.68, z=88, neig=6, beuge=-14, kopf=-10, twist=0, kdreh=0, py=-4, L=H(34, 8, 176, "stopp", .3), R=H(34, 8, 176, "stopp", .3)),
                    w(.85, z=78, neig=-19, beuge=8, kopf=-10, twist=0, kdreh=0, py=12, fly=28, L=H(15, 64, 128, "stopp", 0), R=H(15, 64, 128, "stopp", 0)), w(1.15, z=79, neig=-17, beuge=8, kopf=-8, twist=0, kdreh=0, py=11, fly=28, L=H(16, 61, 126, "stopp", 0), R=H(16, 61, 126, "stopp", 0)), w(1.65, L=L0, R=R0)],
    "Treffer_Vorn": [w(0, L=L0, R=R0), w(.07, z=81, neig=8, beuge=20, kopf=-22, twist=-14, kdreh=8, py=-7, L=H(30, 30, 120, "stopp", .2), R=H(26, 26, 116, "innen", .3)), w(.18, z=78, neig=12, beuge=14, kopf=14, twist=-22, kdreh=10, py=-14, fry=-34, L=H(38, 22, 116, "stopp", .2), R=H(16, 20, 124, "bauch", .4)), w(.42, z=79, neig=0, beuge=20, kopf=14, twist=-6, py=-10, fry=-32, L=H(24, 26, 108, "stopp", .4), R=H(8, 18, 118, "bauch", .4)), w(.85, L=L0, R=R0)],
    "Treffer_Hinten": [w(0, L=L0, R=R0), w(.07, z=81, neig=-14, beuge=-16, kopf=-24, py=8, L=H(34, 18, 128, "stopp", .1), R=H(36, 6, 126, "stopp", .1)), w(.2, z=76, neig=-28, beuge=14, kopf=-6, py=14, fly=34, L=H(22, 50, 104, "stopp", .1), R=H(24, 46, 98, "stopp", .1)), w(.45, z=77, neig=-20, beuge=16, kopf=-8, py=12, fly=32, L=H(18, 44, 108, "stopp", .3)), w(.9, L=L0, R=R0)],
}
for name, v in (("Links", 1), ("Rechts", -1)):
    EINMAL["Treffer_" + name] = [w(0, L=L0, R=R0), w(.07, z=81, kipp=7 * v, seite=-16 * v, kopf=8, kdreh=-26 * v, px=-5 * v, L=H(32, 26, 118, "stopp", .2), R=H(30, 16, 116, "innen", .3)), w(.2, z=78, neig=-8, kipp=10 * v, seite=-4 * v, twist=-24 * v, kdreh=-14 * v, kopf=12, px=-10 * v, L=H(28, 28, 108, "stopp", .3), R=H(26, 18, 104, "innen", .4)), w(.45, z=80, beuge=16, seite=6 * v, kopf=10, px=-6 * v), w(.85, L=L0, R=R0)]


def main():
    ziel = Path("Saved/Gegner")
    ziel.mkdir(parents=True, exist_ok=True)
    alle, wahl = {}, sys.argv[2:]
    for name, (dauer, s) in ([(n, x) for n, x in SCHLEIFEN.items()] + [(n, (0, x)) for n, x in EINMAL.items()]):
        if wahl and name not in wahl:
            continue
        lang = dauer or s[-1][0]
        tp.ZUSATZ = (lambda t, x, name=name, d=lang: lp.atmen(name, d, t, x)) if dauer else None
        alle[name] = tp.rechne(name, lp.schleife(name, lang, s, einmal=not dauer), lang, ziel)
        a, b = alle[name][0], alle[name][-1]
        assert max(np.linalg.norm(a[x] - b[x]) for x in a) < .5, name + ": Anfang und Ende passen nicht"
    if not wahl or "Aufstehen" in wahl:                       # vom Bauch auf die Knie und hoch: Ende des Sturzes der Spielfigur
        tp.ZUSATZ = tp.HAENDE = None
        alle["Aufstehen"] = tp.rechne("Aufstehen", [(t - 1.6, x) for t, x in tp.POSEN["Sturz"] if t >= 1.6], 0, ziel)
    if len(sys.argv) > 1 and sys.argv[1].endswith(".png"):
        tp.vorschau(sys.argv[1], alle, 5, 40)


if __name__ == "__main__":
    main()
