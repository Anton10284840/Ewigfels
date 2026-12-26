"""
Leben, Alter und Fernsicht für den Schlossberg: Bastionen zum See, Freitreppen, Fachwerk-Nester, Efeu für Türme und Mauern,
Banner und Wimpel, schwebende Laternen, Vögel, Findlinge, Bergkette am Horizont. Eigene Arbeit.
Orte: Content/Data/World/Benchmark_Hof.json (gebaeude.schloss, schloss_efeu). Danach im Editor: build_akademie.py material import schloss

  blender -b --factory-startup -P Scripts/Blender/schloss_schmuck.py -- <Zielordner> [Teil,Teil]
"""
import math
import os
import random
import sys

import bpy  # noqa: F401
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import akademie_bauteile as ab  # noqa: E402
import bergschloss_bauteile as bs  # noqa: E402
import hochschloss_bauteile as hs  # noqa: E402
from akademie_bauteile import EFEU, Teil, _blatt, _pfeiler, _stab, bogen, gedreht, gesims, orient, platte_schraeg, stein_farbe  # noqa: E402
from hochschloss_bauteile import T2, bogensteine, eckquader, fenster_auf  # noqa: E402


def saat(n):
    hs.saat(n)


def keil(t, unten, oben, mat, farbe=None):
    """Körper aus zwei gleich langen Eckenlisten (Boden, Deckel)."""
    n = len(unten)
    vs = list(unten) + list(oben)
    fs = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n)), list(range(n, 2 * n))]
    t.add(vs, orient(vs, fs, sum((Vector(v) for v in vs), Vector()) / (2 * n)), mat, farbe or stein_farbe())


# ---------- Mauern ----------

def bastion():
    """Stützmauer zum See, 20 m breit, 22 m hoch, 18 m Fundament darunter: tiefe Bögen, Eckquader, Erkerbalkon. Front nach -Y."""
    saat(201)
    t, r = Teil(), hs.rng
    B, H, F = 20.0, 22.0, -18.0
    t.join(ab.quader_wand(-B / 2, B / 2, 0, H, row=0.8))
    t.box(-B / 2, B / 2, 0.05, 14.0, H - 1.0, H - 0.05, "Moertel", 0.001, (0.45, 0.4, 0.5))
    t.box(-B / 2, B / 2, 0.05, 1.2, F, H, "Moertel", 0.001, (0.35, 0.4, 0.5))
    for s in (-1, 1):
        t.box(min(s * B / 2, s * (B / 2 - 0.4)), max(s * B / 2, s * (B / 2 - 0.4)), 0.02, 13.0, F, H, "Stein", 0.03, stein_farbe())
    z = F   # Fundament: grobe Blöcke, werden nach unten breiter
    while z < 0:
        h, x, vor = r.uniform(0.9, 1.5), -B / 2, -z * 0.09
        h = min(h, 0 - z) if -z < 1.7 else h
        while x < B / 2 - 0.05:
            l = min(r.uniform(1.1, 2.6), B / 2 - x)
            t.box(x + 0.02, x + l - 0.02, -vor - r.uniform(0, 0.35), 0.6, z + 0.02, z + h - 0.02, "Stein", 0.12, stein_farbe(), 0.03)
            x += l
        z += h
    for i in range(4):   # Strebepfeiler
        x = -B / 2 + 1.0 + (B - 2.0) / 3 * i
        for z0, z1, d in ((F, 0, 3.4), (0, 9, 2.8), (9, 16.5, 1.7)):
            t.join(_pfeiler(x, 1.6, z0, z1, d))
            platte_schraeg(t, x, 1.75, z1, d)
        for z in (3.0, 6.0):
            eckquader(t, x, 1.6, z, 2.8)
    for i in range(3):
        x = -B / 2 + 1.0 + (B - 2.0) / 3 * (i + 0.5)
        b = bogen(3.7, 12.0, 0.8, 16, 1.0, x)
        t.add([(p, -0.02, q) for p, q in b], [list(range(len(b)))[::-1]], "Moertel", (0.2, 0.4, 0.5))   # dunkler Grund: Bogen wirkt tief
        bogensteine(t, b, 0.75, 1.0)
        fenster_auf(t, 1.5, 4.5, 8.6, -math.pi / 2, 0.0, x, 0, lichter=2, glas="Glas" if i != 1 else "GlasDunkel")
        fenster_auf(t, 0.8, 15.6, 17.0, -math.pi / 2, 0.0, x, 0)
    gesims(t, -B / 2, B / 2, 14.6, 0, 0.5, 0.4)
    for i in range(22):   # Kragsteine und Brüstung mit Lücken
        x = -B / 2 + B / 22 * (i + 0.5)
        for d, zz in ((0.45, H - 2.0), (0.85, H - 1.45), (1.25, H - 0.9)):
            t.box(x - 0.2, x + 0.2, -d, 0.2, zz, zz + 0.52, "Zier", 0.05)
    t.box(-B / 2, B / 2, -1.45, 0.4, H - 0.4, H + 0.05, "Zier", 0.05)
    for i in range(12):
        x = -B / 2 + B / 12 * (i + 0.5)
        o = r.uniform(-0.05, 0.05)
        t.box(x - B / 24 + 0.01, x + B / 24 - 0.01, -1.4 + o, -0.95 + o, H + 0.05, H + 0.75, "Stein", 0.05, stein_farbe())
        if r.random() < 0.88:
            t.box(x - 0.52, x + 0.52, -1.42 + o, -0.93 + o, H + 0.75, H + 1.75 + r.uniform(-0.15, 0.05), "Stein", 0.07, stein_farbe())
            t.box(x - 0.6, x + 0.6, -1.5 + o, -0.85 + o, H + 1.72, H + 1.92, "Zier", 0.05)
    return t


def giebel():
    """Treppengiebel, schließt die offene Stirnseite einer Flügelreihe: 9,8 m breit, 23 m hoch. Front nach -Y."""
    saat(203)
    t, r = Teil(), hs.rng
    t.join(ab.quader_wand(-5.0, 5.0, 0, 14.0, row=0.7))
    t.box(-5.0, 5.0, 0.05, 0.7, -0.5, 14.0, "Moertel", 0.001, (0.4, 0.4, 0.5))
    z = 14.0
    while z < 22.4:   # Stufen laufen etwas über die Dachkante
        w = 5.3 * (1 - (z - 14.0) / 9.0) + 0.55
        t.box(-w + 0.05, w - 0.05, 0.05, 0.65, z, z + 0.9, "Moertel", 0.001, (0.4, 0.4, 0.5))
        x = -w
        while x < w - 0.05:
            l = min(r.uniform(0.7, 1.4), w - x)
            l = w - x if w - x - l < 0.35 else l
            t.box(x + 0.01, x + l - 0.01, -0.05 + r.uniform(-0.03, 0.03), 0.6, z + 0.01, z + 0.89, "Stein", 0.04, stein_farbe())
            x += l
        for s in (-1, 1):
            t.box(*sorted((s * (w + 0.12), s * (w - 0.75))), -0.2, 0.8, z + 0.9, z + 1.08, "Zier", 0.04)
        z += 0.9
    for i in range(8):
        eckquader(t, 0, 10.0, 0.2 + i * 1.72, 0.0)
    fenster_auf(t, 2.6, 5.5, 12.6, -math.pi / 2, 0.05, 0, 0, lichter=2)
    bogensteine(t, bogen(3.3, 12.6, 1.0, 12, 5.5), 0.55, 0.45)
    fenster_auf(t, 1.0, 16.6, 18.4, -math.pi / 2, 0.05, 0, 0)
    for s in (-1, 1):
        fenster_auf(t, 0.9, 6.5, 9.0, -math.pi / 2, 0.05, s * 3.2, 0)
    gesims(t, -5.0, 5.0, 13.8, 0, 0.35, 0.35)
    return t


def rueckwand():
    """Außenseite der Hofflügel zum See: 40 m, 14 m hoch, Strebepfeiler und Fenster. Front nach -Y."""
    saat(204)
    t = Teil()
    t.join(ab.quader_wand(-20.0, 20.0, -0.4, 14.0, row=0.7))
    for i in range(9):
        x = -20.0 + 5.0 * i
        for z0, z1, d in ((-3.0, 6.0, 1.5), (6.0, 11.5, 0.95)):
            t.join(_pfeiler(x, 1.1, z0, z1, d))
            platte_schraeg(t, x, 1.2, z1, d)
        if i < 8:
            fenster_auf(t, 1.5, 7.2, 11.4, -math.pi / 2, 0.05, x + 2.5, 0, lichter=2, glas="Glas" if i % 3 else "GlasDunkel")
            bogensteine(t, bogen(2.1, 11.4, 1.0, 10, 7.2, x + 2.5), 0.4, 0.35)
            fenster_auf(t, 0.7, 2.2, 3.8, -math.pi / 2, 0.05, x + 2.5, 0)
    for z in (5.2, 13.7):
        gesims(t, -20.0, 20.0, z, 0, 0.35, 0.35)
    return t


def freitreppe():
    """Zweiläufige Treppe vor einer 22-m-Mauer, 26 m lang: 1 Stufe = 18 cm, zeigt die Größe. Wand bei y = 0, Front nach -Y."""
    saat(202)
    t, r = Teil(), hs.rng
    L, H = 26.0, 22.0
    n = 61
    for lauf, (y0, y1, z0, richtung) in enumerate(((-6.4, -3.4, 0.0, 1), (-3.2, -0.05, H / 2, -1))):
        x_von = lambda s: richtung * (-L / 2 + 3.0 + (L - 6.0) * s)
        for i in range(n):   # Stufen
            a, b = sorted((x_von(i / n), x_von((i + 1) / n)))
            z = z0 + H / 2 * (i + 1) / n
            t.box(a, b, y0 + 0.3, y1, z - 0.6, z, "Pflaster", 0.015, stein_farbe())
        z = z0 - (0 if lauf == 0 else H / 2)
        while z < z0 + H / 2:   # Wange aus Quadern, folgt der Steigung
            s = min(max((z + 0.7 - z0) / (H / 2), 0.0), 1.0)
            a, b = sorted((x_von(s), richtung * L / 2))
            if lauf == 1:
                a, b = sorted((x_von(s), -L / 2))
            x = a
            while x < b - 0.05:
                l = min(r.uniform(0.8, 1.7), b - x)
                l = b - x if b - x - l < 0.4 else l
                t.box(x + 0.01, x + l - 0.01, y0 + r.uniform(-0.03, 0.03), y0 + 0.5, z + 0.01, z + 0.69, "Stein", 0.04, stein_farbe())
                x += l
            z += 0.7
        for i in range(21):   # Geländer: Pfosten und schräger Handlauf
            s = i / 20
            x, zz = x_von(s), z0 + H / 2 * s
            t.box(x - 0.13, x + 0.13, y0 + 0.02, y0 + 0.3, zz, zz + 1.0, "Zier", 0.03)
        a, b = x_von(0), x_von(1)
        keil(t, [(a, y0 - 0.06, z0 + 0.95), (b, y0 - 0.06, z0 + H / 2 + 0.95), (b, y0 + 0.38, z0 + H / 2 + 0.95), (a, y0 + 0.38, z0 + 0.95)],
             [(a, y0 - 0.06, z0 + 1.2), (b, y0 - 0.06, z0 + H / 2 + 1.2), (b, y0 + 0.38, z0 + H / 2 + 1.2), (a, y0 + 0.38, z0 + 1.2)], "Zier")
    t.box(L / 2 - 3.0, L / 2, -6.4, -0.05, H / 2 - 0.5, H / 2, "Pflaster", 0.03)   # Podeste
    t.box(-L / 2, -L / 2 + 3.0, -3.2, -0.05, H - 0.5, H, "Pflaster", 0.03)
    t.box(L / 2 - 0.45, L / 2, -6.0, -0.05, 0, H / 2 - 0.02, "Stein", 0.04)
    for x, z in ((L / 2 - 3.2, 1.2), (L / 2 - 8.0, 0.8)):   # Tore unter der Treppe
        b = bogen(2.4, z + 2.4, 0.75, 12, z - 0.8, x - 1.5)
        t.add([(p, -6.45, q) for p, q in b], [list(range(len(b)))[::-1]], "Holz", (0.4, 0.5, 0.5))
        m = Teil()
        bogensteine(m, b, 0.45, 0.4)
        t.join(gedreht(m, 0, (0, -6.42, 0)))
    for x, y, z in ((L / 2 - 0.4, -6.1, H / 2), (L / 2 - 2.8, -6.1, H / 2), (-L / 2 + 2.9, -6.1, 0), (-L / 2 + 0.3, -2.9, H)):   # Laternen
        t.box(x - 0.3, x + 0.3, y - 0.3, y + 0.3, z, z + 1.5, "Zier", 0.05)
        t.box(x - 0.17, x + 0.17, y - 0.17, y + 0.17, z + 1.5, z + 2.05, "LichtWarm", 0.02)
        t.pyramid(x, y, z + 2.05, z + 2.5, 0.36, 4, "Eisen", math.pi / 4)
    return t


def nest(art):
    """Fachwerkhäuschen, das wie ein Schwalbennest an der Mauer klebt: Kopfbänder, Erker, windschiefes Dach. Wand bei y = 0."""
    def los():
        saat(210 + art)
        t, r = Teil(), hs.rng
        W, D, Z = (3.0, 4.2, 5.6) if art == 0 else (2.2, 3.4, 8.2)   # halbe Breite, Tiefe, Höhe
        for s in (-1, 0, 1):   # Streben
            _stab(t, Vector((s * (W - 0.3), 0, -D * 1.05)), Vector((s * (W - 0.3), -D + 0.4, -0.1)), 0.2, "Holz")
            _stab(t, Vector((s * (W - 0.3), 0, -D * 0.45)), Vector((s * (W - 0.3), -D * 0.5, -0.1)), 0.15, "Holz")
        t.box(-W - 0.25, W + 0.25, -D - 0.25, 0.1, -0.35, 0.0, "Holz", 0.05)
        t.box(-W, W, -D, 0.1, 0, Z, "Zier", 0.02, (0.92, 0.8, 0.5))
        seiten = ((Matrix.Translation((0, -D, 0)), W), (Matrix.Translation((W, -D / 2, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), D / 2), (Matrix.Translation((-W, -D / 2, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"), D / 2))
        stock = [0.0, Z * 0.48, Z] if art == 0 else [0.0, Z * 0.34, Z * 0.67, Z]
        for mx, w in seiten:
            m = Teil()
            for zz in stock:
                m.box(-w - 0.08, w + 0.08, -0.16, 0.1, zz - 0.14, zz + 0.14, "Holz", 0.03)
            for z0, z1 in zip(stock[:-1], stock[1:]):
                k = 4 if w > 2.5 else 3
                for i in range(k + 1):
                    x = -w + 2 * w * i / k
                    m.box(x - 0.13, x + 0.13, -0.15, 0.1, z0, z1, "Holz", 0.03)
                for i in range(k):
                    x0, x1 = -w + 2 * w * i / k, -w + 2 * w * (i + 1) / k
                    if (i + (z0 > 0)) % 2 == 0:
                        fenster_auf(m, (x1 - x0) * 0.55, z0 + 0.9, z0 + (z1 - z0) * 0.62, -math.pi / 2, 0.05, (x0 + x1) / 2, 0)
                    else:
                        _stab(m, Vector((x0 + 0.1, -0.09, z0 + 0.1)), Vector((x1 - 0.1, -0.09, z1 - 0.1)), 0.09, "Holz")
                        _stab(m, Vector((x1 - 0.1, -0.09, z0 + 0.1)), Vector((x0 + 0.1, -0.09, z1 - 0.1)), 0.09, "Holz")
            m.v = [tuple(mx @ Vector(p)) for p in m.v]
            t.join(m)
        F, schief = Z + W * (1.75 if art else 1.35), 0.45 if art else -0.3   # Dach mit First entlang y, leicht verzogen
        for s in (-1, 1):
            lagen = 13
            for i in range(lagen):
                k0, k1 = i / lagen, (i + 1.35) / lagen
                q = lambda k: (s * (W + 0.55) * (1 - k) + schief * k * k, Z - 0.35 + (F - Z + 0.35) * (k ** 1.12))
                (xa, za), (xb, zb) = q(k0), q(min(k1, 1.0))
                y = -D - 0.6
                while y < 0.05:
                    l = min(r.uniform(0.35, 0.6), 0.1 - y)
                    o = r.uniform(0.02, 0.07)
                    vs = [(xa + s * o, y, za + 0.05 + o), (xa + s * o, y + l - 0.02, za + 0.05 + o), (xb, y + l - 0.02, zb), (xb, y, zb), (xa, y, za - 0.06), (xa, y + l - 0.02, za - 0.06)]
                    t.add(vs, orient(vs, [[0, 1, 2, 3], [0, 1, 5, 4], [0, 3, 4], [1, 2, 5]], Vector((0, y, Z))), "Dach", stein_farbe())
                    y += l
        for y in (-D + 0.02, 0.0):
            t.add([(-W, y, Z), (W, y, Z), (schief, y, F - 0.1)], [[0, 1, 2]], "Zier", (0.9, 0.8, 0.5))
        fenster_auf(t, 0.8, Z + 0.7, Z + 1.5, -math.pi / 2, D, 0, 0)
        _stab(t, Vector((schief, -D - 0.7, F)), Vector((schief, -D - 0.7, F + 1.3)), 0.05, "DingGold")
        t.box(W * 0.35, W * 0.35 + 0.8, -1.5, -0.7, Z + 0.5, F + 0.9, "Stein", 0.06)
        t.box(W * 0.35 - 0.12, W * 0.35 + 0.92, -1.62, -0.58, F + 0.9, F + 1.15, "Zier", 0.05)
        return t
    return los


# ---------- Bewuchs ----------

def bewuchs(t, flaeche, u0, u1, z0, z1, n, seed, von_unten=0.55, von_oben=0.0, dicht=0.56, gross=(0.2, 0.42), dick=0.35):
    """Efeu in Inseln auf einer Fläche: flaeche(u, z) = (Punkt, Normale). Wächst vom Fuß hoch und hängt von oben herab."""
    r = random.Random(seed)
    gesetzt, versuche = 0, 0
    while gesetzt < n and versuche < n * 25:
        versuche += 1
        u, z = r.uniform(u0, u1), r.uniform(z0, z1)
        k = (z - z0) / (z1 - z0)
        m = noise.fractal(Vector((u * 0.16, z * 0.075, seed)), 0.8, 2.1, 4) * 0.5 + 0.5   # senkrecht gestreckte Inseln
        m += von_unten * (1 - k) ** 1.6 * 0.6 + von_oben * k ** 5 * 0.8 - 0.22 * math.sin(math.pi * k)
        if m < dicht + r.uniform(0, 0.16):
            continue
        p, nn = flaeche(u, z)
        polster = min((m - dicht) * 1.6, 1.0) * dick
        p = p + nn * (0.05 + polster * r.uniform(0.3, 1.0))
        _blatt(t, p, nn + Vector((r.gauss(0, 0.4), r.gauss(0, 0.4), r.uniform(0.1, 0.8))), Vector((r.gauss(0, 0.45), r.gauss(0, 0.45), -1)), r.uniform(*gross), "Efeu", r, EFEU, 0.15)
        gesetzt += 1


def zylinder(radius):
    """Mantel eines Rundturms, radius(z)."""
    def f(u, z):
        r = radius(z)
        a = u / 6.0
        return Vector((r * math.cos(a), r * math.sin(a), z)), Vector((math.cos(a), math.sin(a), 0))
    return f


def wand(y=0.0, pfeiler=None):
    def f(x, z):
        d = pfeiler(x, z) if pfeiler else 0.0
        return Vector((x, y - d, z)), Vector((0, -1, 0))
    return f


def efeu_turm(radius, hoch, n, seed, oben=0.0):
    def los():
        t = Teil()
        bewuchs(t, zylinder(radius), 0, 6.0 * T2, 0, hoch, n, seed, 0.7, oben)
        return t
    return los


def efeu_mauer(breit, z0, z1, n, seed, y=0.0, pfeiler=None, unten=0.35, oben=0.9):
    def los():
        t = Teil()
        bewuchs(t, wand(y, pfeiler), -breit / 2, breit / 2, z0, z1, n, seed, unten, oben)
        r = random.Random(seed)
        for _ in range(16):   # lose Ranken über der Brüstung
            x, l = r.uniform(-breit / 2, breit / 2), r.uniform(2.0, 7.0)
            p = Vector((x, y - 1.6, z1 + 0.4))
            for i in range(int(l / 0.13)):
                p = p + Vector((r.gauss(0, 0.05), r.gauss(0, 0.03), -0.13))
                for _ in range(2):
                    _blatt(t, p + Vector((r.gauss(0, 0.12), -r.uniform(0, 0.15), 0)), Vector((r.gauss(0, 0.6), -1, r.uniform(0, 0.7))), Vector((r.gauss(0, 0.4), 0, -1)), r.uniform(0.16, 0.32), "Efeu", r, EFEU, 0.15)
        return t
    return los


def efeu_viadukt():
    """Ranken über Brüstung und Pfeiler der Bogenbrücke (Maße aus viadukt)."""
    t = Teil()
    L, Z, w = 80.0, 70.0, 16.0
    for s in (-1, 1):
        m = Teil()
        bewuchs(m, wand(-2.75), -L / 2, L / 2, Z - 9, Z + 1.3, 5200, 31 + s, 0.0, 1.0, 0.6)
        for i in range(6):
            x = -L / 2 + w * i
            bewuchs(m, wand(-4.6), x - 1.2, x + 1.2, 16, 52, 900, 40 + i + s, 0.5, 0.2, 0.58)
        t.join(gedreht(m, 0 if s < 0 else math.pi))
    return t


# ---------- Stoff, Licht, Tiere ----------

def banner():
    """Großes Schlossbanner, 3 x 13 m, mit Falten, Goldborte und Stern über Welle. Wand bei y = 0."""
    saat(220)
    t = Teil()
    B, H, nx, nz = 1.5, 13.0, 24, 70
    falte = lambda x, z: -0.55 - 0.16 * math.sin(x * 4.2 + z * 0.12) * (0.35 + z / H) - 0.25 * math.sin(z * 0.5) * z / H
    p = lambda x, z, d=0.0: (x, falte(x, z) - d, -z - (0.0 if z < H else 1.6 * (1 - abs(x) / B)))
    vs = [p(-B + 2 * B * i / nx, H * j / nz) for j in range(nz + 1) for i in range(nx + 1)]
    m = nx + 1
    fs = [[j * m + i, (j + 1) * m + i, (j + 1) * m + i + 1, j * m + i + 1] for j in range(nz) for i in range(nx)]
    t.add(vs, fs, "Banner", (0.5, 0.5, 0.5), smooth=True)
    t.add([(x, y + 0.03, z) for x, y, z in vs], [f[::-1] for f in fs], "Banner", (0.35, 0.5, 0.5), smooth=True)
    strich = lambda pk, b: [_stab(t, Vector(p(*u, 0.05)), Vector(p(*v, 0.05)), b, "DingGold") for u, v in zip(pk[:-1], pk[1:])]
    for s in (-1, 1):
        strich([(s * (B - 0.12), H * j / 40) for j in range(41)], 0.055)
    strich([(-B + 2 * B * i / 20, H - 0.02) for i in range(21)], 0.07)
    stern = [(math.sin(T2 * k / 16) * (1.0, 0.38, 0.62, 0.38)[k % 4], 5.0 - math.cos(T2 * k / 16) * (1.0, 0.38, 0.62, 0.38)[k % 4]) for k in range(17)]
    strich(stern, 0.075)
    for k in range(3):
        strich([(-0.95 + 1.9 * i / 16, 7.4 + k * 0.5 + 0.16 * math.sin(i / 16 * T2 * 1.5)) for i in range(17)], 0.055)
    _stab(t, Vector((-B - 0.35, -0.55, 0.05)), Vector((B + 0.35, -0.55, 0.05)), 0.09, "Eisen")
    for s in (-1, 1):
        _stab(t, Vector((s * (B + 0.1), 0.1, 0.7)), Vector((s * (B + 0.1), -0.55, 0.05)), 0.06, "Eisen")
        t.lathe([(0.02, -0.02), (0.17, 0.05), (0.02, 0.2)], s * (B + 0.42), -0.55, 8, "DingGold")
    return t


def wimpel():
    """Langer Wimpel an goldener Stange für Turmspitzen, 9 m, weht nach +X. Ursprung = Fuß der Stange."""
    saat(221)
    t = Teil()
    _stab(t, Vector((0, 0, -1.0)), Vector((0, 0, 6.2)), 0.1, "DingGold")
    t.lathe([(0.02, 6.1), (0.26, 6.35), (0.02, 6.75)], 0, 0, 10, "DingGold")
    n = 46
    for s in (1, -1):   # zwei Zungen
        q = lambda u, v: (u * 9.0, 0.55 * u * math.sin(u * 9.5 + v * 0.8), 5.9 - 1.0 * (1 - 0.55 * u) + v * (1.0 - 0.8 * u) * 0.95 + 0.35 * math.sin(u * 7) * u)
        vs = [q(i / n, v * s) for i in range(n + 1) for v in (0.0, 1.0)]
        fs = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n)]
        t.add(vs, fs, "Banner", (0.5, 0.5, 0.5), smooth=True)
        t.add([(x, y + 0.02, z) for x, y, z in vs], [f[::-1] for f in fs], "Banner", (0.5, 0.5, 0.5), smooth=True)
    return t


def lichter():
    """Schwebende Laternen, steigen in einer weiten Spirale um den Himmelsturm (Ursprung = Turmfuß, Größe 1,35 schon eingerechnet)."""
    saat(222)
    t, r = Teil(), hs.rng
    for i in range(72):
        k = i / 71
        a = T2 * 3.2 * k + r.gauss(0, 0.1)
        d = 27 + 5 * math.sin(k * 9) + r.uniform(-2, 2) - 8 * k
        x, y, z = d * math.cos(a), d * math.sin(a), 6 + 170 * k + r.uniform(-1.5, 1.5)
        g = r.uniform(0.7, 1.15)
        t.lathe([(0.25 * g, z), (0.5 * g, z + 0.25 * g), (0.55 * g, z + 0.9 * g), (0.36 * g, z + 1.35 * g)], x, y, 8, "LichtWarm")
        t.pyramid(x, y, z + 1.33 * g, z + 1.95 * g, 0.55 * g, 8, "DingGold")
        t.lathe([(0.3 * g, z - 0.12 * g), (0.32 * g, z)], x, y, 8, "DingGold")
        _stab(t, Vector((x, y, z - 0.9 * g)), Vector((x, y, z - 0.1 * g)), 0.03 * g, "DingGold")
    return t


def voegel():
    """Schwarm kreisender Vögel. Eckenfarbe R = Flügelschlag (0 Rumpf, 1 Spitze), G = Takt. Das Material dreht den Schwarm um den Ursprung."""
    saat(223)
    t, r = Teil(), hs.rng
    for _ in range(34):
        a, d, z = r.uniform(0, T2), r.gauss(75, 16), r.gauss(0, 16)
        g, takt = r.uniform(0.9, 1.5), r.random()
        o = Vector((d * math.cos(a), d * math.sin(a), z))
        vor, seit = Vector((-math.sin(a), math.cos(a), r.uniform(-0.1, 0.1))), Vector((math.cos(a), math.sin(a), 0))
        hub = r.uniform(-0.25, 0.75)
        q = lambda v, s, h: tuple(o + (vor * v + seit * s + Vector((0, 0, h))) * g)
        t.add([q(0.75, 0, 0), q(0.1, 0.13, 0.02), q(-0.55, 0.05, 0), q(-0.95, 0.2, 0), q(-0.95, -0.2, 0), q(-0.55, -0.05, 0), q(0.1, -0.13, 0.02)], [[0, 1, 6], [1, 2, 5, 6], [2, 3, 4, 5]], "Vogel")
        t.c[-3:] = [(0, takt, 0)] * 3
        for s in (-1, 1):
            t.add([q(0.3, 0.1 * s, 0), q(0.42, 0.8 * s, hub * 0.5), q(0.05, 1.6 * s, hub), q(-0.05, 0.8 * s, hub * 0.45), q(-0.3, 0.1 * s, 0)], [[0, 1, 3, 4], [1, 2, 3]], "Vogel")
            t.c[-2:] = [[(0, takt, 0), (0.5, takt, 0), (0.5, takt, 0), (0, takt, 0)], [(0.5, takt, 0), (1, takt, 0), (0.5, takt, 0)]]
    return t


# ---------- Berg und Fernsicht ----------

def brocken(art):
    """Findling mit Bruchkanten, rund 4 m."""
    def los():
        saat(230 + art)
        t = Teil()
        n, m = 40, 24
        form = Vector(((1.0, 0.75, 0.6), (0.8, 0.9, 0.95), (1.25, 0.7, 0.42))[art])
        vs = []
        for j in range(m + 1):
            for i in range(n):
                b, a = math.pi * j / m, T2 * i / n
                p = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b)))
                q = p + Vector((art * 7.0, 0, 0))
                z = noise.voronoi(q * 1.5)[1][0]
                kante = 0.32 * noise.cell(z * 5) - 0.12 + 0.14 * noise.fractal(q * 3, 0.9, 2.1, 4)
                vs.append(tuple(Vector((p.x * form.x, p.y * form.y, p.z * form.z)) * 2.0 * (1 + kante)))
        fs = [[j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n] for j in range(m) for i in range(n)]
        t.add(vs, fs, "Fels", (0.45, 0.45, 0.5))
        return t
    return los


def fernberge():
    """Bergkette rund um den See, 2 bis 6 km entfernt, bis 1300 m hoch. Ursprung = Hofmitte. Im Osten (Abendsonne) niedriger.

    Gratrauschen über verzerrten Koordinaten: feine Lagen wirken nur nahe der Grate, die Täler bleiben ruhig wie nach Erosion.
    """
    nr, na = 170, 1400
    k = np.linspace(0, 1, nr)
    A, K = np.meshgrid(np.linspace(0, T2, na, endpoint=False), k, indexing="ij")
    ufer = np.array([1750 + 420 * noise.fractal(Vector((math.cos(q) * 2.2, math.sin(q) * 2.2, 4)), 0.9, 2.1, 4) for q in A[:, 0]])
    R = ufer[:, None] + 4300 * K ** 1.25
    X, Y = R * np.cos(A), R * np.sin(A)
    def punkt(x, y):
        w = Vector((noise.noise(Vector((x / 620, y / 620, 3))), noise.noise(Vector((x / 620, y / 620, 9))), 0)) * 210   # Grate schlängeln sich
        p = Vector((x, y, 0)) + w
        gross = noise.noise(p / 1700 + Vector((1.7, 4.2, 0.5)))
        return 0.30 * noise.ridged_multi_fractal(p / 1150 + Vector((5, 2, 0.31)), 0.92, 2.13, 9, 1.0, 2.1) * (1.0 + 0.7 * gross) + 0.05 * gross
    h = np.array([punkt(x, y) for x, y in zip(X.ravel().tolist(), Y.ravel().tolist())]).reshape(X.shape)
    h = np.clip(h, 0, None)
    auf = np.clip(K / 0.45, 0, 1)
    auf = auf * auf * (3 - 2 * auf) * np.clip((1 - K) / 0.12, 0, 1) ** 0.6
    sonne = 0.5 + 0.5 * np.cos(A - math.atan2(0.37, 0.93))   # Richtung der Abendsonne (Spiel-y gespiegelt)
    Z = -58 + (1900 * h + 60) * (0.07 * np.clip(K / 0.05, 0, 1) + 0.93 * auf) * (1 - 0.62 * sonne ** 2.5)
    t = Teil()
    fs = [[i * nr + j, ((i + 1) % na) * nr + j, ((i + 1) % na) * nr + j + 1, i * nr + j + 1] for i in range(na) for j in range(nr - 1)]
    fs = [f[::-1] for f in fs]
    t.add(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), fs, "Fernberg", (0.5, 0.5, 0.5), smooth=True)
    return t


def efeu_uferweg():
    """Ranken an der Stützmauer des Uferwegs, folgen dem Gefälle."""
    t = Teil()
    pk = [p for p in bs.wegpunkte()]
    teile = [(a, b) for a, b in zip(pk[:-1], pk[1:]) if abs(b[0] - a[0]) > 0.5]

    def f(u, z):
        (a, b), q = teile[min(int(u / 3), len(teile) - 1)], u / 3 % 1
        p = Vector(a).lerp(Vector(b), q)
        return p + Vector((0, 3.55 + 0.9 * (-z / 10.15 + 0.11), z)), Vector((0, 1, 0))
    bewuchs(t, f, 0, 3 * len(teile), -8, 1.3, 13000, 51, 0.25, 0.8, 0.55)
    return t


P = lambda x, z: 2.9 if z < 9 and min(abs(x - (-9 + 6 * i)) for i in range(4)) < 0.75 else 0.05
TEILE = {
    "SM_Akad_Bastion": bastion, "SM_Akad_Freitreppe": freitreppe, "SM_Akad_Giebel": giebel, "SM_Akad_Rueckwand": rueckwand,
    "SM_Akad_Efeu_Rueckwand": efeu_mauer(40, -0.5, 13.5, 11000, 23, unten=0.6, oben=0.3), "SM_Akad_Nest_A": nest(0), "SM_Akad_Nest_B": nest(1),
    "SM_Akad_Efeu_Rundturm": efeu_turm(lambda z: 5.55 + max(0, 1 - z / 9), 34, 9000, 11), "SM_Akad_Efeu_Schlankturm": efeu_turm(lambda z: 3.05 + 0.5 * max(0, 1 - z / 6), 24, 5000, 12),
    "SM_Akad_Efeu_Himmelsturm": efeu_turm(lambda z: 10.05 + 3.1 * max(0, 1 - z / 16), 66, 20000, 13), "SM_Akad_Efeu_Krummturm": efeu_turm(lambda z: 4.25 + 1.2 * max(0, 1 - z / 8), 24, 6000, 14),
    "SM_Akad_Efeu_Kuppelturm": efeu_turm(lambda z: 8.55 + 1.2 * max(0, 1 - z / 8), 26, 9000, 15),
    "SM_Akad_Efeu_Terrasse_A": efeu_mauer(20, 0, 22, 8000, 16), "SM_Akad_Efeu_Terrasse_B": efeu_mauer(20, 0, 22, 6500, 17, unten=0.6, oben=0.4),
    "SM_Akad_Efeu_Bastion_A": efeu_mauer(20, -6, 22, 9500, 18, pfeiler=P), "SM_Akad_Efeu_Bastion_B": efeu_mauer(20, -6, 22, 8000, 19, pfeiler=P, unten=0.7, oben=0.5),
    "SM_Akad_Efeu_Viadukt": efeu_viadukt, "SM_Akad_Efeu_Uferweg": efeu_uferweg, "SM_Akad_Banner_Gross": banner, "SM_Akad_Wimpel": wimpel, "SM_Akad_Lichter": lichter, "SM_Akad_Voegel": voegel,
    "SM_Akad_Brocken_A": brocken(0), "SM_Akad_Brocken_B": brocken(1), "SM_Akad_Brocken_C": brocken(2), "SM_Akad_Fernberge": fernberge,
}

if __name__ == "__main__":
    ab.main(TEILE)
