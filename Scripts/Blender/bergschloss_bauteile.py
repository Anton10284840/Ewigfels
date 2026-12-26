"""
Schlossberg: ein durchgehender Berg um Hof und Hochschloss (vom See bis zum Gipfel), dazu Himmelsturm, Krummturm,
Kuppelturm, Viadukt, Uferweg mit Laternen, Wasserfälle, Runenringe und Tannen. Eigene Arbeit.
Orte der übrigen Teile: Content/Data/World/Benchmark_Hof.json. Danach im Editor: build_akademie.py material import schloss

  blender -b --factory-startup -P Scripts/Blender/bergschloss_bauteile.py -- <Zielordner> [Teil,Teil]

Ursprung von Berg, Bergweg und Wasserfall = Hofmitte. Blender-y = -Spiel-y, der See (Bootsfahrt) liegt also bei +y.
"""
import json
import math
import os
import random
import sys

import bpy  # noqa: F401
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import akademie_bauteile as ab  # noqa: E402
import hochschloss_bauteile as hs  # noqa: E402
from akademie_bauteile import Teil, _pfeiler, _stab, bogen, gedreht, gesims, orient, platte_schraeg, profil, stein_farbe  # noqa: E402
from hochschloss_bauteile import T2, band, bogensteine, eckquader, fenster_auf, kranz, rund  # noqa: E402

SEE = -40.0
# Terrassen: x hinten, x vorne (dort steht die Stützmauer), halbe Breite, Höhe
STUFEN = ((-150, -68, 66, 21.6), (-168, -108, 47, 43.6), (-228, -168, 55, 75.3), (-292, -222, 37, 119.3))
# Gipfel und Nadeln: x, y, Höhe, flache Kuppe (Radius), Steilheit
GIPFEL = ((-335, -45, 118, 5, 1.15), (-300, -120, 84, 4, 1.05), (-215, -150, 58, 6, 1.1), (-365, 60, 72, 6, 1.0), (-300, 105, 66, 4, 1.25),
          (-120, -125, 30, 7, 1.1), (-128, 152, 40, 9.5, 3.2))


FAELLE = ((-206, 74.0, 11.0), (-86, 20.0, 7.0))   # Wasserfälle: x, Oberkante, Breite


def saat(n):
    hs.saat(n)


def hofbreite(x):
    """Halbe Breite des Hof-Plateaus: am Tor so breit wie der Waldboden (95 m)."""
    k = min(max((x + 45) / 93.0, 0), 1)
    return 74 + 22 * k * k * (3 - 2 * k)


def hoehe(x, y):
    """Geländehöhe und Abstand zur nächsten ebenen Fläche (0 = eben)."""
    p = Vector((x, y, 3.0))
    n = noise.fractal(p * 0.03, 0.9, 2.1, 5)
    rinne = 1 - abs(noise.noise(Vector((x * 0.045, y * 0.045, 21))))   # Grate und Rinnen
    kante = 1 - abs(noise.noise(Vector((x * 0.13, y * 0.13, 5)))) * 1.6
    bach = sum(math.exp(-((x - fx) / (b * 0.8)) ** 2) for fx, _, b in FAELLE) if y > 40 else 0.0
    beste, ab_, eben = -52.0, 99.0, -52.0

    def hang(top, d, steil):
        nonlocal beste, ab_, eben
        w = min(d / 7.0, 1.0)
        g = top - max(d * steil + (n * 9 - (rinne - 0.72) * 18 - (kante - 0.6) * 5 + bach * 6) * w * max(1.0, steil / 1.75), d * 0.35)
        if d <= 0:
            eben = max(eben, top)
        if g > beste:
            beste, ab_ = g, d

    # Hof: innen tief unter dem Pflaster, außen eben mit den Turmfüßen
    b = hofbreite(x)
    d = max(abs(y) - b, 0)
    innen = abs(y) < 37 and x > -62
    if x > -70:
        hang((-3.0 if x > 47 else -1.5 if innen else 0.12), d, 1.75)
    for x0, x1, yb, top in STUFEN:
        dy = max(abs(y) - yb, 0)
        if x > x1 and dy <= 0:   # hier steht die Stützmauer
            continue
        hang(top, math.hypot(max(x0 - x, x - x1, 0), dy), 1.75)
    for gx, gy, top, r, steil in GIPFEL:
        hang(top, max(math.hypot(x - gx, y - gy) - r, 0), steil)
    if ab_ > 0:   # waagerechte Felsbänke
        s = beste / 7.5 + n * 0.8
        f = s - math.floor(s)
        beste += (max(0.0, min((f - 0.25) / 0.4, 1.0)) - f) * 5.0 * min(ab_ / 7.0, 1.0)
    return max(beste, eben), ab_


def ufer(x, z, y0=40.0, y1=230.0):
    """Äußerster Punkt der Seeseite, an dem der Berg noch z hoch ist."""
    y = y1
    while y > y0 and hoehe(x, y)[0] < z:
        y -= 1.0
    return y


def wegpunkte():
    """Uferweg vom Bootssteg hinauf zum Hof, zwei Kehren. Liste (x, y, z)."""
    pk, z = [], SEE + 2.0
    kehren = ((36, -58, -13.5), (-58, 34, 0.6))
    for xa, xb, ziel in kehren:
        n, z0 = int(abs(xb - xa) / 3), z
        for i in range(n + 1):
            z = z0 + (ziel - z0) * i / n
            x = xa + (xb - xa) * i / n
            pk.append([x, ufer(x, z) + 1.0, z])
    for _ in range(6):   # glätten
        for i in range(1, len(pk) - 1):
            pk[i][1] = max((pk[i - 1][1] + pk[i][1] * 2 + pk[i + 1][1]) / 4, pk[i][1] - 0.6)
    return pk


def berg():
    saat(110)
    t = Teil()
    S = 1.5
    nx, ny = int(530 / S), int(640 / S)
    xs, ys = [70.0 - S * i for i in range(nx + 1)], [-320.0 + S * j for j in range(ny + 1)]
    h = [[hoehe(x, y) for y in ys] for x in xs]
    vs, gewicht = [], []
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            z, d = h[i][j]
            k = min(d / 9.0, 1.0)
            if any(x1 - 3 < x < x1 + 14 and abs(y) < yb + 6 for _, x1, yb, _ in STUFEN):   # Mauerfuß bleibt frei
                k = 0.0
            a = noise.noise_vector(Vector((x, y, z)) * 0.11) * 2.3 + noise.noise_vector(Vector((x, y, z)) * 0.33) * 1.1
            for groesse, weite in ((9.0, 2.6), (4.0, 1.1)):   # Bruchkanten: ganze Blöcke springen vor und zurück
                p = Vector((x + a.x * 2, y + a.y * 2, z * 0.6)) / groesse
                a += noise.cell_vector(noise.voronoi(p)[1][0]) * weite - Vector((0.5, 0.5, 0.5)) * weite
            vs.append((x + a.x * k, y + a.y * k, z + a.z * 0.4 * k))
            gewicht.append(k)
    n = ny + 1
    p = hs.fels_fein(np.array(vs).reshape(nx + 1, n, 3), np.array(gewicht).reshape(nx + 1, n), 3, -1)   # x läuft rückwärts
    nx, n = p.shape[0] - 1, p.shape[1]
    ny, vs = n - 1, p.reshape(-1, 3).tolist()
    fs = []
    for i in range(nx):
        for j in range(ny):
            q = [i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j]
            if max(vs[e][2] for e in q) > SEE - 3:
                fs.append(q)
    neu = {}   # Ecken unter Wasser weglassen
    fs = [[neu.setdefault(e, len(neu)) for e in f] for f in fs]
    vs = [vs[e] for e in neu]
    t.add(vs, fs, "Fels", (0.42, 0.45, 0.5), smooth=True)
    t.c = [((0.3 + 0.35 * noise.noise(Vector(vs[f[0]]) * 0.05), 0.45, 0.5)) for f in fs]
    plaetze()
    return t


def plaetze():
    """Tannen am Hang und Laternen am Weg, in Spiel-Koordinaten (cm) für build_akademie.py."""
    r = random.Random(5)
    weg = wegpunkte()
    tannen = []
    versuche = 0
    while len(tannen) < 650 and versuche < 40000:
        versuche += 1
        x, y = r.uniform(-440, 44), r.uniform(-270, 270)
        z, d = hoehe(x, y)
        if z < SEE + 5 or z > 105 or r.random() < max(z, 0) / 170:
            continue
        if d <= 0 and not (x > -60 and abs(y) > 48 and z < 1):   # Terrassen bleiben den Bauten
            continue
        if any(math.hypot(x - a, y - b) < 9 for a, b in ((9, -61), (-19, -54), (27, 55), (-9, 63))) or (x > 38 and abs(y) < 60):
            continue
        g = math.hypot(hoehe(x + 1.5, y)[0] - hoehe(x - 1.5, y)[0], hoehe(x, y + 1.5)[0] - hoehe(x, y - 1.5)[0]) / 3
        if g > 1.45 or any(abs(x - a) < 5 and -4 < y - b < 9 for a, b, _ in weg) or any(abs(x - w[0]) < 7 and y > 40 for w in FAELLE):
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < 16 for a, b, *_ in tannen):
            continue
        tannen.append((x, y, z - 0.5 - g * 0.5, r.uniform(0.55, 1.25), r.uniform(0, 360)))
    aus = {"tannen": [["Tanne_" + "AB"[i % 2], round(x * 100), round(-y * 100), round(z * 100), round(w), round(s, 2)] for i, (x, y, z, s, w) in enumerate(tannen)],
           "laternen": [["Laterne", round(x * 100), round(-(y + 3.1) * 100), round(z * 100), 0, 1.0] for x, y, z in weg[2::4]],
           "brocken": brocken_orte(r), "buesche": buesche_orte(r, weg),
           "gischt": [[round(x * 100), round(-(fallbahn(x, top)[-1][0] + 1) * 100), round(b * 100)] for x, top, b in FAELLE]}
    with open(os.path.join(ab.OUT, "berg_plaetze.json"), "w") as f:
        json.dump(aus, f)
    print("PLAETZE", {k: len(v) for k, v in aus.items()})


def brocken_orte(r):
    """Findlinge am Ufer der Seeseite, in Gruppen, halb im Wasser; Bootsfahrt (x -30..30, y über 330) bleibt frei."""
    aus = []
    while len(aus) < 90:
        x0 = r.uniform(-330, 60)
        for _ in range(r.randint(2, 6)):
            x = x0 + r.gauss(0, 7)
            if any(abs(x - f[0]) < 9 for f in FAELLE) or 28 < x < 48:
                continue
            y = ufer(x, SEE + 0.3) + abs(r.gauss(1.0, 4.0))
            aus.append(["Brocken_" + r.choice("ABC"), round(x * 100), round(-y * 100), round((SEE + r.uniform(-0.6, 0.5)) * 100), round(r.uniform(0, 360)), round(r.choice((0.35, 0.5, 0.8, 1.3, 2.0)) * r.uniform(0.8, 1.2), 2)])
    return aus


def buesche_orte(r, weg):
    """Büsche in Gruppen auf Felsbändern und an den Kanten der Terrassen, vor allem zum See hin."""
    aus = []
    while len(aus) < 420:
        x0, y0 = r.uniform(-330, 40), r.uniform(-130, 150)
        z0, d0 = hoehe(x0, y0)
        if z0 < SEE + 2 or d0 < -6:
            continue
        for _ in range(r.randint(3, 8)):
            x, y = x0 + r.gauss(0, 4), y0 + r.gauss(0, 4)
            z, d = hoehe(x, y)
            g = math.hypot(hoehe(x + 1.5, y)[0] - hoehe(x - 1.5, y)[0], hoehe(x, y + 1.5)[0] - hoehe(x, y - 1.5)[0]) / 3
            if g > 1.7 or z < SEE + 1.5 or (x > -62 and abs(y) < 48) or x > 42 or any(abs(x - a) < 5 and -5 < y - b < 5 for a, b, _ in weg) or any(abs(x - w[0]) < 7 and y > 40 for w in FAELLE):
                continue
            aus.append(["Gras_Busch", round(x * 100), round(-y * 100), round((z - 0.3 - g * 0.6) * 100), round(r.uniform(0, 360)), round(r.choice((0.9, 1.4, 2.0, 2.8)) * r.uniform(0.85, 1.2), 2)])
    return aus


def bergweg():
    """Uferweg: Stützmauer mit Brüstung, folgt dem Hang, unten ein kleiner Anleger."""
    saat(111)
    t = Teil()
    pk = wegpunkte()
    for (xa, ya, za), (xb, yb, zb) in zip(pk[:-1], pk[1:]):
        if abs(xb - xa) < 0.5:
            continue
        if xb < xa:
            (xa, ya, za), (xb, yb, zb) = (xb, yb, zb), (xa, ya, za)
        for innen, aussen, unten, oben, mat in ((-5.0, 3.4, -9.0, 0.0, "Pflaster"), (3.0, 3.6, -9.0, 1.15, "Stein"), (2.9, 3.75, 1.15, 1.4, "Zier")):
            vs = [(xa, ya + innen, za + unten), (xb, yb + innen, zb + unten), (xb, yb + aussen + (0.9 if unten < 0 else 0), zb + unten), (xa, ya + aussen + (0.9 if unten < 0 else 0), za + unten),
                  (xa, ya + innen, za + oben), (xb, yb + innen, zb + oben), (xb, yb + aussen, zb + oben), (xa, ya + aussen, za + oben)]
            fs = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
            t.add(vs, orient(vs, fs, sum((Vector(v) for v in vs), Vector()) / 8), mat, stein_farbe())
        for k in range(8):   # Quaderlagen in der Außenseite
            z0, z1 = -8.6 + k, -8.6 + k + 0.96
            f = lambda z: 3.45 + 0.9 * (-z / 10.15 + 0.11)
            for s in range(2):
                q0, q1 = (s + 0.01) / 2, (s + 0.99) / 2
                pa, pb = Vector((xa, ya, za)).lerp(Vector((xb, yb, zb)), q0), Vector((xa, ya, za)).lerp(Vector((xb, yb, zb)), q1)
                o = hs.rng.uniform(0, 0.09)
                vs = [(p.x, p.y + f(z) + e, p.z + z) for e in (-0.3, 0.05 + o) for p, z in ((pa, z0), (pb, z0), (pb, z1), (pa, z1))]
                fs = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
                t.add(vs, orient(vs, fs, sum((Vector(v) for v in vs), Vector()) / 8), "Stein", stein_farbe())
    x, y, z = pk[0]
    t.box(x - 3, x + 7, y - 6, y + 16, z - 6, z, "Stein", 0.1)
    for i in range(4):
        for s in (-1, 1):
            t.box(x + 2 + s * 4.6 - 0.35, x + 2 + s * 4.6 + 0.35, y + i * 5 - 0.35, y + i * 5 + 0.35, z, z + 1.4, "Zier", 0.05)
    return t


def fallbahn(x, top):
    """Bahn (y, z) eines Wasserfalls entlang der äußersten Felskante bis unter den Seespiegel."""
    ys, z = [], top
    y = ufer(x, top - 1.5)
    while z > SEE - 1:
        y = max(y + 0.05, max(ufer(x + q, z) for q in (-3, 0, 3)) + 2.6)
        ys.append((y, z))
        z -= 1.5
    for _ in range(4):
        ys = [ys[0]] + [((a[0] + b[0] + c[0]) / 3, b[1]) for a, b, c in zip(ys[:-2], ys[1:-1], ys[2:])] + [ys[-1]]
    return ys


def wasserfall():
    """Zwei Fälle von den Terrassen in den See: gewölbte Bahnen, folgen der äußersten Felskante."""
    saat(112)
    t = Teil()
    for x, top, breit in FAELLE:
        ys = fallbahn(x, top)
        ys = [(ys[0][0] - 9, top + 0.4), (ys[0][0] - 3, top + 0.3)] + ys
        for lage in range(3):   # Eckenfarbe R = Dichte: am Rand 0, das Material franst dort aus
            n = 22
            vs, dichte = [], []
            for i, (yy, z) in enumerate(ys):
                k = i / len(ys)
                w = breit * (0.55 + 0.75 * k + 0.35 * noise.noise(Vector((z * 0.07, x, lage)))) * (1, 0.7, 0.4)[lage]
                mitte = x + (0, -0.16, 0.2)[lage] * breit * (0.4 + k) + 1.5 * noise.noise(Vector((z * 0.045, lage * 3.0, x)))
                for j in range(n + 1):
                    u = 2 * j / n - 1
                    f = noise.noise(Vector((u * 5 + lage * 7, z * 0.05, 4))) * 1.1 + noise.noise(Vector((u * 14, z * 0.1, lage))) * 0.45
                    vs.append((mitte + u * w / 2, yy + lage * 0.45 + f - 1.8 * u ** 4, z))
                    dichte.append((1 - u * u) * min(1.0, 0.5 + 4 * k))
            m = n + 1
            fs = [[i * m + j + 1, i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1] for i in range(len(ys) - 1) for j in range(n)]
            t.add(vs, fs, "Wasserfall", smooth=True)
            t.c[-len(fs):] = [tuple((dichte[e], 0.5, 0.5) for e in f) for f in fs]
        yy = ys[-1][0]
        for i in range(40):   # Schaum am Fuß
            a, q = hs.rng.uniform(0, T2), hs.rng.uniform(0, 1) ** 0.6 * breit
            r = hs.rng.uniform(0.5, 1.7)
            t.lathe([(r, SEE - 0.3), (r * 0.8, SEE + r * 0.35), (r * 0.3, SEE + r * 0.55)], x + q * math.cos(a), yy + 0.6 * q * math.sin(a), 10, "Wasserfall", (0.9, 0.5, 0.5))
    return t


def zauberhut(t, cx, cy, z0, h, r, knick=0.0, richtung=0.0, segs=14, mat="Kupfer"):
    """Verspielter Spitzhelm: breite Krempe, geschwungen, Spitze kippt um knick (m) zur Seite."""
    n = 26
    ringe = []
    for i in range(n + 1):
        k = i / n
        rr = r * ((1 - k) ** 1.25 * 0.86 + 0.14 * max(0, 1 - k * 7)) + 0.07
        s = knick * (k ** 2.2 - 0.35 * math.sin(math.pi * k) ** 2)
        ringe.append((Vector((cx + s * math.cos(richtung), cy + s * math.sin(richtung), z0 + h * k - abs(knick) * 0.28 * k ** 4)), rr))
    for lage in range(n):   # jede Lage steht unten etwas über: Schuppenringe
        (pa, ra), (pb, rb) = ringe[lage], ringe[lage + 1]
        for e in range(segs):
            a0, a1 = T2 * (e + 0.5 * (lage % 2)) / segs, T2 * (e + 1 + 0.5 * (lage % 2)) / segs
            am = (a0 + a1) / 2
            u = lambda p, q, a: (p.x + q * math.cos(a), p.y + q * math.sin(a), p.z)
            vs = [u(pa, ra * 1.035 + 0.05, a0), u(pa - Vector((0, 0, 0.25)), ra * 1.045 + 0.08, am), u(pa, ra * 1.035 + 0.05, a1), u(pb, rb, a1), u(pb, rb * 1.01, am), u(pb, rb, a0)]
            t.add(vs, [[0, 1, 4, 5], [1, 2, 3, 4]], mat, stein_farbe())
    t.lathe([(0.3, z0 - 0.2), (r * 1.04, z0 - 0.15), (r * 1.04, z0 + 0.05)], cx, cy, segs * 2, "Holz")
    p = ringe[-1][0]
    t.lathe([(0.06, p.z - 0.3), (0.42, p.z + 0.25), (0.42, p.z + 0.5), (0.06, p.z + 1.0), (0.04, p.z + 2.4)], p.x, p.y, 10, "DingGold")


def erker(t, a, z, h, R, r, dach, knick=0.0, cx=0.0, cy=0.0):
    """Türmchen auf Kragstein am Turmschaft."""
    x, y = cx + (R + r * 0.5) * math.cos(a), cy + (R + r * 0.5) * math.sin(a)
    k = r / 1.6
    t.lathe([(0.15, z - 5 * k), (0.55 * k, z - 4 * k), (0.65 * k, z - 3.6 * k), (1.05 * k, z - 2.4 * k), (1.2 * k, z - 2 * k), (1.65 * k, z - 0.8 * k), (r + 0.25, z - 0.3), (r + 0.25, z)], x, y, 18, "Zier")
    rund(t, r, z, z + h, 14, 0.65, x, y)
    band(t, r, z + h - 0.3, 0.45, 0.3, 24, x, y)
    n = max(5, round(r * 3))
    for i in range(n):
        fenster_auf(t, r * 0.42, z + h - 3.4, z + h - 1.7, a - 1.7 + 3.4 * i / (n - 1), r, x, y)
    if h > 8:
        band(t, r, z + h * 0.42, 0.45, 0.3, 24, x, y)
        fenster_auf(t, r * 0.4, z + 1.8, z + 3.2, a, r, x, y)
    zauberhut(t, x, y, z + h + 0.1, dach, r + 0.55, knick, a, 10)


def wendelgang(t, R, z0, umlaeufe, steigung, a0=0.0):
    """Überdachter Gang, der sich außen um den Turm schraubt: Kragstein, Boden, Brüstung, Säulen, Kupferdach."""
    n = 36
    for i in range(int(n * umlaeufe)):
        a, z = a0 + T2 * i / n, z0 + steigung * i / n
        m = Teil()
        w = T2 * (R + 2.4) / n * 0.5
        for k, (d, zz) in enumerate(((0.7, -1.7), (1.3, -1.1), (1.9, -0.55))):
            m.box(-0.35, 0.35, -d, 0.2, zz, zz + 0.52, "Zier", 0.05)
        m.box(-w, w, -2.4, 0.2, -0.05, 0.3, "Zier", 0.04, stein_farbe())
        m.box(-w, w, -2.4, -2.05, 0.3, 1.35, "Stein", 0.04, stein_farbe())
        m.box(-w, w, -2.5, -1.95, 1.35, 1.55, "Zier", 0.04)
        m.lathe([(0.24, 1.55), (0.15, 1.75), (0.14, 3.3), (0.26, 3.6)], 0, -2.22, 8, "Zier")
        m.box(-w, w, -2.45, -2.0, 3.6, 3.95, "Zier", 0.04, stein_farbe())
        vs = [(-w, -2.75, 3.95), (w, -2.75, 3.95), (w, 0.1, 5.3), (-w, 0.1, 5.3), (-w, -2.75, 3.8), (w, -2.75, 3.8), (w, 0.1, 5.1), (-w, 0.1, 5.1)]
        fs = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [3, 0, 4, 7]]
        m.add(vs, orient(vs, fs, Vector((0, -1.3, 4.5))), "Kupfer", stein_farbe())
        if i % 3 == 1:   # Licht im Gang
            b = bogen(0.8, 2.3, 1.0, 6, 0.9, 0)
            m.add([(x, -0.08, z_) for x, z_ in b], [list(range(len(b)))[::-1]], "Glas", (hs.rng.random(), 0.5, 0.5))
        t.join(gedreht(m, a + math.pi / 2, (R * math.cos(a), R * math.sin(a), z)))


def rosette(t, a, z, r, R, cx=0.0, cy=0.0):
    """Großes Rundfenster auf dem Turmschaft."""
    m = Teil()
    kreis = lambda q, n, x=0.0, zz=z: [(x + q * math.cos(T2 * k / n), zz + q * math.sin(T2 * k / n)) for k in range(n)]
    m.add([(x, -0.5, zz) for x, zz in kreis(r, 40)], [list(range(40))], "Glas", (0.5, 0.5, 0.5))
    m.sweep(kreis(r, 40), [(-0.15, 0.9), (-0.15, -0.75), (0.25, -1.0), (0.65, -0.85), (0.8, 1.6)], "Zier", closed=True)
    m.sweep(kreis(r * 0.25, 20), [(-0.12, -0.45), (-0.12, -0.72), (0.12, -0.72), (0.12, -0.45)], "Zier", closed=True)
    for k in range(12):
        b = T2 * k / 12
        _stab(m, Vector((r * 0.25 * math.cos(b), -0.6, z + r * 0.25 * math.sin(b))), Vector((r * math.cos(b), -0.6, z + r * math.sin(b))), 0.09, "Zier")
    t.join(gedreht(m, a + math.pi / 2, (cx + R * math.cos(a), cy + R * math.sin(a), 0)))


def himmelsturm():
    """Wahrzeichen: 20 m dick, 98 m Schaft, Laternengeschoss, 46 m Helm. Gesamt rund 165 m."""
    saat(113)
    t = Teil()
    R, H = 10.0, 98.0
    rund(t, R + 3.5, 0, 16, 40, 1.0, r1=R + 0.4)
    rund(t, R, 16, H, 36, 0.95)
    for i in range(10):   # Strebepfeiler am Fuß
        a = T2 * i / 10
        p = Teil()
        for z0, z1, d in ((0, 12, 6.0), (12, 21, 3.6), (21, 28, 1.7)):
            p.join(_pfeiler(0, 1.9, z0, z1, d))
            platte_schraeg(p, 0, 2.0, z1, d)
        t.join(gedreht(p, a + math.pi / 2, (R * math.cos(a), R * math.sin(a), 0)))
        ab.fiale(t, (R + 2.6) * math.cos(a), (R + 2.6) * math.sin(a), 21.4, 6.5, 1.1)
        fenster_auf(t, 2.0, 6, 11.5, a + T2 / 20, R + 1.7, lichter=2)
    wendelgang(t, R, 30, 1.6, 21.0, 0.5)
    for z in (15.6, 28.5, 71.0, 86.0):
        band(t, R, z, 0.8, 0.6, 48)
    for k in range(26):
        z = 31 + k * 1.5
        a = 0.5 + math.pi + T2 * (z - 30) / 21
        fenster_auf(t, 1.3, z, z + 2.4, a, R, glas="Glas" if hs.rng.random() < 0.8 else "GlasDunkel")
    for i in range(4):
        rosette(t, T2 * (i + 0.5) / 4, 79, 4.0, R)
        fenster_auf(t, 1.5, 74.5, 80.0, T2 * i / 4, R)
    for i in range(20):   # Blendarkade unter der Krone
        fenster_auf(t, 1.7, 88.5, 92.5, T2 * i / 20, R, glas="Glas" if i % 3 else "GlasDunkel")
    kranz(t, R, H, h=2.0, n=36)
    rund(t, R - 2.2, H + 0.3, H + 15, 28, 0.9)
    for i in range(12):
        a = T2 * i / 12
        fenster_auf(t, 2.3, H + 2.5, H + 9.5, a, R - 2.2, lichter=2)
        p = Teil()
        p.join(_pfeiler(0, 0.8, H + 0.5, H + 11.5, 1.0))
        platte_schraeg(p, 0, 0.9, H + 11.5, 1.0)
        t.join(gedreht(p, a + T2 / 24 + math.pi / 2, ((R - 2.2) * math.cos(a + T2 / 24), (R - 2.2) * math.sin(a + T2 / 24), 0)))
    band(t, R - 2.2, H + 14.6, 1.0, 1.2, 48)
    zauberhut(t, 0, 0, H + 15.6, 47, R + 0.2, 2.6, 2.0, 26)
    for i in range(6):   # Gauben im Helm
        a = T2 * i / 6 + 0.2
        x, y, z = 6.7 * math.cos(a), 6.7 * math.sin(a), H + 19.5
        rund(t, 1.0, z, z + 3.2, 10, 0.6, x, y)
        fenster_auf(t, 0.9, z + 0.8, z + 2.0, a, 1.0, x, y)
        zauberhut(t, x, y, z + 3.2, 5.5, 1.45, 0.4, a, 8)
    for a, z, h, r, d, k in ((0.35, 62, 27, 2.7, 17, 1.6), (2.2, 70, 34, 3.2, 21, -1.8), (3.7, 52, 22, 2.4, 14, 1.4), (5.1, 78, 16, 2.2, 13, 1.8), (4.4, 88, 24, 1.7, 12, -1.0), (1.3, 84, 14, 1.9, 11, 1.4)):
        erker(t, a, z, h, R, r, d, k)
    return t


def krummturm():
    """Verspielter Wohnturm: schlanker Schaft, breites Fachwerk-Obergeschoss, krummer Zauberhut."""
    saat(114)
    t = Teil()
    R, H = 4.2, 27.0
    rund(t, R + 1.2, 0, 8, 22, 0.8, r1=R)
    rund(t, R, 8, H, 20, 0.75)
    for z in (7.8, 18.5):
        band(t, R, z, 0.5, 0.4, 32)
    for k in range(7):
        z = 3 + k * 3.2
        fenster_auf(t, 0.95, z, z + 1.7, 0.6 + k * 0.95, R + (0.8 if z < 6 else 0))
    n, A = 12, R + 2.1
    for i in range(n):   # Obergeschoss: Kopfbänder, Balken, Putz, Fenster
        a = T2 * i / n
        m = Teil()
        w = A * math.tan(math.pi / n)
        _stab(m, Vector((0, A - R, H - 4.2)), Vector((0, 0.3, H - 0.2)), 0.2, "Holz")
        m.box(-w, w, -0.12, 0.3, H, H + 7, "Zier", 0.01, (0.85, 0.75, 0.5))
        for x0, x1, z0, z1 in ((-w, w, H - 0.3, H + 0.25), (-w, w, H + 1.7, H + 2.0), (-w, w, H + 6.6, H + 7.1), (-w - 0.05, -w + 0.3, H, H + 7), (w - 0.3, w + 0.05, H, H + 7)):
            m.box(x0, x1, -0.3, 0.2, z0, z1, "Holz", 0.03)
        for s in (-1, 1):
            _stab(m, Vector((s * w * 0.85, -0.18, H + 0.3)), Vector((s * w * 0.15, -0.18, H + 1.7)), 0.1, "Holz")
        fenster_auf(m, w * 1.05, H + 2.4, H + 4.6, -math.pi / 2, 0.1, lichter=2)
        t.join(gedreht(m, a + math.pi / 2, (A * math.cos(a), A * math.sin(a), 0)))
    t.lathe([(R - 0.2, H - 0.1), (A, H - 0.1), (A, H + 0.1)], 0, 0, n * 2, "Holz")
    erker(t, 0.7, H + 3.5, 7.5, A, 1.7, 10, 1.6)
    erker(t, 3.6, H + 1.5, 6.0, A, 1.4, 8, -1.2)
    zauberhut(t, 0, 0, H + 7.1, 23, A + 1.5, 5.5, 3.9, 20)
    t.box(2.0, 3.2, -4.4, -3.2, H + 8, H + 14.5, "Stein", 0.06)   # Schornstein
    t.box(1.8, 3.4, -4.6, -3.0, H + 14.5, H + 14.9, "Zier", 0.05)
    return t


def kuppelturm():
    """Sternwarte: Rundbau mit Arkaden, Kupferkuppel mit goldenen Rippen und Fernrohr."""
    saat(115)
    t = Teil()
    R, H = 8.5, 30.0
    rund(t, R + 1.2, 0, 8, 32, 0.85, r1=R)
    rund(t, R, 8, H, 30, 0.8)
    for z in (7.8, 18.6, H - 0.8):
        band(t, R, z, 0.7, 0.5, 48)
    for i in range(12):
        a = T2 * i / 12
        fenster_auf(t, 1.9, 9.8, 15.5, a, R, lichter=2)
        fenster_auf(t, 2.3, 20.3, 26.0, a, R, lichter=2, glas="Glas" if i % 4 else "GlasDunkel")
        p = Teil()
        p.join(_pfeiler(0, 1.0, 0, 27, 1.5))
        platte_schraeg(p, 0, 1.1, 27, 1.5)
        t.join(gedreht(p, a + T2 / 24 + math.pi / 2, (R * math.cos(a + T2 / 24), R * math.sin(a + T2 / 24), 0)))
        ab.fiale(t, (R + 1.0) * math.cos(a + T2 / 24), (R + 1.0) * math.sin(a + T2 / 24), 27.4, 5.5, 0.8)
    kranz(t, R, H, h=1.2, n=30)
    rund(t, R - 0.8, H, H + 4, 28, 0.8)
    for i in range(16):
        fenster_auf(t, 1.0, H + 1.2, H + 2.6, T2 * i / 16, R - 0.8)
    band(t, R - 0.8, H + 3.7, 0.6, 0.7, 48)
    K = R - 0.3
    prof = [(K * math.cos(w) ** 0.92 + 0.02, H + 4.2 + K * 1.12 * math.sin(w)) for w in [math.pi / 2 * i / 18 for i in range(19)]]
    t.lathe(prof, 0, 0, 48, "Kupfer", (0.5, 0.5, 0.5))
    for i in range(16):
        a = T2 * i / 16
        for (ra, za), (rb, zb) in zip(prof[:-1], prof[1:]):
            _stab(t, Vector((ra * math.cos(a), ra * math.sin(a), za)), Vector((rb * math.cos(a), rb * math.sin(a), zb)), 0.13, "DingGold")
    d = Vector((math.cos(1.2) * 0.75, math.sin(1.2) * 0.75, 0.66))   # Fernrohr
    m = Vector((0, 0, H + 7))
    for l0, l1, r in ((5, 11, 1.15), (10.5, 15, 0.85), (14.7, 15.4, 1.05)):
        _stab(t, m + d * l0, m + d * l1, r, "DingGold")
    z = H + 4.2 + K * 1.12
    t.lathe([(1.6, z - 0.3), (1.6, z + 2.2), (1.9, z + 2.4), (1.2, z + 3.4), (0.2, z + 5.0), (0.05, z + 7.5)], 0, 0, 16, "DingGold")
    return t


def viadukt():
    """Hohe Bogenbrücke, 80 m lang, Gehweg auf 70 m, fünf Bögen mit Zwischenbögen. Entlang X."""
    saat(116)
    t = Teil()
    L, Z, n = 80.0, 70.0, 5
    w = L / n
    for s in (-1, 1):
        f = Teil()
        for i in range(n):
            cx = -L / 2 + w * (i + 0.5)
            b = bogen(w - 3.4, Z - 11.5, 0.62, 22, Z - 14, cx)
            f.sweep(b, profil(0.7, 0.4), "Zier", stones=3)
            bogensteine(f, b, 1.05, 0.7)
            for k in range(44):
                x0 = cx - w / 2 + w * k / 44
                xm = x0 + w / 88
                hoch = [zz for x, zz in b if abs(x - xm) < 0.5]
                u = max(hoch) if hoch and abs(xm - cx) < w / 2 - 1.7 else Z - 14
                zz = u
                while zz < Z - 1.0:
                    e = min(zz + 0.9, Z - 0.9)
                    f.box(x0 + 0.01, x0 + w / 44 - 0.01, 0.0, 0.5, zz, e - 0.015, "Stein", 0.02, stein_farbe())
                    zz = e
            f.sweep(bogen(w - 3.4, 34, 0.62, 18, None, cx), profil(0.6, 0.35), "Zier", stones=3)
            bogensteine(f, bogen(w - 3.4, 34, 0.62, 18, None, cx), 0.9, 0.6)
        gesims(f, -L / 2, L / 2, Z - 0.9, 0, 0.6, 0.5)
        for i in range(40):
            x = -L / 2 + L / 40 * (i + 0.5)
            f.box(x - 0.6, x + 0.6, -0.35, 0.15, Z - 0.2, Z + 1.3, "Stein", 0.04, stein_farbe())
        t.join(gedreht(f, 0 if s < 0 else math.pi, (0, s * 2.6, 0)))
    t.box(-L / 2, L / 2, -2.6, 2.6, Z - 1.2, Z - 0.3, "Pflaster", 0.02, (0.45, 0.4, 0.5))
    for i in range(n + 1):
        x = -L / 2 + w * i
        for k in range(62):
            t.box(x - 1.65, x + 1.65, -2.9, 2.9, k * 0.92, k * 0.92 + 0.9, "Stein", 0.05, stein_farbe())
        for s in (-1, 1):
            p = Teil()
            for z0, z1, d in ((0, 30, 1.9), (30, 54, 1.0)):
                p.join(_pfeiler(x, 2.2, z0, z1, d))
                platte_schraeg(p, x, 2.3, z1, d)
                for z in range(int(z0) + 2, int(z1) - 2, 4):
                    eckquader(p, x, 2.2, z, d)
            t.join(gedreht(p, 0 if s < 0 else math.pi, (0 if s < 0 else 2 * x, s * 2.9, 0)))
    return t


def runenring():
    """Schwebender Ring um den Helm des Himmelsturms: goldener Reif mit leuchtenden Runen. Ursprung = Ringmitte."""
    saat(117)
    t = Teil()
    R, n = 15.0, 120
    prof = [(-0.4, -1.5), (0.4, -1.5), (0.5, 0.0), (0.4, 1.5), (-0.4, 1.5), (-0.5, 0.0)]
    vs = [((R + u) * math.cos(T2 * i / n), (R + u) * math.sin(T2 * i / n), z) for i in range(n) for u, z in prof]
    fs = [[i * 6 + k, ((i + 1) % n) * 6 + k, ((i + 1) % n) * 6 + (k + 1) % 6, i * 6 + (k + 1) % 6] for i in range(n) for k in range(6)]
    t.add(vs, fs, "DingGold", (0.5, 0.4, 0.5))
    for i in range(24):   # eigene Runen aus Strichen, außen und innen
        a = T2 * i / 24
        striche = [((0, -0.62), (0, 0.62))] + hs.rng.sample([((0, 0.6), (0.4, 0.2)), ((0, 0.1), (0.4, 0.5)), ((0, 0.0), (-0.4, 0.4)), ((0, -0.6), (0.4, -0.2)), ((0, -0.1), (-0.4, -0.5)), ((-0.4, 0.0), (0.4, 0.0))], 2)
        for seite in (0.55, -0.55):
            p = lambda q: Vector(((R + seite) * math.cos(a + q[0] * 2.0 / R), (R + seite) * math.sin(a + q[0] * 2.0 / R), q[1] * 1.7))
            for s0, s1 in striche:
                _stab(t, p(s0), p(s1), 0.13, "RuneFern")
    return t


def tanne(n, h):
    """Bergtanne: Zweige aus Nadelfächern, für die Ferne gebaut (Kulisse, ohne Wind)."""
    def bau():
        saat(120 + n)
        t, r = Teil(), hs.rng
        t.lathe([(h * 0.018, -1.0), (h * 0.013, h * 0.4), (0.02, h)], 0, 0, 7, "Holz")
        lagen = 24
        for i in range(lagen):
            k = i / lagen
            z = h * (0.1 + 0.88 * k)
            l = h * 0.2 * (1 - k) ** 0.8 * r.uniform(0.8, 1.15) + 0.2
            m = max(5, round(11 * (1 - k)) + 3)
            for e in range(m):
                a = T2 * (e + r.random() * 0.7) / m + i
                c, s = math.cos(a), math.sin(a)
                q = l * r.uniform(0.75, 1.1)
                for j in range(5):   # Fächer entlang des Zweigs, Spitzen hängen
                    u0, u1 = q * j / 5, q * (j + 1.5) / 5
                    w = q * 0.24 * (1.15 - j / 5)
                    z0, z1 = z - u0 * 0.35, z - u1 * 0.42 - 0.05
                    for v in (-1, 1):
                        pk = [(u0 * c, u0 * s, z0), (u1 * c - v * w * s, u1 * s + v * w * c, z1 - w * 0.45), (u1 * c * 1.03, u1 * s * 1.03, z1)]
                        t.add(pk, [[0, 1, 2] if v < 0 else [0, 2, 1]], "Nadel", (r.random(), r.random(), k))
        return t
    return bau


TEILE = {"SM_Akad_Berg": berg, "SM_Akad_Uferweg": bergweg, "SM_Akad_Wasserfall": wasserfall, "SM_Akad_Himmelsturm": himmelsturm, "SM_Akad_Krummturm": krummturm,
         "SM_Akad_Kuppelturm": kuppelturm, "SM_Akad_Viadukt": viadukt, "SM_Akad_Runenring": runenring, "SM_Akad_Tanne_A": tanne(0, 14.0), "SM_Akad_Tanne_B": tanne(1, 11.0)}

if __name__ == "__main__":
    ab.main(TEILE)
