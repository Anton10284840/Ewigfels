"""
Baukasten für die drei Wälder: Bäume (Holz und Laub getrennt, damit nur das Holz im Weg steht), Pflanzen, Pilze, Blickfänge,
Gelände und Bach. Eigene Arbeit, keine Fremdteile. Farben und Materialien stehen in Waelder.json ("stoffe").

  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/wald_bauteile.py -- <Zielordner> [Teil,Teil]

Maße in Metern. Eckenfarbe: R, G = Zufall je Blatt/Ast, B = wie stark es sich im Wind bewegt (Blätter) oder leuchtet (Glimm).
Danach im Editor: Scripts/Python/build_waelder.py. Vorschau ohne Unreal: wald_vorschau.py.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector, noise

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "..", "Python")]
import akademie_bauteile as ab  # noqa: E402
import wald_plan as wp  # noqa: E402
from akademie_bauteile import Teil  # noqa: E402

ab.MATS += [m for m in wp.lade()["stoffe"] if m not in ab.MATS]
ab.MI.update({n: i for i, n in enumerate(ab.MATS)})
T2, OBEN = 2 * math.pi, Vector((0, 0, 1))
r = random.Random(1)   # je Teil neu gesät


# ---------- Werkzeug ----------

def rausch(p, f=1.0, s=0.0):
    return noise.noise(Vector(p) * f + Vector((s, 1.7 * s, -s)))


def richtung():
    while True:
        v = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))
        if 0.1 < v.length < 1:
            return v.normalized()


def kreis(a, z=0.0):
    return Vector((math.cos(a), math.sin(a), z))


def verfeinert(werte, f):
    """Zwischenwerte auf einer weichen Kurve (Catmull-Rom), für Punkte und Radien."""
    out, n = [], len(werte)
    for i in range(n - 1):
        a, b, c, d = werte[max(i - 1, 0)], werte[i], werte[i + 1], werte[min(i + 2, n - 1)]
        for k in range(f):
            t = k / f
            out.append(b + (c - a) * 0.5 * t + (a * 2 - b * 5 + c * 4 - d) * 0.5 * t * t + (b * 3 - a - c * 3 + d) * 0.5 * t * t * t)
    return out + [werte[-1]]


def ast_form(t, punkte, radien, mat, segs=9, knorrig=0.0, rillen=0, borke=0.0):
    """Runder Ast durch die Punkte. radien = (Anfang, Ende) oder Liste; rillen = Längswülste alter Stämme;
    borke = Tiefe der Rindenfurchen als echte Form (verfeinert den Ast, nur für Stämme nah am Weg)."""
    n, vs, m = None, [], len(punkte)
    if isinstance(radien, tuple):
        radien = [radien[0] + (radien[1] - radien[0]) * i / (m - 1) for i in range(m)]
    fein = 4 if borke else 1
    if borke:
        punkte, radien = verfeinert(punkte, fein), verfeinert(radien, fein)
        m = len(punkte)
    s0 = r.random() * 40
    for i, q in enumerate(punkte):
        w = (punkte[min(i + 1, m - 1)] - punkte[max(i - 1, 0)]).normalized()
        n = (n - w * n.dot(w)).normalized() if n else w.orthogonal().normalized()
        b = w.cross(n)
        for k in range(segs):
            a = T2 * k / segs
            h = i / fein
            e = 1 + knorrig * rausch((math.cos(a), math.sin(a), h * 0.35), 1.3, s0) + (0.09 * math.sin(a * rillen + h * 0.12 + s0) if rillen else 0)
            if borke:   # lange Furchen, dazwischen quer gerissene Schuppen
                furche = 1 - abs(rausch((math.cos(a) * 2.1, math.sin(a) * 2.1, h * 0.22), 1.7, s0 + 9)) * 3.2
                e += borke * (0.5 * rausch((math.cos(a) * 3, math.sin(a) * 3, h * 0.9), 1.9, s0 + 5) - max(furche, 0) ** 2)
            vs.append(q + (n * math.cos(a) + b * math.sin(a)) * radien[i] * e)
    fs = [[i * segs + k, i * segs + (k + 1) % segs, (i + 1) * segs + (k + 1) % segs, (i + 1) * segs + k] for i in range(m - 1) for k in range(segs)]
    fs.append([(m - 1) * segs + k for k in range(segs)])
    t.add(vs, fs, mat, (r.random(), r.random(), 0.0), True)


def blatt(t, p, n, d, s, mat, breit=0.32, wind=1.0, rund=False):
    """Blatt aus zwei Dreiecken mit Knick, für Baumkronen; rund = acht Ecken, wenn man nah herankommt."""
    n, d = n.normalized(), d.normalized()
    q = n.cross(d)
    if q.length < 1e-3:
        return
    q = q.normalized() * breit * s
    m = p + d * s * 0.45 - n * 0.06 * s
    c = (r.random(), r.random(), wind)
    if rund:
        rand = lambda sg: [p + d * s * v - n * 0.06 * s * k + q * sg * k for v, k in ((0.1, 0.6), (0.32, 1.0), (0.62, 0.62))]
        a, b = rand(1), rand(-1)
        t.add([p, *a, p + d * s, *b[::-1]], [[0, 1, 2, 3, 4], [0, 4, 5, 6, 7]], mat, c)
        return
    t.add([p, m + q, p + d * s, m - q], [[0, 1, 2], [0, 2, 3]], mat, c)


def halm(t, p, h, mat, breit=0.006, wind=1.0, biegen=0.5):
    a = r.random() * T2
    d, w = kreis(a), kreis(a + math.pi / 2) * breit
    k, c = biegen * h * r.uniform(0.3, 1.2), (r.random(), r.random())
    q = [p + d * k * v * v + OBEN * h * (v - 0.12 * v * v) for v in (0, 0.4, 0.75, 1)]
    vs = [q[0] - w, q[0] + w, q[1] - w, q[1] + w, q[2] - w * 0.6, q[2] + w * 0.6, q[3]]
    t.add(vs, [[0, 1, 3, 2], [2, 3, 5, 4], [4, 5, 6]], mat)
    f = lambda v: (*c, v * wind)
    t.c[-3:] = [(f(0), f(0), f(0.4), f(0.4)), (f(0.4), f(0.4), f(0.75), f(0.75)), (f(0.75), f(0.75), f(1))]


def bluete(t, p, n, s, mat, blaetter=5, offen=0.8, breit=0.3, mitte=None):
    n = n.normalized()
    u = n.orthogonal().normalized()
    v, a0, c = n.cross(u), r.random() * T2, (r.random(), r.random(), 1.0)
    for i in range(blaetter):
        a = a0 + T2 * i / blaetter
        d = ((u * math.cos(a) + v * math.sin(a)) * offen + n * (1 - offen)).normalized()
        q = n.cross(d).normalized() * breit * s
        t.add([p, p + d * s * 0.5 + q, p + d * s * 0.95 + q * 0.6, p + d * s, p + d * s * 0.95 - q * 0.6, p + d * s * 0.5 - q], [[0, 1, 2, 3, 4, 5]], mat, c)
    if mitte:
        dreh(t, [(s * 0.2, 0), (s * 0.16, s * 0.1), (0.001, s * 0.13)], p + n * 0.004, mitte, 7, n, (0.5, 0.5, 1.0))


def dreh(t, prof, ort, mat, segs=16, achse=OBEN, farbe=None, beule=0.0, glut=None):
    """Drehkörper um achse; prof = [(Radius, Höhe)]. glut = Leuchtstärke je Profilpunkt (Eckenfarbe B)."""
    m = OBEN.rotation_difference(achse).to_matrix()
    s0 = r.random() * 30
    vs = []
    for rad, z in prof:
        for k in range(segs):
            a = T2 * k / segs
            e = 1 + beule * rausch((math.cos(a), math.sin(a), z * 2), 1.2, s0)
            vs.append(ort + m @ Vector((rad * e * math.cos(a), rad * e * math.sin(a), z)))
    f = [[i * segs + k, i * segs + (k + 1) % segs, (i + 1) * segs + (k + 1) % segs, (i + 1) * segs + k] for i in range(len(prof) - 1) for k in range(segs)]
    c = farbe or (r.random(), r.random(), 0.0)
    n = len(t.f)
    t.add(vs, f, mat, c, True)
    if glut:
        t.c[n:] = [tuple((c[0], c[1], glut[i // segs + (0 if j < 2 else 1)]) for j in range(4)) for i in range(len(f))]


def moospolster(t, p, s, mat="Moos"):
    for _ in range(round(90 * s)):
        a, d = r.random() * T2, abs(r.gauss(0, s * 0.45))
        halm(t, p + kreis(a) * d + OBEN * 0.03 * (1 - d / s), r.uniform(0.02, 0.06), mat, 0.006, 0, 0.8)


def haengend(t, p, lang, mat, dicht=26, s=(0.05, 0.09), licht=None):
    """Ranke, die frei herabhängt; licht = Material der leuchtenden Knospen."""
    a = r.random() * T2
    pts = [p + kreis(a) * 0.12 * math.sin(k * 0.7) * k / 10 - OBEN * lang * k / 10 for k in range(11)]
    ast_form(t, pts, (0.008, 0.003), mat, 4)
    for _ in range(round(lang * dicht)):
        v = r.random()
        blatt(t, pts[int(v * 10)] + richtung() * 0.03, richtung(), richtung() * 0.7 - OBEN, r.uniform(*s), mat, 0.3, 0.3 + 0.7 * v)
    for _ in range(round(lang * 2.2) if licht else 0):
        v = r.uniform(0.25, 1)
        q = pts[int(v * 10)] + richtung() * 0.04
        g = r.uniform(0.02, 0.038)
        dreh(t, [(0.002, 0), (g * 0.7, -g * 0.5), (g, -g * 1.5), (g * 0.8, -g * 2.3), (0.002, -g * 2.6)], q, licht, 7, farbe=(r.random(), r.random(), 1.0))


# ---------- Bäume ----------

def zweige(holz, laub, p, d, rad, lang, stufe, a):
    """Verzweigung; a = Bauplan der Baumart: krumm, zug (nach oben/unten), kinder, offen, kuerzer, stufen, blaetter(...)."""
    n = 8 if stufe == 0 else 6
    pts = [p]
    for i in range(n):
        d = (d + richtung() * a["krumm"] * (1 + 0.4 * stufe) + OBEN * a["zug"][min(stufe, len(a["zug"]) - 1)]).normalized()
        pts.append(pts[-1] + d * lang / n)
    ende = a["stufen"] - 1
    ast_form(holz, pts, (rad, rad * (0.62 if stufe < ende else 0.25)), a["rinde"], ((20, 14) if a.get("borke") and stufe < 2 else (12, 9, 7, 5, 4))[min(stufe, 4)], 0.25 if stufe < 2 else 0,
             borke=a.get("borke", 0) if stufe < 2 else 0)
    if stufe >= ende - a.get("frueh", 1):
        a["blaetter"](laub, pts, stufe == ende)
    if stufe == ende:
        return
    a0 = r.random() * T2
    for k in range(a["kinder"][stufe]):
        w = a0 + T2 * (k + r.uniform(-0.25, 0.25)) / a["kinder"][stufe]
        seite = Matrix.Rotation(w, 3, d) @ d.orthogonal().normalized()
        start = pts[-1] if k < 2 else pts[r.randrange(max(1, n // 3), n)]
        zweige(holz, laub, start, (d + seite * a["offen"] * r.uniform(0.7, 1.25)).normalized(), rad * r.uniform(0.5, 0.62), lang * a["kuerzer"] * r.uniform(0.75, 1.2), stufe + 1, a)


def buschig(mat, zahl, s, streu, haengt=0.3):
    """Blätter rund um einen Zweig."""
    def los(t, pts, spitze):
        for _ in range(zahl if spitze else zahl // 3):
            i = r.randrange(1, len(pts))
            p = pts[i - 1].lerp(pts[i], r.random()) + richtung() * abs(r.gauss(0, streu))
            blatt(t, p, richtung() + OBEN * 0.9, richtung() + (pts[-1] - pts[0]).normalized() * 0.6 - OBEN * haengt, r.uniform(*s), mat)
    return los


def wurzeln(t, zahl, rad, weit, mat, hoch=0.5, borke=0.0):
    for k in range(zahl):
        a, l = T2 * (k + r.uniform(-0.3, 0.3)) / zahl, r.uniform(0.6, 1.2) * weit
        q = [kreis(a + r.uniform(-0.12, 0.12) * i) * (rad * 0.5 + (l + rad) * v) + OBEN * (hoch * (1 - v) ** 2.6 - 0.12 * v * 1.6 + 0.05) for i, v in enumerate([j / 8 for j in range(9)])]
        ast_form(t, q, (rad * 0.42, rad * 0.08), mat, 16 if borke else 9, 0.35, borke=borke)


def bewuchs(t, pts, rad, seite, zahl):
    """Efeublätter, die in Büscheln an der Rinde kleben; seite = Wetterseite."""
    mitten = [r.randrange(len(pts)) for _ in range(4)]
    for _ in range(zahl):
        i = min(max(round(r.gauss(r.choice(mitten), 1.6)), 0), len(pts) - 1)
        n = (seite + richtung() * 0.9).normalized()
        blatt(t, pts[i] + n * rad[i] * 1.02 + richtung() * 0.05, n + richtung() * 0.4, richtung() * 0.6 - OBEN, r.uniform(0.07, 0.13), "Ranke", 0.42, 0.25)


def baumpilze(t, pts, rad, aussen, hell):
    """Treppe aus Porlingen am Stamm, Unterseite leuchtet beim Runenbaum."""
    for p, q, w in zip(pts, rad, aussen):   # aussen = Richtung vom Stamm weg
        if r.random() < 0.3:
            continue
        n, g = kreis(w + r.uniform(-0.5, 0.5)), r.choice((0.1, 0.16, 0.22, 0.3)) * r.uniform(0.85, 1.15)
        o = p + n * q * 0.6 + OBEN * r.uniform(-0.16, 0.16)
        for prof, mat, glut in (([(1.0, 0.0), (0.97, 0.07), (0.7, 0.2), (0.3, 0.29), (0.01, 0.31)], "PilzNacht", [0.8, 0.45, 0.12, 0.04, 0.0]),
                                ([(0.98, 0.0), (0.5, -0.07), (0.01, -0.1)], "Glimm" if hell else "PilzStiel", [0.8, 0.5, 0.2])):
            dreh(t, [(a * g, z * g) for a, z in prof], o, mat, 16, (OBEN + n * 0.12).normalized(), beule=0.16, glut=glut)


def raunbaum(glut):
    """Uralter Baum aus verdrehten Strängen, 17 m. glut: aus den Spalten scheint Runenlicht."""
    holz, laub = Teil(), Teil()
    n, hoch, a0 = (8 if glut else 10), r.uniform(6.2, 7.2), r.random() * T2
    drall = r.choice((-1, 1)) * r.uniform(1.5, 2.1)
    neig = kreis(r.random() * T2) * 0.9
    plan = {"krumm": 0.14, "zug": (0.05, 0.07, 0.05), "kinder": (3, 4, 4), "offen": 0.9, "kuerzer": 0.62, "stufen": 4, "rinde": "RindeRaun",
            "blaetter": buschig("LaubRaun", 150, (0.13, 0.22), 0.3)}
    for k in range(n):
        a, dick = a0 + T2 * (k + r.uniform(-0.2, 0.2)) / n, r.uniform(0.2, 0.36)
        lang, dreher = r.uniform(1.6, 3.6), r.uniform(-0.5, 0.5)
        pts, rad = [], []
        for v in [j / 7 for j in range(7)]:   # Wurzel, die flach ausläuft
            pts.append(kreis(a + dreher * (1 - v)) * (1.05 + lang * (1 - v) ** 1.3) + OBEN * (0.75 * v ** 2.4 - 0.22 * (1 - v)))
            rad.append(dick * (0.18 + 0.8 * v))
        for v in [j / 22 for j in range(23)]:
            m = neig * v ** 1.6 + OBEN * (0.75 + v * hoch)
            quer = (1.05 - 0.34 * glatt(v * 2.2) + 0.25 * v ** 3) * (1 + 0.10 * math.sin(v * 9 + k * 2.4))
            pts.append(m + kreis(a + drall * v) * quer + richtung() * 0.03)
            rad.append(dick * (1 - 0.32 * v))
        ast_form(holz, pts, rad, "RindeRaun", 30, 0.55, 5, 0.13)
        bewuchs(laub, pts[4:22], rad[4:22], kreis(a), 70 if k % 2 else 25)
        if k % 3 == 0:
            baumpilze(laub, pts[9:17], rad[9:17], [a + drall * (2 + i) / 22 for i in range(8)], glut)
        d = (kreis(a + drall) * r.uniform(0.7, 1.3) + OBEN * r.uniform(0.5, 1.0)).normalized()
        zweige(holz, laub, pts[-1], d, dick * 0.72, r.uniform(2.6, 3.4), 0, plan)
    if glut:
        m = lambda v: neig * v ** 1.6 + OBEN * (0.3 + v * hoch)
        ast_form(holz, [m(j / 12) for j in range(9)], [0.5, 0.52, 0.45, 0.4, 0.36, 0.33, 0.3, 0.22, 0.05], "Glimm", 12)
        holz.c[-1:] = [(0.5, 0.5, 1.0)]
        holz.c = [(0.5, 0.5, 1.0) if holz.m[i] == ab.MI["Glimm"] else c for i, c in enumerate(holz.c)]
    for _ in range(26):   # Vorhang aus Ranken
        q = Vector(laub.v[r.randrange(len(laub.v))])
        if q.z > 6:
            haengend(laub, q, r.uniform(1.2, 3.2), "Ranke", 22, licht="Glimm" if glut and r.random() < 0.6 else None)
    return holz, laub


def glatt(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def birke():
    """Birke, 11 bis 14 m, ein bis drei schlanke Stämme, Zweige hängen."""
    holz, laub = Teil(), Teil()

    def laubwerk(t, pts, spitze):
        for _ in range(6 if spitze else 2):
            p = r.choice(pts[2:])
            weg = kreis(r.random() * T2) * r.uniform(0.15, 0.5)
            lang = r.uniform(0.7, 2.0)
            q = [p + weg * math.sin(v * 1.6) - OBEN * lang * v ** 1.3 for v in [i / 7 for i in range(8)]]
            ast_form(holz, q, (0.008, 0.002), "RindeZweig", 3)
            for _ in range(round(lang * 52)):
                v = r.random() * 6.99
                blatt(t, q[int(v)].lerp(q[int(v) + 1], v % 1) + richtung() * 0.06, richtung() + OBEN * 0.4, richtung() * 0.8 - OBEN, r.uniform(0.06, 0.1), "LaubBirke", 0.42, v / 7, True)
    zahl = r.choice((1, 2, 2, 3))
    for k in range(zahl):
        a = T2 * k / zahl + r.random()
        d, hoch, rad = (OBEN + kreis(a) * (0.13 * (zahl > 1) + 0.03)).normalized(), r.uniform(10.5, 13.5), r.uniform(0.13, 0.19)
        pts = [kreis(a) * 0.17 * (zahl > 1) - OBEN * 0.25]
        for i in range(18):
            d = (d + richtung() * 0.045 + OBEN * 0.03).normalized()
            pts.append(pts[-1] + d * hoch / 18)
        ast_form(holz, pts, [rad * (1.35 if i == 0 else 1.1 if i == 1 else 1 - 0.85 * i / 18) for i in range(19)], "RindeBirke", 12, 0.12)
        plan = {"krumm": 0.10, "zug": (0.06, -0.02), "kinder": (4, 3), "offen": 0.65, "kuerzer": 0.6, "stufen": 3, "rinde": "RindeZweig", "blaetter": laubwerk, "frueh": 2}
        for i in range(5, 19):
            for _ in range(1 if i < 8 or zahl > 2 else 2):
                v = i / 18
                w = kreis(r.random() * T2)
                zweige(holz, laub, pts[i].lerp(pts[i - 1], r.random()), (w + OBEN * r.uniform(0.5, 1.1)).normalized(), rad * 0.3 * (1.15 - 0.7 * v), 2.3 * (1.2 - 0.75 * v) * r.uniform(0.8, 1.2), 1, plan)
    wurzeln(holz, 5, 0.15, 0.5, "RindeBirke", 0.25)
    return holz, laub


def dornbaum():
    """Toter, verdrehter Baum, 8 bis 11 m, greift mit krallenartigen Ästen über den Weg (Richtung +x). Graue Bartflechten."""
    holz, laub = Teil(), Teil()

    def flechten(t, pts, spitze):
        for _ in range(3 if spitze else 1):
            if r.random() < 0.55:
                p = r.choice(pts[1:])
                l = abs(r.gauss(0.35, 0.3)) + 0.15
                for _ in range(16):
                    a = r.random() * T2
                    o, w = p + kreis(a) * r.uniform(0, 0.06), kreis(a + 1.57) * r.uniform(0.004, 0.012)
                    ll = l * r.uniform(0.4, 1.2)
                    e, c = o + kreis(a) * 0.05 - OBEN * ll, (r.random(), r.random())
                    t.add([o - w, o + w, e], [[0, 1, 2]], "Flechte")
                    t.c[-1] = ((*c, 0), (*c, 0), (*c, 1.0))
    neig = Vector((r.uniform(0.2, 0.5), r.uniform(-0.3, 0.3), 1)).normalized()
    hoch, dick = r.uniform(4.2, 5.6), r.uniform(0.36, 0.5)
    pts, d, w = [Vector((0, 0, -0.3))], neig, r.random() * T2
    for i in range(16):
        d = (d + kreis(w + i * 0.75) * 0.17 + richtung() * 0.07 + OBEN * 0.06).normalized()
        pts.append(pts[-1] + d * hoch / 16)
    ast_form(holz, pts, [dick * ((1.5, 1.2, 1.05)[i] if i < 3 else 1 - 0.5 * i / 16) for i in range(17)], "RindeDorn", 34, 0.7, 4, 0.15)
    plan = {"krumm": 0.33, "zug": (0.05, -0.05, -0.13, -0.16), "kinder": (3, 3, 3), "offen": 0.95, "kuerzer": 0.66, "stufen": 4, "rinde": "RindeDorn", "borke": 0.13, "blaetter": flechten, "frueh": 1}
    for i, a in ((16, 0.2), (16, 2.3), (16, 4.3), (13, -0.35), (11, 1.4), (9, 3.4), (12, 5.0)):
        a += r.uniform(-0.35, 0.35)
        zug = 1.25 if math.cos(a) > 0.6 else 0.85
        zweige(holz, laub, pts[i], (kreis(a) + OBEN * r.uniform(0.15, 0.9)).normalized(), dick * 0.42, 2.5 * zug * r.uniform(0.8, 1.2), 0, plan)
    wurzeln(holz, 8, dick * 1.25, 1.7, "RindeDorn", 0.75, 0.13)
    return holz, laub


def kahlfichte():
    """Hohe, halb abgestorbene Fichte, 16 bis 20 m: unten tote Aststümpfe, oben dunkle Nadeln."""
    holz, laub = Teil(), Teil()
    hoch, rad = r.uniform(16, 20), r.uniform(0.2, 0.27)
    schief = kreis(r.random() * T2) * r.uniform(0.2, 0.9)
    mitte = lambda v: schief * v * v + OBEN * (hoch * v - 0.3)
    ast_form(holz, [mitte(i / 14) for i in range(15)], [rad * (1.5 if i == 0 else 1.02 - 0.97 * i / 14) for i in range(15)], "RindeDorn", 10, 0.2)
    v = 0.1
    while v < 0.985:
        gruen = v > 0.42 and r.random() < 0.88
        for _ in range(5 if gruen else 2):
            a = r.random() * T2
            l = (3.0 * (1.05 - v) ** 0.8 + 0.25) * r.uniform(0.75, 1.15) if gruen else r.uniform(0.3, 1.7)
            q = [mitte(v) + kreis(a) * l * u + OBEN * l * (0.10 * u - 0.42 * u * u + 0.18 * u ** 4) for u in [i / 6 for i in range(7)]]
            ast_form(holz, q, (0.035 * (1.2 - v), 0.006), "RindeDorn", 4)
            if gruen:
                for _ in range(round(l * 95)):
                    u = r.uniform(0.12, 1) ** 0.8 * 5.99
                    p = q[int(u)].lerp(q[int(u) + 1], u % 1)
                    seite = kreis(a + r.choice((-1, 1)) * r.uniform(0.5, 1.2))
                    blatt(laub, p, OBEN + richtung() * 0.4, seite - OBEN * r.uniform(0.25, 0.9), r.uniform(0.16, 0.34) * (1.1 - 0.4 * u / 6), "LaubNadel", 0.13, 0.4)
        v += 0.016 if gruen else 0.03
    wurzeln(holz, 6, rad * 1.2, 0.8, "RindeDorn", 0.35)
    return holz, laub


LATERNEN = ("LichtRot", "LichtGelb", "LichtBlau", "LichtGruen")


def schaukelbaum():
    """Riesige alte Linde, 14 m, mit Schaukel, bunten Laternen und Wimpeln: Blickfang des fröhlichen Waldes."""
    holz, laub = Teil(), Teil()
    stamm = [Vector((0.12 * math.sin(i * 0.5), 0.1 * math.cos(i * 0.6), -0.3 + i * 0.36)) for i in range(12)]
    ast_form(holz, stamm, [1.15, 0.98, 0.88, 0.82, 0.78, 0.76, 0.75, 0.75, 0.76, 0.78, 0.8, 0.7], "RindeLinde", 56, 0.35, 7, 0.09)
    wurzeln(holz, 9, 0.95, 1.9, "RindeLinde", 0.8, 0.12)
    plan = {"krumm": 0.13, "zug": (0.04, 0.06, 0.02, -0.03), "kinder": (4, 4, 4, 0), "offen": 0.85, "kuerzer": 0.64, "stufen": 4, "rinde": "RindeLinde",
            "blaetter": buschig("LaubLinde", 120, (0.13, 0.2), 0.34)}
    kopf, haken = stamm[-1], []
    for k in range(8):
        a = T2 * k / 8 + 0.1
        d = (kreis(a) + OBEN * (0.75 if k % 2 else 1.6)).normalized()
        zweige(holz, laub, kopf - OBEN * 0.3 * (k % 3), d, 0.36, r.uniform(3.2, 4.0), 0, plan)
    zweige(holz, laub, kopf, Vector((0.1, 0, 1)), 0.4, 3.4, 0, plan)
    arme = []
    for a in (-math.pi / 2, 0.35, math.pi * 0.8):   # drei starke, waagrechte Arme zum Aufhängen
        q = [stamm[-3] + kreis(a) * (0.4 + 6.0 * v) + OBEN * (1.5 * v ** 0.6 - 0.75 * v * v + 0.08 * math.sin(v * 9)) for v in [i / 14 for i in range(15)]]
        ast_form(holz, q, (0.34, 0.12), "RindeLinde", 26, 0.3, 4, 0.12)
        arme.append(q)
        for i in range(7, 15, 2):
            zweige(holz, laub, q[i], (kreis(a + r.uniform(-1, 1)) + OBEN * 0.7).normalized(), 0.09, 1.5, 2, plan)
        haken += [q[i] for i in (5, 7, 11, 13)]
    q = arme[0]   # Schaukel
    for s in (-0.28, 0.28):
        o = q[9] + Vector((s, 0, -0.1))
        ast_form(holz, [o, Vector((o.x, o.y, 0.62))], (0.016, 0.016), "Seil", 6)
        dreh(holz, [(0.05, -0.02), (0.06, 0), (0.05, 0.02)], Vector((o.x, o.y, 0.6)), "Seil", 8)
    brett(holz, Vector((q[9].x - 0.4, q[9].y - 0.13, 0.56)), Vector((0.8, 0, 0)), Vector((0, 0.26, 0)), 0.04, "HolzHell")
    for i, h in enumerate(haken):
        laterne(holz, h - OBEN * 0.12, r.uniform(0.5, 1.5), LATERNEN[i % 4])
    for a, b in ((arme[0][13], arme[1][13]), (arme[1][12], arme[2][13])):   # Wimpelketten
        leine = [a.lerp(b, v) - OBEN * 1.3 * math.sin(math.pi * v) for v in [i / 30 for i in range(31)]]
        ast_form(holz, leine, (0.007, 0.007), "Seil", 4)
        for i in range(1, 30, 2):
            p, d = leine[i], (leine[i + 1] - leine[i]).normalized() * 0.13
            laub.add([p - d, p + d, p - OBEN * 0.33 + richtung() * 0.03], [[0, 1, 2]], ("StoffRot", "StoffGelb", "StoffBlau", "StoffWeiss")[i // 2 % 4], (r.random(), 0.5, 0.0))
    return holz, laub


def buche():
    """Schlichter Laubbaum für die Vorschau (im Spiel stehen dort die Megaplants)."""
    holz, laub = Teil(), Teil()
    plan = {"krumm": 0.1, "zug": (0.12, 0.08, 0.04), "kinder": (4, 4, 4), "offen": 0.75, "kuerzer": 0.62, "stufen": 4, "rinde": "RindeLinde", "blaetter": buschig("LaubBuche", 110, (0.13, 0.2), 0.32)}
    pts = [Vector((0.1 * math.sin(i), 0.1 * math.cos(i), -0.3 + i * 0.7)) for i in range(10)]
    ast_form(holz, pts, (0.3, 0.2), "RindeLinde", 12, 0.2)
    for i in (5, 6, 7, 8, 9, 9, 9):
        zweige(holz, laub, pts[i], (kreis(r.random() * T2) + OBEN * r.uniform(0.5, 1.6)).normalized(), 0.13, r.uniform(2.3, 3.3), 0, plan)
    wurzeln(holz, 6, 0.3, 0.9, "RindeLinde", 0.4)
    return holz, laub


# ---------- Blickfänge und Dinge ----------

def brett(t, p, lang, breit, dick, mat, farbe=None):
    hoch = lang.cross(breit).normalized() * dick
    f = 0.012
    vs = [p + lang * a + breit * b + hoch * c for a in (0, 1) for b, c in ((f, 0), (1 - f, 0), (1, 0.3), (1, 0.7), (1 - f, 1), (f, 1), (0, 0.7), (0, 0.3))]
    fs = [[k, 8 + k, 8 + (k + 1) % 8, (k + 1) % 8] for k in range(8)] + [list(range(8)), list(range(15, 7, -1))]
    m = p + lang * 0.5 + breit * 0.5 + hoch * 0.5
    t.add(vs, ab.orient(vs, fs, m), mat, farbe or (r.random(), r.random(), 0.0))


def laterne(t, p, lang, licht):
    """Papierlaterne an der Schnur."""
    ast_form(t, [p, p - OBEN * lang], (0.005, 0.005), "Seil", 4)
    o, s = p - OBEN * (lang + 0.36), r.uniform(0.85, 1.2)
    dreh(t, [(0.05 * s, 0), (0.13 * s, 0.05), (0.17 * s, 0.13), (0.175 * s, 0.19), (0.15 * s, 0.27), (0.06 * s, 0.34)], o, licht, 14, farbe=(0.5, 0.5, 1.0))
    for z, rad in ((-0.015, 0.06), (0.335, 0.07)):
        dreh(t, [(0.001, z), (rad * s, z), (rad * s, z + 0.025), (0.001, z + 0.03)], o, "HolzDunkel", 12)


def wurzelbogen():
    """Tor aus zwei verwachsenen Wurzelbündeln über dem Weg (Weg läuft entlang x), innen 6 m breit und 5 m hoch."""
    t, laub = Teil(), Teil()
    for k in range(30):
        a0, dick = T2 * k / 30 * 7.3, r.choice((0.07, 0.1, 0.13, 0.17, 0.24))
        dr, weit = r.uniform(2.5, 7.5) * r.choice((1, 1, -1)), r.uniform(0.3, 0.8) * (1.15 - dick)
        von, bis = r.choice(((0, 1), (0, 1), (0, 0.7), (0.3, 1)))
        pts, rad = [], []
        for j in range(44):
            v = von + (bis - von) * j / 43
            m = Vector((0, 3.95 * math.cos(math.pi * v), 5.5 * math.sin(math.pi * v) ** 0.72))
            aussen = Vector((0, math.cos(math.pi * v), math.sin(math.pi * v)))
            fuss = max(0, 0.16 - min(v, 1 - v)) / 0.16
            q = m + (aussen * math.cos(a0 + dr * v) + Vector((1, 0, 0)) * math.sin(a0 + dr * v)) * weit * (1 + 1.3 * fuss ** 2) + aussen * (0.4 + 0.12 * math.sin(v * 17 + k)) + Vector((0.16 * math.sin(v * 11 + k * 1.7), 0, 0))
            pts.append(q - OBEN * 0.4 * fuss ** 3)
            rand = min(1, min(j, 43 - j) / 9 + (0.55 if (j < 22 and von == 0) or (j >= 22 and bis == 1) else 0.12))
            rad.append(dick * rand * (1 + 0.55 * fuss))
        ast_form(t, pts, rad, "RindeRaun", 20 if dick > 0.09 else 11, 0.5, 3, 0.14 if dick > 0.09 else 0.0)
        if k % 2 == 0:
            bewuchs(laub, pts[2:-2], rad[2:-2], OBEN, 90)
        for _ in range(r.randrange(1, 4)):   # Triebe nach oben
            i = r.randrange(12, 32)
            o = [pts[i]]
            d = (OBEN + richtung() * 0.9).normalized()
            for _ in range(6):
                d = (d + richtung() * 0.3).normalized()
                o.append(o[-1] + d * 0.26)
            ast_form(t, o, (0.05, 0.008), "RindeRaun", 5)
            buschig("LaubRaun", 45, (0.1, 0.17), 0.2)(laub, o, True)
        if k % 2 and von < 0.1:   # Moos und Farn auf dem Rücken
            for i in range(8, 36, 2):
                if r.random() < 0.7:
                    moospolster(laub, pts[i] + OBEN * rad[i] * 0.8, 0.34)
    for s in (-1, 1):   # Wurzeln am Boden
        for k in range(10):
            a, l = r.uniform(-1.9, 1.9), r.uniform(1.2, 3.4)
            d = Vector((math.sin(a) * 1.0, s * abs(math.cos(a)) * 0.9 + s * 0.15, 0)).normalized()
            q = [Vector((0, s * 4.3, 0)) + d * l * v + kreis(k * 2.0 + v * 4) * 0.12 + OBEN * (0.8 * (1 - v) ** 2.4 - 0.22 * v) for v in [i / 9 for i in range(10)]]
            ast_form(t, q, (0.24, 0.05), "RindeRaun", 9, 0.4)
    for _ in range(46):   # Lichterranken, außen länger: der Durchgang bleibt frei
        v = r.uniform(0.12, 0.88)
        y, z = 3.95 * math.cos(math.pi * v), 5.5 * math.sin(math.pi * v) ** 0.72
        platz = z - (3.0 if abs(y) < 2.6 else 0.7)
        if platz > 0.25:
            haengend(laub, Vector((r.uniform(-0.6, 0.6), y, z)), platz * r.uniform(0.35, 0.95), "Ranke", 26, licht="Glimm" if r.random() < 0.55 else None)
    return t, laub


def runenstein(hoch):
    """Alter Findling mit eingeritzten, schwach leuchtenden Zeichen auf beiden Breitseiten (±x)."""
    t = Teil()
    ringe, segs, s0 = 14, 22, r.random() * 50
    b, d = hoch * 0.24, hoch * 0.13
    form = lambda v: 1 - 0.32 * v ** 3 - 0.25 * max(0, v - 0.85) / 0.15
    vs = []
    for i in range(ringe + 1):
        v = i / ringe
        for k in range(segs):
            a = T2 * k / segs
            c, s = math.cos(a), math.sin(a)
            e = (abs(c) ** 5 + abs(s) ** 5) ** -0.2 * form(v) * (1 + 0.09 * rausch((c, s, v * 3), 1.6, s0))
            vs.append((d * c * e, b * s * e, -0.3 + (hoch + 0.3) * v + 0.06 * s * v))
    fs = [[i * segs + k, i * segs + (k + 1) % segs, (i + 1) * segs + (k + 1) % segs, (i + 1) * segs + k] for i in range(ringe) for k in range(segs)] + [[ringe * segs + k for k in range(segs)]]
    t.add(vs, fs, "Findling", (0.5, r.random(), 0.0), True)
    for seite in (-1, 1):
        for i in range(3 if hoch > 1.4 else 2):
            z0, g = hoch * (0.72 - 0.23 * i), hoch * 0.075
            punkte = [Vector((0, y * g, z0 + z * g)) for y in (-0.8, 0, 0.8) for z in (-1.1, 0, 1.1)]
            striche = [(punkte[r.choice((0, 3, 6))], punkte[r.choice((2, 5, 8))])] + [(p, q) for p, q in [r.sample(punkte, 2) for _ in range(3)]]
            for p, q in striche:
                w = (q - p).normalized().cross(Vector((1, 0, 0))) * g * 0.13
                tief = lambda o: Vector((seite * (d * form(o.z / hoch) * 1.045 + 0.004), 0, 0)) + o
                t.add([tief(p - w), tief(p + w), tief(q + w), tief(q - w)], [[0, 1, 2, 3] if seite < 0 else [3, 2, 1, 0]], "Rune", (0.5, 0.5, 1.0))
    for _ in range(7):
        a = r.random() * T2
        moospolster(t, Vector((math.cos(a) * (d + 0.12), math.sin(a) * (b + 0.1), 0.0)), 0.3)
    return t


def pilz(t, p, h, hut, stiel, lamellen, punkte=None, flach=0.5, kipp=0.2, dick=0.075):
    """Pilz mit gebogenem Stiel; Lamellen unter dem Hut leuchten, wenn ihr Material leuchtet."""
    d = (OBEN + kreis(r.random() * T2) * r.uniform(0, kipp)).normalized()
    a = kreis(r.random() * T2) * h * r.uniform(0.02, 0.1)
    q = [p + d * h * v + a * math.sin(v * math.pi) for v in [i / 8 for i in range(9)]]
    ast_form(t, q, [h * dick * (1.5 - 0.9 * glatt(v * 1.8) + 0.12 * v) for v in [i / 8 for i in range(9)]], stiel, 12, 0.15)
    R, o = h * r.uniform(0.32, 0.46), q[-1]
    segs = 28 if h > 0.6 else 14
    prof = [(R * x, R * flach * z) for x, z in ((0.93, -0.18), (1.0, -0.06), (0.97, 0.12), (0.85, 0.42), (0.62, 0.72), (0.34, 0.92), (0.1, 1.0), (0.002, 1.01))]
    dreh(t, prof, o, hut, segs, d, beule=0.09, glut=[0.55, 0.4, 0.2, 0.1, 0.06, 0.04, 0.02, 0.0])
    m = OBEN.rotation_difference(d).to_matrix()
    for k in range(segs * 2):   # Lamellen
        b = T2 * k / (segs * 2)
        s = m @ kreis(b)
        t.add([o + s * R * 0.16 - d * R * 0.02, o + s * R * 0.93 - d * R * flach * 0.17, o + s * R * 0.6 - d * R * flach * 0.36], [[0, 1, 2]], lamellen, (r.random(), r.random(), 1.0))
    dreh(t, [(R * 0.94, -R * flach * 0.17), (0.001, R * 0.02)], o, lamellen, segs, d, farbe=(0.5, 0.5, 0.75))
    for _ in range(punkte[1] if punkte else 0):   # weiße Tupfen
        v, b = r.uniform(0.0, 0.95), r.random() * T2
        x, z = R * math.sin(v * 1.45), R * flach * math.cos(v * 1.5)
        n = (m @ (kreis(b) * math.sin(v * 1.3) + OBEN * math.cos(v * 1.3))).normalized()
        dreh(t, [(R * 0.09, 0), (R * 0.075, R * 0.025), (0.001, R * 0.04)], o + m @ (kreis(b) * x + OBEN * z), punkte[0], 7, n)


def pilzgruppe(zahl, h, hut, stiel, lamellen, punkte=None, flach=0.5):
    t, orte = Teil(), []
    for k in range(zahl):
        g = h * (1.0 if k == 0 else r.uniform(0.18, 0.62))
        for _ in range(40):
            x, y = (0, 0) if k == 0 else (r.gauss(0, h * 0.55), r.gauss(0, h * 0.55))
            if all(math.hypot(x - a, y - b) > (g + c) * 0.36 for a, b, c in orte):
                orte.append((x, y, g))
                pilz(t, Vector((x, y, -0.03)), g, hut, stiel, lamellen, punkte, flach)
                break
    moospolster(t, Vector((0, 0, 0)), min(h * 0.9, 0.6))
    return t


def waldteppich(blumen):
    """Flecken Waldboden, 2,4 m: Klee, Moos, dunkles Laub, Zweige und (blumen) weiße Sternblüten. Schließt die nackte Erde."""
    t = Teil()
    ort = lambda streu: kreis(r.random() * T2) * min(abs(r.gauss(0, streu)), 1.5)
    for _ in range(150):   # Klee: drei Blätter auf einem Stiel
        p, h, a = ort(0.62), r.uniform(0.035, 0.10), r.random() * T2
        halm(t, p, h, "Moos", 0.002, 0.2, 0.1)
        for k in range(3):
            d = kreis(a + T2 * k / 3)
            blatt(t, p + OBEN * h, OBEN + d * 0.25, d + OBEN * 0.12, r.uniform(0.028, 0.045), "Klee", 0.48, 0.3, True)
    for _ in range(7):
        moospolster(t, ort(0.6), r.uniform(0.25, 0.5))
    for _ in range(110):
        blatt(t, ort(0.75) + OBEN * r.uniform(0.008, 0.03), OBEN + richtung() * 0.4, kreis(r.random() * T2), r.uniform(0.06, 0.12), "LaubNacht", 0.34, 0)
    for _ in range(7):
        p, a, l = ort(0.7) + OBEN * 0.015, kreis(r.random() * T2), r.uniform(0.15, 0.5)
        ast_form(t, [p, p + a * l * 0.5 + OBEN * 0.03 + richtung() * 0.03, p + a * l], (0.010, 0.003), "RindeDorn", 5)
    for _ in range(26 if blumen else 0):
        p, h = ort(0.5), r.uniform(0.07, 0.15)
        halm(t, p, h, "Moos", 0.002, 0.3, 0.1)
        bluete(t, p + OBEN * h, OBEN + richtung() * 0.4, r.uniform(0.02, 0.032), "BlumeWeiss", 6, 0.9, 0.24, "BlumeGelb")
    return t


def wichtelhaus():
    """Hohler Baumstumpf mit Pilzdach, Tür, Fenstern und Treppchen: hier wohnt jemand, der nur 30 cm groß ist. Tür zeigt nach +x."""
    t = Teil()
    rad, hoch = 0.62, 1.25
    for k in range(11):   # Stumpf aus Wurzelsträngen; vorn bleibt Platz für die Tür
        a = T2 * (k + 0.5) / 11
        l = r.uniform(0.35, 0.95) * (0.35 if math.cos(a) > 0.75 else 1)
        q = [kreis(a) * (rad - 0.12 + (0.12 + l) * (1 - v) ** 2.2) + OBEN * (hoch * v - 0.15 * (1 - v) ** 3) for v in [i / 9 for i in range(10)]]
        ast_form(t, q, [0.10 + 0.13 * min(1, v * 3) for v in [i / 9 for i in range(10)]], "RindeRaun", 20, 0.4, 3, 0.12)
    dreh(t, [(rad, -0.1), (rad, hoch * 0.5), (rad * 0.97, hoch)], Vector((0, 0, 0)), "RindeRaun", 24, beule=0.1)
    R, o = 1.12, Vector((0.02, 0, hoch - 0.06))   # Pilzhut als Dach
    dach = (OBEN + Vector((-0.10, 0.07, 0))).normalized()
    dreh(t, [(0.5, 0.0), (0.85, -0.04), (1.08, -0.12), (R, -0.07), (R * 0.98, 0.06), (0.95, 0.25), (0.7, 0.46), (0.4, 0.60), (0.15, 0.66), (0.002, 0.67)], o, "PilzRot", 48, dach, beule=0.10)
    m = OBEN.rotation_difference(dach).to_matrix()
    for k in range(44):
        s = m @ kreis(T2 * k / 44)
        t.add([o + s * 0.5 + dach * 0.0, o + s * 1.06 - dach * 0.12, o + s * 0.8 - dach * 0.13], [[0, 1, 2]], "PilzWeiss", (r.random(), 0.5, 0))
    for _ in range(26):   # Tupfen
        v, b = r.uniform(0.32, 0.98), r.random() * T2
        x, z = 1.09 * math.sin(v * 1.42), 0.655 * math.cos(v * 1.5)
        n = m @ (kreis(b) * math.sin(v * 1.0) + OBEN * math.cos(v * 1.0)).normalized()
        g = r.uniform(0.04, 0.10)
        dreh(t, [(g, -0.01), (g * 0.85, g * 0.22), (0.001, g * 0.34)], o + m @ (kreis(b) * x + OBEN * z), "PilzWeiss", 10, n, beule=0.25)

    def scheibe(w, z, g, mat, tief, ecken=18, oben=1.0, farbe=(0.5, 0.5, 1.0)):   # flache Platte an der Wand; oben > 1 macht einen Rundbogen
        n, q = kreis(w), kreis(w + math.pi / 2)
        c = n * (rad + tief) + OBEN * z
        vs = [c + q * math.cos(T2 * k / ecken) * g + OBEN * math.sin(T2 * k / ecken) * g * (oben if math.sin(T2 * k / ecken) < 0 else 1) for k in range(ecken)]
        t.add(vs, [list(range(ecken))], mat, farbe)

    def rahmen(w, z, g, dick, tief, unten=1.0):
        n, q = kreis(w), kreis(w + math.pi / 2)
        c = n * (rad + tief) + OBEN * z
        pts = [c + q * math.cos(T2 * k / 20) * g + OBEN * math.sin(T2 * k / 20) * g * (unten if math.sin(T2 * k / 20) < 0 else 1) for k in range(22)]
        ast_form(t, pts, (dick, dick), "HolzHell", 8, 0.2)
    q = Vector((0, 1, 0))   # Tür aus Brettern mit rundem Sturz
    for k in range(5):
        y = -0.17 + 0.068 * k
        h = 0.44 + math.sqrt(max(0.17 ** 2 - (y + 0.034) ** 2, 0)) * 0.9
        brett(t, Vector((rad + 0.13, y, 0.06)), OBEN * h, q * 0.064, 0.05, "HolzHell")
    bogen = [Vector((rad + 0.17, math.cos(a) * 0.205, 0.5 + math.sin(a) * 0.2)) for a in [math.pi * i / 10 for i in range(11)]]
    ast_form(t, [Vector((rad + 0.17, 0.205, 0.0))] + bogen + [Vector((rad + 0.17, -0.205, 0.0))], (0.035, 0.035), "HolzDunkel", 9, 0.3)
    dreh(t, [(0.018, 0), (0.022, 0.015), (0.001, 0.03)], Vector((rad + 0.19, 0.10, 0.34)), "LichtGelb", 8, Vector((1, 0, 0)), (0.5, 0.5, 0.6))
    for w, z, g in ((0.60, 0.66, 0.105), (-0.57, 0.72, 0.095), (0.0, 0.92, 0.075), (2.28, 0.6, 0.11), (-2.28, 0.66, 0.11)):   # Fenster mit Kreuz
        tief = 0.165 if w == 0 else 0.235
        scheibe(w, z, g, "LichtGelb", tief)
        rahmen(w, z, g, 0.024, tief + 0.005)
        n, s = kreis(w), kreis(w + math.pi / 2)
        c = n * (rad + tief + 0.01) + OBEN * z
        ast_form(t, [c - s * g, c, c + s * g], (0.009, 0.009), "HolzHell", 5)
        ast_form(t, [c - OBEN * g, c, c + OBEN * g], (0.009, 0.009), "HolzHell", 5)
    for k in range(4):   # Stufen aus flachen Steinen und ein kurzer Pfad
        dreh(t, [(0.20 - 0.01 * k, -0.05), (0.21 - 0.01 * k, 0.03 - 0.008 * k), (0.17, 0.045 - 0.008 * k), (0.001, 0.05 - 0.008 * k)], Vector((rad + 0.36 + 0.36 * k, 0.05 * math.sin(k * 2.1), 0)), "Findling", 12, beule=0.35)
    kamin = o + m @ Vector((-0.42, 0.34, 0.46))   # schiefer Schornstein
    dreh(t, [(0.085, -0.1), (0.08, 0.26), (0.11, 0.28), (0.11, 0.34), (0.06, 0.35), (0.055, 0.2)], kamin, "Findling", 12, (OBEN + Vector((0.18, 0, 0))).normalized(), beule=0.25)
    a = Vector((rad + 0.18, -0.30, 0.86))   # Laternchen am Haken
    ast_form(t, [Vector((rad + 0.02, -0.30, 0.80)), a + OBEN * 0.06, a + Vector((0.12, 0, 0.04)), a + Vector((0.14, 0, -0.02))], (0.013, 0.008), "HolzDunkel", 6)
    dreh(t, [(0.012, 0), (0.035, -0.02), (0.04, -0.07), (0.03, -0.11), (0.001, -0.115)], a + Vector((0.14, 0, -0.03)), "LichtGelb", 10, farbe=(0.5, 0.5, 1.0))
    for _ in range(9):
        w = r.uniform(0.6, T2 - 0.6)
        moospolster(t, kreis(w) * r.uniform(0.85, 1.25), r.uniform(0.25, 0.45))
    for k in range(6):
        w = r.uniform(0.7, T2 - 0.7)
        pilz(t, kreis(w) * r.uniform(1.05, 1.5) - OBEN * 0.02, r.uniform(0.12, 0.3), "PilzRot", "PilzWeiss", "PilzWeiss", ("PilzWeiss", 12))
    return t


def mondquell():
    """Quelle in einem Ring aus Findlingen und Wurzeln; das Wasser schimmert, Seerosen treiben darauf. 2,6 m breit."""
    t = Teil()
    dreh(t, [(1.02, -0.2), (1.02, 0.20), (0.001, 0.20)], Vector((0, 0, 0)), "MondWasser", 40, farbe=(0.5, 0.5, 0.55))
    t.c = [tuple((0.5, 0.5, max(0.12, 1 - Vector(t.v[i]).xy.length)) for i in f) for f in t.f]
    for k in range(15):
        a, st = T2 * (k + r.uniform(-0.2, 0.2)) / 15, fels(r.uniform(0.17, 0.29))
        m = Matrix.Translation(kreis(a) * r.uniform(1.08, 1.2) + OBEN * r.uniform(-0.02, 0.06)) @ Matrix.Rotation(r.random() * T2, 4, "Z")
        t.add([m @ Vector(v) for v in st.v], st.f, "Findling", (0.5, r.random(), 0.0), True)
    for k in range(4):   # Wurzeln klettern über den Rand
        a = T2 * (k + r.uniform(-0.3, 0.3)) / 4
        q = [kreis(a + 0.16 * math.sin(v * 5 + k)) * (2.0 - 1.3 * v) + OBEN * (0.62 * math.sin(math.pi * min(v * 1.15, 1)) ** 1.3 - 0.12) for v in [i / 10 for i in range(11)]]
        ast_form(t, q, (0.085, 0.02), "RindeRaun", 16, 0.4, 3, 0.12)
    for k in range(8):   # Seerosenblätter und zwei Blüten
        p, g, a0 = kreis(r.random() * T2) * r.uniform(0.25, 0.8) + OBEN * (0.205 + 0.002 * k), r.uniform(0.08, 0.16), r.random() * T2
        t.add([p] + [p + kreis(a0 + 0.25 + (T2 - 0.5) * i / 14) * g + OBEN * 0.008 for i in range(15)], [[0, i, i + 1] for i in range(1, 15)], "Klee", (r.random(), r.random(), 0))
        if k < 3:
            for lage, offen in ((9, 0.8), (7, 0.55), (5, 0.3)):
                bluete(t, p + OBEN * 0.01, OBEN, 0.085, "BlumeWeiss" if k else "BlumeRosa", lage, offen, 0.2)
            dreh(t, [(0.018, 0), (0.014, 0.02), (0.001, 0.025)], p + OBEN * 0.012, "LichtGelb", 7, farbe=(0.5, 0.5, 1.0))
    for _ in range(14):
        moospolster(t, kreis(r.random() * T2) * r.uniform(1.25, 1.6), r.uniform(0.25, 0.45))
    for _ in range(3):
        pilz(t, kreis(r.random() * T2) * 1.45, r.uniform(0.2, 0.42), "PilzNacht", "PilzStiel", "Glimm")
    return t


def schwebelaterne():
    """Laterne aus geflochtenen Ruten, in der ein warmes Licht wohnt. Hängt an nichts und schaukelt in der Luft (Stoffe mit Schweb)."""
    t = Teil()
    prof = [(0.03, 0.0), (0.12, 0.05), (0.17, 0.15), (0.165, 0.25), (0.11, 0.36), (0.035, 0.42)]
    for k in range(9):
        for dr in (-1.1, 1.1):
            q = [kreis(T2 * k / 9 + dr * z / 0.42) * rad + OBEN * z for rad, z in verfeinert([Vector(p) for p in prof], 2)]
            ast_form(t, q, (0.0085, 0.0085), "SchwebHolz", 5)
    dreh(t, [(0.002, 0.10), (0.06, 0.13), (0.085, 0.20), (0.06, 0.28), (0.002, 0.33)], Vector((0, 0, 0)), "SchwebLicht", 16, farbe=(0.5, 0.5, 1.0))
    dreh(t, [(0.055, 0.40), (0.06, 0.42), (0.03, 0.46), (0.002, 0.47)], Vector((0, 0, 0)), "SchwebHolz", 10)
    ring = [Vector((math.cos(a) * 0.045, 0, 0.51 + math.sin(a) * 0.045)) for a in [T2 * i / 12 for i in range(14)]]
    ast_form(t, ring, (0.007, 0.007), "SchwebHolz", 5)
    for k in range(5):   # Fähnchen aus Blättern unten
        a = T2 * k / 5
        blatt(t, kreis(a) * 0.05 + OBEN * 0.03, kreis(a) + OBEN * 0.2, kreis(a) * 0.35 - OBEN, r.uniform(0.09, 0.14), "Ranke", 0.4, 0.4)
    return t


def farn(mat, gross, zahl=13, rand=None):
    """Gefiederter Farn; rand = leuchtende Spitzen."""
    t = Teil()
    for k in range(zahl):
        a = T2 * k / zahl + r.uniform(-0.25, 0.25)
        d, l, steil, q = kreis(a), gross * r.uniform(0.7, 1.1), r.uniform(0.6, 1.25), kreis(a + math.pi / 2)
        pts = [d * (l * v * 0.85) + OBEN * (l * (steil * v - 0.95 * steil * v ** 2.3) + 0.02) for v in [i / 24 for i in range(25)]]
        ast_form(t, pts[::3], (0.006, 0.002), mat, 4)
        for i in range(3, 25):
            v = i / 24
            s, w = 0.25 * l * math.sin(math.pi * (0.12 + 0.86 * v)) ** 0.8, (pts[i] - pts[i - 1]).normalized()
            n = w.cross(q)
            n = -n if n.z < 0 else n
            for seite in (-1, 1):
                lng = (q * seite + w * 0.45 - OBEN * 0.12).normalized()
                blatt(t, pts[i], n, lng, s, mat, 0.16, v)
                if rand and v > 0.35 and r.random() < 0.5:
                    e = pts[i] + lng * s * 0.97
                    t.add([e - w * 0.008, e + lng * 0.02, e + w * 0.008], [[0, 1, 2]], rand, (r.random(), r.random(), 1.0))
    return t


def glockenblumen():
    """Leuchtende Glockenblumen an gebogenen Stielen, bis 0,6 m."""
    t = Teil()
    for _ in range(9):
        p, a, h = Vector((r.gauss(0, 0.2), r.gauss(0, 0.2), 0)), r.random() * T2, r.uniform(0.32, 0.62)
        q = [p + kreis(a) * 0.3 * h * v ** 2.5 + OBEN * h * math.sin(v * 1.9) / 0.95 for v in [i / 10 for i in range(11)]]
        ast_form(t, q, (0.006, 0.003), "GrasMond", 5)
        for i in range(5, 11):
            o = q[i] - OBEN * 0.02 + kreis(a + r.uniform(-1, 1)) * 0.03
            s = r.uniform(0.02, 0.031)
            dreh(t, [(0.004, 0), (s * 0.6, -s * 0.25), (s * 0.75, -s), (s * 0.85, -s * 1.5), (s * 1.2, -s * 1.9)], o, "GlimmBlume", 10, farbe=(r.random(), r.random(), 1.0), glut=[0.25, 0.5, 0.8, 1, 1])
        for _ in range(7):
            halm(t, p + richtung() * 0.02, r.uniform(0.15, 0.3), "GrasMond", 0.012)
    return t


def gras(mat, zahl, hoch, weit, breit=0.006, biegen=0.5):
    t = Teil()
    for _ in range(zahl):
        a, d = r.random() * T2, weit * r.random() ** 0.75
        x, y = d * math.cos(a), d * math.sin(a)
        if rausch((x, y, 0), 1.1, 4) < -0.2:
            continue
        for _ in range(6):
            halm(t, Vector((x + r.gauss(0, 0.03), y + r.gauss(0, 0.03), -0.02)), hoch * r.uniform(0.45, 1.15) * (1.1 - 0.4 * d / weit), mat, breit, biegen=biegen)
    return t


def laubreste():
    """Verstreutes totes Laub und kleine Zweige, 3 m."""
    t = Teil()
    for _ in range(420):
        a, d = r.random() * T2, abs(r.gauss(0, 0.8))
        blatt(t, kreis(a) * d + OBEN * r.uniform(0.01, 0.035), OBEN + richtung() * 0.35, kreis(r.random() * T2), r.uniform(0.07, 0.13), "LaubTot", 0.34, 0)
    for _ in range(16):
        p, a = kreis(r.random() * T2) * r.uniform(0, 1.4) + OBEN * 0.02, kreis(r.random() * T2)
        l = r.uniform(0.2, 0.8)
        ast_form(t, [p, p + a * l * 0.5 + OBEN * 0.04 + richtung() * 0.04, p + a * l], (0.014, 0.004), "RindeDorn", 5)
    return t


def wiese(sorten, zahl=46):
    """Blumenwiese, 2,8 m: Gras und mehrere Sorten Blumen."""
    t = gras("GrasWiese", 330, 0.34, 1.4)
    for _ in range(zahl):
        a, d = r.random() * T2, 1.3 * math.sqrt(r.random())
        sorte = r.choice(sorten)
        h = r.uniform(0.28, 0.5)
        p = kreis(a) * d
        o = p + richtung() * 0.05 + OBEN * h
        ast_form(t, [p, p.lerp(o, 0.5) + richtung() * 0.015, o], (0.004, 0.003), "GrasWiese", 4)
        n = OBEN + richtung() * 0.7
        if sorte == "Mohn":
            bluete(t, o, n, r.uniform(0.05, 0.07), "BlumeRot", 5, 0.72, 0.62, "HolzDunkel")
        elif sorte == "Margerite":
            bluete(t, o, n, r.uniform(0.04, 0.055), "BlumeWeiss", 13, 0.95, 0.16, "BlumeGelb")
        elif sorte == "Kornblume":
            for offen, s in ((0.9, 0.045), (0.5, 0.035)):
                bluete(t, o, n, s, "BlumeBlau", 9, offen, 0.26)
        elif sorte == "Butterblume":
            bluete(t, o, n, r.uniform(0.028, 0.04), "BlumeGelb", 5, 0.7, 0.55)
        else:   # Lupine
            for i in range(26):
                w = kreis(i * 2.4)
                bluete(t, o + OBEN * (0.012 * i - 0.05) + w * 0.03 * (1.1 - i / 26), w + OBEN * 0.3, 0.028 * (1.2 - i / 34), "BlumeRosa" if sorte == "LupineRosa" else "BlumeLila", 4, 0.5, 0.45)
    return t


def bluetenbusch(mat):
    """Blühender Strauch, 1,5 m."""
    t = Teil()
    for _ in range(26):
        a, h = r.random() * T2, r.uniform(0.7, 1.4)
        q = [kreis(a) * 0.75 * v ** 1.2 * r.uniform(0.7, 1) + OBEN * h * (v - 0.25 * v * v) + richtung() * 0.03 for v in [i / 8 for i in range(9)]]
        ast_form(t, q, (0.02, 0.004), "RindeLinde", 5)
        for _ in range(120):
            i = r.randrange(2, 9)
            blatt(t, q[i] + richtung() * abs(r.gauss(0, 0.13)), richtung() + OBEN, richtung() + kreis(a) * 0.5, r.uniform(0.05, 0.09), "LaubLinde", 0.36, 0.5)
        for _ in range(26):
            i = r.randrange(4, 9)
            w = (richtung() + OBEN * 0.5 + kreis(a) * 0.6).normalized()
            bluete(t, q[i] + w * r.uniform(0.08, 0.2), w, r.uniform(0.035, 0.05), mat, 5, 0.75, 0.42, "BlumeGelb")
    return t


def dornranke():
    """Dornengestrüpp, 3 m breit, 1,3 m hoch."""
    t = Teil()
    for _ in range(13):
        a, l, h = r.random() * T2, r.uniform(1.3, 3.2), r.uniform(0.5, 1.35)
        p = Vector((r.gauss(0, 0.5), r.gauss(0, 0.5), -0.1))
        q = [p + kreis(a + 0.8 * math.sin(v * 3)) * l * v + OBEN * h * math.sin(math.pi * v ** 0.8) + richtung() * 0.03 for v in [i / 22 for i in range(23)]]
        dick = r.uniform(0.022, 0.05)
        ast_form(t, q, (dick, dick * 0.35), "RindeDorn", 7, 0.3)
        for i in range(1, 22):
            for _ in range(3):
                w = (q[i + 1] - q[i]).normalized()
                n = (richtung().cross(w)).normalized()
                o, s = q[i].lerp(q[i + 1], r.random()) + n * dick * 0.5, r.uniform(0.06, 0.13)
                u = n.cross(w) * 0.012
                sp = o + n * s + w * s * 0.35
                t.add([o - w * 0.014, o + u, o + w * 0.014, o - u, sp], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], "RindeDorn", (r.random(), r.random(), 0.0))
        for _ in range(12):
            i = r.randrange(2, 22)
            blatt(t, q[i], richtung(), richtung() - OBEN * 0.4, r.uniform(0.05, 0.08), "LaubTot", 0.34)
    return t


def totholz(moos):
    """Umgestürzter Stamm mit Wurzelteller und Baumpilzen."""
    t = Teil()
    rinde = "RindeRaun" if moos else "RindeDorn"
    q = [Vector((-2.6 + 5.4 * v, 0.2 * math.sin(v * 3), 0.27 + 0.05 * math.sin(v * 5))) for v in [i / 16 for i in range(17)]]
    ast_form(t, q, [0.36 - 0.09 * i / 16 for i in range(17)], rinde, 18, 0.35, 6)
    for k in range(15):
        a, l = T2 * k / 15 + r.uniform(-0.2, 0.2), r.uniform(0.5, 1.2)
        d = Vector((-0.35, math.cos(a), math.sin(a)))
        o = [q[0] + d * 0.2 + d * l * v + richtung() * 0.07 * i * 0.6 for i, v in enumerate([j / 6 for j in range(7)])]
        ast_form(t, o, (0.12, 0.02), rinde, 7, 0.4)
    for _ in range(5):
        i = r.randrange(5, 16)
        p, d = q[i], (richtung() + OBEN * 0.8).normalized()
        ast_form(t, [p, p + d * 0.5, p + d * r.uniform(0.7, 1.1) + richtung() * 0.1], (0.06, 0.02), rinde, 6)
    for _ in range(11):   # Baumpilze an der Seite
        i, s, g = r.randrange(2, 16), r.choice((-1, 1)), r.uniform(0.07, 0.16)
        o = q[i] + Vector((0, s * 0.27, r.uniform(-0.05, 0.12)))
        dreh(t, [(0.001, -g * 0.3), (g, 0), (g * 0.95, g * 0.14), (0.001, g * 0.3)], o, "PilzBleich", 14, beule=0.15)
    for _ in range(18 if moos else 4):
        i = r.randrange(0, 16)
        moospolster(t, q[i] + OBEN * 0.27 + Vector((r.uniform(-0.1, 0.1), r.uniform(-0.12, 0.12), 0)), 0.22)
    return t


def fels(gross):
    """Runder, bemooster Stein."""
    import bmesh
    t, bm, s0 = Teil(), bmesh.new(), r.random() * 60
    bmesh.ops.create_icosphere(bm, subdivisions=5 if gross > 0.4 else 3, radius=1)
    f = Vector((r.uniform(0.9, 1.4), r.uniform(0.75, 1.1), r.uniform(0.55, 0.8))) * gross
    vs = []
    for v in bm.verts:
        e = 1 + 0.32 * noise.noise(v.co * 1.1 + Vector((s0, 0, 0))) + 0.2 * (0.4 - abs(noise.noise(v.co * 2.3 + Vector((0, s0, 0))))) + 0.09 * noise.noise(v.co * 5) + 0.035 * noise.noise(v.co * 11)
        p = v.co * e
        p = Vector((p.x, p.y, max(p.z, -0.4)))
        vs.append((p.x * f.x, p.y * f.y, p.z * f.z + 0.25 * f.z))
    t.add(vs, [[v.index for v in p.verts] for p in bm.faces], "Findling", (0.5, r.random(), 0.0), True)
    bm.free()
    return t


def puppe():
    """Stoffpuppe an einem langen Faden; Ursprung unten an den Füßen."""
    t = Teil()
    stoff = r.choice(("StoffGrau", "StoffRost", "StoffBlass"))
    ast_form(t, [Vector((0, 0, 0.62)), Vector((0.02, 0, 2.2)), Vector((0, 0.01, 4.2))], (0.004, 0.004), "Seil", 4)
    dreh(t, [(0.13, 0.12), (0.12, 0.2), (0.075, 0.32), (0.06, 0.4), (0.035, 0.43)], Vector(), stoff, 14, beule=0.25)
    dreh(t, [(0.001, 0.41), (0.05, 0.43), (0.082, 0.49), (0.085, 0.54), (0.06, 0.6), (0.001, 0.625)], Vector((0.012, 0, 0)), "Leinen", 16, (OBEN + Vector((0, 0.16, 0))).normalized(), beule=0.08)
    for s in (-1, 1):
        ast_form(t, [Vector((0, s * 0.06, 0.38)), Vector((0.02, s * 0.13, 0.28)), Vector((0.03, s * 0.15, 0.17))], (0.026, 0.02), stoff, 7)
        ast_form(t, [Vector((0, s * 0.05, 0.16)), Vector((0, s * 0.055, 0.08)), Vector((0.02, s * 0.06, 0.0))], (0.026, 0.024), "Leinen", 7)
        for u in (-1, 1):   # Augen aus gekreuzten Nähten
            o = Vector((0.097, s * 0.033 - 0.045, 0.545))
            d = Vector((0, 0.014, 0.014 * u))
            ast_form(t, [o - d, o + d], (0.0035, 0.0035), "HolzDunkel", 4)
    ast_form(t, [Vector((0.092, -0.09 + 0.02 * i, 0.497 + 0.005 * (i % 2))) for i in range(5)], (0.003, 0.003), "HolzDunkel", 4)
    for _ in range(60):   # Haare aus Wolle
        w = richtung()
        if w.z > 0.1 and w.x < 0.5:
            o = Vector((0.0, -0.015, 0.545)) + w * 0.082
            ast_form(t, [o, o + w * 0.03 - OBEN * 0.03, o + w * 0.04 - OBEN * r.uniform(0.07, 0.13)], (0.005, 0.003), "HolzDunkel", 3)
    return t


def kraehe():
    """Sitzende Krähe, 0,4 m, Blick nach +x."""
    t = Teil()
    q = [Vector((-0.17, 0, 0.12)), Vector((-0.08, 0, 0.17)), Vector((0.02, 0, 0.22)), Vector((0.09, 0, 0.28)), Vector((0.125, 0, 0.34)), Vector((0.15, 0, 0.385)), Vector((0.17, 0, 0.40))]
    ast_form(t, q, [0.03, 0.075, 0.095, 0.08, 0.05, 0.048, 0.02], "Gefieder", 14)
    ast_form(t, [Vector((0.165, 0, 0.385)), Vector((0.21, 0, 0.382)), Vector((0.255, 0, 0.365))], (0.02, 0.003), "Schnabel", 7)
    for s in (-1, 1):
        for k in range(7):
            o = Vector((0.05 - 0.03 * k, s * 0.085, 0.24 - 0.012 * k))
            blatt(t, o, Vector((0, s, 0.25)), Vector((-1, -0.25 * s, -0.45)), 0.2, "Gefieder", 0.16, 0)
        ast_form(t, [Vector((0, s * 0.035, 0.15)), Vector((0.02, s * 0.035, 0.0))], (0.008, 0.007), "Schnabel", 5)
        dreh(t, [(0.008, 0), (0.001, 0.005)], Vector((0.158, s * 0.044, 0.392)), "Auge", 8, Vector((0.2, s, 0)))
    for k in range(5):
        blatt(t, Vector((-0.13, 0.012 * (k - 2), 0.14)), OBEN, Vector((-1, 0.13 * (k - 2), -0.35)), 0.2, "Gefieder", 0.12, 0)
    return t


def schild():
    """Schiefes Holzschild am Dornpfad, Kinderschrift „ARTIG SEIN“ (docs/regionen/RAUNWALD.md §3). Schrift nach +x."""
    t = Teil()
    ast_form(t, [Vector((0, 0, -0.3)), Vector((0.02, 0.05, 0.8)), Vector((0, 0.13, 1.75))], (0.07, 0.055), "HolzGrau", 9, 0.4)
    for k in range(3):
        brett(t, Vector((0.075, -0.62 + 0.03 * k, 1.0 + 0.19 * k)), Vector((0, 1.3 - 0.07 * k, 0.05 - 0.03 * k)), Vector((0, 0, 0.18)), 0.03, "HolzGrau")
    for zeile, text in enumerate(("ARTIG", "SEIN")):
        c = bpy.data.curves.new("schrift", "FONT")
        c.body, c.size, c.align_x, c.extrude = text, 0.27, "CENTER", 0.0
        ob = bpy.data.objects.new("schrift", c)
        me = ob.to_mesh()
        vs = [Vector((0.112, v.co.x + 0.02 * math.sin(v.co.y * 20), 1.33 - 0.25 * zeile + v.co.y + 0.05 * v.co.x + 0.012 * math.sin(v.co.x * 13))) for v in me.vertices]
        t.add(vs, [list(p.vertices) for p in me.polygons], "Kreide", (0.5, 0.5, 0.0))
        ob.to_mesh_clear()
        bpy.data.objects.remove(ob)
    return t


def bruecke():
    """Kleine gewölbte Holzbrücke, 7,4 m lang (x), 2,3 m breit, mit Geländer aus Ästen."""
    t = Teil()
    z = lambda x: 0.05 + 0.5 * math.cos(x / 3.7 * math.pi / 2)
    x, k = -3.65, 0
    while x < 3.62:
        b = r.uniform(0.17, 0.23)
        neig = z(x + b) - z(x)
        brett(t, Vector((x, -1.15 + r.uniform(-0.05, 0.05), z(x) - 0.03)), Vector((0, 2.3 + r.uniform(-0.06, 0.06), 0)), Vector((b - 0.012, 0, neig)), -0.05, "HolzHell")
        x, k = x + b, k + 1
    for s in (-1, 1):
        ast_form(t, [Vector((-3.7 + 7.4 * v, s * 0.95, z(-3.7 + 7.4 * v) - 0.2)) for v in [i / 16 for i in range(17)]], (0.13, 0.13), "HolzDunkel", 9, 0.2)
        ast_form(t, [Vector((-3.4 + 6.8 * v, s * 1.12, z(-3.4 + 6.8 * v) + 0.92 + 0.03 * math.sin(v * 20))) for v in [i / 20 for i in range(21)]], (0.055, 0.045), "HolzDunkel", 8, 0.3)
        for i in range(6):
            x = -3.3 + 1.32 * i
            ast_form(t, [Vector((x, s * 1.12, z(x) - 0.35)), Vector((x + 0.02, s * 1.14, z(x) + 0.5)), Vector((x, s * 1.12, z(x) + 0.98))], (0.06, 0.05), "HolzDunkel", 8, 0.3)
    return t


def schwebend(mat, zahl, gross, hoch, falter=False):
    """Schwebende Lichter oder Schmetterlinge in 10 x 10 m; das Material bewegt sie (B = Flügelspitze)."""
    t = Teil()
    for _ in range(zahl):
        p, c = Vector((r.uniform(-5, 5), r.uniform(-5, 5), r.uniform(0.3, hoch))), (r.random(), r.random())
        s = gross * r.uniform(0.7, 1.3)
        if falter:
            a = r.random() * T2
            d, q = kreis(a), kreis(a + math.pi / 2)
            for sg in (-1, 1):
                t.add([p + d * s * 0.3, p + d * s * 0.9 + q * sg * s, p + d * s * 0.1 + q * sg * s * 0.95, p - d * s * 0.05], [[0, 1, 2, 3]], mat)
                t.c[-1] = ((*c, 0), (*c, 1), (*c, 0.95), (*c, 0))
                t.add([p + d * s * 0.05, p + q * sg * s * 0.8, p - d * s * 0.7 + q * sg * s * 0.5, p - d * s * 0.25], [[0, 1, 2, 3]], mat)
                t.c[-1] = ((*c, 0), (*c, 0.8), (*c, 0.5), (*c, 0))
        else:
            for u, w in ((Vector((1, 0, 0)), OBEN), (Vector((0, 1, 0)), OBEN), (Vector((1, 0, 0)), Vector((0, 1, 0)))):   # aus jeder Richtung sichtbar
                t.add([p + u * s, p + w * s, p - u * s, p - w * s], [[0, 1, 2, 3]], mat, (*c, 0.0))
    return t


# ---------- Gelände ----------

def boden(name):
    w, t = wp.Wald(name), Teil()
    g, st = w.gelaende, 0.5
    nx, ny = int(g["lang"] / st), int(g["breit"] / st)
    ort = [(i * st, j * st - g["breit"] / 2) for i in range(nx + 1) for j in range(ny + 1)]
    vs = [(x, -y, w.hoehe(x, y)) for x, y in ort]   # Unreal: y nach rechts, Blender: y nach links
    fs = [[i * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j, i * (ny + 1) + j] for i in range(nx) for j in range(ny)]
    t.add(vs, fs, "Boden" + name, smooth=True)
    weg = [min(max(1.3 - abs(y - w.weg_y(x)) / 1.35 + 0.35 * wp.rauschen(x / 1.3, y / 1.3, 8), 0), 1) for x, y in ort]
    gruen = [min(max(0.5 + 0.8 * wp.rauschen(x / 6, y / 6, 9), 0), 1) for x, y in ort]
    t.c = [tuple((0.5, weg[i], gruen[i]) for i in f) for f in fs]
    return t


def bach(name):
    """Wasserband; Eckenfarbe R = Tiefe / 3 m wie beim Uferwasser."""
    w, t = wp.Wald(name), Teil()
    b, breit = w.gelaende["bach"], w.gelaende["breit"]
    n, m, z = int(breit / 0.5), 14, b["spiegel"]
    ort = [(w.bach_x(-breit / 2 + j * 0.5) - 3.5 + 7.0 * i / m, -breit / 2 + j * 0.5) for j in range(n + 1) for i in range(m + 1)]
    fs = [[(j + 1) * (m + 1) + i, (j + 1) * (m + 1) + i + 1, j * (m + 1) + i + 1, j * (m + 1) + i] for j in range(n) for i in range(m)]
    t.add([(x, -y, z) for x, y in ort], fs, "Bach", smooth=True)
    tief = [min(max((z - w.hoehe(x, y)) / 3, 0), 1) for x, y in ort]
    t.c = [tuple((tief[i], 0, 0) for i in f) for f in fs]
    return t


BAEUME = {"Raunbaum_Glut": lambda: raunbaum(True), "Raunbaum_A": lambda: raunbaum(False), "Raunbaum_B": lambda: raunbaum(False), "Wurzelbogen": wurzelbogen,
          "Birke_A": birke, "Birke_B": birke, "Birke_C": birke, "Birke_D": birke, "Schaukelbaum": schaukelbaum, "Buche_A": buche, "Buche_B": buche,
          "Dornbaum_A": dornbaum, "Dornbaum_B": dornbaum, "Dornbaum_C": dornbaum, "Kahlfichte_A": kahlfichte, "Kahlfichte_B": kahlfichte, "Kahlfichte_C": kahlfichte}
TEILE = {
    "Runenstein_A": lambda: runenstein(2.3), "Runenstein_B": lambda: runenstein(1.5), "Runenstein_C": lambda: runenstein(1.1),
    "Leuchtpilz_Riese": lambda: pilzgruppe(6, 2.5, "PilzNacht", "PilzStiel", "Glimm", flach=0.55), "Leuchtpilz_A": lambda: pilzgruppe(9, 0.42, "PilzNacht", "PilzStiel", "Glimm"),
    "Leuchtpilz_B": lambda: pilzgruppe(14, 0.26, "PilzNacht", "PilzStiel", "GlimmLila", flach=0.7), "Leuchtpilz_C": lambda: pilzgruppe(5, 0.85, "PilzNacht", "PilzStiel", "Glimm", flach=0.42),
    "Fliegenpilz_A": lambda: pilzgruppe(5, 0.3, "PilzRot", "PilzWeiss", "PilzWeiss", ("PilzWeiss", 22)), "Fliegenpilz_B": lambda: pilzgruppe(3, 1.1, "PilzRot", "PilzWeiss", "PilzWeiss", ("PilzWeiss", 40)),
    "Bleichpilz": lambda: pilzgruppe(16, 0.17, "PilzBleich", "PilzBleich", "PilzBleich", flach=0.8),
    "Gras_Mondfarn_A": lambda: farn("Farn", 0.85, rand="Glimm"), "Gras_Mondfarn_B": lambda: farn("Farn", 1.25, 16), "Gras_Farn_Tot": lambda: farn("FarnTot", 0.9, 11), "Gras_Farn_Hell": lambda: farn("FarnHell", 0.8),
    "Gras_Teppich_A": lambda: waldteppich(False), "Gras_Teppich_B": lambda: waldteppich(True), "Wichtelhaus": wichtelhaus, "Mondquell": mondquell, "Schwebelaterne": schwebelaterne,
    "Laub_Tot": laubreste, "Gras_Glocken": glockenblumen, "Gras_Mond": lambda: gras("GrasMond", 170, 0.32, 0.8), "Gras_Duerr": lambda: gras("GrasDuerr", 150, 0.6, 0.8, 0.005, 0.7), "Gras_Moos": lambda: gras("Moos", 420, 0.07, 0.7, 0.007, 0.9),
    "Gras_Wiese_A": lambda: wiese(("Mohn", "Margerite", "Kornblume")), "Gras_Wiese_B": lambda: wiese(("Margerite", "Butterblume", "LupineRosa")), "Gras_Wiese_C": lambda: wiese(("LupineLila", "Kornblume", "Butterblume", "Mohn")),
    "Gras_Wiese_D": lambda: gras("GrasWiese", 420, 0.36, 1.4), "Busch_Rosa": lambda: bluetenbusch("BlumeRosa"), "Busch_Weiss": lambda: bluetenbusch("BlumeWeiss"),
    "Dornranke_A": dornranke, "Dornranke_B": dornranke, "Totholz_Moos": lambda: totholz(True), "Totholz_Kahl": lambda: totholz(False), "Fels_A": lambda: fels(0.9), "Fels_B": lambda: fels(0.5), "Fels_C": lambda: fels(1.6),
    "Puppe_A": puppe, "Puppe_B": puppe, "Puppe_C": puppe, "Kraehe": kraehe, "Schild_Artig": schild, "Bruecke": bruecke,
    "Laub_Glimmlichter": lambda: schwebend("Schwebelicht", 44, 0.006, 4.0), "Laub_Falter": lambda: schwebend("Falter", 16, 0.05, 2.6, True), "Laub_Sonnenstaub": lambda: schwebend("Sonnenstaub", 260, 0.006, 6),
    "Boden_Froehlich": lambda: boden("Froehlich"), "Boden_Duester": lambda: boden("Duester"), "Bach_Froehlich": lambda: bach("Froehlich"),
}


def alle():
    """Name -> Bauanleitung; Bäume ergeben zwei Dateien (Holz, Laub), gebaut wird nur einmal."""
    fertig, out = {}, {}

    def gesaet(name, bau, i=None):
        def los():
            if name not in fertig:
                r.seed(name)
                fertig[name] = bau()
            return fertig[name] if i is None else fertig[name][i]
        return los
    for n, b in BAEUME.items():
        out["SM_Wald_" + n], out["SM_Wald_Laub_" + n] = gesaet(n, b, 0), gesaet(n, b, 1)
    out.update({"SM_Wald_" + n: gesaet(n, b) for n, b in TEILE.items()})
    return out


if __name__ == "__main__":
    ab.main(alle())
