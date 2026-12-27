"""
Baukasten „Kesselbrunn“: Fachwerkhäuser mit Schieferdach, Marktstände, Marktbrunnen, Kopfsteinpflaster, Talkessel.
Eigene Arbeit, keine Fremdteile. Helfer kommen aus akademie_bauteile.py, Haustypen aus Content/Data/World/Kesselbrunn_Dorf.json.
Danach im Editor: Scripts/Python/build_kesselbrunn.py

  blender -b --factory-startup -P Scripts/Blender/kesselbrunn_bauteile.py -- <Zielordner> [Teil,Teil]

Maße in Metern. Häuser: Mitte der Front im Ursprung, Front schaut nach -Y, Haus steht nach +Y.
Eckenfarbe: R = Helligkeit, G = Farbton, B = bei Balken die Maserung (0 senkrecht, 0.25 schräg /, 0.5 waagrecht, 0.75 schräg \\).
"""
import math
import os
import random
import sys

import bpy  # noqa: F401  (zuerst: bringt bmesh und mathutils mit)
from mathutils import Matrix, Vector, noise

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "..", "Python")]
import akademie_bauteile as ab  # noqa: E402
import kesselbrunn_plan as kp  # noqa: E402
from akademie_bauteile import Teil, _stab, bogen, gedreht, gesims, orient, prisma, profil, stein_farbe  # noqa: E402

NEU = ["Balken", "PutzOcker", "PutzCreme", "PutzRose", "LadenGruen", "LadenBlau", "LadenRot", "LadenBraun", "Rahmen", "Ziegel", "Kopfstein", "Fuge", "Boden",
       "Bluete", "StoffRot", "StoffCreme", "StoffBlau", "StoffGold", "Brot", "Apfel", "Kohl", "Kuerbis", "Quarz", "Papier", "Bronze", "Dampf", "Rauch", "Lampe",
       "PutzGelb", "PutzGruen", "PutzBlau", "PutzLila", "LadenLila", "LadenTuerkis", "LadenGelb", "DachRot", "DachGruen", "DachBlau", "DachLila",
       "TrankRot", "TrankGruen", "TrankBlau", "TrankLila", "LampionRot", "LampionGold", "LampionBlau", "LampionGruen", "SudGruen", "SudLila",
       "Mauer", "Flussstein", "Mauerfuge", "RauchRosa", "RauchGruen", "RauchBlau", "RauchGold", "RauchLila"]
ab.MATS += [m for m in NEU if m not in ab.MATS]
ab.MI.update({n: i for i, n in enumerate(ab.MATS)})

PLAN = kp.Plan()
CFG = PLAN.cfg
SENK, STEIG, WAAG, FALL = 0.0, 0.25, 0.5, 0.75
rng = ab.rng


MAUER, ZIEGELFORM, ZIERFARBE = "bruch", "schiefer", None   # setzt haus() je Haustyp


def saat(n):
    """Jedes Teil hat seinen eigenen Zufall, egal welche Teile sonst gebaut werden."""
    global rng
    rng = ab.rng = random.Random(n)


def ton(maser=SENK, s=0.18):
    return (min(max(rng.gauss(0.5, s), 0), 1), rng.random(), maser)


def verschoben(t, dx, dy, dz=0.0):
    o = Teil()
    o.v = [(x + dx, y + dy, z + dz) for x, y, z in t.v]
    o.f, o.m, o.c, o.smooth = t.f, t.m, t.c, t.smooth
    return o


def balken(t, x0, x1, z0, z1, y=0.0, tief=0.2, mat="Balken", maser=None, b=0.014):
    if maser is None:
        maser = WAAG if x1 - x0 > z1 - z0 else SENK
    o = rng.uniform(-0.008, 0.008)
    lang = max(x1 - x0, z1 - z0)
    if mat != "Balken" or lang < 0.7 or min(x1 - x0, z1 - z0) < 0.09:
        t.box(x0, x1, y + o, y + tief, z0, z1, mat, b, ton(maser), jitter=0.006)
        return
    # Mit dem Beil behauen: Kanten laufen wellig, Fasen sind mal breiter, mal schmaler
    quer = x1 - x0 > z1 - z0
    h, m = (z1 - z0 if quer else x1 - x0) / 2, max(2, round(lang / 0.28))
    s0 = rng.uniform(0, 99)
    w = lambda k, e, a: a * noise.noise(Vector((k * 1.3, e * 7.1, s0)))
    vs = []
    for k in range(m + 1):
        l = lang * k / m
        c = 0.012 + 0.012 * abs(w(k, 1, 2))
        for e, (q, v) in enumerate(((-h, tief), (-h, o + c), (-h + c, o), (0, o - 0.006), (h - c, o), (h, o + c), (h, tief))):
            q += w(k, 2 if q < 0 else 3, 0.016) if q and v < tief else 0
            v += w(k, 4 + e, 0.012) if v < tief else 0
            vs.append((x0 + l, y + v, (z0 + z1) / 2 + q) if quer else ((x0 + x1) / 2 - q, y + v, z0 + l))
    fs = []
    for k in range(m):   # jedes Stück für sich nach außen drehen
        stueck = [[k * 7 + e, (k + 1) * 7 + e, (k + 1) * 7 + e + 1, k * 7 + e + 1] for e in range(6)] + ([list(range(7))] if k == 0 else []) + ([[m * 7 + e for e in range(7)]] if k == m - 1 else [])
        fs += orient(vs, stueck, sum((Vector(q) for q in vs[k * 7:k * 7 + 14]), Vector()) / 14 + Vector((0, 0.01, 0)))
    t.add(vs, fs, mat, ton(maser))


def strebe(t, a, b, breit=0.15, y=0.0, tief=0.18, bauch=0.0, mat="Balken"):
    """Schräger Balken von a nach b (x, z), bauch = Krümmung in m."""
    A, B = Vector(a), Vector(b)
    d = B - A
    n = Vector((-d.y, d.x)).normalized()
    k = max(8 if bauch else 1, round(d.length / 0.3))   # genug Stücke, damit der Balken der bauchigen Wand folgt
    weg = [tuple(A + d * (i / k) + n * (bauch * math.sin(math.pi * i / k))) for i in range(k + 1)]
    h = breit / 2
    prof = [(-h, y + tief), (-h, y + 0.012), (-h + 0.012, y), (h - 0.012, y), (h, y + 0.012), (h, y + tief)]
    t.sweep(weg, prof, mat, ton(STEIG if d.x * d.y > 0 else FALL))


def brett(t, p, dicke, mat="Balken", maser=WAAG):
    """Dünne Platte auf vier Punkten, nach unten verdickt."""
    P = [Vector(q) for q in p]
    n = (P[1] - P[0]).cross(P[2] - P[0]).normalized() * dicke
    if n.z > 0:
        n = -n
    vs = P + [q + n for q in P]
    fs = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    t.add([tuple(v) for v in vs], orient([tuple(v) for v in vs], fs, sum(vs, Vector()) / 8), mat, ton(maser))


def schalung(t, p, dicke, n=10, m=4):
    """Wie brett, aber fein unterteilt: biegt sich mit, wenn das Dach durchhängt."""
    P = [Vector(q) for q in p]
    punkt = lambda i, j: P[0].lerp(P[1], i / n).lerp(P[3].lerp(P[2], i / n), j / m)
    for i in range(n):
        for j in range(m):
            brett(t, [punkt(i, j), punkt(i + 1, j), punkt(i + 1, j + 1), punkt(i, j + 1)], dicke)


def gefach(t, x0, x1, z0, z1, mat, y=0.0):
    """Putzfeld zwischen den Balken: Kellenstriche, Dellen, manchmal abgeplatzt bis auf die Ziegel oder bemalt."""
    if x1 - x0 < 0.05 or z1 - z0 < 0.05:
        return
    b, h = x1 - x0, z1 - z0
    nx, nz = max(3, int(b / 0.075)), max(3, int(h / 0.075))
    s, loch = rng.uniform(0, 99), None
    if b > 0.55 and h > 0.55 and rng.random() < 0.2:   # Loch im Putz, meist unten in einer Ecke
        loch = (rng.choice((x0 + b * 0.18, x1 - b * 0.18)), z0 + h * rng.uniform(0.12, 0.35), rng.uniform(0.2, 0.34))
    abstand = lambda x, z: math.hypot(x - loch[0], (z - loch[1]) * 1.25) / loch[2] + 0.45 * noise.noise(Vector((x * 5, z * 5, s)))
    vs, farbe = [], []
    grund = (rng.uniform(0.42, 0.62), rng.random())
    for i in range(nx + 1):
        for j in range(nz + 1):
            u, v = i / nx, j / nz
            wolb = (1 - (2 * u - 1) ** 6) * (1 - (2 * v - 1) ** 6)
            x, z = x0 + b * u, z0 + h * v
            kelle = noise.noise(Vector((x * 6 + z * 3.1, z * 2.2 - x * 1.4, s + 7)))
            q = y + 0.085 - 0.04 * wolb - 0.014 * noise.noise(Vector((x * 1.9, z * 1.9, s))) - 0.006 * kelle - 0.003 * noise.noise(Vector((x * 17, z * 17, s)))
            hell = grund[0] + 0.16 * kelle
            if loch:
                d = abstand(x, z)
                q += 0.075 * kp.stufe(1.02, 0.9, d) - 0.008 * max(0, 1 - abs(d - 1.12) / 0.12)   # Rand steht leicht ab
                hell -= 0.3 * kp.stufe(1.3, 1.0, d)
            vs.append((x, q, z))
            farbe.append((min(max(hell, 0), 1), grund[1], 0.5))
    fs = [[i * (nz + 1) + j, (i + 1) * (nz + 1) + j, (i + 1) * (nz + 1) + j + 1, i * (nz + 1) + j + 1] for i in range(nx) for j in range(nz)]
    n = len(t.f)
    t.add(vs, fs, mat, (0.5, 0.5, 0.5), smooth=True)
    t.c[n:] = [tuple(farbe[e] for e in f) for f in fs]
    if loch:   # Ziegel dahinter
        zz, reihe = z0, 0
        while zz < z1 - 0.07:
            x = x0 - (0.12 if reihe % 2 else 0)
            while x < x1:
                a, e = max(x, x0) + 0.005, min(x + 0.235, x1) - 0.005
                if e - a > 0.04 and abstand((a + e) / 2, zz + 0.035) < 1.0:
                    t.box(a, e, y + 0.06 + rng.uniform(-0.006, 0.012), y + 0.135, zz + 0.005, zz + 0.067, "Ziegel", 0.01, jitter=0.004)
                x += 0.245
            zz += 0.072
            reihe += 1
    elif ZIERFARBE and 0.6 < b < 1.8 and h > 1.1 and rng.random() < 0.3:
        malerei(t, (x0 + x1) / 2, (z0 + z1) / 2 + h * 0.24, min(b, h) * 0.17, y + 0.03, rng.choice(("stern", "mond", "sonne", "blume")))


def malerei(t, cx, cz, r, y, art):
    """Aufgesetzte Stuckfigur in Ladenfarbe: Stern, Mond, Sonne oder Blume."""
    def form(pts, mat, vor):
        n = len(pts)
        vs = [(cx + x, y - vor, cz + z) for x, z in pts] + [(cx + x * 1.12, y + 0.045, cz + z * 1.12) for x, z in pts]
        t.add(vs, orient(vs, [list(range(n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)], Vector((cx, y + 0.03, cz))), mat, ton())
    P = lambda q, a: (q * math.sin(a), q * math.cos(a))
    T = 2 * math.pi
    if art == "stern":
        form([P(r * (1 if k % 2 == 0 else 0.45), T * k / 16) for k in range(16)], ZIERFARBE, 0.008)
        form([P(r * 0.2, T * k / 10) for k in range(10)], "DingGold", 0.02)
    elif art == "mond":
        aussen, innen = [P(r, math.radians(a)) for a in range(20, 341, 20)], [(q[0] + r * 0.42, q[1]) for q in [P(r * 0.72, math.radians(a)) for a in range(330, 29, -20)]]
        m = len(innen)
        for k in range(len(aussen) - 1):
            i0, i1 = innen[m - 1 - min(k, m - 1)], innen[m - 1 - min(k + 1, m - 1)]
            vs = [(cx + x, y - 0.01, cz + z) for x, z in (aussen[k], aussen[k + 1], i1, i0)]
            t.add(vs, [[0, 1, 2, 3], [3, 2, 1, 0]], "DingGold", (0.6, 0.5, 0.5))
    elif art == "sonne":
        for k in range(12):
            a = T * k / 12
            form([P(r * 0.55, a - 0.13), P(r * (1.0 if k % 2 else 0.82), a), P(r * 0.55, a + 0.13)], "DingGold", 0.008)
        form([P(r * 0.46, T * k / 16) for k in range(16)], ZIERFARBE, 0.012)
    else:
        for k in range(6):
            a = T * k / 6
            c = P(r * 0.58, a)
            form([(c[0] + q[0], c[1] + q[1]) for q in [P(r * 0.34, T * e / 10) for e in range(10)]], ZIERFARBE, 0.006)
        form([P(r * 0.3, T * k / 12) for k in range(12)], "DingGold", 0.02)


# ---------- Fenster, Läden, Blumen ----------

def blumenkasten(t, cx, z, w, y):
    r = random.Random(rng.random())
    t.box(cx - w / 2, cx + w / 2, y - 0.27, y - 0.05, z - 0.2, z, "Balken", 0.012, ton(WAAG))
    for s in (-1, 1):
        t.box(cx + s * w * 0.36 - 0.03, cx + s * w * 0.36 + 0.03, y - 0.22, y + 0.02, z - 0.27, z - 0.19, "Eisen", 0.006)
    rot = r.random()
    for _ in range(int(150 * w)):
        p = Vector((cx + r.uniform(-w / 2, w / 2), y - 0.16 + r.gauss(0, 0.07), z + abs(r.gauss(0, 0.1))))
        if r.random() < 0.4:   # hängende Triebe
            p = Vector((p.x, y - 0.27 - r.uniform(0, 0.07), z - r.uniform(-0.05, 0.3) * r.random()))
        ab._blatt(t, p, Vector((r.gauss(0, 0.6), -0.8, r.uniform(0.1, 1.0))), Vector((r.gauss(0, 1), r.gauss(0, 0.5), 0.3)), r.uniform(0.035, 0.07), "Efeu", r, ab.EFEU, 0.15)
        if r.random() < 0.42:
            q = p + Vector((r.gauss(0, 0.03), -0.03 - r.random() * 0.05, 0.03 + r.random() * 0.05))
            n = Vector((r.gauss(0, 0.5), -1, r.uniform(0.2, 1.0))).normalized()
            a = n.orthogonal().normalized()
            b = n.cross(a)
            s = r.uniform(0.018, 0.034)
            vs = [q + n * -0.008] + [q + (a * math.cos(k * math.pi / 5) + b * math.sin(k * math.pi / 5)) * s * (1.0 if k % 2 else 0.62) for k in range(10)]
            c = (min(max(rot + r.gauss(0, 0.2), 0), 1), r.random(), 1.0)
            t.add([tuple(v) for v in vs], [[0, 1 + k, 1 + (k + 1) % 10] for k in range(10)], "Bluete", c)


def scheibe(t, x0, x1, z0, z1, y):
    dunkel = rng.random() < 0.42
    t.add([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [[0, 1, 2, 3]], "GlasDunkel" if dunkel else "Glas", (rng.random(), rng.random(), rng.random()))


def fensterkreuz(t, cx, z0, w, h, y):
    """Rahmen, Flügel und Sprossen; Scheibe liegt 9 cm hinter der Front."""
    x0, x1, z1 = cx - w / 2, cx + w / 2, z0 + h
    for a, b, c, d in ((x0, x0 + 0.06, z0, z1), (x1 - 0.06, x1, z0, z1), (x0, x1, z0, z0 + 0.07), (x0, x1, z1 - 0.06, z1), (cx - 0.04, cx + 0.04, z0, z1)):
        t.box(a, b, y + 0.03, y + 0.13, c, d, "Rahmen", 0.008, ton())
    for k in (1, 2):
        z = z0 + h * k / 3
        t.box(x0, x1, y + 0.055, y + 0.085, z - 0.014, z + 0.014, "Rahmen", 0.004, ton())
    scheibe(t, x0, x1, z0, z1, y + 0.09)


def laden(t, x, z0, w, h, y, mat, seite):
    """Offener Klappladen aus Brettern, Drehpunkt bei x, liegt leicht schräg an der Wand."""
    m = Teil()
    m.mx = Matrix.Translation((x, y - 0.02, z0)) @ Matrix.Rotation(-seite * math.radians(rng.uniform(4, 16)), 4, "Z") @ Matrix.Scale(seite, 4, (1, 0, 0))
    n = max(3, round(w / 0.13))
    for i in range(n):
        m.box(i * w / n + 0.002, (i + 1) * w / n - 0.002, -0.028, 0, 0.0, h, mat, 0.005, ton())
    for z in (0.12, h - 0.2):
        m.box(0.02, w - 0.02, -0.05, -0.024, z, z + 0.08, mat, 0.006, ton(WAAG))
        m.box(-0.03, w * 0.6, -0.058, -0.048, z + 0.025, z + 0.055, "Eisen", 0.002)
    r, cz = min(w, 0.4) * 0.16, h * 0.55   # ausgesägtes Herz, hier als dunkle Einlage
    herz = [(w / 2 + r * 1.05 * math.sin(a) ** 3, -0.0295, cz + r * (0.81 * math.cos(a) - 0.31 * math.cos(2 * a) - 0.12 * math.cos(3 * a))) for a in [-2 * math.pi * k / 20 for k in range(20)]]
    m.add(herz, [list(range(20))], "Eisen", (0.1, 0.5, 0.5))
    t.join(m)


def fenster(t, cx, z0, w, h, y, laden_mat, kasten):
    fensterkreuz(t, cx, z0, w, h, y)
    t.box(cx - w / 2 - 0.09, cx + w / 2 + 0.09, y - 0.09, y + 0.05, z0 - 0.06, z0, "Balken", 0.012, ton(WAAG))
    lw = w / 2
    if laden_mat:
        for s in (-1, 1):
            laden(t, cx + s * (w / 2 + 0.03), z0, lw, h, y, laden_mat, s)
    if kasten:
        blumenkasten(t, cx, z0 + 0.02, w + 0.1, y - 0.03)


# ---------- Wände ----------

def fachwand(w, h, muster, putz, laden_mat, kasten=False):
    """Ein Fachwerkgeschoss, Front bei y=0, unten bei z=0."""
    t = Teil()
    n = len(muster)
    f = w / n
    unten, oben = 0.2, h - 0.2
    balken(t, -w / 2, w / 2, 0, unten, -0.03, 0.23)
    balken(t, -w / 2, w / 2, oben, h, -0.02, 0.22)
    for i in range(n + 1):
        b = 0.22 if i in (0, n) else 0.15
        x = min(max(-w / 2 + i * f, -w / 2 + b / 2), w / 2 - b / 2)
        balken(t, x - b / 2, x + b / 2, unten, oben)
        for z in (unten + 0.09, oben - 0.09):   # Holznägel
            for dx in (-0.03, 0.03):
                q = Vector((x + dx * (1 if z < h / 2 else -1), 0, z + dx * 0.8))
                _stab(t, q + Vector((0, 0.02, 0)), q + Vector((rng.uniform(-0.004, 0.004), -0.026, 0)), 0.013, "Balken")
    for i, m in enumerate(muster):
        x0 = -w / 2 + i * f + (0.22 if i == 0 else 0.075)
        x1 = -w / 2 + (i + 1) * f - (0.22 if i == n - 1 else 0.075)
        cx = (x0 + x1) / 2
        if m == "F":
            zb, zs = unten + 0.78, min(unten + 2.02, oben - 0.16)
            balken(t, x0, x1, zb - 0.13, zb)
            balken(t, x0, x1, zs, zs + 0.12)
            gefach(t, x0, x1, unten, zb - 0.13, putz)
            gefach(t, x0, x1, zs + 0.12, oben, putz)
            if i % 2:
                strebe(t, (x0, unten), (x1, zb - 0.13), 0.1, 0.012)
                strebe(t, (x0, zb - 0.13), (x1, unten), 0.1, 0.018)
            else:
                strebe(t, (x0, zb - 0.13), (cx, unten), 0.1, 0.012, bauch=-0.05)
                strebe(t, (cx, unten), (x1, zb - 0.13), 0.1, 0.012, bauch=-0.05)
            fw = min(x1 - x0, 0.98)
            for a, b in ((x0, cx - fw / 2), (cx + fw / 2, x1)):
                if b - a > 0.04:
                    gefach(t, a, b, zb, zs, putz)
            fenster(t, cx, zb, fw, zs - zb, 0.0, laden_mat, kasten)
        elif m == "T":
            gefach(t, x0, x1, 2.2, oben, putz)
            balken(t, x0, x1, 2.06, 2.2)
            tuer(t, cx, 0.02, x1 - x0, 2.06, 0.05)
        else:
            gefach(t, x0, x1, unten, oben, putz)
            mitte = (unten + oben) / 2
            if m == "X":
                strebe(t, (x0, unten), (x1, oben), 0.14, 0.012)
                strebe(t, (x0, oben), (x1, unten), 0.14, 0.02)
            elif m in "/\\":
                a, b = ((x1, unten), (x0, oben)) if m == "/" else ((x0, unten), (x1, oben))
                strebe(t, a, b, 0.16, 0.01, bauch=0.09 if m == "/" else -0.09)
                balken(t, x0, x1, mitte - 0.06, mitte + 0.06, 0.02)
            elif m == "R":
                for a, b in (((x0, mitte), (cx, oben)), ((cx, oben), (x1, mitte)), ((x1, mitte), (cx, unten)), ((cx, unten), (x0, mitte))):
                    strebe(t, a, b, 0.12, 0.012)
                balken(t, x0, x1, mitte - 0.055, mitte + 0.055, 0.022)
            else:
                balken(t, x0, x1, mitte - 0.06, mitte + 0.06, 0.01)
    return t


def tuer(t, cx, z0, w, h, y, rund=False):
    """Brettertür mit Bändern und Ring. rund: Bretter folgen dem Rundbogen."""
    n = 6
    for i in range(n):
        x0, x1 = cx - w / 2 + i * w / n, cx - w / 2 + (i + 1) * w / n
        hh = h
        if rund:
            m = max(abs(x0 - cx), abs(x1 - cx)) - 0.02
            hh = h - w / 2 + math.sqrt(max((w / 2) ** 2 - min(m, w / 2) ** 2, 0)) + 0.12
        t.box(x0 + 0.004, x1 - 0.004, y + rng.uniform(0, 0.008), y + 0.07, z0, z0 + hh, "Holz", 0.012, ton())
    for z in (0.35, 1.45):
        t.box(cx - w / 2 + 0.02, cx + w * 0.34, y - 0.018, y + 0.004, z0 + z, z0 + z + 0.07, "Eisen", 0.006)
    ring = [(cx + w * 0.34 + 0.06 * math.cos(a), z0 + 1.02 + 0.06 * math.sin(a)) for a in [2 * math.pi * k / 14 for k in range(14)]]
    t.sweep(ring, [(-0.01, y), (-0.01, y - 0.03), (0.01, y - 0.03), (0.01, y)], "Eisen", closed=True)


def stein(t, x0, x1, z0, z1, rund=0.35, mat="Mauer", vor=0.0, rau=0.012, tief=0.24):
    """Ein einzelner behauener Stein: Umriss mit ungleichen Ecken, gewölbte, gebrochene Vorderseite (-Y)."""
    cx, cz, hx, hz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    s0, n = rng.uniform(0, 999), 20
    ex = 2.0 + 5.0 * (1 - rund)   # Superellipse: 2 = Kiesel, 7 = fast eckig
    ecke = [rng.uniform(0.86, 1.0) for _ in range(4)]
    kipp, neig = rng.gauss(0, 0.02), rng.gauss(0, 0.02)
    bauch = min(hx, hz) * (0.22 + 0.4 * rund)
    umriss = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        c, s = math.cos(a), math.sin(a)
        q = 1 / (abs(c) ** ex + abs(s) ** ex) ** (1 / ex)
        f = ecke[int(a / (math.pi / 2)) % 4]
        q *= 1 + (f - 1) * abs(math.sin(2 * a)) + 0.05 * noise.noise(Vector((c * 1.6, s * 1.6, s0)))
        umriss.append((c * q, s * q))
    vs = []
    for ring, y in ((1.0, tief), (1.0, bauch * 0.75), (0.93, bauch * 0.3), (0.72, bauch * 0.08), (0.38, 0.0)):
        for u, v in umriss:
            x, z = cx + hx * u * ring, cz + hz * v * ring
            d = 0.0 if y == tief else rau * (noise.noise(Vector((x * 7, z * 7, s0))) + 0.5 * noise.noise(Vector((x * 19, z * 19, s0)))) * (1.6 - ring)
            vs.append((x, vor + y - d + kipp * u + neig * v, z))
    vs.append((cx, vor - rau * noise.noise(Vector((cx * 7, cz * 7, s0))), cz))
    fs = [[a * n + k, a * n + (k + 1) % n, (a + 1) * n + (k + 1) % n, (a + 1) * n + k] for a in range(4) for k in range(n)] + [[4 * n + k, 4 * n + (k + 1) % n, 5 * n] for k in range(n)]
    fs = orient(vs, fs, Vector((cx, vor + tief * 0.6, cz)))
    c = stein_farbe(1.0)
    n0 = len(t.f)
    t.add(vs, fs, mat, c, True)
    dunkel = (max(c[0] - 0.35, 0), c[1], c[2])   # Fugenrand dunkler, Kuppe heller
    hell = (min(c[0] + 0.12, 1), c[1], c[2])
    t.c[n0:] = [tuple(dunkel if e < 2 * n else hell if e >= 4 * n else c for e in f) for f in fs]


def luecken(z0, z1, loecher):
    """Freie Stücke [(x0, x1)] einer Lage zwischen den Öffnungen."""
    sp = []
    for form in loecher:
        q = [form((z0 * (4 - k) + z1 * k) / 4) for k in range(5)]
        q = [e for e in q if e]
        if q:
            sp.append((min(e[0] for e in q), max(e[1] for e in q)))
    return sorted(sp)


def bruchstein(w, h, loecher=()):
    """Mauer Stein für Stein, um die Öffnungen herum gelegt. MAUER: bruch (Feldsteine), fluss (runde Kiesel), quader (große Blöcke), ziegel (Backstein mit Feldsteinen)."""
    t = Teil()
    lage = {"bruch": (0.17, 0.33), "fluss": (0.13, 0.24), "quader": (0.27, 0.42), "ziegel": (0.074, 0.074)}[MAUER]
    s0, z, reihe = rng.uniform(0, 99), 0.0, 0
    while z < h - 0.02:
        hh = rng.uniform(*lage)
        if h - z - hh < lage[0] * 0.8:
            hh = h - z
        grenzen, x = [], -w / 2
        for a, b in luecken(z, z + hh, loecher):
            grenzen.append((x, min(max(a, -w / 2), w / 2)))
            x = max(x, b)
        grenzen.append((x, w / 2))
        for a, b in grenzen:
            if b - a < 0.03:
                continue
            t.add([(a, 0.075, z), (b, 0.075, z), (b, 0.075, z + hh), (a, 0.075, z + hh)], [[0, 1, 2, 3]], "Mauerfuge", (0.5, 0.4, 0.5))
            x, erster = a, True
            while x < b - 0.01:
                if MAUER == "ziegel":
                    l = 0.12 if erster and reihe % 2 else 0.24
                else:
                    l = hh * rng.uniform(*{"bruch": (0.9, 2.3), "fluss": (0.9, 1.7), "quader": (1.1, 2.4)}[MAUER])
                erster = False
                if b - x - l < min(0.13, lage[0]):
                    l = b - x
                g = rng.uniform(0.004, 0.011)
                vor = rng.gauss(0, 0.014)
                if MAUER == "ziegel":
                    if noise.noise(Vector((x * 0.8, z * 0.8, s0))) > -0.32:
                        t.box(x + 0.005, x + l - 0.005, rng.gauss(0.012, 0.008), 0.24, z + 0.005, z + hh - 0.005, "Ziegel", 0.011, stein_farbe(1.0), jitter=0.004)
                    elif reihe % 2 == 0 or l > 0.2:
                        stein(t, x + 0.004, x + l - 0.004, z + 0.003, z + hh - 0.003, 0.5, "Mauer", vor)
                elif MAUER == "bruch" and hh > 0.25 and l < 0.55 and rng.random() < 0.45:   # zwei flache statt eines hohen
                    m = z + hh * rng.uniform(0.38, 0.62)
                    stein(t, x + g, x + l - g, z + g, m - g / 2, 0.3, "Mauer", vor)
                    stein(t, x + g, x + l - g, m + g / 2, z + hh - g, 0.3, "Mauer", vor + 0.012)
                else:
                    if rng.random() < 0.06:   # einzelner Stein steht weit vor
                        vor -= 0.035
                    stein(t, x + g, x + l - g, z + g, z + hh - g, {"bruch": 0.3, "fluss": 0.72, "quader": 0.14}[MAUER], "Flussstein" if MAUER == "fluss" else "Mauer", vor, 0.02 if MAUER != "fluss" else 0.009)
                    if rng.random() < (0.35 if MAUER != "fluss" else 0.95) and x + l < b - 0.05 and hh < h - z:   # kleiner Zwickelstein in der Fuge
                        q = rng.uniform(0.022, 0.04)
                        stein(t, x + l - q, x + l + q, z + hh - q * 1.2, z + hh + q * 0.8, 0.9, "Flussstein", 0.022, 0.004, 0.09)
                x += l
        z += hh
        reihe += 1
    return t


def pruefe_oeffnungen(wand, w, muster):
    """Der Boolean lässt manchmal Steine stehen: dann lieber laut abbrechen als eine zugemauerte Tür liefern."""
    f = w / len(muster)
    for i, m in enumerate(muster):
        if m in "TSBV":
            cx, b = -w / 2 + f * (i + 0.5), 0.35
            for g in wand.f:
                P = [wand.v[k] for k in g]
                if all(abs(p[0] - cx) < b and 0.85 < p[2] < 1.7 for p in P):
                    raise RuntimeError("Öffnung %d (%s) ist nicht frei" % (i, m))


def laeden():
    """Erst beim Bauen laden: kesselbrunn_laeden.py braucht selbst die Helfer von hier."""
    import kesselbrunn_laeden
    return kesselbrunn_laeden


def rundloch(cx, b, z0, kampf):
    """Bogenöffnung als Funktion Höhe -> (links, rechts) oder None."""
    def f(z):
        if z < z0 or z > kampf + b / 2:
            return None
        q = b / 2 if z <= kampf else math.sqrt(max((b / 2) ** 2 - (z - kampf) ** 2, 0))
        return cx - q, cx + q
    return f


def rechteck(cx, b, z0, z1):
    return lambda z: (cx - b / 2, cx + b / 2) if z0 <= z <= z1 else None


def steinwand(w, h, muster, laden_mat, ecken=True, markise=None):
    """Erdgeschoss aus Bruchstein mit Türen, Schaufenstern und Fenstern, Front bei y=0."""
    t, cuts, loecher = Teil(), [], []
    n = len(muster)
    f = w / n
    for i, m in enumerate(muster):
        cx = -w / 2 + f * (i + 0.5)
        if m == "T":
            b = min(1.25, f - 0.7)
            p = bogen(b, 1.75, 0.5, 9, 0.0, cx)
            loecher.append(rundloch(cx, b, -1, 1.75))
            cuts.append(prisma(p, -0.6, 0.5))
            t.sweep(p, profil(0.24, 0.1), "Zier", stones=3)
            tuer(t, cx, 0.02, b + 0.02, 1.75 + b / 2, 0.14, True)
        elif m == "S":
            b = min(2.1, f - 0.75)
            top = 1.45 + b / 2
            p = bogen(b, 1.45, 0.5, 11, 0.75, cx)
            loecher.append(rundloch(cx, b, 0.75, 1.45))
            cuts.append(prisma(p, -0.6, 0.5))
            t.sweep(p, profil(0.24, 0.1), "Zier", stones=3)
            t.add([(x, 0.22, z) for x, z in p], [list(range(len(p)))[::-1]], "Glas", (rng.random(), rng.random(), rng.random()))
            for k in range(1, 4):
                x = cx - b / 2 + b * k / 4
                t.box(x - 0.022, x + 0.022, 0.15, 0.21, 0.75, 1.45 + math.sqrt((b / 2) ** 2 - (x - cx) ** 2), "Rahmen", 0.006, ton())
            for z in (1.12, 1.45, 1.85):
                a = b / 2 if z <= 1.45 else math.sqrt(max((b / 2) ** 2 - (z - 1.45) ** 2, 0))
                if z < top - 0.1:
                    t.box(cx - a, cx + a, 0.155, 0.205, z - 0.02, z + 0.02, "Rahmen", 0.006, ton(WAAG))
            t.box(cx - b / 2 - 0.2, cx + b / 2 + 0.2, -0.34, 0.12, 0.66, 0.75, "Balken", 0.02, ton(WAAG))   # Auslage
            for s in (-1, 1):
                strebe(t, (cx + s * b * 0.4 - 0.001, 0.3), (cx + s * b * 0.4 + 0.001, 0.66), 0.09, -0.24, 0.24)
        elif m == "F":
            fw, fh = 0.86, 1.05
            loecher.append(rechteck(cx, fw, 1.0, 1.0 + fh))
            p = [(cx - fw / 2, 1.0), (cx + fw / 2, 1.0), (cx + fw / 2, 1.0 + fh), (cx - fw / 2, 1.0 + fh)]
            cuts.append(prisma(p, -0.6, 0.5))
            t.box(cx - fw / 2 - 0.22, cx + fw / 2 + 0.22, -0.05, 0.25, 1.0 + fh, 1.0 + fh + 0.24, "Zier", 0.03)
            t.box(cx - fw / 2 - 0.18, cx + fw / 2 + 0.18, -0.09, 0.25, 0.87, 1.0, "Zier", 0.03)
            fensterkreuz(t, cx, 1.0, fw, fh, 0.07)
            for s in (-1, 1):
                laden(t, cx + s * (fw / 2 + 0.03), 1.0, fw / 2, fh, -0.02, laden_mat, s)
        elif m == "V":   # Schaufenster-Erker
            cuts.append(prisma([(cx - 0.95, 0.6), (cx + 0.95, 0.6), (cx + 0.95, 2.36), (cx - 0.95, 2.36)], -0.6, 0.5))
            loecher.append(rechteck(cx, 1.9, 0.6, 2.36))
            laeden().schaufenster(t, cx, laden_mat, markise)
        elif m == "B":   # Laubenbogen, offen
            b = f - 1.0
            p = bogen(b, 1.7, 0.5, 14, 0.0, cx)
            loecher.append(rundloch(cx, b, -1, 1.7))
            cuts.append(prisma(p, -0.6, 1.0))
            t.sweep(p, profil(0.3, 0.12), "Zier", stones=2)
            t.sweep(p, [(0.02, 0.62), (-0.02, 0.6), (-0.02, 0.1), (0.02, 0.08)], "Zier", stones=2)
    wand = bruchstein(w, h, loecher)
    pruefe_oeffnungen(wand, w, muster)
    t.join(wand)
    x, tueren = -w / 2 - 0.09, luecken(0.02, 0.28, loecher)
    for a, b in tueren + [(w / 2 + 0.09, None)]:   # Sockel aus großen Steinen
        n = max(1, round((a - x) / 0.62))
        for i in range(n if a - x > 0.05 else 0):
            stein(t, x + (a - x) * i / n + 0.006, x + (a - x) * (i + 1) / n - 0.006, -0.2, rng.uniform(0.27, 0.34), 0.2, "Mauer", -0.09, 0.022, 0.3)
        x = b
    if "B" in muster:   # Rückseite der Laube
        k = ab.kern(-w / 2 + 0.02, w / 2 - 0.02, 0, h, 0.09, 0.6)
        for c in cuts:   # einzeln schneiden, sonst verschluckt sich der Boolean
            k = k.cut(c)
        pruefe_oeffnungen(k, w, muster)
        t.join(k)
    z, k = 0.0, 0   # Ecksteine: abwechselnd lang und kurz
    while ecken and z < h - 0.05:
        hh = min(0.36, h - z)
        for s in (-1, 1):
            l = 0.52 if (k + (s > 0)) % 2 else 0.3
            a, b = sorted((s * (w / 2 + 0.035), s * (w / 2 - l)))
            stein(t, a, b, z + 0.005, z + hh - 0.005, 0.1, "Zier", -0.04, 0.014, 0.26)
        z += hh
        k += 1
    return t


def giebel(w, neigung, putz, laden_mat, kasten):
    """Giebeldreieck mit Fachwerk, Front bei y=0, Fuß bei z=0."""
    t = Teil()
    k = math.tan(math.radians(neigung))
    H = w / 2 * k + 0.1
    kante = lambda x: H - abs(x) * k
    st = 0.3
    n = int(w / st)
    vs = []
    for i in range(n + 1):   # Putzfläche in Streifen, leicht uneben
        x = -w / 2 + w * i / n
        for j in range(9):
            z = max(kante(x) - 0.03, 0.0) * j / 8
            vs.append((x, 0.045 - 0.012 * noise.noise(Vector((x * 1.7, z * 1.7, w))), z))
    t.add(vs, [[i * 9 + j, (i + 1) * 9 + j, (i + 1) * 9 + j + 1, i * 9 + j + 1] for i in range(n) for j in range(8)], putz, (0.5, rng.random(), rng.random()), True)
    balken(t, -w / 2 - 0.02, w / 2 + 0.02, 0, 0.2, -0.04, 0.2)
    for s in (-1, 1):
        strebe(t, (s * w / 2, 0.12), (0, H - 0.02), 0.24, -0.02, 0.2)
    ebenen = [z for z in (2.25, 4.3, 6.1) if z < H - 0.9]
    for z in ebenen:
        b = (H - z) / k
        balken(t, -b + 0.05, b - 0.05, z - 0.09, z + 0.09, -0.01)
    z0 = 0.2
    for e, z1 in enumerate(ebenen + [H - 0.25]):
        b1 = (H - z1) / k
        f = 1.15
        m = int((b1 if e < len(ebenen) else 0) / f)
        for i in range(-m, m + 1):
            if i == 0:
                continue
            x = i * f - math.copysign(f * 0.5, i)
            balken(t, x - 0.07, x + 0.07, z0, z1 - 0.05, 0.0, 0.12)
        if e < len(ebenen):   # Fenster in der Mitte, Streben daneben
            fh = min(1.15, z1 - z0 - 0.75)
            zf = z0 + 0.6
            if fh > 0.5:
                fenster(t, 0, zf, 0.92 if e == 0 else 0.7, fh, -0.16, laden_mat, kasten and e == 0)
                balken(t, -0.56, 0.56, zf - 0.17, zf - 0.05, 0.0, 0.1)
                balken(t, -0.56, 0.56, zf + fh, zf + fh + 0.12, 0.0, 0.1)
                t.box(-0.5 if e == 0 else -0.4, 0.5 if e == 0 else 0.4, -0.055, 0.03, zf - 0.03, zf + fh + 0.03, "Balken", 0.01, ton())
            b0 = (H - z0) / k
            for s in (-1, 1):
                if m >= 1:
                    strebe(t, (s * 0.64, z0), (s * (m * f - f * 0.5 - 0.07 + f * 0), z1 - 0.1), 0.13, 0.012, 0.1, bauch=0.06 * s) if m > 1 else None
                strebe(t, (s * (b0 - 0.9), z0), (s * max(b1 - 0.55, 0.7), z1 - 0.1), 0.13, 0.016, 0.1)
        z0 = z1 + 0.09
    balken(t, -0.07, 0.07, z0 - 0.09, H - 0.2, 0.0, 0.12)
    return t


# ---------- Dach ----------

def dachflaeche(t, x0, x1, y0, z0, y1, z1, mat="Dach"):
    """Einzelne Schindeln von der Traufe (y0, z0) zum First. ZIEGELFORM: schiefer (eckig, angeschlagen), biber (rund), spitz, schuppe (sechseckig)."""
    d = Vector((0, y1 - y0, z1 - z0))
    L = d.length
    d.normalize()
    nrm = Vector((0, -d.z, d.y))
    if nrm.z < 0:
        nrm = -nrm
    reihen, n = max(1, int(L / 0.2)), max(1, round((x1 - x0) / 0.24))
    b = (x1 - x0) / n
    rand = {"schiefer": [(0, 0.0), (0.5, 0.0), (1, 0.0)], "biber": [(0, 0.09), (0.12, 0.04), (0.3, 0.01), (0.5, 0.0), (0.7, 0.01), (0.88, 0.04), (1, 0.09)],
            "spitz": [(0, 0.1), (0.5, 0.0), (1, 0.1)], "schuppe": [(0, 0.075), (0.28, 0.0), (0.72, 0.0), (1, 0.075)]}[ZIEGELFORM]
    for r in range(reihen):
        moos = rng.random() < 0.1
        for i in range(n + r % 2):
            a = x0 + b * (i - 0.5 * (r % 2)) + 0.004
            e = a + b - 0.008
            halb = r % 2 and i in (0, n)   # am Ortgang nur eine halbe Schindel
            a, e = max(a, x0), min(e, x1)
            if rng.random() < 0.004:   # eine fehlt
                continue
            fuss = Vector((0, y0, z0)) + d * (L * r / reihen + rng.uniform(-0.012, 0.012))
            hub, schraeg = 0.032 + rng.uniform(0, 0.016), rng.gauss(0, 0.012)
            P = []
            for u, v in ([(0, 0.0), (1, 0.0)] if halb else rand):
                if ZIEGELFORM == "schiefer":
                    v = rng.uniform(0, 0.03)
                P.append((a + (e - a) * u, v + schraeg * (u - 0.5)))
            m = len(P)
            vs = [Vector((x, 0, 0)) + fuss + d * v + nrm * hub for x, v in P] + [Vector((x, 0, 0)) + fuss + d * 0.31 + nrm * 0.004 for x, v in P] + [Vector((x, 0, 0)) + fuss + d * v + nrm * (hub - 0.02) for x, v in P]
            fs = [[k, k + 1, m + k + 1, m + k] for k in range(m - 1)] + [[2 * m + k, 2 * m + k + 1, k + 1, k] for k in range(m - 1)] + [[0, m, 2 * m], [m - 1, 3 * m - 1, 2 * m - 1]]
            fs = orient(vs, fs, sum(vs, Vector()) / len(vs) - nrm * 0.3)
            c = stein_farbe(1.3)
            t.add([tuple(v) for v in vs], fs, mat, (c[0] * (0.7 if moos else 1), c[1], c[2]))


def dach(L, S, neigung, gauben, putz, laden_mat, beide=True):
    """Steildach mit Aufschiebling, First entlang X. L = Länge, S = Hausbreite unter dem Dach, Wandkrone bei z=0."""
    t = Teil()
    k = math.tan(math.radians(neigung))
    H = S / 2 * k + 0.1
    ort = 0.38
    for a in (0, 1):
        h = Teil()
        A, B, C = (-S / 2 - 0.62, -0.3), (-S / 2 + 0.75, 0.1 + 0.75 * k), (0.0, H)
        x0, x1 = -L / 2 - ort, L / 2 + ort
        dachflaeche(h, x0, x1, B[0], B[1] + 0.05, C[0], C[1] + 0.05)
        dachflaeche(h, x0, x1, A[0], A[1] + 0.05, B[0] + 0.1, B[1] + 0.05 + 0.1 * k)
        for P, Q in ((A, B), (B, C)):
            schalung(h, [(x0 + 0.02, P[0], P[1] + 0.03), (x1 - 0.02, P[0], P[1] + 0.03), (x1 - 0.02, Q[0], Q[1] + 0.03), (x0 + 0.02, Q[0], Q[1] + 0.03)], 0.06)
        n = round(L / 0.75)
        for i in range(n + 1):   # Sparrenköpfe unter der Traufe
            x = -L / 2 + 0.08 + (L - 0.16) * i / n
            m = Teil()
            m.mx = Matrix.Translation((x, A[0] + 0.04, A[1] - 0.05)) @ Matrix.Rotation(math.atan2(B[1] - A[1], B[0] - A[0]), 4, "X")
            m.box(-0.055, 0.055, 0, 0.95, -0.13, 0.0, "Balken", 0.012, ton(WAAG))
            h.join(m)
        for x in (x0, x1):   # Ortgangbretter
            for P, Q in ((A, B), (B, C)):
                g = Teil()
                strebe(g, (P[0], P[1] - 0.04), (Q[0], Q[1] - 0.04), 0.2, -0.03, 0.06)
                h.join(verschoben(gedreht(g, math.pi / 2), x, 0))
        for i, x in enumerate(gauben if a == 0 or beide else []):
            gaube(h, x if a == 0 else -x, S, k, putz, laden_mat)
        t.join(gedreht(h, a * math.pi))
    x = -L / 2 - ort
    while x < L / 2 + ort - 0.05:   # Firststeine
        l = min(0.36, L / 2 + ort - x)
        dz = rng.uniform(-0.008, 0.008)
        prof = [(-0.17, H - 0.12), (-0.1, H + 0.07), (0.0, H + 0.14), (0.1, H + 0.07), (0.17, H - 0.12)]
        vs = [(x + 0.004, p, z + dz) for p, z in prof] + [(x + l + 0.03, p * 0.94, z + dz - 0.012) for p, z in prof]
        fs = [[j, j + 1, 6 + j, 5 + j] for j in range(4)] + [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]
        t.add(vs, orient(vs, fs, Vector((x + l / 2, 0, H - 0.1))), "Dach", stein_farbe())
        x += l
    return t, H


def gaube(t, x, S, k, putz, laden_mat):
    """Kleine Giebelgaube auf der Dachseite -Y."""
    y0 = -S / 2 + 1.15
    z0 = 0.1 + 1.15 * k + 0.02
    w, h = 1.5, 1.45
    f = fachwand(w, h, "F", putz, None)
    f.v = [(a, b, c) for a, b, c in f.v]
    t.join(verschoben(f, x, y0, z0 - 0.25))
    tief = (h - 0.25) / k + 0.5
    for s in (-1, 1):
        t.box(x + s * (w / 2 - 0.05) - 0.05, x + s * (w / 2 - 0.05) + 0.05, y0 + 0.03, y0 + tief, z0 - 0.3, z0 + h - 0.27, putz, 0.01, (0.5, 0.5, 0.5))
    t.box(x - w / 2 + 0.1, x + w / 2 - 0.1, y0 + 0.2, y0 + tief, z0 - 0.3, z0 + h - 0.3, "Moertel", 0.01, (0.3, 0.4, 0.5))
    gk = math.tan(math.radians(46))
    gh = (w / 2) * gk
    zt = z0 + h - 0.25
    vs = [(x - w / 2, y0 + 0.04, zt - 0.02), (x + w / 2, y0 + 0.04, zt - 0.02), (x, y0 + 0.04, zt + gh)]
    t.add(vs, [[0, 1, 2]], putz, (0.5, 0.5, 0.5))
    for s in (-1, 1):
        strebe(t, (x + s * (w / 2 + 0.1), zt - 0.06), (x, zt + gh + 0.04), 0.13, y0 - 0.2, 0.24)
    strebe(t, (x - 0.001, zt), (x + 0.001, zt + gh), 0.12, y0 + 0.0, 0.1)
    L = (gh + h - 0.25) / k + 0.55
    g = Teil()   # Dächlein: First entlang Y, Seiten einzeln gedreht
    for a in (0, 1):
        d = Teil()
        dachflaeche(d, -L / 2, L / 2, -w / 2 - 0.22, -0.22 * gk + 0.03, 0, gh + 0.03)
        brett(d, [(-L / 2, -w / 2 - 0.2, -0.2 * gk), (L / 2, -w / 2 - 0.2, -0.2 * gk), (L / 2, 0, gh), (-L / 2, 0, gh)], 0.05)
        g.join(gedreht(d, a * math.pi))
    g.box(-L / 2, L / 2, -0.09, 0.09, gh - 0.02, gh + 0.1, "Dach", 0.04)
    t.join(verschoben(gedreht(g, math.pi / 2), x, y0 - 0.22 + L / 2, zt))


def kamin(t, x, y, z0, z1):
    z, r = z0, 0
    a, b = 0.42, 0.34
    while z < z1:
        n = 3
        for s in (-1, 1):
            for i in range(n):
                o = 0.12 if r % 2 else 0.0
                x0 = -a + 2 * a * i / n + (o if i else 0)
                x1 = -a + 2 * a * (i + 1) / n + (o if i < n - 1 else 0)
                t.box(x + x0 + 0.004, x + x1 - 0.004, y + min(s * b, s * (b - 0.15)), y + max(s * b, s * (b - 0.15)), z + 0.004, z + 0.086, "Ziegel", 0.007, jitter=0.003)
            t.box(x + min(s * a, s * (a - 0.15)), x + max(s * a, s * (a - 0.15)), y - b + 0.155, y + b - 0.155, z + 0.004, z + 0.086, "Ziegel", 0.007, jitter=0.003)
        z += 0.09
        r += 1
    t.box(x - a + 0.03, x + a - 0.03, y - b + 0.03, y + b - 0.03, z0, z1 - 0.12, "Moertel", 0.004, (0.1, 0.4, 0.5))
    t.box(x - a - 0.07, x + a + 0.07, y - b - 0.07, y + b + 0.07, z1, z1 + 0.08, "Zier", 0.02)
    for s in (-1, 1):
        t.lathe([(0.13, z1 + 0.08), (0.12, z1 + 0.3), (0.145, z1 + 0.32), (0.145, z1 + 0.37), (0.09, z1 + 0.37), (0.09, z1 + 0.2)], x + s * 0.19, y, 12, "Ziegel", cap=False)


# ---------- Haus ----------

def haus(typ):
    global MAUER, ZIEGELFORM, ZIERFARBE
    s = CFG["haustypen"][typ]
    MAUER, ZIEGELFORM, ZIERFARBE = s.get("mauer", "bruch"), s.get("schindel", "schiefer"), s["laden"]
    saat(s["seed"])
    W, D = s["w"], s["d"]
    t = Teil()
    z = 0.0
    vor = 0.0
    laube = s.get("laube", 0)
    for i, (art, muster, h) in enumerate(s["stock"]):
        if i:
            vor += kp.UEBERSTAND
        w, d = W + 2 * vor, D + 2 * vor
        for a in range(4):
            br, ti = (w, d) if a % 2 == 0 else (d, w)
            if art == "stein":
                m = muster if a == 0 else (".F." if a == 2 else "F..F" if a == 1 else ".F.F")
                seite = steinwand(br, h, m, s["laden"], markise=s.get("markise") if a == 0 else None)
            else:
                n = max(4, round(br / 1.3))
                m = muster if a == 0 else "/" + "".join("FWF"[j % 3] if n > 5 else "FX"[j % 2] for j in range(n - 2)) + "\\"
                seite = fachwand(br, h, m, s["putz"], s["laden"] if a == 0 else None, s.get("kasten", False) and a == 0 and i == 1)
            if i:   # Balkenköpfe und Knaggen tragen den Vorsprung
                k = round(br / 0.72)
                for j in range(k + 1):
                    x = -br / 2 + 0.1 + (br - 0.2) * j / k
                    seite.box(x - 0.075, x + 0.075, -0.05, 0.4, -0.2, -0.005, "Balken", 0.025, ton(WAAG))
                for j in range(len(muster) + 1 if a == 0 else 3):
                    n = len(muster) if a == 0 else 2
                    x = -br / 2 + 0.12 + (br - 0.24) * j / n
                    p = [(0.02, -0.2), (0.27, -0.2), (0.27, -0.62), (0.2, -0.6), (0.1, -0.4), (0.02, -0.3)]
                    vs = [(x - 0.07, b, c) for b, c in p] + [(x + 0.07, b, c) for b, c in p]
                    q = len(p)
                    fs = [[e, (e + 1) % q, q + (e + 1) % q, q + e] for e in range(q)] + [list(range(q))[::-1], [q + e for e in range(q)]]
                    seite.add(vs, fs, "Balken", ton())
            t.join(gedreht(verschoben(seite, 0, -ti / 2, z), a * math.pi / 2))
        y0 = -d / 2 + (laube or 0.3 if i == 0 else 0.22)
        rand = 0.31 if i == 0 else 0.22
        if i == 0 and art != "stein":
            y0, rand = -d / 2 + 0.22, 0.22
        t.box(-w / 2 + rand, w / 2 - rand, y0, d / 2 - rand, z + 0.01, z + h - 0.01, "Moertel", 0.002, (0.3, 0.4, 0.5))
        if i:
            t.box(-w / 2 + 0.03, w / 2 - 0.03, -d / 2 + 0.03, d / 2 - 0.03, z - 0.03, z + 0.05, "Balken", 0.004, ton(WAAG))
        if i == 0 and laube:   # Rückwand der Laube mit Tür und Fenstern, Balkendecke
            t.join(verschoben(steinwand(w - 0.6, h, "FTF", s["laden"], False), 0, -d / 2 + laube - 0.32))
            for j in range(12):
                x = -w / 2 + 0.6 + (w - 1.2) * j / 11
                t.box(x - 0.09, x + 0.09, -d / 2 + 0.3, -d / 2 + laube, h - 0.28, h - 0.04, "Balken", 0.02, ton(WAAG))
        z += h
    w, d = W + 2 * vor, D + 2 * vor
    quer = s["first"] == "giebel"
    L, S = (d, w) if quer else (w, d)
    o, H = dach(L, S, s["neigung"], s.get("gauben", []), s["putz"], s["laden"])
    for a in (0, 1):
        g = giebel(S, s["neigung"], s["putz"], s["laden"] if quer and a == 1 else None, quer and a == 1 and s.get("kasten", False))
        o.join(gedreht(verschoben(g, 0, -L / 2), math.pi / 2 + a * math.pi))
    # nach der Drehung um 90 Grad zeigt der Giebel mit a = 1 (-X) nach vorn (-Y)
    t.join(verschoben(gedreht(o, math.pi / 2 if quer else 0), 0, 0, z))
    if s.get("dach"):   # farbig gedeckt
        t.m = [ab.MI[s["dach"]] if m == ab.MI["Dach"] else m for m in t.m]
    for x, stock, spitz in s.get("tuerme", []):   # Erkertürmchen an der Front
        zt = sum(g[2] for g in s["stock"][:stock])
        laeden().tuermchen(t, x, -D / 2 - 0.25 * stock, zt + 0.05, sum(g[2] for g in s["stock"][stock:]) + 0.3, 0.95, spitz, s["putz"], s["laden"], s.get("dach", "Kupfer"))
    kx, ky = s["kamin"]
    kamin(t, kx, ky, z + 0.3, PLAN.kamin_hoehe(typ) - 0.37)
    if s.get("reiter"):
        reiter(t, 0, -d / 2 + 3.2, z + H)
    amp = 0.035   # nichts ist ganz gerade: das ganze Haus leicht verziehen
    n = s["seed"] * 1.7
    t.v = [(x + amp * min(q / 3, 1.6) * noise.noise(Vector((x * 0.21, y * 0.21, q * 0.16 + n))),
            y + amp * min(q / 3, 1.6) * noise.noise(Vector((x * 0.21 + 40, y * 0.21, q * 0.16 + n))),
            q + amp * min(q / 3, 1.8) * noise.noise(Vector((x * 0.3, y * 0.3 + 80, n)))) for x, y, q in t.v]
    t.v = [PLAN.schief(s, *p) for p in t.v]
    return verschoben(t, 0, D / 2)


def reiter(t, x, y, z):
    """Dachreiter mit Glocke und Kupferhelm: das Wahrzeichen des Dorfs."""
    b = 0.85
    t.box(x - b, x + b, y - b, y + b, z - 1.3, z + 0.7, "Balken", 0.02, ton())
    t.box(x - b - 0.12, x + b + 0.12, y - b - 0.12, y + b + 0.12, z + 0.7, z + 0.82, "Kupfer", 0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            t.box(x + sx * 0.7 - 0.09, x + sx * 0.7 + 0.09, y + sy * 0.7 - 0.09, y + sy * 0.7 + 0.09, z + 0.8, z + 2.6, "Balken", 0.015, ton())
    for a in range(4):
        m = Teil()
        for s in (-1, 1):
            strebe(m, (s * 0.62, 1.9), (s * 0.12, 2.5), 0.1, -0.76, 0.1, bauch=0.08 * s)
        m.box(-0.7, 0.7, -0.75, -0.65, 1.15, 1.23, "Balken", 0.01, ton(WAAG))
        t.join(verschoben(gedreht(m, a * math.pi / 2), x, y, z))
    t.box(x - b, x + b, y - b, y + b, z + 2.55, z + 2.72, "Balken", 0.02, ton(WAAG))
    t.lathe([(0.02, z + 2.5), (0.12, z + 2.42), (0.17, z + 2.25), (0.2, z + 1.95), (0.3, z + 1.72), (0.31, z + 1.68), (0.26, z + 1.7)], x, y, 20, "Bronze", cap=False)
    ab.helm(t, x, y, z + 2.7, 3.4, 1.2, 8)


# ---------- Schilder, Laternen ----------

def _rohr(t, pts, r, mat):
    for a, b in zip(pts[:-1], pts[1:]):
        _stab(t, Vector(a), Vector(b), r, mat)


def schild(art):
    """Rundes Holzschild mit goldenem Zeichen, hängt quer zur Wand; Aufhängung im Ursprung (Arm: kesselbrunn_laeden.ausleger)."""
    saat(300 + sum(map(ord, art)))
    t = Teil()
    for y in (-0.21, 0.21):
        _rohr(t, [(0, y, 0), (0, y, -0.2)], 0.007, "Eisen")
    m = Teil()   # Schild in der XZ-Ebene um (0, -0.6), danach quer zur Wand gedreht
    R = 0.36
    kreis = [2 * math.pi * k / 32 for k in range(32)]
    ab._scheibe(m, 0, -0.02, 0, [(R, -0.045), (R, 0.0), (0, 0.0)], 32, "Holz")
    m.sweep([(R * math.cos(a), R * math.sin(a)) for a in kreis], [(-0.03, 0.03), (-0.03, -0.035), (0.02, -0.035), (0.02, 0.03)], "Bronze", closed=True)
    d = lambda pts, r=0.02, mat="DingGold": _rohr(m, [(x, -0.035, z) for x, z in pts], r, mat)
    if art == "ring":
        d([(0.17 * math.cos(a), -0.05 + 0.17 * math.sin(a)) for a in kreis + [0]], 0.03)
        m.lathe([(0.001, 0.08), (0.07, 0.14), (0.05, 0.2), (0.001, 0.24)], 0, -0.03, 6, "Quarz", smooth=False)
    elif art == "schnecke":
        d([(0.024 * a / 1.5 * math.cos(a), 0.024 * a / 1.5 * math.sin(a)) for a in [k * 0.35 for k in range(4, 42)]], 0.026)
    elif art == "kamm":
        d([(-0.22, 0.1), (0.22, 0.1)], 0.035)
        for k in range(9):
            d([(-0.2 + k * 0.05, 0.1), (-0.2 + k * 0.05, -0.15)], 0.012)
    elif art == "schere":
        for s in (-1, 1):
            d([(-0.12 * s, -0.12), (0.1 * s, 0.24)], 0.02)
            d([(-0.15 * s + 0.06 * math.cos(a), -0.18 + 0.06 * math.sin(a)) for a in kreis[::2] + [0]], 0.016)
    elif art == "hobel":
        d([(-0.22, -0.08), (0.22, -0.08)], 0.055)
        d([(0.0, -0.05), (0.09, 0.16)], 0.025, "DingEisen")
        d([(-0.16, -0.04), (-0.19, 0.08), (-0.12, 0.12)], 0.026)
    elif art == "hammer":
        for s in (-1, 1):
            d([(-0.17 * s, -0.2), (0.12 * s, 0.13)], 0.018)
            d([(0.04 * s, 0.2), (0.2 * s, 0.06)], 0.04)
    else:   # ofen: Flamme im Ofenbogen
        d([(x, z) for x, z in bogen(0.38, 0.0, 0.5, 8, -0.2, 0)], 0.022)
        d([(0.0, -0.18), (-0.1, -0.06), (-0.03, 0.03), (-0.02, 0.13), (0.06, 0.02), (0.1, -0.08), (0.0, -0.18)], 0.018, "Lampe")
    r = Teil()
    r.join(m)
    r.join(gedreht(m, math.pi))   # Zeichen auf beiden Seiten
    t.join(verschoben(gedreht(r, math.pi / 2), 0, 0, -0.2 - R))
    return t


def laternenkopf(t, x, y, z):
    m = Teil()
    ab._lampe(m, 0)
    glas = [i for i, k in enumerate(m.m) if k == ab.MI["Glas"]]
    for i in glas:
        m.m[i] = ab.MI["Lampe"]
    t.join(verschoben(m, x, y, z))


def wandlaterne():
    saat(320)
    t = Teil()
    t.box(-0.05, 0.05, -0.02, 0.05, 0.0, 0.5, "Eisen", 0.01)
    _rohr(t, [(0, 0, 0.05), (0, -0.2, 0.2), (0, -0.32, 0.55), (0, -0.42, 0.82), (0, -0.45, 0.8)], 0.014, "Eisen")
    laternenkopf(t, 0, -0.45, 0.0)
    return t


def stufe():
    saat(321)
    t = Teil()
    t.box(-0.95, 0.0 - 0.004, -0.32, 0.38, -0.1, 0.13, "Zier", 0.03, jitter=0.006)
    t.box(0.004, 0.95, -0.32, 0.38, -0.1, 0.13, "Zier", 0.03, jitter=0.006)
    return t


# ---------- Markt ----------

def _kugel(t, p, r, mat, flach=0.9, color=None, segs=10):
    prof = [(max(r * math.sin(a), 0.001), p[2] - r * flach * math.cos(a)) for a in [math.pi * k / 7 for k in range(8)]]
    t.lathe(prof, p[0], p[1], segs, mat, color or ton(), cap=False)


def _laib(t, p, l, r, mat="Brot"):
    m = Teil()
    a = rng.uniform(0, 3.1)
    m.mx = Matrix.Translation(p) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Scale(0.75, 4, (1, 0, 0))
    m.lathe([(max(r * math.sin(math.pi * k / 9) ** 0.6, 0.002), -l / 2 + l * k / 9) for k in range(10)], 0, 0, 10, mat, ton(), cap=False)
    t.join(m)


def stand(art):
    """Marktstand 2,6 x 1,7 m: vier Pfosten, Theke, gestreiftes Tuchdach mit Wellen und Zacken."""
    saat({"obst": 401, "brot": 402, "quarz": 403, "stoff": 404}[art])
    t = Teil()
    farbe = {"obst": "StoffRot", "brot": "StoffGold", "quarz": "StoffBlau", "stoff": "StoffRot"}[art]
    B, T = 1.3, 0.85
    for sx in (-1, 1):
        for y, h in ((-T, 2.25), (T, 2.6)):
            t.box(sx * B - 0.045, sx * B + 0.045, y - 0.045, y + 0.045, 0, h, "Balken", 0.012, ton())
        strebe(t, (sx * B, 1.75), (sx * (B - 0.45), 2.18), 0.06, -T - 0.03, 0.06)
    t.box(-B, B, -T - 0.03, -T + 0.03, 2.16, 2.24, "Balken", 0.01, ton(WAAG))
    t.box(-B, B, T - 0.03, T + 0.03, 2.5, 2.58, "Balken", 0.01, ton(WAAG))
    for i in range(5):   # Theke
        t.box(-B - 0.1, B + 0.1, -T - 0.12 + i * 0.17 + 0.003, -T - 0.12 + (i + 1) * 0.17 - 0.003, 0.86, 0.9, "Balken", 0.006, ton(WAAG))
    for i in range(14):
        x = -B + 2 * B * i / 14
        t.box(x + 0.004, x + 2 * B / 14 - 0.004, -T - 0.05, -T - 0.02, 0.08, 0.86, "Balken", 0.006, ton())
    # Tuch: 12 Streifen, quer gewellt und durchhängend
    st, nq = 12, 10
    yv, yh = -T - 0.45, T + 0.15
    hh = lambda u, v: 2.1 + 0.52 * v - 0.09 * math.sin(math.pi * v) - 0.035 * abs(math.sin(math.pi * u * 2)) + 0.012 * noise.noise(Vector((u * 9, v * 5, 3)))
    for i in range(st):
        vs = []
        for a in range(4):
            u = (i + a / 3) / st
            for j in range(nq + 1):
                v = j / nq
                vs.append((-B - 0.2 + (2 * B + 0.4) * u, yv + (yh - yv) * v, hh(u, v)))
        q = nq + 1
        fs = [[a * q + j, (a + 1) * q + j, (a + 1) * q + j + 1, a * q + j + 1] for a in range(3) for j in range(nq)]
        mat = farbe if i % 2 else "StoffCreme"
        c = (0.5 + rng.uniform(-0.1, 0.1), 0.5, 0.5)
        t.add(vs, fs, mat, c, True)
        n0 = len(vs)
        t.add([(x, y, z - 0.012) for x, y, z in vs], [f[::-1] for f in fs], mat, c, True)
        u0, u1 = i / st, (i + 1) / st   # Zacken vorn
        x0, x1 = -B - 0.2 + (2 * B + 0.4) * u0, -B - 0.2 + (2 * B + 0.4) * u1
        rund = [(x0 + (x1 - x0) * k / 6, -0.1 - 0.12 * math.sin(math.pi * k / 6)) for k in range(7)]
        vs = [(x0, yv, hh(u0, 0)), (x1, yv, hh(u1, 0))] + [(x, yv - 0.02, hh(u0, 0) + z) for x, z in rund[::-1]]
        f = list(range(len(vs)))
        t.add(vs, [f[::-1]], mat, c)
        t.add([(x, y + 0.008, z) for x, y, z in vs], [f], mat, c)
    if art == "obst":
        for k, (mat, r) in enumerate((("Apfel", 0.042), ("Kohl", 0.1), ("Kuerbis", 0.13), ("Apfel", 0.045))):
            x0 = -B + 0.02 + k * 0.65
            korb(t, x0, -T - 0.05, 0.9, 0.6, 0.62)
            for _ in range(int(0.2 / (r * r) * 1.0) if r < 0.06 else (9 if r < 0.12 else 4)):
                _kugel(t, (rng.uniform(x0 + 0.05 + r, x0 + 0.55 - r), rng.uniform(-T + r, -T + 0.52 - r), 0.93 + r + rng.random() * 0.09), r * rng.uniform(0.88, 1.08), mat, 0.86)
        for _ in range(6):
            r = rng.uniform(0.15, 0.22)
            _kugel(t, (rng.uniform(-1.1, 1.1), -T - 0.42 + rng.uniform(-0.08, 0.08), r * 0.72), r, "Kuerbis", 0.74, segs=16)
    elif art == "brot":
        for i in range(30):
            _laib(t, (rng.uniform(-1.2, 1.2), rng.uniform(-T, -T + 0.55), 0.96 + 0.05 * (i % 3)), rng.uniform(0.24, 0.42), rng.uniform(0.055, 0.08))
        for i in range(18):   # Zimtschnecken auf dem Blech
            x, y = -0.35 + (i % 6) * 0.14, -T - 0.02 + (i // 6) * 0.14
            for k in range(3):
                t.lathe([(0.06 - k * 0.018, 1.03 + k * 0.012), (0.062 - k * 0.018, 1.055 + k * 0.012), (0.05 - k * 0.018, 1.066 + k * 0.012)], x, y, 12, "Brot", ton())
        t.box(-0.46, 0.46, -T - 0.12, -T + 0.38, 1.0, 1.02, "Eisen", 0.005)
        for x in (-0.44, 0.44):
            t.box(x - 0.02, x + 0.02, -T - 0.1, -T + 0.36, 0.9, 1.0, "Balken", 0.005, ton())
    elif art == "quarz":
        t.box(-1.2, 1.2, -T - 0.08, -T + 0.6, 0.9, 0.915, "StoffBlau", 0.004)
        for i in range(26):
            x, y = rng.uniform(-1.1, 1.1), rng.uniform(-T, -T + 0.5)
            h, r = rng.uniform(0.09, 0.3), rng.uniform(0.02, 0.05)
            for _ in range(rng.randint(1, 4)):
                m = Teil()
                m.mx = Matrix.Translation((x, y, 0.91)) @ Matrix.Rotation(rng.gauss(0, 0.35), 4, "X") @ Matrix.Rotation(rng.gauss(0, 0.35), 4, "Y")
                hh_ = h * rng.uniform(0.5, 1)
                m.lathe([(r * 0.8, 0), (r, hh_ * 0.75), (0.002, hh_)], 0, 0, 6, "Quarz", ton(), False, cap=False)
                t.join(m)
        laternenkopf(t, 0, -T, 1.55)
        _rohr(t, [(0, -T, 2.2), (0, -T, 2.16)], 0.01, "Eisen")
    else:
        for i in range(16):
            mat = rng.choice(["StoffRot", "StoffBlau", "StoffGold", "StoffCreme", "LadenGruen"])
            x = -1.15 + (i % 8) * 0.32
            m = Teil()
            m.mx = Matrix.Translation((x, -T - 0.05, 0.98 + (i // 8) * 0.14)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
            m.lathe([(0.02, 0), (0.07, 0.0), (0.072, 0.62), (0.02, 0.62)], 0, 0, 14, mat, ton())
            t.join(m)
        for k in range(4):   # Bahnen hängen hinten
            x0 = -1.1 + k * 0.58
            vs = [(x0 + 0.5 * a / 8, T - 0.06 + 0.035 * math.sin(a * 1.9 + k), 2.48 - 1.5 * b) for a in range(9) for b in (0, 1)]
            fs = [[a * 2, a * 2 + 1, a * 2 + 3, a * 2 + 2] for a in range(8)]
            mat = ("StoffBlau", "StoffGold", "StoffRot", "LadenGruen")[k]
            t.add(vs, fs, mat, ton(), True)
            t.add([(x, y + 0.006, z) for x, y, z in vs], [f[::-1] for f in fs], mat, ton(), True)
    return t


def korb(t, x, y, z, w, d):
    """Flache Holzkiste für die Auslage."""
    for a, b, c, e in ((x, x + w, y, y + 0.02), (x, x + w, y + d - 0.02, y + d), (x, x + 0.02, y, y + d), (x + w - 0.02, x + w, y, y + d)):
        t.box(a, b, c, e, z, z + 0.13, "Balken", 0.004, ton(WAAG))
    t.box(x, x + w, y, y + d, z, z + 0.015, "Balken", 0.004, ton(WAAG))


def handkarren():
    saat(410)
    t = Teil()
    for i in range(6):
        t.box(-0.75, 0.75, -0.45 + i * 0.15 + 0.003, -0.45 + (i + 1) * 0.15 - 0.003, 0.62, 0.66, "Balken", 0.006, ton(WAAG))
    for s in (-1, 1):
        for z in (0.7, 0.86):
            t.box(-0.75, 0.75, s * 0.45 - 0.015, s * 0.45 + 0.015, z, z + 0.13, "Balken", 0.006, ton(WAAG))
        t.box(-1.0, 1.75, s * 0.36 - 0.035, s * 0.36 + 0.035, 0.54, 0.62, "Balken", 0.012, ton(WAAG))
        rad = [2 * math.pi * k / 28 for k in range(28)]
        t.sweep([(0.48 * math.cos(a), 0.5 + 0.48 * math.sin(a)) for a in rad], [(-0.05, s * 0.56 + 0.035), (-0.05, s * 0.56 - 0.035), (0.0, s * 0.56 - 0.035), (0.0, s * 0.56 + 0.035)], "Balken", closed=True)
        t.sweep([(0.49 * math.cos(a), 0.5 + 0.49 * math.sin(a)) for a in rad], [(0, s * 0.56 + 0.03), (0, s * 0.56 - 0.03), (0.012, s * 0.56 - 0.03), (0.012, s * 0.56 + 0.03)], "Eisen", closed=True)
        for k in range(8):
            a = k * math.pi / 4 + 0.2
            _rohr(t, [(0.05 * math.cos(a), s * 0.56, 0.5 + 0.05 * math.sin(a)), (0.45 * math.cos(a), s * 0.56, 0.5 + 0.45 * math.sin(a))], 0.02, "Balken")
        t.box(1.45, 1.5, s * 0.36 - 0.03, s * 0.36 + 0.03, 0.0, 0.56, "Balken", 0.01, ton())
    _rohr(t, [(0, -0.64, 0.5), (0, 0.64, 0.5)], 0.045, "Eisen")
    for _ in range(26):
        r = rng.uniform(0.07, 0.13)
        _kugel(t, (rng.uniform(-0.62, 0.62), rng.uniform(-0.33, 0.33), 0.7 + rng.random() * 0.26), r, rng.choice(["Kohl", "Kuerbis", "Kohl"]), 0.85)
    return t


def podest():
    """Jupps Ecke: niedriges Podest mit Hocker, Hut und Laterne."""
    saat(411)
    t = Teil()
    for i in range(12):
        t.box(-1.2 + i * 0.2 + 0.003, -1.0 + i * 0.2 - 0.003, -0.8, 0.8, 0.2, 0.25, "Balken", 0.008, ton(WAAG))
    for y in (-0.74, 0.74):
        t.box(-1.18, 1.18, y - 0.04, y + 0.04, 0.0, 0.2, "Balken", 0.012, ton(WAAG))
    t.lathe([(0.02, 0.68), (0.2, 0.68), (0.21, 0.7), (0.21, 0.74), (0.19, 0.76), (0.01, 0.76)], 0.1, 0.25, 18, "Holz")
    for k in range(3):
        a = k * 2.094 + 0.4
        _rohr(t, [(0.1 + 0.24 * math.cos(a), 0.25 + 0.24 * math.sin(a), 0.25), (0.1 + 0.1 * math.cos(a), 0.25 + 0.1 * math.sin(a), 0.7)], 0.025, "Balken")
    t.lathe([(0.21, 0.255), (0.22, 0.262), (0.12, 0.275), (0.115, 0.38), (0.105, 0.385), (0.1, 0.285), (0.01, 0.28)], -0.45, -0.5, 20, "LadenBraun", cap=False)
    for _ in range(14):
        a, r = rng.uniform(0, 6.28), rng.uniform(0, 0.08)
        t.lathe([(0.013, 0.284), (0.013, 0.288)], -0.45 + r * math.cos(a), -0.5 + r * math.sin(a), 8, "DingGold", ton())
    laternenkopf(t, 0.85, 0.5, 0.28)
    return t


def anschlagbrett():
    saat(412)
    t = Teil()
    for s in (-1, 1):
        t.box(s * 1.0 - 0.06, s * 1.0 + 0.06, -0.06, 0.06, 0, 2.35, "Balken", 0.015, ton())
    for i in range(8):
        t.box(-0.94, 0.94, -0.02, 0.02, 0.85 + i * 0.15 + 0.003, 1.0 + i * 0.15 - 0.003, "Balken", 0.006, ton(WAAG))
    for s in (-1, 1):
        g = Teil()
        dachflaeche(g, -1.25, 1.25, -0.42, 2.3, 0.0, 2.62)
        brett(g, [(-1.25, -0.42, 2.28), (1.25, -0.42, 2.28), (1.25, 0, 2.6), (-1.25, 0, 2.6)], 0.03)
        t.join(gedreht(g, 0 if s < 0 else math.pi))
    for _ in range(11):   # Zettel auf beiden Seiten, leicht gewellt
        for s in (0, 1):
            w, h = rng.uniform(0.16, 0.3), rng.uniform(0.2, 0.38)
            x, z, a = rng.uniform(-0.75, 0.75), rng.uniform(1.12, 1.82), rng.gauss(0, 0.07)
            vs = []
            for i in range(4):
                for j in range(4):
                    u, v = (i / 3 - 0.5) * w, (j / 3 - 0.5) * h
                    vs.append((x + u * math.cos(a) - v * math.sin(a), -0.024 - 0.02 * (0.5 - j / 3) ** 2 - rng.uniform(0, 0.003) - (0.02 if j == 0 else 0), z + u * math.sin(a) + v * math.cos(a)))
            m = Teil()
            m.add(vs, [[i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1] for i in range(3) for j in range(3)], "Papier", ton(), True)
            t.join(gedreht(m, s * math.pi))
    return t


def bank():
    saat(413)
    t = Teil()
    for i in range(3):
        t.box(-0.85, 0.85, -0.22 + i * 0.15 + 0.004, -0.07 + i * 0.15 - 0.004, 0.42, 0.47, "Balken", 0.012, ton(WAAG))
    for s in (-1, 1):
        t.box(s * 0.65 - 0.05, s * 0.65 + 0.05, -0.2, 0.2, 0, 0.42, "Zier", 0.025)
        _rohr(t, [(s * 0.65, 0.2, 0.42), (s * 0.65, 0.33, 0.95)], 0.03, "Balken")
    for z in (0.66, 0.84):
        m = Teil()
        m.mx = Matrix.Translation((0, 0.25 + (z - 0.6) * 0.25, z)) @ Matrix.Rotation(-0.24, 4, "X")
        m.box(-0.85, 0.85, -0.02, 0.02, -0.06, 0.06, "Balken", 0.01, ton(WAAG))
        t.join(m)
    return t


def holzstapel():
    saat(414)
    t = Teil()
    z = 0.1
    for r in range(8):
        for i in range(13 - (r % 2)):
            x = -1.15 + i * 0.185 + (0.09 if r % 2 else 0) + rng.uniform(-0.01, 0.01)
            m = Teil()
            m.mx = Matrix.Translation((x, rng.uniform(-0.03, 0.03) - 0.25, z + rng.uniform(-0.01, 0.01))) @ Matrix.Rotation(-math.pi / 2, 4, "X")
            rad = rng.uniform(0.075, 0.095)
            m.lathe([(rad, 0), (rad, 0.5)], 0, 0, 9, "Balken", ton(WAAG), False, rng.random() * 6)
            t.join(m)
        z += 0.155
    for s in (-1, 1):
        t.box(s * 1.32 - 0.05, s * 1.32 + 0.05, -0.28, -0.18, 0, 1.6, "Balken", 0.012, ton())
        t.box(s * 1.32 - 0.05, s * 1.32 + 0.05, 0.18, 0.28, 0, 1.75, "Balken", 0.012, ton())
    dachflaeche(t, -1.55, 1.55, -0.55, 1.55, 0.45, 1.85)
    brett(t, [(-1.55, -0.55, 1.54), (1.55, -0.55, 1.54), (1.55, 0.45, 1.84), (-1.55, 0.45, 1.84)], 0.04)
    return t


def kuebel():
    saat(415)
    t = Teil()
    t.lathe([(0.28, 0.0), (0.3, 0.05), (0.36, 0.42), (0.4, 0.44), (0.4, 0.5), (0.34, 0.5), (0.33, 0.42), (0.01, 0.42)], 0, 0, 20, "Ziegel", cap=False)
    r = random.Random(5)
    for _ in range(900):   # runder Busch mit Blüten
        a, b = r.uniform(0, 6.283), math.acos(r.uniform(-0.55, 1))
        n = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b)))
        p = Vector((0, 0, 0.86)) + Vector((n.x * 0.42, n.y * 0.42, n.z * 0.46)) * r.uniform(0.8, 1.06)
        ab._blatt(t, p, n + Vector((r.gauss(0, 0.4), r.gauss(0, 0.4), 0.3)), Vector((r.gauss(0, 1), r.gauss(0, 1), 0.2)), r.uniform(0.05, 0.085), "Efeu", r, ab.BUCHE, 0.2)
        if r.random() < 0.13:
            _kugel(t, p + n * 0.04, r.uniform(0.018, 0.03), "Bluete", 0.7, (0.2 + r.random() * 0.3, r.random(), 1.0), 6)
    _rohr(t, [(0, 0, 0.4), (0.02, 0, 0.8)], 0.035, "Balken")
    return t


# ---------- Brunnen, Boden, Gelände ----------

def brunnen():
    """Marktbrunnen: rundes Becken mit warmem Quellwasser, Säule mit vier Speiern, oben die große Grubenlampe mit Rune."""
    saat(440)
    t = Teil()

    def ring(r0, r1, z0, z1, n, mat="Zier", b=0.03, versatz=0.0):
        for k in range(n):
            a0, a1 = 2 * math.pi * (k + versatz) / n, 2 * math.pi * (k + 1 + versatz) / n
            g = 0.005
            dz = rng.uniform(-0.006, 0.006)
            st = 3
            loop = [(r1, a0 + g / r1 + (a1 - a0 - 2 * g / r1) * j / st) for j in range(st + 1)] + [(r0, a1 - g / r0 - (a1 - a0 - 2 * g / r0) * j / st) for j in range(st + 1)]
            m = len(loop)
            in_ = [(r1 - b if r == r1 else r0 + b, a) for r, a in loop]
            P = lambda q, z: (q[0] * math.cos(q[1]), q[0] * math.sin(q[1]), z)
            vs = [P(q, z0) for q in loop] + [P(q, z1 + dz - b) for q in loop] + [P(q, z1 + dz) for q in in_]
            fs = [[2 * m + e for e in range(m)]] + [[e, (e + 1) % m, m + (e + 1) % m, m + e] for e in range(m)] + [[m + e, m + (e + 1) % m, 2 * m + (e + 1) % m, 2 * m + e] for e in range(m)]
            t.add(vs, fs, mat, stein_farbe())
    ring(2.0, 3.1, -0.1, 0.16, 20)
    ring(2.05, 2.42, 0.16, 0.48, 16, "Stein", 0.035)
    ring(2.05, 2.4, 0.48, 0.8, 16, "Stein", 0.035, 0.5)
    ring(1.98, 2.54, 0.8, 0.95, 14, "Zier", 0.045)
    t.lathe([(2.08, 0.1), (2.08, 0.12)], 0, 0, 40, "Zier", (0.2, 0.4, 0.5))
    t.lathe([(2.07, 0.7), (2.07, 0.72)], 0, 0, 48, "Wasser", (0.5, 0.5, 0.5), False)
    t.lathe([(0.62, 0.1), (0.62, 0.85), (0.5, 0.95), (0.5, 1.02)], 0, 0, 8, "Zier", None, False, math.pi / 8)
    t.lathe([(0.36, 1.0), (0.4, 1.1), (0.33, 1.2), (0.3, 1.3), (0.28, 2.35), (0.34, 2.42), (0.32, 2.5), (0.44, 2.66), (0.46, 2.78), (0.02, 2.8)], 0, 0, 8, "Zier", None, False, math.pi / 8)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        R = lambda r, z: Vector((r * c, r * s, z))
        t.lathe([(0.16, 0), (0.16, 0.03), (0.1, 0.05)], 0, 0, 14, "Bronze") if False else None
        m = Teil()   # Rosette mit Speier
        ab._scheibe(m, 0, -0.27, 1.75, [(0.17, 0.0), (0.17, 0.03), (0.13, 0.045), (0.1, 0.03), (0.0, 0.05)], 16, "Bronze", True)
        t.join(gedreht(m, a + math.pi / 2))
        _rohr(t, [R(0.28, 1.75), R(0.52, 1.8), R(0.66, 1.76), R(0.7, 1.7)], 0.034, "Bronze")
        prev = None
        for i in range(11):
            u = i / 10
            p = R(0.7 + 0.42 * u, 1.7 - 1.0 * u * u - 0.02 * u)
            if prev:
                _stab(t, prev, p, 0.022 - 0.006 * u, "Gischt")
            prev = p
    # Grubenlampe: Sockel, Gitterstäbe, Glut-Rune, Haube, Tragbügel
    z = 2.8
    t.lathe([(0.34, z), (0.36, z + 0.05), (0.36, z + 0.16), (0.3, z + 0.22), (0.01, z + 0.22)], 0, 0, 24, "Bronze")
    for k in range(8):
        a = k * math.pi / 4
        _rohr(t, [(0.31 * math.cos(a), 0.31 * math.sin(a), z + 0.18), (0.33 * math.cos(a), 0.33 * math.sin(a), z + 0.6), (0.29 * math.cos(a), 0.29 * math.sin(a), z + 1.02)], 0.02, "Bronze")
    for zz in (0.45, 0.8):
        kr = [2 * math.pi * k / 24 for k in range(25)]
        _rohr(t, [(0.335 * math.cos(a), 0.335 * math.sin(a), z + zz) for a in kr], 0.012, "Bronze")
    t.lathe([(0.01, z + 0.28), (0.13, z + 0.5), (0.15, z + 0.62), (0.01, z + 0.98)], 0, 0, 6, "Lampe", (1, 1, 1), False, cap=False)
    t.lathe([(0.38, z + 1.0), (0.4, z + 1.05), (0.34, z + 1.12), (0.2, z + 1.26), (0.14, z + 1.3), (0.14, z + 1.4), (0.18, z + 1.43), (0.02, z + 1.5)], 0, 0, 24, "Bronze")
    _rohr(t, [(0, 0.2 * math.cos(a), z + 1.62 + 0.2 * math.sin(a)) for a in [2 * math.pi * k / 20 for k in range(21)]], 0.022, "Bronze")
    return t


def kopfstein(seed):
    """4 x 4 m Kopfsteinpflaster, Mitte im Ursprung, an allen Rändern bündig und in Vierteldrehungen kachelbar."""
    saat(450 + seed)
    t = Teil()
    n = 27
    f = 4.0 / n
    for j in range(n):
        x, erste = -2.0, True
        while x < 1.995:
            l = f * rng.uniform(0.72, 1.55) * (0.6 if erste and j % 2 else 1)
            if 2 - x - l < f * 0.55:
                l = 2 - x
            erste = False
            y0 = -2 + j * f
            wm = (1 - (y0 / 2) ** 2) * (1 - ((y0 + f) / 2) ** 2)   # Reihen schlängeln sich, am Rand gerade
            y0 += 0.085 * wm * math.sin(math.pi * (x + l / 2) / 2 * 1.5 + seed) + 0.04 * wm * math.sin(math.pi * (x + l / 2) * 1.5 + 2 * seed)
            g = rng.uniform(0.003, 0.007)
            h = rng.gauss(0.0, 0.006) + 0.01 * noise.noise(Vector((x * 0.9, y0 * 0.9, seed)))
            dz = 0.016   # Kuppe: flacher Kern, zwei abfallende Ringe
            cx, cy, hx, hy = x + l / 2, y0 + f / 2, l / 2 - g, f / 2 - g
            vs = []
            for r, z in ((1.0, -0.07), (0.99, h - dz), (0.86, h - 0.004), (0.5, h)):
                for k in range(12):
                    a = math.pi / 12 + k * math.pi / 6
                    c, s = math.cos(a), math.sin(a)
                    q = 1 / (abs(c) ** 5 + abs(s) ** 5) ** 0.2
                    vs.append((cx + hx * r * c * q + rng.uniform(-0.002, 0.002), cy + hy * r * s * q + rng.uniform(-0.002, 0.002), z))
            fs = [[a * 12 + k, a * 12 + (k + 1) % 12, a * 12 + 12 + (k + 1) % 12, a * 12 + 12 + k] for a in range(3) for k in range(12)] + [[36 + k for k in range(12)]]
            t.add(vs, fs, "Kopfstein", stein_farbe(), True)
            x += l
    ab.platte(t, [(-2, -2, -0.014), (2, -2, -0.014), (2, 2, -0.014), (-2, 2, -0.014)], "Fuge", (0.5, 0.0, 0.0))
    return t


def wiese(seed):
    """Runder Wiesenfleck, 1,4 m Radius, nach außen kürzer und lichter; mit Gänseblümchen und Klee."""
    r = random.Random(470 + seed)
    t = Teil()
    for _ in range(5200):
        a, d = r.uniform(0, 2 * math.pi), 1.4 * math.sqrt(r.random()) * r.uniform(0.75, 1.0)
        x, y = d * math.cos(a), d * math.sin(a)
        k = (1 - 0.6 * (d / 1.4) ** 2) * (0.75 + 0.7 * (noise.noise(Vector((x * 1.9, y * 1.9, seed * 3.3))) + 0.4))
        h = max(0.15 * r.uniform(0.5, 1.4) * k, 0.02)
        a, w = r.uniform(0, 2 * math.pi), r.uniform(0.003, 0.006)
        lean = r.uniform(0.2, 0.9) * h
        dx, dy = math.cos(a), math.sin(a)
        sx, sy = -dy * w, dx * w
        c0 = (r.random(), r.random())
        m = (x + dx * lean * 0.35, y + dy * lean * 0.35, h * 0.6)
        vs = [(x - sx, y - sy, -0.03), (x + sx, y + sy, -0.03), (m[0] + sx * 0.8, m[1] + sy * 0.8, m[2]), (m[0] - sx * 0.8, m[1] - sy * 0.8, m[2]), (x + dx * lean, y + dy * lean, h)]
        cu, cm, co = (*c0, 0.0), (*c0, 0.6), (*c0, 1.0)
        t.add(vs, [[0, 1, 2, 3]], "Gras", (cu, cu, cm, cm))
        t.add([vs[3], vs[2], vs[4]], [[0, 1, 2]], "Gras", (cm, cm, co))
    for _ in range((14, 34, 6)[seed]):
        a, d = r.uniform(0, 2 * math.pi), 1.15 * math.sqrt(r.random())
        x, y, h = d * math.cos(a), d * math.sin(a), r.uniform(0.08, 0.17)
        _rohr(t, [(x, y, 0), (x, y, h)], 0.0015, "Efeu")
        s = r.uniform(0.009, 0.014)
        vs = [(x, y, h + 0.003)] + [(x + s * (1 if k % 2 else 0.6) * math.cos(k * math.pi / 8), y + s * (1 if k % 2 else 0.6) * math.sin(k * math.pi / 8), h) for k in range(16)]
        t.add(vs, [[0, 1 + k, 1 + (k + 1) % 16] for k in range(16)], "StoffCreme", (0.9, 0.5, 0.5))
        t.lathe([(0.004, h + 0.002), (0.003, h + 0.006), (0.0005, h + 0.007)], x, y, 6, "StoffGold", (0.7, 0.5, 0.5), cap=False)
    return t


def fugengras(seed):
    """Schmaler Streifen Gras und Kräuter am Mauerfuß, 1,2 m lang, Wand bei y=+0,1."""
    r = random.Random(480 + seed)
    t = Teil()
    for _ in range(7):
        bx, by = r.uniform(-0.6, 0.6), r.uniform(-0.08, 0.05)
        for _ in range(r.randint(40, 90)):
            x, y = bx + r.gauss(0, 0.05), by + r.gauss(0, 0.025)
            h, a, w = r.uniform(0.05, 0.2), r.uniform(0, 6.283), r.uniform(0.002, 0.005)
            l = h * r.uniform(0.2, 0.9)
            dx, dy = math.cos(a), math.sin(a)
            c = (r.random(), r.random())
            t.add([(x - dy * w, y + dx * w, -0.01), (x + dy * w, y - dx * w, -0.01), (x + dx * l, y + dy * l * 0.6, h)], [[0, 1, 2]], "Gras", ((*c, 0.0), (*c, 0.0), (*c, 1.0)))
        if r.random() < 0.6:
            for _ in range(9):
                a = r.uniform(0, 6.283)
                n = Vector((math.cos(a) * 0.6, math.sin(a) * 0.6, 1))
                ab._blatt(t, Vector((bx, by, 0.01)), n, Vector((math.cos(a), math.sin(a), 0.2)), r.uniform(0.05, 0.11), "Efeu", r, ab.BUCHE, 0.3)
    return t


def gully():
    saat(460)
    t = Teil()
    for a, b, c, d in ((-0.5, 0.5, -0.5, -0.34), (-0.5, 0.5, 0.34, 0.5), (-0.5, -0.34, -0.33, 0.33), (0.34, 0.5, -0.33, 0.33)):
        t.box(a, b, c, d, -0.1, 0.008, "Zier", 0.018)
    for i in range(8):
        t.box(-0.33 + i * 0.09, -0.33 + i * 0.09 + 0.035, -0.34, 0.34, -0.02, 0.012, "Eisen", 0.006)
    t.box(-0.34, 0.34, -0.03, 0.03, -0.025, 0.006, "Eisen", 0.006)
    ab.platte(t, [(-0.34, -0.34, -0.018), (0.34, -0.34, -0.018), (0.34, 0.34, -0.018), (-0.34, 0.34, -0.018)], "Eisen", (0.0, 0.5, 0.5))
    return t


def dampf(mat, h, w):
    """Drei gekreuzte Flächen; das Material zeichnet ziehenden Dampf darauf (B = Höhe 0..1)."""
    t = Teil()
    for k in range(3):
        a = k * math.pi / 3
        c, s = math.cos(a) * w / 2, math.sin(a) * w / 2
        n = 6
        vs = [(x * c * (0.5 + 0.5 * j / n), x * s * (0.5 + 0.5 * j / n), h * j / n) for j in range(n + 1) for x in (-1, 0, 1)]
        for j in range(n):
            for i in range(2):
                f = [j * 3 + i, j * 3 + i + 1, j * 3 + i + 4, j * 3 + i + 3]
                R = lambda e: (abs(vs[e][0] + 1e-9) > 1e-6 or abs(vs[e][1]) > 1e-6)
                t.add([vs[e] for e in f], [[0, 1, 2, 3]], mat, tuple((1.0 if R(e) else 0.0, k / 3, (e // 3) / n) for e in f))
    return t


def gelaende():
    """Talkessel (Maße: "kessel" im Dorfplan); Eckenfarbe G = Weg, B = Wiese."""
    t = Teil()
    o0, o1, n0, n1 = CFG["kessel"]["gelaende"]
    m, n = o1 - o0, n1 - n0   # Raster 1 m
    vs, farbe = [], []
    for i in range(m + 1):
        for j in range(n + 1):
            o, q = o0 + i, n0 + j
            vs.append((o, q, PLAN.hoehe(o, q)))
            weg = min(max(1.3 - PLAN.weg_abstand(o, q) / 2.3, 0), 1)
            if PLAN.gepflastert(o, q, 1.4) or PLAN.im_haus(o, q, 0.6):
                weg = 1.0
            wiese = (1 - kp.stufe(0.0, 0.75, PLAN.q_von(o, q) - 1.05 + 0.7 * (kp.rauschen(o / 11 + 9, q / 11) - 0.5))) * (1 - weg)
            farbe.append((kp.rauschen(o / 7, q / 7), weg, wiese))
    fs = [[i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1] for i in range(m) for j in range(n)]
    t.add(vs, fs, "Boden", (0.5, 0.5, 0.5), True)
    t.c = [tuple(farbe[e] for e in f) for f in fs]
    return t


TEILE = {"SM_Kessel_" + (k if k.startswith("Haus_") else "Haus_" + k): (lambda k=k: haus(k)) for k in CFG["haustypen"] if not k.startswith("_")}
TEILE.update({"SM_Kessel_Schild_" + a: (lambda a=a: schild(a)) for a in ("ring", "schnecke", "kamm", "schere", "hobel", "hammer", "ofen")})
TEILE.update({"SM_Kessel_Stand_" + n: (lambda a=a: stand(a)) for n, a in (("Obst", "obst"), ("Brot", "brot"), ("Quarz", "quarz"), ("Stoff", "stoff"))})
TEILE.update({"SM_Kessel_Kopfstein_" + b: (lambda i=i: kopfstein(i)) for i, b in enumerate("ABC")})
TEILE.update({"SM_Kessel_Wiese_" + b: (lambda i=i: wiese(i)) for i, b in enumerate("ABC")})
TEILE.update({"SM_Kessel_Fugengras_" + b: (lambda i=i: fugengras(i)) for i, b in enumerate("AB")})
TEILE.update({
    "SM_Kessel_Brunnen": brunnen, "SM_Kessel_Wandlaterne": wandlaterne, "SM_Kessel_Stufe": stufe, "SM_Kessel_Handkarren": handkarren,
    "SM_Kessel_Podest": podest, "SM_Kessel_Anschlagbrett": anschlagbrett, "SM_Kessel_Bank": bank, "SM_Kessel_Holzstapel": holzstapel,
    "SM_Kessel_Kuebel": kuebel, "SM_Kessel_Gully": gully, "SM_Kessel_Gelaende": gelaende,
    "SM_Kessel_Dampf": lambda: dampf("Dampf", 2.6, 1.7), "SM_Kessel_Dampf_Rauch": lambda: dampf("Rauch", 5.0, 1.8),
})

if __name__ == "__main__":
    import kesselbrunn_bauteile as kb   # dieselbe Fassung, die auch kesselbrunn_laeden benutzt
    ab.main({**kb.TEILE, **kb.laeden().TEILE})
