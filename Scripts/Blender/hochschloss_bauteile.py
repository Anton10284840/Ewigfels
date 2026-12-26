"""
Hochschloss hinter dem Akademie-Hof: Rundturm, große Halle, Terrassenmauer, Bogenbrücke. Eigene Arbeit.
Der Berg darunter und die großen Türme: bergschloss_bauteile.py.
Steht 50–150 m weg: große Quader, aufgesetzte Fenster ohne Ausschnitt. Helfer aus akademie_bauteile.py.
Danach im Editor: Scripts/Python/build_akademie.py import hof

  blender -b --factory-startup -P Scripts/Blender/hochschloss_bauteile.py -- <Zielordner> [Teil,Teil]
"""
import math
import os
import random
import sys

import bpy  # noqa: F401
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import akademie_bauteile as ab  # noqa: E402
from akademie_bauteile import Teil, _pfeiler, _stab, bogen, dachflaeche, fiale, gaube, gedreht, gesims, orient, platte_schraeg, profil, stein_farbe  # noqa: E402

rng = ab.rng
T2 = 2 * math.pi


def saat(n):
    global rng
    rng = ab.rng = random.Random(n)


def rund(t, r, z0, z1, segs, reihe=0.75, cx=0.0, cy=0.0, r1=None):
    """Runde Mauer aus gebogenen Quadern, r1 = Radius oben."""
    z, k = z0, 0
    r1 = r if r1 is None else r1
    while z < z1 - 0.05:
        h = min(reihe * rng.uniform(0.85, 1.15), z1 - z)
        rr = r + (r1 - r) * (z - z0) / (z1 - z0)
        for e in range(segs):
            a0 = (e + 0.5 * (k % 2)) * T2 / segs + 0.0035
            a1 = a0 + T2 / segs - 0.007
            o = rng.uniform(-0.03, 0.03) + (rng.choice((-0.09, 0.08, 0.12)) if rng.random() < 0.09 else 0.0)   # einzelne Steine stehen vor oder fehlen halb
            loop = [(cx + (rr + o) * math.cos(a), cy + (rr + o) * math.sin(a)) for a in (a0, (a0 + a1) / 2, a1)]
            loop += [(cx + (rr - 0.35) * math.cos(a), cy + (rr - 0.35) * math.sin(a)) for a in (a1, a0)]
            vs = [(x, y, z + 0.012) for x, y in loop] + [(x, y, z + h - 0.012) for x, y in loop]
            fs = [[0, 1, 6, 5], [1, 2, 7, 6], [2, 3, 8, 7], [4, 0, 5, 9], [0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]
            t.add(vs, orient(vs, fs, sum((Vector(v) for v in vs), Vector()) / 10), "Stein", stein_farbe())
        z += h
        k += 1
    t.lathe([(r - 0.06, z0), (r1 - 0.06, z1)], cx, cy, segs, "Moertel", (0.35, 0.4, 0.5))


def bogensteine(t, weg, breit, tief, mat="Zier"):
    """Keilsteine um einen Bogen (x, z): jeder ein eigener Quader, abwechselnd lang und kurz, leicht versetzt. Wand bei y = 0."""
    lang = [0.0]
    for a, b in zip(weg[:-1], weg[1:]):
        lang.append(lang[-1] + math.dist(a, b))

    def punkt(s):
        i = max(k for k in range(len(weg) - 1) if lang[k] <= s + 1e-6)
        q = min((s - lang[i]) / max(lang[i + 1] - lang[i], 1e-6), 1.0)
        (x0, z0), (x1, z1) = weg[i], weg[i + 1]
        n = Vector((-(z1 - z0), x1 - x0)).normalized()   # nach außen
        return Vector((x0 + (x1 - x0) * q, z0 + (z1 - z0) * q)), n
    n = max(3, round(lang[-1] / (0.62 * (breit / 0.5) ** 0.4)))
    for i in range(n):
        (pa, na), (pb, nb) = punkt(lang[-1] * i / n + 0.012), punkt(lang[-1] * (i + 1) / n - 0.012)
        b = breit * (1.0 if i % 2 else 0.68) * rng.uniform(0.93, 1.1)
        y0, y1 = -tief * rng.uniform(0.3, 0.42) - 0.05, 0.12
        vs = [(q.x, y, q.y) for y in (y0, y1) for q in (pa - na * 0.06, pb - nb * 0.06, pb + nb * b, pa + na * b)]
        t.add(vs, orient(vs, [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], sum((Vector(v) for v in vs), Vector()) / 8), mat, stein_farbe(0.9))


def eckquader(t, x, w, z, d):
    """Ein Paar kräftige Läufer an den Kanten eines Pfeilers der Breite w und Tiefe d."""
    for s in (-1, 1):
        for k in range(3):
            l = (0.62, 0.4)[k % 2] * rng.uniform(0.9, 1.1)
            a, b = sorted((x + s * (w / 2 + 0.05), x + s * (w / 2 + 0.05 - l)))
            t.box(a, b, -d - 0.06, -d + 0.7, z + k * 0.5, z + k * 0.5 + 0.47, "Zier", 0.04, stein_farbe(0.9))


def helm(t, cx, cy, z0, h, r, segs=8, mat="Kupfer"):
    """Spitzhelm aus dem Baukasten, dazu überlappende Kupferbahnen quer zum Falz, je Bahn eigener Ton."""
    ab.helm(t, cx, cy, z0, h, r, segs, mat)
    lagen = max(6, round(h / 1.5))
    radius = lambda k: max(r * (1 - k) ** 1.08 * (1 + 0.14 * max(0, 0.12 - k) / 0.12), 0.05)
    for i in range(lagen - 1):
        k0, k1 = i / lagen, (i + 0.93) / lagen
        for s in range(segs):
            a0, a1 = math.pi / segs + T2 * s / segs, math.pi / segs + T2 * (s + 1) / segs
            if rng.random() < 0.25:
                continue
            q = lambda k, a, o: (cx + (radius(k) + o) * math.cos(a), cy + (radius(k) + o) * math.sin(a), z0 + h * k)
            t.add([q(k0, a0, 0.09), q(k0, a1, 0.09), q(k1, a1, 0.03), q(k1, a0, 0.03), q(k0, a0, 0), q(k0, a1, 0)], [[0, 1, 2, 3], [4, 5, 1, 0]], mat, stein_farbe(0.9))


def band(t, r, z, h=0.6, d=0.45, segs=40, cx=0.0, cy=0.0):
    t.lathe([(r - 0.05, z), (r + d * 0.5, z + h * 0.2), (r + d, z + h * 0.55), (r + d, z + h * 0.75), (r + d * 0.3, z + h), (r - 0.05, z + h)], cx, cy, segs, "Zier")


def fenster_auf(t, w, z0, spring, winkel, r, cx=0.0, cy=0.0, glas="Glas", lichter=1):
    """Leuchtendes Spitzbogenfenster, auf die Mauer gesetzt (Richtung winkel, Abstand r)."""
    m = Teil()
    b = bogen(w, spring, 1.0, 10, z0, 0)
    m.add([(x, -0.06, z) for x, z in b], [list(range(len(b)))[::-1]], glas, (rng.random(), rng.random(), rng.random()))
    m.sweep(b, [(0, 0.2), (0, -0.16), (0.12, -0.3), (0.3, -0.24), (0.36, 0.2)], "Zier", stones=3)
    m.box(-w / 2 - 0.4, w / 2 + 0.4, -0.38, 0.2, z0 - 0.3, z0, "Zier", 0.05)
    lw = w / max(lichter, 1)
    for i in range(1, lichter):
        x = -w / 2 + lw * i
        m.box(x - 0.07, x + 0.07, -0.2, -0.02, z0, spring + w * 0.35, "Zier", 0.02)
    if lichter > 1:
        for i in range(lichter):
            m.sweep(bogen(lw - 0.05, spring - 0.1, 0.85, 7, z0, -w / 2 + lw * (i + 0.5)), [(-0.05, -0.04), (-0.05, -0.16), (0.05, -0.16), (0.05, -0.04)], "Zier")
    t.join(gedreht(m, winkel + math.pi / 2, (cx + r * math.cos(winkel), cy + r * math.sin(winkel), 0)))


def kranz(t, r, z, cx=0.0, cy=0.0, h=1.6, n=None):
    """Auskragender Wehrgang: Konsolen, Boden, Zinnen."""
    n = n or max(10, round(T2 * r / 1.7))
    aus = r + 0.9
    for i in range(n):
        a = T2 * i / n
        for k, (d, zz) in enumerate(((0.35, -1.5), (0.65, -1.0), (0.95, -0.5))):
            m = Teil()
            m.box(-0.26, 0.26, -d, 0.2, z + zz, z + zz + 0.48, "Zier", 0.05)
            t.join(gedreht(m, a + math.pi / 2, (cx + r * math.cos(a), cy + r * math.sin(a), 0)))
        m = Teil()
        m.box(-0.5 * T2 * aus / n * 0.62, 0.5 * T2 * aus / n * 0.62, -0.35, 0.15, z + 0.9, z + 0.9 + h, "Stein", 0.06, stein_farbe())
        m.box(-0.5 * T2 * aus / n * 0.7, 0.5 * T2 * aus / n * 0.7, -0.45, 0.25, z + 0.9 + h, z + 1.1 + h, "Zier", 0.05)
        t.join(gedreht(m, a + math.pi / 2, (cx + aus * math.cos(a), cy + aus * math.sin(a), 0)))
    t.lathe([(r - 0.1, z - 0.05), (aus + 0.3, z - 0.02), (aus + 0.36, z + 0.2), (aus + 0.25, z + 0.35), (aus + 0.25, z + 0.95), (aus - 0.3, z + 0.95), (aus - 0.3, z + 0.3), (r - 1.0, z + 0.3)], cx, cy, 40, "Stein", (0.5, 0.5, 0.5))


def rundturm():
    """Hauptturm: 11 m dick, 58 m Schaft, 26 m Kupferhelm, drei angesetzte Türmchen."""
    saat(101)
    t = Teil()
    R, H = 5.5, 58.0
    rund(t, R + 1.0, 0, 9, 26, 0.85, r1=R)
    rund(t, R, 9, H, 24, 0.8)
    for z in (8.8, 22.0, 36.0, 48.0):
        band(t, R, z)
    for k, z in enumerate((12.0, 17.0, 25.0, 30.5, 39.0, 43.5)):
        for i in range(4):
            fenster_auf(t, 1.1, z, z + 2.0, T2 * (i / 4 + 0.09 * k), R, glas="Glas" if rng.random() < 0.7 else "GlasDunkel")
    for i in range(8):   # Laternengeschoss: ringsum hohe Fenster
        fenster_auf(t, 2.0, 50.2, 54.0, T2 * i / 8, R, lichter=2)
    kranz(t, R, H)
    rund(t, R - 0.9, H + 0.3, H + 5.0, 20, 0.75)
    for i in range(8):
        fenster_auf(t, 1.2, H + 1.4, H + 3.2, T2 * (i + 0.5) / 8, R - 0.9)
    band(t, R - 0.9, H + 4.8, 0.7, 0.7)
    helm(t, 0, 0, H + 5.4, 26, R - 0.1, 12)
    for a, zz, hh in ((0.6, 34.0, 20.0), (2.75, 41.0, 19.0), (4.7, 28.0, 17.0)):   # Türmchen auf Kragstein
        cx, cy, r = (R + 0.9) * math.cos(a), (R + 0.9) * math.sin(a), 1.75
        t.lathe([(0.15, zz - 5.0), (0.5, zz - 4.0), (0.6, zz - 3.6), (1.0, zz - 2.4), (1.15, zz - 2.0), (1.6, zz - 0.8), (r + 0.25, zz - 0.3), (r + 0.25, zz)], cx, cy, 18, "Zier")
        rund(t, r, zz, zz + hh, 12, 0.65, cx, cy)
        for z in (zz + hh * 0.45, zz + hh - 0.3):
            band(t, r, z, 0.45, 0.3, 24, cx, cy)
        for i in range(5):
            fenster_auf(t, 0.65, zz + hh - 3.6, zz + hh - 1.9, a - 1.6 + i * 0.8, r, cx, cy)
        fenster_auf(t, 0.55, zz + 3.5, zz + 5.0, a, r, cx, cy)
        helm(t, cx, cy, zz + hh + 0.1, 9.5, r + 0.35)
    return t


def schlankturm():
    """Schlanker Treppenturm: 6 m dick, 42 m Schaft, 18 m Helm."""
    saat(102)
    t = Teil()
    R, H = 3.0, 42.0
    rund(t, R + 0.5, 0, 6, 18, 0.75, r1=R)
    rund(t, R, 6, H, 16, 0.7)
    for z in (5.8, 18.0, 30.0):
        band(t, R, z, 0.5, 0.35, 28)
    for k in range(9):   # Fenster folgen der Wendeltreppe
        z = 8.0 + k * 3.0
        for s in (0, math.pi):
            fenster_auf(t, 0.75, z, z + 1.5, k * 0.7 + s, R)
    kranz(t, R, H - 5.5)
    for i in range(6):
        fenster_auf(t, 1.0, H - 3.6, H - 1.6, T2 * i / 6, R)
    band(t, R, H - 0.3, 0.6, 0.6, 28)
    helm(t, 0, 0, H + 0.2, 18, R + 0.6, 10)
    return t


def halle():
    """Große Halle: 34 x 16 m, 30 m Traufe, 48 m First. Giebel mit Rosette zeigt nach -Y (Hof)."""
    saat(103)
    t = Teil()
    B, L, H, F = 16.0, 34.0, 30.0, 18.0
    front = Teil()
    front.join(ab.quader_wand(-B / 2, B / 2, 0, H, row=0.8))
    z = H   # Giebel aus Quaderreihen
    while z < H + F - 0.8:
        w = B / 2 * (1 - (z - H) / F)
        front.join(ab.quader_wand(-w, w, z, z + 0.8, row=0.8))
        z += 0.8
    vs = [(-B / 2, 0.06, 0), (B / 2, 0.06, 0), (B / 2, 0.06, H), (0, 0.06, H + F), (-B / 2, 0.06, H)]
    front.add(vs, [[0, 1, 2, 3, 4]], "Moertel", (0.35, 0.4, 0.5))
    for x in (-4.6, 0.0, 4.6):
        fenster_auf(front, 3.2 if x == 0 else 2.6, 3.0, 13.0 if x == 0 else 11.0, -math.pi / 2, 0.0, x, 0, lichter=3 if x == 0 else 2)
        bogensteine(front, bogen(4.0 if x == 0 else 3.3, 13.0 if x == 0 else 11.0, 1.0, 12, 3.0, x), 0.6, 0.5)
    # Rosette: 9 m, zwölf Blätter
    cz, r = 24.0, 4.5
    kreis = lambda q, n, x=0.0, zz=cz: [(x + q * math.cos(T2 * k / n), zz + q * math.sin(T2 * k / n)) for k in range(n)]
    front.add([(x, -0.06, zz) for x, zz in kreis(r, 48)], [list(range(48))], "Glas", (0.5, 0.5, 0.5))
    front.sweep(kreis(r, 48), [(-0.15, 0.1), (-0.15, -0.3), (0.2, -0.55), (0.55, -0.4), (0.6, 0.1)], "Zier", closed=True)
    front.sweep(kreis(1.0, 24), [(-0.14, 0.0), (-0.14, -0.26), (0.14, -0.26), (0.14, 0.0)], "Zier", closed=True)
    for k in range(12):
        a = T2 * k / 12
        _stab(front, Vector((math.cos(a), -0.14, cz + math.sin(a))), Vector((3.0 * math.cos(a), -0.14, cz + 3.0 * math.sin(a))), 0.1, "Zier")
        a += T2 / 24
        front.sweep(kreis(0.72, 16, 3.55 * math.cos(a), cz + 3.55 * math.sin(a)), [(-0.09, 0.0), (-0.09, -0.24), (0.09, -0.24), (0.09, 0.0)], "Zier", closed=True)
    fenster_auf(front, 1.5, H + 3.5, H + 7.0, -math.pi / 2, 0.0, 0, 0, lichter=2)
    for z in (1.8, 17.6, H):
        gesims(front, -B / 2, B / 2, z, 0, 0.6, 0.5)
    for s in (-1, 1):   # Giebelkante und Eckstreben
        a, b = Vector((s * (B / 2 + 0.3), -0.1, H - 0.2)), Vector((0, -0.1, H + F + 0.3))
        _stab(front, a, b, 0.42, "Zier")
        for k in range(1, 9):
            p = a.lerp(b, k / 9)
            fiale(front, p.x, -0.1, p.z + 0.1, 1.7, 0.45)
        for z0, z1, d in ((0, 12, 2.6), (12, 22, 1.8), (22, 29, 1.1)):
            front.join(_pfeiler(s * (B / 2 - 0.8), 1.8, z0, z1, d))
            platte_schraeg(front, s * (B / 2 - 0.8), 1.9, z1, d)
        fiale(front, s * (B / 2 - 0.8), -0.5, 29.6, 8.0, 1.5)
    fiale(front, 0, 0, H + F, 5.0, 0.9)
    t.join(front)
    t.join(gedreht(front, math.pi, (0, L, 0)))
    joch = L / 5
    seite = Teil()
    seite.join(ab.quader_wand(-L / 2, L / 2, 0, H, row=0.8))
    seite.box(-L / 2, L / 2, 0.05, 0.4, 0, H, "Moertel", 0.001, (0.35, 0.4, 0.5))
    for i in range(5):
        x = -L / 2 + joch * (i + 0.5)
        fenster_auf(seite, 3.0, 9.0, 21.0, -math.pi / 2, 0.0, x, 0, lichter=2)
        bogensteine(seite, bogen(3.7, 21.0, 1.0, 12, 9.0, x), 0.55, 0.5)
        fenster_auf(seite, 1.4, 3.0, 5.0, -math.pi / 2, 0.0, x, 0)
    for i in range(6):
        x = -L / 2 + joch * i
        for z0, z1, d in ((0, 11, 3.0), (11, 20, 2.0), (20, 27, 1.1)):
            seite.join(_pfeiler(x, 1.3, z0, z1, d))
            platte_schraeg(seite, x, 1.4, z1, d)
        fiale(seite, x, -0.6, 28.0, 6.0, 0.9)
    for z in (1.8, 7.6, H):
        gesims(seite, -L / 2, L / 2, z, 0, 0.6, 0.5)
    t.join(gedreht(seite, math.pi / 2, (B / 2, L / 2, 0)))
    t.join(gedreht(seite, -math.pi / 2, (-B / 2, L / 2, 0)))
    for s in (-1, 1):
        d = Teil()
        dachflaeche(d, -L / 2 + 0.3, L / 2 - 0.3, -B / 2 - 0.5, H + 0.1, 0, H + F)
        for i in range(4):
            gaube(d, -L / 2 + joch * (i + 1), -B / 2 + 2.2, H + 6.0)
        d.add([(-L / 2, -B / 2 - 0.3, H), (L / 2, -B / 2 - 0.3, H), (L / 2, 0, H + F - 0.2), (-L / 2, 0, H + F - 0.2)], [[0, 1, 2, 3]], "Moertel", (0.2, 0.4, 0.5))
        t.join(gedreht(d, s * math.pi / 2, (0, L / 2, 0)))
    # Dachreiter
    rund(t, 1.7, H + F - 2.5, H + F + 5.0, 12, 0.6, 0, L / 2)
    for i in range(6):
        fenster_auf(t, 0.8, H + F + 1.2, H + F + 3.2, T2 * i / 6, 1.7, 0, L / 2)
    band(t, 1.7, H + F + 4.8, 0.5, 0.45, 24, 0, L / 2)
    helm(t, 0, L / 2, H + F + 5.3, 14, 2.2)
    return t


def terrasse():
    """Stützmauer, 20 m breit, 22 m hoch, mit hohen Blendbögen und Brüstung. Front nach -Y, Boden 12 m tief."""
    saat(104)
    t = Teil()
    B, H = 20.0, 22.0
    t.join(ab.quader_wand(-B / 2, B / 2, 0, H, row=0.85))
    t.box(-B / 2, B / 2, 0.05, 12.0, H - 1.0, H - 0.05, "Moertel", 0.001, (0.45, 0.4, 0.5))
    t.box(-B / 2, B / 2, 0.05, 0.5, 0, H, "Moertel", 0.001, (0.35, 0.4, 0.5))
    for i in range(3):
        x = -B / 2 + B / 3 * (i + 0.5)
        b = bogen(4.4, 13.0, 0.9, 16, 1.0, x)
        t.sweep(b, profil(0.7, 0.45), "Zier", stones=4)
        bogensteine(t, b, 1.05, 0.75)
        fenster_auf(t, 1.6, 5.0, 9.0, -math.pi / 2, 0.0, x, 0, glas="Glas" if i != 1 else "GlasDunkel", lichter=2)
    for i in range(3):
        x = -B / 2 + B / 3 * i
        for z0, z1, d in ((0, 9, 2.6), (9, 18, 1.5)):
            t.join(_pfeiler(x, 1.5, z0, z1, d))
            platte_schraeg(t, x, 1.6, z1, d)
            for z in (z0 + 1.0, z0 + 4.0, z0 + 7.0):
                eckquader(t, x, 1.5, z, d)
        fiale(t, x, -0.4, H + 1.4, 3.5, 0.8)
    gesims(t, -B / 2, B / 2, H - 0.4, 0, 0.7, 0.6)
    for i in range(12):
        x = -B / 2 + B / 12 * (i + 0.5)
        t.box(x - 0.5, x + 0.5, -0.45, 0.05, H + 0.3, H + 1.7, "Stein", 0.05, stein_farbe())
    return t


def bruecke():
    """Verbindungsbrücke, 24 m lang, Gehweg auf 30 m, zwei Bögen und Mittelpfeiler. Entlang X."""
    saat(105)
    t = Teil()
    L, Z = 24.0, 30.0
    for s in (-1, 1):
        f = Teil()
        for m in (-1, 1):
            cx = m * L / 4
            b = bogen(L / 2 - 2.2, Z - 9.0, 0.62, 20, Z - 12.0, cx)
            f.sweep(b, profil(0.6, 0.35), "Zier", stones=3)
            bogensteine(f, b, 0.95, 0.6)
            for i in range(40):   # Zwickel: Streifen vom Bogen bis zum Gesims
                x0 = cx - L / 4 + L / 2 * i / 40
                xm = x0 + L / 160 * 2
                hoch = [zz for x, zz in b if abs(x - xm) < 0.45]
                u = max(hoch) if hoch and abs(xm - cx) < L / 4 - 1.1 else Z - 12.0
                if u < Z - 1.6:
                    f.box(x0 + 0.01, x0 + L / 80 * 1 + 0.29, 0.0, 0.5, u, Z - 0.9, "Stein", 0.02, stein_farbe())
        gesims(f, -L / 2, L / 2, Z - 0.9, 0, 0.5, 0.4)
        for i in range(14):
            x = -L / 2 + L / 14 * (i + 0.5)
            f.box(x - 0.55, x + 0.55, -0.3, 0.15, Z - 0.2, Z + 1.2, "Stein", 0.04, stein_farbe())
        t.join(gedreht(f, 0 if s < 0 else math.pi, (0, s * 2.0, 0)))
    t.box(-L / 2, L / 2, -2.0, 2.0, Z - 1.2, Z - 0.3, "Stein", 0.02, (0.45, 0.4, 0.5))
    for x in (-L / 2 + 0.6, 0, L / 2 - 0.6):
        t.box(x - 1.3, x + 1.3, -2.4, 2.4, 0, Z - 10.5, "Stein", 0.05, (0.45, 0.4, 0.5))
        for s in (-1, 1):
            p = _pfeiler(x, 2.2, 0, Z - 11.0, 0.7)
            t.join(gedreht(p, 0 if s < 0 else math.pi, (0 if s < 0 else 2 * x, s * 2.4, 0)))
    return t


def _rauschen(p):
    """Wertrauschen -1..1 für viele Punkte auf einmal (N, 3)."""
    import numpy as np
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    h = lambda dx, dy, dz: ((((i[:, 0] + dx) * 73856093) ^ ((i[:, 1] + dy) * 19349663) ^ ((i[:, 2] + dz) * 83492791)) * 2654435761 % 4294967296) / 2147483648.0 - 1
    m = lambda a, b, t: a + (b - a) * t
    return m(m(m(h(0, 0, 0), h(1, 0, 0), f[:, 0]), m(h(0, 1, 0), h(1, 1, 0), f[:, 0]), f[:, 1]),
             m(m(h(0, 0, 1), h(1, 0, 1), f[:, 0]), m(h(0, 1, 1), h(1, 1, 1), f[:, 0]), f[:, 1]), f[:, 2])


def fels_fein(gitter, gewicht, teiler=3, seite=1):
    """Noise Displacement: Punktgitter (I, J, 3) teiler-fach verfeinern und entlang der Normalen verformen.

    Grob Buckel und Klüfte, mittel Gesteinsbänke, fein Bruch. gewicht (I, J) 0..1: 0 bleibt, wie es ist (Anschluss an Bauten).
    """
    import numpy as np
    def feiner(a, achse):
        n = (a.shape[achse] - 1) * teiler
        u = np.arange(n + 1) / teiler
        i = np.minimum(u.astype(int), a.shape[achse] - 2)
        t = (u - i).reshape([-1 if k == achse else 1 for k in range(a.ndim)])
        return np.take(a, i, achse) * (1 - t) + np.take(a, i + 1, achse) * t
    p = feiner(feiner(np.asarray(gitter, float), 0), 1)
    w = feiner(feiner(np.asarray(gewicht, float), 0), 1)
    nr = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)) * seite
    nr /= np.maximum(np.linalg.norm(nr, axis=2, keepdims=True), 1e-6)
    q = p.reshape(-1, 3)
    grat = lambda s, o: 1 - 2 * np.abs(_rauschen(q / s + o))   # scharfe Grate, runde Mulden
    bank = q[:, 2] / 1.7 + _rauschen(q / 9.0) * 1.4
    d = 0.5 * grat(3.4, 11.3) + 0.24 * grat(1.5, 5.1) + 0.12 * _rauschen(q / 0.6)
    d += 0.38 * np.minimum((bank - np.floor(bank)) * 1.6, 1.0) * (1 - np.abs(nr.reshape(-1, 3)[:, 2])) - 0.3
    return p + nr * (d.reshape(p.shape[:2]) * w)[..., None]


def waldfels():
    """Steilhang rings um den Waldboden, vom Rand hinunter bis zum See. Ursprung wie waldboden()."""
    saat(107)
    from mathutils import noise
    t = Teil()
    rand = [(x * 2.5, -95.0, 0, -1) for x in range(60)] + [(150.0, -95.0 + y * 2.5, 1, 0) for y in range(77)] + [(150.0 - x * 2.5, 95.0, 0, 1) for x in range(1, 61)]
    vs, R = [], 16
    for x, y, nx, ny in rand:
        oben = ab.waldhoehe(x, y) - 0.15
        for k in range(R):
            a = k / (R - 1)
            n = noise.fractal(Vector((x, y, a * 40)) * 0.05, 0.9, 2.1, 5)
            d = 0.0 if k == 0 else 30 * a ** 1.5 + n * 7 * a + 2.5 * math.sin(a * 19 + n * 4)
            d = max(d, -0.5)
            vs.append((x + nx * d, y + ny * d, oben + (-42.0 - oben) * a))
    import numpy as np
    p = fels_fein(np.array(vs).reshape(len(rand), R, 3), [[min(k / 2.0, 1.0) for k in range(R)]] * len(rand), 4, -1)
    n, R = p.shape[:2]
    fs = [[i * R + k + 1, (i + 1) * R + k + 1, (i + 1) * R + k, i * R + k] for i in range(n - 1) for k in range(R - 1)]
    t.add(p.reshape(-1, 3).tolist(), fs, "Fels", (0.42, 0.45, 0.5), smooth=True)
    return t


if __name__ == "__main__":
    ab.main({"SM_Akad_Waldfels": waldfels, "SM_Akad_Rundturm": rundturm, "SM_Akad_Schlankturm": schlankturm, "SM_Akad_Halle": halle, "SM_Akad_Terrasse": terrasse, "SM_Akad_Bruecke": bruecke})
