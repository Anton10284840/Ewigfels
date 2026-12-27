"""
Kulisse des Prologs (M101): Schlafsaal unterm Dach, Steg, Boot, Ufer. Jedes Brett ein eigenes, abgenutztes Stück,
Decken aus der Stoffsimulation. Eigene Arbeit, keine Fremdteile.

  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/prolog_bauteile.py -- <Zielordner> [Teil,Teil]

Meter, Z oben. UV in Metern, Holzfaser läuft in V. Eckenfarbe: R Helligkeit, G Kante (abgenutzt), B Zufall je Stück.
Import und Materialien: Scripts/Python/build_prolog.py
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["."]
T2 = 2 * math.pi
rng = random.Random(101)
OBEN = Vector((0, 0, 1))


def rausch(p, f=1.0, s=0.0):
    return noise.noise(Vector(p) * f + Vector((s, s * 1.7, -s)))


class Teil:
    """Sammelt Flächen mit UV und Eckenfarbe, am Ende ein Blender-Objekt."""

    def __init__(self):
        self.v, self.f, self.uv, self.c, self.m, self.mats = [], [], [], [], [], []

    def _mat(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def netz(self, verts, faces, uvs, mat, farbe=None):
        """uvs: je Fläche eine Liste; farbe: ein Wert für alles oder je Ecke des Netzes."""
        o, m = len(self.v), self._mat(mat)
        farbe = farbe or ton()
        self.v += [tuple(p) for p in verts]
        for f, u in zip(faces, uvs):
            self.f.append([o + i for i in f])
            self.uv.append(u)
            self.c.append([farbe[i] for i in f] if isinstance(farbe, list) else [farbe] * len(f))
            self.m.append(m)

    def gitter(self, punkte, mat, uv=None, farbe=None, zu=False):
        """punkte[j][i]; uv(i, j) in Metern. zu: in i-Richtung geschlossen."""
        nj, ni = len(punkte), len(punkte[0])
        lu, lv = [0.0], [0.0]
        for i in range(1, ni + 1):
            lu.append(lu[-1] + (Vector(punkte[nj // 2][i % ni]) - Vector(punkte[nj // 2][i - 1])).length)
        for j in range(1, nj):
            lv.append(lv[-1] + (Vector(punkte[j][0]) - Vector(punkte[j - 1][0])).length)
        a, b = rng.random(), rng.random() * 2
        uv = uv or (lambda i, j: (a + lu[i], b + lv[j]))
        fs, us = [], []
        for j in range(nj - 1):
            for i in range(ni if zu else ni - 1):
                k = (i + 1) % ni
                fs.append([j * ni + i, j * ni + k, (j + 1) * ni + k, (j + 1) * ni + i])
                us.append([uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)])
        self.netz([p for r in punkte for p in r], fs, us, mat, farbe)

    def bohle(self, a, b, breite, dicke, mat="Holz", oben=OBEN, r=0.007, krumm=0.0, wetter=1.0, hell=None):
        """Brett oder Balken von a nach b; dicke in Richtung oben. Kanten gerundet, stellenweise ausgebrochen."""
        a, b = Vector(a), Vector(b)
        lang = (b - a).length
        w = (b - a) / lang
        s = w.cross(oben).normalized()
        t = s.cross(w)
        r = min(r, breite * 0.3, dicke * 0.3)
        quer = []   # (seite, hoch, kante)
        for sx, sy, w0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for k in range(4):
                q = math.radians(w0 + 30 * k)
                quer.append((sx * (breite / 2 - r) + r * math.cos(q), sy * (dicke / 2 - r) + r * math.sin(q), 1.0))
            nx, ny = (0, 1) if w0 in (0, 180) else (1, 0)   # Zwischenpunkte auf der folgenden Seite
            for q in (0.6, 0.0, -0.6):
                quer.append((q * sx * (breite / 2 - r), sy * dicke / 2, 0.0) if ny else (sx * breite / 2, q * sy * (dicke / 2 - r), 0.0))
        n = max(2, min(90, round(lang / 0.07)))
        zufall, seed = rng.random(), rng.random() * 90
        hell = 0.5 + rng.gauss(0, 0.17) if hell is None else hell
        ringe, farben = [], []
        for j in range(n + 3):
            q = min(max((j - 1) / n, 0), 1) * lang
            ende = 1 if j in (0, n + 2) else 0
            q += (r if j == 0 else -r if j == n + 2 else 0) * 0 + (0 if ende else (r if j == 1 else -r if j == n + 1 else 0))
            mitte = a + w * q + t * krumm * rausch((q * 0.5, seed, 0)) + s * krumm * 0.6 * rausch((q * 0.5, 0, seed))
            ring = []
            for x, y, kante in quer:
                bruch = kante * wetter * max(0, rausch((q * 5, x * 9, y * 9), 1, seed) - 0.12) * r * 2.2
                well = 0.0016 * wetter * rausch((q * 2.2, x * 14, y * 14), 1, seed)
                k = 1 - (r / max(breite, dicke) * 1.6 if ende else 0)
                l = math.hypot(x, y)
                ring.append(mitte + (s * x + t * y) * (k * (1 - (bruch - well) / max(l, 0.01))))
                farben.append((min(max(hell, 0.02), 0.98), 0.75 * kante + 0.25 * ende, zufall))
            ringe.append(ring)
        o = rng.random(), rng.random() * 2
        nq = len(quer)
        um = [0.0]
        for i in range(nq):
            p, q = quer[i], quer[(i + 1) % nq]
            um.append(um[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
        fs, us = [], []
        for j in range(n + 2):
            v0, v1 = o[1] + lang * j / (n + 2), o[1] + lang * (j + 1) / (n + 2)
            for i in range(nq):
                k = (i + 1) % nq
                fs.append([j * nq + k, j * nq + i, (j + 1) * nq + i, (j + 1) * nq + k])
                us.append([(o[0] + um[i + 1], v0), (o[0] + um[i], v0), (o[0] + um[i], v1), (o[0] + um[i + 1], v1)])
        stirn = [(o[0] + x, o[1] + y * 0.6) for x, y, _ in quer]
        fs += [list(range(nq)), [(n + 2) * nq + i for i in range(nq)][::-1]]
        us += [stirn, stirn[::-1]]
        self.netz([p for ring in ringe for p in ring], fs, us, mat, farben)

    def quader(self, x0, x1, y0, y1, z0, z1, mat="Holz", **kw):
        """Achsparalleles Stück, Faser entlang der längsten Seite."""
        d = (x1 - x0, y1 - y0, z1 - z0)
        c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        ax = max(range(3), key=lambda i: d[i])
        e = Vector((0, 0, 0))
        e[ax] = d[ax] / 2
        if ax == 2:
            self.bohle(c - e, c + e, d[0], d[1], mat, oben=Vector((0, 1, 0)), **kw)
        else:
            self.bohle(c - e, c + e, d[1 - ax], d[2], mat, **kw)

    def dreh(self, prof, ort=(0, 0, 0), mat="Holz", segs=28, achse=None, farbe=None, eier=0.0):
        """Drehteil, prof = [(Radius, Höhe)]. achse: Matrix 3x3 zum Kippen."""
        glatt = []   # Profil verfeinern, damit Rundungen rund bleiben
        for i, (r, z) in enumerate(prof):
            glatt.append((r, z))
            if i < len(prof) - 1 and math.dist(prof[i], prof[i + 1]) > 0.09:
                n = int(math.dist(prof[i], prof[i + 1]) / 0.07) + 1
                glatt += [(r + (prof[i + 1][0] - r) * k / n, z + (prof[i + 1][1] - z) * k / n) for k in range(1, n)]
        s0, o = rng.random() * 50, Vector(ort)
        pts = []
        for r, z in glatt:
            reihe = []
            for i in range(segs):
                q = T2 * i / segs
                rr = r * (1 + eier * rausch((math.cos(q), math.sin(q), z * 2.5), 1, s0))
                p = Vector((rr * math.cos(q), rr * math.sin(q), z))
                reihe.append(o + (achse @ p if achse else p))
            pts.append(reihe)
        self.gitter(pts, mat, farbe=farbe, zu=True)

    def rohr(self, punkte, r, mat="Eisen", segs=10, r1=None, farbe=None):
        """Rundstab oder Seil entlang von Punkten, mit Kappen."""
        p = [Vector(q) for q in punkte]
        n = None
        reihen = []
        for i, q in enumerate(p):
            w = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
            n = (n - w * n.dot(w)).normalized() if n and (n - w * n.dot(w)).length > 1e-4 else w.orthogonal().normalized()
            b = w.cross(n)
            rr = r + ((r1 if r1 is not None else r) - r) * i / (len(p) - 1)
            reihen.append([q + (n * math.cos(T2 * k / segs) + b * math.sin(T2 * k / segs)) * rr for k in range(segs)])
        reihen = [[p[0]] * segs] + reihen + [[p[-1]] * segs]
        self.gitter(reihen, mat, farbe=farbe, zu=True)

    def dazu(self, o, mx=Matrix.Identity(4)):
        n = len(self.v)
        self.v += [tuple(mx @ Vector(p)) for p in o.v]
        self.f += [[n + i for i in f] for f in o.f]
        self.uv += o.uv
        self.c += o.c
        self.m += [self._mat(o.mats[i]) for i in o.m]
        return self

    def objekt(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.polygons.foreach_set("material_index", self.m)
        uv = me.uv_layers.new(name="UV")
        uv.data.foreach_set("uv", np.array([c for f in self.uv for c in f], np.float32).ravel())
        at = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        at.data.foreach_set("color", np.array([(*c, 1.0) for f in self.c for c in f], np.float32).ravel())
        me.validate()
        me.shade_smooth_by_angle(angle=math.radians(50)) if hasattr(me, "shade_smooth_by_angle") else me.shade_smooth()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        md = ob.modifiers.new("n", "WEIGHTED_NORMAL")
        md.keep_sharp = True
        ob.modifiers.new("t", "TRIANGULATE").keep_custom_normals = True
        return ob


def ton(hell=None):
    return (min(max(rng.gauss(0.5, 0.13) if hell is None else hell, 0.05), 0.95), 0.0, rng.random())


def lage(x=0, y=0, z=0, dreh=0.0, kipp=0.0, roll=0.0, s=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(dreh, 4, "Z") @ Matrix.Rotation(kipp, 4, "Y") @ Matrix.Rotation(roll, 4, "X") @ Matrix.Scale(s, 4)


# ---------- Kleinteile ----------

def kerze(t, x, y, z, h=0.16, r=0.022, an=True):
    t.dreh([(0, z), (r * 1.7, z), (r * 1.4, z + 0.01), (r, z + 0.025), (r * 0.97, z + h), (r * 0.7, z + h + 0.006), (r * 0.4, z + h - 0.004), (0, z + h - 0.004)], (x, y, 0), "Wachs", 16, eier=0.12)
    for _ in range(3):   # Wachsnasen
        q = rng.random() * T2
        l = rng.uniform(0.3, 0.8) * h
        t.rohr([(x + r * math.cos(q), y + r * math.sin(q), z + h), (x + r * 1.08 * math.cos(q), y + r * 1.08 * math.sin(q), z + h - l * 0.5), (x + r * 1.1 * math.cos(q), y + r * 1.1 * math.sin(q), z + h - l)], 0.004, "Wachs", 8, 0.006)
    if an:
        t.dreh([(0, z + h), (0.007, z + h + 0.012), (0.0095, z + h + 0.024), (0.006, z + h + 0.042), (0, z + h + 0.06)], (x, y, 0), "Flamme", 12, farbe=(0.5, 0, 0.5))


def buch(t, x, y, z, b, h, d, stoff, liegt=True, dreh=0.0):
    """Einband, Buchblock, Bünde."""
    o = Teil()
    o.quader(-b / 2, b / 2, -h / 2, h / 2, 0, 0.004, stoff, r=0.0015, wetter=0.4)
    o.quader(-b / 2, b / 2, -h / 2, h / 2, d - 0.004, d, stoff, r=0.0015, wetter=0.4)
    o.quader(-b / 2 - 0.003, -b / 2 + 0.004, -h / 2, h / 2, 0, d, stoff, r=0.003, wetter=0.4)
    o.quader(-b / 2 + 0.004, b / 2 - 0.005, -h / 2 + 0.004, h / 2 - 0.004, 0.004, d - 0.004, "Papier", r=0.001, wetter=0.2)
    for k in (-0.3, 0, 0.3):
        o.quader(-b / 2 - 0.005, -b / 2, h * k - 0.004, h * k + 0.004, 0.002, d - 0.002, stoff, r=0.002)
    t.dazu(o, lage(x, y, z, dreh) if liegt else lage(x, y, z, dreh) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(-math.pi / 2, 4, "Y"))


BUCH = ("LederRot", "LederBlau", "LederGruen", "LederBraun")


def regalreihe(t, x0, x1, y, z, tief=0.15):
    x = x0
    while x < x1 - 0.03:
        d, h = rng.uniform(0.018, 0.045), rng.uniform(0.17, 0.25)
        if rng.random() < 0.88:
            buch(t, x + d / 2, y, z + h / 2, tief, h, d, rng.choice(BUCH), False)
        x += d + 0.002


def laterne_kopf(t, z=0.0):
    """Sechseckige Laterne, 0,42 m hoch, Unterkante z: Eisen, Bernsteinglas, Kerze."""
    ecken = [(math.cos(T2 * i / 6), math.sin(T2 * i / 6)) for i in range(6)]
    t.dreh([(0, z), (0.105, z), (0.115, z + 0.008), (0.112, z + 0.022), (0.09, z + 0.03), (0, z + 0.03)], mat="Eisen", segs=6)
    t.dreh([(0.09, z + 0.29), (0.125, z + 0.29), (0.128, z + 0.302), (0.075, z + 0.352), (0.045, z + 0.362), (0.045, z + 0.385), (0.055, z + 0.39), (0.02, z + 0.42), (0, z + 0.422)], mat="Eisen", segs=6)
    for x, y in ecken:
        t.rohr([(x * 0.1, y * 0.1, z + 0.02), (x * 0.1, y * 0.1, z + 0.30)], 0.006, "Eisen", 8)
    for i in range(6):
        a, b = ecken[i], ecken[(i + 1) % 6]
        t.rohr([(a[0] * 0.1, a[1] * 0.1, z + 0.16), (b[0] * 0.1, b[1] * 0.1, z + 0.16)], 0.003, "Eisen", 6)
        t.netz([(a[0] * .095, a[1] * .095, z + .03), (b[0] * .095, b[1] * .095, z + .03), (b[0] * .095, b[1] * .095, z + .29), (a[0] * .095, a[1] * .095, z + .29)],
               [[0, 1, 2, 3]], [[(0, 0), (1, 0), (1, 1), (0, 1)]], "Laternenglas", (0.5, 0, rng.random()))
    ring = [(0.03 * math.cos(q), 0, z + 0.45 + 0.03 * math.sin(q)) for q in [T2 * i / 16 for i in range(17)]]
    t.rohr(ring, 0.005, "Eisen", 8)


def seilrolle(t, x, y, z, r=0.2, lagen=4):
    pts = []
    for i in range(lagen * 28):
        q = T2 * i / 28
        rr = r - 0.032 * (i / 28 % 2.0) + 0.006 * rausch((q, 0, 0))
        pts.append((x + rr * math.cos(q), y + rr * math.sin(q), z + 0.016 + 0.021 * (i // 28) * 0.8 + 0.006 * rausch((q * 0.7, 3, 0))))
    pts.append((x + r * 1.5, y + 0.1, z + 0.014))
    t.rohr(pts, 0.0155, "Seil", 8)


# ---------- Schlafsaal: x -6.5..6.5, y -4.5..4.5, Traufe 2.7, First 5.6. Boden z = 0 ----------

LX, LY, TRAUFE, FIRST = 6.5, 4.5, 2.7, 5.6
FENSTER = (-4.0, 0.0, 4.0)
FB, FU, FO = 1.15, 1.12, 2.42   # Fenster: Breite, Unterkante, Oberkante


def boden():
    t = Teil()
    y = -LY - 0.1
    while y < LY + 0.1:
        b = rng.uniform(0.17, 0.27)
        x = -LX - 0.1 - rng.uniform(0, 2)
        while x < LX + 0.1:
            l = rng.uniform(2.2, 4.4)
            z = rng.uniform(-0.0035, 0.0015)
            t.bohle((max(x, -LX - 0.1) + 0.0015, y + b / 2, z - 0.02), (min(x + l, LX + 0.1) - 0.0015, y + b / 2, z - 0.02 + rng.uniform(-0.002, 0.002)), b - 0.005, 0.04, "Dielen", r=0.005, krumm=0.003)
            for ex in (x + 0.05, x + l - 0.05):
                for ey in (0.22, 0.78):
                    if abs(ex) < LX:
                        t.dreh([(0.0058, z - 0.001), (0.005, z + 0.0012), (0, z + 0.0016)], (ex, y + b * ey, 0), "Eisen", 8)
            x += l
        y += b
    t.quader(-LX - 0.3, LX + 0.3, -LY - 0.3, LY + 0.3, -0.3, -0.045, "Dunkel", r=0.002)
    return t


def putzfeld(t, x0, x1, z0, z1, y=0.0, oben=None, mat="Putz"):
    """Handverputzte Fläche in der XZ-Ebene, sichtbar von -Y. oben(x): Dachschräge."""
    ni, nj = max(2, int((x1 - x0) / 0.06)), max(2, int((z1 - z0) / 0.06))
    pts = []
    for j in range(nj + 1):
        reihe = []
        for i in range(ni + 1):
            x = x0 + (x1 - x0) * i / ni
            zo = oben(x) if oben else z1
            z = z0 + (zo - z0) * j / nj
            reihe.append((x, y + 0.016 * rausch((x, z, 0), 0.9) + 0.007 * rausch((x, z, 5), 3.1), z))
        pts.append(reihe)
    t.gitter(pts, mat, uv=lambda i, j: (pts[j][min(i, ni)][0], pts[j][min(i, ni)][2]), farbe=(0.5, 0, 0.5))


def vertaefelung(t, x0, x1, h=1.0):
    x = x0
    while x < x1 - 0.01:
        b = min(rng.uniform(0.11, 0.15), x1 - x)
        t.quader(x + 0.002, x + b - 0.002, -0.035, -0.012, 0.1, h - 0.03, "Holz", r=0.006)
        x += b
    t.quader(x0, x1, -0.052, -0.01, 0, 0.13, "Holz", r=0.01)
    t.quader(x0, x1, -0.075, 0.0, h - 0.04, h, "Holz", r=0.012)
    t.quader(x0, x1, -0.05, -0.01, h - 0.085, h - 0.04, "Holz", r=0.012)


def fensterteil(t, cx):
    """Laibung, Blendrahmen, zwei Flügel mit Sprossen, Fensterbank, Leinenvorhänge."""
    b, u, o, tief = FB, FU, FO, 0.34
    for s in (-1, 1):   # Laibung aus Putz
        t.gitter([[(cx + s * b / 2, tief * q * 1.0, z) for q in ((0, .5, 1) if s < 0 else (1, .5, 0))] for z in np.linspace(u, o, 12)], "Putz")
    t.gitter([[(x, tief * q, o) for q in (1, .5, 0)] for x in np.linspace(cx + b / 2, cx - b / 2, 12)], "Putz")
    t.quader(cx - b / 2 - 0.1, cx + b / 2 + 0.1, -0.14, tief, u - 0.045, u, "Holz", r=0.012)
    for s in (-1, 1):   # Stock außen herum, sichtbar auf dem Putz
        t.quader(min(cx + s * b / 2, cx + s * (b / 2 + 0.11)), max(cx + s * b / 2, cx + s * (b / 2 + 0.11)), -0.05, 0.03, u - 0.12, o + 0.11, "Balken", r=0.012)
    t.quader(cx - b / 2 - 0.16, cx + b / 2 + 0.16, -0.06, 0.03, o, o + 0.13, "Balken", r=0.014)
    y = tief - 0.09
    for x0, x1 in ((cx - b / 2, cx - 0.004), (cx + 0.004, cx + b / 2)):   # Flügel
        for x in (x0 + 0.027, x1 - 0.027):
            t.quader(x - 0.027, x + 0.027, y, y + 0.045, u, o, "Holz", r=0.007)
        for z in (u + 0.032, o - 0.027):
            t.quader(x0, x1, y + 0.002, y + 0.043, z - 0.03, z + 0.03, "Holz", r=0.007)
        for k in (1, 2):
            z = u + (o - u) * k / 3
            t.quader(x0 + 0.04, x1 - 0.04, y + 0.008, y + 0.038, z - 0.011, z + 0.011, "Holz", r=0.005)
        m = (x0 + x1) / 2
        t.quader(m - 0.011, m + 0.011, y + 0.008, y + 0.038, u + 0.04, o - 0.04, "Holz", r=0.005)
    t.rohr([(cx + 0.03, y, u + 0.62), (cx + 0.03, y - 0.03, u + 0.62), (cx + 0.03, y - 0.035, u + 0.53)], 0.006, "Messing", 8)
    # Stange und Vorhänge
    zs, ys = o + 0.17, -0.12
    t.rohr([(cx - b / 2 - 0.3, ys, zs), (cx + b / 2 + 0.3, ys, zs)], 0.011, "Messing", 12)
    for s in (-1, 1):
        t.dreh([(0, -0.02), (0.02, -0.012), (0.025, 0), (0.018, 0.016), (0, 0.03)], (cx + s * (b / 2 + 0.31), ys, zs), "Messing", 14, Matrix.Rotation(math.pi / 2 * s, 3, "Y"))
        t.rohr([(cx + s * (b / 2 + 0.2), 0.01, zs - 0.03), (cx + s * (b / 2 + 0.2), ys, zs - 0.012)], 0.007, "Messing", 8)
        seed = rng.random() * 30
        pts = []
        for j in range(46):
            v = j / 45
            raff = 1 - 0.42 * math.exp(-((v - 0.56) / 0.17) ** 2)   # zusammengerafft
            reihe = []
            for i in range(61):
                q = i / 60
                x = cx + s * (b / 2 + 0.27 - (0.40 * raff) * q)
                falte = math.sin(q * T2 * 6 + 0.8 * rausch((q * 3, v * 2, seed)) + s) * (0.026 + 0.012 * v) * (0.55 + 0.45 * raff)
                reihe.append((x, ys + falte + 0.012 * rausch((q * 5, v * 4, seed)), zs - 0.012 - v * (zs - u + 0.32) - 0.008 * math.sin(q * T2 * 6 + 1)))
            pts.append(reihe if s < 0 else reihe[::-1])
        t.gitter(pts, "Vorhang", farbe=ton(0.5))
        band = [(cx + s * (b / 2 + 0.29 - 0.29 * k / 10), ys - 0.036 * math.sin(math.pi * k / 10) - 0.012, zs - 0.012 - 0.56 * (zs - u + 0.32) + 0.03 * k / 10) for k in range(11)]
        t.rohr(band, 0.013, "Seil", 8)


def wand_lang():
    """Traufwand mit drei Fenstern, Fachwerk, Täfelung. Innenseite -Y, Wandebene y = 0 (steht bei y = LY)."""
    t = Teil()
    kanten = [-LX] + [c + s * FB / 2 for c in FENSTER for s in (-1, 1)] + [LX]
    for i in range(0, len(kanten), 2):
        putzfeld(t, kanten[i], kanten[i + 1], 0.9, TRAUFE)
    for c in FENSTER:
        putzfeld(t, c - FB / 2, c + FB / 2, 0.9, FU)
        putzfeld(t, c - FB / 2, c + FB / 2, FO, TRAUFE)
        fensterteil(t, c)
    vertaefelung(t, -LX, LX)
    for x in (-LX + 0.1, -2.0, 2.0, LX - 0.1):
        t.quader(x - 0.1, x + 0.1, -0.07, 0.1, 0, TRAUFE, "Balken", r=0.018, krumm=0.01)
    t.quader(-LX, LX, -0.11, 0.12, TRAUFE - 0.2, TRAUFE, "Balken", r=0.02, krumm=0.012)
    for x, s in ((-2.0, -1), (-2.0, 1), (2.0, -1), (2.0, 1)):   # Kopfbänder
        t.bohle((x + s * 0.08, -0.02, TRAUFE - 0.75), (x + s * 0.62, -0.02, TRAUFE - 0.18), 0.12, 0.09, "Balken", oben=Vector((0, 1, 0)), r=0.014)
    for x0, x1 in zip(kanten[::2], kanten[1::2]):   # dicht nach außen
        t.quader(x0, x1, 0.12, 0.42, -0.1, TRAUFE + 0.2, "Dunkel", r=0.002)
    for c in FENSTER:
        t.quader(c - FB / 2, c + FB / 2, 0.12, 0.42, -0.1, FU - 0.05, "Dunkel", r=0.002)
        t.quader(c - FB / 2, c + FB / 2, 0.12, 0.42, FO + 0.01, TRAUFE + 0.2, "Dunkel", r=0.002)
    # Bord mit Büchern und Haken zwischen den Fenstern
    for x in (-2.0, 2.0):
        t.quader(x - 0.62, x + 0.62, -0.26, -0.03, 1.52, 1.55, "Holz", r=0.006)
        for s in (-1, 1):
            t.bohle((x + s * 0.5, -0.04, 1.33), (x + s * 0.5, -0.21, 1.515), 0.035, 0.03, "Holz", r=0.006)
        regalreihe(t, x - 0.55, x + 0.15, -0.14, 1.55)
        t.dreh([(0, 1.55), (0.05, 1.55), (0.075, 1.6), (0.07, 1.66), (0.035, 1.7), (0.04, 1.73), (0.034, 1.73), (0.03, 1.7), (0, 1.6)], (x + 0.36, -0.14, 0), "Keramik", 24, eier=0.03)
    return t


def scheiben():
    """Fensterscheiben einer Wand: leuchten als Himmel, werfen keinen Schatten."""
    t = Teil()
    for c in FENSTER:
        x0, x1, y = c - FB / 2, c + FB / 2, 0.275
        t.netz([(x0, y, FU), (x1, y, FU), (x1, y, FO), (x0, y, FO)], [[0, 1, 2, 3]], [[(0, 0), (1, 0), (1, 1), (0, 1)]], "Fensterlicht", (0.5, 0, rng.random()))
    return t


def dachhoehe(y):
    return FIRST - (FIRST - TRAUFE) * abs(y) / LY


def giebel(tuer):
    """Stirnwand (Innenseite -Y, Breite 9 m), mit Tür oder mit Rundfenster."""
    t = Teil()
    tb, th = 1.15, 2.25
    if tuer:
        putzfeld(t, -LY, -tb / 2, 0.9, TRAUFE, oben=lambda x: dachhoehe(x))
        putzfeld(t, tb / 2, LY, 0.9, TRAUFE, oben=lambda x: dachhoehe(x))
        putzfeld(t, -tb / 2, tb / 2, th, FIRST, oben=lambda x: dachhoehe(x))
        vertaefelung(t, -LY, -tb / 2 - 0.12)
        vertaefelung(t, tb / 2 + 0.12, LY)
        x = -tb / 2
        for b in (0.2, 0.24, 0.21, 0.26, 0.24):
            t.quader(x + 0.002, x + b - 0.002, 0.03, 0.075, 0.015, th - 0.01, "Holz", r=0.008)
            x += b
        for z in (0.35, 1.12, 1.9):
            t.quader(-tb / 2 + 0.02, tb / 2 - 0.02, 0.005, 0.034, z - 0.07, z + 0.07, "Holz", r=0.008)
        for z in (0.35, 1.9):   # Langbänder mit gerollter Spitze
            t.quader(-tb / 2 - 0.02, tb / 2 - 0.35, -0.004, 0.006, z - 0.022, z + 0.022, "Eisen", r=0.003)
            t.rohr([(tb / 2 - 0.35 + 0.05 * math.sin(q) * (1 - q / 9), -0.001, z + 0.05 * (1 - math.cos(q)) * (1 - q / 9)) for q in np.linspace(0, 5.2, 22)], 0.008, "Eisen", 8, 0.004)
            for k in range(5):
                t.dreh([(0.012, 0), (0.009, 0.006), (0, 0.009)], (-tb / 2 + 0.05 + k * 0.15, -0.004, z), "Eisen", 10, Matrix.Rotation(math.pi / 2, 3, "X"))
        t.dreh([(0.03, 0), (0.03, 0.006), (0.012, 0.012), (0.012, 0.04), (0.032, 0.055), (0.03, 0.075), (0, 0.082)], (tb / 2 - 0.12, 0.005, 1.03), "Messing", 20, Matrix.Rotation(math.pi / 2, 3, "X"))
        for s in (-1, 1):
            t.quader(min(s * tb / 2, s * (tb / 2 + 0.14)), max(s * tb / 2, s * (tb / 2 + 0.14)), -0.07, 0.1, 0, th + 0.02, "Balken", r=0.016)
        t.quader(-tb / 2 - 0.2, tb / 2 + 0.2, -0.08, 0.1, th, th + 0.17, "Balken", r=0.018, krumm=0.01)
        t.quader(-tb / 2, tb / 2, -0.06, 0.12, -0.02, 0.022, "Holz", r=0.01)
    else:
        putzfeld(t, -LY, LY, 0.9, TRAUFE, oben=lambda x: dachhoehe(x))
        vertaefelung(t, -LY, LY)
        for i in range(24):   # Rahmen eines Rundfensters, blind, mit Sternsprossen
            a, b = T2 * i / 24, T2 * (i + 1) / 24
            t.bohle((0.52 * math.cos(a), -0.03, 3.9 + 0.52 * math.sin(a)), (0.52 * math.cos(b), -0.03, 3.9 + 0.52 * math.sin(b)), 0.09, 0.1, "Balken", oben=Vector((0, 1, 0)), r=0.01)
        for i in range(8):
            a = T2 * i / 8
            t.rohr([(0, -0.02, 3.9), (0.5 * math.cos(a), -0.02, 3.9 + 0.5 * math.sin(a))], 0.012, "Holz", 8)
        t.netz([(0, -0.012, 3.9)] + [(0.5 * math.cos(T2 * i / 32), -0.012, 3.9 + 0.5 * math.sin(T2 * i / 32)) for i in range(32)],
               [[0, (i + 1) % 32 + 1, i + 1][::-1] for i in range(32)], [[(0.5, 0.5)] * 3] * 32, "Fensterlicht", (0.5, 0, 0.3))
    for x in (-LY + 0.1, -2.4, 2.4, LY - 0.1):
        t.quader(x - 0.09, x + 0.09, -0.07, 0.1, 0, dachhoehe(x) - 0.05, "Balken", r=0.018, krumm=0.01)
    t.quader(-LY, LY, -0.09, 0.1, TRAUFE - 0.02, TRAUFE + 0.18, "Balken", r=0.02, krumm=0.012)
    for s in (-1, 1):
        t.bohle((s * 2.4, -0.02, 1.15), (s * 1.0, -0.02, TRAUFE), 0.13, 0.09, "Balken", oben=Vector((0, 1, 0)), r=0.014)
    t.quader(-LY - 0.3, LY + 0.3, 0.12, 0.42, -0.1, FIRST + 0.3, "Dunkel", r=0.002)
    return t


def dach():
    """Sparren, Schalung, Pfetten und drei Binder mit Hängesäule."""
    t = Teil()
    steil = Vector((0, LY, TRAUFE - FIRST)).normalized()
    for s in (-1, 1):
        aus = Vector((0, s * (FIRST - TRAUFE), LY)).normalized()
        q, lang = 0.0, math.hypot(LY, FIRST - TRAUFE) + 0.15
        while q < lang:   # Schalung quer
            b = rng.uniform(0.18, 0.26)
            m = Vector((0, 0, FIRST)) + Vector((0, s * steil.y, steil.z)) * (q + b / 2) + aus * 0.13
            x = -LX - 0.05 - rng.uniform(0, 2)
            while x < LX:
                l = rng.uniform(2.5, 4.5)
                t.bohle((max(x, -LX - 0.05), m.y, m.z), (min(x + l, LX + 0.05), m.y, m.z), b - 0.004, 0.025, "Dielen", oben=aus, r=0.004, krumm=0.004, hell=rng.gauss(0.36, 0.1))
                x += l
            q += b
        for i in range(14):   # Sparren
            x = -LX + 0.1 + i * (2 * LX - 0.2) / 13
            t.bohle((x, 0, FIRST + 0.03), (x, s * (LY + 0.05), TRAUFE), 0.1, 0.14, "Balken", oben=aus, r=0.014, krumm=0.015)
        t.quader(-LX, LX, s * 2.35 - 0.09, s * 2.35 + 0.09, dachhoehe(2.35) - 0.27, dachhoehe(2.35) - 0.07, "Balken", r=0.02, krumm=0.015)
        a = Vector((0, 0, FIRST)) + aus * 0.3
        b = Vector((0, s * (LY + 0.4), TRAUFE - 0.25)) + aus * 0.3
        t.bohle((-LX - 0.3, (a.y + b.y) / 2, (a.z + b.z) / 2), (LX + 0.3, (a.y + b.y) / 2, (a.z + b.z) / 2), (b - a).length + 0.5, 0.2, "Dunkel", oben=aus, r=0.002)
    t.quader(-LX, LX, -0.1, 0.1, FIRST - 0.26, FIRST - 0.02, "Balken", r=0.02, krumm=0.012)
    for x in (-3.6, 0.0, 3.6):
        z = TRAUFE + 0.2
        t.quader(x - 0.11, x + 0.11, -LY, LY, z - 0.13, z + 0.13, "Balken", r=0.022, krumm=0.02)
        t.quader(x - 0.09, x + 0.09, -0.1, 0.1, z + 0.1, FIRST - 0.2, "Balken", r=0.02)
        for s in (-1, 1):
            t.bohle((x, s * 0.1, z + 0.35), (x, s * 2.3, dachhoehe(2.3) - 0.2), 0.12, 0.14, "Balken", r=0.016, krumm=0.01)
            t.bohle((x, s * (LY - 0.06), TRAUFE - 0.72), (x, s * (LY - 0.78), z - 0.1), 0.12, 0.14, "Balken", r=0.016)
        for y in (-0.05, 0.05):
            for dz in (0.2, 0.3):
                t.dreh([(0.016, 0), (0.012, 0.01), (0, 0.014)], (x - 0.09, y, z + dz), "Eisen", 10, Matrix.Rotation(-math.pi / 2, 3, "Y"))
    return t


# ---------- Betten ----------

def stoffsim(breit, lang, hoch, koerper, bilder=70, fein=0.03, seed=0):
    """Lässt ein Tuch auf die Körper (Teil) fallen, gibt Gitterpunkte [j][i] zurück."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    k = koerper.objekt("_k")
    k.modifiers.clear()
    k.modifiers.new("c", "COLLISION")
    k.collision.thickness_outer = 0.008
    k.collision.cloth_friction = 25
    ni, nj = round(breit / fein) + 1, round(lang / fein) + 1
    vs = [(-breit / 2 + breit * i / (ni - 1), -lang / 2 + lang * j / (nj - 1), hoch + 0.02 * rausch((i * 0.12, j * 0.12, seed))) for j in range(nj) for i in range(ni)]
    me = bpy.data.meshes.new("_t")
    me.from_pydata(vs, [], [[j * ni + i, j * ni + i + 1, (j + 1) * ni + i + 1, (j + 1) * ni + i] for j in range(nj - 1) for i in range(ni - 1)])
    ob = bpy.data.objects.new("_t", me)
    bpy.context.scene.collection.objects.link(ob)
    c = ob.modifiers.new("cloth", "CLOTH")
    c.settings.quality = 8
    c.settings.mass = 0.35
    c.settings.bending_stiffness = 0.6
    c.settings.tension_stiffness = c.settings.compression_stiffness = 20
    c.collision_settings.distance_min = 0.008
    c.collision_settings.collision_quality = 4
    c.collision_settings.use_self_collision = True
    c.collision_settings.self_distance_min = 0.008
    c.point_cache.frame_end = bilder
    for f in range(1, bilder + 1):
        bpy.context.scene.frame_set(f)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    p = [tuple(v.co) for v in ev.vertices]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    return [p[j * ni:(j + 1) * ni] for j in range(nj)]


def verfeinert(pts, n=3, puff=None):
    """Gitter glätten (Catmull-Rom) und Steppkissen aufwölben. puff(u, v) in Metern."""
    a = np.array(pts)
    from numpy import linspace

    def spline(a, n):
        k = a.shape[0]
        x = linspace(0, k - 1, (k - 1) * n + 1)
        i = np.clip(np.floor(x).astype(int), 0, k - 2)
        f = (x - i)[:, None, None]
        p0, p1, p2, p3 = a[np.clip(i - 1, 0, k - 1)], a[i], a[i + 1], a[np.clip(i + 2, 0, k - 1)]
        return 0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)
    a = spline(a, n)
    a = spline(a.transpose(1, 0, 2), n).transpose(1, 0, 2)
    if puff:
        nrm = np.cross(np.gradient(a, axis=1), np.gradient(a, axis=0))
        nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-9)
        a = a + nrm * puff(*np.meshgrid(np.arange(a.shape[1]) * 0.03 / n, np.arange(a.shape[0]) * 0.03 / n))[..., None]
    return a


def kissen(t, x, y, z, b=0.62, l=0.42, h=0.17, dreh=0.0, kipp=0.0):
    """Federkissen: Zipfel, Delle, Falten zu den Ecken."""
    s0 = rng.random() * 40
    o = Teil()
    for seite in (1, -1):
        pts = []
        for j in range(41):
            reihe = []
            for i in range(57):
                u, v = i / 28 - 1, j / 20 - 1
                bauch = max(0, (1 - abs(u) ** 3.2) * (1 - abs(v) ** 3.2)) ** 0.62
                ein = 1 - 0.09 * (1 - abs(v) ** 2) * abs(u) ** 6
                ein2 = 1 - 0.13 * (1 - abs(u) ** 2) * abs(v) ** 6
                falte = 0.010 * math.sin(14 * math.atan2(v, u) + 3 * rausch((u, v, s0))) * (abs(u * v) ** 0.7) * bauch ** 0.4
                delle = 0.24 * math.exp(-((u - 0.1) ** 2 * 3 + v * v * 4)) if seite > 0 else 0
                zz = seite * h / 2 * bauch * (1 - delle) + falte + 0.012 * rausch((u * 2, v * 2, s0))
                reihe.append((u * b / 2 * ein, v * l / 2 * ein2, zz))
            pts.append(reihe if seite > 0 else reihe[::-1])
        o.gitter(pts, "Leinen", farbe=(0.62, 0, rng.random()))
    t.dazu(o, lage(x, y, z, dreh, 0, kipp))


FLICK = 0.17


def bett(art):
    """Gedrechseltes Holzbett 1,1 x 2,1 m, Kopf bei +Y. art 0/1: Flickendecke, 2: Wolldecke."""
    t = Teil()
    B, L = 1.06, 2.06
    for sx in (-1, 1):
        for sy, h in ((1, 1.12), (-1, 0.74)):
            x, y = sx * B / 2, sy * L / 2
            t.dreh([(0, 0), (0.024, 0), (0.034, 0.03), (0.026, 0.07), (0.04, 0.1), (0.042, 0.42), (0.03, 0.46), (0.042, 0.5), (0.032, 0.56), (0.036, h - 0.16), (0.028, h - 0.11), (0.044, h - 0.075), (0.046, h - 0.04), (0.026, h - 0.015), (0.03, h), (0.036, h + 0.03), (0.026, h + 0.06), (0, h + 0.068)], (x, y, 0), "Holz", 24)
        t.quader(sx * B / 2 - 0.017, sx * B / 2 + 0.017, -L / 2, L / 2, 0.22, 0.38, "Holz", r=0.01)
    for sy, z1 in ((1, 0.98), (-1, 0.62)):
        y = sy * L / 2
        t.quader(-B / 2, B / 2, y - 0.018, y + 0.018, 0.24, 0.38, "Holz", r=0.01)
        bogen = [(-B / 2 + B * i / 12, y, z1 + 0.09 * math.sin(math.pi * i / 12) ** 1.4 - 0.05) for i in range(13)]
        for a, b in zip(bogen, bogen[1:]):   # geschwungener Abschluss
            t.bohle(a, b, 0.036, 0.085, "Holz", r=0.012, wetter=0.3, hell=0.5)
        for i in range(1, 8):
            x = -B / 2 + B * i / 8
            t.dreh([(0.012, 0.37), (0.012, 0.42), (0.019, 0.5), (0.011, 0.56), (0.013, z1 - 0.12), (0.018, z1 - 0.07), (0.011, z1 + 0.06 * math.sin(math.pi * i / 8))], (x, y, 0), "Holz", 14)
    matratze = Teil()
    matratze.quader(-B / 2 + 0.035, B / 2 - 0.035, -L / 2 + 0.03, L / 2 - 0.03, 0.33, 0.54, "Leinen", r=0.06)
    koerper = Teil().dazu(matratze)
    for sx in (-1, 1):
        koerper.quader(sx * B / 2 - 0.02, sx * B / 2 + 0.02, -L / 2, L / 2, 0.2, 0.39, r=0.01)
    koerper.quader(-B / 2, B / 2, -L / 2 - 0.05, -L / 2 + 0.03, 0, 0.72)
    wulst = [(-0.3 + 0.1 * art, -0.55), (0.22, 0.05), (-0.12, 0.35)][art]
    koerper.dreh([(0.26, 0.5), (0.2, 0.55), (0.12, 0.58), (0.0, 0.595)], (*wulst, 0), eier=0.25)
    pts = stoffsim(1.62, 1.72, 0.78, Teil().dazu(koerper, lage(0, 0.34, 0)), seed=art * 7)
    pts = [[(x, y - 0.34, z) for x, y, z in r] for r in pts]
    st = "Flicken%s" % "AB"[art] if art < 2 else "Wolldecke"
    puff = (lambda u, v: 0.013 * (np.abs(np.sin(np.pi * u / FLICK) * np.sin(np.pi * v / FLICK))) ** 0.45) if art < 2 else None
    fein = verfeinert(pts, 3, puff)
    nj, ni = fein.shape[:2]
    t.gitter([[tuple(p) for p in r] for r in fein], st, uv=lambda i, j: (i * 0.01, j * 0.01), farbe=(0.5, 0, 0.1 + 0.3 * art))
    t.dazu(matratze)
    laken = [[(x, L / 2 - 0.62 + 0.09 * v + 0.012 * rausch((x * 6, v * 3, art)), 0.566 + 0.035 * math.sin(math.pi * min(v, 1)) + 0.006 * rausch((x * 9, v * 5, 1 + art))) for x in np.linspace(-B / 2 + 0.03, B / 2 - 0.03, 50)] for v in np.linspace(-1.2, 1, 14)]
    t.gitter(laken, "Leinen", farbe=(0.7, 0, 0.4))
    kissen(t, 0.02, L / 2 - 0.27, 0.635, dreh=rng.uniform(-0.12, 0.12), kipp=0.22)
    return t


# ---------- Möbel ----------

def nachttisch():
    t = Teil()
    for x in (-0.19, 0.19):
        for y in (-0.16, 0.16):
            t.dreh([(0, 0), (0.016, 0), (0.022, 0.05), (0.015, 0.12), (0.022, 0.3), (0.016, 0.36), (0.022, 0.42), (0.022, 0.56)], (x, y, 0), "Holz", 18)
    t.quader(-0.25, 0.25, -0.22, 0.0, 0.56, 0.585, "Holz", r=0.008)
    t.quader(-0.25, 0.25, 0.0, 0.22, 0.56, 0.585, "Holz", r=0.008)
    for y in (-0.165, 0.165):
        t.quader(-0.19, 0.19, y - 0.01, y + 0.01, 0.42, 0.56, "Holz", r=0.005)
    for x in (-0.195, 0.195):
        t.quader(x - 0.01, x + 0.01, -0.16, 0.16, 0.42, 0.56, "Holz", r=0.005)
    t.quader(-0.155, 0.155, -0.186, -0.17, 0.435, 0.545, "Holz", r=0.007)
    t.dreh([(0.008, 0), (0.008, 0.012), (0.016, 0.02), (0.013, 0.03), (0, 0.034)], (0, -0.186, 0.49), "Messing", 16, Matrix.Rotation(math.pi / 2, 3, "X"))
    t.quader(-0.17, 0.17, -0.15, 0.15, 0.14, 0.158, "Holz", r=0.005)
    buch(t, -0.03, 0.0, 0.158, 0.16, 0.22, 0.035, "LederBraun", dreh=0.3)
    buch(t, -0.08, 0.03, 0.585, 0.15, 0.21, 0.032, "LederRot", dreh=-0.35)
    buch(t, -0.075, 0.02, 0.617, 0.13, 0.19, 0.024, "LederBlau", dreh=0.15)
    t.dreh([(0, 0.585), (0.062, 0.585), (0.07, 0.592), (0.066, 0.6), (0.02, 0.598), (0.018, 0.625), (0.03, 0.632), (0.03, 0.645), (0, 0.646)], (0.13, -0.04, 0), "Messing", 24)
    t.rohr([(0.19, -0.04, 0.592), (0.215, -0.04, 0.6), (0.222, -0.04, 0.62), (0.205, -0.04, 0.632), (0.19, -0.04, 0.615)], 0.004, "Messing", 8)
    kerze(t, 0.13, -0.04, 0.64, 0.13)
    return t


def truhe():
    """Reisetruhe mit gewölbtem Deckel, Eisenbändern und Schloss."""
    t = Teil()
    B, T, H = 0.86, 0.46, 0.34
    for k in range(3):
        z = 0.03 + H / 3 * k
        for y in (-T / 2, T / 2):
            t.quader(-B / 2, B / 2, y - 0.012, y + 0.012, z + 0.001, z + H / 3 - 0.001, "Holz", r=0.006)
        for x in (-B / 2 + 0.012, B / 2 - 0.012):
            t.quader(x - 0.012, x + 0.012, -T / 2, T / 2, z + 0.001, z + H / 3 - 0.001, "Holz", r=0.006)
    n = 8
    for k in range(n):   # Deckeldauben
        a, b = math.pi * k / n, math.pi * (k + 1) / n
        p = lambda q, r: Vector((0, -math.cos(q) * r * T / 2, 0.375 + math.sin(q) * r * 0.17))
        m, l = (p(a, 1) + p(b, 1)) / 2, (p(b, 1) - p(a, 1)).length
        n_ = Vector((0, m.y, (m.z - 0.375) * 2)).normalized()
        t.bohle((-B / 2 - 0.008, m.y, m.z), (B / 2 + 0.008, m.y, m.z), l + 0.004, 0.02, "Holz", oben=n_, r=0.005)
    for x in (-B / 2 + 0.012, B / 2 - 0.012):
        rand = [(x, -math.cos(math.pi * i / 16) * T / 2, 0.375 + math.sin(math.pi * i / 16) * 0.165) for i in range(17)]
        t.netz(rand, [list(range(17)) if x > 0 else list(range(17))[::-1]], [[(p[1], p[2]) for p in (rand if x > 0 else rand[::-1])]], "Holz")
    for x in (-0.3, 0.3):   # Bänder
        band = [(-T / 2 - 0.015, 0.03), (-T / 2 - 0.015, 0.36)] + [(-math.cos(math.pi * i / 14) * (T / 2 + 0.014), 0.378 + math.sin(math.pi * i / 14) * 0.184) for i in range(15)] + [(T / 2 + 0.015, 0.36), (T / 2 + 0.015, 0.03)]
        t.gitter([[(x + s, y, z) for s in (0.022, 0.008, -0.008, -0.022)] for y, z in band], "Eisen")
        for y, z in band[3:-3:3]:
            nn = Vector((0, y, z - 0.37)).normalized()
            t.dreh([(0.01, 0), (0.007, 0.005), (0, 0.007)], (x, y, z), "Messing", 10, OBEN.rotation_difference(nn).to_matrix())
    t.quader(-0.05, 0.05, -T / 2 - 0.03, -T / 2 - 0.01, 0.28, 0.4, "Messing", r=0.008)
    t.dreh([(0.013, 0), (0.013, 0.004), (0.006, 0.005), (0.004, -0.004)], (0, -T / 2 - 0.03, 0.33), "Eisen", 14, Matrix.Rotation(math.pi / 2, 3, "X"))
    for s in (-1, 1):
        t.rohr([(s * (B / 2 + 0.004), 0.08 * math.cos(q), 0.24 - 0.06 * math.sin(q)) if 0 < q < math.pi else (s * (B / 2 - 0.004), 0.08 * math.cos(q), 0.24) for q in np.linspace(0, math.pi, 12)], 0.007, "Eisen", 8)
    return t


def kommode():
    """Breite Kommode mit Waschschüssel, Krug, Spiegel. Rücken bei +Y."""
    t = Teil()
    B, T, H = 1.45, 0.5, 0.92
    for x in (-B / 2 + 0.03, B / 2 - 0.03):
        for y in (-T / 2 + 0.03, T / 2 - 0.03):
            t.quader(x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0.06, H - 0.03, "Holz", r=0.01)
            t.dreh([(0, 0), (0.025, 0), (0.038, 0.02), (0.036, 0.045), (0.022, 0.062)], (x, y, 0), "Holz", 18)
        for k in range(3):
            t.quader(x - 0.012, x + 0.012, -T / 2 + 0.05, T / 2 - 0.05, 0.08 + 0.27 * k, 0.345 + 0.27 * k, "Holz", r=0.004)
    for k in range(4):
        t.quader(-B / 2 + 0.05, B / 2 - 0.05, -T / 2 + 0.005, -T / 2 + 0.035, 0.07 + 0.262 * k, 0.1 + 0.262 * k, "Holz", r=0.005)
    t.quader(-B / 2 + 0.03, B / 2 - 0.03, T / 2 - 0.03, T / 2 - 0.01, 0.07, H - 0.03, "Holz", r=0.004)
    for k in range(3):
        for a, b in ((-B / 2 + 0.065, -0.008), (0.008, B / 2 - 0.065)):
            z0, z1 = 0.105 + 0.262 * k, 0.328 + 0.262 * k
            t.quader(a, b, -T / 2 - 0.004, -T / 2 + 0.02, z0, z1, "Holz", r=0.01)
            t.quader(a + 0.05, b - 0.05, -T / 2 - 0.012, -T / 2, z0 + 0.045, z1 - 0.045, "Holz", r=0.007)
            for x in (a + 0.18, b - 0.18):
                t.dreh([(0.018, 0), (0.016, 0.004), (0.007, 0.008), (0.007, 0.02), (0.016, 0.03), (0.013, 0.04), (0, 0.044)], (x, -T / 2 - 0.012, (z0 + z1) / 2), "Messing", 18, Matrix.Rotation(math.pi / 2, 3, "X"))
    for y0, y1 in ((-T / 2 - 0.03, -0.09), (-0.09, 0.09), (0.09, T / 2 + 0.01)):
        t.quader(-B / 2 - 0.03, B / 2 + 0.03, y0 + 0.0008, y1 - 0.0008, H - 0.03, H, "Holz", r=0.009)
    # Schüssel, Krug, Handtuch, Kerze, Bücher
    t.dreh([(0, H), (0.075, H), (0.08, H + 0.012), (0.13, H + 0.05), (0.19, H + 0.11), (0.205, H + 0.118), (0.2, H + 0.126), (0.18, H + 0.112), (0.12, H + 0.055), (0.07, H + 0.022), (0, H + 0.02)], (-0.32, -0.02, 0), "Keramik", 40)
    t.dreh([(0, H), (0.055, H), (0.06, H + 0.01), (0.092, H + 0.07), (0.095, H + 0.12), (0.06, H + 0.2), (0.05, H + 0.24), (0.064, H + 0.285), (0.06, H + 0.287), (0.045, H + 0.24), (0.05, H + 0.2), (0, H + 0.19)], (0.02, 0.05, 0), "Keramik", 36)
    t.rohr([(0.02 + dx, 0.05, H + dz) for dx, dz in ((0.055, 0.265), (0.1, 0.275), (0.135, 0.24), (0.135, 0.19), (0.11, 0.14), (0.09, 0.115))], 0.009, "Keramik", 10)
    for k in range(4):
        buch(t, 0.45 + rng.uniform(-0.015, 0.015), 0.05, H + 0.032 * k, 0.17, 0.24, 0.031, BUCH[k], dreh=rng.uniform(-0.3, 0.3))
    t.dreh([(0, H), (0.055, H), (0.06, H + 0.008), (0.018, H + 0.02), (0.014, H + 0.1), (0.022, H + 0.11), (0.014, H + 0.12), (0.032, H + 0.14), (0.032, H + 0.155), (0, H + 0.155)], (0.27, -0.1, 0), "Messing", 24)
    kerze(t, 0.27, -0.1, H + 0.15, 0.17)
    tuch = [[(-0.62 + 0.24 * u + 0.004 * rausch((u * 6, v * 6, 2)), -T / 2 - 0.034 - 0.006 * math.sin(u * 13) * v if v > 0.18 else -T / 2 - 0.036 + 0.26 * (0.18 - v) / 0.18, H + 0.006 - max(0, v - 0.18) * 0.42 + 0.004 * rausch((u * 8, v * 8, 1))) for u in np.linspace(0, 1, 24)] for v in np.linspace(1, 0, 30)]
    t.gitter(tuch, "Leinen", farbe=(0.75, 0, 0.7))
    # ovaler Spiegel an der Wand
    for i in range(40):
        a, b = T2 * i / 40, T2 * (i + 1) / 40
        t.bohle((0.31 * math.cos(a), T / 2 + 0.02, 1.62 + 0.42 * math.sin(a)), (0.31 * math.cos(b), T / 2 + 0.02, 1.62 + 0.42 * math.sin(b)), 0.055, 0.04, "Messing", oben=Vector((0, 1, 0)), r=0.012, wetter=0.2, hell=0.5)
    t.netz([(0, T / 2 + 0.012, 1.62)] + [(0.3 * math.cos(T2 * i / 40), T / 2 + 0.012, 1.62 + 0.41 * math.sin(T2 * i / 40)) for i in range(40)], [[0, i + 1, (i + 1) % 40 + 1] for i in range(40)], [[(0, 0)] * 3] * 40, "Spiegel", (0.5, 0, 0.5))
    return t


def ofen():
    """Gusseiserner Kanonenofen mit glühender Tür, Rohr bis 3,4 m, Holzkorb."""
    t = Teil()
    t.quader(-0.5, 0.5, -0.5, 0.45, 0, 0.035, "Schiefer", r=0.012)
    t.dreh([(0.17, 0.16), (0.24, 0.17), (0.25, 0.2), (0.225, 0.22), (0.23, 0.3), (0.255, 0.45), (0.25, 0.62), (0.225, 0.72), (0.235, 0.735), (0.27, 0.745), (0.275, 0.765), (0.26, 0.78), (0.12, 0.79), (0, 0.79)], mat="Eisen", segs=40)
    for q in (0.6, 2.54, 4.71):
        t.rohr([(0.2 * math.cos(q), 0.2 * math.sin(q), 0.2), (0.27 * math.cos(q), 0.27 * math.sin(q), 0.13), (0.25 * math.cos(q), 0.25 * math.sin(q), 0.07), (0.3 * math.cos(q), 0.3 * math.sin(q), 0.037)], 0.022, "Eisen", 10, 0.016)
    for z in (0.31, 0.6):
        t.dreh([(0.232 + 0.0 * z, z - 0.012), (0.268, z), (0.232, z + 0.012)], mat="Eisen", segs=40)
    t.quader(-0.115, 0.115, -0.285, -0.225, 0.34, 0.56, "Eisen", r=0.02)
    for i in range(5):
        x = -0.07 + 0.035 * i
        t.quader(x - 0.009, x + 0.009, -0.29, -0.283, 0.385, 0.515, "Glut", r=0.004)
    t.rohr([(0.09, -0.285, 0.45), (0.09, -0.32, 0.45), (0.09, -0.325, 0.41)], 0.007, "Messing", 8)
    t.dreh([(0.075, 0.78), (0.075, 1.4), (0.085, 1.405), (0.085, 1.43), (0.075, 1.435), (0.075, 2.3), (0.085, 2.305), (0.085, 2.33), (0.075, 2.335), (0.075, 3.9)], (0, 0.06, 0), "Eisen", 28)
    t.dreh([(0, 0.79), (0.07, 0.79), (0.098, 0.82), (0.095, 0.88), (0.05, 0.915), (0.012, 0.92), (0.014, 0.94), (0, 0.948)], (0.05, -0.1, 0), "Messing", 30)
    t.rohr([(0.14, -0.13, 0.84), (0.175, -0.145, 0.87), (0.19, -0.15, 0.9)], 0.014, "Messing", 10, 0.009)
    t.rohr([(0.05 + 0.09 * math.cos(q), -0.1, 0.89 + 0.1 * math.sin(q)) for q in np.linspace(0.1, math.pi - 0.1, 14)], 0.005, "Eisen", 8)
    for i in range(13):   # Weidenkorb
        t.rohr([(0.72 + (0.17 + 0.0035 * i + 0.006 * (k % 2)) * math.cos(T2 * k / 36), -0.02 + (0.17 + 0.0035 * i + 0.006 * (k % 2)) * math.sin(T2 * k / 36), 0.02 + 0.02 * i) for k in range(37)], 0.009, "Seil", 6)
    for i in range(6):
        a, b = rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08)
        d = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 1)).normalized()
        t.dreh([(0, 0), (0.035, 0.003), (0.037, 0.2), (0.036, 0.42), (0, 0.423)], (0.72 + a, -0.02 + b, 0.03), "Rinde", 14, OBEN.rotation_difference(d).to_matrix(), eier=0.2)
    return t


def lampe():
    """Hängelaterne an einer Kette, Aufhängung z = 0, Laterne bis -0,8 m."""
    t = Teil()
    laterne_kopf(t, -0.8)
    z = -0.33
    k = 0
    while z < 0:
        q = math.pi / 2 * (k % 2)
        t.rohr([(0.011 * math.cos(a) * math.cos(q), 0.011 * math.cos(a) * math.sin(q), z + 0.021 * math.sin(a)) for a in np.linspace(0, T2, 11)], 0.0035, "Eisen", 6)
        z += 0.033
        k += 1
    return t


def teppich():
    """Läufer 2,4 x 6,4 m mit Fransen, Länge in Y; UV 0..1 über die ganze Fläche."""
    t = Teil()
    ni, nj = 80, 210
    h = lambda x, y: 0.009 + 0.006 * max(0, rausch((x, y, 3), 1.3)) + 0.012 * max(0, rausch((x * 0.6, y * 2.2, 8), 1)) ** 2
    pts = [[(x + 0.012 * rausch((y, 0, 1), 0.8), y, h(x, y)) for x in np.linspace(-1.2, 1.2, ni + 1)] for y in np.linspace(-3.2, 3.2, nj + 1)]
    t.gitter(pts, "Teppich", uv=lambda i, j: (i / ni, j / nj), farbe=(0.5, 0, 0.5))
    for s in (-1, 1):
        t.gitter([[(s * (1.2 + 0.004 * k), p[0 if s < 0 else -1][1], p[0 if s < 0 else -1][2] * (1 - k)) for k in ((1, 0) if s < 0 else (0, 1))] for p in pts], "Seil")
        for i in range(150):
            x = -1.195 + 2.39 * i / 149
            q = rng.gauss(0, 0.25)
            t.rohr([(x, s * 3.195, 0.008), (x + 0.03 * math.sin(q), s * 3.23, 0.007), (x + 0.075 * math.sin(q), s * (3.2 + 0.07 * math.cos(q)), 0.004)], 0.0032, "Leinen", 5, 0.0045)
    return t


def kram():
    """Stiefel, Bücherstapel, Papierfalter an der Schnur, Spielzeugboot, Hocker."""
    t = Teil()
    for x0, y0, dr in ((-3.3, -2.25, 0.3), (0.75, 2.2, 2.9), (4.75, -2.2, 0.1)):   # Stiefelpaare
        for s in (0, 1):
            o = Teil()
            schaft = [[(0.045 * math.cos(q) * (1 + 0.1 * z), 0.055 * math.sin(q) * (1 + 0.1 * z) - 0.03 + 0.012 * math.sin(z * 9), 0.07 + 0.24 * z + 0.008 * math.sin(q * 2 + 1)) for q in np.linspace(0, T2, 25)[:-1]] for z in np.linspace(0, 1, 12)]
            o.gitter(schaft, "LederBraun", zu=True, farbe=ton(0.4))
            fuss = [[(0.043 * math.sin(math.pi * v) ** 0.45 * math.cos(q), -0.085 + 0.27 * v, 0.018 + (0.05 + 0.045 * (1 - v)) * max(0, math.sin(math.pi * v)) ** 0.45 * max(-0.12, math.sin(q))) for q in np.linspace(0, T2, 25)[:-1]] for v in np.linspace(0.0, 1, 20)]
            o.gitter(fuss, "LederBraun", zu=True, farbe=ton(0.4))
            t.dazu(o, lage(x0, y0, 0, dr) @ lage(0.13 * s, 0.05 * s, 0, 0.25 * s - 0.1))
    for x0, y0, n in ((1.05, 2.15, 5), (-4.95, 2.6, 4)):
        for k in range(n):
            buch(t, x0 + rng.uniform(-.02, .02), y0 + rng.uniform(-.02, .02), 0.036 * k + 0.002, 0.18, 0.25, 0.035, rng.choice(BUCH), dreh=rng.uniform(-0.5, 0.5))
    # Girlande: gefaltete Papierfalter zwischen den Bindern
    for y0, y1 in ((-2.6, -1.9), (2.1, 2.7)):
        a, b = Vector((-3.55, y0, 2.78)), Vector((0, y1, 2.78))
        p = lambda q: a.lerp(b, q) - OBEN * 0.32 * math.sin(math.pi * q)
        t.rohr([p(k / 40) for k in range(41)], 0.003, "Seil", 6)
        for k in range(1, 12):
            o = Teil()
            auf = rng.uniform(0.35, 0.9)
            for s in (-1, 1):
                for umriss in ([(0, 0.01), (0.03, 0.055), (0.085, 0.075), (0.1, 0.045), (0.075, 0.005), (0, -0.005)], [(0, 0), (0.06, -0.01), (0.07, -0.045), (0.035, -0.065), (0, -0.03)]):
                    pts = [(s * x * math.cos(auf), 0.9 * x * math.sin(auf) + 0.004, z) for x, z in umriss]
                    o.netz(pts, [list(range(len(pts)))], [[(x, z) for x, z in umriss]], "Papier", (rng.uniform(0.55, 0.8), 0, rng.random()))
            m = p(k / 12)
            t.dazu(o, lage(m.x, m.y, m.z - 0.07, rng.uniform(-0.5, 0.5) + math.pi / 2, rng.uniform(-0.2, 0.2)))
            t.rohr([m, m - OBEN * 0.065], 0.0015, "Seil", 5)
    return t


# ---------- Steg, Boot, Ufer ----------

def steg(seed):
    """5 m Steg (Länge in Y), 3 m breit: graue Bohlen, Längsbalken, Pfähle mit Seil. Lauffläche z = 0."""
    rng.seed(seed)
    t = Teil()
    y = 0.0
    while y < 4.96:
        b = min(rng.uniform(0.15, 0.23), 5.0 - y)
        u = 0.12 if rng.random() < 0.25 else 0.04
        a = Vector((-1.5 + rng.uniform(-u, u), y + b / 2, -0.03 + rng.uniform(-0.006, 0.004)))
        e = Vector((1.5 + rng.uniform(-u, u), y + b / 2 + rng.uniform(-0.012, 0.012), -0.03 + rng.uniform(-0.006, 0.004)))
        t.bohle(a, e, b - rng.uniform(0.008, 0.02), 0.055, "HolzGrau", r=0.011, krumm=0.014, wetter=2.2)
        for x in (-1.05, 1.05):
            for q in (0.28, 0.72):
                t.dreh([(0.009, 0), (0.007, 0.003), (0, 0.004)], (x + rng.uniform(-.02, .02), y + b * q, -0.001), "Eisen", 8)
        y += b
    for x in (-1.05, 0.0, 1.05):
        t.quader(x - 0.09, x + 0.09, -0.02, 5.02, -0.27, -0.06, "HolzNass", r=0.02, krumm=0.02, wetter=2)
    for y in (0.6, 3.1):
        t.quader(-1.7, 1.7, y - 0.08, y + 0.08, -0.45, -0.27, "HolzNass", r=0.02, krumm=0.02, wetter=2)
        for s in (-1, 1):
            x, h = s * 1.62, rng.uniform(0.78, 0.98)
            schief = Matrix.Rotation(rng.uniform(-0.035, 0.035), 3, "X") @ Matrix.Rotation(rng.uniform(-0.035, 0.035), 3, "Y")
            t.dreh([(0.115, -2.2), (0.12, -0.5), (0.112, 0.2), (0.108, h - 0.03), (0.095, h), (0.05, h + 0.012), (0, h + 0.014)], (x, y, 0), "HolzNass", 26, schief, eier=0.14)
            for k in range(5):   # Wicklung
                t.rohr([(x + 0.122 * math.cos(q), y + 0.122 * math.sin(q), 0.42 + 0.027 * k + 0.027 * q / T2) for q in np.linspace(0, T2, 21)], 0.0145, "Seil", 7)
    for s in (-1, 1):   # durchhängendes Seil zum nächsten Pfahl
        for y0, y1 in ((0.6, 3.1), (3.1, 5.6)):
            t.rohr([(s * 1.62 + 0.012 * math.sin(k), y0 + (y1 - y0) * k / 24, 0.52 - 0.2 * math.sin(math.pi * k / 24) ** 0.9) for k in range(25)], 0.017, "Seil", 8)
    return t


def stegkopf():
    """Laternenpfahl am Steg: Pfahl mit geschwungenem Eisenarm, Laterne hängt bei (0,45, 0, 1,75)."""
    t = Teil()
    t.dreh([(0.1, -2.2), (0.1, 0.0), (0.085, 1.0), (0.075, 2.35), (0.1, 2.37), (0.1, 2.42), (0.05, 2.47), (0, 2.5)], mat="HolzNass", segs=24, eier=0.12)
    rund = lambda p: [q[0] for q in verfeinert([[a, a] for a in p], 7).tolist()]
    t.rohr(rund([(0.06, 0, 2.02), (0.2, 0, 2.2), (0.36, 0, 2.27), (0.45, 0, 2.24), (0.48, 0, 2.19), (0.45, 0, 2.165)]), 0.013, "Eisen", 12, 0.009)
    t.rohr(rund([(0.06, 0, 1.75), (0.2, 0, 1.86), (0.27, 0, 2.02), (0.21, 0, 2.13), (0.13, 0, 2.09), (0.13, 0, 2.02), (0.18, 0, 2.01)]), 0.009, "Eisen", 10, 0.005)
    for z in (1.74, 2.02):
        t.dreh([(0.084, z - 0.02), (0.09, z - 0.018), (0.09, z + 0.018), (0.084, z + 0.02)], mat="Eisen", segs=24)
    o = Teil()
    laterne_kopf(o, 0)
    return t.dazu(o, lage(0.45, 0, 1.69, 0.3))


def boot():
    """Klinkerboot 7,4 x 2,7 m, Bug bei +Y; Bodenbretter z = 0, Wasser etwa bei z = -0,3."""
    t = Teil()
    n, L = 9, 3.7

    def spant(q, s):
        """q -1 (Heck) .. 1 (Bug), s 0 (Kiel) .. 1 (Dollbord): halbe Breite und Höhe."""
        voll = (1 - max(0, q) ** 2.6) * (1 - 0.42 * max(0, -q) ** 2.4)
        z0 = -0.5 + 0.5 * max(0, q) ** 4 + 0.12 * max(0, -q) ** 3
        z1 = 0.62 + 0.42 * max(0, q) ** 2.5 - 0.28 * max(0, -q) ** 7   # Heck niedrig: man steigt vom Steg ein
        w = 1.34 * voll * math.sin(math.pi / 2 * min(1, s * 1.08 + 0.02)) ** (0.62 + 0.5 * abs(q) ** 3)
        return w, z0 + (z1 - z0) * (0.16 * s + 0.84 * s ** 1.9)
    ny = 70
    for seite in (-1, 1):
        for g in range(n):   # Gänge, jeder überlappt den unteren
            hell = rng.gauss(0.5, 0.12)
            quer = []
            for s, d in ((g / n, 0.0), ((g + 0.35) / n, 0.005), ((g + 0.7) / n, 0.004), ((g + 1.16) / n, 0.0), ((g + 1.16) / n, -0.022), ((g + 0.6) / n, -0.02), (g / n, -0.022)):
                quer.append((min(s, 1.0), d + 0.013 * (1 - 1.7 * (s * n - g))))
            pts, far = [], []
            for j in range(ny + 1):
                q = -1 + 2 * j / ny
                reihe = []
                for s, d in quer:
                    w, z = spant(q, s)
                    reihe.append((seite * (w + d + 0.012), q * L, z + 0.002 * rausch((q * 9, s * 9, g))))
                    far.append((min(max(hell, 0.05), 0.95), 0.6 if s * n - g > 1 or s * n - g < 0.05 else 0.05, g / n))
                pts.append(reihe if seite > 0 else reihe)
            o = Teil()
            o.gitter(pts, "Bootsholz", uv=lambda i, j, g=g: (g * 0.31 + i * 0.05, j * 2 * L / ny), farbe=far, zu=True)
            if seite < 0:
                o.f, o.uv, o.c = [f[::-1] for f in o.f], [f[::-1] for f in o.uv], [f[::-1] for f in o.c]
            t.dazu(o)
            for j in range(4, ny - 2, 5):   # Niete
                w, z = spant(-1 + 2 * j / ny, (g + 1.05) / n)
                t.dreh([(0.009, 0), (0.006, 0.004), (0, 0.006)], (seite * (w + 0.02), (-1 + 2 * j / ny) * L, z), "Eisen", 7, Matrix.Rotation(seite * math.pi / 2, 3, "Y"))
        rand = [Vector((seite * (spant(q, 1)[0] + 0.005), q * L, spant(q, 1)[1] + 0.02)) for q in np.linspace(-1, 0.985, 60)]
        t.gitter([[p + Vector((seite * dx, 0, dz)) for dx, dz in ((0.05, -0.03), (0.055, 0.0), (0.04, 0.025), (0, 0.032), (-0.045, 0.025), (-0.055, 0), (-0.05, -0.03))][::seite] for p in rand], "Holz", zu=True, farbe=ton(0.45))
    for q in np.linspace(-0.86, 0.8, 11):   # Spanten
        for seite in (-1, 1):
            linie = [Vector((seite * max(spant(q, s)[0] - 0.045, 0), q * L, spant(q, s)[1] + 0.01)) for s in np.linspace(0.02, 0.98, 18)]
            t.rohr(linie, 0.034, "Holz", 8, 0.026)
    hw, hz = spant(-1, 1)   # Heckspiegel
    heck = [(spant(-1, s)[0], -L - 0.0, spant(-1, s)[1]) for s in np.linspace(0, 1, 14)]
    um = heck + [(-x, y, z) for x, y, z in heck[::-1]]
    t.netz(um + [(x, y - 0.04, z) for x, y, z in um], [list(range(len(um))), [len(um) + i for i in range(len(um))][::-1]] + [[i, len(um) + i, len(um) + (i + 1) % len(um), (i + 1) % len(um)] for i in range(len(um))],
           [[(p[2], p[0]) for p in um], [(p[2], p[0]) for p in um[::-1]]] + [[(0, 0), (0.04, 0), (0.04, 0.1), (0, 0.1)]] * len(um), "Bootsholz")
    t.quader(-hw - 0.04, hw + 0.04, -L - 0.07, -L + 0.03, hz - 0.02, hz + 0.045, "Holz", r=0.018)
    steven = [(0, 2.2, -0.52), (0, 3.0, -0.46), (0, 3.5, -0.2), (0, 3.74, 0.3), (0, 3.86, 0.85), (0, 3.96, 1.3), (0, 4.0, 1.62)]
    spir = [(0, 4.0 - 0.17 + 0.17 * math.cos(q) * (1 - q / 9), 1.62 + 0.17 * math.sin(q) * (1 - q / 9)) for q in np.linspace(0, 6.6, 34)]
    t.rohr(steven + spir[1:], 0.062, "Holz", 14, 0.03)   # Vorsteven läuft in eine Schnecke aus
    t.quader(-0.05, 0.05, -L, 2.3, -0.58, -0.46, "HolzNass", r=0.02)
    x = -1.12   # Bodenbretter
    while x < 1.1:
        b = rng.uniform(0.14, 0.2)
        ende = 2.9 - 1.5 * abs(x) ** 2.2
        t.bohle((x + b / 2, -3.3 + 0.35 * abs(x) ** 3, -0.02), (x + b / 2, ende, -0.02), b - 0.008, 0.035, "Bootsholz", r=0.008, krumm=0.005)
        x += b
    for y, z in ((-3.4, 0.24), (2.98, 0.5)):   # Bänke
        w = spant(y / L, 0.72)[0]
        for k in (-1, 0, 1):
            t.quader(-w, w, y + k * 0.125 - 0.06, y + k * 0.125 + 0.06, z - 0.02, z + 0.02, "Holz", r=0.009, krumm=0.005)
    for s in (-1, 1):   # Ruder liegen innen an der Bordwand, Dollen
        o = Teil()
        o.rohr([(0, y, 0) for y in np.linspace(-1.7, 1.2, 20)], 0.024, "Holz", 12, 0.028)
        blatt = [[(math.copysign(0.012, c) if abs(c) < 0.9 else 0, 1.15 + 0.75 * v, (0.03 + 0.06 * min(1, v * 2.2)) * math.sin(a)) for a, c in [(T2 * k / 16, math.cos(T2 * k / 16)) for k in range(16)]] for v in np.linspace(0, 1, 9)]
        o.gitter(blatt + [[(0, 1.9, 0)] * 16], "Holz", zu=True)
        t.dazu(o, lage(s * 1.09, -0.3, 0.33, 0, 0, 0.02))
        for a in (-1, 1):
            t.rohr([(s * 1.33, 0.25 + a * 0.045, 0.62), (s * 1.33, 0.25 + a * 0.05, 0.76), (s * 1.33, 0.25 + a * 0.03, 0.79)], 0.011, "Eisen", 8)
    seilrolle(t, 0.45, -3.35, 0.262, 0.16, 3)
    t.rohr([(0, 2.6, 0.0), (0, 2.6, 1.18)], 0.028, "Holz", 14, 0.022)   # Laternenmast vor dem Mittelgang
    t.dreh([(0.075, 0), (0.08, 0.02), (0.05, 0.06), (0.03, 0.07)], (0, 2.6, 0), "Eisen", 20)
    t.dreh([(0.024, 1.16), (0.055, 1.17), (0.12, 1.2), (0.13, 1.225), (0.118, 1.232), (0.05, 1.2), (0, 1.2)], (0, 2.6, 0), "Eisen", 24)
    return t


def uferhoehe(x, y):
    rand = 2.2 * rausch((x, 0, 4), 0.07) + 0.9 * rausch((x, 0, 9), 0.25) + 0.012 * x * x * 0.1
    d = -(y + rand)   # Abstand landeinwärts
    z = -0.75 + 0.17 * d if d < 0 else -0.75 + 0.95 * (1 - math.exp(-d / 3.2)) + 0.012 * d ** 1.6
    frei = math.exp(-(x / 3.2) ** 4)
    z += (0.42 * rausch((x, y, 0), 0.16) + 0.13 * rausch((x, y, 3), 0.6) + 0.035 * rausch((x, y, 6), 2.3)) * (1 - 0.75 * frei)
    if y < 0.5:
        z = z * (1 - frei) + min(z, -0.09) * frei
    # Damm am Steg: der Weg läuft bündig unter die ersten Bohlen und fällt erst dahinter ins Wasser
    damm = math.exp(-(x / 2.3) ** 6) * min(1, max(0, (y + 7) / 3)) * min(1, max(0, (2.4 - y) / 2.0)) ** 0.7
    return z * (1 - damm) + max(z, -0.045 + 0.012 * rausch((x, y, 11), 1.4)) * damm


def ufer():
    """Uferstreifen 60 x 26 m, fällt nach +Y ins Wasser; Stegebene z = 0, Wasser z = -1,2."""
    t = Teil()
    ni, nj = 240, 120
    t.gitter([[(x, y, uferhoehe(x, y)) for x in np.linspace(-30, 30, ni + 1)] for y in np.linspace(-20, 6, nj + 1)], "Ufererde", farbe=(0.5, 0, 0.5))
    for _ in range(150):   # Steine
        x = rng.gauss(0, 13)
        y = rng.uniform(-7, 3.5) if rng.random() < 0.8 else rng.uniform(-18, 0)
        if abs(x) < 2.4 or abs(x) > 29:
            continue
        r = min(0.12 + rng.expovariate(3.2), 1.9)
        s0, fl = rng.random() * 99, rng.uniform(0.5, 0.85)
        pts = []
        nr = 34 if r > 0.5 else 18
        for j in range(nr + 1):
            a = math.pi * j / nr
            reihe = []
            for i in range(nr * 2):
                b = T2 * i / (nr * 2)
                d = Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)))
                k = 1 + 0.42 * rausch(d, 1.1, s0) + 0.16 * rausch(d, 2.7, s0) + 0.05 * rausch(d, 7, s0) - 0.13 * abs(rausch(d, 2.0, s0 + 9))
                reihe.append((x + d.x * k * r, y + d.y * k * r * 0.85, uferhoehe(x, y) + r * 0.12 + d.z * k * r * fl))
            pts.append(reihe[::-1])
        t.gitter(pts, "Uferfels", zu=True)
    # Schwelle: flache Trittplatten vor der ersten Bohle, Randsteine am Damm (eigener Zufall, damit die Steine oben gleich bleiben)
    zr = random.Random(7)
    for x, y, rx, ry in [(-0.95, -0.42, 0.52, 0.36), (0.12, -0.36, 0.5, 0.33), (1.08, -0.45, 0.46, 0.38), (-0.4, -1.2, 0.5, 0.36), (0.72, -1.3, 0.56, 0.4),
                         (-0.05, -2.15, 0.48, 0.36), (0.3, -3.2, 0.5, 0.34)] + [(s * zr.uniform(2.0, 2.3), y, zr.uniform(0.2, 0.36), zr.uniform(0.2, 0.32)) for s in (-1, 1) for y in (-1.7, -0.9, -0.1, 0.6, 1.3)]:
        platte, s0 = abs(x) < 1.9, zr.random() * 99
        hoch = 0.075 if platte else 0.24
        pts = []
        for j in range(17):
            a = math.pi * j / 16
            pts.append([(x + rx * k * math.sin(a) ** 0.55 * math.cos(b), y + ry * k * math.sin(a) ** 0.55 * math.sin(b), uferhoehe(x, y) + hoch * (math.cos(a) * 0.5 + (0.12 if platte else 0.2)) + 0.012 * math.sin(a) * rausch((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), s0), 2))
                        for b in (T2 * i / 40 for i in range(40)) for k in (1 + 0.24 * rausch((math.cos(b), math.sin(b), s0), 1.5),)][::-1])
        t.gitter(pts, "Uferfels", zu=True)
    # Pflanzplätze für Scripts/Tools/prolog_welt.py: [Art, x, y, z, Drehung, Größe]
    plaetze = []
    for art, n, y0, y1, zmin, zmax, frei, abstand in (("gras", 130, -14, 1, -0.55, 9, 1.9, 0), ("hoch", 60, -12, 0.5, -0.45, 9, 1.9, 0), ("schilf", 46, -3, 4, -1.25, -0.72, 1.9, 0),
                                                      ("wand", 18, -19.7, -17.2, 0.1, 9, 0, 2.6), ("baum", 26, -19, -6, 0.1, 9, 4.8, 3.2), ("busch", 16, -16, -2.5, -0.3, 9, 3.4, 2.2),
                                                      ("wiese", 170, -18, 0, -0.45, 9, 1.8, 0), ("blume", 80, -14, 0, -0.35, 9, 2.0, 0), ("farn", 34, -18, -4, 0, 9, 2.8, 0.9), ("pilz", 7, -14, -3, 0, 9, 2.4, 3)):
        k = 0
        for _ in range(20000):
            if k == n:
                break
            x, y = rng.uniform(-27, 27) if art != "gras" else rng.gauss(0, 9), rng.uniform(y0, y1)
            z = uferhoehe(x, y)
            if frei <= abs(x) < 28 and zmin < z < zmax and (not abstand or all(math.hypot(x - p[1], y - p[2]) > max(abstand, 3.0 if p[0] in ("wand", "baum") and art in ("wand", "baum") else 0) for p in plaetze if p[0] == art or (p[0] == "wand" and art == "baum"))):
                plaetze.append([art, round(x, 2), round(y, 2), round(z, 2), round(rng.uniform(0, 360)), round(rng.uniform(0.75, 1.3), 2)])
                k += 1
    with open(os.path.join(ARGS[0], "ufer_plaetze.json"), "w") as f:
        json.dump(plaetze, f)
    return t


def falterfluegel():
    """Ein Flügel des Glimmfalters: Scharnier bei x = 0 entlang X, Flügel zeigt nach -Y (im Spiel +Y), 9 cm."""
    t = Teil()
    for umriss in ([(-0.01, 0), (0.012, -0.03), (0.055, -0.085), (0.052, -0.1), (0.03, -0.098), (0.0, -0.075), (-0.012, -0.04)],
                   [(-0.008, 0), (-0.012, -0.035), (-0.028, -0.07), (-0.055, -0.068), (-0.066, -0.045), (-0.05, -0.02), (-0.025, -0.004)]):
        n = len(umriss)
        p = [(x, y, 0.004 * math.sin(-y * 40) + d) for d in (0.0006, -0.0006) for x, y in umriss]
        t.netz(p, [list(range(n))[::-1], [n + i for i in range(n)]], [[(0, 0)] * n] * 2, "Papier")
    return t


def standspiegel():
    """Hoher Ankleidespiegel im Holzrahmen auf Kufen, Glas zeigt nach +X. 1 m breit, 2,15 m hoch."""
    t = Teil()
    vor = Vector((1, 0, 0))
    for y in (-0.44, 0.44):
        t.bohle((0, y, 0.07), (0, y, 1.72), 0.09, 0.07, "Holz", oben=vor, r=0.014)
        t.bohle((-0.34, y, 0.045), (0.34, y, 0.045), 0.08, 0.09, "Holz", r=0.02)
        t.bohle((-0.24, y, 0.09), (-0.02, y, 0.42), 0.045, 0.05, "Holz")
        t.dreh([(0.03, 1.72), (0.045, 1.735), (0.045, 1.75), (0.022, 1.765), (0.02, 1.785), (0.042, 1.82), (0.04, 1.85), (0.015, 1.88), (0, 1.885)], (0, y, 0), "Messing", 24)
    t.bohle((0, -0.42, 0.2), (0, 0.42, 0.2), 0.12, 0.06, "Holz", oben=vor, r=0.012)
    bogen = [(0.4 * math.cos(q), 1.7 + 0.4 * math.sin(q)) for q in np.linspace(0, math.pi, 25)]
    umriss = [(0.4, 0.27)] + bogen + [(-0.4, 0.27)]
    for a, b in zip(bogen, bogen[1:]):
        t.bohle((0, *a), (0, *b), 0.085, 0.06, "Holz", oben=vor, r=0.014, wetter=0.4, hell=0.5)
    for a, b in list(zip(umriss, umriss[1:])) + [(umriss[-1], umriss[0])]:   # schmale Messingleiste am Glas
        t.bohle((0.034, a[0] * 0.965, a[1]), (0.034, b[0] * 0.965, b[1]), 0.014, 0.014, "Messing", oben=vor, r=0.004, wetter=0.2, hell=0.5)
    n = len(umriss)
    t.netz([(0.026, y, z) for y, z in umriss], [list(range(n))], [[(0, 0)] * n], "Spiegel", (0.5, 0, 0.5))
    t.netz([(-0.02, y, z) for y, z in umriss], [list(range(n))[::-1]], [[(y, z) for y, z in umriss][::-1]], "Holz", (0.35, 0, 0.5))
    return t


def wegweiser():
    """Holzpfosten mit einem Pfeilbrett (Schriftseite +X bei x = 8 cm, z = 1,85 m, Spitze nach -Y)."""
    t = Teil()
    t.bohle((0, 0, -0.25), (0, 0, 2.28), 0.115, 0.115, "Balken", oben=Vector((1, 0, 0)), r=0.018, krumm=0.012)
    t.netz([(-0.09, -0.09, 2.27), (0.09, -0.09, 2.27), (0.09, 0.09, 2.27), (-0.09, 0.09, 2.27), (0, 0, 2.4)], [[3, 2, 1, 0], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]],
           [[(0, 0), (0.18, 0), (0.18, 0.18), (0, 0.18)]] + [[(0, 0), (0.18, 0), (0.09, 0.13)]] * 4, "Schiefer")
    um = [(0.22, 1.725), (0.235, 1.85), (0.22, 1.975), (-0.72, 1.98), (-0.89, 1.85), (-0.72, 1.72)]
    ecken = [(x, y, z) for x in (0.082, 0.05) for y, z in um]
    n = len(um)
    kanten = [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    t.netz(ecken, [list(range(n)), list(range(n))[::-1]], [[(z, y) for y, z in um], [(z, y) for y, z in um][::-1]], "HolzGrau", (0.8, 0.1, 0.4))
    t.netz(ecken, kanten, [[(0, 0), (0.03, 0), (0.03, 0.2), (0, 0.2)]] * n, "HolzGrau", (0.35, 0.8, 0.4))
    for z in (1.78, 1.92):
        t.dreh([(0, 0.012), (0.012, 0.009), (0.017, 0), (0, 0)][::-1], (0.082, 0.0, z), "Eisen", 14, Matrix.Rotation(math.pi / 2, 3, "Y"))
    for q in np.linspace(0, T2, 7)[:-1]:   # Steine am Fuß
        r = rng.uniform(0.07, 0.12)
        t.dreh([(0, -r), (r * 0.8, -r * 0.5), (r, 0.01), (r * 0.7, r * 0.45), (0, r * 0.6)], (0.15 * math.cos(q), 0.15 * math.sin(q), 0.01), "Uferfels", 14, eier=0.45)
    return t


def schilf():
    """Schilfbüschel, 1,6 m."""
    t = Teil()
    for _ in range(46):
        x, y, q = rng.gauss(0, 0.28), rng.gauss(0, 0.28), rng.random() * T2
        h, bieg, b = rng.uniform(0.8, 1.7), rng.uniform(0.05, 0.45), rng.uniform(0.008, 0.016)
        d, s = Vector((math.cos(q), math.sin(q), 0)), Vector((-math.sin(q), math.cos(q), 0))
        pts = []
        for k in range(8):
            v = k / 7
            m = Vector((x, y, -0.5)) + OBEN * (h + 0.5) * v * (1 - 0.18 * bieg * v) + d * bieg * h * v ** 2.4
            pts.append([m - s * b * (1 - v ** 3), m + d * b * 0.35, m + s * b * (1 - v ** 3)])
        t.gitter(pts, "Schilf", uv=lambda i, j: (i / 2, j / 7), farbe=ton())
        if rng.random() < 0.22:
            t.rohr([(x, y, -0.5), (x + 0.02, y, h * 0.6), (x + 0.03, y, h + 0.12)], 0.004, "Schilf", 5)
            t.dreh([(0, 0), (0.012, 0.01), (0.014, 0.12), (0.01, 0.14), (0, 0.15)], (x + 0.03, y, h + 0.02), "Rinde", 10)
    return t


TEILE = {
    "SM_Saal_Boden": boden, "SM_Saal_Wand": wand_lang, "SM_Saal_Scheiben": scheiben, "SM_Saal_GiebelTuer": lambda: giebel(True), "SM_Saal_Giebel": lambda: giebel(False), "SM_Saal_Dach": dach,
    "SM_Bett_A": lambda: bett(0), "SM_Bett_B": lambda: bett(1), "SM_Bett_C": lambda: bett(2),
    "SM_Nachttisch": nachttisch, "SM_Truhe": truhe, "SM_Kommode": kommode, "SM_Ofen": ofen, "SM_Haengelampe": lampe, "SM_Teppich": teppich, "SM_Saal_Kram": kram,
    "SM_Steg_A": lambda: steg(1), "SM_Steg_B": lambda: steg(2), "SM_Steg_C": lambda: steg(3), "SM_Steg_Laterne": stegkopf, "SM_Boot": boot, "SM_Ufer": ufer, "SM_Schilf": schilf, "SM_Falterfluegel": falterfluegel,
    "SM_Standspiegel": standspiegel, "SM_Wegweiser": wegweiser,
}


def main():
    ziel, nur = ARGS[0], ARGS[1].split(",") if len(ARGS) > 1 else []
    os.makedirs(ziel, exist_ok=True)
    for name, bau in TEILE.items():
        if nur and not any(n in name for n in nur):
            continue
        rng.seed(name)
        teil = bau()
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        ob = teil.objekt(name)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(ziel, name + ".fbx"), use_selection=True, use_mesh_modifiers=True, colors_type="LINEAR", prioritize_active_color=True, mesh_smooth_type="OFF",
                                 add_leaf_bones=False, bake_anim=False, axis_forward="-Y", axis_up="Z", apply_unit_scale=True)
        print("TEIL %s: %d Flächen, %s" % (name, len(teil.f), teil.mats), flush=True)


if __name__ == "__main__":   # hof_bauteile.py nutzt nur die Helfer
    main()
