"""
Innenräume der zweiten Mission (M102): Große Halle, Runentreppe, Turmzimmer. Baukasten wie akademie_bauteile.py.

  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/halle_bauteile.py -- <Ausgabeordner> [Teil,Teil]

Meter, Vorderseite -Y, Boden z = 0. Import: Scripts/Python/build_halle.py, Aufstellung: Scripts/Tools/turmwahl_welt.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import akademie_bauteile as ab  # noqa: E402
from akademie_bauteile import Teil, bogen, fenster, gedreht, gesims, kern, quader_wand, stein_farbe  # noqa: E402

for neu in ("Kerze", "StoffGlut", "StoffQuell", "StoffSturm", "StoffMoos", "Putz"):
    if neu not in ab.MI:
        ab.MI[neu] = len(ab.MATS)
        ab.MATS.append(neu)
T2 = 2 * math.pi
rng = random.Random(102)
JOCH, BREIT, HOCH = 6.0, 14.0, 8.0


def kerze(t, x, y, z, h=0.22, r=0.028):
    """Wachskerze mit Tropfen und Flamme."""
    t.lathe([(r * 1.5, z), (r * 1.2, z + 0.012), (r, z + 0.03), (r * 0.96, z + h), (r * 0.5, z + h + 0.004)], x, y, 10, "Putz")
    t.lathe([(0.002, z + h), (0.014, z + h + 0.028), (0.011, z + h + 0.05), (0.001, z + h + 0.09)], x, y, 8, "Kerze", cap=False)


def buendel(t, x, y, z0, z1, r=0.17):
    """Bündelpfeiler mit Sockel und Blattkapitell."""
    t.box(x - r * 2.6, x + r * 2.6, y - r * 2.4, y + 0.3, z0, z0 + 0.5, "Zier", 0.04)
    t.box(x - r * 2.2, x + r * 2.2, y - r * 2.0, y + 0.3, z0 + 0.5, z0 + 0.72, "Zier", 0.05)
    for dx, dy, q in ((0, -r * 0.9, 1.0), (-r * 1.25, 0, 0.7), (r * 1.25, 0, 0.7)):
        t.lathe([(r * q * 1.5, z0 + 0.72), (r * q * 1.5, z0 + 0.8), (r * q, z0 + 0.9), (r * q, z1 - 0.5), (r * q * 1.25, z1 - 0.46), (r * q * 1.05, z1 - 0.4), (r * q * 1.8, z1 - 0.08)], x + dx, y + dy, 16, "Zier")
        for i in range(8):   # Blätter
            a = T2 * i / 8
            m = Teil()
            m.pyramid(0, 0, 0, 0.2, 0.05, 4, "Zier")
            for v in m.v:
                t_ = v[2] / 0.2
                t.v.append((x + dx + math.cos(a) * (r * q * (1.15 + 0.6 * t_)) + v[0], y + dy + math.sin(a) * (r * q * (1.15 + 0.6 * t_)) + v[1], z1 - 0.42 + v[2] * 1.4))
            o = len(t.v) - len(m.v)
            t.f += [[o + k for k in f] for f in m.f]
            t.m += m.m
            t.c += m.c
            t.smooth += m.smooth
    t.box(x - r * 2.7, x + r * 2.7, y - r * 2.6, y + 0.3, z1 - 0.1, z1 + 0.08, "Zier", 0.03)


def vertaefelung(t, x0, x1, h, y=-0.06):
    """Holztäfelung mit Rahmen, Füllungen und Zinnenleiste."""
    n = max(1, round((x1 - x0) / 0.75))
    w = (x1 - x0) / n
    t.box(x0, x1, y, 0.1, 0, 0.22, "Holz", 0.02)
    t.box(x0, x1, y - 0.03, 0.1, h - 0.14, h, "Holz", 0.025)
    for i in range(n):
        a = x0 + i * w
        t.box(a, a + 0.09, y - 0.01, 0.1, 0.22, h - 0.14, "Holz", 0.012)
        t.box(a + w - 0.09, a + w, y - 0.01, 0.1, 0.22, h - 0.14, "Holz", 0.012)
        t.box(a + 0.09, a + w - 0.09, y + 0.03, 0.1, 0.22, h - 0.14, "Holz", 0.004)
        t.sweep(bogen(w - 0.2, h * 0.68, 0.8, 8, 0.32, a + w / 2), [(-0.02, y + 0.05), (-0.02, y - 0.01), (0.02, y - 0.01), (0.02, y + 0.05)], "Holz")
        t.box(a + w * 0.32, a + w * 0.68, y - 0.02, 0.05, h, h + 0.09, "Holz", 0.012)


def saal_wand():
    """Ein Joch Seitenwand, 6 m: Täfelung, hohes Fenster, Bündelpfeiler am linken Rand, Wandleuchter."""
    t = Teil()
    schnitt = fenster(t, 0, 3.4, 2.5, 6.0, 0.0, "Glas", 2)
    t.join(quader_wand(-JOCH / 2, JOCH / 2, 0, HOCH + 0.6, 0.0, row=0.5).cut(schnitt))
    k = kern(-JOCH / 2, JOCH / 2, 0, HOCH + 0.6, 0.2, 0.6)
    t.join(k.cut(schnitt))
    t.box(-1.5, 1.5, 0.62, 0.7, 3.0, 8.6, "Moertel", 0.001)   # dichter Rücken hinter dem Glas
    vertaefelung(t, -JOCH / 2 + 0.42, JOCH / 2 - 0.42, 2.35)
    gesims(t, -JOCH / 2, JOCH / 2, 2.75, 0, 0.22, 0.2)
    buendel(t, -JOCH / 2, 0, 0, HOCH)
    for s in (-1, 1):   # Wandarm mit drei Kerzen
        x = 1.95 * s
        t.box(x - 0.07, x + 0.07, -0.05, 0.05, 2.95, 3.3, "DingGold", 0.015)
        for i in (-1, 0, 1):
            t.sweep([(x + i * 0.02, 3.08), (x + i * 0.12, 3.0), (x + i * 0.2, 3.1), (x + i * 0.21, 3.2)] if i else [(x, 3.0), (x + 0.001, 3.2)], [(-0.012, -0.22), (-0.012, -0.25), (0.012, -0.25), (0.012, -0.22)], "DingGold")
            t.lathe([(0.02, 3.18), (0.06, 3.2), (0.062, 3.225)], x + i * 0.21, -0.235, 12, "DingGold")
            kerze(t, x + i * 0.21, -0.235, 3.22, 0.17)
        t.box(x - 0.02, x + 0.02, -0.24, 0.0, 3.05, 3.09, "DingGold", 0.008)
    return t


def saal_gewoelbe():
    """Spitztonne über einem Joch (quer x = -7..7, längs 6 m): Rippen, Schlusssteine, eingelassene Sternrunen."""
    t = Teil()
    weg = bogen(BREIT, HOCH, 0.55, 16)
    t.sweep(weg, [(0.0, -JOCH / 2), (0.35, -JOCH / 2), (0.35, JOCH / 2), (0.0, JOCH / 2)], "Putz", (0.5, 0.3, 0.5), stones=1, gap=0.0)
    rippe = [(0.05, -0.2), (-0.12, -0.2), (-0.3, -0.07), (-0.3, 0.07), (-0.12, 0.2), (0.05, 0.2)]
    for y in (-JOCH / 2, 0.0):
        g = rippe if y else [(u * 0.65, v * 0.6) for u, v in rippe]
        t.sweep(weg, [(u, y + v) for u, v in g], "Zier", stones=2)
    first = max(p[1] for p in weg)
    t.box(-0.12, 0.12, -JOCH / 2, JOCH / 2, first - 0.24, first + 0.05, "Zier", 0.05)
    for y in (-JOCH / 2, 0.0):
        t.lathe([(0.02, first - 0.62), (0.2, first - 0.5), (0.36, first - 0.36), (0.36, first - 0.2)], 0, y, 16, "DingGold")
    for i in range(1, 9):   # Querrippchen: Kassetten
        x, z = weg[int(i * len(weg) / 9)]
        t.box(x - 0.05, x + 0.05, -JOCH / 2, JOCH / 2, z - 0.06, z + 0.06, "Zier", 0.02)
    for _ in range(46):   # Sterne
        i = rng.randrange(3, len(weg) - 4)
        q = rng.random()
        x, z = weg[i][0] + (weg[i + 1][0] - weg[i][0]) * q, weg[i][1] + (weg[i + 1][1] - weg[i][1]) * q
        c = (x * 0.985, HOCH + (z - HOCH) * 0.985)
        y, r = rng.uniform(-2.7, 2.7), rng.choice((0.02, 0.03, 0.05))
        vs = []
        for k in range(8):
            a, rr = T2 * k / 8, r * (1.0 if k % 2 == 0 else 0.35)
            l = math.hypot(x, z - HOCH + 0.1)
            tx, tz = -(z - HOCH) / l, x / l
            vs.append((c[0] + tx * rr * math.cos(a), y + rr * math.sin(a), c[1] + tz * rr * math.cos(a)))
        t.add(vs, [list(range(8)), list(range(8))[::-1]], "RuneFern", (0.5, 0.5, 0.5))
    return t


def saal_boden():
    """Ein Joch Boden, quer x = -7..7: Rautenplatten hell und dunkel, dunkler Fries."""
    t = Teil()
    t.box(-BREIT / 2, BREIT / 2, -JOCH / 2, JOCH / 2, -0.4, -0.05, "Moertel", 0.001)
    n, m = 20, 8
    for i in range(n):
        for j in range(m):
            x, y = -BREIT / 2 + BREIT / n * i, -JOCH / 2 + JOCH / m * j
            rand = i in (0, n - 1)
            t.box(x + 0.004, x + BREIT / n - 0.004, y + 0.004, y + JOCH / m - 0.004, -0.06, rng.uniform(-0.003, 0.003), "Dach" if rand or (i + j) % 2 else "Zier", 0.008)
    return t


def tuer(t, w, h, y=0.0):
    """Zweiflügelige Bohlentür mit Beschlägen, spitzbogig."""
    weg = bogen(w, h * 0.68, 0.8, 10, 0.0)
    v = [(x, y + 0.2, z) for x, z in weg]
    t.add(v, [list(range(len(v)))[::-1]], "Holz")
    b = 0.19
    n = int(w / b)
    for i in range(n):
        x = -w / 2 + w * i / n
        mitte = x + w / n / 2
        oben = max([z for px, z in weg if abs(px - mitte) < w / n] or [h * 0.68])
        t.box(x + 0.004, x + w / n - 0.004, y + 0.1, y + 0.2, 0.02, min(oben, h) - 0.05, "Holz", 0.01)
    for z in (0.45, h * 0.36, h * 0.64):
        for s in (-1, 1):
            t.box(min(s * 0.05, s * w * 0.48), max(s * 0.05, s * w * 0.48), y + 0.07, y + 0.12, z, z + 0.075, "Eisen", 0.012)
            for i in range(5):
                x = s * (0.12 + i * w * 0.08)
                t.lathe([(0.02, z + 0.02), (0.026, z + 0.0375), (0.02, z + 0.055)], x, y + 0.065, 6, "Eisen")
    for s in (-1, 1):
        ring = [(s * 0.16 + 0.075 * math.cos(T2 * i / 16), h * 0.45 + 0.075 * math.sin(T2 * i / 16)) for i in range(16)]
        t.sweep(ring, [(-0.011, y + 0.055), (-0.011, y + 0.033), (0.011, y + 0.033), (0.011, y + 0.055)], "Eisen", closed=True)
    t.sweep(weg, ab.profil(0.45, 0.26, y), "Zier", stones=3)
    return ab.prisma(weg, y - 0.6, y + 0.24)


def saal_stirn():
    """Stirnwand 14 m mit Portal und großem Fenster darüber."""
    t = Teil()
    s1 = tuer(t, 3.0, 4.2)
    s2 = fenster(t, 0, 6.2, 5.2, 9.6, 0.0, "Glas", 4)
    w = quader_wand(-BREIT / 2, BREIT / 2, 0, 16.2, 0.0, row=0.55).cut(s1).cut(s2)
    t.join(w)
    t.join(kern(-BREIT / 2, BREIT / 2, 0, 16.2, 0.24, 0.6).cut(s2))
    t.box(-3, 3, 0.62, 0.7, 5.5, 15.6, "Moertel", 0.001)
    for s in (-1, 1):
        a, b = sorted((s * 2.15, s * 6.8))
        vertaefelung(t, a, b, 2.35)
    gesims(t, -BREIT / 2, BREIT / 2, 5.3, 0, 0.32, 0.3)
    for x in (-3.6, 3.6):
        buendel(t, x, 0, 0, 5.3, 0.13)
    return t


def essen(t, x, y, z):
    """Teller mit Brot, Käse, Äpfeln oder Braten."""
    t.lathe([(0.09, z), (0.15, z + 0.012), (0.17, z + 0.03), (0.165, z + 0.032), (0.1, z + 0.016)], x, y, 20, "DingGold")
    art = rng.randrange(4)
    if art == 0:
        for i in range(3):
            t.lathe([(0.01, z + 0.02), (0.045, z + 0.035), (0.052, z + 0.06), (0.036, z + 0.09), (0.008, z + 0.1)], x + 0.055 * math.cos(i * 2.1), y + 0.055 * math.sin(i * 2.1), 10, rng.choice(("StoffGlut", "StoffMoos")))
    elif art == 1:
        t.lathe([(0.04, z + 0.02), (0.105, z + 0.04), (0.1, z + 0.075), (0.05, z + 0.1), (0.002, z + 0.105)], x, y, 14, "DingStoff")
    elif art == 2:
        t.box(x - 0.08, x + 0.07, y - 0.045, y + 0.045, z + 0.018, z + 0.09, "StoffSturm", 0.02)
    else:
        t.lathe([(0.05, z + 0.02), (0.1, z + 0.05), (0.075, z + 0.1), (0.01, z + 0.115)], x, y, 12, "DingHolz")


def saal_tisch(stoff):
    """Lange Tafel, 5,2 m, mit Läufer, Kerzen, Geschirr und zwei Bänken."""
    t = Teil()
    L, B, H = 5.2, 1.05, 0.78
    for i in range(5):
        y = -B / 2 + B / 5 * i
        t.box(-L / 2 + rng.uniform(-.02, .02), L / 2 + rng.uniform(-.02, .02), y + 0.003, y + B / 5 - 0.003, H - 0.06, H + rng.uniform(-.002, .002), "Holz", 0.01)
    for x in (-L / 2 + 0.5, 0, L / 2 - 0.5):
        t.box(x - 0.06, x + 0.06, -0.38, 0.38, 0, 0.1, "Holz", 0.025)
        t.box(x - 0.055, x + 0.055, -0.44, 0.44, H - 0.15, H - 0.06, "Holz", 0.02)
        t.lathe([(0.09, 0.1), (0.055, 0.2), (0.09, 0.36), (0.05, 0.52), (0.08, H - 0.15)], x, 0, 14, "Holz")
    t.box(-L / 2 + 0.5, L / 2 - 0.5, -0.03, 0.03, 0.24, 0.32, "Holz", 0.012)
    vs, fs, n = [], [], 60   # Läufer hängt an den Enden über
    for i in range(n + 1):
        s = -L / 2 - 0.4 + (L + 0.8) * i / n
        x, z = max(-L / 2 - 0.02, min(L / 2 + 0.02, s)), H + 0.006 - max(0, abs(s) - L / 2 - 0.02)
        for j in range(5):
            vs.append((x + (0.012 * math.sin(j * 2 + z * 9) if z < H else 0), -0.2 + 0.1 * j, z + 0.002 * math.sin(i * 1.7 + j)))
    for i in range(n):
        for j in range(4):
            a = i * 5 + j
            fs += [[a, a + 5, a + 6, a + 1], [a, a + 1, a + 6, a + 5]]
    t.add(vs, fs, stoff, (0.5, 0.5, 0.5), True)
    for s in (-1, 1):
        for i in range(7):
            x = -L / 2 + 0.42 + i * (L - 0.84) / 6
            essen(t, x, s * 0.36, H)
            t.lathe([(0.032, H), (0.03, H + 0.008), (0.008, H + 0.02), (0.008, H + 0.07), (0.035, H + 0.1), (0.04, H + 0.15), (0.036, H + 0.15), (0.02, H + 0.105)], x + 0.24, s * 0.30, 12, "DingGold")
        t.box(-L / 2 + 0.1, L / 2 - 0.1, s * 0.92 - 0.16, s * 0.92 + 0.16, 0.41, 0.46, "Holz", 0.015)
        for x in (-L / 2 + 0.6, 0, L / 2 - 0.6):
            t.box(x - 0.03, x + 0.03, s * 0.92 - 0.14, s * 0.92 + 0.14, 0, 0.41, "Holz", 0.012)
    for i in range(4):   # Leuchter
        x = -L / 2 + 0.75 + i * (L - 1.5) / 3
        t.lathe([(0.09, H), (0.085, H + 0.02), (0.02, H + 0.04), (0.016, H + 0.2), (0.05, H + 0.215), (0.05, H + 0.225)], x, 0, 14, "DingGold")
        kerze(t, x, 0, H + 0.22, rng.uniform(0.14, 0.24))
    return t


def banner(stoff):
    """Turmbanner, 1,3 x 4 m, wellig, mit Goldborte und Stab."""
    t = Teil()
    B, H, nx, nz = 1.3, 4.0, 16, 40
    vs = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            u, v = i / nx - 0.5, j / nz
            z = -H * v - (0.55 * (1 - abs(u) * 2)) * v * v
            vs.append((u * B * (1 - 0.03 * v), -0.12 + 0.035 * math.sin(u * 17) * (0.3 + v) + 0.02 * math.sin(v * 9 + u * 4), z))
    fs = []
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            fs.append(([a, a + 1, a + nx + 2, a + nx + 1], "DingGold" if i in (0, nx - 1) or j >= nz - 1 or j == 1 else stoff))
    for f, m in fs:
        t.add([vs[k] for k in f], [[0, 1, 2, 3], [3, 2, 1, 0]], m, (0.5, 0.5, 0.5), True)
    m = Teil()
    m.lathe([(0.03, -0.85), (0.03, 0.85)], 0, 0, 10, "DingGold")
    m.lathe([(0.0, -0.98), (0.06, -0.91), (0.03, -0.85)], 0, 0, 10, "DingGold")
    m.lathe([(0.03, 0.85), (0.06, 0.91), (0.0, 0.98)], 0, 0, 10, "DingGold")
    t.f += [[len(t.v) + k for k in f] for f in m.f]
    t.v += [(z, -0.12 + y, x) for x, y, z in m.v]
    t.m += m.m
    t.c += m.c
    t.smooth += m.smooth
    ringe = Teil()   # Rune in der Mitte
    for r in (0.34, 0.26):
        weg = [(r * math.cos(T2 * i / 32), -1.7 + r * math.sin(T2 * i / 32)) for i in range(32)]
        ringe.sweep(weg, [(-0.012, -0.17), (-0.012, -0.19), (0.012, -0.19), (0.012, -0.17)], "DingGold", closed=True)
    k = {"StoffGlut": 3, "StoffQuell": 6, "StoffSturm": 4, "StoffMoos": 5}[stoff]
    for i in range(k):
        a, b = T2 * i / k + math.pi / 2, T2 * (i + (2 if k == 5 else 1)) / k + math.pi / 2
        ab._stab(ringe, ab.Vector((0.26 * math.cos(a), -0.18, -1.7 + 0.26 * math.sin(a))), ab.Vector((0.26 * math.cos(b), -0.18, -1.7 + 0.26 * math.sin(b))), 0.014, "DingGold")
    t.join(ringe)
    return t


def lichtkrone():
    """Kronleuchter, 3,4 m: zwei Reifen, 28 Kerzen, Quarztropfen, Ketten bis 5 m hoch."""
    t = Teil()
    for r, z, n in ((1.7, 0.0, 18), (1.0, 0.75, 10)):
        t.lathe([(r - 0.05, z), (r + 0.05, z), (r + 0.06, z + 0.06), (r + 0.05, z + 0.12), (r - 0.05, z + 0.12), (r - 0.05, z)], 0, 0, 48, "DingGold", cap=False)
        for i in range(n):
            a = T2 * i / n
            x, y = (r + 0.1) * math.cos(a), (r + 0.1) * math.sin(a)
            t.lathe([(0.02, z + 0.06), (0.07, z + 0.1), (0.075, z + 0.13)], x, y, 12, "DingGold")
            kerze(t, x, y, z + 0.13, rng.uniform(0.15, 0.24))
            t.lathe([(0.001, z - 0.24), (0.035, z - 0.12), (0.001, z - 0.02)], r * math.cos(a + T2 / n / 2), r * math.sin(a + T2 / n / 2), 6, "RuneFern", smooth=False, cap=False)
    for i in range(6):
        a = T2 * i / 6
        ab._stab(t, ab.Vector((1.7 * math.cos(a), 1.7 * math.sin(a), 0.1)), ab.Vector((1.0 * math.cos(a), 1.0 * math.sin(a), 0.8)), 0.02, "Eisen")
        ab._stab(t, ab.Vector((1.0 * math.cos(a), 1.0 * math.sin(a), 0.85)), ab.Vector((0, 0, 2.2)), 0.018, "Eisen")
    ab._stab(t, ab.Vector((0, 0, 2.2)), ab.Vector((0, 0, 6.2)), 0.025, "Eisen")
    t.lathe([(0.01, 1.9), (0.14, 2.05), (0.16, 2.2), (0.05, 2.35)], 0, 0, 16, "DingGold")
    return t


def turmglocke(stoff):
    """Glocke eines Turms im Eichengestell, 1,7 m hoch, mit Tuch in Turmfarbe."""
    t = Teil()
    for s in (-1, 1):
        t.box(s * 0.62 - 0.07, s * 0.62 + 0.07, -0.07, 0.07, 0.1, 1.72, "Holz", 0.02)
        t.box(s * 0.62 - 0.08, s * 0.62 + 0.08, -0.42, 0.42, 0, 0.12, "Holz", 0.025)
        for q in (-1, 1):
            ab._stab(t, ab.Vector((s * 0.62, q * 0.36, 0.1)), ab.Vector((s * 0.62, 0, 0.75)), 0.035, "Holz")
    t.box(-0.82, 0.82, -0.08, 0.08, 1.66, 1.82, "Holz", 0.03)
    t.lathe([(0.0, 1.5), (0.15, 1.5), (0.21, 1.45), (0.235, 1.3), (0.26, 1.1), (0.32, 0.93), (0.40, 0.82), (0.41, 0.79), (0.36, 0.8), (0.24, 1.0), (0.2, 1.3), (0.0, 1.42)][::-1], 0, 0, 40, "DingGold", cap=False)
    for z, r in ((1.38, 0.228), (1.02, 0.292), (0.86, 0.375)):
        t.lathe([(r, z - 0.012), (r + 0.016, z), (r, z + 0.012)], 0, 0, 40, "DingGold", cap=False)
    t.lathe([(0.05, 1.5), (0.05, 1.66)], 0, 0, 12, "Eisen")
    t.lathe([(0.0, 0.66), (0.06, 0.7), (0.065, 0.76), (0.02, 0.82), (0.018, 1.4)], 0, 0, 12, "Eisen")
    for s in (-1, 1):   # Tuch über dem Balken
        a, b = sorted((s * 0.3, s * 0.58))
        for y0, y1 in ((-0.095, -0.085), (0.085, 0.095)):
            t.box(a, b, y0, y1, 1.2 + rng.uniform(0, .1), 1.83, stoff, 0.004)
        t.box(a, b, -0.095, 0.095, 1.82, 1.835, stoff, 0.004)
    return t


def tellerband():
    """Speisefluss: 14 Teller, Krüge und Brotkörbe schweben in einer Welle, 9 m lang."""
    t = Teil()
    for i in range(14):
        x = -4.5 + 9.0 * i / 13
        essen(t, x, 0.35 * math.sin(i * 0.9), 0.28 * math.sin(i * 0.7))
        for _ in range(4):
            q = 0.012
            px, py, pz = x + rng.uniform(-.35, .35), 0.35 * math.sin(i * 0.9) + rng.uniform(-.25, .25), 0.28 * math.sin(i * 0.7) + rng.uniform(-.25, .2)
            t.lathe([(0.001, pz - q), (q, pz), (0.001, pz + q)], px, py, 6, "Kerze", cap=False)
    return t


# ---------- Runentreppe: Lauf 3,8 m lang (6 Stufen + Absatz), 1,02 m hoch, 4,4 m breit. Es geht nach +Y aufwärts. ----------

LAUF, STEIG, TBREIT = 3.8, 1.02, 4.4


def treppe_lauf():
    t = Teil()
    for i in range(6):
        y, z = i * 0.35, (i + 1) * 0.17
        for j in range(4):
            x = -TBREIT / 2 + TBREIT / 4 * j
            t.box(x + 0.004, x + TBREIT / 4 - 0.004, y, y + 0.42, z - 0.17, z, "Zier", 0.018)
        t.box(-TBREIT / 2, TBREIT / 2, y + 0.03, LAUF, z - 0.6, z - 0.1, "Moertel", 0.001)
    for i in range(5):
        for j in range(2):
            x, y = -TBREIT / 2 + TBREIT / 5 * i, 2.1 + 0.85 * j
            t.box(x + 0.004, x + TBREIT / 5 - 0.004, y + 0.004, y + 0.846, STEIG - 0.2, STEIG, "Stein" if (i + j) % 2 else "Zier", 0.012)
    for s in (-1, 1):   # steinerne Wange mit Handlauf
        x = s * (TBREIT / 2 - 0.12)
        for y0, z0, y1, z1 in ((0.0, 0.95, 2.1, 1.95), (2.1, 1.95, LAUF, 1.95)):
            ab._stab(t, ab.Vector((x, y0, z0)), ab.Vector((x, y1, z1)), 0.05, "Holz")
        for i in range(8):
            y = 0.24 + i * 0.47
            zb = min(1 + int(y / 0.35), 6) * 0.17
            zh = 0.95 + min(y, 2.1) / 2.1 * 1.0
            t.lathe([(0.05, zb), (0.05, zb + 0.06), (0.022, zb + 0.1), (0.04, zb + 0.35), (0.02, zb + 0.6), (0.035, zh)], x, y, 10, "Zier")
    return t


def treppe_wand():
    """Seitenwand eines Laufs (3,8 m, 7,5 m hoch) mit schmalem Fenster und Nische."""
    t = Teil()
    s = fenster(t, 0, 3.0, 1.1, 4.8, 0.0, "Glas", 1)
    t.join(quader_wand(-LAUF / 2, LAUF / 2, -1.1, 7.6, 0.0, row=0.45).cut(s))
    t.join(kern(-LAUF / 2, LAUF / 2, -1.1, 7.6, 0.24, 0.6).cut(s))
    t.box(-0.8, 0.8, 0.62, 0.7, 2.6, 6.6, "Moertel", 0.001)
    buendel(t, -LAUF / 2, 0, -1.1, 6.2, 0.1)
    return t


def treppe_tuer():
    """Turmtür am Kopf der Treppe, 5 m breite Wand, Lampe über dem Sturz."""
    t = Teil()
    s = tuer(t, 1.5, 2.7)
    t.join(quader_wand(-2.6, 2.6, 0, 7.6, 0.0, row=0.45).cut(s))
    t.box(-2.6, 2.6, 0.24, 0.6, 0, 7.6, "Moertel", 0.001)
    for i in range(7):   # Runenbogen
        a = math.pi * (0.12 + 0.76 * i / 6)
        x, z = 1.5 * math.cos(a), 2.05 + 1.5 * math.sin(a)
        t.box(x - 0.07, x + 0.07, -0.1, 0.05, z - 0.1, z + 0.1, "Zier", 0.02)
        t.box(x - 0.012, x + 0.012, -0.112, -0.09, z - 0.06, z + 0.06, "RuneFern", 0.002)
        t.box(x - 0.035, x + 0.035, -0.112, -0.09, z + 0.01 * (i % 3), z + 0.02 + 0.01 * (i % 3), "RuneFern", 0.002)
    return t


def treppe_decke():
    """Balkendecke über einem Lauf, steigt mit."""
    t = Teil()
    for i in range(3):
        y = 0.3 + i * 1.27
        t.box(-TBREIT / 2 - 0.3, TBREIT / 2 + 0.3, y - 0.11, y + 0.11, -0.28, 0.0, "Holz", 0.03)
    for i in range(16):
        x = -TBREIT / 2 - 0.3 + (TBREIT + 0.6) / 16 * i
        t.box(x + 0.003, x + (TBREIT + 0.6) / 16 - 0.003, 0, LAUF, 0.0, 0.05, "Holz", 0.006)
    t.box(-TBREIT / 2 - 0.4, TBREIT / 2 + 0.4, 0, LAUF, 0.06, 0.4, "Moertel", 0.001)
    return t


# ---------- Turmzimmer: Achteck, Radius 3,4 m ----------

ZR, ZH = 3.4, 3.3


def zimmer():
    t = Teil()
    seite = 2 * ZR * math.tan(math.pi / 8)
    for i in range(8):
        w = Teil()
        if i == 0:   # offenes Bogenfenster zum See, breit
            weg = bogen(1.9, 1.95, 0.6, 10, 0.75)
            w.sweep(weg, ab.profil(0.22, 0.12, 0), "Zier", stones=3)
            w.box(-1.1, 1.1, -0.28, 0.5, 0.66, 0.75, "Holz", 0.02)
            s = ab.prisma(weg, -0.6, 0.9)
            w.join(quader_wand(-seite / 2, seite / 2, 0, ZH, 0, row=0.36, depth=0.25).cut(s))
            w.join(kern(-seite / 2 - 0.2, seite / 2 + 0.2, 0, ZH + 0.3, 0.2, 0.5).cut(s))
            for q in (-1, 1):   # Läden, aufgeklappt nach außen
                for b in range(4):
                    a, e = 0.52 + b * 0.22, 0.52 + b * 0.22 + 0.212
                    w.box(q * 1.0 - 0.02, q * 1.0 + 0.02, a, e, 0.8, 2.1, "Holz", 0.008)
        elif i == 4:
            s = tuer(w, 1.0, 2.2)
            w.join(quader_wand(-seite / 2, seite / 2, 0, ZH, 0, row=0.36, depth=0.25).cut(s))
            w.box(-seite / 2 - 0.2, seite / 2 + 0.2, 0.24, 0.5, 0, ZH + 0.3, "Moertel", 0.001)
        else:
            w.join(quader_wand(-seite / 2, seite / 2, 0, 0.9, 0, row=0.3, depth=0.25))
            w.box(-seite / 2, seite / 2, 0.02, 0.5, 0.9, ZH + 0.3, "Putz", 0.004)
            w.box(-seite / 2, seite / 2, -0.05, 0.1, 0.88, 0.97, "Holz", 0.015)
        w.box(-seite / 2 - 0.09, -seite / 2 + 0.09, -0.06, 0.12, 0, ZH, "Holz", 0.025)
        a = T2 * i / 8
        t.join(gedreht(w, a, (-ZR * math.sin(a), ZR * math.cos(a), 0)))
    n = 24
    for i in range(n):   # Dielen
        x = -ZR + 2 * ZR * i / n
        m = max(abs(x), abs(x + 2 * ZR / n))
        y = min(ZR, ZR * math.sqrt(2) - m) + 0.05
        t.box(x + 0.004, x + 2 * ZR / n - 0.004, -y, y, -0.06, rng.uniform(-.002, .002), "Holz", 0.006)
    t.box(-ZR - 0.4, ZR + 0.4, -ZR - 0.4, ZR + 0.4, -0.4, -0.065, "Moertel", 0.001)
    for i in range(8):   # Zeltdach von innen
        a = T2 * i / 8 + math.pi / 8
        r = ZR / math.cos(math.pi / 8)
        ab._stab(t, ab.Vector((r * math.cos(a), r * math.sin(a), ZH)), ab.Vector((0, 0, ZH + 2.4)), 0.08, "Holz")
        b = a + T2 / 8
        p = [(r * 1.1 * math.cos(a), r * 1.1 * math.sin(a), ZH + 0.05), (r * 1.1 * math.cos(b), r * 1.1 * math.sin(b), ZH + 0.05), (0, 0, ZH + 2.7)]
        t.add(p, [[0, 2, 1]], "Holz")
        t.add([(x, y, z + 0.25) for x, y, z in p], [[0, 1, 2]], "Dach")
    t.lathe([(0.02, ZH + 1.95), (0.16, ZH + 2.1), (0.16, ZH + 2.6)], 0, 0, 12, "Holz")
    return t


def zimmer_moebel():
    """Bett am Fenster, Schreibtisch, Regal voller Bücher, Eisenofen, runder Teppich. Fenster bei +Y."""
    t = Teil()
    # Bett links vom Fenster (Kopf bei +Y)
    x0, x1, y0, y1 = -2.75, -1.75, -0.45, 1.6
    for x in (x0, x1):
        for y in (y0, y1):
            t.lathe([(0.05, 0), (0.05, 0.1), (0.035, 0.2), (0.05, 0.5), (0.04, 1.0 if y == y1 else 0.7), (0.06, 1.06 if y == y1 else 0.76), (0.01, 1.15 if y == y1 else 0.85)], x, y, 10, "Holz")
        t.box(x - 0.025, x + 0.025, y0, y1, 0.28, 0.42, "Holz", 0.01)
    t.box(x0, x1, y1 - 0.03, y1 + 0.03, 0.4, 0.95, "Holz", 0.015)
    t.box(x0, x1, y0 - 0.03, y0 + 0.03, 0.3, 0.62, "Holz", 0.015)
    n, m = 14, 26
    vs = []
    for j in range(m + 1):   # Federbett mit Beulen
        for i in range(n + 1):
            u, v = i / n, j / m
            rand = min(u, 1 - u, v, 1 - v)
            z = 0.42 + 0.24 * min(1, rand * 7) ** 0.5 + 0.035 * math.sin(u * 9 + v * 4) * math.sin(v * 11)
            vs.append((x0 + 0.02 + (x1 - x0 - 0.04) * u, y0 + 0.05 + (y1 - y0 - 0.55) * v, z))
    t.add(vs, [[j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i] for j in range(m) for i in range(n)], "StoffQuell", (0.5, 0.5, 0.5), True)
    t.box(x0 + 0.02, x1 - 0.02, y0 + 0.04, y1 - 0.04, 0.3, 0.46, "Putz", 0.05)
    t.box(x0 + 0.12, x1 - 0.12, y1 - 0.5, y1 - 0.1, 0.46, 0.62, "Putz", 0.075)
    # Uniform, gefaltet
    for i, s in enumerate(("StoffSturm", "Putz", "StoffQuell")):
        t.box(-2.45, -2.05, 0.1, 0.45, 0.68 + i * 0.05, 0.73 + i * 0.05, s, 0.02)
    # Schreibtisch rechts, Stuhl, Kerze, Papier, Tintenfass
    t.box(1.75, 2.55, -0.1, 1.3, 0.72, 0.77, "Holz", 0.012)
    for x in (1.82, 2.48):
        for y in (-0.03, 1.23):
            t.lathe([(0.03, 0), (0.028, 0.3), (0.04, 0.5), (0.03, 0.72)], x, y, 8, "Holz")
    t.box(1.85, 2.5, 0.0, 1.2, 0.6, 0.72, "Holz", 0.01)
    for i in range(6):
        a, b = 1.85 + rng.uniform(0, .3), 0.15 + rng.uniform(0, .6)
        t.box(a, a + 0.21, b, b + 0.3, 0.771 + i * 0.0025, 0.773 + i * 0.0025, "Putz", 0.0005)
    t.lathe([(0.03, 0.77), (0.035, 0.8), (0.02, 0.825), (0.022, 0.84)], 2.4, 0.9, 10, "Eisen")
    t.lathe([(0.06, 0.77), (0.055, 0.785), (0.02, 0.79), (0.02, 0.85)], 2.4, 0.15, 12, "DingGold")
    kerze(t, 2.4, 0.15, 0.85, 0.16)
    t.box(1.2, 1.6, 0.4, 0.8, 0.44, 0.48, "Holz", 0.012)
    for x in (1.23, 1.57):
        for y in (0.43, 0.77):
            t.box(x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0, 0.95 if x < 1.3 else 0.44, "Holz", 0.008)
    t.box(1.215, 1.245, 0.43, 0.77, 0.7, 0.93, "Holz", 0.01)
    # Bücherregal an der rechten hinteren Wand
    r = Teil()
    r.box(-0.65, 0.65, 0.0, 0.03, 0, 2.05, "Holz", 0.006)
    for x in (-0.65, 0.62):
        r.box(x, x + 0.03, -0.26, 0.0, 0, 2.05, "Holz", 0.008)
    for i in range(6):
        z = 0.06 + i * 0.39
        r.box(-0.65, 0.65, -0.26, 0.0, z, z + 0.03, "Holz", 0.006)
        x = -0.6
        while x < 0.52 and i < 5:
            w, h = rng.uniform(0.025, 0.06), rng.uniform(0.2, 0.31)
            if rng.random() > 0.1:
                r.box(x, x + w, -0.22, -0.04, z + 0.03, z + 0.03 + h, rng.choice(("StoffGlut", "StoffQuell", "StoffMoos", "StoffSturm", "DingHolz")), 0.006)
            x += w + 0.003
    t.join(gedreht(r, -math.pi * 0.75, (2.05, -2.05, 0)))
    # Ofen hinten links, darauf steht der Kessel
    t.lathe([(0.34, 0.14), (0.36, 0.2), (0.33, 0.26), (0.33, 0.78), (0.37, 0.82), (0.37, 0.86), (0.0, 0.87)], -1.95, -1.75, 24, "Eisen")
    for i in range(3):
        a = T2 * i / 3
        t.lathe([(0.02, 0), (0.04, 0.05), (0.025, 0.16)], -1.95 + 0.26 * math.cos(a), -1.75 + 0.26 * math.sin(a), 8, "Eisen")
    t.lathe([(0.075, 0.86), (0.075, 3.6)], -2.13, -1.93, 14, "Eisen")
    ab._scheibe(t, -1.95, -2.05, 0.5, [(0.14, 0.0), (0.13, 0.03), (0.0, 0.035)], 16, "Eisen")
    g = Teil()   # Ofentür zeigt in den Raum
    g.box(-0.13, 0.13, -0.345, -0.31, 0.36, 0.62, "Eisen", 0.012)
    for i in range(5):
        g.box(-0.1 + i * 0.045, -0.075 + i * 0.045, -0.352, -0.34, 0.4, 0.58, "Kerze", 0.003)
    t.join(gedreht(g, math.pi * 0.75, (-1.95, -1.75, 0)))
    # Teppich
    for i, s in enumerate(("DingGold", "StoffGlut", "DingStoff", "StoffQuell", "DingStoff")):
        rr = 1.35 - i * 0.24
        t.lathe([(rr, 0.004 + i * 0.002), (rr, 0.012 + i * 0.002), (0.0, 0.0125 + i * 0.002)], 0, 0.1, 40, s, cap=False)
    return t


def teekessel():
    """Kessel Klaus: bauchiger Kupferkessel mit Gesicht, Schnabel, Henkel, Deckel. 0,42 m, steht auf z = 0."""
    t = Teil()
    t.lathe([(0.11, 0.0), (0.15, 0.015), (0.185, 0.08), (0.19, 0.13), (0.16, 0.2), (0.1, 0.245), (0.095, 0.255)], 0, 0, 32, "DingGold")
    t.lathe([(0.105, 0.25), (0.1, 0.27), (0.06, 0.295), (0.018, 0.305), (0.016, 0.32), (0.03, 0.335), (0.026, 0.355), (0.0, 0.365)], 0, 0, 24, "DingGold")
    pts = [ab.Vector(p) for p in ((0.15, 0, 0.1), (0.23, 0, 0.14), (0.26, 0, 0.21), (0.31, 0, 0.26))]
    for a, b, r in zip(pts, pts[1:], (0.04, 0.03, 0.022)):
        ab._stab(t, a, b, r, "DingGold")
    weg = [(0.17 * math.cos(math.pi * i / 14), 0.23 + 0.19 * math.sin(math.pi * i / 14)) for i in range(15)]
    t.sweep(weg, [(-0.012, 0.014), (-0.012, -0.014), (0.012, -0.014), (0.012, 0.014)], "Eisen")
    for s in (-1, 1):   # Augen aus Nieten, Brauen, Mund
        ab._scheibe(t, 0.06 * s, -0.176, 0.155, [(0.026, 0.0), (0.02, 0.012), (0.0, 0.016)], 14, "Putz")
        ab._scheibe(t, 0.057 * s, -0.19, 0.153, [(0.011, 0.0), (0.008, 0.005), (0.0, 0.006)], 10, "Eisen")
        ab._stab(t, ab.Vector((0.03 * s, -0.182, 0.185)), ab.Vector((0.092 * s, -0.162, 0.2)), 0.007, "Eisen")
    m = [(0.055 * math.sin(a), 0.098 - 0.022 * math.cos(a)) for a in [(-1.2 + 0.2 * i) for i in range(13)]]
    t.sweep(m, [(-0.005, -0.17), (-0.005, -0.196), (0.005, -0.196), (0.005, -0.17)], "Eisen")
    return t


TURM = {"Aschenhain": "StoffGlut", "Silberquell": "StoffQuell", "Sturmkamm": "StoffSturm", "Moosgrund": "StoffMoos"}
TEILE = {"SM_Saal_Wand": saal_wand, "SM_Saal_Gewoelbe": saal_gewoelbe, "SM_Saal_Boden": saal_boden, "SM_Saal_Stirn": saal_stirn,
         "SM_Saal_Lichtkrone": lichtkrone, "SM_Saal_Tellerband": tellerband,
         "SM_Treppe_Lauf": treppe_lauf, "SM_Treppe_Wand": treppe_wand, "SM_Treppe_Tuer": treppe_tuer, "SM_Treppe_Decke": treppe_decke,
         "SM_Zimmer": zimmer, "SM_Zimmer_Moebel": zimmer_moebel, "SM_Teekessel": teekessel}
for turm, stoff in TURM.items():
    TEILE["SM_Saal_Tisch_" + turm] = lambda s=stoff: saal_tisch(s)
    TEILE["SM_Saal_Banner_" + turm] = lambda s=stoff: banner(s)
    TEILE["SM_Saal_Glocke_" + turm] = lambda s=stoff: turmglocke(s)

if __name__ == "__main__":
    ab.main(TEILE)
