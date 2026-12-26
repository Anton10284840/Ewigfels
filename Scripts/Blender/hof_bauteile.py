"""
Leben und Alter für den Akademie-Hof: Blütenbaum, Efeu und Rosen an Pfeilern und Torbogen, Büsche, Farn, Blumen, Fugengrün,
versunkener Runenbogen, Statue, Brücke, Truhe, Karren, Banner. Eigene Arbeit, keine Fremdteile.

  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/hof_bauteile.py -- <Ordner Akademie> <Ordner Prolog> [Teil,Teil]

Pflanzen und Stein nutzen den Baukasten der Akademie (Material über die Welt), Holz und Stoff den des Prologs (UV in Metern).
Ranken liegen in den Maßen der Fassadenteile (fluegel, torhaus) und werden mit deren Lage gesetzt.
Danach im Editor: Scripts/Python/build_hof.py
"""
import math
import os
import random
import sys

import bpy  # noqa: F401
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import akademie_bauteile as ab  # noqa: E402
import prolog_bauteile as pb  # noqa: E402
from akademie_bauteile import BUCHE, EFEU, Teil, _blatt, bogen, stein_farbe  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
NEU = ["Kirsche", "Rose", "Busch", "Farn", "Blume", "Rinde", "Hortensie"]
NEU += ["Weide", "Seerose", "Fallend", "Pollen", "Uferwasser"]
ab.MATS += [m for m in NEU if m not in ab.MATS]
ab.MI.update({n: i for i, n in enumerate(ab.MATS)})
T2, OBEN = 2 * math.pi, Vector((0, 0, 1))
r = random.Random(1)   # je Teil neu gesät
PETALE = [(0.3, 0.25), (0.46, 0.62), (0.26, 0.96), (0.0, 0.88)]
SPITZ = [(0.16, 0.18), (0.2, 0.45), (0.12, 0.75), (0.0, 1.0)]


def rausch(p, f=1.0, s=0.0):
    return noise.noise(Vector(p) * f + Vector((s, 1.7 * s, -s)))


def zufallsrichtung():
    while True:
        v = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))
        if 0.1 < v.length < 1:
            return v.normalized()


def stamm(t, punkte, r0, r1, mat="Rinde", segs=9, knorrig=0.0):
    """Runder, unregelmäßiger Ast entlang von Punkten."""
    n, vs, m = None, [], len(punkte)
    s0 = r.random() * 40
    for i, q in enumerate(punkte):
        w = (punkte[min(i + 1, m - 1)] - punkte[max(i - 1, 0)]).normalized()
        n = (n - w * n.dot(w)).normalized() if n else w.orthogonal().normalized()
        b = w.cross(n)
        rr = r0 + (r1 - r0) * i / (m - 1)
        for k in range(segs):
            a = T2 * k / segs
            e = 1 + knorrig * rausch((math.cos(a), math.sin(a), i * 0.35), 1.3, s0)
            vs.append(q + (n * math.cos(a) + b * math.sin(a)) * rr * e)
    fs = [[i * segs + k, i * segs + (k + 1) % segs, (i + 1) * segs + (k + 1) % segs, (i + 1) * segs + k] for i in range(m - 1) for k in range(segs)]
    fs.append([(m - 1) * segs + k for k in range(segs)])
    t.add(vs, fs, mat, (0.4 + 0.2 * r.random(), 0.5, r.random()), True)


def bluete(t, p, n, s, mat, blaetter=5, form=PETALE, offen=0.45):
    """Blüte aus einzelnen Blättern; offen 0 = Knospe, 1 = flach."""
    n = n.normalized()
    u = n.orthogonal().normalized()
    v = n.cross(u)
    a0, c = r.random() * T2, (r.random(), r.random(), 0.8)
    for i in range(blaetter):
        a = a0 + T2 * i / blaetter
        d = (u * math.cos(a) + v * math.sin(a)) * offen + n * (1 - offen)
        d.normalize()
        q = n.cross(d).normalized()
        vs = [p] + [p + q * (x * s) + d * (y * s) for x, y in form] + [p - q * (x * s) + d * (y * s) for x, y in form[:-1][::-1]]
        t.add(vs, [list(range(len(vs)))], mat, c)


# ---------- Blütenbaum ----------

def bluetenbaum():
    """Alter Kirschbaum, 8 m: Blickfang im Hof."""
    t = Teil()

    def ast(p, d, rad, lang, stufe):
        n = 9 if stufe == 0 else 6
        pts = [p]
        for i in range(n):
            zug = Vector((d.x, d.y, 0)) * 0.10 + OBEN * (0.16 if stufe < 2 else 0.0)
            d = (d + zufallsrichtung() * (0.10 + 0.05 * stufe) + zug).normalized()
            pts.append(pts[-1] + d * lang / n)
        stamm(t, pts, rad, rad * (0.72 if stufe == 0 else 0.5), segs=(18, 11, 8, 6, 4)[stufe], knorrig=(0.5, 0.35, 0.2, 0, 0)[stufe])
        if stufe >= 3:
            for _ in range(30 if stufe == 3 else 52):   # Blütenbüschel am Zweig
                q = pts[0].lerp(pts[-1], r.random()) if r.random() < 0.3 else r.choice(pts[1:])
                w = zufallsrichtung()
                w.z = abs(w.z) * 0.6 + w.z * 0.4
                bluete(t, q + w * r.uniform(0.02, 0.13), w + OBEN * 0.2, r.uniform(0.045, 0.075), "Kirsche", offen=r.uniform(0.35, 0.8))
        if stufe == 4:
            return
        zahl = (4, 4, 4, 4)[stufe]
        a0 = r.random() * T2
        for k in range(zahl):
            a = a0 + T2 * (k + r.uniform(-0.25, 0.25)) / zahl
            quer = d.orthogonal().normalized()
            seite = Matrix.Rotation(a, 3, d) @ quer
            offen = (0.95, 0.85, 0.9, 1.0)[stufe] * r.uniform(0.75, 1.2)
            start = pts[-1] if k < 2 else pts[-2 - (k % 2)]
            ast(start, (d + seite * offen).normalized(), rad * (0.62, 0.55, 0.5, 0.5)[stufe], (2.0, 1.45, 0.95, 0.55)[stufe] * r.uniform(0.8, 1.2), stufe + 1)
    ast(Vector((0, 0, -0.1)), Vector((0.12, 0.05, 1)).normalized(), 0.34, 2.1, 0)
    for k in range(7):   # Wurzelanlauf
        a = T2 * (k + r.uniform(-0.3, 0.3)) / 7
        e = Vector((math.cos(a), math.sin(a), 0))
        l = r.uniform(0.6, 1.3)
        stamm(t, [e * 0.12 + OBEN * 0.55, e * 0.32 + OBEN * 0.22, e * (0.3 + l * 0.4) + OBEN * 0.07, e * (0.3 + l) - OBEN * 0.08], 0.16, 0.04, segs=9, knorrig=0.4)
    return t


def bluetenteppich():
    """Gefallene Blütenblätter, dicht am Stamm, nach außen dünner."""
    t = Teil()
    for _ in range(2600):
        a, d = r.random() * T2, abs(r.gauss(0, 1.9))
        nn = Vector((r.gauss(0, 0.3), r.gauss(0, 0.3), 1))
        _blatt(t, Vector((d * math.cos(a), d * math.sin(a), r.uniform(0.01, 0.03))), nn, Vector((r.gauss(0, 1), r.gauss(0, 1), 0.01)), r.uniform(0.03, 0.05), "Kirsche", r, PETALE, r.uniform(0, 0.5))
    return t


def weide():
    """Trauerweide am Ufer, 8 m: hängende Zweige rahmen den Blick."""
    t = Teil()
    fuss_ = [Vector((0, 0, -0.3)), Vector((0.1, 0.05, 0.9)), Vector((0.35, 0, 2.1)), Vector((0.5, 0.1, 3.3))]
    stamm(t, fuss_, 0.42, 0.27, segs=18, knorrig=0.6)
    for k in range(11):
        a, l = T2 * k / 11 + r.uniform(-0.2, 0.2), r.uniform(2.2, 4.0)
        d = Vector((math.cos(a), math.sin(a), 0))
        hoch = r.uniform(2.4, 4.4)
        bogen_ = [fuss_[-1] + d * (l * v) + OBEN * (hoch * math.sin(v * 2.3) - 0.25 * v) + zufallsrichtung() * 0.08 for v in [i / 12 for i in range(13)]]
        stamm(t, bogen_, 0.13, 0.025, segs=8, knorrig=0.2)
        for _ in range(26):
            p = bogen_[r.randrange(4, 13)] + zufallsrichtung() * 0.35
            lang, weg = r.uniform(1.6, min(p.z - 0.5, 5.2)), d * r.uniform(0.1, 0.5) + zufallsrichtung() * 0.15
            pts = [p + weg * math.sin(v * 1.5) - OBEN * lang * v ** 1.15 for v in [i / 10 for i in range(11)]]
            stamm(t, pts, 0.008, 0.002, segs=4)
            for _ in range(round(lang * 34)):
                v = r.random()
                _blatt(t, pts[int(v * 10)].lerp(pts[min(int(v * 10) + 1, 10)], v * 10 % 1), zufallsrichtung() + OBEN * 0.3, zufallsrichtung() * 0.7 - OBEN, r.uniform(0.09, 0.16), "Weide", r, SPITZ, 0.1)
    return t


def fallend(mat, zahl, gross, form):
    """Schwebende Blätter oder Pollen in 10 x 10 x 7 m; das Material lässt sie sinken (Eckenfarbe R = Starthöhe)."""
    t = Teil()
    for _ in range(zahl):
        k = r.random()
        _blatt(t, Vector((r.uniform(-5, 5), r.uniform(-5, 5), k * 7)), zufallsrichtung(), zufallsrichtung(), gross * r.uniform(0.7, 1.3), mat, r, form, 0.4)
        t.c[-2:] = [(k, r.random(), r.random())] * 2
    return t


def seerosen():
    """Seerosenfeld, 3 m: Blätter mit Kerbe, ein paar Blüten."""
    t, orte = Teil(), []
    while len(orte) < 26:
        x, y, s = r.gauss(0, 0.8), r.gauss(0, 0.6), r.uniform(0.12, 0.26)
        if all(math.hypot(x - a, y - b) > (s + c) * 0.93 for a, b, c in orte):
            orte.append((x, y, s))
            a0, n = r.random() * T2, 26
            rand = [(x + s * k * math.cos(a0 + 0.16 + (T2 - 0.32) * i / n), y + s * k * math.sin(a0 + 0.16 + (T2 - 0.32) * i / n), 0.008 + (0.012 + 0.012 * r.random()) * (k > 0.9)) for k in (0.92, 1.0) for i in range(n + 1)]
            c = (r.random(), r.random(), 0.5)
            t.add([(x, y, 0.008)] + rand[:n + 1], [[0, i + 1, i + 2] for i in range(n)], "Seerose", c)
            t.add(rand, [[i, n + 1 + i, n + 2 + i, i + 1] for i in range(n)], "Seerose", c)
    for x, y, s in orte[::5]:
        for offen, k in ((0.9, 1.0), (0.65, 0.85), (0.35, 0.65)):
            bluete(t, Vector((x + s, y, 0.03)), OBEN, 0.1 * k, "Hortensie", 9, SPITZ, offen)
    return t


def uferwasser():
    """Wasserstreifen vor SM_Ufer: Eckenfarbe R = echte Wassertiefe / 3 m, für klares Wasser am Rand."""
    t = Teil()
    nx, ny = 200, 90
    xs, ys = [-30 + 60 * i / nx for i in range(nx + 1)], [-7 + 29 * j / ny for j in range(ny + 1)]
    pb.rng.seed("SM_Ufer")
    tief = lambda x, y: min(max((-1.2 - pb.uferhoehe(x, y)) / 3, 0), 1)
    rand = lambda x, y: max(0, abs(x) - 22) / 8   # seitlich in den See überblenden
    f = [[min(1, tief(x, y) + rand(x, y) ** 2 + max(0, y - 17) / 5) for x in xs] for y in ys]
    vs = [(x, y, 0) for y in ys for x in xs]
    fs = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(ny) for i in range(nx)]
    t.add(vs, fs, "Uferwasser", smooth=True)
    t.c = [tuple((f[k // (nx + 1)][k % (nx + 1)], 0, 0) for k in q) for q in fs]
    return t


# ---------- Ranken ----------

def ranke(t, weg, aussen, dicht=34, breit=0.22, rosen=0.0, gross=(0.07, 0.145), holz=0.012):
    """Efeu entlang eines Wegs. aussen(p) = Richtung von der Mauer weg. dicht = Blätter je Meter."""
    weg = [p + Vector((rausch(p, 2.3, 3), 0, rausch(p, 2.3, 9))) * breit * 0.8 for p in weg]
    stamm(t, [p + aussen(p) * 0.02 for p in weg], holz, holz * 0.4, segs=5)
    for a, b in zip(weg[:-1], weg[1:]):
        l = (b - a).length
        insel = 0.55 + 1.1 * max(0, rausch(a, 1.1, 5) + 0.25)
        for _ in range(max(1, round(l * dicht * insel))):
            p, n = a.lerp(b, r.random()), aussen(a)
            q = p + Vector((r.gauss(0, breit), 0, r.gauss(0, breit))) + n * r.uniform(0.02, 0.16)
            _blatt(t, q, n + zufallsrichtung() * 0.55 + OBEN * 0.35, Vector((r.gauss(0, 0.45), r.gauss(0, 0.2), -1)), r.uniform(*gross), "Efeu", r, EFEU, 0.15)
        for _ in range(round(l * rosen * insel + r.random() * 0.8) if rosen else 0):
            n = aussen(a)
            q = a.lerp(b, r.random()) + Vector((r.gauss(0, breit * 0.9), 0, r.gauss(0, breit * 0.9))) + n * r.uniform(0.12, 0.2)
            s, n = r.uniform(0.045, 0.075), n + zufallsrichtung() * 0.6
            for lage, (offen, k) in enumerate(((0.75, 1.0), (0.45, 0.8), (0.2, 0.62))):
                bluete(t, q, n, s * k, "Rose", 5, offen=offen)


def haengend(t, p, lang, n):
    """Lose herabhängende Ranke."""
    pts = [p + Vector((0.05 * math.sin(k * 0.9 + p.x * 7), 0, -lang * k / 9)) + n * 0.05 * k / 9 for k in range(10)]
    stamm(t, pts, 0.007, 0.003, segs=4)
    for i in range(round(lang * 30)):
        v = r.random()
        q = pts[int(v * 8.99)] + zufallsrichtung() * 0.05
        _blatt(t, q, n + zufallsrichtung() * 0.8, Vector((r.gauss(0, 0.5), r.gauss(0, 0.5), -1)), r.uniform(0.05, 0.095) * (1.15 - 0.5 * v), "Efeu", r, EFEU, 0.15)


def linie(*p, n=14):
    p = [Vector(q) for q in p]
    return [a.lerp(b, k / n) for a, b in zip(p[:-1], p[1:]) for k in range(n)] + [p[-1]]


def joch(art):
    """Bewuchs an einem Kreuzgang-Joch: Pfeiler bei x = -2.5, Bogen, Traufe (Maße aus fluegel)."""
    t, D, vorn = Teil(), 4.6, Vector((0, -1, 0))
    y = -D - 0.64
    hoch = (4.5, 3.4, 4.7, 2.4)[art]
    rosen = (0, 0, 3, 1.5)[art]
    for k in range((13, 8, 9, 6)[art]):   # Pfeiler vorn und an den Seiten
        x, h = -2.5 + r.uniform(-0.26, 0.26), hoch * r.uniform(0.55, 1)
        ranke(t, linie((x, y, 0), (x + r.uniform(-0.2, 0.2), y, h), n=22), lambda p: vorn, rosen=rosen, breit=0.13)
    for s in (-1, 1):
        x = -2.5 + s * 0.33
        w = Vector((s, -0.25, 0)).normalized()
        for k in range(3):
            yy = y + r.uniform(0.05, 0.5)
            ranke(t, linie((x, yy, 0), (x, yy, hoch * r.uniform(0.4, 0.85)), n=18), lambda p: w, rosen=rosen * 0.6, breit=0.08)
    b = [Vector((x * 1.16, -D - 0.24, z + 0.25)) for x, z in bogen(3.7, 3.0, 0.8, 16)]
    if art in (0, 2):   # den Bogen entlang, unterschiedlich weit
        ranke(t, b[:(24, 0, 33)[art]], lambda p: vorn, dicht=85, rosen=rosen, breit=0.15)
        ranke(t, b[:(15, 0, 21)[art]], lambda p: vorn, dicht=80, rosen=rosen, breit=0.2)
    if art in (0, 1):   # Vorhang von der Traufe
        ranke(t, linie((-2.4, -5.0, 6.05), (1.9 if art else 0.4, -5.0, 6.05), n=20), lambda p: vorn, dicht=130, breit=0.12)
        for _ in range(60 if art else 34):
            haengend(t, Vector((r.uniform(-2.4, 1.9 if art else 0.3), -5.03, 6.0)), abs(r.gauss(0.7, 0.45)) + 0.2, vorn)
    fuss(t, 4.6, lambda: (r.uniform(-2.5, 2.5), -D - 0.16 - abs(r.gauss(0, 0.12)) - (0.62 if r.random() < 0.2 else 0)))
    return t


def tor():
    """Torbogen (Maße aus torhaus): dichter Efeu rechts, dünner links, Ranken hängen in den Durchblick."""
    t, vorn = Teil(), Vector((0, -1, 0))
    b = [Vector((x * 1.2, -0.42, z + 0.35)) for x, z in bogen(5.6, 4.2, 0.85, 20)]
    for s, menge in ((1, 9), (-1, 4)):
        bein = linie((s * 3.55, -0.34, 0), (s * 3.45, -0.38, 4.4), n=26)
        weg = bein + (b[::-1] if s > 0 else b)
        for k in range(menge):
            v = Vector((r.gauss(0, 0.28), 0, 0))
            ranke(t, [p + v for p in weg[:26 + round((39 if s > 0 else 24) * r.uniform(0.3, 1))]], lambda p: vorn, dicht=60, breit=0.18, rosen=1.6)
        for k in range(menge * 3):   # die Mauer hinauf
            x = s * r.uniform(3.3, 6.6)
            ranke(t, linie((x, -0.05, 0), (x + r.uniform(-0.8, 0.8), -0.05, r.uniform(3, 8.2) if s > 0 else r.uniform(2, 5)), n=30), lambda p: vorn, dicht=40, breit=0.2)
    for _ in range(90):   # Vorhang im Bogen
        p = r.choice(b[6:-3])
        haengend(t, Vector((p.x * 0.84, r.uniform(-0.3, 0.3), p.z - 0.45)), abs(r.gauss(0.5, 0.5)) + 0.25, vorn)
    for s in (-1, 1):
        fuss(t, 6, lambda: (s * r.uniform(2.9, 6.8), -0.12 - abs(r.gauss(0, 0.25))))
    return t


def hausranke(rosen, seite):
    """Kletterpflanze an einer Hausecke: steigt schmal auf und breitet sich über dem Erdgeschoss zur Seite aus. Wand bei y = 0."""
    t, vorn = Teil(), Vector((0, -1, 0))
    for k in range(9):
        x, h = r.uniform(-0.15, 0.2), r.uniform(2.2, 3.1)
        weg = linie((seite * x, -0.04, 0), (seite * (x + 0.1), -0.05, h), n=16)
        weit = r.uniform(0.5, 3.2)
        weg += [Vector((seite * (x + 0.1 + weit * v), -0.05, h + 0.35 * math.sin(v * 2.6) + 0.12 * rausch((v * 3, k, 0)))) for v in [i / 16 for i in range(1, 17)]]
        ranke(t, weg, lambda p: vorn, dicht=44, breit=0.13, rosen=rosen, gross=(0.05, 0.1))
    fuss(t, 1.6, lambda: (r.gauss(0, 0.4), -0.12 - abs(r.gauss(0, 0.1))))
    return t


# ---------- Kleine Pflanzen ----------

def fuss(t, laenge, ort):
    """Gras, Kraut und Moos am Mauerfuß; ort() liefert x, y."""
    for _ in range(round(laenge * 34)):
        x, y = ort()
        if rausch((x, y, 0), 1.3, 2) < -0.12:
            continue
        k = r.random()
        if k < 0.8:
            bueschel(t, x, y, r.uniform(0.1, 0.34), 7)
        else:
            rosette(t, x, y, r.uniform(0.09, 0.2))


def bueschel(t, x, y, h, n, mat="Gras"):
    for _ in range(n):
        a, l = r.random() * T2, h * r.uniform(0.6, 1.2)
        d, w = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)) * r.uniform(0.003, 0.007)
        p, c = Vector((x + r.gauss(0, 0.02), y + r.gauss(0, 0.02), 0)), (r.random(), r.random())
        k = r.uniform(0.2, 0.8) * l
        pts = [p + d * k * v ** 2 + OBEN * l * v for v in (0, 0.4, 0.75, 1)]
        vs = [pts[0] - w, pts[0] + w, pts[1] - w, pts[1] + w, pts[2] - w * 0.7, pts[2] + w * 0.7, pts[3]]
        c0, c1, c2, c3 = ((*c, v) for v in (0.1, 0.45, 0.8, 1.0))
        for ecken, farben in (((0, 1, 3, 2), (c0, c0, c1, c1)), ((2, 3, 5, 4), (c1, c1, c2, c2)), ((4, 5, 6), (c2, c2, c3))):
            t.add([vs[i] for i in ecken], [list(range(len(ecken)))], mat, farben)


def rosette(t, x, y, s):
    for k in range(9):
        a = T2 * k / 9 + r.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), r.uniform(0.25, 0.9)))
        n = Vector((-math.cos(a) * 0.5, -math.sin(a) * 0.5, 1))
        _blatt(t, Vector((x, y, 0.01)), n, d, s * r.uniform(0.7, 1.2), "Busch", r, BUCHE, -0.2)


def busch(hortensie=False):
    """Dichter Strauch, 1,1 m, aus vier Kuppeln."""
    t = Teil()
    kuppeln = [(Vector((0, 0, 0.45)), 0.55)] + [(Vector((0.4 * math.cos(a), 0.4 * math.sin(a), r.uniform(0.25, 0.42))), r.uniform(0.32, 0.45)) for a in (0.3, 2.3, 4.4)]
    for m, rad in kuppeln:
        ab_ = Teil()
        ab_.lathe([(rad * 0.8 * math.sin(q), m.z - rad * 0.8 * math.cos(q)) for q in [math.pi * k / 8 for k in range(1, 8)]], m.x, m.y, 12, "Busch", (0.0, 0.1, 0.1))
        t.join(ab_)
        for _ in range(int(3300 * rad * rad * 2)):
            d = zufallsrichtung()
            if d.z < -0.5:
                continue
            q = m + d * rad * (0.86 + 0.22 * rausch(d, 3.1, rad * 9) + r.uniform(-0.12, 0.06))
            if q.z < 0.03 or any((q - m2).length < r2 * 0.75 for m2, r2 in kuppeln if m2 is not m):
                continue
            _blatt(t, q, d + OBEN * 0.5 + zufallsrichtung() * 0.4, d * 0.6 + zufallsrichtung() * 0.7, r.uniform(0.045, 0.085) * (1.4 if hortensie else 1), "Busch", r, BUCHE, 0.2)
        if hortensie:
            for _ in range(int(26 * rad)):
                d = zufallsrichtung()
                d.z = abs(d.z)
                k, kr = m + d * rad * 1.02, r.uniform(0.07, 0.11)
                for i in range(70):
                    w = zufallsrichtung()
                    if w.dot(d) > -0.35:
                        bluete(t, k + w * kr, w, 0.024, "Hortensie", 4, offen=0.85)
    return t


def farn():
    """Farnbusch, 0,8 m: gefiederte Wedel."""
    t = Teil()
    for k in range(13):
        a = T2 * k / 13 + r.uniform(-0.25, 0.25)
        d, l, steil = Vector((math.cos(a), math.sin(a), 0)), r.uniform(0.6, 1.0), r.uniform(0.6, 1.25)
        q = Vector((-math.sin(a), math.cos(a), 0))
        pts = [d * (l * v * 0.85) + OBEN * (l * (steil * v - 0.95 * steil * v ** 2.3) + 0.02) for v in [i / 26 for i in range(27)]]
        stamm(t, pts[::3] + [pts[-1]], 0.006, 0.002, "Farn", 4)
        for i in range(3, 27):
            v = i / 26
            s = 0.24 * l * math.sin(math.pi * (0.12 + 0.86 * v)) ** 0.8
            w = (pts[i] - pts[i - 1]).normalized()
            n = w.cross(q) * -1 if w.cross(q).z < 0 else w.cross(q)
            for seite in (-1, 1):
                lng = (q * seite + w * 0.45 - OBEN * 0.12).normalized()
                _blatt(t, pts[i], n, lng, s, "Farn", r, SPITZ, 0.08)
    return t


def blumen(art):
    """Wiesenblumen, 1 m Fleck: 0 weiße Margeriten, 1 violette Glocken."""
    t = Teil()
    for _ in range(38):
        x, y, h = r.gauss(0, 0.32), r.gauss(0, 0.32), r.uniform(0.14, 0.42)
        n = Vector((r.gauss(0, 0.35), r.gauss(0, 0.35), 1)).normalized()
        o = Vector((x + n.x * 0.12, y + n.y * 0.12, h))
        stamm(t, [Vector((x, y, 0)), Vector((x + n.x * 0.03, y + n.y * 0.03, h * 0.6)), o], 0.003, 0.002, "Gras", 4)
        bueschel(t, x, y, h * 0.6, 4)
        if art == 0:
            bluete(t, o, n, r.uniform(0.03, 0.045), "Blume", 11, SPITZ, 0.92)
        else:
            for k in range(6):
                z = o - OBEN * k * 0.032 + zufallsrichtung() * 0.012
                bluete(t, z, zufallsrichtung() - OBEN * 0.5, 0.026, "Hortensie", 5, offen=0.4)
    return t


def polster():
    """Rundes Moospolster mit Gras für Pflasterfugen, 40 cm."""
    t = Teil()
    for _ in range(26):
        x, y = r.gauss(0, 0.12), r.gauss(0, 0.03) if r.random() < 0.6 else r.gauss(0, 0.09)
        bueschel(t, x, y, r.uniform(0.03, 0.12), 6)
    for _ in range(5):
        rosette(t, r.gauss(0, 0.13), r.gauss(0, 0.05), r.uniform(0.04, 0.08))
    return t


def wildwuchs():
    """Hohes Gras mit Rispen, 90 cm Fleck: bricht die Rasenfläche auf."""
    t = Teil()
    for _ in range(75):
        bueschel(t, r.gauss(0, 0.26), r.gauss(0, 0.26), r.uniform(0.2, 0.55), 6)
    for _ in range(22):
        o = Vector((r.gauss(0, 0.3), r.gauss(0, 0.3), r.uniform(0.45, 0.8)))
        stamm(t, [Vector((o.x * 0.7, o.y * 0.7, 0)), Vector((o.x * 0.8, o.y * 0.8, o.z * 0.6)), o], 0.0022, 0.0012, "Gras", 4)
        for k in range(16):
            _blatt(t, o - OBEN * k * 0.009, zufallsrichtung(), zufallsrichtung() * 0.4 + OBEN, 0.03, "Gras", r, SPITZ, 0.1)
    return t


def fugengruen():
    """2 m Streifen für Bordsteine und Treppen."""
    t = Teil()
    fuss(t, 2.6, lambda: (r.uniform(-1, 1), r.gauss(0, 0.05)))
    return t


# ---------- Alter Stein ----------

def runenbogen():
    """Halb versunkener Steinring von 4 m, zerbrochen, mit Runen und Moos: älter als die Akademie."""
    t = Teil()
    weg = [(1.75 * math.cos(q), 1.75 * math.sin(q)) for q in [math.radians(-12 + 171 * k / 38) for k in range(39)]]
    prof = [(-0.24, 0.2), (-0.28, 0.12), (-0.28, -0.12), (-0.24, -0.2), (0.24, -0.2), (0.3, -0.12), (0.3, 0.12), (0.24, 0.2)]
    n = 3
    for i in range(0, 38, n):
        s = Teil()
        s.sweep(weg[i:i + n + 1], prof, "Stein", stein_farbe(), stones=n, gap=0.012)
        w = math.radians(-12 + 171 * (i + n / 2) / 38)
        m = Vector((1.75 * math.cos(w), 0, 1.75 * math.sin(w)))
        s.v = [tuple(m + Matrix.Rotation(0.03 * r.gauss(0, 1), 3, "Y") @ (Vector(p) - m)) for p in s.v]
        t.join(s)
        if i % 6 == 0:   # Rune: Strich und Haken, vertieft leuchtend
            u, v = Vector((math.cos(w), 0, math.sin(w))), Vector((-math.sin(w), 0, math.cos(w)))
            for a, b in (((-0.13, 0), (0.13, 0)), ((0.13, 0), (0.03, 0.09)), ((-0.02, 0), (-0.11, -0.08))):
                p, q = m + u * a[0] + v * a[1] - Vector((0, 0.203, 0)), m + u * b[0] + v * b[1] - Vector((0, 0.203, 0))
                quer = (q - p).cross(Vector((0, 1, 0))).normalized() * 0.011
                t.add([p - quer, p + quer, q + quer, q - quer], [[0, 1, 2, 3]], "Rune")
    o, kipp = Teil(), Matrix.Rotation(0.16, 4, "X") @ Matrix.Rotation(-0.12, 4, "Y") @ Matrix.Translation((0, 0, -0.25))
    t.v = [tuple(kipp @ Vector(p)) for p in t.v]
    o.join(t)
    for k in range(5):   # Bruchstücke im Gras
        a = r.random() * T2
        g = Teil()
        g.mx = Matrix.Translation((2.1 * math.cos(a), 1.2 * math.sin(a), 0.05)) @ Matrix.Rotation(r.random() * T2, 4, "Z") @ Matrix.Rotation(r.uniform(-0.5, 0.5), 4, "X")
        g.box(-0.24, 0.24, -0.18, 0.18, -0.2, r.uniform(0.05, 0.22), "Stein", 0.06, jitter=0.03)
        o.join(g)
    for _ in range(3):
        x = r.uniform(-1.9, -1.3)
        ranke(o, linie((x, -0.3, 0), (x * 0.95, -0.42, 1.0), (x * 0.6, -0.5, 1.6), n=9), lambda p: Vector((0, -1, 0)), dicht=60, breit=0.14)
    fuss(o, 7, lambda: (r.uniform(-2.2, 2.2), r.gauss(0, 0.32)))
    return o


def wegplatte():
    """Eine unregelmäßige, ausgetretene Platte des alten Wegs, etwa 1 m, mit Gras am Rand."""
    t, n = Teil(), r.choice((5, 6, 7))
    ecken = [(k + r.uniform(-0.22, 0.22)) / n * T2 for k in range(n)]
    ecken = [Vector((math.cos(a) * r.uniform(0.46, 0.62), math.sin(a) * r.uniform(0.36, 0.5), 0)) for a in ecken]
    rand = [ecken[k].lerp(ecken[(k + 1) % n], i / 6) * (1 + 0.03 * rausch((k, i * 0.7, 3), 1.0)) for k in range(n) for i in range(6)]   # Kanten leicht angeschlagen
    m, f = len(rand), stein_farbe()
    ringe = [(1.0, -0.16), (1.0, 0.0), (0.985, 0.022), (0.94, 0.036), (0.7, 0.036), (0.35, 0.026)]   # Mitte ausgetreten
    v = [Vector((p.x * s, p.y * s, z + (0.008 * rausch((p.x * s, p.y * s, 7), 4.0) if z > 0.03 else 0))) for s, z in ringe for p in rand] + [Vector((0, 0, 0.022))]
    q = [[a * m + i, a * m + (i + 1) % m, (a + 1) * m + (i + 1) % m, (a + 1) * m + i] for a in range(len(ringe) - 1) for i in range(m)]
    t.add(v, q + [[(len(ringe) - 1) * m + i, (len(ringe) - 1) * m + (i + 1) % m, len(v) - 1] for i in range(m)], "Stein", f)
    for _ in range(9):
        p = r.choice(rand) * r.uniform(0.98, 1.1)
        bueschel(t, p.x, p.y, r.uniform(0.04, 0.16), 5)
    return t


def wegstein():
    """Alter Wegweiser-Stein mit Rune, schief eingesunken, Farn und Moos am Fuß."""
    t, o = Teil(), Teil()
    segs, hoch, v = 36, 44, []
    for j in range(hoch + 1):   # weicher Quader, oben rund, vom Wetter zerfressen
        u = j / hoch
        z, eng = -0.4 + 1.6 * u, (1 - 0.18 * u) * math.sqrt(max(0.0, 1 - max(0, (u - 0.82) / 0.18) ** 2.4))
        for i in range(segs):
            w = T2 * i / segs
            c, q = math.cos(w), math.sin(w)
            p = Vector((0.23 * eng * math.copysign(abs(c) ** 0.45, c), 0.155 * eng * math.copysign(abs(q) ** 0.45, q), z))
            v.append(p * (1 + (0.09 * rausch(p, 3.0) + 0.035 * rausch(p, 11.0, 5)) * (0.25 if q < -0.5 and 0.45 < z < 0.95 else 1)) if j else p)
    t.add(v, [[j * segs + i, j * segs + (i + 1) % segs, (j + 1) * segs + (i + 1) % segs, (j + 1) * segs + i] for j in range(hoch) for i in range(segs)], "Stein", stein_farbe())
    for a, b in (((0, 0.55), (0, 0.92)), ((0, 0.92), (0.09, 0.8)), ((0, 0.74), (-0.09, 0.64)), ((-0.07, 0.5), (0.07, 0.5))):
        p, q = Vector((a[0], -0.162, a[1])), Vector((b[0], -0.162, b[1]))
        quer = (q - p).cross(Vector((0, 1, 0))).normalized() * 0.009
        t.add([p - quer, p + quer, q + quer, q - quer], [[0, 1, 2, 3]], "Rune")
    kipp = Matrix.Rotation(0.1, 4, "X") @ Matrix.Rotation(-0.13, 4, "Y")
    t.v = [tuple(kipp @ Vector(p)) for p in t.v]
    o.join(t)
    ranke(o, linie((-0.2, -0.17, 0), (-0.05, -0.17, 0.45), (0.16, -0.2, 0.8), n=8), lambda p: Vector((0, -1, 0)), dicht=60, breit=0.07)
    fuss(o, 1.0, lambda: (r.gauss(0, 0.3), r.gauss(0, 0.24)))
    return o


def sockel():
    t = Teil()
    t.box(-0.62, 0.62, -0.62, 0.62, -0.1, 0.16, "Zier", 0.03)
    t.box(-0.52, 0.52, -0.52, 0.52, 0.16, 0.24, "Zier", 0.025)
    t.box(-0.45, 0.45, -0.45, 0.45, 0.24, 0.62, "Stein", 0.02)
    t.box(-0.53, 0.53, -0.53, 0.53, 0.62, 0.72, "Zier", 0.03)
    fuss(t, 4, lambda: (lambda s, k: (s * 0.66, k) if r.random() < 0.5 else (k, s * 0.66))(r.choice((-1, 1)), r.uniform(-0.6, 0.6)))
    return t


def gewand(t, z0, z1, mx=Matrix.Identity(4)):
    """Verhüllte Gründerin aus Stein: Kapuzenumhang mit Falten. z0..z1 = Ausschnitt, damit Bruchstücke dieselbe Form haben."""
    prof = [(0, 0.40), (0.12, 0.385), (0.45, 0.31), (0.8, 0.255), (1.05, 0.245), (1.25, 0.275), (1.4, 0.27), (1.5, 0.2), (1.57, 0.14), (1.64, 0.135), (1.74, 0.155), (1.84, 0.14), (1.92, 0.085), (1.97, 0.0)]

    def rad(z):
        for (a, ra), (b, rb) in zip(prof[:-1], prof[1:]):
            if a <= z <= b:
                k = (z - a) / (b - a)
                k = k * k * (3 - 2 * k)
                return ra + (rb - ra) * k
        return 0.0
    segs, n = 120, max(4, round((z1 - z0) / 0.022))
    vs = []
    for j in range(n + 1):
        v = j / n
        for k in range(segs):
            a = T2 * k / segs
            c, s = math.cos(a), math.sin(a)
            z = z0 + (z1 - z0) * v
            if 0 < z0 and v < 0.12 or z1 < 1.9 and v > 0.88:   # Bruchkante
                z += 0.09 * rausch((c, s, 0), 1.6, 4)
            z = min(max(z, 0), 1.97)
            unten = max(0, 1 - z / 1.35)
            falte = (abs(math.sin(a * 9 + 1.2 * math.sin(a * 2 + z * 1.4))) ** 0.6 - 0.6) * 0.085 * (0.25 + unten)
            q = rad(z) * (1 + falte)
            tief = 0.82
            x, y = q * c, q * s * tief
            if z > 1.55 and s < -0.35:   # Kapuzenöffnung: Schatten statt Gesicht
                y += 0.105 * min(1, (-s - 0.35) / 0.25) * math.sin(math.pi * min(max((z - 1.57) / 0.3, 0), 1))
            if 0.95 < z < 1.4 and s < 0:   # verschränkte Arme unter dem Umhang
                y -= 0.075 * math.exp(-((z - 1.15 - 0.10 * abs(c)) / 0.085) ** 2) * (1 - 0.3 * abs(c))
            x += 0.012 * rausch((c * 2, s * 2, z * 5), 1, 8)
            vs.append(mx @ Vector((x, y, z)))
    fs = [[j * segs + k, j * segs + (k + 1) % segs, (j + 1) * segs + (k + 1) % segs, (j + 1) * segs + k] for j in range(n) for k in range(segs)]
    t.add(vs, fs, "Zier", (0.55, 0.35, 0.5), True)
    for reihe, w in ((0, -1), (n, 1)):   # raue Bruchflächen
        ring = vs[reihe * segs:(reihe + 1) * segs]
        m = sum(ring, Vector()) / segs
        t.add(ring + [m], [[k, (k + 1) % segs, segs][::w] for k in range(segs)], "Zier", (0.75, 0.4, 0.5))


def statue(heil):
    t = Teil()
    if heil:
        gewand(t, 0, 1.97, Matrix.Translation((0, 0, 0.72)) @ Matrix.Scale(1.12, 4))
        t.lathe([(0.02, 1.86), (0.09, 1.9), (0.11, 1.98), (0.09, 2.06), (0.02, 2.1)], 0, -0.36, 20, "Zier")   # Kugel in den Händen
    else:
        gewand(t, 0, 0.82, Matrix.Translation((0, 0, 0.72)) @ Matrix.Scale(1.12, 4))
        gewand(t, 0.86, 1.52, Matrix.Translation((0.95, 0.5, 0.26)) @ Matrix.Rotation(0.7, 4, "Z") @ Matrix.Rotation(1.52, 4, "Y") @ Matrix.Scale(1.12, 4) @ Matrix.Translation((0, 0, -1.1)))
        gewand(t, 1.55, 1.97, Matrix.Translation((-0.85, -0.75, 0.13)) @ Matrix.Rotation(2.1, 4, "Z") @ Matrix.Rotation(1.25, 4, "Y") @ Matrix.Scale(1.12, 4) @ Matrix.Translation((0, 0, -1.76)))
        for _ in range(16):
            a, d, s = r.random() * T2, r.uniform(0.75, 1.5), r.uniform(0.03, 0.09)
            g = Teil()
            g.mx = Matrix.Translation((d * math.cos(a), d * math.sin(a), s * 0.5)) @ Matrix.Rotation(r.random() * T2, 4, "Z") @ Matrix.Rotation(r.uniform(-0.6, 0.6), 4, "X")
            g.box(-s, s, -s * 0.8, s * 0.8, -s * 0.7, s * 0.7, "Zier", s * 0.3, jitter=s * 0.2)
            t.join(g)
    return t


def brueckenkopf():
    """Zwei gemauerte Widerlager, 6,6 m auseinander."""
    t = Teil()
    for s in (-1, 1):
        for i in range(3):
            y = -1.12
            z0, z1 = 0.37 * i - (0.1 if i == 0 else 0), 0.37 * (i + 1)
            while y < 1.1:
                b = min(r.uniform(0.42, 0.68), 1.12 - y)
                if 1.12 - y - b < 0.2:
                    b = 1.12 - y
                t.box(s * 3.3 - 0.34 + r.uniform(-0.02, 0.02), s * 3.3 + 0.34 + r.uniform(-0.02, 0.02), y + 0.006, y + b - 0.006, z0 + 0.005, z1 - 0.005, "Stein", 0.035, jitter=0.012)
                y += b
        t.box(s * 3.3 - 0.4, s * 3.3 + 0.4, -1.2, 1.2, 1.11, 1.21, "Zier", 0.03, jitter=0.01)
    fuss(t, 7, lambda: (r.choice((-1, 1)) * 3.3 + r.choice((-1, 1)) * 0.4, r.uniform(-1.2, 1.2)))
    return t


def schale():
    """Erinnerungsschale auf gedrehtem Fuß."""
    t = Teil()
    t.lathe([(0.46, 0), (0.46, 0.06), (0.4, 0.09), (0.3, 0.12), (0.16, 0.2), (0.12, 0.28), (0.14, 0.33), (0.3, 0.4), (0.44, 0.5), (0.47, 0.56), (0.45, 0.58), (0.4, 0.55), (0.25, 0.47), (0.02, 0.45)], 0, 0, 40, "Zier")
    fuss(t, 2.5, lambda: (lambda a: (0.47 * math.cos(a), 0.47 * math.sin(a)))(r.random() * T2))
    return t


# ---------- Holz und Stoff (Baukasten Prolog) ----------

def bruecke(heil):
    t = pb.Teil()
    g = pb.rng
    if heil:
        for y in (-0.8, 0.0, 0.8):
            t.quader(-3.05, 3.05, y - 0.08, y + 0.08, 0.86, 1.04, "HolzNass", r=0.02, krumm=0.03, wetter=2)
        x = -3.05
        while x < 3.0:
            b = min(g.uniform(0.16, 0.24), 3.05 - x)
            u = g.uniform(-0.05, 0.05)
            if b > 0.05:
                t.bohle((x + b / 2, -1.02 + u, 1.12), (x + b / 2, 1.02 + u, 1.12 + g.uniform(-0.01, 0.01)), b - 0.012, 0.15, "HolzGrau", r=0.014, krumm=0.01, wetter=2.2)
            x += b
    else:
        for x0, x1, y0, dreh, kipp, z in ((-3.0, -0.9, 0.1, 0.09, 0.42, 0.62), (0.7, 3.0, -0.15, -0.14, -0.36, 0.55)):
            s, l = pb.Teil(), x1 - x0
            for y in (-0.7, 0.1, 0.8):
                s.quader(-l / 2, l / 2 * g.uniform(0.75, 1), y - 0.08, y + 0.08, -0.17, 0.0, "HolzNass", r=0.02, krumm=0.03, wetter=3)
            x = -l / 2
            while x < l / 2 - 0.1:
                b = g.uniform(0.16, 0.24)
                if g.random() > 0.16:
                    s.bohle((x + b / 2, -1.0 + g.uniform(-0.06, 0.3), 0.03), (x + b / 2 + g.uniform(-0.05, 0.05), 1.0 - g.uniform(-0.06, 0.45), 0.03), b - 0.014, 0.05, "HolzGrau", r=0.012, krumm=0.015, wetter=3)
                x += b
            t.dazu(s, pb.lage((x0 + x1) / 2, y0, z, dreh, kipp))
        for _ in range(9):   # lose Bohlen am Boden
            t.dazu(brett(g.uniform(0.6, 1.5)), pb.lage(g.uniform(-1.6, 1.6), g.uniform(-1.2, 1.2), g.uniform(0.03, 0.1), g.random() * T2, g.uniform(-0.05, 0.05), g.uniform(-0.05, 0.05)))
    return t


def brett(l):
    t = pb.Teil()
    t.quader(-l / 2, l / 2, -0.09, 0.09, -0.025, 0.025, "HolzGrau", r=0.012, krumm=0.02, wetter=3)
    return t


def truhe_teil(deckel):
    """Truhe aus dem Prolog in Kiste und Deckel zerlegt; Deckel dreht um die hintere Oberkante."""
    q, t = pb.truhe(), pb.Teil()
    s = 1.18
    for f, u, c, m in zip(q.f, q.uv, q.c, q.m):
        z = sum(q.v[i][2] for i in f) / len(f)
        if (z > 0.365) == deckel:
            p = [Vector(q.v[i]) * s - (Vector((0, 0.23, 0.372)) * s if deckel else Vector()) for i in f]
            t.netz(p, [list(range(len(p)))], [u], q.mats[m], list(c))
    if not deckel:
        t.quader(-0.48, 0.48, -0.25, 0.25, 0.38, 0.41, "Dunkel", r=0.002)
    return t


def karren():
    """Handkarren mit Speichenrädern, beladen mit Fass, Säcken und Kürbissen aus Stoff: jemand arbeitet hier."""
    t, g = pb.Teil(), pb.rng
    for k in range(5):
        y = -0.5 + 0.2 * k
        t.quader(-0.95, 0.95, y + 0.004, y + 0.196, 0.70, 0.735, "HolzGrau", r=0.01, wetter=2)
    for y in (-0.42, 0.42):   # Holme
        t.bohle((-1.0, y, 0.66), (2.05, y * 0.8, 0.78), 0.075, 0.075, "HolzGrau", r=0.02, krumm=0.02, wetter=2)
    for x in (-0.6, 0.0, 0.6):
        t.quader(x - 0.04, x + 0.04, -0.5, 0.5, 0.60, 0.70, "HolzNass", r=0.012)
    for s in (-1, 1):
        for k in range(2):
            t.quader(-0.95, 0.95, s * 0.52 - 0.015, s * 0.52 + 0.015, 0.76 + 0.17 * k, 0.91 + 0.17 * k, "HolzGrau", r=0.01, krumm=0.01, wetter=2)
        for x in (-0.85, 0.0, 0.85):
            t.quader(x - 0.03, x + 0.03, s * 0.55 - 0.03, s * 0.55 + 0.03, 0.62, 1.16, "HolzNass", r=0.01)
    for k in range(2):
        t.quader(-0.965, -0.935, -0.5, 0.5, 0.76 + 0.17 * k, 0.91 + 0.17 * k, "HolzGrau", r=0.01, wetter=2)
    t.rohr([(-0.15, -0.78, 0.52), (-0.15, 0.78, 0.52)], 0.032, "Eisen", 12)
    for s in (-1, 1):
        y, m = s * 0.68, Vector((-0.15, s * 0.68, 0.52))
        kreis = lambda rad, dy, n=48: [m + Vector((rad * math.cos(T2 * i / n), dy, rad * math.sin(T2 * i / n))) for i in range(n)]
        for ra, ri, dy, mat in ((0.52, 0.44, 0.033, "HolzGrau"), (0.532, 0.518, 0.037, "Eisen")):   # Felge, Reifen
            t.gitter([kreis(ra, -dy), kreis(ra, dy), kreis(ri, dy), kreis(ri, -dy), kreis(ra, -dy)], mat, zu=True)
        t.dreh([(0, -0.1), (0.055, -0.1), (0.075, -0.05), (0.085, 0), (0.075, 0.05), (0.055, 0.1), (0, 0.1)], m, "HolzNass", 20, Matrix.Rotation(math.pi / 2, 3, "X"))
        for i in range(10):
            d = Vector((math.cos(T2 * i / 10), 0, math.sin(T2 * i / 10)))
            t.rohr([m + d * 0.06, m + d * 0.25, m + d * 0.455], 0.022, "HolzGrau", 8, 0.017)
    t.quader(1.15, 1.21, -0.03, 0.03, 0.0, 0.7, "HolzGrau", r=0.012)   # Stütze
    for x, y, z, b, mat in ((-0.55, -0.2, 0.735, 0.27, "Leinen"), (-0.5, 0.26, 0.735, 0.24, "Leinen"), (-0.42, 0.02, 1.05, 0.22, "Leinen")):   # Säcke
        t.dreh([(0, z), (b * 0.85, z + 0.01), (b, z + b * 0.45), (b * 0.92, z + b * 1.0), (b * 0.55, z + b * 1.42), (b * 0.22, z + b * 1.62), (b * 0.2, z + b * 1.68), (b * 0.36, z + b * 1.9), (0, z + b * 1.8)], (x, y, 0), mat, 32, eier=0.22)
        t.rohr([(x + b * 0.23 * math.cos(q), y + b * 0.23 * math.sin(q), z + b * 1.65) for q in [T2 * i / 16 for i in range(17)]], 0.009, "Seil", 6)
    for k in range(3):   # Bücherstapel, Seilrolle
        pb.buch(t, 0.42 + g.uniform(-.02, .02), -0.1, 0.735 + 0.07 * k, 0.24, 0.32, 0.065, pb.BUCH[k], dreh=g.uniform(-0.3, 0.3))
    pb.seilrolle(t, 0.35, 0.18, 0.74, 0.19)
    return t


def banner():
    """Langes Banner an der Eisenstange, 1,5 x 4,4 m, Falten im Wind, goldene Borte, Notenring mit Stern."""
    t = pb.Teil()
    B, L = 1.5, 4.4

    def ort(u, v, vor=0.0):   # u -0.5..0.5, v 0..1
        y = -0.28 + 0.07 * math.sin(u * 13 + 1.5 * v) * (0.35 + v) + 0.05 * math.sin(v * 7 + u * 3) * v
        zipfel = 0.34 * (1 - abs(u) * 2) if v > 0.93 else 0
        return Vector((u * B * (1 - 0.03 * v), y - vor, -v * L - zipfel * (v - 0.93) / 0.07))
    ni, nj = 60, 120
    t.gitter([[ort(i / ni - 0.5, j / nj) for i in range(ni + 1)] for j in range(nj + 1)], "Banner")
    for s in (-1, 1):   # Borte
        t.gitter([[ort(s * u, j / nj, 0.006) for u in ((0.44, 0.46, 0.475, 0.49) if s < 0 else (0.49, 0.475, 0.46, 0.44))] for j in range(nj + 1)], "Goldborte")
    t.gitter([[ort(i / ni * 0.96 - 0.48, v, 0.006) for i in range(ni + 1)] for v in (0.915, 0.92, 0.93, 0.94)], "Goldborte")

    def flach(punkte):   # Zeichen auf den Stoff gelegt: (x, z) in Metern um die Mitte
        return [ort(x / B, 0.4 - z / L, 0.008) for x, z in punkte]
    k = 72
    t.gitter([flach([(ra * math.cos(T2 * i / k), ra * math.sin(T2 * i / k)) for i in range(k)]) for ra in (0.5, 0.47, 0.44)], "Goldborte", zu=True)
    t.gitter([flach([(ra * math.cos(T2 * i / k), ra * math.sin(T2 * i / k)) for i in range(k)]) for ra in (0.41, 0.395)], "Goldborte", zu=True)
    rs = [0.09 + 0.28 * abs(math.cos(T2 * i / k * 2)) ** 7 + 0.12 * abs(math.sin(T2 * i / k * 2)) ** 9 for i in range(k)]
    t.gitter([flach([(f * rs[i] * math.sin(T2 * i / k), f * rs[i] * math.cos(T2 * i / k)) for i in range(k)]) for f in (0.02, 0.35, 0.7, 1.0)], "Goldborte", zu=True)
    t.rohr([(-0.92, -0.28, 0.03), (0.92, -0.28, 0.03)], 0.026, "Eisen", 12)
    for s in (-1, 1):
        t.dreh([(0, -0.05), (0.05, -0.02), (0.055, 0.02), (0.02, 0.07), (0, 0.13)], (s * 0.93, -0.28, 0.03), "Messing", 16, Matrix.Rotation(s * math.pi / 2, 3, "Y"))
        t.rohr([(s * 0.8, 0.02, 0.0), (s * 0.8, -0.2, 0.0), (s * 0.8, -0.28, 0.03)], 0.018, "Eisen", 8)
    for i in range(9):
        x = -0.68 + 0.17 * i
        t.rohr([(x, -0.28 + 0.036 * math.cos(q), 0.03 + 0.036 * math.sin(q)) for q in [T2 * j / 14 for j in range(15)]], 0.007, "Messing", 6)
    return t


STEIN = {
    "SM_Akad_Baum_Bluete": bluetenbaum, "SM_Akad_Laub_Bluete": bluetenteppich, "SM_Akad_Efeu_Tor": tor,
    "SM_Akad_Efeu_Joch_A": lambda: joch(0), "SM_Akad_Efeu_Joch_B": lambda: joch(1), "SM_Akad_Efeu_Joch_C": lambda: joch(2), "SM_Akad_Efeu_Joch_D": lambda: joch(3),
    "SM_Akad_Efeu_Rosen_L": lambda: hausranke(11, 1), "SM_Akad_Efeu_Rosen_R": lambda: hausranke(11, -1), "SM_Akad_Efeu_Wein_L": lambda: hausranke(0, 1), "SM_Akad_Efeu_Wein_R": lambda: hausranke(0, -1),
    "SM_Akad_Gras_Busch": busch, "SM_Akad_Gras_Hortensie": lambda: busch(True), "SM_Akad_Gras_Farn": farn, "SM_Akad_Gras_Margerite": lambda: blumen(0), "SM_Akad_Gras_Glocken": lambda: blumen(1),
    "SM_Akad_Gras_Fuge_A": fugengruen, "SM_Akad_Gras_Fuge_B": fugengruen, **{"SM_Akad_Weg_Platte_" + k: wegplatte for k in "ABCDE"}, "SM_Akad_Weg_Stein": wegstein, "SM_Akad_Gras_Polster": polster, "SM_Akad_Gras_Wild": wildwuchs, "SM_Akad_Runenbogen": runenbogen,
    "SM_Akad_Baum_Bluete_Weide": weide, "SM_Akad_Laub_Fallend": lambda: fallend("Fallend", 170, 0.045, PETALE), "SM_Akad_Laub_Pollen": lambda: fallend("Pollen", 420, 0.011, BUCHE),
    "SM_Akad_Laub_Seerosen": seerosen, "SM_Akad_Uferwasser": uferwasser,
    "SM_Akad_Statue_Sockel": sockel, "SM_Akad_Statue_Heil": lambda: statue(True), "SM_Akad_Statue_Kaputt": lambda: statue(False), "SM_Akad_Brueckenkopf": brueckenkopf, "SM_Akad_Schale": schale,
}
HOLZ = {"SM_Hofbruecke_Heil": lambda: bruecke(True), "SM_Hofbruecke_Kaputt": lambda: bruecke(False), "SM_Truhe_Kiste": lambda: truhe_teil(False), "SM_Truhe_Deckel": lambda: truhe_teil(True), "SM_Karren": karren, "SM_Banner": banner}


def gesaet(name, bau):
    def los():
        r.seed(name)
        ab.rng.seed(name)
        return bau()
    return los


nur = ARGS[2].split(",") if len(ARGS) > 2 else [""]
ab.OUT, ab.ONLY = ARGS[0], []
ab.main({n: gesaet(n, b) for n, b in STEIN.items() if any(k in n for k in nur)})
pb.ARGS, pb.TEILE = [ARGS[1]], {n: b for n, b in HOLZ.items() if any(k in n for k in nur)}
pb.main()
