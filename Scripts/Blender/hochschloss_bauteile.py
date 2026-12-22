"""
Hochschloss hinter dem Akademie-Hof: Rundturm, große Halle, Terrassenmauer, Bogenbrücke. Eigene Arbeit.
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
from akademie_bauteile import Teil, _pfeiler, _stab, bogen, dachflaeche, fiale, gaube, gedreht, gesims, helm, orient, platte_schraeg, profil, stein_farbe  # noqa: E402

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
            o = rng.uniform(-0.03, 0.03)
            loop = [(cx + (rr + o) * math.cos(a), cy + (rr + o) * math.sin(a)) for a in (a0, (a0 + a1) / 2, a1)]
            loop += [(cx + (rr - 0.35) * math.cos(a), cy + (rr - 0.35) * math.sin(a)) for a in (a1, a0)]
            vs = [(x, y, z + 0.012) for x, y in loop] + [(x, y, z + h - 0.012) for x, y in loop]
            fs = [[0, 1, 6, 5], [1, 2, 7, 6], [2, 3, 8, 7], [4, 0, 5, 9], [0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]
            t.add(vs, orient(vs, fs, sum((Vector(v) for v in vs), Vector()) / 10), "Stein", stein_farbe())
        z += h
        k += 1
    t.lathe([(r - 0.06, z0), (r1 - 0.06, z1)], cx, cy, segs, "Moertel", (0.35, 0.4, 0.5))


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
        fenster_auf(t, 1.6, 5.0, 9.0, -math.pi / 2, 0.0, x, 0, glas="Glas" if i != 1 else "GlasDunkel", lichter=2)
    for i in range(3):
        x = -B / 2 + B / 3 * i
        for z0, z1, d in ((0, 9, 2.6), (9, 18, 1.5)):
            t.join(_pfeiler(x, 1.5, z0, z1, d))
            platte_schraeg(t, x, 1.6, z1, d)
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


def fels():
    """Burgfelsen unter dem Hochschloss: zwei Stufen (21 und 42 m), fällt steil bis zum See (-42 m). Ursprung = Hofmitte, Blender-y = -Spiel-y."""
    saat(106)
    from mathutils import noise
    t = Teil()
    S = 2.5
    xs, ys = [-230 + S * i for i in range(67)], [-135 + S * i for i in range(109)]   # x bis -65 (hinter der ersten Stützmauer)

    def hoehe(x, y):
        n = noise.fractal(Vector((x, y, 3.0)) * 0.035, 0.9, 2.1, 5)
        g = -42.0
        for x0, x1, yb, top in ((-150, -60, 62, 21.4), (-150, -106.5, 41, 43.3)):
            if x > x1:   # vorne stehen die Stützmauern
                continue
            d = math.hypot(max(x0 - x, 0), max(abs(y) - yb, 0))
            stufe = d * 1.7 + 5.0 * math.sin(d * 0.33 + n * 3) + n * 9.0 * min(d / 6.0, 1.0)
            g = max(g, top - (max(stufe, 0.0) if d > 0 else 0.0))
        return g

    vs = [(x + (noise.noise(Vector((x, y, 9)) * 0.2) * 1.2 if x < -67 else 0.0), y, hoehe(x, y)) for x in xs for y in ys]
    n = len(ys)
    fs = [[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(len(xs) - 1) for j in range(n - 1)]
    t.add(vs, fs, "Stein", (0.3, 0.42, 0.5))
    return t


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
    fs = [[i * R + k, (i + 1) * R + k, (i + 1) * R + k + 1, i * R + k + 1] for i in range(len(rand) - 1) for k in range(R - 1)]
    t.add(vs, [f[::-1] for f in fs], "Stein", (0.3, 0.42, 0.5))
    return t


if __name__ == "__main__":
    ab.main({"SM_Akad_Waldfels": waldfels, "SM_Akad_Fels": fels, "SM_Akad_Rundturm": rundturm, "SM_Akad_Schlankturm": schlankturm, "SM_Akad_Halle": halle, "SM_Akad_Terrasse": terrasse, "SM_Akad_Bruecke": bruecke})
