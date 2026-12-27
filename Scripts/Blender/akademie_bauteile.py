"""
Baukasten „gotische Akademie“ für die Grafik-Szene: baut alle Teile aus echter Geometrie (einzelne Steine,
Spitzbögen, Maßwerk, Dachplatten, Pflaster, Gras, Efeu, Laub, Waldboden) und schreibt je Teil eine FBX.
Eigene Arbeit, keine Fremdteile. Danach im Editor: Scripts/Python/build_akademie.py

  blender -b --factory-startup -P Scripts/Blender/akademie_bauteile.py -- <Zielordner> [Teil,Teil]

Maße in Metern. Fassadenteile: Breite = X, Hof liegt bei -Y, Z oben.
Eckenfarbe (Vertex Color): R = Helligkeit des Steins, G = Farbton (0 grau, 1 warm), B = Verschmutzung/Höhe frei.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else "."
ONLY = ARGS[1].split(",") if len(ARGS) > 1 else []
MATS = ["Stein", "Zier", "Dach", "Kupfer", "Glas", "GlasDunkel", "Holz", "Eisen", "Wasser", "Rune", "Pflaster",
        "Gras", "Efeu", "Laub", "Erde", "Moertel", "Regen", "Gischt", "DingHolz", "DingEisen", "DingStoff", "DingGold",
        "Fels", "Wasserfall", "Nadel", "RuneFern", "Banner", "LichtWarm", "Vogel", "Fernberg", "Strahl"]
MI = {n: i for i, n in enumerate(MATS)}
rng = random.Random(11)


class Teil:
    """Sammelt Ecken und Flächen, wird am Ende ein Blender-Objekt."""

    def __init__(self):
        self.v, self.f, self.m, self.c, self.smooth = [], [], [], [], []
        self.mx = Matrix.Identity(4)

    def add(self, verts, faces, mat, color=(0.5, 0.5, 0.5), smooth=False):
        o = len(self.v)
        self.v += [tuple(self.mx @ Vector(p)) for p in verts]
        flip = self.mx.determinant() < 0
        for f in faces:
            idx = [o + i for i in f]
            self.f.append(idx[::-1] if flip else idx)
            self.m.append(MI[mat])
            self.c.append(color)
            self.smooth.append(smooth)

    # ----- Grundkörper -----
    def box(self, x0, x1, y0, y1, z0, z1, mat="Zier", b=0.02, color=None, jitter=0.0):
        """Quader mit gebrochenen Kanten."""
        color = color or stein_farbe()
        b = min(b, (x1 - x0) * 0.45, (y1 - y0) * 0.45, (z1 - z0) * 0.45)
        X, Y, Z = (x0, x1), (y0, y1), (z0, z1)
        vs, key = [], {}
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    sx, sy, sz = (1 - 2 * i), (1 - 2 * j), (1 - 2 * k)
                    p = (X[i], Y[j], Z[k])
                    d = [rng.uniform(-jitter, jitter) for _ in range(3)] if jitter else (0, 0, 0)
                    for ax in range(3):   # Ecke auf Fläche ax: in den anderen beiden Achsen eingerückt
                        q = [p[0] + sx * b, p[1] + sy * b, p[2] + sz * b]
                        q[ax] = p[ax]
                        key[(i, j, k, ax)] = len(vs)
                        vs.append((q[0] + d[0], q[1] + d[1], q[2] + d[2]))
        K = key
        fs = []
        for ax in range(3):
            u, w = [a for a in range(3) if a != ax]
            for s in (0, 1):
                quad = []
                for a, c in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    t = [0, 0, 0]
                    t[ax], t[u], t[w] = s, a, c
                    quad.append(K[(t[0], t[1], t[2], ax)])
                fs.append(quad)
            for a in (0, 1):   # Kante entlang ax zwischen Fläche u und w
                for c in (0, 1):
                    lo, hi = [0, 0, 0], [0, 0, 0]
                    lo[u] = hi[u] = a
                    lo[w] = hi[w] = c
                    lo[ax], hi[ax] = 0, 1
                    fs.append([K[(*lo, u)], K[(*hi, u)], K[(*hi, w)], K[(*lo, w)]])
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    fs.append([K[(i, j, k, 0)], K[(i, j, k, 1)], K[(i, j, k, 2)]])
        cen = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        self.add(vs, orient(vs, fs, cen), mat, color)

    def lathe(self, prof, cx, cy, segs, mat="Zier", color=None, smooth=True, phase=0.0, cap=True):
        """Drehkörper; prof = [(Radius, z)] von unten nach oben."""
        vs = [(cx + r * math.cos(phase + 2 * math.pi * s / segs), cy + r * math.sin(phase + 2 * math.pi * s / segs), z)
              for r, z in prof for s in range(segs)]
        fs = [[a * segs + s, a * segs + (s + 1) % segs, (a + 1) * segs + (s + 1) % segs, (a + 1) * segs + s]
              for a in range(len(prof) - 1) for s in range(segs)]
        if cap:
            fs.append(list(range(segs))[::-1])
            fs.append([(len(prof) - 1) * segs + s for s in range(segs)])
        self.add(vs, fs, mat, color or stein_farbe(), smooth)

    def sweep(self, path, prof, mat="Zier", color=None, stones=0, closed=False, gap=0.006):
        """Profil (u nach außen, y Tiefe) entlang eines Wegs in der XZ-Ebene. stones>0: in Bogensteine geteilt."""
        n = len(path)
        frames = []
        for i, (x, z) in enumerate(path):
            a = path[i - 1] if (i or closed) else path[i]
            b = path[(i + 1) % n] if (i < n - 1 or closed) else path[i]
            t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
            frames.append((x, z, -t.y, t.x))   # Normale links vom Weg
        segs = list(range(n if closed else n - 1))
        k = len(prof)
        groups = [segs] if not stones else [segs[i:i + stones] for i in range(0, len(segs), stones)]
        for g in groups:
            vs, fs = [], []
            ids = [frames[i % n] for i in g] + [frames[(g[-1] + 1) % n]]
            for x, z, nx, nz in ids:
                vs += [(x + nx * u, y, z + nz * u) for u, y in prof]
            if stones:   # feine Fuge zwischen den Steinen
                for e, other in ((0, 1), (len(ids) - 1, len(ids) - 2)):
                    d = Vector((ids[other][0] - ids[e][0], 0, ids[other][1] - ids[e][1]))
                    d = d.normalized() * gap if d.length else d
                    for q in range(k):
                        p = Vector(vs[e * k + q]) + d
                        vs[e * k + q] = tuple(p)
            m = len(ids)
            for a in range(m - 1):
                for q in range(k):
                    r = (q + 1) % k
                    fs.append([a * k + q, a * k + r, (a + 1) * k + r, (a + 1) * k + q])
            if not closed or stones:
                fs.append(list(range(k))[::-1])
                fs.append([(m - 1) * k + q for q in range(k)])
            self.add(vs, fs, mat, color or stein_farbe())

    def pyramid(self, cx, cy, z0, z1, r, segs, mat, phase=0.0, bulge=0.0, rings=1, color=None):
        prof = [(max(r * (1 - t) * (1 - bulge * math.sin(math.pi * t)), 0.02), z0 + (z1 - z0) * t)
                for t in [i / rings for i in range(rings + 1)]]
        self.lathe(prof, cx, cy, segs, mat, color, smooth=False, phase=phase)

    def join(self, o):
        n = len(self.v)
        self.v += o.v
        self.f += [[n + i for i in f] for f in o.f]
        self.m += o.m
        self.c += o.c
        self.smooth += o.smooth

    # ----- Ausgabe -----
    def to_object(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in MATS:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", self.smooth)
        at = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        vals = []
        for f, c in zip(self.f, self.c):
            if isinstance(c[0], (tuple, list)):
                for cc in c:
                    vals += [cc[0], cc[1], cc[2], 1.0]
            else:
                vals += [c[0], c[1], c[2], 1.0] * len(f)
        at.data.foreach_set("color", vals)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def cut(self, cutters):
        """Öffnungen ausschneiden (Boolean), Ergebnis wieder als Teil."""
        a, b = self.to_object("_a"), cutters.to_object("_b")
        md = a.modifiers.new("b", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", b
        me = a.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        r = Teil()
        r.v = [tuple(v.co) for v in me.vertices]
        col = me.color_attributes["Col"].data
        for p in me.polygons:
            r.f.append(list(p.vertices))
            r.m.append(p.material_index)
            r.c.append(tuple(col[p.loop_start].color[:3]))
            r.smooth.append(False)
        for o in (a, b):
            bpy.data.objects.remove(o)
        return r


def orient(vs, fs, cen):
    """Flächen konvexer Körper nach außen drehen."""
    out = []
    for f in fs:
        p = [Vector(vs[i]) for i in f]
        n = (p[1] - p[0]).cross(p[2] - p[0])
        out.append(f if n.dot(sum(p, Vector()) / len(p) - cen) >= 0 else f[::-1])
    return out


def stein_farbe(spread=0.5):
    r = min(max(rng.gauss(0.5, 0.16 * spread * 2), 0.05), 0.95)
    return (r, min(max(rng.gauss(0.4, 0.22), 0), 1), rng.random())


def bogen(w, spring, k=0.95, n=14, z0=None, cx=0.0):
    """Spitzbogen-Weg (x, z) von links unten nach rechts unten; k = Radius/Breite (0.5 = Rundbogen)."""
    r = k * w
    lx, rx = cx - w / 2, cx + w / 2
    apex_a = math.acos((r - w / 2) / r)
    left = [(lx + r - r * math.cos(a), spring + r * math.sin(a)) for a in [apex_a * i / n for i in range(n + 1)]]
    right = [(2 * cx - x, z) for x, z in left[:-1]][::-1]
    pts = left + right
    if z0 is not None:
        steps = max(2, int((spring - z0) / 0.45))
        leg = [(lx, z0 + (spring - z0) * i / steps) for i in range(steps)]
        pts = leg + pts + [(2 * cx - x, z) for x, z in leg][::-1]
    return pts


def prisma(path, y0, y1):
    """Geschlossener Schneidekörper aus einem Weg."""
    t = Teil()
    n = len(path)
    vs = [(x, y0, z) for x, z in path] + [(x, y1, z) for x, z in path]
    fs = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n))[::-1], [n + i for i in range(n)]]
    t.add(vs, fs, "Zier", (0.45, 0.4, 0.5))
    ob = t.to_object("_p")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    r = Teil()
    r.v = [tuple(v.co) for v in ob.data.vertices]
    for p in ob.data.polygons:
        r.f.append(list(p.vertices)); r.m.append(MI["Zier"]); r.c.append((0.45, 0.4, 0.5)); r.smooth.append(False)
    bm.free()
    bpy.data.objects.remove(ob)
    return r


def quader_wand(x0, x1, z0, z1, y=0.0, mat="Stein", row=0.42, depth=0.3):
    """Mauerfläche aus einzelnen Quadern, Front bei y, zeigt nach -Y."""
    t = Teil()
    z = z0
    r = 0
    while z < z1 - 0.05:
        h = min(row * rng.uniform(0.82, 1.18), z1 - z)
        if z1 - z - h < 0.15:
            h = z1 - z
        x = x0
        first = True
        while x < x1 - 0.02:
            l = rng.uniform(0.55, 1.15) * (0.5 if first and r % 2 else 1.0)
            if x1 - x - l < 0.3:
                l = x1 - x
            g = 0.006
            off = rng.uniform(-0.014, 0.014)
            t.box(x + g, x + l - g, y + off, y + depth, z + g, z + h - g, mat, b=rng.uniform(0.012, 0.028), jitter=0.004)
            x += l
            first = False
        z += h
        r += 1
    return t


def kern(x0, x1, z0, z1, y0, y1):
    t = Teil()
    t.box(x0, x1, y0, y1, z0, z1, "Moertel", b=0.001, color=(0.35, 0.4, 0.5))
    return t


RUND = [(0.0, 0.0), (0.05, -0.05), (0.12, -0.06), (0.18, -0.03), (0.2, 0.03), (0.2, 0.16), (0.0, 0.16)]


def profil(w, d, y=0.0):
    """Gekehltes Zierprofil: Breite w nach außen, Tiefe d nach vorn (-Y)."""
    return [(0, y + 0.25), (0, y - d * 0.35), (w * 0.18, y - d * 0.75), (w * 0.34, y - d * 0.8), (w * 0.42, y - d * 0.45),
            (w * 0.55, y - d * 0.4), (w * 0.66, y - d), (w * 0.88, y - d), (w, y - d * 0.7), (w, y + 0.25)]


def fenster(t, cx, z0, w, spring, y=0.0, glas="Glas", lichter=2):
    """Maßwerkfenster: Laibung, Mittelpfosten, Teilbögen, Vierpass, Scheibe. Gibt den Schneidekörper zurück."""
    path = bogen(w, spring, 1.0, 12, z0, cx)
    t.sweep(path, profil(0.3, 0.16, y), "Zier", stones=3)
    inner = [(p[0], p[1]) for p in path]
    t.sweep(inner, [(-0.09, y + 0.3), (-0.09, y + 0.22), (-0.04, y + 0.12), (0.03, y + 0.1), (0.03, y + 0.3)], "Zier")
    t.box(cx - w / 2 - 0.35, cx + w / 2 + 0.35, y - 0.22, y + 0.3, z0 - 0.22, z0, "Zier", 0.04)
    # Pfosten und Teilbögen
    stab = [(-0.05, y + 0.3), (-0.05, y + 0.2), (0.0, y + 0.14), (0.05, y + 0.2), (0.05, y + 0.3)]
    lw = w / lichter
    for i in range(lichter):
        c = cx - w / 2 + lw * (i + 0.5)
        t.sweep(bogen(lw - 0.02, spring - 0.12, 0.85, 8, z0, c), stab, "Zier")
        # Nasen im Teilbogen
        for s in (-1, 1):
            t.lathe([(0.001, spring - 0.02), (0.05, spring + 0.03), (0.001, spring + 0.1)], c + s * lw * 0.3, y + 0.23, 6, "Zier", cap=False)
    if w > 1.3:
        r = w * 0.17
        cz = spring + w * 0.46
        for a in range(4):
            ang = math.pi / 4 + a * math.pi / 2
            px, pz = cx + math.cos(ang) * r * 0.55, cz + math.sin(ang) * r * 0.55
            ring = [(px + r * 0.62 * math.cos(q), pz + r * 0.62 * math.sin(q)) for q in [2 * math.pi * i / 14 for i in range(14)]]
            t.sweep(ring, [(-0.025, y + 0.29), (-0.025, y + 0.2), (0.025, y + 0.2), (0.025, y + 0.29)], "Zier", closed=True)
        ring = [(cx + r * 1.3 * math.cos(q), cz + r * 1.3 * math.sin(q)) for q in [2 * math.pi * i / 24 for i in range(24)]]
        t.sweep(ring, [(-0.04, y + 0.3), (-0.04, y + 0.18), (0.04, y + 0.18), (0.04, y + 0.3)], "Zier", closed=True)
    # Scheibe
    n = len(path)
    t.add([(x, y + 0.27, z) for x, z in path], [list(range(n))[::-1]], glas, (rng.random(), rng.random(), rng.random()))
    # Bleiruten als feine Stäbe (Eisen)
    z = z0 + 0.45
    while z < spring:
        t.box(cx - w / 2, cx + w / 2, y + 0.235, y + 0.262, z - 0.012, z + 0.012, "Eisen", 0.003)
        z += 0.45
    return prisma(path, y - 0.6, y + 0.29)


def fiale(t, x, y, z0, h, s=0.5):
    """Kleine Spitze mit Krabben und Kreuzblume."""
    t.box(x - s / 2, x + s / 2, y - s / 2, y + s / 2, z0, z0 + h * 0.4, "Zier", 0.03)
    for a in range(4):
        m = Teil()
        m.mx = Matrix.Translation((x, y, z0 + h * 0.22)) @ Matrix.Rotation(a * math.pi / 2, 4, "Z")
        m.sweep([(-s * 0.34, 0), (0, s * 0.5), (s * 0.34, 0)], [(0, -s / 2), (0, -s / 2 - 0.06), (0.07, -s / 2 - 0.06), (0.07, -s / 2)], "Zier")
        t.join(m)
    t.box(x - s * 0.62, x + s * 0.62, y - s * 0.62, y + s * 0.62, z0 + h * 0.4, z0 + h * 0.4 + 0.08, "Zier", 0.025)
    t.pyramid(x, y, z0 + h * 0.4 + 0.08, z0 + h, s * 0.62, 4, "Zier", math.pi / 4)
    for i in range(1, 5):
        k = i / 5
        r = s * 0.62 * (1 - k)
        for a in range(4):
            ang = math.pi / 4 + a * math.pi / 2
            t.lathe([(0.001, -0.05), (0.05, 0.0), (0.03, 0.05), (0.001, 0.07)], x + r * math.cos(ang), y + r * math.sin(ang), 5, "Zier", cap=False) if False else \
                t.box(x + r * math.cos(ang) - 0.045, x + r * math.cos(ang) + 0.045, y + r * math.sin(ang) - 0.045, y + r * math.sin(ang) + 0.045,
                      z0 + h * (0.45 + 0.55 * k) - 0.04, z0 + h * (0.45 + 0.55 * k) + 0.05, "Zier", 0.02)
    t.lathe([(0.02, z0 + h - 0.1), (0.1, z0 + h), (0.05, z0 + h + 0.08), (0.08, z0 + h + 0.14), (0.01, z0 + h + 0.26)], x, y, 8, "Zier")


def gesims(t, x0, x1, z, y=0.0, h=0.35, d=0.3, stueck=1.25):
    """Gesims: gestuftes Profil, in Steine geteilt."""
    n = max(1, round((x1 - x0) / stueck))
    prof = [(y + 0.2, z), (y - d * 0.25, z), (y - d * 0.35, z + h * 0.25), (y - d * 0.75, z + h * 0.45), (y - d, z + h * 0.6), (y - d, z + h * 0.85), (y - d * 0.7, z + h), (y + 0.2, z + h)]
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n + 0.004, x0 + (x1 - x0) * (i + 1) / n - 0.004
        k = len(prof)
        vs = [(a, p, q) for p, q in prof] + [(b, p, q) for p, q in prof]
        fs = [[j, (j + 1) % k, k + (j + 1) % k, k + j] for j in range(k)] + [list(range(k)), [k + j for j in range(k)][::-1]]
        t.add(vs, orient(vs, fs, Vector(((a + b) / 2, y - d * 0.1, z + h / 2))), "Zier", stein_farbe())


def dachflaeche(t, x0, x1, y0, z0, y1, z1, mat="Dach"):
    """Schuppendach aus einzelnen Schieferplatten von Traufe (y0,z0) zu First (y1,z1)."""
    d = Vector((0, y1 - y0, z1 - z0))
    L = d.length
    d.normalize()
    nrm = Vector((0, -d.z, d.y))
    if nrm.z < 0:
        nrm = -nrm
    rows = int(L / 0.24)
    for r in range(rows):
        s = L * r / rows
        n = round((x1 - x0) / 0.3)
        for i in range(n + (r % 2)):
            a = x0 + (x1 - x0) * (i - 0.5 * (r % 2)) / n
            b = min(a + (x1 - x0) / n, x1)
            a = max(a, x0)
            if b - a < 0.02:
                continue
            j = rng.uniform(-0.012, 0.012)
            base = Vector((0, y0, z0)) + d * (s + j)
            top = base + d * 0.36
            lo, hi = nrm * (0.035 + rng.uniform(0, 0.012)), nrm * 0.005
            g = 0.005
            vs = [Vector((a + g, 0, 0)) + base + lo, Vector((b - g, 0, 0)) + base + lo, Vector((b - g, 0, 0)) + top + hi, Vector((a + g, 0, 0)) + top + hi,
                  Vector((a + g, 0, 0)) + base, Vector((b - g, 0, 0)) + base]
            f = [[0, 1, 2, 3], [4, 5, 1, 0], [0, 3, 4], [5, 2, 1]]
            c = Vector((0, 0, 0))
            for v in vs:
                c += v
            t.add([tuple(v) for v in vs], orient([tuple(v) for v in vs], f, c / 6 - nrm * 0.3), mat, stein_farbe())


def platte(t, pts, mat, color=(0.4, 0.4, 0.5)):
    t.add(pts, [list(range(len(pts)))], mat, color)


# ---------- Teile ----------

JOCH = 5.0


def fluegel(variante=0):
    """Ein Joch (5 m) Akademie-Flügel: Kreuzgang, Obergeschoss mit Maßwerkfenster, Strebepfeiler, Dach."""
    w2 = JOCH / 2
    H, D = 14.0, 4.6
    t = Teil()
    # Hauptwand
    cut = fenster(t, 0, 8.6, 2.3, 11.0, 0.0, "GlasDunkel" if variante == 1 else "Glas")
    cut2 = fenster(t, 0, 1.6, 1.3, 3.1, 0.0, "GlasDunkel" if variante == 2 else "Glas") if variante != 1 else None
    if variante == 1:   # Tür statt Fenster
        p = bogen(1.6, 2.2, 0.9, 10, 0.05, 0)
        t.sweep(p, profil(0.3, 0.2), "Zier", stones=3)
        cut2 = prisma(p, -0.6, 0.28)
        for i in range(8):
            t.box(-0.8 + i * 0.2 + 0.004, -0.6 + i * 0.2 - 0.004, 0.16, 0.24, 0.05, 3.6, "Holz", 0.012)
        for z in (0.6, 1.5, 2.4):
            t.box(-0.78, 0.7, 0.13, 0.165, z, z + 0.09, "Eisen", 0.01)
    cuts = Teil()
    cuts.join(cut)
    cuts.join(cut2)
    t.join(quader_wand(-w2, w2, 0, H).cut(cuts))
    t.join(kern(-w2, w2, 0, H, 0.02, 0.6).cut(cuts))
    gesims(t, -w2, w2, 7.75, 0, 0.3, 0.2)
    gesims(t, -w2, w2, H - 0.1, 0, 0.5, 0.45)
    # Zinnenkranz als durchbrochene Brüstung
    for i in range(5):
        x = -w2 + 0.5 + i
        ring = [(x + 0.33 * math.cos(q), H + 0.95 + 0.33 * math.sin(q)) for q in [2 * math.pi * k / 16 for k in range(16)]]
        t.sweep(ring, [(-0.05, -0.24), (-0.05, -0.36), (0.05, -0.36), (0.05, -0.24)], "Zier", closed=True)
        t.box(x - 0.56, x - 0.44, -0.38, -0.22, H + 0.4, H + 1.5, "Zier", 0.02)
    t.box(-w2, w2, -0.42, -0.18, H + 1.42, H + 1.62, "Zier", 0.03)
    t.box(-w2, w2, -0.42, -0.18, H + 0.38, H + 0.5, "Zier", 0.02)
    t.box(-w2, w2, -D - 0.1, 1.0, -0.4, -0.05, "Moertel", 0.001)   # Bodenplatte: kein Licht durch Fugen
    # Strebepfeiler auf der linken Jochgrenze (halb überlappend mit dem Nachbarn)
    for z0, z1, dy in ((6.6, 10.4, 1.0), (10.4, 13.6, 0.7)):
        t.join(_pfeiler(-w2, 0.8, z0, z1, dy))
        platte_schraeg(t, -w2, 0.9, z1, dy)
    fiale(t, -w2, -0.45, H + 0.3, 3.0, 0.6)
    # Kreuzgang: Pfeilerbündel, Spitzbogen, Brüstungsmauer
    y = -D
    bog = bogen(3.7, 3.0, 0.8, 16, 0.55, 0)
    wand = quader_wand(-w2, w2, 0.55, 6.0, y, depth=0.35)
    wk = kern(-w2, w2, 0.55, 6.0, y + 0.02, y + 0.55)
    pc = prisma(bog, y - 0.6, y + 0.8)
    t.join(wand.cut(pc))
    t.join(wk.cut(pc))
    t.sweep(bog, profil(0.42, 0.2, y), "Zier", stones=2)
    t.sweep(bog, [(0.02, y + 0.55), (-0.14, y + 0.42), (-0.16, y + 0.3), (-0.14, y + 0.2), (0.02, y + 0.06)], "Zier", stones=2)
    t.box(-w2, w2, y - 0.12, y + 0.6, 0.0, 0.55, "Zier", 0.04)
    for s in (-1, 1):   # Säulchen mit Kapitell
        for dx, dy, r in ((0.12, 0.05, 0.11), (0.36, -0.16, 0.09)):
            x = s * (1.85 + dx - 0.12)
            t.lathe([(r * 1.7, 0.55), (r * 1.7, 0.68), (r * 1.25, 0.76), (r * 1.4, 0.82), (r, 0.88), (r, 2.72), (r * 1.25, 2.76), (r * 1.05, 2.8), (r * 1.7, 3.02), (r * 1.9, 3.05), (r * 1.9, 3.14)],
                    x, y + dy, 14, "Zier")
    # Zwei schmale Teilbögen im großen Bogen, oben Rundpass
    for c in (-0.92, 0.92):
        t.sweep(bogen(1.7, 2.95, 0.85, 10, None, c), [(-0.06, y + 0.42), (-0.06, y + 0.2), (0.0, y + 0.14), (0.07, y + 0.2), (0.07, y + 0.42)], "Zier")
    ring = [(0.52 * math.cos(q), 4.78 + 0.52 * math.sin(q)) for q in [2 * math.pi * k / 26 for k in range(26)]]
    t.sweep(ring, [(-0.06, y + 0.42), (-0.06, y + 0.18), (0.06, y + 0.18), (0.06, y + 0.42)], "Zier", closed=True)
    for a in range(5):
        q0 = math.pi / 2 + a * 2 * math.pi / 5
        px, pz = 0.27 * math.cos(q0), 4.78 + 0.27 * math.sin(q0)
        ring = [(px + 0.2 * math.cos(q), pz + 0.2 * math.sin(q)) for q in [2 * math.pi * k / 14 for k in range(14)]]
        t.sweep(ring, [(-0.025, y + 0.38), (-0.025, y + 0.24), (0.025, y + 0.24), (0.025, y + 0.38)], "Zier", closed=True)
    t.lathe([(0.17, 0.55), (0.17, 0.68), (0.11, 0.8), (0.09, 0.86), (0.09, 2.7), (0.13, 2.75), (0.1, 2.8), (0.2, 3.0), (0.2, 3.1)], 0, y + 0.3, 12, "Zier")
    # Pfeiler vor dem Kreuzgang
    t.join(_pfeiler(-w2, 0.62, 0, 4.6, 0.62, y))
    platte_schraeg(t, -w2, 0.7, 4.6, 0.62, y)
    gesims(t, -w2, w2, 5.85, y, 0.32, 0.28)
    # Rippengewölbe innen (Gurt + Kreuzrippen angedeutet) und Decke
    for x in (-w2,):
        m = Teil()
        m.mx = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
        m.sweep([(p[0] - D / 2 + 0.25, p[1]) for p in bogen(D - 0.6, 3.1, 0.62, 12, None, 0)],
                [(0.0, 0.16), (-0.12, 0.08), (-0.12, -0.08), (0.0, -0.16), (0.3, -0.16), (0.3, 0.16)], "Zier", stones=2)
        t.join(m)
    t.box(-w2, w2, -D + 0.3, 0.1, 5.55, 5.8, "Moertel", 0.01, (0.4, 0.4, 0.5))
    for s in (-1, 1):
        a, b = Vector((-w2, -D / 2 - s * 2.0, 3.6)), Vector((w2, -D / 2 + s * 2.0, 3.6))
        prev = None
        for i in range(17):
            k = i / 16
            p = a.lerp(b, k)
            p.z = 3.3 + 2.15 * math.sin(math.pi * k) ** 0.7
            if prev:
                _stab(t, prev, p, 0.09, "Zier")
            prev = p
    # Pultdach des Kreuzgangs, Hauptdach
    dachflaeche(t, -w2, w2, -D - 0.3, 6.15, 0.05, 7.75)
    platte(t, [(-w2, -D - 0.25, 6.12), (w2, -D - 0.25, 6.12), (w2, 0.05, 7.7), (-w2, 0.05, 7.7)], "Moertel")
    dachflaeche(t, -w2, w2, 0.3, H + 0.35, 5.0, H + 7.8)
    platte(t, [(-w2, 0.3, H + 0.32), (w2, 0.3, H + 0.32), (w2, 5.0, H + 7.76), (-w2, 5.0, H + 7.76)], "Moertel")
    dach2 = Teil()
    dach2.add([(-w2, 9.7, H + 0.32), (w2, 9.7, H + 0.32), (w2, 5.0, H + 7.8), (-w2, 5.0, H + 7.8)], [[3, 2, 1, 0]], "Dach", (0.4, 0.4, 0.5))
    t.join(dach2)
    t.box(-w2, w2, 4.88, 5.12, H + 7.7, H + 7.95, "Kupfer", 0.05)
    if variante != 1:   # Gaube
        gaube(t, 0, 1.55, H + 1.9)
    t.box(-w2, w2, 9.4, 9.8, 0, H, "Stein", 0.01)
    return t


def _stab(t, a, b, r, mat):
    d = (b - a)
    q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m = Teil()
    m.mx = Matrix.Translation(a) @ q
    m.lathe([(r, 0), (r, d.length)], 0, 0, 6, mat, cap=False)
    t.join(m)


def wasserstrahl(t, bahn, r0, r1, spiegel):
    """Glatter Strahl entlang bahn(k), k = 0..1, unten breiter; dazu ein Schaumteller auf der Wasserfläche.
    Eckenfarbe: R = Weg entlang des Strahls, G = 1 im Schaum, B = Zufall je Strahl. Im Schaum ist R der Abstand von der Mitte."""
    n, s, zufall = 24, 10, rng.random()
    ringe = []
    for i in range(n + 1):
        k = i / n
        p = bahn(k)
        d = (bahn(k + 0.01) - bahn(k - 0.01)).normalized()
        quer = d.cross(Vector((0, 0, 1))).normalized()
        hoch = quer.cross(d)
        r = r0 + (r1 - r0) * k * k
        ringe.append([p + (quer * math.cos(2 * math.pi * j / s) * r * 1.35 + hoch * math.sin(2 * math.pi * j / s) * r) for j in range(s)])
    for i in range(n):
        for j in range(s):
            q = [ringe[i][j], ringe[i][(j + 1) % s], ringe[i + 1][(j + 1) % s], ringe[i + 1][j]]
            t.add(q, [[0, 1, 2, 3]], "Strahl", [(i / n, 0.0, zufall)] * 2 + [((i + 1) / n, 0.0, zufall)] * 2, True)
    e = bahn(1.0)
    rand = [(e.x + 0.3 * math.cos(2 * math.pi * j / 24), e.y + 0.3 * math.sin(2 * math.pi * j / 24), spiegel) for j in range(24)]
    t.add([(e.x, e.y, spiegel)] + rand, [[0, j + 1, (j + 1) % 24 + 1] for j in range(24)], "Strahl", [(0.0, 1.0, zufall), (1.0, 1.0, zufall), (1.0, 1.0, zufall)])


def _pfeiler(cx, w, z0, z1, d, y=0.0):
    """Strebepfeiler aus Quadern vor der Wandfläche y."""
    t = Teil()
    z = z0
    while z < z1 - 0.01:
        h = min(0.42 * rng.uniform(0.85, 1.15), z1 - z)
        if z1 - z - h < 0.12:
            h = z1 - z
        o = rng.uniform(-0.01, 0.01)
        t.box(cx - w / 2 + o, cx + w / 2 + o, y - d + rng.uniform(-0.01, 0.01), y + 0.05, z + 0.005, z + h - 0.005, "Stein", 0.03)
        z += h
    return t


def platte_schraeg(t, cx, w, z, d, y=0.0):
    vs = [(cx - w / 2, y - d - 0.08, z), (cx + w / 2, y - d - 0.08, z), (cx + w / 2, y, z), (cx - w / 2, y, z),
          (cx - w / 2, y - d - 0.08, z + 0.12), (cx + w / 2, y - d - 0.08, z + 0.12), (cx + w / 2, y, z + 0.75), (cx - w / 2, y, z + 0.75)]
    fs = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [3, 0, 4, 7]]
    t.add(vs, orient(vs, fs, Vector((cx, y - d / 2, z + 0.15))), "Zier", stein_farbe())


def gaube(t, x, y, z):
    t.box(x - 0.75, x + 0.75, y, y + 1.8, z - 0.6, z + 1.2, "Zier", 0.03)
    p = bogen(0.9, z + 0.75, 0.9, 8, z, x)
    t.add([(a, y - 0.01, b) for a, b in p], [list(range(len(p)))[::-1]], "Glas", (rng.random(), 0.5, 0.5))
    t.sweep(p, [(0, y + 0.02), (0, y - 0.07), (0.1, y - 0.07), (0.1, y + 0.02)], "Zier")
    for s in (-1, 1):
        vs = [(x, y - 0.15, z + 2.5), (x + s * 0.95, y - 0.15, z + 1.15), (x + s * 0.95, y + 2.2, z + 1.15), (x, y + 2.2, z + 2.5)]
        vs += [(a, b, c - 0.1) for a, b, c in vs]
        fs = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5]]
        t.add(vs, orient(vs, fs, Vector((x, y + 1, z + 1.2))), "Kupfer", stein_farbe())
    vs = [(x - 0.8, y, z + 1.2), (x + 0.8, y, z + 1.2), (x, y, z + 2.4)]
    t.add(vs, [[0, 1, 2]], "Zier", stein_farbe())
    _stab(t, Vector((x, y - 0.1, z + 2.45)), Vector((x, y - 0.1, z + 3.1)), 0.03, "Kupfer")


def gedreht(t, a, off=(0, 0, 0)):
    r = Teil()
    r.mx = Matrix.Translation(off) @ Matrix.Rotation(a, 4, "Z")
    o = Teil()
    m = r.mx
    o.v = [tuple(m @ Vector(p)) for p in t.v]
    o.f, o.m, o.c, o.smooth = t.f, t.m, t.c, t.smooth
    return o


def helm(t, cx, cy, z0, h, r, segs=8, mat="Kupfer"):
    """Spitzhelm mit Falzen und Knauf."""
    rings = 12
    prof = []
    for i in range(rings + 1):
        k = i / rings
        prof.append((max(r * (1 - k) ** 1.08 * (1 + 0.14 * max(0, 0.12 - k) / 0.12), 0.05), z0 + h * k))
    t.lathe(prof, cx, cy, segs, mat, (0.5, 0.5, 0.5), smooth=False, phase=math.pi / segs)
    for s in range(segs):
        ang = math.pi / segs + 2 * math.pi * s / segs
        for a, b in zip(prof[:-1], prof[1:]):
            _stab(t, Vector((cx + a[0] * math.cos(ang), cy + a[0] * math.sin(ang), a[1])), Vector((cx + b[0] * math.cos(ang), cy + b[0] * math.sin(ang), b[1])), 0.06 * r / 3 + 0.02, mat)
        am = ang + math.pi / segs   # Falz in der Fläche
        f = math.cos(math.pi / segs)
        for a, b in zip(prof[:-3], prof[1:-2]):
            _stab(t, Vector((cx + a[0] * f * math.cos(am), cy + a[0] * f * math.sin(am), a[1])), Vector((cx + b[0] * f * math.cos(am), cy + b[0] * f * math.sin(am), b[1])), 0.025, mat)
    top = z0 + h
    t.lathe([(0.05, top - 0.2), (0.22, top), (0.05, top + 0.2), (0.035, top + 0.3), (0.03, top + 1.5), (0.005, top + 1.7)], cx, cy, 10, mat)


def turm():
    """Glockenturm: 9 m Seite, 34 m Schaft, Klangarkaden, Kupferhelm."""
    S, H = 9.0, 34.0
    t = Teil()
    seite = Teil()
    cuts = Teil()
    f1 = Teil()
    for z0, w, sp in ((6, 1.4, 8.4), (14, 1.4, 16.4)):
        cuts.join(fenster(f1, 0, z0, w, sp, 0, "Glas"))
    for x in (-1.75, 1.75):
        p = bogen(2.2, 29.0, 1.0, 12, 24.2, x)
        cuts.join(prisma(p, -0.6, 0.9))
        f1.sweep(p, profil(0.36, 0.22), "Zier", stones=3)
        f1.sweep(bogen(1.0, 28.6, 0.9, 8, 24.2, x - 0.55), [(-0.06, 0.5), (-0.06, 0.25), (0.06, 0.25), (0.06, 0.5)], "Zier")
        f1.sweep(bogen(1.0, 28.6, 0.9, 8, 24.2, x + 0.55), [(-0.06, 0.5), (-0.06, 0.25), (0.06, 0.25), (0.06, 0.5)], "Zier")
        for i in range(9):   # Schalllamellen
            z = 24.5 + i * 0.5
            vs = [(x - 1.1, 0.35, z), (x + 1.1, 0.35, z), (x + 1.1, 0.75, z + 0.3), (x - 1.1, 0.75, z + 0.3)]
            f1.add(vs + [(a, b, c - 0.05) for a, b, c in vs], [[0, 1, 2, 3], [7, 6, 5, 4], [4, 5, 1, 0]], "Holz", stein_farbe())
    seite.join(quader_wand(-S / 2, S / 2, 0, H).cut(cuts))
    seite.join(kern(-S / 2 + 0.02, S / 2 - 0.02, 0, H, 0.02, 0.95).cut(cuts))
    seite.join(f1)
    for z in (4.6, 12.4, 22.4, H - 0.2):
        gesims(seite, -S / 2 - 0.1, S / 2 + 0.1, z, 0, 0.45, 0.35)
    # Uhr: großer Ring mit Speichen und Leuchtfläche
    c = [(1.75 * math.cos(q), 20.0 + 1.75 * math.sin(q)) for q in [2 * math.pi * k / 36 for k in range(36)]]
    seite.sweep(c, [(-0.12, 0.1), (-0.12, -0.18), (0.0, -0.26), (0.14, -0.18), (0.14, 0.1)], "Zier", closed=True)
    seite.add([(x, -0.05, z) for x, z in c], [list(range(36))], "Glas", (0.9, 0.5, 0.5))
    for k in range(12):
        q = 2 * math.pi * k / 12
        _stab(seite, Vector((1.2 * math.cos(q), -0.09, 20 + 1.2 * math.sin(q))), Vector((1.58 * math.cos(q), -0.09, 20 + 1.58 * math.sin(q))), 0.045, "Eisen")
    for q, l in ((2.2, 0.95), (0.9, 1.4)):
        _stab(seite, Vector((0, -0.12, 20)), Vector((l * math.cos(q), -0.12, 20 + l * math.sin(q))), 0.05, "Eisen")
    for x in range(-4, 5):
        seite.box(x - 0.3, x + 0.3, -0.42, -0.1, H + 0.2, H + 1.4, "Stein", 0.03)
    for a in range(4):
        t.join(gedreht(verschoben(seite, 0, -S / 2, 0), a * math.pi / 2))
    for a in range(4):   # Eckstreben + Fialen
        e = Teil()
        for z0, z1, d in ((0, 13, 1.5), (13, 23, 1.1), (23, 33, 0.7)):
            for sx in (1,):
                e.join(verschoben(_pfeiler(S / 2 - 0.5, 1.1, z0, z1, d), 0, -S / 2, 0))
                platte_schraeg(e, S / 2 - 0.5, 1.2, z1, d, -S / 2)
                e.join(verschoben(_pfeiler(-S / 2 + 0.5, 1.1, z0, z1, d), 0, -S / 2, 0))
                platte_schraeg(e, -S / 2 + 0.5, 1.2, z1, d, -S / 2)
        fiale(e, S / 2 - 0.1, -S / 2 + 0.1, H + 0.2, 5.5, 1.1)
        t.join(gedreht(e, a * math.pi / 2))
    t.box(-S / 2, S / 2, -S / 2, S / 2, H - 0.3, H + 0.1, "Moertel", 0.01)
    helm(t, 0, 0, H + 0.1, 17, 4.7)
    return t


def verschoben(t, x, y, z):
    return gedreht(t, 0, (x, y, z))


def torhaus():
    """Torhaus: 15 m breit, 13 m hoch, 8 m tief, gestaffeltes Spitzbogenportal, zwei Türmchen."""
    W, H, T = 15.0, 12.5, 8.0
    t = Teil()
    p = bogen(5.6, 4.2, 0.85, 20, 0.0, 0)
    durch = prisma(p, -1.5, T + 1.5)
    for s in (0, 1):
        f = Teil()
        cuts = Teil()
        cuts.join(prisma(p, -1.5, 1.5))
        for x, g in ((-3.4, "Glas"), (0, "Glas"), (3.4, "GlasDunkel" if s else "Glas")):
            cuts.join(fenster(f, x, 9.1, 1.4, 10.6, 0, g))
        f.join(quader_wand(-W / 2, W / 2, 0, H).cut(cuts))
        for i, (dw, dy) in enumerate(((0.0, 0.05), (0.42, -0.05), (0.84, -0.16))):   # gestaffelte Archivolten
            q = bogen(5.6 + 2 * dw, 4.2, 0.85, 20, 0.0, 0)
            f.sweep(q, profil(0.44, 0.3, dy), "Zier", stones=2)
        gesims(f, -W / 2, W / 2, 8.3, 0, 0.35, 0.25)
        gesims(f, -W / 2, W / 2, H - 0.1, 0, 0.5, 0.45)
        for i in range(8):
            x = -W / 2 + 0.95 + i * (W - 1.9) / 7
            f.box(x - 0.55, x + 0.55, -0.42, 0.05, H + 0.4, H + 1.7, "Stein", 0.035)
            f.box(x - 0.62, x + 0.62, -0.48, 0.1, H + 1.7, H + 1.88, "Zier", 0.03)
        # Wappen über dem Bogen: Notenring mit Rune
        c = [(0.62 * math.cos(q), 9.0 - 1.05 + 0.0 + 0.62 * math.sin(q)) for q in [2 * math.pi * k / 28 for k in range(28)]]
        if s == 0:
            f.sweep(c, [(-0.07, 0.05), (-0.07, -0.3), (0.07, -0.3), (0.07, 0.05)], "Kupfer", closed=True)
        t.join(gedreht(f, math.pi * s, (0, T * s, 0)))
    k = Teil()
    k.box(-W / 2 + 0.05, W / 2 - 0.05, 0.02, T - 0.02, 0.0, H + 0.3, "Stein", 0.002, (0.4, 0.4, 0.5))
    t.join(k.cut(durch))
    for y in (1.5, 4.0, 6.5):   # Gurtbögen im Durchgang
        t.sweep(p, [(0.05, y + 0.3), (-0.22, y + 0.2), (-0.22, y - 0.2), (0.05, y - 0.3)], "Zier", stones=2)
    for s in (-1, 1):   # offene Torflügel
        d = Teil()
        for i in range(10):
            d.box(i * 0.27 + 0.004, (i + 1) * 0.27 - 0.004, 0, 0.12, 0.08, 4.4 + 2.2 * math.sin(math.pi / 2 * (i + 1) / 10), "Holz", 0.015)
        for z in (0.7, 2.3, 3.9):
            d.box(0, 2.6, -0.03, 0.15, z, z + 0.16, "Eisen", 0.02)
            for i in range(9):
                d.lathe([(0.04, 0), (0.03, 0.03), (0.005, 0.045)], 0, 0, 6, "Eisen") if False else d.box(0.15 + i * 0.27 - 0.03, 0.15 + i * 0.27 + 0.03, -0.055, 0, z + 0.05, z + 0.11, "Eisen", 0.02)
        g = Teil()
        m = Matrix.Translation((s * 2.72, 2.2, 0)) @ Matrix.Rotation(math.radians(84 if s < 0 else 96), 4, "Z")
        g.v = [tuple(m @ Vector(q)) for q in d.v]
        g.f, g.m, g.c, g.smooth = d.f, d.m, d.c, d.smooth
        t.join(g)
    for sx in (-1, 1):   # achteckige Ecktürmchen
        for sy in (0, 1):
            cx, cy = sx * W / 2, sy * T
            r = 1.75
            top = 17.5 if sy == 0 else 15.0
            z = 0.0
            while z < top:
                h = 0.42 * rng.uniform(0.85, 1.15)
                for e in range(8):
                    a0 = math.pi / 8 + e * math.pi / 4
                    b0 = a0 + math.pi / 4
                    o = rng.uniform(-0.012, 0.012)
                    pts = [(cx + (r + o) * math.cos(a), cy + (r + o) * math.sin(a)) for a in (a0 + 0.006, b0 - 0.006)]
                    q = [(cx + (r - 0.3) * math.cos(a), cy + (r - 0.3) * math.sin(a)) for a in (b0, a0)]
                    loop = pts + q
                    vs = [(x, y, z + 0.006) for x, y in loop] + [(x, y, z + h - 0.006) for x, y in loop]
                    fs = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
                    cc = sum((Vector(v) for v in vs), Vector()) / 8
                    t.add(vs, orient(vs, fs, cc), "Stein", stein_farbe())
                z += h
            t.lathe([(r - 0.05, 0), (r - 0.05, z)], cx, cy, 8, "Moertel", (0.35, 0.4, 0.5), False, math.pi / 8)
            for zz in (0.0, 8.3, z - 0.2):
                t.lathe([(r + 0.02, zz), (r + 0.22, zz + 0.1), (r + 0.3, zz + 0.28), (r + 0.12, zz + 0.45), (r, zz + 0.5)], cx, cy, 8, "Zier", None, False, math.pi / 8)
            for e in range(8):
                a = e * math.pi / 4
                wx, wy = cx + r * 0.925 * math.cos(a), cy + r * 0.925 * math.sin(a)
                m = Teil()
                b = bogen(0.5, z - 1.6, 1.0, 6, z - 3.2, 0)
                m.add([(x, -0.03, zz) for x, zz in b], [list(range(len(b)))[::-1]], "Glas" if e % 2 else "GlasDunkel", (rng.random(), .5, .5))
                m.sweep(b, [(0, 0.05), (0, -0.08), (0.1, -0.08), (0.1, 0.05)], "Zier")
                t.join(gedreht(m, a + math.pi / 2, (wx, wy, 0)))
            helm(t, cx, cy, z + 0.25, 6.5 if sy == 0 else 5.0, r + 0.3)
    return t


def mauer():
    """Ringmauer-Joch, 5 m breit, 7 m hoch, beidseitig."""
    t = Teil()
    w2 = JOCH / 2
    for s in (0, 1):
        f = Teil()
        f.join(quader_wand(-w2, w2, 0, 7))
        gesims(f, -w2, w2, 0.75, 0, 0.25, 0.14)
        gesims(f, -w2, w2, 6.9, 0, 0.35, 0.3)
        b = bogen(3.0, 3.6, 0.8, 12, 1.0, 0)
        f.sweep(b, profil(0.34, 0.16), "Zier", stones=3)
        f.join(_pfeiler(-w2, 0.85, 0, 5.4, 0.7))
        platte_schraeg(f, -w2, 0.95, 5.4, 0.7)
        t.join(gedreht(f, math.pi * s, (0, 1.6 * s, 0)))
    t.box(-w2, w2, 0.02, 1.58, 0, 7.25, "Moertel", 0.002)
    for i in range(3):
        x = -w2 + 0.83 + i * 1.667
        t.box(x - 0.5, x + 0.5, -0.28, 0.2, 7.2, 8.3, "Stein", 0.035)
        t.box(x - 0.56, x + 0.56, -0.34, 0.26, 8.3, 8.45, "Zier", 0.03)
    return t


def brunnen():
    t = Teil()
    ph = math.pi / 8

    def ring8(r0, r1, z0, z1, n, mat="Zier", b=0.03):
        for e in range(8):
            for i in range(n):
                a0, a1 = ph + e * math.pi / 4, ph + (e + 1) * math.pi / 4

                def pt(r, k):
                    p, q = Vector((r * math.cos(a0), r * math.sin(a0))), Vector((r * math.cos(a1), r * math.sin(a1)))
                    return p.lerp(q, k)
                k0, k1 = i / n + 0.003, (i + 1) / n - 0.003
                o = [pt(r1, k0), pt(r1, k1), pt(r0, k1), pt(r0, k0)]
                oi = [pt(r1 - b, k0 + 0.01), pt(r1 - b, k1 - 0.01), pt(r0 + b, k1 - 0.01), pt(r0 + b, k0 + 0.01)]
                vs = [(p.x, p.y, z0) for p in o] + [(p.x, p.y, z1 - b) for p in o] + [(p.x, p.y, z1) for p in oi]
                fs = [[8, 9, 10, 11]] + [[a, (a + 1) % 4, 4 + (a + 1) % 4, 4 + a] for a in range(4)] + [[4 + a, 4 + (a + 1) % 4, 8 + (a + 1) % 4, 8 + a] for a in range(4)]
                cc = sum((Vector(v) for v in vs), Vector()) / 12
                t.add(vs, orient(vs, fs, cc), mat, stein_farbe())
    ring8(2.5, 5.0, 0.0, 0.17, 3)
    ring8(2.5, 4.4, 0.17, 0.34, 3)
    ring8(3.15, 3.7, 0.34, 1.15, 2)
    ring8(3.05, 3.9, 1.15, 1.34, 2, b=0.06)
    t.lathe([(3.2, 0.35), (3.2, 0.36)], 0, 0, 8, "Zier", (0.2, 0.4, 0.5), False, ph)
    t.lathe([(3.16, 1.0), (3.16, 1.02)], 0, 0, 8, "Wasser", (0.5, 0.5, 0.5), False, ph)
    for e in range(8):   # Blendbögen am Becken
        a = e * math.pi / 4
        m = Teil()
        for x in (-0.68, 0.68):
            m.sweep(bogen(0.8, 0.5, 0.75, 8, 0.4, x), [(0, 0.05), (0, -0.05), (0.09, -0.07), (0.09, 0.05)], "Zier")
        t.join(gedreht(m, a + math.pi / 2, (3.7 * math.cos(ph) * math.cos(a), 3.7 * math.cos(ph) * math.sin(a), 0)))
        b = ph + a
        t.lathe([(0.2, 0.34), (0.2, 0.5), (0.13, 0.56), (0.13, 1.0), (0.2, 1.1), (0.24, 1.15), (0.24, 1.36), (0.21, 1.4), (0.21, 1.43), (0.15, 1.46), (0.12, 1.5), (0.13, 1.53), (0.17, 1.56), (0.19, 1.61), (0.193, 1.66), (0.18, 1.72), (0.145, 1.775), (0.1, 1.81), (0.07, 1.83), (0.075, 1.85), (0.05, 1.9), (0.012, 1.98)], 3.62 * math.cos(b), 3.62 * math.sin(b), 32, "Zier")
    t.lathe([(0.8, 0.35), (0.8, 0.9), (0.55, 1.05), (0.42, 1.2), (0.34, 1.7), (0.4, 2.0), (0.55, 2.1), (0.36, 2.2), (0.4, 2.4), (0.7, 2.56), (0.95, 2.69), (1.2, 2.82), (1.38, 2.94), (1.46, 3.02), (1.46, 3.05), (1.51, 3.06), (1.51, 3.12), (1.49, 3.14), (1.36, 3.14), (1.25, 3.04), (0.3, 2.95)], 0, 0, 64, "Zier")
    t.lathe([(1.32, 3.09), (1.32, 3.1)], 0, 0, 32, "Wasser", (0.5, 0.5, 0.5))
    t.lathe([(0.34, 2.9), (0.3, 3.3), (0.2, 3.45), (0.17, 3.9), (0.26, 4.02), (0.34, 4.1), (0.3, 4.2), (0.12, 4.28)], 0, 0, 20, "Zier")
    # Schwebender Runenkristall in zwei Bronzeringen
    t.lathe([(0.01, 4.45), (0.2, 4.95), (0.24, 5.1), (0.01, 5.95)], 0, 0, 6, "Rune", (1, 1, 1), False, cap=False)
    for a, r in ((0.35, 0.62), (-0.9, 0.74)):
        m = Teil()
        ring = [(r * math.cos(q), r * math.sin(q)) for q in [2 * math.pi * k / 40 for k in range(40)]]
        m.sweep(ring, [(-0.025, 0.035), (-0.025, -0.035), (0.025, -0.035), (0.025, 0.035)], "Kupfer", closed=True)
        g = Teil()
        mx = Matrix.Translation((0, 0, 5.1)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(a * 0.6, 4, "X")
        g.v = [tuple(mx @ Vector(q)) for q in m.v]
        g.f, g.m, g.c, g.smooth = m.f, m.m, m.c, m.smooth
        t.join(g)
    # Wasserstrahlen aus der oberen Schale
    for e in range(8):
        a = e * math.pi / 4 + ph
        wasserstrahl(t, lambda k: Vector(((1.38 + 0.62 * k) * math.cos(a), (1.38 + 0.62 * k) * math.sin(a), 3.13 + 0.22 * k - 2.35 * k * k)), 0.026, 0.05, 1.03)
    return t


def laterne():
    t = Teil()
    t.lathe([(0.24, 0), (0.24, 0.12), (0.15, 0.2), (0.12, 0.5), (0.07, 0.6), (0.05, 0.8), (0.045, 2.5), (0.08, 2.55), (0.05, 2.62), (0.15, 2.8), (0.17, 2.84)], 0, 0, 10, "Eisen")
    _lampe(t, 2.84)
    return t


def haengelampe():
    t = Teil()
    _stab(t, Vector((0, 0, 0.75)), Vector((0, 0, 2.4)), 0.012, "Eisen")
    _lampe(t, 0.0)
    return t


def _lampe(t, z):
    for e in range(6):
        a = e * math.pi / 3
        _stab(t, Vector((0.15 * math.cos(a), 0.15 * math.sin(a), z)), Vector((0.21 * math.cos(a), 0.21 * math.sin(a), z + 0.45)), 0.014, "Eisen")
    t.lathe([(0.17, z - 0.03), (0.17, z + 0.02)], 0, 0, 6, "Eisen", smooth=False)
    t.lathe([(0.26, z + 0.45), (0.24, z + 0.5), (0.1, z + 0.64), (0.05, z + 0.66), (0.05, z + 0.72), (0.01, z + 0.82)], 0, 0, 6, "Eisen", smooth=False)
    t.lathe([(0.03, z + 0.02), (0.045, z + 0.1), (0.045, z + 0.2), (0.05, z + 0.24), (0.03, z + 0.32), (0.005, z + 0.38)], 0, 0, 8, "Glas", (1, 1, 1))


def pflaster(seed):
    """4 x 4 m Steinplatten, randlos kachelbar in Reihen."""
    global rng
    rng = random.Random(seed)
    t = Teil()
    y = 0.0
    while y < 3.98:
        h = rng.uniform(0.34, 0.6)
        if 4 - y - h < 0.3:
            h = 4 - y
        x = 0.0
        while x < 3.98:
            l = rng.uniform(0.4, 0.95)
            if 4 - x - l < 0.32:
                l = 4 - x
            g = rng.uniform(0.006, 0.014)
            dz = rng.gauss(0, 0.007)
            t.box(x + g, x + l - g, y + g, y + h - g, -0.12, dz, "Pflaster", rng.uniform(0.014, 0.03), jitter=0.006)
            x += l
        y += h
    platte(t, [(0, 0, -0.022), (4, 0, -0.022), (4, 4, -0.022), (0, 4, -0.022)], "Erde")
    return t


def platz():
    """Runder Platz um den Brunnen: Steinringe bis 9 m Radius, zwei Zierbänder."""
    t = Teil()
    r = 4.2
    i = 0
    while r < 9.0:
        d = 0.3 if i % 4 == 3 else rng.uniform(0.42, 0.55)
        n = int(2 * math.pi * r / (0.32 if i % 4 == 3 else 0.62))
        off = rng.random()
        for k in range(n):
            a0, a1 = 2 * math.pi * (k + off) / n, 2 * math.pi * (k + 1 + off) / n
            g = 0.009 / r
            z = rng.gauss(0.004, 0.006)
            b = 0.02
            o = [(r + 0.009, a0 + g), (r + d - 0.009, a0 + g), (r + d - 0.009, a1 - g), (r + 0.009, a1 - g)]
            oi = [(r + 0.009 + b, a0 + g + b / r), (r + d - 0.009 - b, a0 + g + b / r), (r + d - 0.009 - b, a1 - g - b / r), (r + 0.009 + b, a1 - g - b / r)]
            P = lambda q, zz: (q[0] * math.cos(q[1]), q[0] * math.sin(q[1]), zz)
            vs = [P(q, -0.1) for q in o] + [P(q, z - b) for q in o] + [P(q, z) for q in oi]
            fs = [[8, 9, 10, 11]] + [[a, (a + 1) % 4, 4 + (a + 1) % 4, 4 + a] for a in range(4)] + [[4 + a, 4 + (a + 1) % 4, 8 + (a + 1) % 4, 8 + a] for a in range(4)]
            c = stein_farbe()
            if i % 4 == 3:
                c = (0.2, 0.2, c[2])
            t.add(vs, orient(vs, fs, sum((Vector(v) for v in vs), Vector()) / 12), "Pflaster", c)
        r += d
        i += 1
    t.lathe([(9.05, -0.03), (9.05, -0.02)], 0, 0, 64, "Erde", (0.4, 0.4, 0.5), False)
    return t


def bordstein():
    """2 m Einfassung der Beete."""
    t = Teil()
    x = -1.0
    while x < 0.98:
        l = rng.uniform(0.5, 0.8)
        if 1 - x - l < 0.35:
            l = 1 - x
        t.box(x + 0.005, x + l - 0.005, -0.11, 0.11, -0.1, 0.2 + rng.uniform(-0.008, 0.008), "Zier", 0.035, jitter=0.006)
        x += l
    return t


def gras(seed, n=5200, hoch=0.13):
    """2 x 2 m Rasenstück aus einzelnen gebogenen Halmen."""
    r = random.Random(seed)
    t = Teil()
    for _ in range(n):
        x, y = r.uniform(-1.05, 1.05), r.uniform(-1.05, 1.05)
        k = 0.7 + 0.6 * (noise.noise(Vector((x * 1.7, y * 1.7, seed))) + 0.5)
        h = hoch * r.uniform(0.55, 1.35) * k
        a = r.uniform(0, 2 * math.pi)
        w = r.uniform(0.0028, 0.0055)
        lean = r.uniform(0.15, 0.75) * h
        dx, dy = math.cos(a), math.sin(a)
        sx, sy = -dy * w, dx * w
        c = (r.random(), r.random(), 0)
        cu, co = (c[0], c[1], 0.0), (c[0], c[1], 1.0)
        m = (x + dx * lean * 0.35, y + dy * lean * 0.35, h * 0.6)
        vs = [(x - sx, y - sy, -0.01), (x + sx, y + sy, -0.01), (m[0] + sx * 0.8, m[1] + sy * 0.8, m[2]), (m[0] - sx * 0.8, m[1] - sy * 0.8, m[2]), (x + dx * lean, y + dy * lean, h)]
        mid = (c[0], c[1], 0.6)
        t.add(vs, [[0, 1, 2, 3]], "Gras", (cu, cu, mid, mid))
        t.add([vs[3], vs[2], vs[4]], [[0, 1, 2]], "Gras", (mid, mid, co))
    return t


def _blatt(t, p, n, up, s, mat, r, form, kr=0.25):
    """Einzelnes Blatt mit Mittelfalte. form = [(quer, längs)] rechte Hälfte."""
    n = n.normalized()
    side = up.cross(n).normalized()
    lng = n.cross(side).normalized()
    pts_r = [p + side * (a * s) + lng * (b * s) + n * (kr * s * (a + 0.4 * b * b)) for a, b in form]
    pts_l = [p - side * (a * s) + lng * (b * s) + n * (kr * s * (a + 0.4 * b * b)) for a, b in form]
    mid0, mid1 = p, p + lng * (form[-1][1] * s) + n * (kr * s * 0.4)
    c = (r.random(), r.random(), r.random())
    k = len(form)
    vs = [mid0] + pts_r[:-1] + [mid1]
    t.add([tuple(v) for v in vs], [list(range(len(vs)))], mat, c)
    vs = [mid0] + pts_l[:-1] + [mid1]
    t.add([tuple(v) for v in vs], [list(range(len(vs)))[::-1]], mat, c)


EFEU = [(0.28, -0.12), (0.55, 0.12), (0.3, 0.38), (0.34, 0.62), (0.0, 1.0)]
BUCHE = [(0.2, 0.12), (0.36, 0.4), (0.3, 0.7), (0.0, 1.0)]


def efeu(seed, breit=4.5, hoch=6.5, ranken=34):
    """Efeu-Teppich an einer Wand (Wand bei y=0, Blätter zeigen nach -Y)."""
    r = random.Random(seed)
    t = Teil()
    for _ in range(ranken):
        x = r.gauss(0, breit * 0.2)
        z = 0.0
        ziel = hoch * r.uniform(0.35, 1.0) * max(0.35, 1 - abs(x) / breit)
        vx = r.uniform(-0.25, 0.25)
        prev = Vector((x, -0.03, 0))
        while z < ziel:
            vx = vx * 0.85 + r.gauss(0, 0.16)
            x += vx * 0.14
            z += 0.13
            p = Vector((x, -0.03 - 0.02 * r.random(), z))
            _stab(t, prev, p, 0.009 * (1.3 - z / hoch), "Holz")
            prev = p
            dicht = 5 if z < ziel * 0.75 else 3
            for _ in range(dicht):
                q = p + Vector((r.gauss(0, 0.13), -r.uniform(0.02, 0.16), r.gauss(0, 0.1)))
                nn = Vector((r.gauss(0, 0.45), -1, r.uniform(0.0, 0.8)))
                up = Vector((r.gauss(0, 0.5), 0, -1))
                _blatt(t, q, nn, up, r.uniform(0.06, 0.125), "Efeu", r, EFEU, 0.15)
    return t


def laub(seed, n=170, flaeche=1.6):
    """Heruntergefallene Buchenblätter, 3 m Fleck."""
    r = random.Random(seed)
    t = Teil()
    for _ in range(n):
        a, d = r.uniform(0, 2 * math.pi), flaeche * math.sqrt(r.random()) * r.uniform(0.5, 1.1)
        nn = Vector((r.gauss(0, 0.35), r.gauss(0, 0.35), 1))
        up = Vector((r.gauss(0, 1), r.gauss(0, 1), 0.01))
        _blatt(t, Vector((d * math.cos(a), d * math.sin(a), r.uniform(0.012, 0.035))), nn, up, r.uniform(0.06, 0.11), "Laub", r, BUCHE, r.uniform(-0.25, 0.5))
    return t


def regen(n=850, breit=8.0, hoch=10.0):
    """Regenzelle: dünne Striche, das Material lässt sie endlos fallen (Eckenfarbe R = Starthöhe)."""
    r = random.Random(5)
    t = Teil()
    for _ in range(n):
        x, y, k = r.uniform(-breit / 2, breit / 2), r.uniform(-breit / 2, breit / 2), r.random()
        w, l, a = r.uniform(0.002, 0.004), r.uniform(0.3, 0.65), r.uniform(0, math.pi)
        dx, dy, z = w * math.cos(a), w * math.sin(a), k * hoch
        t.add([(x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + l), (x - dx, y - dy, z + l)], [[0, 1, 2, 3]], "Regen", (k, r.random(), 0))
        t.add([(x - dy, y + dx, z), (x + dy, y - dx, z), (x + dy, y - dx, z + l), (x - dy, y + dx, z + l)], [[0, 1, 2, 3]], "Regen", (k, r.random(), 0))
    return t


def waldhoehe(x, y):
    """Geländehöhe (m), x = Abstand vom Tor, y quer; Weg in der Mitte bleibt flach, hinten Hügel."""
    weg = min(abs(y - 6 * math.sin(x * 0.035)) / 9.0, 1.0)
    n = noise.fractal(Vector((x * 0.045, y * 0.045, 3.1)), 1.0, 2.0, 5) * 1.6
    f = noise.fractal(Vector((x * 0.35, y * 0.35, 9.0)), 1.0, 2.0, 4) * 0.14
    fern = max(0.0, (x - 45) / 60.0) ** 1.5 * 13 + max(0.0, (abs(y) - 35) / 40.0) ** 1.4 * 9
    nah = min(max((x - 1.0) / 8.0, 0), 1)
    return (n * weg * weg + fern * max(0.35 + 0.65 * weg, min((x - 70) / 50.0, 1.0))) * nah + f * (0.25 + 0.75 * weg) * nah - 0.06


def waldboden():
    t = Teil()
    x0, x1, y0, y1, st = 0.0, 150.0, -95.0, 95.0, 0.5
    nx, ny = int((x1 - x0) / st), int((y1 - y0) / st)
    vs = [(x0 + i * st, y0 + j * st, waldhoehe(x0 + i * st, y0 + j * st)) for i in range(nx + 1) for j in range(ny + 1)]
    fs = [[i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1] for i in range(nx) for j in range(ny)]
    weg = lambda p: min(max(1.25 - abs(p[1] - 6 * math.sin(p[0] * 0.035)) / 2.6, 0.0), 1.0)
    t.add(vs, fs, "Erde", (0.5, 0.5, 0.5), smooth=True)
    t.c = [tuple((0.5, weg(vs[i]), 0.0) for i in f) for f in fs]
    with open(os.path.join(OUT, "waldhoehe.json"), "w") as f:   # für build_akademie.py; Y zeigt in Unreal andersherum
        json.dump({"schritt": 1.0, "y0": -95.0, "nx": 151, "ny": 191,
                   "h": [round(waldhoehe(float(i), 95.0 - j), 3) for i in range(151) for j in range(191)]}, f)
    return t


def beet():
    """Rasenbeet im ersten Viertel (Maße wie Benchmark_Hof.json, beete), zum Platz hin rund ausgeschnitten."""
    x0, x1, y0, y1, r = 6.2, 30.0, 4.2, 20.0, 10.8
    t = Teil()
    n, m = 60, 40
    P = []
    for i in range(n + 1):
        for j in range(m + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / m
            d = math.hypot(x, y)
            if d < r:
                x, y = x * r / d, y * r / d
            P.append((x, -y, 0.085 + 0.02 * noise.noise(Vector((x * 0.4, y * 0.4, 1)))))
    fs = [[i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j] for i in range(n) for j in range(m)]
    t.add(P, fs, "Erde", (0.5, 0.0, 0.0), smooth=True)
    return t


# ----- Kampf-Requisiten (bewegen sich, darum eigene Materialien "Ding…" ohne Weltbezug) -----

def _ton(s=0.35):
    return (0.5 + rng.uniform(-s, s), 0.5 + rng.uniform(-s, s), rng.random())


def kampfschild():
    """Turmschild, 0,95 x 1,5 m, gewölbt; Mitte bei 0, Außenseite zeigt nach -Y."""
    t = Teil()
    halb, oben, unten = 0.475, 0.62, -0.86

    def breite(z):
        if z > 0.05:
            return halb * (1 - 0.10 * ((z - 0.05) / (oben - 0.05)) ** 2)
        return halb * max(0.0, 1 - ((0.05 - z) / (0.05 - unten)) ** 2.1) ** 0.72

    def kante(x):
        return oben + 0.075 * (1 - abs(x) / halb) ** 1.4   # oben leicht spitz

    def punkt(x, z, d):
        a = x * 1.5
        return (math.sin(a) / 1.5, 0.30 * (1 - math.cos(a)) * 2.2 - d, z)

    n = 8   # Bretter
    for i in range(n):
        x0, x1 = -halb + 2 * halb * i / n + 0.003, -halb + 2 * halb * (i + 1) / n - 0.003
        c, rz = _ton(0.4), 30
        vs, fs = [], []
        for k in range(rz + 1):
            q = k / rz
            for x in (x0, (x0 + x1) / 2, x1):
                z = unten + (kante(x) - unten) * q
                b = breite(min(z, oben))
                xx = max(-b, min(b, x))
                for d in (0.022, -0.012):
                    vs.append(punkt(xx, z, d))
        for k in range(rz):
            a, b = k * 6, (k + 1) * 6
            fs += [[a, a + 2, b + 2, b], [a + 2, a + 4, b + 4, b + 2], [a + 3, a + 1, b + 1, b + 3], [a + 5, a + 3, b + 3, b + 5],
                   [a + 1, a, b, b + 1], [a + 4, a + 5, b + 5, b + 4]]
        t.add(vs, fs, "DingHolz", c)
    # Eisenrand
    rand = [(x, kante(x)) for x in [-breite(oben) + 2 * breite(oben) * i / 14 for i in range(15)]]
    zs = [oben - (oben - unten) * (i / 34) for i in range(1, 35)]
    rand += [(breite(z), z) for z in zs[:-1]] + [(0.0, unten - 0.02)] + [(-breite(z), z) for z in reversed(zs[:-1])]
    m = len(rand)
    prof = [(-0.032, 0.040), (0.014, 0.040), (0.024, 0.026), (0.024, -0.016), (0.012, -0.028), (-0.032, -0.028)]
    vs, fs = [], []
    for i, (x, z) in enumerate(rand):
        ax, az = rand[i - 1]
        bx, bz = rand[(i + 1) % m]
        d = Vector((bx - ax, bz - az)).normalized()
        nx, nz = -d.y, d.x   # außen: Weg läuft im Uhrzeigersinn
        for u, dd in prof:
            vs.append(punkt(x + nx * u, z + nz * u, dd))
    k = len(prof)
    for i in range(m):
        for q in range(k):
            fs.append([i * k + q, i * k + (q + 1) % k, ((i + 1) % m) * k + (q + 1) % k, ((i + 1) % m) * k + q])
    t.add(vs, fs, "DingEisen", (0.5, 0.3, 0.2))
    # Querbänder mit Nieten, Längsrippe
    for z in (0.40, -0.28):
        b = breite(z) - 0.02
        vs, fs = [], []
        for i in range(17):
            x = -b + 2 * b * i / 16
            vs += [punkt(x, z - 0.04, 0.024), punkt(x, z - 0.032, 0.036), punkt(x, z + 0.032, 0.036), punkt(x, z + 0.04, 0.024)]
        for i in range(16):
            for q in range(3):
                fs.append([i * 4 + q, (i + 1) * 4 + q, (i + 1) * 4 + q + 1, i * 4 + q + 1])
        t.add(vs, fs, "DingEisen", (0.55, 0.3, 0.4))
        for i in range(9):
            x = -b + 0.04 + (2 * b - 0.08) * i / 8
            px, py, pz = punkt(x, z, 0.036)
            _kuppel(t, px, py, pz, 0.014, "DingGold")
    # Buckel: Ring, Kuppel, Runenstern
    px, py, pz = punkt(0, 0.06, 0.02)
    ring = [(0.215, 0.0), (0.215, 0.02), (0.20, 0.034), (0.165, 0.034), (0.155, 0.018)]
    _scheibe(t, px, py, pz, ring, 40, "DingGold")
    _scheibe(t, px, py, pz, [(0.155, 0.014), (0.12, 0.02), (0.0, 0.022)], 40, "Rune")
    _scheibe(t, px, py, pz, [(0.085, 0.0), (0.085, 0.045), (0.06, 0.075), (0.03, 0.092), (0.0, 0.097)], 28, "DingEisen", glatt=True)
    for i in range(8):   # Strahlen über der Rune
        a = 2 * math.pi * i / 8
        c0, s0 = math.cos(a), math.sin(a)
        L, w = (0.165, 0.012)
        pts = [(c0 * 0.08 - s0 * w, 0.03, s0 * 0.08 + c0 * w), (c0 * L, 0.028, s0 * L), (c0 * 0.08 + s0 * w, 0.03, s0 * 0.08 - c0 * w), (c0 * 0.08, 0.045, s0 * 0.08)]
        t.add([(px + a_, py - d, pz + b_) for a_, d, b_ in pts], [[3, 1, 0], [2, 1, 3]], "DingGold")
    return t


def _kuppel(t, x, y, z, r, mat):
    _scheibe(t, x, y, z, [(r, 0.0), (r * 0.8, r * 0.55), (0.0, r * 0.8)], 8, mat, glatt=True)


def _scheibe(t, x, y, z, prof, segs, mat, glatt=False):
    """Drehkörper um die Y-Achse, zeigt nach -Y. prof = [(Radius, Höhe)] von außen nach innen."""
    vs = [(x + r * math.cos(2 * math.pi * s / segs), y - h, z + r * math.sin(2 * math.pi * s / segs)) for r, h in prof for s in range(segs)]
    fs = [[a * segs + s, a * segs + (s + 1) % segs, (a + 1) * segs + (s + 1) % segs, (a + 1) * segs + s] for a in range(len(prof) - 1) for s in range(segs)]
    t.add(vs, fs, mat, (0.5, 0.4, 0.3), glatt)


def fass():
    """Eichenfass, 0,62 x 0,9 m, Mitte bei 0."""
    t = Teil()
    n, h = 16, 0.45
    prof = [(-h, 0.245), (-h * 0.6, 0.295), (0.0, 0.312), (h * 0.6, 0.295), (h, 0.245)]
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n + 0.012, 2 * math.pi * (i + 1) / n - 0.012
        j = rng.uniform(-0.004, 0.004)
        vs, fs = [], []
        for z, r in prof:
            for a in (a0, (a0 + a1) / 2, a1):
                vs.append((math.cos(a) * (r + j), math.sin(a) * (r + j), z))
            for a in (a1, a0):
                vs.append((math.cos(a) * (r - 0.03), math.sin(a) * (r - 0.03), z))
        for k in range(len(prof) - 1):
            for q in range(5):
                fs.append([k * 5 + q, k * 5 + (q + 1) % 5, (k + 1) * 5 + (q + 1) % 5, (k + 1) * 5 + q])
        fs += [[4, 3, 2, 1, 0], [20, 21, 22, 23, 24]]
        t.add(vs, fs, "DingHolz", _ton())
    for z in (-0.36, -0.17, 0.17, 0.36):
        r = 0.312 - 0.33 * abs(z) ** 2 * 1.0 + 0.004
        t.lathe([(r - 0.012, z - 0.026), (r + 0.006, z - 0.024), (r + 0.006, z + 0.024), (r - 0.012, z + 0.026)], 0, 0, 40, "DingEisen", (0.5, 0.3, 0.3), cap=False)
    for s in (-1, 1):
        for i in range(5):
            y0, y1 = -0.23 + 0.092 * i + 0.002, -0.23 + 0.092 * (i + 1) - 0.002
            b = math.sqrt(max(0.0, 0.232 ** 2 - max(abs(y0), abs(y1)) ** 2)) + 0.012
            t.box(-b, b, y0, y1, s * 0.405 - 0.012, s * 0.405 + 0.012, "DingHolz", 0.003, _ton())
    return t


def kiste():
    """Beschlagene Kiste, 0,72 m, Mitte bei 0."""
    t = Teil()
    h = 0.36
    for ax in range(3):
        for s in (-1, 1):
            u, w = [a for a in range(3) if a != ax]
            for i in range(5):   # Bretter
                lo, hi = [0] * 3, [0] * 3
                lo[ax], hi[ax] = sorted((s * (h - 0.045), s * (h - 0.018)))
                lo[u], hi[u] = -h + 0.03, h - 0.03
                lo[w], hi[w] = -h + 0.144 * i + 0.002, -h + 0.144 * (i + 1) - 0.002
                t.box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], "DingHolz", 0.004, _ton(0.4), 0.0015)
    for ax in range(3):   # Rahmenbalken an allen 12 Kanten
        u, w = [a for a in range(3) if a != ax]
        for a in (-1, 1):
            for b in (-1, 1):
                lo, hi = [0] * 3, [0] * 3
                lo[ax], hi[ax] = -h + (0.0 if ax == 2 else 0.082), h - (0.0 if ax == 2 else 0.082)
                lo[u], hi[u] = sorted((a * h, a * (h - 0.08)))
                lo[w], hi[w] = sorted((b * h, b * (h - 0.08)))
                t.box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], "DingHolz", 0.007, (0.35 + rng.uniform(-0.1, 0.1), 0.5, rng.random()))
    for a in (-1, 1):   # Eckbeschläge
        for b in (-1, 1):
            for c in (-1, 1):
                e = h + 0.006
                xs, ys, zs = sorted((a * e, a * (h - 0.11))), sorted((b * e, b * (h - 0.11))), sorted((c * e, c * (h - 0.11)))
                t.box(*xs, *ys, *zs, "DingEisen", 0.012, (0.5, 0.3, 0.3))
    return t


def puppe():
    """Übungspuppe, 1,85 m: Pfahl auf Kreuzfuß, Strohsack-Körper, Querholz, Zielscheibe vorn (-Y)."""
    t = Teil()
    for dx, dy in ((0.42, 0.07), (0.07, 0.42)):
        t.box(-dx, dx, -dy, dy, 0.0, 0.10, "DingHolz", 0.012, _ton())
    t.box(-0.055, 0.055, -0.055, 0.055, 0.08, 1.56, "DingHolz", 0.012, _ton())
    for a in range(4):   # Streben
        c, s = round(math.cos(a * math.pi / 2)), round(math.sin(a * math.pi / 2))
        _stab(t, Vector((c * 0.34, s * 0.34, 0.09)), Vector((c * 0.03, s * 0.03, 0.46)), 0.026, "DingHolz")
    _stab(t, Vector((-0.56, 0, 1.31)), Vector((0.56, 0, 1.31)), 0.04, "DingHolz")

    def sack(prof, cy, qx, qy, segs=28):
        vs, fs = [], []
        for r, z in prof:
            for s in range(segs):
                a = 2 * math.pi * s / segs
                k = 1 + 0.05 * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, z * 6)))
                vs.append((r * k * qx * math.cos(a), cy + r * k * qy * math.sin(a), z))
        for a in range(len(prof) - 1):
            for s in range(segs):
                fs.append([a * segs + s, a * segs + (s + 1) % segs, (a + 1) * segs + (s + 1) % segs, (a + 1) * segs + s])
        t.add(vs, fs, "DingStoff", (0.5, 0.5, 0.5), True)

    sack([(0.05, 0.66), (0.17, 0.69), (0.20, 0.80), (0.185, 0.95), (0.215, 1.10), (0.245, 1.26), (0.21, 1.37), (0.09, 1.43), (0.06, 1.46)], 0, 1.08, 0.78)
    sack([(0.05, 1.46), (0.10, 1.50), (0.135, 1.58), (0.145, 1.67), (0.125, 1.77), (0.07, 1.83), (0.0, 1.85)], 0, 0.95, 1.0)
    for z, r, q in ((0.73, 0.20, 0.8), (1.02, 0.20, 0.8), (1.455, 0.075, 1.0)):   # Seile
        vs, fs = [], []
        for i in range(36):
            a = 2 * math.pi * i / 36
            for j in range(6):
                b = 2 * math.pi * j / 6
                rr = r + 0.012 + 0.014 * math.cos(b)
                vs.append((rr * 1.08 * math.cos(a), rr * q * math.sin(a), z + 0.02 * math.sin(b) + 0.006 * math.sin(a * 9)))
        for i in range(36):
            for j in range(6):
                fs.append([i * 6 + j, ((i + 1) % 36) * 6 + j, ((i + 1) % 36) * 6 + (j + 1) % 6, i * 6 + (j + 1) % 6])
        t.add(vs, fs, "DingHolz", (0.8, 0.6, 0.5), True)
    for sx in (-1, 1):   # Stroh aus den Ärmeln und unten
        for i in range(46):
            a, r = rng.uniform(0, 6.283), rng.uniform(0.01, 0.05)
            x = sx * rng.uniform(0.50, 0.55)
            p = Vector((x, r * math.cos(a), 1.31 + r * math.sin(a)))
            q = p + Vector((sx * rng.uniform(0.10, 0.2), rng.uniform(-0.05, 0.05), rng.uniform(-0.07, 0.04)))
            t.add([p + Vector((0, 0.004, 0)), p - Vector((0, 0.004, 0)), q], [[0, 1, 2], [2, 1, 0]], "DingStoff", (0.95, 0.9, 0.5))
        _stab(t, Vector((sx * 0.505, 0, 1.31)), Vector((sx * 0.535, 0, 1.31)), 0.052, "DingHolz")
    _scheibe(t, 0, -0.165, 1.16, [(0.155, 0.0), (0.155, 0.03), (0.13, 0.036)], 36, "DingHolz")
    _scheibe(t, 0, -0.165, 1.16, [(0.13, 0.034), (0.085, 0.034)], 36, "DingStoff")
    _scheibe(t, 0, -0.165, 1.16, [(0.085, 0.034), (0.04, 0.034)], 36, "DingGold")
    _scheibe(t, 0, -0.165, 1.16, [(0.04, 0.036), (0.0, 0.036)], 24, "Rune")
    return t


TEILE = {
    "SM_Kampf_Schild": kampfschild, "SM_Kampf_Fass": fass, "SM_Kampf_Kiste": kiste, "SM_Kampf_Puppe": puppe,
    "SM_Akad_Fluegel_A": lambda: fluegel(0), "SM_Akad_Fluegel_B": lambda: fluegel(1), "SM_Akad_Fluegel_C": lambda: fluegel(2),
    "SM_Akad_Turm": turm, "SM_Akad_Torhaus": torhaus, "SM_Akad_Mauer": mauer, "SM_Akad_Brunnen": brunnen,
    "SM_Akad_Laterne": laterne, "SM_Akad_Haengelampe": haengelampe,
    "SM_Akad_Pflaster_A": lambda: pflaster(1), "SM_Akad_Pflaster_B": lambda: pflaster(2), "SM_Akad_Pflaster_C": lambda: pflaster(3),
    "SM_Akad_Platz": platz, "SM_Akad_Bordstein": bordstein,
    "SM_Akad_Gras_A": lambda: gras(1), "SM_Akad_Gras_B": lambda: gras(2), "SM_Akad_Gras_Hoch": lambda: gras(3, 2600, 0.32),
    "SM_Akad_Efeu_A": lambda: efeu(1), "SM_Akad_Efeu_B": lambda: efeu(2, 3.4, 4.2, 24), "SM_Akad_Efeu_C": lambda: efeu(3, 6.0, 9.0, 52),
    "SM_Akad_Laub_A": lambda: laub(1), "SM_Akad_Laub_B": lambda: laub(2, 320, 2.2),
    "SM_Akad_Waldboden": waldboden, "SM_Akad_Beet": beet, "SM_Akad_Regen": regen,
}


def main(teile=None):
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (teile or TEILE).items():
        if ONLY and not any(o in name for o in ONLY):
            continue
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        ob = fn().to_object(name)
        used = sorted({p.material_index for p in ob.data.polygons})
        remap = {o: i for i, o in enumerate(used)}
        idx = [remap[p.material_index] for p in ob.data.polygons]
        for i in reversed(range(len(MATS))):
            if i not in remap:
                ob.data.materials.pop(index=i)
        ob.data.polygons.foreach_set("material_index", idx)
        bm = bmesh.new()   # dreieckig, gemeinsame Ecken je Stein bleiben getrennt
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        uv = ob.data.uv_layers.new(name="UV")   # einfache Kastenprojektion
        for p in ob.data.polygons:
            n = p.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for li in p.loop_indices:
                c = ob.data.vertices[ob.data.loops[li].vertex_index].co
                uv.data[li].uv = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[ax]
        if "Brunnen" in name:   # gedrehte Profile: runde Flächen weich, Kanten scharf (sonst wirken sie geschmolzen)
            ob.data.set_sharp_from_angle(angle=math.radians(28))
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, colors_type="LINEAR", prioritize_active_color=True, mesh_smooth_type="FACE",
                                 add_leaf_bones=False, bake_anim=False, axis_forward="-Y", axis_up="Z", apply_unit_scale=True)
        print("TEIL %s: %d Dreiecke, %s" % (name, len(ob.data.polygons), [m.name for m in ob.data.materials]))


if __name__ == "__main__":   # kesselbrunn_bauteile.py nutzt nur die Helfer
    main()
