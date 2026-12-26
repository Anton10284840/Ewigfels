"""
Innenräume der Akademie für M102 und M103: achteckige Große Halle, Runentreppe, Turmzimmer, Runenkunde, Duellsaal.
Ein Baukasten für alles: acht Wandfelder um eine Mitte, Sternengewölbe darüber. Kleiner skaliert wird daraus ein Turmzimmer.
Eigene Arbeit, keine Fremdteile.

  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/schule_bauteile.py -- <Zielordner> [Teil,Teil]

Meter, Z oben. Wände stehen bei y = 0 und zeigen nach -Y (im Spiel +Y). Holz und Stoff aus dem Baukasten des Prologs (UV in Metern),
Mauerwerk und Maßwerk aus dem der Akademie. Import und Materialien: Scripts/Python/build_schule.py
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import akademie_bauteile as ab  # noqa: E402
import prolog_bauteile as pb  # noqa: E402
from prolog_bauteile import Teil, lage, rausch, ton  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["."]
T2 = 2 * math.pi
A = 10.0                              # Mitte bis Wand
B = 2 * A * math.tan(math.pi / 8)     # Breite eines Wandfelds
WAND, SCHEITEL = 8.0, 13.5            # Kämpfer und Gewölbescheitel
# Mauerwerk heißt hier anders als im Hof: innen trocken, ohne Moos (build_schule.py)
STEINE = {"Stein": "Mauer", "Zier": "Werkstein", "Moertel": "Fuge", "Eisen": "Eisen"}

# Runen als Striche auf einem Raster 2 x 3
RUNEN = [
    [((1, 0), (1, 3)), ((1, 3), (2, 2)), ((1, 1.5), (0, 2.5))],
    [((0, 0), (1, 3)), ((1, 3), (2, 0)), ((0.35, 1), (1.65, 1))],
    [((0, 0), (0, 3)), ((0, 3), (2, 1.5)), ((2, 1.5), (0, 0.6))],
    [((1, 0), (1, 3)), ((0, 2), (1, 3)), ((2, 2), (1, 3)), ((0, 0.5), (2, 0.5))],
    [((0, 3), (2, 0)), ((0, 0), (2, 3))],
    [((0, 0), (0, 3)), ((2, 0), (2, 3)), ((0, 2), (2, 1))],
    [((0, 1.5), (1, 3)), ((1, 3), (2, 1.5)), ((2, 1.5), (1, 0)), ((1, 0), (0, 1.5))],
    [((0, 3), (2, 3)), ((1, 3), (1, 0)), ((1, 1.6), (2, 0.8))],
]


def rune(t, i, mx=Matrix.Identity(4), hoch=0.6, strich=0.05, dick=0.012, mat="Messing"):
    """Rune flach in der XY-Ebene, Mitte im Ursprung."""
    s = hoch / 3
    o = Teil()
    for a, b in RUNEN[i % 8]:
        p, q = (Vector(((k[0] - 1) * s, (k[1] - 1.5) * s, dick / 2)) for k in (a, b))
        o.bohle(p, q, strich, dick, mat, r=dick * 0.3, wetter=0.1, hell=0.5)
    t.dazu(o, mx)


def polar(r, w, z=0.0):
    return Vector((r * math.cos(w), r * math.sin(w), z))


def ring(t, r, dick, z=0.0, mat="Messing", mx=Matrix.Identity(3), n=72, segs=10):
    t.rohr([mx @ Vector((r * math.cos(T2 * i / n), r * math.sin(T2 * i / n), z)) for i in range(n + 1)], dick, mat, segs)


def platte(t, ecken, z, fase=0.012, tief=0.03, mat="Fliese"):
    """Steinplatte mit gebrochener Kante; ecken gegen den Uhrzeigersinn."""
    m = sum((Vector(e) for e in ecken), Vector((0, 0))) / len(ecken)
    innen = [Vector(e) + (m - Vector(e)).normalized() * fase * 1.5 for e in ecken]
    n, dz = len(ecken), pb.rng.uniform(-0.003, 0.003)
    v = [(p.x, p.y, z + dz) for p in innen] + [(e[0], e[1], z - fase) for e in ecken] + [(e[0], e[1], z - tief) for e in ecken]
    f = [list(range(n))] + [[k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n] for k in (0, 1) for i in range(n)]
    c, zufall = ton(), pb.rng.random()
    farben = [(c[0], 0.0, zufall)] * n + [(c[0], 0.8, zufall)] * (2 * n)
    t.netz(v, f, [[(v[i][0], v[i][1]) for i in q] for q in f], mat, farben)


# ---------- Raum ----------

def innen(x, z, w, spring, z0):
    """Liegt der Punkt in einem Spitzbogenfenster (k = 1)?"""
    if z < z0 or abs(x) > w / 2:
        return False
    return z <= spring or math.hypot(abs(x) + w / 2, z - spring) < w


def buntglas(t, w, spring, z0, y):
    """Rauten in Blei: Berge, Nachthimmel, zwei Monde, roter Rand."""
    gross = 0.17
    for j in range(-1, int((spring + w - z0) / gross) + 2):
        for i in range(-int(w / gross) - 2, int(w / gross) + 3):
            cx, cz = i * gross + (j % 2) * gross / 2, z0 + j * gross * 0.86 + 0.06
            h = gross * 0.49
            ecken = [(cx, cz - h * 1.6), (cx + h * 0.98, cz), (cx, cz + h * 1.6), (cx - h * 0.98, cz)]
            if not all(innen(x * 1.0, z, w - 0.04, spring, z0) for x, z in ecken):
                continue
            hoehe = (cz - z0) / (spring + w * 0.8 - z0)
            berg = 0.24 + 0.16 * abs(math.sin(cx * 2.6 + 0.7)) + 0.05 * math.sin(cx * 9)
            if math.hypot(cx - 0.38, cz - spring - 0.35) < 0.36 or math.hypot(cx + 0.62, cz - spring + 0.75) < 0.23:
                mat = "BuntGold"
            elif w / 2 - abs(cx) < 0.2 or cz - z0 < 0.2:
                mat = "BuntRot" if (i + j) % 3 else "BuntGold"
            elif hoehe < berg - 0.12:
                mat = "BuntGruen"
            elif hoehe < berg:
                mat = "BuntTuerkis"
            else:
                mat = "BuntBlau" if pb.rng.random() < 0.85 else "BuntTuerkis"
            t.netz([(x, y, z) for x, z in ecken], [[0, 1, 2, 3]], [[(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]], mat, (pb.rng.random(), 0, pb.rng.random()))


def eckdienst(t):
    """Halbrunder Dienst in der Raumecke, trägt die Gewölberippe. Steht am linken Rand, so hat jede Ecke genau einen."""
    x, y = -B / 2, -0.05
    t.dreh([(0, 0), (0.42, 0), (0.42, 0.3), (0.36, 0.36), (0.38, 0.42), (0.3, 0.5), (0.24, 0.54), (0.24, 7.0), (0.29, 7.03), (0.29, 7.1), (0.25, 7.14), (0.3, 7.4), (0.42, 7.72), (0.46, 7.76), (0.46, WAND), (0, WAND)],
           (x, y, 0), "Werkstein", 28)
    for q in range(12):   # Blattkranz am Kapitell
        a = T2 * q / 12
        d = polar(1, a)
        t.gitter([[Vector((x, y, 7.16 + 0.52 * v)) + d * (0.27 + 0.19 * v ** 2 + 0.03 * math.sin(v * 3)) + polar(1, a + math.pi / 2) * s * 0.07 * math.sin(math.pi * min(v + 0.12, 1)) for s in (-1, 0, 1)] for v in np.linspace(0, 1, 7)], "Werkstein")


def wand(art):
    """Wandfeld 8,28 x 8 m. art: fenster, portal, blind."""
    m, roh = Teil(), ab.Teil()
    # Kern und Quader getrennt schneiden: überlappende Körper verschluckt der Boolean
    mauer = (ab.kern(-B / 2, B / 2, 0, WAND, 0.12, 0.5), ab.quader_wand(-B / 2, B / 2, 0, WAND, row=0.44, depth=0.2))
    if art == "fenster":
        schmuck = ab.Teil()
        schnitt = ab.fenster(schmuck, 0.0, 2.5, 2.6, 4.9, glas="Moertel")
        for t in mauer:
            roh.join(t.cut(schnitt))
        roh.join(schmuck)
        buntglas(m, 2.6, 4.9, 2.5, 0.255)
    elif art == "portal":
        weg = ab.bogen(2.8, 2.6, 1.0, 12, 0.0)
        for t in mauer:
            roh.join(t.cut(ab.prisma(weg, -0.6, 0.34)))
        roh.sweep(weg, ab.profil(0.42, 0.3), "Zier", stones=3)
        for s in (-1, 1):   # zwei Türflügel aus Bohlen, oben dem Bogen nach
            x = 0.0
            while x < 1.4 - 0.02:
                b = min(pb.rng.uniform(0.17, 0.24), 1.4 - x)
                mitte = x + b / 2
                oben = 2.6 + math.sqrt(max(2.8 ** 2 - (mitte + b / 2 + 1.4) ** 2, 0.02))
                m.quader(min(s * (x + 0.004), s * (x + b - 0.004)), max(s * (x + 0.004), s * (x + b - 0.004)), 0.2, 0.28, 0.01, oben, "Balken", r=0.008)
                x += b
            for z in (0.55, 1.7, 2.75):   # Bänder mit Ranken
                m.quader(min(s * 0.15, s * 1.36), max(s * 0.15, s * 1.36), 0.18, 0.2, z - 0.035, z + 0.035, "Eisen", r=0.006)
                for d in (-1, 1):
                    m.rohr([(s * (0.62 - 0.32 * q), 0.19, z + d * (0.05 + 0.2 * math.sin(q * 2.4))) for q in np.linspace(0, 1, 12)], 0.013, "Eisen", 8, 0.006)
                for k in range(5):
                    m.dreh([(0, 0.02), (0.018, 0.012), (0.024, 0), (0, 0)][::-1], (s * (0.3 + 0.24 * k), 0.18, z), "Eisen", 12, Matrix.Rotation(math.pi / 2, 3, "X"))
            ring(m, 0.09, 0.014, mat="Messing", mx=Matrix.Rotation(math.pi / 2, 3, "X"), n=28)
        rune(m, 6, lage(0, -0.31, 5.75) @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.8, 0.07, 0.03, "Messing")
    else:
        for t in mauer:
            roh.join(t)
        for cx in (-2.4, 0, 2.4):   # Blendbögen
            roh.sweep(ab.bogen(1.9, 4.4, 1.0, 10, 2.0, cx), ab.profil(0.2, 0.12), "Zier", stones=3)
    ab.gesims(roh, -B / 2, B / 2, WAND - 0.3, h=0.3, d=0.22)
    if art == "fenster":
        ab.gesims(roh, -B / 2, B / 2, 1.95, h=0.18, d=0.12)
    if art == "portal":
        for s in (-1, 1):
            o = Teil()
            pb.vertaefelung(o, -1.0, 1.05, 1.75)
            m.dazu(o, lage(s * 3.02, 0, 0))
    else:
        pb.vertaefelung(m, -B / 2 + 0.3, B / 2 - 0.3, 1.75)
    eckdienst(m)
    return [roh, m]


def stern(t, p, n, r, mat="Blattgold"):
    """Flacher Stern mit acht Zacken an der Decke."""
    n = n.normalized()
    u = n.orthogonal().normalized()
    v = n.cross(u)
    a0 = pb.rng.random() * T2
    vs = [p] + [p + (u * math.cos(a0 + T2 * i / 16) + v * math.sin(a0 + T2 * i / 16)) * (r if i % 2 == 0 else r * 0.36) for i in range(16)]
    fs = [[0, 1 + i, 1 + (i + 1) % 16] for i in range(16)]
    t.netz(vs, fs, [[(0, 0), (0.1, 0), (0.1, 0.1)]] * 16, mat, ton())


def gewoelbe():
    """Ein Achtel des Sternengewölbes: Rippe an der linken Kante, dunkelblaue Kappe mit goldenen Sternen."""
    t = Teil()

    def punkt(s, v):
        h = (SCHEITEL - WAND) * math.sqrt(max(1 - (1 - v) ** 2.2, 0))
        bauch = 0.55 * (1 - s * s) * 4 * v * (1 - v)
        return Vector((s * B / 2 * (1 - v), -v * A, WAND + h + bauch))
    ni, nj = 24, 44
    pts = [[punkt(-1 + 2 * i / ni, (j / nj) ** 1.35) for i in range(ni + 1)][::-1] for j in range(nj + 1)]
    t.gitter(pts, "Himmelputz", uv=lambda i, j: (pts[j][min(i, ni)].x, j * 0.25), farbe=(0.5, 0, 0.5))
    for _ in range(95):
        v, s = pb.rng.random() ** 1.5 * 0.86 + 0.03, pb.rng.uniform(-0.86, 0.86)
        p = punkt(s, v)
        n = (punkt(s + 0.02, v) - p).cross(punkt(s, v + 0.01) - p)
        n = n if n.z < 0 else -n
        gross = pb.rng.random()
        stern(t, p + n.normalized() * 0.012, n, 0.035 + 0.14 * gross ** 5)
    rippe = [punkt(-1, (k / 40) ** 1.35) for k in range(41)]
    t.rohr([p - Vector((0, 0, 0.05)) for p in rippe], 0.17, "Werkstein", 12)
    t.rohr([p - Vector((0, 0, 0.2)) for p in rippe], 0.075, "Werkstein", 10)
    aussen = [[p + Vector((0, 0, 0.45)) for p in reihe[::-1]] for reihe in pts[::4]]   # Rückseite, damit kein Tageslicht durchkommt
    t.gitter(aussen, "Dunkel")
    t.bohle((-B / 2, -0.06, WAND + 0.06), (B / 2, -0.06, WAND + 0.06), 0.3, 0.22, "Werkstein", r=0.03)
    return t


def schlussstein():
    """Scheitelstein mit Stern, Aufhängung der Lichtkrone."""
    t = Teil()
    z = SCHEITEL
    t.dreh([(0, z - 0.5), (0.2, z - 0.48), (0.3, z - 0.4), (0.55, z - 0.34), (0.62, z - 0.24), (0.56, z - 0.16), (0.66, z - 0.05), (0.66, z + 0.1), (0, z + 0.1)], mat="Werkstein", segs=48)
    for i in range(8):
        stern(t, Vector((0.43 * math.cos(T2 * i / 8), 0.43 * math.sin(T2 * i / 8), z - 0.375)), Vector((0, 0, -1)), 0.09)
    for a in (0.0, 1.0):
        t.rohr([(0.03 * math.cos(q * 9 + a * math.pi), 0.03 * math.sin(q * 9 + a * math.pi), z - 0.45 - 4.6 * q / 10) for q in np.linspace(0, 10, 160)], 0.016, "Messing", 8)
    return t


def boden():
    """Achteckiger Plattenboden mit Runenkreis aus Messing."""
    t = Teil()
    grenze = lambda w: (A + 0.35) / math.cos((w + math.pi / 8) % (math.pi / 4) - math.pi / 8)
    radien = [0.0, 0.95, 1.9, 2.75, 3.45, 4.4, 5.3, 6.2, 7.1, 8.0, 9.0, None]
    g = 0.004
    for k in range(len(radien) - 1):
        r0, r1 = radien[k], radien[k + 1]
        n = 8 if k == 0 else 16 if k < 3 else 32 if k < 5 else 40 if k < 8 else 48
        if k == 3:   # Runenband: dunkler Stein
            n = 48
        for i in range(n):
            a, b = T2 * i / n + (math.pi / n if k % 2 and k < 10 else 0), T2 * (i + 1) / n + (math.pi / n if k % 2 and k < 10 else 0)
            m = max((r0 + (r1 or A)) / 2, 0.3)
            da = g / m
            aussen = [polar(r1 or grenze(w), w) for w in np.linspace(a + da, b - da, 4)]
            innen_ = [polar(r0 + g, w) for w in np.linspace(b - da, a + da, 4)] if r0 else [Vector((0.003 * math.cos((a + b) / 2), 0.003 * math.sin((a + b) / 2), 0))]
            platte(t, [(p.x, p.y) for p in aussen + innen_], 0.0, mat="FlieseDunkel" if k in (3, 0) or (k == 7 and i % 5 == 0) else "Fliese")
    for r in (2.75, 3.45, 9.0):
        t.gitter([[polar(r + d, T2 * i / 160, 0.005) for i in range(161)] for d in (0.02, -0.02)], "Messing")
    for i in range(16):
        rune(t, i * 3 + i // 8, Matrix.Rotation(T2 * i / 16, 4, "Z") @ lage(3.1, 0, 0.001, -math.pi / 2), 0.42, 0.04, 0.008)
    for i in range(8):   # Stern in der Mitte
        w = T2 * i / 8
        p = [polar(0.0, 0), polar(0.38, w - math.pi / 8), polar(1.75 if i % 2 == 0 else 1.2, w), polar(0.38, w + math.pi / 8)]
        t.netz([(q.x, q.y, 0.006) for q in p], [[0, 1, 2], [0, 2, 3]], [[(0, 0), (0.2, 0), (0.2, 0.4)]] * 2, "Messing", ton())
    t.netz([(x, y, -0.04) for x, y in ((-12, -12), (12, -12), (12, 12), (-12, 12))], [[0, 1, 2, 3]], [[(0, 0), (1, 0), (1, 1), (0, 1)]], "Dunkel", (0.5, 0, 0.5))
    return t


def decke():
    """Kassettendecke aus Balken, 8,28 x 8,28 m, Unterkante der Balken z = 0."""
    t = Teil()
    h = B / 2
    for k in range(5):
        q = -h + 0.14 + (B - 0.28) * k / 4
        t.bohle((q, -h, 0.17), (q, h, 0.17), 0.28, 0.34, "Balken", r=0.03)
        t.bohle((-h, q, 0.2), (h, q, 0.2), 0.2, 0.26, "Balken", r=0.025)
    feld = (B - 0.28) / 4
    for i in range(4):
        for j in range(4):
            x, y = -h + 0.14 + feld * (i + 0.5), -h + 0.14 + feld * (j + 0.5)
            t.netz([(x + dx * feld / 2, y + dy * feld / 2, 0.3) for dx, dy in ((-1, 1), (1, 1), (1, -1), (-1, -1))], [[0, 1, 2, 3]], [[(0, 0), (1, 0), (1, 1), (0, 1)]], "Himmelputz", (0.5, 0, 0.5))
            stern(t, Vector((x, y, 0.29)), Vector((0, 0, -1)), 0.34 if (i + j) % 2 else 0.2)
    t.netz([(x, y, 0.42) for x, y in ((-h, -h), (h, -h), (h, h), (-h, h))], [[0, 1, 2, 3]], [[(0, 0), (1, 0), (1, 1), (0, 1)]], "Dunkel", (0.5, 0, 0.5))
    return t


def speisestein():
    """Säule mit Bronzeschale in der Hallenmitte: Hier wird der Tischzauber gezeichnet. 1,05 m."""
    t = Teil()
    t.dreh([(0, 0), (0.42, 0), (0.42, 0.1), (0.36, 0.14), (0.38, 0.18), (0.26, 0.26), (0.19, 0.34), (0.17, 0.62), (0.2, 0.68), (0.19, 0.72), (0.27, 0.8), (0.27, 0.84), (0, 0.84)], mat="Werkstein", segs=48)
    t.dreh([(0, 0.84), (0.14, 0.84), (0.16, 0.87), (0.34, 0.95), (0.42, 1.04), (0.43, 1.05), (0.415, 1.05), (0.33, 0.965), (0, 0.91)], mat="Bronze", segs=64)
    ring(t, 0.425, 0.012, 1.05, "Messing", n=64, segs=8)
    for i in range(8):
        w = T2 * i / 8
        rune(t, i, Matrix.Translation(polar(0.185, w, 0.48)) @ Matrix.Rotation(w + math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.15, 0.016, 0.012, "Runenlicht")
    return t


# ---------- Lichtkrone: drei Ringe, die sich im Spiel einzeln drehen ----------

def krone(i):
    t = Teil()
    r = (2.3, 1.75, 1.2)[i]
    ring(t, r, 0.045)
    ring(t, r, 0.018, 0.07)
    ring(t, r, 0.018, -0.07)
    n = (12, 9, 6)[i]
    for k in range(n):
        w = T2 * k / n
        p = polar(r, w)
        rune(t, k * 3 + i, Matrix.Translation(p + polar(0.05, w)) @ Matrix.Rotation(w + math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.2, 0.022, 0.012, "Runenlicht")
        o = Teil()   # Tropfen aus Bergkristall in einer Fassung
        o.dreh([(0, 0.02), (0.05, 0.0), (0.06, -0.05), (0.035, -0.07), (0, -0.07)][::-1], mat="Messing", segs=16)
        o.dreh([(0, -0.34), (0.03, -0.28), (0.055, -0.17), (0.045, -0.09), (0.02, -0.06), (0, -0.06)], mat="Kristall", segs=6)
        t.dazu(o, Matrix.Translation(p + Vector((0, 0, -0.05))))
    return t


def kronenkern():
    t = Teil()
    t.dreh([(0, -0.55), (0.14, -0.42), (0.3, -0.12), (0.3, 0.12), (0.14, 0.42), (0, 0.55)], mat="Kristall", segs=8)
    t.dreh([(0, 0.5), (0.09, 0.5), (0.12, 0.56), (0.05, 0.64), (0.05, 0.9), (0, 0.9)], mat="Messing", segs=24)
    return t


# ---------- Tafeln: ein Viertelkreis um die Mitte ----------

TISCH_W = math.radians(66)


def bogenbohlen(t, r, breite, z, dicke, w0, w1, n, mat="Holz"):
    for k in range(n):
        a, b = w0 + (w1 - w0) * k / n, w0 + (w1 - w0) * (k + 1) / n
        rr = r / math.cos((b - a) / 2) ** 0.5
        t.bohle(polar(rr, a + 0.0008, z), polar(rr, b - 0.0008, z), breite, dicke, mat, r=0.01)


def tafel():
    """Gebogene Tafel, Mitte bei Radius 5,6, Höhe 0,78."""
    t = Teil()
    w = TISCH_W / 2
    for d in (-0.375, -0.125, 0.125, 0.375):
        bogenbohlen(t, 5.6 + d, 0.246, 0.755, 0.05, -w, w, 5)
    for s in (-1, 1):
        t.bohle(polar(5.08, s * w, 0.755), polar(6.12, s * w, 0.755), 0.11, 0.056, "Holz", r=0.012)
    for k in range(4):
        a = -w * 0.86 + 2 * w * 0.86 * k / 3
        o = Teil()
        for s in (-1, 1):
            o.dreh([(0.075, 0.0), (0.085, 0.03), (0.06, 0.07), (0.045, 0.12), (0.075, 0.24), (0.082, 0.32), (0.05, 0.44), (0.045, 0.5), (0.065, 0.55), (0.065, 0.65)], (s * 0.3, 0, 0.06), "Holz", 20)
            o.quader(s * 0.3 - 0.12, s * 0.3 + 0.12, -0.05, 0.05, 0, 0.07, "Holz", r=0.015)
        o.quader(-0.45, 0.45, -0.045, 0.045, 0.66, 0.73, "Holz", r=0.012)
        o.quader(-0.3, 0.3, -0.03, 0.03, 0.2, 0.28, "Holz", r=0.01)
        t.dazu(o, Matrix.Translation(polar(5.6, a)) @ Matrix.Rotation(a, 4, "Z"))
    return t


def bank(r):
    t = Teil()
    w = TISCH_W / 2 * (0.94 if r > 5 else 0.92)
    for d in (-0.09, 0.09):
        bogenbohlen(t, r + d, 0.172, 0.44, 0.045, -w, w, 5)
    for k in range(4):
        a = -w * 0.88 + 2 * w * 0.88 * k / 3
        o = Teil()
        for s in (-1, 1):
            o.bohle((s * 0.1, 0, 0.42), (s * 0.17, 0, 0.0), 0.07, 0.05, "Holz", oben=Vector((0, 1, 0)))
        o.quader(-0.13, 0.13, -0.03, 0.03, 0.16, 0.21, "Holz", r=0.008)
        t.dazu(o, Matrix.Translation(polar(r, a)) @ Matrix.Rotation(a, 4, "Z"))
    return t


def laeufer(turm):
    """Tischläufer in der Farbe des Turms, hängt an beiden Enden über."""
    t = Teil()
    w, n = TISCH_W / 2, 90
    pts = []
    for i in range(n + 13):
        k = i - 6
        a = -w + 2 * w * min(max(k, 0), n) / n
        ueber = max(-k, k - n, 0)
        zz = 0.786 - ueber * 0.06
        q = a + math.copysign(0.008 * min(ueber, 1), k) if ueber else a
        pts.append([polar(5.6 + d + 0.01 * rausch((i * 0.2, d, 1)) * min(ueber, 3), q, zz + 0.003 * rausch((i * 0.15, d * 5, 4))) for d in np.linspace(-0.2, 0.2, 9)])
    t.gitter([list(p) for p in zip(*pts)], "Stoff" + turm)
    for d in (-0.18, 0.18):
        t.gitter([[Vector(p[0 if d < 0 else -1]) + (Vector(p[4]) - Vector(p[0 if d < 0 else -1])) * q + Vector((0, 0, 0.003)) for p in pts] for q in (0.04, 0.13)], "Goldborte")
    return t


def krug(t, x, y, z, s=1.0, mat="Keramik"):
    o = Teil()
    o.dreh([(0, 0), (0.05, 0), (0.075, 0.03), (0.085, 0.09), (0.065, 0.16), (0.045, 0.2), (0.055, 0.235), (0.048, 0.235), (0.038, 0.2), (0, 0.15)], mat=mat, segs=28)
    o.rohr([(-0.05, 0, 0.2), (-0.11, 0, 0.19), (-0.125, 0, 0.13), (-0.08, 0, 0.07)], 0.009, mat, 10)
    t.dazu(o, lage(x, y, z, pb.rng.random() * T2, s=s))


def becher(t, x, y, z):
    t.dreh([(0, 0), (0.035, 0), (0.036, 0.008), (0.012, 0.02), (0.01, 0.06), (0.03, 0.08), (0.04, 0.12), (0.038, 0.155), (0.034, 0.155), (0.034, 0.12), (0, 0.09)], (x, y, z), "Messing", 24)


def teller(t, x, y, z, r=0.13, mat="Keramik"):
    t.dreh([(0, 0), (r * 0.55, 0), (r * 0.6, 0.008), (r, 0.022), (r * 1.01, 0.027), (r * 0.97, 0.027), (r * 0.62, 0.013), (0, 0.012)], (x, y, z), mat, 36)


def schnecke(t, x, y, z, s=1.0):
    """Rosinenschnecke."""
    pts = [(x + s * (0.012 + 0.0072 * q) * math.cos(q), y + s * (0.012 + 0.0072 * q) * math.sin(q), z + s * (0.03 - 0.0008 * q)) for q in np.linspace(0, 15, 60)]
    t.rohr(pts, 0.02 * s, "Gebaeck", 10, 0.026 * s, farbe=(0.55, 0.5, pb.rng.random()))
    for _ in range(6):
        q, r = pb.rng.random() * T2, pb.rng.uniform(0.02, 0.09) * s
        t.dreh([(0, 0), (0.008, 0.003), (0.006, 0.01), (0, 0.012)], (x + r * math.cos(q), y + r * math.sin(q), z + 0.044 * s), "Rosine", 8)


def brot(t, x, y, z, dreh, l=0.3):
    o = Teil()
    o.dreh([(0, -l / 2), (l * 0.12, -l * 0.46), (l * 0.21, -l * 0.3), (l * 0.24, 0), (l * 0.21, l * 0.3), (l * 0.12, l * 0.46), (0, l / 2)], (0, 0, l * 0.17), "Gebaeck", 24, Matrix.Rotation(math.pi / 2, 3, "X"), eier=0.12)
    for k in (-1, 0, 1):
        o.bohle((-l * 0.12, k * l * 0.2 - 0.02, l * 0.405), (l * 0.12, k * l * 0.2 + 0.02, l * 0.405), 0.018, 0.012, "Putzweiss", r=0.004)
    t.dazu(o, lage(x, y, z, dreh))


def obst(t, x, y, z, r=0.04, mat="Apfel"):
    t.dreh([(0, 0.004), (r * 0.5, 0), (r * 0.95, r * 0.55), (r, r), (r * 0.8, r * 1.6), (r * 0.35, r * 1.82), (0, r * 1.62)], (x, y, z), mat, 20, eier=0.06)
    t.rohr([(x, y, z + r * 1.6), (x + 0.004, y, z + r * 2.2)], 0.0022, "Rinde", 6)


def gedeck():
    """Fertig gedeckte Tafel: Teller, Becher, Kerzen, Brot, Obst, Krüge."""
    t = Teil()
    w, z = TISCH_W / 2 * 0.92, 0.782
    for k in range(8):
        a = -w + 2 * w * k / 7
        for r in (5.32, 5.88):
            p = polar(r, a + pb.rng.uniform(-0.006, 0.006))
            teller(t, p.x, p.y, z)
            q = polar(r + (0.12 if r < 5.6 else -0.12), a + 0.035)
            becher(t, q.x, q.y, z)
            for d, l in ((-0.03, 0.18), (0.03, 0.17)):
                e = polar(r - 0.08, a + d)
                f = polar(r - 0.08 + l, a + d)
                t.bohle(e + Vector((0, 0, z + 0.004)), f + Vector((0, 0, z + 0.004)), 0.014, 0.004, "Messing", r=0.001, wetter=0.1)
    for k in range(7):
        a = -w * 0.86 + 2 * w * 0.86 * k / 6
        p = polar(5.6, a)
        zz = z + 0.008
        if k % 3 == 0:
            t.dreh([(0, 0), (0.09, 0), (0.095, 0.01), (0.03, 0.03), (0.022, 0.1), (0.035, 0.13), (0.03, 0.15), (0, 0.15)], (p.x, p.y, zz), "Messing", 28)
            for s in (-1, 1):
                e = p + polar(0.13, a + math.pi / 2) * s
                t.rohr([p + Vector((0, 0, zz + 0.1)), p + (e - p) * 0.6 + Vector((0, 0, zz + 0.08)), e + Vector((0, 0, zz + 0.13))], 0.008, "Messing", 8)
                pb.kerze(t, e.x, e.y, zz + 0.13, pb.rng.uniform(0.1, 0.17))
            pb.kerze(t, p.x, p.y, zz + 0.15, 0.2)
        elif k % 3 == 1:
            teller(t, p.x, p.y, zz, 0.2, "Holz")
            brot(t, p.x, p.y, zz + 0.015, pb.rng.random() * T2)
            krug(t, p.x + 0.2 * math.cos(a + 1.2), p.y + 0.2 * math.sin(a + 1.2), zz)
        else:
            t.dreh([(0, 0), (0.06, 0), (0.05, 0.03), (0.12, 0.07), (0.17, 0.12), (0.165, 0.125), (0.11, 0.08), (0, 0.06)], (p.x, p.y, zz), "Messing", 32)
            for i in range(9):
                q = T2 * i / 6
                obst(t, p.x + (0.09 if i < 6 else 0.035) * math.cos(q), p.y + (0.09 if i < 6 else 0.035) * math.sin(q), zz + (0.07 if i < 6 else 0.125), mat="Apfel" if i % 3 else "Birne")
    return t


def schwebeteller(art):
    """Platte für den Speisefluss."""
    t = Teil()
    teller(t, 0, 0, 0, 0.27, "Messing")
    if art == 0:   # Schneckenpyramide
        for i in range(6):
            schnecke(t, 0.14 * math.cos(T2 * i / 6), 0.14 * math.sin(T2 * i / 6), 0.02, 0.62)
        for i in range(3):
            schnecke(t, 0.07 * math.cos(T2 * i / 3), 0.07 * math.sin(T2 * i / 3), 0.055, 0.62)
    elif art == 1:   # Pastete mit Gitter
        t.dreh([(0, 0.015), (0.16, 0.015), (0.19, 0.09), (0.2, 0.1), (0.185, 0.115), (0.16, 0.105), (0.08, 0.125), (0, 0.13)], mat="Gebaeck", segs=40, eier=0.03)
        for i in range(-3, 4):
            l = math.sqrt(0.17 ** 2 - (i * 0.05) ** 2)
            t.bohle((-l, i * 0.05, 0.125), (l, i * 0.05, 0.125), 0.02, 0.012, "Gebaeck", r=0.004, hell=0.75)
            t.bohle((i * 0.05, -l, 0.131), (i * 0.05, l, 0.131), 0.02, 0.012, "Gebaeck", r=0.004, hell=0.75)
    else:   # Obstberg
        for i in range(17):
            q, lagen = i * 2.4, 0 if i < 10 else 1 if i < 15 else 2
            r = (0.16, 0.085, 0.02)[lagen]
            obst(t, r * math.cos(q), r * math.sin(q), 0.02 + 0.06 * lagen, pb.rng.uniform(0.037, 0.048), ("Apfel", "Birne", "Pflaume")[i % 3])
    return t


# ---------- Türme: Banner, Glocke ----------

def zeichen(t, turm, mx):
    """Wappen in Gold: Flamme, Mond über Buch, Windspirale, Blatt. XY-Ebene, etwa 0,8 m."""
    o = Teil()
    g = lambda p, r=0.022: o.rohr([(x, y, 0.012) for x, y in p], r, "Goldborte", 8)
    q = np.linspace(0, 1, 26)
    if turm == "Aschenhain":
        for s in (-1, 1):
            g([(s * (0.3 * math.sin(math.pi * k ** 0.75) * (1 - 0.35 * k)), -0.38 + 0.82 * k) for k in q])
            g([(s * 0.13 * math.sin(math.pi * k ** 0.8), -0.36 + 0.46 * k) for k in q], 0.017)
        g([(-0.36, -0.44), (0.36, -0.44)])
    elif turm == "Silberquell":
        g([(0.24 * math.cos(a), 0.16 + 0.24 * math.sin(a)) for a in np.linspace(0.6, T2 - 0.6, 30)])
        g([(0.1 + 0.17 * math.cos(a), 0.16 + 0.17 * math.sin(a)) for a in np.linspace(0.95, T2 - 0.95, 26)])
        for s in (-1, 1):
            g([(s * 0.36 * k, -0.4 + 0.1 * math.sin(math.pi * k)) for k in q])
            g([(s * 0.36, -0.4), (s * 0.36, -0.2)])
            g([(s * 0.36 * k, -0.2 + 0.1 * math.sin(math.pi * k)) for k in q])
        g([(0, -0.4), (0, -0.2)])
    elif turm == "Sturmkamm":
        for y, l, r in ((0.2, 0.42, 0.15), (0.0, 0.36, 0.11), (-0.22, 0.4, 0.13)):
            s = -1 if y == 0 else 1
            g([(s * (-0.4 + (l + 0.25) * k), y + 0.03 * math.sin(k * 5)) for k in q])
            g([(s * (l - 0.15 + r * (1 - 0.45 * k) * math.sin(k * 5.2)), y + r - r * (1 - 0.35 * k) * math.cos(k * 5.2)) for k in q])
    else:
        for s in (-1, 1):
            g([(s * 0.28 * math.sin(math.pi * k), -0.3 + 0.74 * k) for k in q])
            for k in (0.25, 0.45, 0.65):
                g([(0, -0.3 + 0.74 * k), (s * 0.22 * math.sin(math.pi * (k + 0.1)), -0.3 + 0.74 * (k + 0.14))], 0.013)
        g([(0.05, -0.5), (0, -0.3), (0, 0.42)])
    t.dazu(o, mx)


def banner(turm):
    """Langes Turmbanner an einer Messingstange, 1,3 x 4 m, Aufhängung z = 0, zeigt nach -Y."""
    t = Teil()
    b, h, seed = 0.65, 4.0, pb.rng.random() * 50
    tief = lambda x, z: -0.1 - 0.05 * math.sin(x * 9 + seed) * min(-z / 1.2, 1) - 0.05 * rausch((x * 1.5, z * 0.7, seed))
    unten = lambda x: -h + 0.55 * abs(x) / b * -1 + 0.55
    pts = [[(x, tief(x, unten(x) * v), unten(x) * v) for x in np.linspace(-b, b, 27)] for v in np.linspace(1, 0, 70)]
    t.gitter(pts, "Stoff" + turm)
    for q0, q1 in ((0.03, 0.09), (0.97, 0.91)):
        t.gitter([[Vector(r[0]).lerp(Vector(r[-1]), q) * 1.0 + Vector((0, tief((q * 2 - 1) * b, r[0][2]) - Vector(r[0]).lerp(Vector(r[-1]), q).y - 0.006, 0)) for q in ((q0, q1) if q0 < q1 else (q1, q0))] for r in pts], "Goldborte")
    zeichen(t, turm, lage(0, -0.2, -1.6, s=1.05) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    t.rohr([(-0.8, -0.1, 0.02), (0.8, -0.1, 0.02)], 0.025, "Messing", 14)
    for s in (-1, 1):
        t.dreh([(0, -0.06), (0.05, -0.03), (0.055, 0.01), (0.02, 0.06), (0, 0.12)], (s * 0.8, -0.1, 0.02), "Messing", 18, Matrix.Rotation(s * math.pi / 2, 3, "Y"))
        t.rohr([(s * 0.6, 0.0, 0.1), (s * 0.6, -0.1, 0.1), (s * 0.6, -0.1, 0.04)], 0.014, "Eisen", 8)
    return t


def glocke():
    """Turmglocke in geschnitztem Rahmen, 1,5 m: die Hand auf die Glocke legen ist die Wahl."""
    t = Teil()
    for s in (-1, 1):
        t.bohle((s * 0.46, 0, 0), (s * 0.4, 0, 1.42), 0.11, 0.11, "Balken", oben=Vector((0, 1, 0)))
        t.quader(s * 0.46 - 0.07, s * 0.46 + 0.07, -0.32, 0.32, 0, 0.09, "Balken", r=0.02)
        for d in (-1, 1):
            t.bohle((s * 0.45, d * 0.28, 0.08), (s * 0.43, 0, 0.55), 0.06, 0.05, "Balken", oben=Vector((1, 0, 0)))
    t.quader(-0.58, 0.58, -0.075, 0.075, 1.4, 1.53, "Balken", r=0.03)
    t.dreh([(0, 1.36), (0.05, 1.36), (0.05, 1.41), (0, 1.41)], mat="Eisen", segs=16)
    t.dreh([(0.0, 0.72), (0.24, 0.72), (0.3, 0.66), (0.315, 0.665), (0.31, 0.72), (0.265, 0.8), (0.235, 0.95), (0.215, 1.1), (0.18, 1.22), (0.1, 1.28), (0.06, 1.3), (0.06, 1.36), (0, 1.36)], mat="Bronze", segs=48)
    for z, r in ((0.78, 0.277), (1.05, 0.224), (1.09, 0.219)):
        ring(t, r, 0.008, z, "Messing", n=48, segs=8)
    for i in range(10):
        w = T2 * i / 10
        rune(t, i, Matrix.Translation(polar(0.247, w, 0.92)) @ Matrix.Rotation(w + math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2 - 0.14, 4, "X"), 0.13, 0.014, 0.008, "Runenlicht")
    t.dreh([(0, 0.6), (0.03, 0.61), (0.04, 0.65), (0.02, 0.7), (0.012, 0.74), (0, 0.74)], mat="Eisen", segs=16)
    return t


# ---------- Runentreppe: Stufe 4,8 x 1,25 x 0,3 mit vier Platten ----------

def stufe():
    t = Teil()
    for x in (-2.4, 2.24):
        platte(t, [(x, -0.62), (x + 0.16, -0.62), (x + 0.16, 0.62), (x, 0.62)], 0.0, 0.012, 0.3, "Werkstein")
    t.quader(-2.4, 2.4, -0.66, -0.6, -0.06, 0.0, "Werkstein", r=0.015)
    x = -2.4
    while x < 2.38:
        l = min(pb.rng.uniform(0.5, 1.0), 2.4 - x)
        l = 2.4 - x if 2.4 - x - l < 0.3 else l
        t.quader(x + 0.004, x + l - 0.004, -0.62, -0.4, -0.3, -0.062, "Mauer", r=0.012)
        x += l
    t.quader(-2.38, 2.38, -0.5, 0.62, -0.3, -0.05, "Fuge", r=0.004)
    return t


def runenplatte():
    """1,1 x 1,2 m, Oberkante z = 0, vertieftes Feld für das Zeichen."""
    t = Teil()
    for x0, x1, y0, y1 in ((-0.545, 0.545, -0.595, -0.42), (-0.545, 0.545, 0.42, 0.595), (-0.545, -0.4, -0.415, 0.415), (0.4, 0.545, -0.415, 0.415)):
        platte(t, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0, 0.01, 0.06, "Werkstein")
    platte(t, [(-0.395, -0.41), (0.395, -0.41), (0.395, 0.41), (-0.395, 0.41)], -0.012, 0.01, 0.05, "FlieseDunkel")
    return t


def runenzeichen(i):
    t = Teil()
    rune(t, i, lage(0, 0, -0.011), 0.62, 0.075, 0.016, "Runenlicht")
    return t


def treppenwange():
    """Brüstung neben fünf Stufen (je 1,25 tief, 0,3 hoch), steigt nach +Y; Kugel mit Rune am Anfang."""
    t = Teil()
    l, h = 6.25, 1.5
    for k in range(15):
        y = 0.25 + (l - 0.3) * k / 15
        z = h * y / l
        t.dreh([(0.075, z - 0.35), (0.075, z + 0.1), (0.05, z + 0.14), (0.04, z + 0.22), (0.075, z + 0.38), (0.07, z + 0.47), (0.04, z + 0.6), (0.06, z + 0.66), (0.075, z + 0.7), (0.075, z + 0.78)], (0, y, 0), "Werkstein", 18)
    t.bohle((0, 0, 0.82), (0, l, h + 0.82), 0.26, 0.12, "Werkstein", r=0.03)
    t.bohle((0, 0, -0.02), (0, l, h - 0.02), 0.24, 0.14, "Werkstein", r=0.02)
    for y, z in ((-0.12, 0.0), (l + 0.12, h)):
        t.quader(-0.2, 0.2, y - 0.2, y + 0.2, z - 0.3, z + 1.1, "Werkstein", r=0.02)
        t.quader(-0.25, 0.25, y - 0.25, y + 0.25, z + 1.1, z + 1.2, "Werkstein", r=0.03)
        t.dreh([(0.09, 1.2), (0.06, 1.25), (0.17, 1.36), (0.2, 1.48), (0.16, 1.6), (0, 1.68)], (0, y, z), "Kristall", 8)
        for d in range(4):
            rune(t, d, Matrix.Translation((0, y, z + 0.6)) @ Matrix.Rotation(d * math.pi / 2, 4, "Z") @ Matrix.Translation((0, -0.2, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.4, 0.035, 0.012, "Messing")
    return t


def podest():
    """Treppenabsatz 8,28 x 3 m, Oberkante z = 0."""
    t = Teil()
    y = -1.5
    while y < 1.48:
        b = 0.75
        x = -B / 2
        while x < B / 2 - 0.02:
            l = min(pb.rng.uniform(0.7, 1.3), B / 2 - x)
            l = B / 2 - x if B / 2 - x - l < 0.4 else l
            platte(t, [(x + 0.004, y + 0.004), (x + l - 0.004, y + 0.004), (x + l - 0.004, y + b - 0.004), (x + 0.004, y + b - 0.004)], 0.0)
            x += l
        y += b
    ab_ = ab.quader_wand(-B / 2, B / 2, -1.9, -0.03, y=-1.46, row=0.42, depth=0.2)
    t.quader(-B / 2, B / 2, -1.35, 1.5, -0.4, -0.035, "Fuge", r=0.004)
    return [ab_, t]


# ---------- Turm: Kamin, Sessel, Regal, Kessel Klaus ----------

def polster(t, x0, x1, y0, y1, z0, z1, mat, bauch=0.03, achse=None):
    """Weiches Kissen: Quader als gerundete Kugelform."""
    n, m = 26, 17
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    h = Vector(((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2))
    s0 = pb.rng.random() * 40
    kante = lambda q, e: math.copysign(abs(q) ** e, q)
    pts = []
    for j in range(m):
        b = -math.pi / 2 + math.pi * j / (m - 1)
        reihe = []
        for i in range(n):
            a = T2 * i / n
            p = Vector((h.x * kante(math.cos(b), 0.35) * kante(math.cos(a), 0.35), h.y * kante(math.cos(b), 0.35) * kante(math.sin(a), 0.35), h.z * kante(math.sin(b), 0.45)))
            p *= 1 + bauch * rausch(p * 3, 1, s0)
            reihe.append(c + (achse @ p if achse else p))
        pts.append(reihe)
    t.gitter(pts, mat, farbe=(0.5, 0.0, pb.rng.random()), zu=True)


def kamin():
    """Offener Kamin, 2,6 m breit, mit Feuer, Sims und Haube. Rückseite bei y = 0."""
    t = Teil()
    roh = ab.Teil()
    for s in (-1, 1):
        q = ab.quader_wand(-0.24, 0.24, 0, 1.35, row=0.34, depth=0.9)
        q.v = [(x + s * 1.02, y - 0.9, z) for x, y, z in q.v]
        roh.join(q)
        t.dreh([(0.13, 0), (0.13, 0.12), (0.085, 0.18), (0.085, 1.05), (0.11, 1.1), (0.15, 1.24), (0.15, 1.35), (0, 1.35)], (s * 1.02, -0.98, 0), "Werkstein", 24)
    q = ab.quader_wand(-0.8, 0.8, 0, 1.35, y=-0.12, row=0.22, depth=0.1)
    roh.join(q)
    t.quader(-1.42, 1.42, -1.2, 0, 1.35, 1.52, "Werkstein", r=0.04)
    t.quader(-1.3, 1.3, -1.08, 0, 1.52, 1.6, "Werkstein", r=0.02)
    pts = []   # Haube
    for k in range(20):
        v = k / 19
        b, d = 1.2 - 0.6 * v ** 0.7, 1.0 - 0.5 * v ** 0.7
        z = 1.6 + 2.6 * v
        pts.append([(-b, 0, z), (-b, -d * 0.5, z), (-b + 0.05, -d, z), (0, -d - 0.02, z), (b - 0.05, -d, z), (b, -d * 0.5, z), (b, 0, z)])
    t.gitter(pts, "Putz")
    rune(t, 3, lage(0, -0.83, 2.25) @ Matrix.Rotation(math.pi / 2 - 0.17, 4, "X"), 0.55, 0.055, 0.02, "Messing")
    t.quader(-1.6, 1.6, -1.9, 0, 0.0, 0.05, "Schiefer", r=0.015)
    for i in range(5):   # Scheite, Glut, Flammen
        w = -0.5 + i * 0.25
        t.rohr([(w * 1.1, -0.35 - 0.1 * (i % 2), 0.13 + 0.08 * (i % 2)), (w * 0.4 + 0.1, -0.62, 0.22 + 0.08 * (i % 3))], 0.06, "Rinde", 12)
    t.dreh([(0, 0.05), (0.5, 0.05), (0.4, 0.1), (0.2, 0.15), (0, 0.16)], (0, -0.5, 0), "Glut", 30, eier=0.35)
    for i in range(11):
        x, y, h = pb.rng.gauss(0, 0.2), -0.5 + pb.rng.gauss(0, 0.07), pb.rng.uniform(0.25, 0.68)
        r, s0 = h * 0.17, pb.rng.random() * 40
        pr = [(max(r * math.sin(math.pi * min(v * 1.1 + 0.12, 1)) * (1 - 0.55 * v), 0), v * h) for v in np.linspace(0, 1, 12)]
        t.gitter([[(x + rr * math.cos(T2 * q / 9) + 0.12 * h * math.sin(z * 9 + s0), y + rr * math.sin(T2 * q / 9) + 0.08 * h * math.cos(z * 8 + s0), 0.15 + z) for q in range(9)] for rr, z in pr], "Flamme", farbe=(0.5, 0, pb.rng.random()), zu=True)
    for s in (-1, 1):   # Feuerböcke, Kerzen und Kram auf dem Sims
        t.rohr([(s * 0.45, -0.95, 0.05), (s * 0.45, -0.95, 0.45), (s * 0.45, -0.98, 0.52)], 0.022, "Eisen", 10)
        t.dreh([(0, 0), (0.04, 0.02), (0.045, 0.05), (0, 0.09)], (s * 0.45, -0.98, 0.5), "Messing", 16)
        for d in (0.0, 0.12):
            pb.kerze(t, s * (1.05 + d), -0.95 + d * 0.8, 1.6, pb.rng.uniform(0.1, 0.24), 0.026)
    for i in range(4):
        pb.buch(t, -0.62, -0.92, 1.6 + 0.05 * i, 0.16, 0.24, 0.045, pb.BUCH[i], True, 0.3 * i)
    return [roh, t]


def sessel():
    """Ohrensessel mit Klauenfüßen, etwas beleidigt."""
    t = Teil()
    stoff = "LederRot"
    t.quader(-0.4, 0.4, -0.38, 0.36, 0.2, 0.32, "Holz", r=0.02)
    polster(t, -0.36, 0.36, -0.44, 0.3, 0.3, 0.5, stoff, 0.05)
    kipp = Matrix.Rotation(-0.16, 3, "X")
    polster(t, -0.4, 0.4, 0.22, 0.46, 0.3, 1.18, stoff, 0.05, kipp)
    for s in (-1, 1):
        polster(t, s * 0.44 - 0.1, s * 0.44 + 0.1, -0.42, 0.36, 0.26, 0.66, stoff, 0.05)
        polster(t, s * 0.4 - 0.07, s * 0.4 + 0.07, 0.02, 0.42, 0.7, 1.14, stoff, 0.05, Matrix.Rotation(s * -0.2, 3, "Z"))
        for y in (-0.36, 0.32):
            t.rohr([(s * 0.36, y, 0.22), (s * 0.41, y - 0.03, 0.14), (s * 0.38, y - 0.02, 0.06), (s * 0.42, y - 0.06, 0.02)], 0.03, "Holz", 12, 0.02)
            for d in (-0.4, 0, 0.4):
                t.rohr([(s * 0.42, y - 0.05, 0.025), (s * 0.42 + 0.05 * math.sin(d), y - 0.05 - 0.05 * math.cos(d), 0.012)], 0.013, "Holz", 8, 0.006)
        for k in range(9):
            t.dreh([(0, 0.006), (0.007, 0.003), (0.009, 0), (0, 0)][::-1], (s * 0.44, -0.428, 0.33 + 0.036 * k), "Messing", 10, Matrix.Rotation(math.pi / 2, 3, "X"))
    for x in (-0.2, 0, 0.2):
        for z in (0.72, 0.92):
            t.dreh([(0, 0.012), (0.014, 0.006), (0.018, 0), (0, 0)][::-1], (x + (0.1 if z > 0.8 else 0) - 0.05, 0.232 + (z - 0.72) * 0.16 - 0.02, z), "Messing", 12, Matrix.Rotation(math.pi / 2 - 0.16, 3, "X"))
    polster(t, -0.2, 0.2, 0.08, 0.2, 0.5, 0.82, "FlickenB", 0.08, Matrix.Rotation(-0.35, 3, "X"))
    return t


def regal():
    """Bücherregal 2 x 2,7 m mit Kram. Rückseite y = 0."""
    t = Teil()
    for s in (-1, 1):
        t.quader(s * 1.0 - 0.03, s * 1.0 + 0.03, -0.36, 0, 0, 2.6, "Holz", r=0.01)
    t.quader(-1.08, 1.08, -0.4, 0.02, 2.6, 2.68, "Holz", r=0.02)
    t.quader(-1.05, 1.05, -0.38, 0.0, 0, 0.1, "Holz", r=0.015)
    for i in range(8):
        t.quader(-0.98 + 0.245 * i, -0.738 + 0.245 * i, -0.025, 0, 0.1, 2.6, "Holz", r=0.005)
    for k, z in enumerate((0.1, 0.55, 0.98, 1.4, 1.8, 2.2)):
        t.quader(-0.97, 0.97, -0.34, -0.02, z, z + 0.035, "Holz", r=0.008)
        z += 0.036
        x = -0.95
        while x < 0.8:
            l = pb.rng.uniform(0.35, 0.8)
            e = min(x + l, 0.95)
            pb.regalreihe(t, x, e, -0.2, z)
            x = e
            if x < 0.72 and pb.rng.random() < 0.6:
                art = pb.rng.randrange(3)
                if art == 0:
                    pb.kerze(t, x + 0.1, -0.22, z, 0.13, 0.025, False)
                elif art == 1:
                    krug(t, x + 0.12, -0.2, z, 0.9)
                else:
                    t.dreh([(0, 0), (0.06, 0), (0.02, 0.03), (0.02, 0.06), (0.075, 0.11), (0.09, 0.17), (0.06, 0.23), (0, 0.255)], (x + 0.11, -0.2, z), "Kristall", 10)
                x += 0.24
    return t


def kessel():
    """Kessel Klaus: bauchiger Kupferkessel mit Gesicht. 0,42 m, Gesicht nach -Y."""
    t = Teil()
    t.dreh([(0, 0.02), (0.11, 0.02), (0.15, 0.035), (0.185, 0.09), (0.195, 0.15), (0.175, 0.215), (0.125, 0.26), (0.1, 0.27), (0.1, 0.28), (0, 0.28)], mat="Kupfer", segs=56)
    ring(t, 0.192, 0.006, 0.12, "Messing", n=56, segs=8)
    t.dreh([(0.108, 0.27), (0.11, 0.285), (0.085, 0.31), (0.04, 0.325), (0.014, 0.33), (0.012, 0.345), (0.026, 0.36), (0.024, 0.378), (0, 0.388)], mat="Kupfer", segs=40)
    t.rohr([(0.16, 0, 0.12), (0.24, 0, 0.14), (0.27, 0, 0.2), (0.29, 0, 0.265), (0.325, 0, 0.285)], 0.036, "Kupfer", 16, 0.017)
    t.rohr([(-0.12 * math.cos(q) if False else 0.0, -0.155 * math.cos(q), 0.25 + 0.19 * math.sin(q)) for q in np.linspace(0.05, math.pi - 0.05, 26)], 0.011, "Holz", 12)
    for s in (-1, 1):   # Augen: Messingnieten mit Glut darin, darüber schwere Brauen, Schnurrbart
        n = Matrix.Rotation(math.pi / 2, 3, "X") @ Matrix.Rotation(s * 0.0, 3, "Y")
        t.dreh([(0, 0.018), (0.02, 0.013), (0.031, 0.0), (0.03, -0.012), (0, -0.012)][::-1], (s * 0.062, -0.186, 0.17), "Messing", 24, n)
        t.dreh([(0, 0.012), (0.009, 0.008), (0.013, 0), (0, 0)][::-1], (s * 0.06, -0.203, 0.168), "Runenlicht", 16, n)
        t.rohr([(s * 0.025, -0.197, 0.2), (s * 0.06, -0.193, 0.217), (s * 0.1, -0.172, 0.21)], 0.0095, "Messing", 10, 0.005)
        t.rohr([(0, -0.204, 0.118), (s * 0.035, -0.206, 0.108), (s * 0.07, -0.196, 0.112), (s * 0.09, -0.184, 0.13)], 0.012, "Messing", 10, 0.003)
    t.dreh([(0, 0.035), (0.013, 0.028), (0.02, 0.01), (0.014, 0), (0, 0)][::-1], (0, -0.19, 0.138), "Kupfer", 18, Matrix.Rotation(math.pi / 2, 3, "X"))
    for q in (0.5, 2.6, 4.71):
        t.rohr([(0.12 * math.cos(q), 0.12 * math.sin(q), 0.04), (0.14 * math.cos(q), 0.14 * math.sin(q), 0.0)], 0.014, "Messing", 10, 0.018)
    return t


def rundtisch():
    """Kleiner runder Tisch auf drei geschwungenen Pfotenbeinen (Ollendorfs Tische laufen damit davon). 0,95 m, Höhe 0,74."""
    t = Teil()
    x = -0.475
    while x < 0.47:
        b = min(pb.rng.uniform(0.12, 0.17), 0.475 - x)
        rand = lambda q: math.sqrt(max(0.475 ** 2 - q * q, 0.0004))
        ecken = [(q, -rand(q)) for q in np.linspace(x + 0.0015, x + b - 0.0015, 6)] + [(q, rand(q)) for q in np.linspace(x + b - 0.0015, x + 0.0015, 6)]
        platte(t, ecken, 0.74, 0.004, 0.035, "Holz")
        x += b
    t.dreh([(0.462, 0.703), (0.488, 0.705), (0.495, 0.722), (0.488, 0.738), (0.47, 0.741)], mat="Holz", segs=72)
    t.dreh([(0, 0.7), (0.2, 0.7), (0.19, 0.67), (0.08, 0.63), (0.055, 0.55), (0.085, 0.45), (0.09, 0.38), (0.05, 0.3), (0.07, 0.24), (0.04, 0.2), (0, 0.19)][::-1], mat="Holz", segs=32)
    for i in range(3):
        w = T2 * i / 3 + 0.4
        weg = [(0.05, 0.3), (0.17, 0.33), (0.27, 0.27), (0.31, 0.16), (0.33, 0.07), (0.38, 0.035)]
        pts = [polar(r, w, z) for r, z in weg]
        fein = [pts[k].lerp(pts[k + 1], q) for k in range(5) for q in (0, 0.33, 0.66)] + [pts[-1]]
        for _ in range(3):
            fein = [fein[0]] + [(fein[k - 1] + fein[k] * 2 + fein[k + 1]) / 4 for k in range(1, len(fein) - 1)] + [fein[-1]]
        t.rohr(fein, 0.042, "Holz", 14, 0.03)
        for d in (-0.45, 0, 0.45):
            p = polar(0.36, w, 0.035)
            t.rohr([p, p + polar(0.05, w + d, 0.004), p + polar(0.085, w + d, -0.018)], 0.022, "Holz", 10, 0.013)
    ring(t, 0.3, 0.006, 0.742, "Messing", n=60, segs=6)
    return t


def rundteppich(turm):
    t = Teil()
    n = 120
    h = lambda r, w: 0.01 + 0.007 * max(0, rausch((r * math.cos(w), r * math.sin(w), 2), 1.5))
    zonen = [(0, 0.55, "Goldborte"), (0.55, 1.25, "Stoff" + turm), (1.25, 1.4, "Goldborte"), (1.4, 2.0, "Stoff" + turm)]
    for a, b, mat in zonen:
        t.gitter([[polar(r, T2 * i / n, h(r, T2 * i / n)) for i in range(n + 1)][::-1] for r in np.linspace(max(a, 0.002), b, 9)], mat, uv=lambda i, j: (i * 0.1, j * 0.08))
    for i in range(180):
        w = T2 * i / 180
        t.rohr([polar(1.99, w, 0.008), polar(2.09, w + pb.rng.gauss(0, 0.008), 0.004)], 0.005, "Leinen", 5)
    return t


def uniform():
    """Gefaltete Schuluniform mit Schal und Schleife, liegt auf dem Bett."""
    t = Teil()
    for k, (mat, b, d) in enumerate((("StoffUniform", 0.27, 0.05), ("StoffUniform", 0.26, 0.045), ("Leinen", 0.25, 0.035))):
        z = sum((0.05, 0.045, 0.035)[:k])
        polster(t, -b, b, -0.19 + 0.006 * k, 0.19 - 0.006 * k, z, z + d, mat, 0.1)
    for i in range(-2, 3):   # Falz an der Vorderkante
        t.rohr([(-0.25, -0.193, 0.03 + 0.018 * (i + 2) * 0.8), (0.25, -0.193, 0.03 + 0.018 * (i + 2) * 0.8 + 0.003)], 0.004, "StoffUniform", 6)
    pts = [[(x, 0.21 * math.sin(q) * 1.02, 0.075 + 0.072 * math.cos(q)) for x in np.linspace(-0.05, 0.05, 5)] for q in np.linspace(-2.2, 2.2, 30)]
    t.gitter(pts, "Goldborte")
    for s in (-1, 1):
        t.rohr([(0, 0, 0.145), (s * 0.05, 0.03, 0.18), (s * 0.095, 0.0, 0.16), (s * 0.05, -0.03, 0.15), (0, 0, 0.147)], 0.012, "Goldborte", 8)
    return t


# ---------- Runenkunde ----------

def pult():
    """Schülerpult mit schräger Platte, Heft, Tintenfass; man sitzt bei +Y und schaut nach -Y."""
    t = Teil()
    kipp = 0.16
    for k in range(4):
        y0 = -0.24 + 0.125 * k
        t.bohle((-0.55, y0 + 0.06, 0.78 - (y0 + 0.06) * kipp), (0.55, y0 + 0.06, 0.78 - (y0 + 0.06) * kipp), 0.122, 0.03, "Holz", oben=Vector((0, kipp, 1)).normalized())
    t.quader(-0.55, 0.55, -0.33, -0.24, 0.8, 0.83, "Holz", r=0.008)
    for s in (-1, 1):
        t.quader(s * 0.5 - 0.025, s * 0.5 + 0.025, -0.3, 0.26, 0.62, 0.74, "Holz", r=0.01)
        t.bohle((s * 0.5, -0.24, 0.64), (s * 0.5, -0.3, 0), 0.06, 0.06, "Holz", oben=Vector((1, 0, 0)))
        t.bohle((s * 0.5, 0.2, 0.62), (s * 0.5, 0.26, 0), 0.06, 0.06, "Holz", oben=Vector((1, 0, 0)))
    t.quader(-0.48, 0.48, -0.3, -0.26, 0.2, 0.26, "Holz", r=0.008)
    o = Teil()
    o.quader(-0.2, 0.0, -0.13, 0.13, 0, 0.012, "Papier", r=0.003, wetter=0.2)
    o.quader(0.0, 0.2, -0.13, 0.13, 0, 0.01, "Papier", r=0.003, wetter=0.2)
    for i in range(3):
        rune(o, pb.rng.randrange(8), lage(0.1, 0.07 - 0.075 * i, 0.0105), 0.055, 0.006, 0.001, "Tinte")
    t.dazu(o, lage(pb.rng.uniform(-0.15, 0.1), 0, 0.797, pb.rng.uniform(-0.1, 0.1)) @ Matrix.Rotation(-kipp, 4, "X"))
    t.dreh([(0, 0), (0.03, 0), (0.034, 0.02), (0.02, 0.04), (0.018, 0.055), (0.012, 0.055), (0.01, 0.03), (0, 0.03)], (0.4, -0.285, 0.83), "Keramik", 20)
    t.rohr([(0.4, -0.285, 0.86), (0.43, -0.3, 0.98), (0.47, -0.31, 1.08)], 0.003, "Leinen", 6, 0.012)
    return t


def hocker():
    t = Teil()
    t.dreh([(0, 0.42), (0.17, 0.42), (0.18, 0.435), (0.175, 0.455), (0.15, 0.46), (0, 0.452)], mat="Holz", segs=32)
    for i in range(3):
        w = T2 * i / 3 + 0.5
        t.rohr([polar(0.1, w, 0.42), polar(0.17, w, 0.0)], 0.022, "Holz", 12, 0.017)
    ring(t, 0.135, 0.01, 0.2, "Holz", n=30, segs=8)
    return t


def lehrpult():
    """Eddas Pult auf einem Podest: vier Runengriffel im Ständer, Bücher, Kerze."""
    t = Teil()
    for k in range(5):
        t.quader(-1.0, 1.0, -0.4 + 0.16 * k + 0.002, -0.24 + 0.16 * k - 0.002, 0.9, 0.945, "Holz", r=0.008)
    for s in (-1, 1):
        t.quader(s * 0.72 - 0.22, s * 0.72 + 0.22, -0.34, 0.34, 0.06, 0.9, "Holz", r=0.012)
        for z in (0.12, 0.4, 0.66):
            t.quader(s * 0.72 - 0.18, s * 0.72 + 0.18, 0.34, 0.358, z, z + 0.21, "Holz", r=0.01)
            t.dreh([(0, 0.03), (0.016, 0.022), (0.01, 0), (0, 0)][::-1], (s * 0.72, 0.358, z + 0.105), "Messing", 14, Matrix.Rotation(-math.pi / 2, 3, "X"))
    t.quader(-0.96, 0.96, -0.36, -0.33, 0.1, 0.88, "Holz", r=0.01)
    t.quader(-1.0, 1.0, -0.4, 0.4, 0, 0.07, "Holz", r=0.012)
    rune(t, 6, lage(0, -0.362, 0.5) @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.5, 0.04, 0.012, "Messing")
    for i in range(4):
        pb.buch(t, 0.7, 0.08, 0.946 + 0.052 * i, 0.2, 0.28, 0.05, pb.BUCH[(i * 3) % 4], True, 0.25 * i - 0.3)
    pb.kerze(t, 0.42, -0.18, 0.946, 0.22, 0.026)
    pb.kerze(t, 0.35, -0.1, 0.946, 0.13, 0.026)
    return t


def griffel():
    """Vier Runengriffel aus Kristall auf Messingfuß: antippen, dann singt das Licht. 0,4 m."""
    t = Teil()
    t.dreh([(0, 0), (0.2, 0), (0.21, 0.012), (0.19, 0.03), (0.06, 0.04), (0, 0.04)], mat="Messing", segs=48)
    for i in range(4):
        x = -0.135 + 0.09 * i
        h = 0.2 + 0.05 * i
        t.dreh([(0.017, 0.03), (0.017, 0.07), (0.01, 0.08), (0, 0.08)], (x, 0, 0), "Messing", 14)
        t.dreh([(0, 0.075), (0.014, 0.085), (0.016, 0.075 + h * 0.8), (0, 0.08 + h)], (x, 0, 0), "Kristall", 6)
    return t


def tafelwand():
    """Schiefertafel 3,4 x 1,7 m mit acht Grundrunen in leuchtender Kreide. Unterkante z = 0, Rückseite y = 0."""
    t = Teil()
    t.quader(-1.65, 1.65, -0.05, -0.01, 0.05, 1.65, "Schiefer", r=0.006, wetter=0.2)
    for z in (0.0, 1.62):
        t.quader(-1.75, 1.75, -0.09, 0, z, z + 0.1, "Holz", r=0.018)
    for s in (-1, 1):
        t.quader(s * 1.7 - 0.05, s * 1.7 + 0.05, -0.085, 0, 0, 1.72, "Holz", r=0.018)
    t.quader(-1.6, 1.6, -0.17, -0.06, 0.0, 0.03, "Holz", r=0.008)
    for i in range(8):
        x, z = -1.17 + 0.78 * (i % 4), 1.22 - 0.68 * (i // 4)
        rune(t, i, lage(x, -0.052, z) @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.42, 0.028, 0.004, "Kreide")
        t.rohr([(x - 0.16, -0.053, z - 0.29), (x + 0.03, -0.053, z - 0.283), (x + 0.16, -0.053, z - 0.29)], 0.006, "Kreide", 5)
    for i in range(3):
        t.rohr([(-0.5 + 0.2 * i, -0.12, 0.04), (-0.42 + 0.2 * i, -0.13, 0.04)], 0.009, "Putzweiss", 8)
    return t


def heimkreis():
    """Messingring im Boden mit Rune: Hier gehört einer von Ollendorfs Tischen hin."""
    t = Teil()
    for r in (0.62, 0.54):
        t.gitter([[polar(r + d, T2 * i / 90, 0.006) for i in range(91)] for d in (0.014, -0.014)], "Messing")
    for i in range(6):
        rune(t, i, Matrix.Rotation(T2 * i / 6, 4, "Z") @ lage(0.58, 0, 0.004, -math.pi / 2), 0.07, 0.009, 0.004, "Runenlicht")
    return t


# ---------- Duellsaal ----------

def duellkreis():
    """Rundes Podest aus Dielen, Radius 5,2 m, Oberkante 0,12, Randstein und Runenkranz."""
    t = Teil()
    x = -5.0
    while x < 5.0:
        b = min(pb.rng.uniform(0.2, 0.3), 5.0 - x)
        l = math.sqrt(max(5.0 ** 2 - max(abs(x), abs(x + b)) ** 2, 0))
        y = -l
        while y < l - 0.05:
            s = min(pb.rng.uniform(1.6, 3.4), l - y)
            s = l - y if l - y - s < 0.5 else s
            t.bohle((x + b / 2, y + 0.002, 0.1), (x + b / 2, y + s - 0.002, 0.1), b - 0.005, 0.04, "Dielen", r=0.005)
            y += s
        x += b
    t.dreh([(0, 0.0), (5.0, 0.0), (5.0, 0.078), (0, 0.078)], mat="Dunkel", segs=72)
    n = 48
    for i in range(n):
        a, c = T2 * (i + 0.02) / n, T2 * (i + 0.98) / n
        e = [polar(5.32, w) for w in (a, (a + c) / 2, c)] + [polar(4.86, w) for w in (c, (a + c) / 2, a)]
        platte(t, [(p.x, p.y) for p in e], 0.14, 0.012, 0.14, "Werkstein" if i % 6 else "FlieseDunkel")
        if i % 6 == 0:
            rune(t, i // 6, Matrix.Rotation((a + c) / 2, 4, "Z") @ lage(5.09, 0, 0.138, -math.pi / 2), 0.32, 0.035, 0.01, "Runenlicht")
    for r in (1.2, 3.4):
        t.gitter([[polar(r + d, T2 * i / 120, 0.1235) for i in range(121)] for d in (0.025, -0.025)], "Messing")
    return t


def sandsaecke():
    """Stapel Sandsäcke."""
    t = Teil()
    for lagen, (n, z) in enumerate(((4, 0.0), (3, 0.17), (2, 0.34))):
        for i in range(n):
            x = (i - (n - 1) / 2) * 0.46
            polster(t, x - 0.24, x + 0.24, -0.16, 0.16, z, z + 0.19, "Leinensack", 0.14, Matrix.Rotation(pb.rng.uniform(-0.1, 0.1), 3, "Z"))
            t.rohr([(x + 0.21, 0.0, z + 0.1), (x + 0.27, 0.01, z + 0.11), (x + 0.3, 0.05, z + 0.08)], 0.018, "Seil", 8)
    return t


TUERME = ("Aschenhain", "Silberquell", "Sturmkamm", "Moosgrund")
TEILE = {
    "Wand_Fenster": lambda: wand("fenster"), "Wand_Portal": lambda: wand("portal"), "Wand_Blind": lambda: wand("blind"),
    "Gewoelbe": gewoelbe, "Schlussstein": schlussstein, "Boden": boden, "Decke": decke, "Speisestein": speisestein,
    "Krone_A": lambda: krone(0), "Krone_B": lambda: krone(1), "Krone_C": lambda: krone(2), "Kronenkern": kronenkern,
    "Tafel": tafel, "Bank_A": lambda: bank(6.62), "Bank_I": lambda: bank(4.6), "Gedeck": gedeck,
    "Teller_A": lambda: schwebeteller(0), "Teller_B": lambda: schwebeteller(1), "Teller_C": lambda: schwebeteller(2),
    "Glocke": glocke, "Stufe": stufe, "Runenplatte": runenplatte, "Treppenwange": treppenwange, "Podest": podest,
    "Kamin": kamin, "Sessel": sessel, "Regal": regal, "KesselKlaus": kessel, "Rundtisch": rundtisch, "Uniform": uniform,
    "Pult": pult, "Hocker": hocker, "Lehrpult": lehrpult, "Griffel": griffel, "Tafelwand": tafelwand, "Heimkreis": heimkreis,
    "Duellkreis": duellkreis, "Sandsaecke": sandsaecke,
}
TEILE.update({"Rune_%d" % (i + 1): (lambda i=i: runenzeichen(i)) for i in range(4)})
for _t in TUERME:
    TEILE.update({"Banner_" + _t: (lambda n=_t: banner(n)), "Laeufer_" + _t: (lambda n=_t: laeufer(n)), "Teppich_" + _t: (lambda n=_t: rundteppich(n))})


def aus_stein(t):
    """Teil der Akademie als Objekt mit den Materialnamen von hier, leere Plätze entfernt."""
    ob = t.to_object("_stein")
    me = ob.data
    genutzt = sorted({p.material_index for p in me.polygons})
    neu = {alt: i for i, alt in enumerate(genutzt)}
    idx = [neu[p.material_index] for p in me.polygons]
    namen = [STEINE[ab.MATS[i]] for i in genutzt]
    me.materials.clear()
    for n in namen:
        me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
    me.polygons.foreach_set("material_index", idx)
    me.uv_layers.new(name="UV")
    ob.modifiers.new("t", "TRIANGULATE").keep_custom_normals = True
    return ob


def main():
    ziel, nur = ARGS[0], ARGS[1].split(",") if len(ARGS) > 1 else []
    os.makedirs(ziel, exist_ok=True)
    for name, bau in TEILE.items():
        if nur and name not in nur:
            continue
        pb.rng.seed(name)
        ab.rng.seed(name)
        teile = bau()
        teile = teile if isinstance(teile, list) else [teile]
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        for t in teile:
            (aus_stein(t) if isinstance(t, ab.Teil) else t.objekt("_teil")).select_set(True)
        obs = list(bpy.context.selected_objects)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in obs:   # Modifikatoren vor dem Verbinden anwenden
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear()
            o.data = me
        bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = ob.data.name = "SM_Schul_" + name
        bpy.ops.export_scene.fbx(filepath=os.path.join(ziel, "SM_Schul_%s.fbx" % name), use_selection=True, use_mesh_modifiers=True, colors_type="LINEAR", prioritize_active_color=True, mesh_smooth_type="OFF",
                                 add_leaf_bones=False, bake_anim=False, axis_forward="-Y", axis_up="Z", apply_unit_scale=True)
        print("TEIL %s: %d Dreiecke, %s" % (name, len(ob.data.polygons), [m.name for m in ob.data.materials]), flush=True)


if __name__ == "__main__":
    main()
