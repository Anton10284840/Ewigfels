"""
Ladengassen von Kesselbrunn: Schaufenster-Erker, Waren, hängende Ladenschilder, Türmchen und verspielte Magie
(Lampions, Kessel, die sich selbst rühren, fegende Besen, fliegende Bücher, Papiervögel, Windräder, Gassenbögen).
Eigene Arbeit, keine Fremdteile. Wird von kesselbrunn_bauteile.py mitgebaut, kein eigener Aufruf nötig.

Alles, was sich im Spiel bewegt, hat seinen Drehpunkt im Ursprung; die Bewegung selbst macht AEwigfelsMagicProp.
"""
import math

from mathutils import Matrix, Vector

import akademie_bauteile as ab
import kesselbrunn_bauteile as kb
from akademie_bauteile import Teil, _stab, gedreht

TAU = 2 * math.pi
FARBEN = ("StoffRot", "StoffBlau", "StoffGold", "LadenGruen", "LadenLila", "LadenTuerkis", "StoffCreme")
TRANK = ("TrankRot", "TrankGruen", "TrankBlau", "TrankLila")
LAMPION = ("LampionRot", "LampionGold", "LampionBlau", "LampionGruen")


def wahl(x):
    return kb.rng.choice(x)


def stelle(ziel, teil, x, y, z, s=1.0, dreh=0.0, kipp=0.0):
    """Teil verkleinert, gekippt (um X) und gedreht (um Z) an einen Ort setzen."""
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(dreh, 4, "Z") @ Matrix.Rotation(kipp, 4, "X") @ Matrix.Scale(s, 4)
    teil.v = [tuple(m @ Vector(p)) for p in teil.v]
    ziel.join(teil)


def vieleck(t, unten, oben, z0, z1, mat):
    """Körper zwischen zwei gleich großen Vielecken (x, y), gegen den Uhrzeigersinn."""
    n = len(unten)
    vs = [(x, y, z0) for x, y in unten] + [(x, y, z1) for x, y in oben]
    fs = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n))[::-1], [n + i for i in range(n)]]
    t.add(vs, fs, mat, kb.ton(kb.WAAG))


def kreis(r, n, z=0.0, y=0.0):
    return [(r * math.cos(TAU * k / n), y, z + r * math.sin(TAU * k / n)) for k in range(n + 1)]


# ---------- Schaufenster und Türmchen ----------

def schaufenster(t, cx, mat, markise=None):
    """Vorspringendes Schaufenster (2 m breit, 0,55 m tief) mit Rahmen in Ladenfarbe. Die Ware setzt der Plan als eigenes Teil hinein."""
    form = lambda g, y=0.0: [(cx - 0.8 * g, -0.56 * g - y), (cx + 0.8 * g, -0.56 * g - y), (cx + 1.02 * g, 0.02), (cx - 1.02 * g, 0.02)]
    ecken = [Vector((x, y, 0)) for x, y in form(0.97)]
    vieleck(t, form(0.9), form(0.9), 0.02, 0.5, mat)
    vieleck(t, form(0.94), form(1.08), 0.5, 0.6, mat)
    vieleck(t, form(1.08), form(1.08), 0.6, 0.67, mat)
    for i in range(5):   # Füllungen im Sockel
        x = cx - 0.6 + i * 0.3
        t.box(x - 0.11, x + 0.11, -0.525, -0.49, 0.1, 0.43, mat, 0.012, kb.ton())
    vieleck(t, form(1.0), form(1.12), 2.22, 2.34, mat)
    vieleck(t, form(1.12), form(1.12), 2.34, 2.42, mat)
    for e in ecken:
        _stab(t, e + Vector((0, 0, 0.66)), e + Vector((0, 0, 2.24)), 0.042, mat)
    for a, b, teilung in ((ecken[3], ecken[0], 2), (ecken[0], ecken[1], 5), (ecken[1], ecken[2], 2)):   # Sprossen
        for k in range(1, teilung):
            p = a.lerp(b, k / teilung)
            _stab(t, p + Vector((0, 0, 0.66)), p + Vector((0, 0, 2.24)), 0.012, "Rahmen")
        for z in (1.36, 1.86):
            _stab(t, a + Vector((0, 0, z)), b + Vector((0, 0, z)), 0.012, "Rahmen")
    t.add([(cx - 0.94, 0.27, 0.6), (cx + 0.94, 0.27, 0.6), (cx + 0.94, 0.27, 2.36), (cx - 0.94, 0.27, 2.36)], [[0, 1, 2, 3]], "PutzCreme", (0.8, 0.5, 0.5))
    for s in (-1, 1):
        x = cx + s * 0.945
        t.add([(x, 0.0, 0.6), (x, 0.28, 0.6), (x, 0.28, 2.36), (x, 0.0, 2.36)], [[0, 1, 2, 3], [3, 2, 1, 0]], "PutzCreme", (0.8, 0.5, 0.5))
    t.box(cx - 0.93, cx + 0.93, -0.12, 0.27, 1.36, 1.385, "Balken", 0.005, kb.ton(kb.WAAG))   # Regalbrett
    for x in (-0.5, 0.0, 0.5):   # kleine Lichter unter der Decke
        t.lathe([(0.012, 2.13), (0.045, 2.16), (0.04, 2.21), (0.01, 2.23)], cx + x, -0.3, 8, "LampionGold", (1, 1, 1), cap=False)
    if not markise:
        o = form(0.62)
        vieleck(t, form(1.14), [(x, max(y, -0.2)) for x, y in o], 2.42, 2.82, "Kupfer")
        return
    st = 9   # gestreifte Markise mit Zacken
    hh = lambda v: 2.86 - 0.52 * v - 0.05 * math.sin(math.pi * v)
    for i in range(st):
        x0, x1 = cx - 1.2 + 2.4 * i / st, cx - 1.2 + 2.4 * (i + 1) / st
        m = markise if i % 2 == 0 else "StoffCreme"
        vs = [(x, 0.02 - 1.25 * j / 5, hh(j / 5)) for j in range(6) for x in (x0, x1)]
        fs = [[2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1] for j in range(5)]
        c = (0.55, 0.5, 0.5)
        zack = [(x0 + (x1 - x0) * k / 6, -1.235, hh(1) - 0.09 - 0.1 * math.sin(math.pi * k / 6)) for k in range(7)]
        vs2 = [(x0, -1.23, hh(1)), (x1, -1.23, hh(1))] + zack[::-1]
        ring = list(range(len(vs2)))
        for d, um in ((0.0, False), (-0.012, True)):
            t.add([(x, y, z + d) for x, y, z in vs], [f[::-1] for f in fs] if not um else fs, m, c, True)
            t.add([(x, y - d, z) for x, y, z in vs2], [ring[::-1] if not um else ring], m, c)
    for s in (-1, 1):
        _stab(t, Vector((cx + s * 1.18, 0.02, 2.2)), Vector((cx + s * 1.18, -1.22, 2.32)), 0.014, "Eisen")


def tuermchen(t, x, y, z0, h, r, spitz, putz, laden, dach):
    """Achteckiger Erkerturm: Fuß läuft spitz zu, Fenster rundum, hoher Spitzhut."""
    w = r * math.tan(math.pi / 8)
    t.lathe([(0.06, z0 - 1.25), (0.16, z0 - 1.15), (r * 0.55, z0 - 0.7), (r * 1.0, z0 - 0.1), (r * 1.14, z0 - 0.02), (r * 1.14, z0 + 0.06)], x, y, 8, "Balken", (0.5, 0.5, 0.5), False, math.pi / 8)
    t.lathe([(0.02, z0 - 1.5), (0.09, z0 - 1.38), (0.03, z0 - 1.24)], x, y, 10, "Bronze", cap=False)
    zb, zs = z0 + 0.85, z0 + h - 0.45
    for k in range(8):
        m = Teil()
        kb.gefach(m, -w, w, z0, zb, putz, -0.02)
        kb.gefach(m, -w, w, zs, z0 + h, putz, -0.02)
        kb.gefach(m, -w, -w + 0.12, zb, zs, putz, -0.02)
        kb.gefach(m, w - 0.12, w, zb, zs, putz, -0.02)
        for z in (z0 + 0.06, zb - 0.06, zs + 0.06, z0 + h - 0.08):
            m.box(-w, w, -0.03, 0.12, z - 0.06, z + 0.06, laden if abs(z - zb) < 0.1 else "Balken", 0.01, kb.ton(kb.WAAG))
        kb.strebe(m, (-w + 0.06, z0 + 0.12), (w - 0.06, zb - 0.12), 0.09, 0.012)
        kb.strebe(m, (w - 0.06, z0 + 0.12), (-w + 0.06, zb - 0.12), 0.09, 0.018)
        kb.fensterkreuz(m, 0, zb, 2 * w - 0.2, zs - zb, -0.02)
        m.box(-w - 0.055, -w + 0.055, -0.045, 0.1, z0, z0 + h, "Balken", 0.012, kb.ton())
        t.join(kb.verschoben(gedreht(kb.verschoben(m, 0, -r), k * math.pi / 4), x, y))
    ab.helm(t, x, y, z0 + h - 0.05, spitz, r * 1.42, 8, dach)


# ---------- Dinge: einmal klein als Ware, einmal groß als Schild ----------
# Jedes Ding steht auf z = 0 und ist rund 0,3 m hoch.

def flasche(t):
    f, art = wahl(TRANK), kb.rng.randrange(3)
    prof = ([(0.02, 0), (0.075, 0.01), (0.095, 0.06), (0.085, 0.12), (0.03, 0.17), (0.026, 0.24)],
            [(0.05, 0), (0.055, 0.02), (0.055, 0.16), (0.025, 0.2), (0.023, 0.26)],
            [(0.085, 0), (0.09, 0.015), (0.03, 0.19), (0.024, 0.25)])[art]
    t.lathe(prof, 0, 0, 14, f, kb.ton(), cap=False)
    z = prof[-1][1]
    t.lathe([(0.034, z - 0.02), (0.034, z), (0.022, z), (0.022, z + 0.04), (0.005, z + 0.045)], 0, 0, 10, "Brot", kb.ton(), cap=False)
    t.lathe([(0.03, z - 0.035), (0.033, z - 0.03), (0.03, z - 0.022)], 0, 0, 10, "DingGold", cap=False)


def buch(t):
    """Stehendes Buch, Rücken nach vorn (-Y)."""
    f, h, d = wahl(FARBEN), kb.rng.uniform(0.22, 0.31), kb.rng.uniform(0.022, 0.045)
    t.box(-d, d, -0.09, 0.09, 0, h, f, 0.012, kb.ton())
    t.box(-d + 0.006, d - 0.006, -0.08, 0.096, 0.008, h - 0.006, "Papier", 0.003, kb.ton())
    for z in (0.18, 0.78):
        t.box(-d - 0.002, d + 0.002, -0.094, -0.05, h * z, h * z + 0.014, "DingGold", 0.002)


def lolli(t):
    f = wahl(("StoffRot", "LampionGruen", "StoffBlau", "LadenLila"))
    _stab(t, Vector((0, 0, 0)), Vector((0, 0, 0.2)), 0.008, "StoffCreme")
    m = Teil()
    ab._scheibe(m, 0, 0, 0, [(0.08, -0.012), (0.085, 0.0), (0.08, 0.012), (0, 0.012)], 20, "StoffCreme")
    for s in (-1, 1):
        kb._rohr(m, [(0.0075 * a * math.cos(a), s * 0.012, 0.0075 * a * math.sin(a)) for a in [k * 0.5 for k in range(22)]], 0.012, f)
    stelle(t, m, 0, 0, 0.26)


def glas_bonbon(t):
    kb.rng.random()
    for _ in range(26):
        a, r = kb.rng.uniform(0, TAU), 0.06 * math.sqrt(kb.rng.random())
        kb._kugel(t, (r * math.cos(a), r * math.sin(a), 0.03 + kb.rng.random() * 0.15), 0.022, wahl(("Apfel", "StoffGold", "StoffBlau", "LadenGruen", "Bluete", "StoffCreme")), 0.9, segs=7)
    t.lathe([(0.07, 0), (0.078, 0.006), (0.078, 0.014), (0.07, 0.014)], 0, 0, 16, "DingGold", cap=False)
    t.lathe([(0.072, 0.2), (0.085, 0.205), (0.08, 0.235), (0.03, 0.26), (0.02, 0.28), (0.001, 0.285)], 0, 0, 16, "Kupfer", cap=False)
    for k in range(6):
        a = TAU * k / 6
        _stab(t, Vector((0.076 * math.cos(a), 0.076 * math.sin(a), 0.01)), Vector((0.076 * math.cos(a), 0.076 * math.sin(a), 0.205)), 0.003, "DingGold")


def hut(t):
    f = wahl(("StoffBlau", "LadenLila", "LadenGruen", "StoffRot", "Eisen"))
    x, z, r = 0.0, 0.012, 0.085
    t.lathe([(0.15, 0.0), (0.155, 0.008), (0.085, 0.016)], 0, 0, 24, f, kb.ton(), cap=False)
    ringe = [(0, 0.012, 0.087), (0, 0.07, 0.075), (0.012, 0.14, 0.055), (0.035, 0.2, 0.036), (0.075, 0.24, 0.02), (0.115, 0.235, 0.004)]   # Spitze knickt um
    n = 16
    vs = [(cx + rr * math.cos(TAU * k / n), rr * math.sin(TAU * k / n), zz) for cx, zz, rr in ringe for k in range(n)]
    t.add(vs, [[a * n + k, a * n + (k + 1) % n, (a + 1) * n + (k + 1) % n, (a + 1) * n + k] for a in range(len(ringe) - 1) for k in range(n)], f, kb.ton(), True)
    t.lathe([(0.088, 0.018), (0.09, 0.02), (0.086, 0.045), (0.082, 0.045)], 0, 0, 20, "StoffGold", cap=False)
    kb._kugel(t, (0.125, 0, 0.23), 0.014, "DingGold", segs=8)


def uhr(t):
    m = Teil()
    ab._scheibe(m, 0, 0, 0, [(0.13, -0.03), (0.14, -0.02), (0.14, 0.02), (0.13, 0.03), (0, 0.03)], 28, "Holz")
    for s in (-1, 1):
        q = Teil()
        ab._scheibe(q, 0, -0.03, 0, [(0.108, 0.0), (0.108, 0.004), (0, 0.004)], 28, "Papier")
        kb._rohr(q, [(x, -0.034, z) for x, _, z in kreis(0.112, 24)], 0.009, "DingGold")
        a, b = kb.rng.uniform(0, TAU), kb.rng.uniform(0, TAU)
        _stab(q, Vector((0, -0.042, 0)), Vector((0.05 * math.cos(a), -0.042, 0.05 * math.sin(a))), 0.006, "Eisen")
        _stab(q, Vector((0, -0.044, 0)), Vector((0.085 * math.cos(b), -0.044, 0.085 * math.sin(b))), 0.004, "Eisen")
        for k in range(12):
            c, d = math.cos(TAU * k / 12), math.sin(TAU * k / 12)
            _stab(q, Vector((0.085 * c, -0.037, 0.085 * d)), Vector((0.1 * c, -0.037, 0.1 * d)), 0.003, "Eisen")
        m.join(gedreht(q, 0 if s < 0 else math.pi))
    stelle(t, m, 0, 0, 0.16)
    for s in (-1, 1):
        t.lathe([(0.025, 0.285), (0.032, 0.3), (0.02, 0.325), (0.002, 0.33)], s * 0.055, 0, 10, "DingGold", cap=False)
        _stab(t, Vector((s * 0.09, 0, 0)), Vector((s * 0.07, 0, 0.06)), 0.01, "DingGold")


def topf(t):
    r = kb.rng
    t.lathe([(0.05, 0), (0.055, 0.005), (0.075, 0.09), (0.085, 0.092), (0.085, 0.11), (0.07, 0.11), (0.068, 0.095), (0.002, 0.095)], 0, 0, 14, wahl(("Ziegel", "LadenTuerkis", "StoffGold")), kb.ton(), cap=False)
    bunt = r.random() < 0.6
    for _ in range(34):
        a, k = r.uniform(0, TAU), r.uniform(0.2, 1)
        n = Vector((math.cos(a) * 0.8, math.sin(a) * 0.8, 0.7))
        p = Vector((0.07 * k * math.cos(a), 0.07 * k * math.sin(a), 0.11 + 0.13 * r.random()))
        ab._blatt(t, p, n, Vector((n.x * 0.4, n.y * 0.4, 1)), r.uniform(0.04, 0.075), "Efeu", r, ab.BUCHE, 0.3)
        if bunt and r.random() < 0.3:
            kb._kugel(t, p + n * 0.05, 0.018, "Bluete", 0.7, (r.random(), r.random(), 1.0), 6)


def laterne(t):
    f = wahl(LAMPION)
    for z, r in ((0.0, 0.065), (0.2, 0.075)):
        t.lathe([(r * 0.9, z), (r, z + 0.006), (r, z + 0.018), (r * 0.8, z + 0.024)], 0, 0, 6, "Bronze", None, False)
    for k in range(6):
        c, s = math.cos(TAU * k / 6), math.sin(TAU * k / 6)
        _stab(t, Vector((0.058 * c, 0.058 * s, 0.01)), Vector((0.07 * c, 0.07 * s, 0.2)), 0.006, "Bronze")
    t.lathe([(0.02, 0.03), (0.045, 0.06), (0.05, 0.12), (0.025, 0.18), (0.002, 0.19)], 0, 0, 10, f, (1, 1, 1), cap=False)
    t.lathe([(0.082, 0.218), (0.05, 0.25), (0.015, 0.275), (0.002, 0.28)], 0, 0, 6, "Bronze", None, False, cap=False)
    kb._rohr(t, kreis(0.03, 12, 0.3), 0.004, "Bronze")


def windrad(t, gross=1.0):
    """Buntes Windrad am Stab; Rad schaut nach -Y."""
    _stab(t, Vector((0, 0.01, 0)), Vector((0, 0.01, 0.22)), 0.007, "Balken")
    stelle(t, rad(), 0, -0.01, 0.22)


def rad():
    t = Teil()
    for k in range(6):
        a, b = TAU * k / 6, TAU * (k + 0.75) / 6
        m = FARBEN[k % 5]
        vs = [(0, -0.004, 0), (0.12 * math.cos(a), 0, 0.12 * math.sin(a)), (0.085 * math.cos(b), -0.03, 0.085 * math.sin(b)), (0.045 * math.cos(b), -0.034, 0.045 * math.sin(b))]
        t.add(vs, [[0, 1, 2, 3], [3, 2, 1, 0]], m, (0.7, 0.5, 0.5))
    kb._kugel(t, (0, -0.012, 0), 0.016, "DingGold", segs=8)
    return t


def kristall(t):
    f = wahl(("Quarz",) + TRANK)
    for k in range(5):
        a, w = TAU * k / 4 + kb.rng.random(), 0.0 if k == 4 else kb.rng.uniform(0.2, 0.55)
        h, r = (0.28 if k == 4 else kb.rng.uniform(0.1, 0.19)), (0.036 if k == 4 else 0.022)
        m = Teil()
        m.lathe([(r * 0.7, 0), (r, h * 0.2), (r, h * 0.75), (0.002, h)], 0, 0, 6, f, kb.ton(), False, cap=False)
        stelle(t, m, 0.03 * math.cos(a) if k < 4 else 0, 0.03 * math.sin(a) if k < 4 else 0, 0.01, 1, a - math.pi / 2, -w)
    t.lathe([(0.075, 0), (0.08, 0.012), (0.06, 0.03), (0.002, 0.035)], 0, 0, 9, "Stein", None, False, cap=False)


def kaese(t):
    f, n = wahl(("StoffGold", "StoffCreme", "StoffGold")), 22
    r, h = 0.13, kb.rng.uniform(0.09, 0.13)
    bis = TAU * 0.84   # ein Stück fehlt
    P = [(0, 0)] + [(r * math.cos(bis * k / n), r * math.sin(bis * k / n)) for k in range(n + 1)]
    m = len(P)
    vs = [(x, y, 0) for x, y in P] + [(x, y, h) for x, y in P]
    t.add(vs, [[k, (k + 1) % m, m + (k + 1) % m, m + k] for k in range(m)] + [list(range(m))[::-1], [m + k for k in range(m)]], f, (0.75, 0.5, 0.5))
    for _ in range(7):
        a = kb.rng.uniform(0.2, bis - 0.2)
        kb._kugel(t, (r * 0.985 * math.cos(a), r * 0.985 * math.sin(a), kb.rng.uniform(0.02, h - 0.02)), 0.011, "Brot", segs=7)


def kanne(t):
    f = wahl(("LadenTuerkis", "StoffRot", "StoffBlau", "StoffCreme", "LadenLila"))
    t.lathe([(0.055, 0), (0.06, 0.008), (0.095, 0.05), (0.1, 0.1), (0.08, 0.15), (0.05, 0.172), (0.05, 0.18)], 0, 0, 20, f, kb.ton(), cap=False)
    t.lathe([(0.055, 0.178), (0.052, 0.19), (0.02, 0.212), (0.008, 0.215), (0.016, 0.232), (0.001, 0.245)], 0, 0, 16, "DingGold", cap=False)
    kb._rohr(t, [(0.085, 0, 0.06), (0.125, 0, 0.08), (0.145, 0, 0.13), (0.175, 0, 0.165)], 0.016, f)
    kb._rohr(t, [(-0.07 - 0.065 * math.sin(a), 0, 0.09 + 0.055 * math.cos(a)) for a in [math.pi * k / 10 for k in range(11)]], 0.01, "DingGold")


def feder(t):
    t.lathe([(0.055, 0), (0.06, 0.01), (0.055, 0.06), (0.025, 0.075), (0.03, 0.09), (0.02, 0.09)], 0, 0, 10, wahl(TRANK[2:] + ("LadenTuerkis",)), kb.ton(), False, cap=False)
    f = wahl(("StoffCreme", "StoffRot", "StoffBlau", "LadenTuerkis"))
    P = [Vector((0.01 + 0.09 * u * u, 0, 0.05 + 0.28 * u)) for u in [k / 12 for k in range(13)]]
    kb._rohr(t, P, 0.003, "StoffCreme")
    for i in range(3, 12):
        b = 0.045 * math.sin(math.pi * (i - 2) / 10.5) ** 0.7
        for s in (-1, 1):
            q = P[i] + Vector((s * b, 0.004 * (i % 2), 0.035))
            t.add([tuple(P[i]), tuple(q), tuple(P[i] + Vector((s * b * 0.8, 0, 0.055))), tuple(P[min(i + 1, 12)])], [[0, 1, 2, 3], [3, 2, 1, 0]], f, (0.6, 0.5, 0.5))


def topfkessel(t, sud=None):
    """Kleiner Zauberkessel, 0,3 m."""
    t.lathe([(0.03, 0.045), (0.1, 0.06), (0.14, 0.12), (0.14, 0.18), (0.115, 0.235), (0.13, 0.255), (0.135, 0.27), (0.12, 0.272), (0.105, 0.24)], 0, 0, 20, "Eisen", kb.ton(), cap=False)
    for k in range(3):
        a = TAU * k / 3 + 0.5
        _stab(t, Vector((0.09 * math.cos(a), 0.09 * math.sin(a), 0.07)), Vector((0.115 * math.cos(a), 0.115 * math.sin(a), 0)), 0.014, "Eisen")
    f = sud or wahl(("SudGruen", "SudLila"))
    t.lathe([(0.11, 0.235), (0.06, 0.241), (0.001, 0.243)], 0, 0, 18, f, (0.6, 0.5, 0.5), cap=False)
    for _ in range(6):
        a, r = kb.rng.uniform(0, TAU), kb.rng.uniform(0, 0.085)
        kb._kugel(t, (r * math.cos(a), r * math.sin(a), 0.24), kb.rng.uniform(0.01, 0.024), f, 0.8, segs=8)


DINGE = {"trank": (flasche, 0.2), "buch": (buch, 0.082), "suess": (glas_bonbon, 0.2), "hut": (hut, 0.33), "uhr": (uhr, 0.31), "pflanze": (topf, 0.24),
         "laterne": (laterne, 0.2), "spielzeug": (windrad, 0.26), "kristall": (kristall, 0.19), "kaese": (kaese, 0.28), "tee": (kanne, 0.34), "feder": (feder, 0.19), "kessel": (topfkessel, 0.31)}


def ware(art):
    """Auslage für ein Schaufenster: unten zwei Reihen, oben eine. Ursprung = Wandebene unter der Fenstermitte."""
    kb.saat(700 + sum(map(ord, art)))
    t = Teil()
    ding, breit = DINGE[art]
    t.box(-0.9, 0.9, -0.5, 0.25, 0.668, 0.68, wahl(("StoffRot", "StoffBlau", "StoffGold", "LadenLila")), 0.004, (0.6, 0.5, 0.5))
    for x in (-0.3, 0.3):   # Stufe in der Mitte
        t.box(x - 0.3, x + 0.3, -0.12, 0.25, 0.68, 0.86, "Balken", 0.01, kb.ton(kb.WAAG))
    for y, z, halb, s in ((-0.36, 0.68, 0.66, 1.0), (0.06, 0.86, 0.82, 1.35), (0.06, 1.386, 0.82, 1.5)):
        s *= 1.0 if art != "buch" else 0.95
        n = max(2, int(2 * halb / (breit * s * 1.04)))
        for i in range(n):
            if art != "buch" and kb.rng.random() < 0.06:
                continue
            m = Teil()
            (lolli if art == "suess" and (i % 3 == 1 or y < -0.3) else ding)(m)
            dreh = kb.rng.gauss(0, 0.06 if art == "buch" else 0.35)
            stelle(t, m, -halb + 2 * halb * (i + 0.5) / n, y + kb.rng.gauss(0, 0.012), z, s * kb.rng.uniform(0.9, 1.08), dreh)
    return t


# ---------- Schilder ----------

def ausleger():
    """Schmiedeeiserner Arm an der Wand (y = 0); das Schild hängt bei y = -0,71 und tanzt für sich."""
    kb.saat(300)
    t = Teil()
    kb._rohr(t, [(0, 0.05, 0.0), (0, -1.15, 0.0)], 0.018, "Eisen")
    kb._rohr(t, [(0, 0.05, -0.55)] + [(0, -0.85 * math.sin(a), -0.55 + 0.55 * (1 - math.cos(a))) for a in [math.pi / 2 * k / 8 for k in range(1, 9)]], 0.013, "Eisen")
    kb._rohr(t, [(0, -1.15 - 0.09 * (1 - k / 22) * math.sin(k * 0.45), 0.09 - 0.09 * (1 - k / 22) * math.cos(k * 0.45)) for k in range(20)], 0.012, "Eisen")
    return t


def ladenschild(art):
    """Die Ware dreimal so groß, darunter ein geschwungenes Brett; hängt quer zur Wand, Aufhängung im Ursprung."""
    kb.saat(330 + sum(map(ord, art)))
    m, d = Teil(), Teil()
    if art == "suess":
        lolli(d)
    else:
        DINGE[art][0](d)
    hoch = max(p[2] for p in d.v)
    s = 0.66 / hoch
    stelle(m, d, 0, 0, -0.2 - 0.66, s)
    for x in (-0.24, 0.24):
        kb._rohr(m, [(x, 0, 0.0), (x, 0, -0.9)], 0.008, "Eisen")
    brett = [(-0.36, -0.9), (-0.3, -0.95), (-0.36, -1.0), (0.36, -1.0), (0.3, -0.95), (0.36, -0.9), (0.18, -0.87), (0, -0.86), (-0.18, -0.87)]
    n = len(brett)
    vs = [(x, y, z) for y in (-0.05, 0.05) for x, z in brett]
    t = Teil()
    fs = [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)] + [list(range(n))[::-1], [n + k for k in range(n)]]
    m.add(vs, fs, wahl(("LadenRot", "LadenBlau", "LadenGruen", "LadenLila")), kb.ton(kb.WAAG))
    for y in (-0.055, 0.055):   # goldene Schnörkel statt Schrift
        kb._rohr(m, [(-0.24 + 0.48 * k / 16, y, -0.94 + 0.018 * math.sin(k * 1.35)) for k in range(17)], 0.007, "DingGold")
    t.join(gedreht(m, math.pi / 2))
    return t


# ---------- Magie ----------

def lampion(i):
    """Schwebender Papierlampion, Mitte im Ursprung."""
    kb.saat(500 + i)
    t, f = Teil(), LAMPION[i]
    rippen = 12
    prof = {0: [(0.1, -0.24), (0.2, -0.17), (0.25, -0.02), (0.22, 0.13), (0.1, 0.22)], 1: [(0.08, -0.32), (0.13, -0.24), (0.15, 0.0), (0.13, 0.24), (0.08, 0.32)],
            2: [(0.05, -0.3), (0.12, -0.16), (0.24, 0.08), (0.2, 0.18), (0.09, 0.23)], 3: [(0.1, -0.17), (0.24, -0.09), (0.3, 0.0), (0.24, 0.09), (0.1, 0.17)]}[i]
    fein = []
    for (a, b), (c, d) in zip(prof[:-1], prof[1:]):
        fein += [(a + (c - a) * k / 3, b + (d - b) * k / 3) for k in range(3)]
    fein.append(prof[-1])
    n = rippen * 4
    vs = [(r * (1 + 0.05 * abs(math.sin(rippen * TAU * k / n / 2))) * math.cos(TAU * k / n), r * (1 + 0.05 * abs(math.sin(rippen * TAU * k / n / 2))) * math.sin(TAU * k / n), z) for r, z in fein for k in range(n)]
    fs = [[a * n + k, a * n + (k + 1) % n, (a + 1) * n + (k + 1) % n, (a + 1) * n + k] for a in range(len(fein) - 1) for k in range(n)]
    t.add(vs, fs, f, (0.8, 0.5, 0.5), True)
    for (r, z), s in ((prof[0], -1), (prof[-1], 1)):
        t.lathe(sorted([(r * 1.06, z - 0.015), (r * 1.06, z + 0.015), (r * 0.5, z + s * 0.035)], key=lambda p: p[1]), 0, 0, 16, "Bronze")
    z = prof[0][1]
    kb._rohr(t, [(0, 0, z), (0, 0, z - 0.12)], 0.006, "StoffGold")
    kb._kugel(t, (0, 0, z - 0.12), 0.022, "DingGold", segs=8)
    for k in range(9):   # Quaste
        a = TAU * k / 9
        _stab(t, Vector((0.01 * math.cos(a), 0.01 * math.sin(a), z - 0.13)), Vector((0.025 * math.cos(a), 0.025 * math.sin(a), z - 0.28)), 0.005, "StoffGold")
    return t


def kessel(gross):
    """Zauberkessel über der Glut, steht auf einem Steinkranz. gross: 1 = Gasse, 2 = Riesenkessel auf dem Platz."""
    kb.saat(510 + gross)
    t, k = Teil(), Teil()
    topfkessel(k, "SudGruen" if gross == 1 else "SudLila")
    s = 3.1 if gross == 1 else 7.6
    if gross == 2:
        k.m = [ab.MI["Bronze"] if m == ab.MI["Eisen"] else m for m in k.m]
    stelle(t, k, 0, 0, 0.12, s)
    R = 0.15 * s
    n = 13 if gross == 1 else 24
    for i in range(n):   # Steinkranz
        a = TAU * i / n
        m = Teil()
        b = math.pi * R / n * 0.96
        m.box(-b, b, -0.09 * gross, 0.09 * gross, 0, kb.rng.uniform(0.13, 0.19) * gross, "Stein", 0.03, jitter=0.01)
        stelle(t, m, R * math.cos(a), R * math.sin(a), 0, 1, a + math.pi / 2)
    for i in range(9 * gross):   # Scheite und Glut
        a, r = kb.rng.uniform(0, TAU), R * kb.rng.uniform(0.1, 0.5)
        p = Vector((r * math.cos(a), r * math.sin(a), 0.06 * gross))
        q = Vector((math.cos(a + 0.6), math.sin(a + 0.6), 0.15)) * 0.2 * gross
        _stab(t, p - q, p + q, 0.035 * gross, "Balken")
        kb._kugel(t, (p.x, p.y, 0.04), 0.05 * gross, "Lampe", 0.6, (1, 1, 1), 6)
    if gross == 2:   # Runenband und Griffringe
        for z, r in ((0.165, 0.1425), (0.125, 0.1415)):
            kb._rohr(t, [(r * s * math.cos(TAU * i / 40), r * s * math.sin(TAU * i / 40), 0.12 + z * s) for i in range(41)], 0.025, "DingGold")
        for i in range(16):
            a = TAU * i / 16
            m = Teil()
            for x0, z0, x1, z1 in kb.rng.sample([(-0.07, -0.1, 0.07, 0.1), (0, -0.1, 0, 0.1), (-0.07, 0.1, 0.07, 0.0), (-0.07, -0.02, 0.07, -0.02), (-0.06, -0.1, -0.06, 0.1)], 2):
                _stab(m, Vector((x0, 0, z0)), Vector((x1, 0, z1)), 0.014, "SudLila")
            stelle(t, m, 0.1435 * s * math.cos(a), 0.1435 * s * math.sin(a), 0.12 + 0.145 * s, 1, a + math.pi / 2)
    return t


def loeffel(gross):
    """Rührlöffel, dreht sich um die Kesselmitte; Ursprung = Mitte des Suds."""
    kb.saat(520 + gross)
    t, s = Teil(), 1.0 if gross == 1 else 2.3
    a, b = Vector((0.2, 0, -0.12)) * s, Vector((-0.3, 0, 0.9)) * s
    kb._rohr(t, [a.lerp(b, k / 6) + Vector((0, 0.012 * s * math.sin(k * 1.3), 0)) for k in range(7)], 0.03 * s, "Rahmen")
    kb._kugel(t, a, 0.075 * s, "Rahmen", 0.6)
    kb._kugel(t, b, 0.05 * s, "DingGold")
    return t


def besen():
    """Besen, der allein fegt; Ursprung unten an den Borsten."""
    kb.saat(530)
    t, r = Teil(), kb.rng
    kb._rohr(t, [(0.02 * math.sin(k * 0.9), 0, 0.35 + k * 0.17) for k in range(8)], 0.018, "Holz")
    for _ in range(150):
        a, d = r.uniform(0, TAU), math.sqrt(r.random())
        _stab(t, Vector((0.035 * d * math.cos(a), 0.035 * d * math.sin(a), 0.46)), Vector((0.16 * d * math.cos(a), 0.07 * d * math.sin(a), r.uniform(0, 0.05))), 0.004, "Brot")
    for z in (0.38, 0.43):
        kb._rohr(t, [(0.052 * math.cos(TAU * k / 12), 0.045 * math.sin(TAU * k / 12), z) for k in range(13)], 0.008, "StoffRot")
    return t


def flugbuch(i):
    """Aufgeschlagenes Buch, flattert um seine Mitte."""
    kb.saat(540 + i)
    t, f = Teil(), ("StoffRot", "StoffBlau", "LadenGruen")[i]
    for s in (-1, 1):
        w, h = 0.2, 0.15
        for d, mat, k in ((0.0, f, 1.0), (0.012, "Papier", 0.94), (0.03, "Papier", 0.92)):
            P = [(s * w * k * u, 0.13 * math.sin(u * 1.5) + d * (1 - 0.4 * u)) for u in [j / 6 for j in range(7)]]
            vs = [(x, y, z) for x, z in P for y in (-h * k, h * k)]
            fs = [[2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1] for j in range(6)]
            t.add(vs, fs, mat, (0.7, 0.5, 0.5), True)
            t.add([(x, y, z - 0.004) for x, y, z in vs], [q[::-1] for q in fs], mat, (0.7, 0.5, 0.5), True)
    return t


def papiervogel():
    """Gefalteter Papiervogel, fliegt nach -Y."""
    kb.saat(550)
    t = Teil()
    N, S, L, H = (0, -0.3, 0.06), (0, 0.3, 0.12), 0.36, (0, -0.05, -0.05)
    for s in (-1, 1):
        for f in ([N, (s * 0.05, -0.04, 0.05), H], [(s * 0.05, -0.04, 0.05), S, H], [(0, -0.12, 0.05), (s * L, 0.02, 0.17), (0, 0.13, 0.05)]):
            t.add([Vector(p) for p in f], [[0, 1, 2], [2, 1, 0]], "Papier", (0.85, 0.5, 0.5))
    t.add([N, (0, -0.4, 0.0), (0, -0.28, 0.0)], [[0, 1, 2], [2, 1, 0]], "StoffRot", (0.7, 0.5, 0.5))
    return t


def teespiel():
    """Schwebende Kanne, gießt sich selbst aus."""
    kb.saat(560)
    t, k = Teil(), Teil()
    kanne(k)
    m = Matrix.Rotation(0.6, 4, "Y") @ Matrix.Scale(1.9, 4)
    k.v = [tuple(m @ Vector(p)) for p in k.v]
    t.join(k)
    aus = m @ Vector((0.18, 0, 0.165))
    P = [aus + Vector((0.09 * u, 0, -0.62 * u * u)) for u in [j / 8 for j in range(9)]]
    kb._rohr(t, P, 0.011, "LampionGold")
    c = P[-1]
    t.lathe([(0.03, c.z - 0.06), (0.06, c.z - 0.03), (0.075, c.z + 0.03), (0.068, c.z + 0.03), (0.05, c.z - 0.02)], c.x, 0, 16, "StoffCreme", cap=False)
    t.lathe([(0.1, c.z - 0.06), (0.11, c.z - 0.05), (0.03, c.z - 0.065)], c.x, 0, 18, "StoffRot", cap=False)
    return t


def fahne(mat):
    """Einzelner Zauberwimpel: geschwungenes Tuch mit Schwalbenschwanz unter einem goldenen Stäbchen; hängt an nichts. Aufhängung im Ursprung, Tuch in der XZ-Ebene."""
    kb.saat(600 + sum(map(ord, mat)))
    t = Teil()
    kb._rohr(t, [(-0.25, 0, 0.01), (-0.2, 0, 0.0), (0.2, 0, 0.0), (0.25, 0, 0.01)], 0.011, "DingGold")
    for s in (-1, 1):
        kb._rohr(t, [(s * (0.25 + 0.035 * math.sin(a)), 0, 0.045 - 0.035 * math.cos(a)) for a in [k * 0.6 for k in range(8)]], 0.006, "DingGold")
    nx, nz = 10, 12
    tuch = lambda u, v: (0.2 * u * (1 - 0.42 * v), 0.035 * math.sin(v * 4.2 + u * 1.3) * v + 0.016 * math.sin(u * 6) * (0.3 + v), -0.012 - v * (0.5 - 0.13 * (1 - abs(u))))
    fs = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(nz) for i in range(nx)]
    vs = [tuch(2 * i / nx - 1, j / nz) for j in range(nz + 1) for i in range(nx + 1)]
    for d, um in ((-0.003, True), (0.003, False)):
        t.add([(x, y + d, z) for x, y, z in vs], [f[::-1] for f in fs] if um else fs, mat, (0.65, 0.5, 0.5), True)
        kb._rohr(t, [(p[0], p[1] + d * 3, p[2]) for p in [tuch(-0.9, k / 12) for k in range(13)]], 0.005, "DingGold")
        kb._rohr(t, [(p[0], p[1] + d * 3, p[2]) for p in [tuch(0.9, k / 12) for k in range(13)]], 0.005, "DingGold")
        q = [(0.055 * (1 if k % 2 == 0 else 0.45) * math.sin(TAU * k / 10), 0.055 * (1 if k % 2 == 0 else 0.45) * math.cos(TAU * k / 10)) for k in range(10)]   # Sternchen im Tuch
        ring = list(range(10))
        t.add([(x, tuch(x / 0.17, 0.33)[1] + d * 3, z - 0.18) for x, z in q], [ring if um else ring[::-1]], "DingGold", (0.7, 0.5, 0.5))
    return t


def stern():
    """Leuchtender, bauchiger Stern."""
    t, n = Teil(), 10
    r = [0.13 if k % 2 == 0 else 0.06 for k in range(n)]
    vs = [(r[k] * math.sin(TAU * k / n), 0, r[k] * math.cos(TAU * k / n)) for k in range(n)] + [(0, -0.05, 0), (0, 0.05, 0)]
    fs = [[k, (k + 1) % n, n] for k in range(n)] + [[(k + 1) % n, k, n + 1] for k in range(n)]
    t.add(vs, ab.orient(vs, fs, Vector((0, 0, 0))), "LampionGold", (1, 1, 1))
    kb.saat(630)
    for _ in range(26):   # Funkenstaub ringsum
        p = Vector((kb.rng.gauss(0, 0.32), kb.rng.gauss(0, 0.12), kb.rng.gauss(-0.05, 0.16)))
        q = kb.rng.uniform(0.004, 0.011)
        e = [p + Vector(v) * q for v in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.6), (0, 0, -1.6))]
        t.add(e, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]], "LampionGold", (1, 1, 1))
    return t


def lichtperle(mat):
    """Frei schwebendes Licht: Glaskugel mit goldener Kappe und zwei winzigen Flügeln."""
    kb.saat(620)
    t = Teil()
    kb._kugel(t, (0, 0, 0), 0.075, mat, 1.1, (1, 1, 1), 14)
    t.lathe([(0.03, 0.07), (0.04, 0.078), (0.02, 0.1), (0.004, 0.115)], 0, 0, 10, "DingGold", cap=False)
    for s in (-1, 1):
        for k, (l, w) in enumerate(((0.17, 0.5), (0.13, 0.05), (0.09, -0.35))):   # drei Federn je Flügel
            a = Vector((s * 0.06, 0, 0.03))
            b = a + Vector((s * math.cos(w), 0, math.sin(w))) * l
            m = a.lerp(b, 0.55) + Vector((0, 0.012, -0.03))
            o = a.lerp(b, 0.5) + Vector((0, 0.012, 0.022))
            t.add([a, m, b, o], [[0, 1, 2, 3], [3, 2, 1, 0]], "StoffCreme", (0.9, 0.5, 0.5))
    return t


def windrad_gross():
    kb.saat(570)
    t = Teil()
    stelle(t, rad(), 0, 0, 0, 4.2)
    return t


def windradstab():
    kb.saat(571)
    t = Teil()
    kb._rohr(t, [(0, 0.08, 0), (0, 0.08, 2.6)], 0.035, "LadenBlau")
    _stab(t, Vector((0, 0.1, 2.6)), Vector((0, -0.01, 2.6)), 0.02, "DingGold")
    kb._kugel(t, (0, 0.08, 2.66), 0.06, "DingGold")
    return t


def gassenbogen():
    """Holzbogen über dem Eingang einer Ladengasse: Ranken, Blüten, Lampions. Durchgang 4 m, quer zur X-Achse."""
    kb.saat(580)
    t, r = Teil(), kb.rng
    for s in (-1, 1):
        t.box(s * 2.2 - 0.12, s * 2.2 + 0.12, -0.12, 0.12, 0, 3.2, "Balken", 0.03, kb.ton())
        t.box(s * 2.2 - 0.2, s * 2.2 + 0.2, -0.2, 0.2, 0, 0.3, "Zier", 0.04)
    P = [(2.2 * math.cos(math.pi * k / 24), 3.15 + 1.35 * math.sin(math.pi * k / 24) * (1 + 0.12 * math.cos(4 * math.pi * k / 24))) for k in range(25)]
    for y in (-0.12, 0.06):
        t.sweep(P[::-1], [(-0.09, y), (-0.09, y + 0.07), (0.09, y + 0.07), (0.09, y)], "Balken", kb.ton(kb.WAAG))
    for _ in range(1500):
        k = r.uniform(-7, 31)
        if 0 <= k <= 24:
            x, z = P[int(k)]
        else:
            x, z = (2.2 if k < 0 else -2.2), 3.15 + (k if k < 0 else 24 - k) * 0.36
        if z < 0.6 + 0.8 * r.random():
            continue
        p = Vector((x + r.gauss(0, 0.13), r.gauss(0, 0.12), z + r.gauss(0, 0.13) - 0.25 * r.random() ** 4))
        n = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0.3, 0.6)))
        ab._blatt(t, p, n, Vector((r.gauss(0, 1), r.gauss(0, 1), 0.4)), r.uniform(0.06, 0.11), "Efeu", r, ab.EFEU, 0.2)
        if r.random() < 0.2:
            kb._kugel(t, p + n.normalized() * 0.05, r.uniform(0.03, 0.055), "Bluete", 0.7, (r.random(), r.random(), 1.0), 7)
    for k, i in ((6, 0), (12, 1), (18, 2)):
        x, z = P[k]
        kb._rohr(t, [(x, 0, z), (x, 0, z - 0.42)], 0.008, "Eisen")
        stelle(t, lampion(i), x, 0, z - 0.66, 0.9)
    return t


TEILE = {"SM_Kessel_Ware_" + a: (lambda a=a: ware(a)) for a in DINGE}
TEILE.update({"SM_Kessel_Schild_" + a: (lambda a=a: ladenschild(a)) for a in DINGE})
TEILE.update({"SM_Kessel_Lampion_" + b: (lambda i=i: lampion(i)) for i, b in enumerate("ABCD")})
TEILE.update({"SM_Kessel_Flugbuch_" + b: (lambda i=i: flugbuch(i)) for i, b in enumerate("ABC")})
TEILE.update({
    "SM_Kessel_Ausleger": ausleger, "SM_Kessel_Topf": lambda: kessel(1), "SM_Kessel_Topf_Gross": lambda: kessel(2),
    "SM_Kessel_Loeffel": lambda: loeffel(1), "SM_Kessel_Loeffel_Gross": lambda: loeffel(2), "SM_Kessel_Besen": besen, "SM_Kessel_Papiervogel": papiervogel,
    "SM_Kessel_Teespiel": teespiel, "SM_Kessel_Windrad": windrad_gross, "SM_Kessel_Windradstab": windradstab, "SM_Kessel_Gassenbogen": gassenbogen,
})
TEILE.update({"SM_Kessel_Dampf_" + f: (lambda f=f: kb.dampf("Rauch" + f, 5.0, 1.8)) for f in ("Rosa", "Gruen", "Blau", "Gold", "Lila")})
TEILE.update({"SM_Kessel_Girlande_" + f: (lambda f=f: fahne("Stoff" + f)) for f in ("Rot", "Creme", "Blau", "Gold")})
TEILE.update({"SM_Kessel_Girlande_Licht" + f: (lambda f=f: lichtperle("Lampion" + f)) for f in ("Rot", "Gold", "Blau", "Gruen")})
TEILE["SM_Kessel_Girlande_Stern"] = stern
