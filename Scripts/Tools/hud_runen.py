"""Runen der Anzeige: Zeichen für jedes Siegel -> Höhenkarten für Blender (hud_steine.py) und Licht-Atlanten.

    python Scripts/Tools/hud_runen.py <Ausgabeordner>
Atlas 8 x 16 Zellen. Reihenfolge = ZELLEN, dieselbe Liste steht in Content/Data/Art/HudRunen.json für das Spiel.
Alle Zeichen sind eigene Entwürfe aus geraden Meißelstrichen; keine historischen Runen, weil einige davon missbraucht wurden.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

N, ZEILEN, Z = 8, 16, 512          # Spalten, Zeilen, Pixel je Zelle


def z(text):
    """"x,y x,y; x,y …" -> Striche; x nach rechts, y nach oben, Feld -9 … 9."""
    return [[tuple(map(float, p.split(","))) for p in s.split()] for s in text.split(";") if s.strip()]


def dreh(striche, n, start=0.0):
    out = []
    for i in range(n):
        a = math.radians(start + 360 * i / n)
        out += [[(x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)) for x, y in s] for s in striche]
    return out


def schieb(striche, dx, dy, k=1.0):
    return [[(x * k + dx, y * k + dy) for x, y in s] for s in striche]


PERSON = z("0,7.6 2,5 0,2.4 -2,5 0,7.6; -3,-7.6 0,1 3,-7.6 -3,-7.6")
RAUTE = z("0,3 2.2,0 0,-3 -2.2,0 0,3")
SPLITTER = z("0,9 1.7,4 0,-1 -1.7,4 0,9")
SIEGEL = {
    "funkenstoss": z("-2,9 -5,1 1,2 -3,-8; 3,5 7,8; 4,0 8,0; 2,-4 6,-7"),
    "glockenschild": z("0,8.5 7,5.5 6,-2 0,-8.5 -6,-2 -7,5.5 0,8.5; 0,5 0,-4.5; -3.4,1 0,-2 3.4,1"),
    "hammerton": z("-7,8 7,8 7,2 -7,2 -7,8; 0,2 0,-8.5; -3,-8.5 3,-8.5; -8.5,-2 -4.5,-3; 8.5,-2 4.5,-3"),
    "glutweise": z("1,9 5.5,2 5.5,-4 0,-8.5 -5.5,-4 -5.5,1 -2.5,4 1,9; 0,0.5 2.2,-3 0,-6 -2.2,-3 0,0.5"),
    "frostweise": dreh(z("0,0 0,9; -2.6,8 0,5.2 2.6,8"), 6),
    "paukenschlag": dreh(z("0,5.4 0,9"), 8) + dreh(z("-1.35,3.2 1.35,3.2"), 8),
    "haltelied": z("0,2 3.4,-1.5 0,-5 -3.4,-1.5 0,2; -4.5,4.6 0,8.8 4.5,4.6; -7,-8 7,-8; -6.8,1 -6.8,-4; 6.8,1 6.8,-4"),
    "ziehklang": z("8,0 -3,0; 1,4.5 -3.6,0 1,-4.5; -7.5,8 -7.5,-8; 8,4 5,4; 8,-4 5,-4"),
    "sturmweise": z("0,9 -3,3 2,2 -1,-3; -1,-3 -6,-4 -4,-8.5; -1,-3 5,-3.4 3.4,-8.5; 2,2 7.5,4.6"),
    "splitterchor": schieb(dreh(SPLITTER, 1), 0, 0) + schieb(dreh(SPLITTER, 1, 38), 0, -1) + schieb(dreh(SPLITTER, 1, -38), 0, -1) + z("-4,-5 0,-8.5 4,-5"),
    "bassbrecher": z("0,9 0,0.5; -4,4 0,0 4,4; -8.5,-1.5 -4.5,-4 4.5,-4 8.5,-1.5; -8.5,-6 -3.5,-8.5 3.5,-8.5 8.5,-6"),
    "wirbelschlag": dreh(z("0,2.4 3.4,5 1.2,8.8"), 5) + dreh(z("-1.7,2.4 1.7,2.4"), 5),
    "wiegenlied": z("3,8.5 -4,6.4 -7.4,0 -4,-6.4 3,-8.5 -1.4,-3.4 -1.4,3.4 3,8.5; 5.6,5 5.6,1; 3.6,3 7.6,3; 5,-3 7,-3"),
    "atemwende": z("0,-8.5 -7.4,0 -6.4,6 -2.6,7.6 0,4.6 2.6,7.6 6.4,6 7.4,0 0,-8.5; 0,2.2 0,-4; -3,-0.9 3,-0.9"),
    "windstoss": z("-8.5,4 4,4 7.4,6.6 4,8.8 2,7; -8.5,0 8.5,0; -8.5,-4 3,-4 6.2,-6.6 3,-8.8 1,-7"),
    "flutweise": z("-9,3.4 -5.4,8 0,3.4 5.4,8 9,3.4; -9,-2.2 -5.4,2.4 0,-2.2 5.4,2.4 9,-2.2; -9,-7.8 -5.4,-3.2 0,-7.8 5.4,-3.2 9,-7.8"),
    "hagelchor": z("-8,4 -3.6,8.6 3.6,8.6 8,4 -8,4") + schieb(RAUTE, -5, -1.6, 0.7) + schieb(RAUTE, 0, -5.6, 0.95) + schieb(RAUTE, 5, -1.6, 0.7),
    "donnerkeil": z("3,9 -5.6,-1.6 -0.6,-1.6 -3,-9 5.6,2 0.6,2 3,9"),
    "wirbelflut": z("0.6,-0.6 2.8,1.6 0,4.2 -4.4,0.4 -0.6,-4.8 5,-4.2 8,1.4 4.6,7.4 -2.6,8.6 -8,4.4"),
    "felsfaust": z("-7,3.4 -1.4,8.6 6,6 8.4,-1 3,-8 -5,-7 -7,3.4; -1.4,8.6 -0.6,2 4,-1.4 3,-8; -0.6,2 -5,-1"),
    "glutpeitsche": z("-7.5,-8.5 -3,-2.4 -6,4 -0.6,8.6 5.6,5 2.4,0 5.4,-4.4; 5.4,-4.4 8.6,-3; 5.4,-4.4 5.2,-8.4; 5.4,-4.4 1.8,-6.6"),
    "prellschlag": z("-8.5,7 -4.4,-4.6 0,5 4.4,-4.6 7,1; -8.5,-8.2 8.5,-8.2") + schieb(RAUTE, 7.4, 5.4, 0.8),
    "pfeilnote": z("-8.4,-8.4 8.4,8.4; 1.6,8.4 8.4,8.4 8.4,1.6; -8.4,-3.4 -3.4,-3.4 -3.4,-8.4; -5.4,-0.4 -0.4,-0.4 -0.4,-5.4"),
    "trommelfeuer": z("-6,-1 -6,6; -8,3.6 -6,6.2 -4,3.6; 0,1 0,8.6; -2,6 0,8.6 2,6; 6,-1 6,6; 4,3.6 6,6.2 8,3.6; -7.4,-4.6 7.4,-4.6; -4.6,-8 4.6,-8"),
    "stosskadenz": z("-8.4,6 -4.4,0 -8.4,-6; -3,7.4 1.8,0 -3,-7.4; 2.4,8.8 8.2,0 2.4,-8.8"),
    "spiegelklang": z("0,9 0,4; 0,2 0,-2; 0,-4 0,-9; -8.4,6 -2.8,0 -8.4,-6 -8.4,6; 8.4,6 2.8,0 8.4,-6 8.4,6"),
    "gegenklang": dreh(z("-3.2,6.2 0,7.4 3.2,6.2"), 4) + z("-8.4,-8.4 8.4,8.4; -3.4,3.4 -1.4,1.4; 1.4,-1.4 3.4,-3.4"),
    "stillpunkt": z("-6,8.6 6,8.6 0,0.4 -6,8.6; -6,-8.6 6,-8.6 0,-0.4 -6,-8.6; -8.4,3 -8.4,-3; 8.4,3 8.4,-3"),
    "reifpfad": z("-6,-9 -2.4,-3 -6,3 -2.4,9; 2.4,-9 6,-3 2.4,3 6,9; -1.6,-6 1.2,-6; -1.6,0 1.2,0; -0.6,6 2.2,6"),
    "funkenregen": z("-5.6,8.8 -7.6,3.6; 0,8.8 -2,3.6; 5.6,8.8 3.6,3.6; -2.8,1.6 -4.8,-3.6; 2.8,1.6 0.8,-3.6; 8,1.6 6,-3.6; -8,-8 -4,-6 0,-8.4 4,-6 8,-8"),
    "erdweise": z("-8.6,-8.4 -5,1.4 -2.6,-3.6 0.6,9 3.4,-2.6 5.6,2.6 8.6,-8.4 -8.6,-8.4; 0.4,3 0.2,-4.6"),
    "zerrzeichen": z("-1.8,8.6 -7.8,6 -6.8,-2 -2.6,-6.6; -1.8,8.6 -3.6,3.4 -0.6,0.4 -2.6,-6.6; 2.6,7 7.8,4.6 6.8,-3.4 1.4,-8.6; 2.6,7 0.8,2.6 3.8,-1.4 1.4,-8.6"),
    "wachsschein": z("0,-9 -2.4,-4 2,1 0,8.8; -2.4,-4 -7.4,-1.8 -6.4,3 -2.4,-4; 2,1 7.4,1.6 7.4,6.8 2,1; -0.6,-8 5,-7 6.6,-3"),
    "verstummen": z("-8.8,0 0,5.8 8.8,0 0,-5.8 -8.8,0; -6.6,-8.4 6.6,8.4"),
    "farbraub": z("0,9 5.4,1 4,-4 0,-5.6 -4,-4 -5.4,1 0,9; -8,-8.6 -5,-6.4 -2,-8.6 1,-6.4 4,-8.6 7,-6.4; -2,0 0,-2.4 2,0"),
    "entzeichen": z("-7.6,3 -7.6,7.6 -3,7.6; 3,7.6 7.6,7.6 7.6,3; 7.6,-3 7.6,-7.6 3,-7.6; -3,-7.6 -7.6,-7.6 -7.6,-3; -3,3 3,-3; -3,-3 3,3"),
    "grundrune": z("0,9 9,0 0,-9 -9,0 0,9; 0,5 5,0 0,-5 -5,0 0,5; 0,5 0,9; 0,-5 0,-9; 5,0 9,0; -5,0 -9,0"),
    "gleitschleier": z("-8,1 -5,7 0,9 5,7 8,1 -8,1; -8,1 0,-8 8,1; 0,1 0,-8"),
    "laternenlicht": z("0,9 0,6; -4,6 4,6 5,-5 -5,-5 -4,6; -3,-8 3,-8; 0,3.4 2,-0.4 0,-3 -2,-0.4 0,3.4"),
    "spurschein": z("-8,-1.4 0,4 8,-1.4 0,-6.8 -8,-1.4; 0,9 0,6.4; -5.6,7.6 -4.2,5.2; 5.6,7.6 4.2,5.2") + schieb(RAUTE, 0, -1.4, 0.75),
    "schattensiegel": z("-6,-8 -6,2 0,9 6,2 6,-8; -3.6,0.6 -1.2,-0.4; 3.6,0.6 1.2,-0.4; -6,-8 -2,-5.4 2,-5.4 6,-8"),
    "kletterhauch": z("-8,-8 -3,-8 -3,-3 2,-3 2,2 7,2 7,7; -7,0.6 -1.4,6.2; -5,6.6 -1,6.6 -1,2.6"),
    "nachbildschritt": z("-6.4,5 -8.4,0 -6.4,-5; -2.4,7 -4.8,0 -2.4,-7; 4.4,8.6 8.4,0 4.4,-8.6 0.4,0 4.4,8.6"),
    "leichtschein": z("-4.4,-8.4 4.4,-8.4 4.4,-0.8 -4.4,-0.8 -4.4,-8.4; -4.4,2.4 0,5.4 4.4,2.4; -3,6.4 0,8.8 3,6.4; -4.4,-8.4 4.4,-0.8"),
    "wiederschein": z("0,8.6 8,0 0,-8.6 -8,0 0,8.6; 0,8.6 -1.6,3.4 1.6,0 -1.6,-3.6 0,-8.6; -4.6,1.6 -2,1.6; 2.4,-2 5,-2"),
    "klinkenzauber": z("0,8.8 4.2,6 4.2,3 1.8,1 3.6,-8.4 -3.6,-8.4 -1.8,1 -4.2,3 -4.2,6 0,8.8; 0,-2.6 0,-6"),
    "lockruf": z("-8,0 -3.6,3.6 -3.6,-3.6 -8,0; -0.6,5 1.8,0 -0.6,-5; 3.6,7.8 7,0 3.6,-7.8"),
    "schrumpfschein": dreh(z("0,8.8 0,4.8; -2,6.8 0,4.6 2,6.8"), 4) + RAUTE,
    "formwandel": dreh(z("-6,-1 -6,3.6 0,7.4 5,4.2; 1.6,3.6 5.2,4 5.2,7.8"), 2) + RAUTE,
    "seelenecho": z("-8,-1.4 -5.6,4.4 0,7.4 5.6,4.4 8,-1.4; -4.6,-2.4 -3.2,1.2 0,3 3.2,1.2 4.6,-2.4") + schieb(RAUTE, 0, -5, 0.95),
    "rueckschein": z("-6.4,4 -7.4,-1.6 -3.8,-6.8 2.2,-7.4 7,-3.4 7.2,2.6 3.2,6.8 -2.2,7; 0.8,9.4 -2.4,7 0.6,4.6; 0,3 0,-0.8 3,-2.6"),
    "lichtwand": z("-8,6 8,6 8,-6 -8,-6 -8,6; -8,0 8,0; -3,6 -3,0; 3,6 3,0; 0,0 0,-6"),
    "bannkreis": dreh(z("-2.7,8 2.7,8"), 8) + z("0,4.8 4.4,-3 -4.4,-3 0,4.8"),
    "fesselkanon": schieb(RAUTE, -5, 0, 1.45) + schieb(RAUTE, 5, 0, 1.45) + z("-3.4,0 3.4,0; 0,5.4 0,3; 0,-3 0,-5.4"),
    "schutzkreis": z("-7.6,-7 -7.6,1 -4.6,6.6 0,8.6 4.6,6.6 7.6,1 7.6,-7; 0,-2 0,-7; -3.4,-7 3.4,-7") + schieb(RAUTE, 0, 1, 0.95),
    "nebelsiegel": z("-7,5.4 -1,5.4; 2,5.4 7,5.4; -8.6,1.8 3,1.8; 6,1.8 8.6,1.8; -8.6,-1.8 -5,-1.8; -2,-1.8 8.6,-1.8; -6,-5.4 1,-5.4; 4,-5.4 6.4,-5.4"),
    "echokoeder": z("0,9 0,2.6; -2.6,5 0,2.2 2.6,5; -4.4,-2.4 0,0.2 4.4,-2.4 0,-5 -4.4,-2.4; -7.6,-4.6 0,-8.8 7.6,-4.6"),
    "spiegelbild": schieb(PERSON, -4.2, 0) + schieb(PERSON, 4.2, 0) + z("0,7 0,3.4; 0,1.6 0,-2"),
    "belebung": z("-4.4,8.4 4.4,8.4 4.4,2.8 -4.4,2.8 -4.4,8.4; -2,5.6 2,5.6; -7.6,0.6 7.6,0.6 4.6,-8 -4.6,-8 -7.6,0.6; 0,-1.6 0,-6"),
    "stummer_kreis": schieb(RAUTE, 0, 5.4, 1.05) + schieb(RAUTE, -5, -3.4, 1.05) + schieb(RAUTE, 5, -3.4, 1.05) + z("-2.6,2.4 -4,0.2; 2.6,2.4 4,0.2; -2,-3.4 2,-3.4; -4,-8 4,-8"),
    "unbekannt": z("0,8.6 6.4,2.6 0,-3.4 -6.4,2.6 0,8.6; 0,-3.4 0,-8.6; 0,5 0,0.4"),
}
LEBEN = [z(t) for t in (
    "-3.6,-8.6 -3.6,8.6 3.6,3.6 -3.6,-1", "0,8.6 4.2,3 0,-2.4 -4.2,3 0,8.6; 0,-2.4 0,-8.6", "-3.8,8.6 3.8,-8.6; 3.8,8.6 -3.8,-8.6",
    "-4,-8.6 -4,8.6 4,-8.6 4,8.6", "-3,8.6 -3,-8.6; -3,5 3.6,1; -3,-1.6 3.6,-5.6", "0,8.6 0,-8.6; 0,5 4,0 0,-5 -4,0 0,5",
    "-4,-8.6 -4,4.6 0,8.6 4,4.6 4,-8.6; -4,-2 4,-2", "3.4,8.6 -3.6,0 3.4,-8.6; -3.6,0 3.6,0", "-4.2,-8.6 -4.2,8.6 0,3 4.2,8.6 4.2,-8.6",
    "0,8.6 4.2,0 0,-8.6 -4.2,0 0,8.6; -1.4,0 1.4,0")]
ZELLEN = list(SIEGEL) + ["leer", "fuellung", "hof"] + ["leben%d" % i for i in range(10)]
assert len(ZELLEN) <= N * ZEILEN


def maske(striche, groesse, k, breite):
    """Meißelstriche, vierfach geglättet. k = Pixel je Einheit; spitze Enden."""
    q = 3
    b = Image.new("L", (groesse * q, groesse * q))
    d = ImageDraw.Draw(b)
    um = lambda p: ((groesse / 2 + p[0] * k) * q, (groesse / 2 - p[1] * k) * q)
    r = breite * q / 2
    for s in striche:
        pts = [um(p) for p in s]
        zu = pts[0] == pts[-1]
        d.line(pts, fill=255, width=round(2 * r))
        for i, p in enumerate(pts):                         # Gehrung: kleine Raute statt runder Ecke
            if zu or 0 < i < len(pts) - 1:
                d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=255)
        if not zu:
            for a, c in ((pts[0], pts[1]), (pts[-1], pts[-2])):
                l = math.dist(a, c) or 1
                u = ((a[0] - c[0]) / l, (a[1] - c[1]) / l)
                d.polygon([(a[0] - u[1] * r, a[1] + u[0] * r), (a[0] + u[1] * r, a[1] - u[0] * r), (a[0] + u[0] * r * 1.7, a[1] + u[1] * r * 1.7)], fill=255)
    return np.asarray(b.resize((groesse, groesse), Image.LANCZOS), np.float32) / 255


def rausch(form, *stufen, saat=0):
    g = np.random.default_rng(saat)
    out = np.zeros(form, np.float32)
    for sigma, staerke in stufen:
        n = ndimage.gaussian_filter(g.standard_normal(form).astype(np.float32), sigma, mode="wrap")
        out += n / n.std() * staerke
    return out


glatt = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def kerbe(m, tiefe, breite):
    """V-Kerbe: zur Mitte des Strichs hin tiefer."""
    return -tiefe * np.clip(ndimage.distance_transform_edt(m > 0.5) / (breite / 2), 0, 1)


def zelle(name, saat):
    """Höhe (Pixel), Metall 0–1, Form 0/1, Licht 0–1 einer Zelle."""
    y, x = np.mgrid[0:Z, 0:Z].astype(np.float32)
    x, y = (x - Z / 2 + 0.5) / (Z / 2), (y - Z / 2 + 0.5) / (Z / 2)
    stein = rausch((Z, Z), (34, 1.6), (9, 0.8), (3, 0.2), saat=saat)
    if name.startswith("leben"):
        d = np.maximum(np.abs(x) / 0.56, (np.abs(x) * 0.42 + np.abs(y)) / 0.98)      # schmales Täfelchen mit Spitzen
        striche, k, breite = LEBEN[int(name[5:])], 16.5, 27
    else:
        d = (np.abs(x) + np.abs(y)) / 0.965
        striche = SIEGEL.get(name, [])
        k, breite = min(14.6, 183 / max((abs(a) + abs(b) for s in striche for a, b in s), default=1)), 21      # Ecken bleiben im Stein
    form = d < 1
    rahmen = glatt(0.865, 0.885, d) * (1 - glatt(0.985, 1.0, d))
    h = 15 * np.sqrt(np.clip(1 - ((d - 0.932) / 0.066) ** 2, 0, 1)) * (rahmen > 0)
    innen = d <= 0.865
    h = np.where(innen, stein - 5 + 5 * glatt(0.865, 0.80, d) - 9 * np.exp(-((d - 0.852) / 0.012) ** 2), h)
    if not name.startswith("leben"):
        fein = np.exp(-((d - 0.76) / 0.007) ** 2)                                     # feine zweite Ritzlinie, an den Seitenmitten unterbrochen
        h -= 5 * fein * (np.abs(np.abs(x) - np.abs(y)) > 0.16) * innen
    m = maske(striche, Z, k, breite) if striche else np.zeros((Z, Z), np.float32)
    h += kerbe(m, 17, breite)
    return h, (rahmen > 0.5).astype(np.float32), form, m, d


def atlas(ziel):
    form = (ZEILEN * Z, N * Z)
    hoehe, metall, ok, licht = np.zeros(form, np.float32), np.zeros(form, np.float32), np.zeros(form, bool), np.zeros(form, np.float32)
    schein = np.zeros(form, np.float32)
    for i, name in enumerate(ZELLEN):
        s = np.s_[i // N * Z:(i // N + 1) * Z, i % N * Z:(i % N + 1) * Z]
        h, me, fo, m, d = zelle(name, i + 1)
        hoehe[s], metall[s], ok[s], licht[s] = h, me, fo, m
        if name == "fuellung":                              # Licht im Stein: wolkig, zum Rand hin kräftiger
            wolke = np.clip(0.62 + 0.2 * rausch((Z, Z), (46, 1), (16, 0.45), saat=99), 0.15, 1)
            schein[s] = wolke * (0.5 + 0.5 * glatt(0.2, 0.86, d)) * (1 - glatt(0.845, 0.87, d))
            ok[s] = False
        elif name == "hof":                                 # weicher Schein hinter einem gewählten Stein (Stein = halbe Zelle)
            yy, xx = np.abs(np.mgrid[0:Z, 0:Z] - Z / 2 + 0.5) / (Z / 2)
            schein[s] = np.clip(1 - np.clip((xx + yy - 0.55) / 0.42, 0, 1), 0, 1) ** 2
            ok[s] = False
        else:
            halo = np.clip(ndimage.gaussian_filter(m, 9) * 1.1 + ndimage.gaussian_filter(m, 26) * 1.0, 0, 1)
            schein[s] = halo * (1 - glatt(0.92, 1.0, np.maximum(np.abs(np.linspace(-1, 1, Z))[None], np.abs(np.linspace(-1, 1, Z))[:, None])))
    for a, n in ((licht, "Rune"), (schein, "Schein")):
        g = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((2048, 4096), Image.LANCZOS))
        Image.fromarray(np.dstack([g] * 4)).save(ziel / f"T_HUD_{n}.png")
    np.savez(ziel / "steine.npz", hoehe=hoehe, metall=metall, form=ok, kerbe=licht)


def kreis(ziel, n=1536):
    """Großer Runenkreis fürs Zauberbuch: Steinscheibe, Messingringe, 24 Runen, sechs Fassungen, stille Mitte."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = (x - n / 2 + 0.5) / (n / 2), (y - n / 2 + 0.5) / (n / 2)
    r = np.hypot(x, y)
    h = rausch((n, n), (70, 2.2), (14, 1.0), (3.4, 0.2), saat=7)
    metall = np.zeros((n, n), np.float32)
    for mitte, halb, hoch in ((0.965, 0.016, 15), (0.80, 0.007, 8), (0.40, 0.010, 11)):
        t = np.clip(1 - ((r - mitte) / halb) ** 2, 0, 1)
        h = np.where(t > 0, hoch * np.sqrt(t), h)
        metall[t > 0] = 1
    h -= 10 * glatt(0.40, 0.37, r) * (metall == 0)
    linien = Image.new("L", (n * 2, n * 2))
    d = ImageDraw.Draw(linien)
    ecke = lambda grad, rad: (n + math.sin(math.radians(grad)) * rad * n, n - math.cos(math.radians(grad)) * rad * n)
    for g in range(0, 360, 60):
        d.line([ecke(g, 0.41), ecke(g, 0.79)], fill=255, width=8)            # Lichtbahn von der Mitte zur Fassung
        d.line([ecke(g, 0.60), ecke(g + 60, 0.60)], fill=255, width=6)
    linien = np.asarray(linien.resize((n, n), Image.LANCZOS), np.float32) / 255
    runen = np.zeros((n, n), np.float32)
    zeichen, bau = 100, LEBEN
    for i in range(30):
        g = 6 + i * 12
        m = Image.fromarray((maske(bau[(i * 7) % 10], zeichen, 4.6, 7.5) * 255).astype(np.uint8)).rotate(-g, Image.BICUBIC)
        cx, cy = n / 2 + math.sin(math.radians(g)) * 0.883 * n / 2, n / 2 - math.cos(math.radians(g)) * 0.883 * n / 2
        s = np.s_[round(cy - zeichen / 2):round(cy - zeichen / 2) + zeichen, round(cx - zeichen / 2):round(cx - zeichen / 2) + zeichen]
        runen[s] = np.maximum(runen[s], np.asarray(m, np.float32) / 255)
    for g in range(0, 360, 60):                                              # Fassungen: vertiefte Raute mit Messingrand
        cx, cy = math.sin(math.radians(g)) * 0.60, -math.cos(math.radians(g)) * 0.60
        q = (np.abs(x - cx) + np.abs(y - cy)) / 0.205
        t = np.clip(1 - ((q - 0.955) / 0.045) ** 2, 0, 1)
        h = np.where(q < 0.92, -14, np.where(t > 0, 12 * np.sqrt(t), h))
        metall = np.where(t > 0, 1, np.where(q < 0.92, 0, metall)).astype(np.float32)
        linien[q < 1] = 0
    kerben = np.maximum(runen, linien) * (metall < 0.5)
    h += kerbe(kerben, 12, 8)
    np.savez(ziel / "kreis.npz", hoehe=h, metall=metall, form=r < 0.981, kerbe=kerben)
    licht = np.clip(kerben + ndimage.gaussian_filter(kerben, 5) * 0.9 + ndimage.gaussian_filter(kerben, 16) * 0.8, 0, 1)
    g = np.asarray(Image.fromarray((licht * 255).astype(np.uint8)).resize((2048, 2048), Image.LANCZOS))
    Image.fromarray(np.dstack([g] * 4)).save(ziel / "T_HUD_KreisLicht.png")


if __name__ == "__main__":
    aus = Path(sys.argv[1])
    aus.mkdir(parents=True, exist_ok=True)
    atlas(aus)
    kreis(aus)
    (Path(__file__).resolve().parents[2] / "Content/Data/Art/HudRunen.json").write_text(json.dumps({"spalten": N, "zellen": ZELLEN}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("HUD", len(ZELLEN), "Zellen")
