"""
Kreaturen ohne Menschengestalt als Modelle: aus Abstandsfeldern (weich verschmolzene Grundkörper), Rauschen und Warzen,
Rinde oder Nieten als echte Verformung. Ersetzt die Platzhalter aus Kegeln und Kugeln.

  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/kreaturen.py -- <Ausgabeordner> [Name …] [bild]

Maße: 1,8 Einheiten = Größe 1 im Spiel ("height" im JSON vergrößert). Vorne = -Y, Füße auf z = 0.
Eckenfarben: R = Wölbung (Vertiefung dunkel), G = Anteil Akzentfarbe, B = Leuchten, A = Schwung der Glieder beim Laufen (0,5 = keiner).
Import und Material: Scripts/Python/build_kreaturen.py
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
import openvdb

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def rauschen(p, saat=0):
    """Weiches Wertrauschen -1..1 für Punkte (..., 3)."""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    f = f * f * (3 - 2 * f)

    def h(a, b, c):
        n = ((i[..., 0] + a) * 73856093) ^ ((i[..., 1] + b) * 19349663) ^ ((i[..., 2] + c) * 83492791) ^ (saat * 2971215073)
        n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF).astype(np.float32) / 32767.5 - 1
    m = lambda a, b, t: a + (b - a) * t
    return m(m(m(h(0, 0, 0), h(1, 0, 0), f[..., 0]), m(h(0, 1, 0), h(1, 1, 0), f[..., 0]), f[..., 1]),
             m(m(h(0, 0, 1), h(1, 0, 1), f[..., 0]), m(h(0, 1, 1), h(1, 1, 1), f[..., 0]), f[..., 1]), f[..., 2])


def fbm(p, okt=4, saat=0):
    s, a = 0, 0.5
    for o in range(okt):
        s, p, a = s + a * rauschen(p, saat + o), p * 2.03 + 11.7, a * 0.5
    return s


def dreh(x=0, y=0, z=0):
    a, b, c = (math.radians(v) for v in (x, y, z))
    rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return (rz @ ry @ rx).astype(np.float32)


class Feld:
    """Abstandsfeld auf einem Gitter. Jeder Körper rechnet nur in seinem Ausschnitt."""

    def __init__(self, lo, hi, v):
        self.lo, self.v = np.array(lo, np.float32), v
        self.n = np.ceil((np.array(hi) - self.lo) / v).astype(int) + 1
        self.d = np.full(self.n, 1.0, np.float32)
        self.akzent, self.licht, self.moos, self.glieder, self.pelz = [], [], 0.0, [], None

    def fenster(self, lo, hi, rand):
        a = np.clip(np.floor((np.array(lo) - rand - self.lo) / self.v).astype(int), 0, self.n)
        b = np.clip(np.ceil((np.array(hi) + rand - self.lo) / self.v).astype(int) + 1, 0, self.n)
        s = tuple(slice(i, j) for i, j in zip(a, b))
        g = np.stack(np.meshgrid(*(self.lo[k] + self.v * np.arange(a[k], b[k], dtype=np.float32) for k in range(3)), indexing="ij"), -1)
        return s, g

    def mische(self, lo, hi, fn, k=0.0, weg=False):
        s, p = self.fenster(lo, hi, 0.12 + k)
        if p.size == 0:
            return self
        neu, alt = fn(p), self.d[s]
        if weg:
            neu = -neu
            h = np.clip(k - np.abs(alt - neu), 0, None) / max(k, 1e-6)
            self.d[s] = np.maximum(alt, neu) + h * h * k * 0.25
        else:
            h = np.clip(k - np.abs(alt - neu), 0, None) / max(k, 1e-6)
            self.d[s] = np.minimum(alt, neu) - h * h * k * 0.25
        return self

    def merke(self, fn, akzent=0.0, licht=0.0, weich=0.01):
        if akzent:
            self.akzent.append((fn, akzent, weich))
        if licht:
            self.licht.append((fn, licht, weich))

    # --- Körper ---
    def ei(self, c, r, k=0.0, rot=None, weg=False, akzent=0.0, licht=0.0):
        c, r = np.array(c, np.float32), np.array(r if np.ndim(r) else (r,) * 3, np.float32)

        def fn(p):
            q = p - c
            if rot is not None:
                q = q @ rot
            a = np.linalg.norm(q / r, axis=-1)
            b = np.linalg.norm(q / (r * r), axis=-1)
            return a * (a - 1) / np.maximum(b, 1e-6)
        m = float(r.max())
        self.merke(fn, akzent, licht)
        return self.mische(c - m, c + m, fn, k, weg)

    def ast(self, pts, radien, k=0.0, weg=False, akzent=0.0, licht=0.0):
        """Kette von Kegelstümpfen mit runden Enden."""
        pts = [np.array(p, np.float32) for p in pts]
        for a, b, ra, rb in zip(pts, pts[1:], radien, radien[1:]):
            def fn(p, a=a, b=b, ra=ra, rb=rb):
                ab = b - a
                t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
                return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
            r = max(ra, rb)
            self.merke(fn, akzent, licht)
            self.mische(np.minimum(a, b) - r, np.maximum(a, b) + r, fn, k, weg)
        return self

    def kasten(self, c, h, rund=0.01, k=0.0, rot=None, weg=False, akzent=0.0, licht=0.0):
        c, h = np.array(c, np.float32), np.array(h, np.float32)

        def fn(p):
            q = p - c
            if rot is not None:
                q = q @ rot
            q = np.abs(q) - (h - rund)
            return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - rund
        m = float(np.linalg.norm(h))
        self.merke(fn, akzent, licht)
        return self.mische(c - m, c + m, fn, k, weg)

    def drehkoerper(self, profil, c=(0, 0, 0), k=0.0, weg=False, akzent=0.0, licht=0.0):
        """Geschlossenes Profil (r, z) um die z-Achse gedreht."""
        c, q = np.array(c, np.float32), [np.array(p, np.float32) for p in profil]

        def fn(p):
            u = np.stack([np.hypot(p[..., 0] - c[0], p[..., 1] - c[1]), p[..., 2] - c[2]], -1)
            d, s = np.full(u.shape[:-1], 1e9, np.float32), np.ones(u.shape[:-1], np.float32)
            for a, b in zip(q, q[1:] + q[:1]):
                e, w = b - a, u - a
                t = np.clip((w @ e) / max(float(e @ e), 1e-9), 0, 1)
                d = np.minimum(d, ((w - t[..., None] * e) ** 2).sum(-1))
                c1, c2, c3 = u[..., 1] >= a[1], u[..., 1] < b[1], e[0] * w[..., 1] > e[1] * w[..., 0]
                s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
            return s * np.sqrt(d)
        r, z0, z1 = max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q)
        self.merke(fn, akzent, licht)
        return self.mische(c + (-r, -r, z0), c + (r, r, z1), fn, k, weg)

    def zylinder(self, a, b, r, rund=0.01, k=0.0, weg=False, akzent=0.0, licht=0.0):
        a, b = np.array(a, np.float32), np.array(b, np.float32)
        l = float(np.linalg.norm(b - a))
        e = (b - a) / l

        def fn(p):
            w = p - a
            h = w @ e
            q = np.stack([np.linalg.norm(w - h[..., None] * e, axis=-1) - r + rund, np.abs(h - l / 2) - l / 2 + rund], -1)
            return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - rund
        self.merke(fn, akzent, licht)
        return self.mische(np.minimum(a, b) - r, np.maximum(a, b) + r, fn, k, weg)

    def splitter(self, c, achse, r, l, seiten=6, spitze=0.4, k=0.0, dreh0=0.0, akzent=0.0, licht=0.0):
        """Kristall: Prisma mit Spitze, wächst von c entlang der Achse."""
        c, e = np.array(c, np.float32), np.array(achse, np.float32)
        e = e / np.linalg.norm(e)
        u = np.cross(e, (0, 0, 1) if abs(e[2]) < 0.9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(e, u)
        n = [u * math.cos(dreh0 + i * 2 * math.pi / seiten) + w * math.sin(dreh0 + i * 2 * math.pi / seiten) for i in range(seiten)]
        s = math.hypot(r, l * spitze)

        def fn(p):
            q = p - c
            h = q @ e
            rad = np.max([q @ m for m in n], axis=0)
            return np.maximum(np.maximum(rad - r, -h), (rad * l * spitze + (h - l) * r) / s)
        self.merke(fn, akzent, licht)
        b = c + e * l
        return self.mische(np.minimum(c, b) - r, np.maximum(c, b) + r, fn, k)

    def glied(self, lo, hi, vorz):
        """Ecken in diesem Kasten schwingen beim Laufen: oben (hi z) gar nicht, unten (lo z) voll. vorz: +1/-1 = Gegentakt."""
        self.glieder.append((np.array(lo, np.float32), np.array(hi, np.float32), vorz))
        return self

    def fell(self, rng, n, l, r, wo=None, strich=(0, 0.8, -0.55)):
        """Fellbüschel entlang der Strichrichtung."""
        for p in self.oberflaeche(rng, n, wo):
            e = np.array(strich) + np.array([rng.uniform(-0.4, 0.4) for _ in range(3)])
            e /= np.linalg.norm(e)
            z = l * rng.uniform(0.6, 1.3)
            self.ast([p - e * z * 0.3, p + e * z * 0.4, p + e * z + (0, 0, -0.15 * z)], (r, r * 0.7, r * 0.15), r)
        return self

    def ring(self, c, gross, klein, achse=(0, 0, 1), k=0.0, akzent=0.0, licht=0.0):
        c, e = np.array(c, np.float32), np.array(achse, np.float32)
        e = e / np.linalg.norm(e)

        def fn(p):
            w = p - c
            h = w @ e
            return np.hypot(np.linalg.norm(w - h[..., None] * e, axis=-1) - gross, h) - klein
        self.merke(fn, akzent, licht)
        return self.mische(c - gross - klein, c + gross + klein, fn, k)

    # --- Oberfläche ---
    def verforme(self, fn):
        """Verschiebt die Oberfläche um fn(p) nach außen, nur in ihrer Nähe."""
        idx = np.nonzero(np.abs(self.d) < 0.1)
        for a in range(0, len(idx[0]), 1500000):
            t = tuple(i[a:a + 1500000] for i in idx)
            self.d[t] -= fn(self.lo + self.v * np.stack(t, -1).astype(np.float32))
        return self

    def oberflaeche(self, rng, n, wo=None):
        """Zufällige Punkte auf der Haut."""
        idx = np.stack(np.nonzero(np.abs(self.d) < self.v * 0.6), -1)
        p = self.lo + self.v * idx.astype(np.float32)
        if wo is not None:
            p = p[wo(p)]
        return [p[rng.randrange(len(p))] for _ in range(n)] if len(p) else []

    def mische_punkte(self, p, d):
        """Feldwert an beliebigen Punkten (nächster Gitterpunkt)."""
        i = np.clip(np.rint((p - self.lo) / self.v).astype(int), 0, self.n - 1)
        return d[i[:, 0], i[:, 1], i[:, 2]]

    def netz(self, name):
        g = openvdb.FloatGrid(1.0)
        g.copyFromArray(self.d)
        pts, dreiecke, vierecke = g.convertToPolygons(0.0, 0.0)
        pts = np.array(pts, np.float32) * self.v + self.lo
        flaechen = [tuple(f) for f in np.array(vierecke)[:, ::-1]] + [tuple(f) for f in np.array(dreiecke)[:, ::-1]]
        me = bpy.data.meshes.new(name)
        me.from_pydata(pts.tolist(), [], flaechen)
        me.validate()
        bm = bmesh.new()                                                    # lose Krümel weg
        bm.from_mesh(me)
        offen, weg = set(bm.verts), []
        while offen:
            teil, rand = [], [offen.pop()]
            while rand:
                v = rand.pop()
                teil.append(v)
                for e in v.link_edges:
                    o = e.other_vert(v)
                    if o in offen:
                        offen.discard(o)
                        rand.append(o)
            if len(teil) < 400:
                weg += teil
        bmesh.ops.delete(bm, geom=weg, context="VERTS")
        bm.to_mesh(me)
        bm.free()
        pts = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", pts)
        pts = pts.reshape(-1, 3)
        # Wölbung: weichgezeichnetes Feld an der Haut (außen gewölbt > 0)
        def weich(d, r):
            for ax in range(3):
                c = np.cumsum(np.pad(d, [(r + 1, r) if i == ax else (0, 0) for i in range(3)], mode="edge"), axis=ax, dtype=np.float64)
                d = ((np.take(c, range(2 * r + 1, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), ax)) / (2 * r + 1)).astype(np.float32)
            return d
        eng = np.clip(self.d, -0.12, 0.12)
        fein, grob = weich(eng, 2), weich(eng, 7)
        R = np.clip(0.55 + self.mische_punkte(pts, fein) / self.v * 0.45 + self.mische_punkte(pts, grob) / self.v * 0.12, 0, 1)
        G, B = np.zeros(len(pts), np.float32), np.zeros(len(pts), np.float32)
        for ziel, liste in ((G, self.akzent), (B, self.licht)):
            for fn, st, w in liste:
                np.maximum(ziel, st * np.clip(1 - fn(pts) / w, 0, 1), out=ziel)
        if self.moos:                                                       # Moos auf allem, was nach oben zeigt
            nz = np.empty(len(pts) * 3, np.float32)
            me.vertex_normals.foreach_get("vector", nz)
            G = np.maximum(G, self.moos * np.clip((nz[2::3] - 0.25 + 1.1 * fbm(pts * 3.5, 3, 31)) * 2.2, 0, 1) * (B < 0.1))
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        A = np.zeros(len(pts), np.float32)
        for lo, hi, vorz in self.glieder:
            drin = np.all((pts >= lo) & (pts <= hi), axis=1)
            t = np.clip((hi[2] - pts[:, 2]) / (hi[2] - lo[2]), 0, 1)
            A = np.where(drin, vorz * t * t * (3 - 2 * t), A)
        col.data.foreach_set("color", np.stack([R, G, B, 128 / 255 + A * 127 / 255], -1).astype(np.float32).ravel())
        me.color_attributes.active_color = col
        me.shade_smooth()
        if self.pelz:
            me = self.behaare(me, *self.pelz)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def behaare(self, me, n, laenge, breite, lang, strich):
        """Fell aus n feinen Haarbüscheln (je 3 Dreiecke). lang(p): Längenfaktor (0 = kahl), strich(p): Richtung, beide je Punkt."""
        me.calc_loop_triangles()
        rng = np.random.default_rng(5)
        t = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", t)
        t = t.reshape(-1, 3)
        v, nv, c = (np.empty(len(me.vertices) * k, np.float32) for k in (3, 3, 4))
        me.vertices.foreach_get("co", v)
        me.vertex_normals.foreach_get("vector", nv)
        me.color_attributes["Col"].data.foreach_get("color", c)
        v, nv, c = v.reshape(-1, 3), nv.reshape(-1, 3), c.reshape(-1, 4)
        fl = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1)
        w = t[rng.choice(len(t), n, p=fl / fl.sum())]
        b = rng.dirichlet((1, 1, 1), n).astype(np.float32)
        p, m, f = ((x[w] * b[..., None]).sum(1) for x in (v, nv, c))
        gut = (lang(p) > 0.02) & (f[:, 2] < 0.08)
        p, m, f = p[gut], m[gut], f[gut]
        m /= np.linalg.norm(m, axis=1, keepdims=True)
        n = len(p)
        d = strich(p).astype(np.float32)
        d = d - m * (d * m).sum(1, keepdims=True) * 0.85
        d = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-6) + m * rng.uniform(0.12, 0.42, (n, 1)) + rng.normal(0, 0.16, (n, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        q = np.cross(d, m)
        q *= breite * rng.uniform(0.6, 1.3, (n, 1)) / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-6)
        l = laenge * lang(p)[:, None] * rng.uniform(0.6, 1.25, (n, 1))
        fuss, mitte, spitze = p - m * 0.004, p + d * l * 0.55, p + d * l - m * l * 0.16 + (0, 0, -0.08) * l
        ecken = np.stack([fuss - q, fuss + q, mitte - q * 0.75, mitte + q * 0.75, spitze], 1).reshape(-1, 3)
        o = len(v) + np.arange(n)[:, None] * 5
        neu = np.concatenate([o + (0, 1, 3), o + (0, 3, 2), o + (2, 3, 4)])
        a = ecken.reshape(-1, 5, 3)
        if (np.cross(a[:, 1] - a[:, 0], a[:, 3] - a[:, 0]) * m).sum(1).mean() < 0:
            neu = neu[:, ::-1]
        ton = rng.normal(0, 0.09, (n, 1))
        far = np.repeat(f[:, None], 5, 1)
        far[..., 0] = np.clip(np.array((0.30, 0.30, 0.55, 0.55, 0.86)) + ton + (f[:, :1] - 0.55) * 0.4, 0, 1)
        far[..., 1] = np.clip(far[..., 1] + ton * 0.8, 0, 1)
        far[..., 2] = 0
        alt = me.name
        ne = bpy.data.meshes.new(alt + "_Fell")
        ne.from_pydata(np.concatenate([v, ecken]).tolist(), [], np.concatenate([t, neu]).tolist())
        col = ne.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        col.data.foreach_set("color", np.concatenate([c, far.reshape(-1, 4)]).astype(np.float32).ravel())
        ne.color_attributes.active_color = col
        ne.shade_smooth()
        weich = m[:, None] * 0.8 + rng.normal(0, 0.16, (n, 1, 3)) + d[:, None] * np.array((0, 0, 0.1, 0.1, 0.35))[None, :, None]
        ne.normals_split_custom_set_from_vertices(np.concatenate([nv, (weich / np.linalg.norm(weich, axis=2, keepdims=True)).reshape(-1, 3)]).tolist())
        return ne


def krumm(a, b, rng, n=5, wild=0.1):
    """Krumme Linie von a nach b."""
    a, b = np.array(a, float), np.array(b, float)
    l = np.linalg.norm(b - a)
    out = [a + (b - a) * t + np.array([rng.uniform(-1, 1) for _ in range(3)]) * wild * l * math.sin(math.pi * t) for t in np.linspace(0, 1, n)]
    return out


def zweig(f, a, richtung, l, r, rng, tiefe, k=0.02, wild=0.13, spitz=0.35, **kw):
    """Ast mit Nebenästen."""
    a, e = np.array(a, float), np.array(richtung, float)
    e /= np.linalg.norm(e)
    pts = krumm(a, a + e * l, rng, 5, wild)
    f.ast(pts, np.linspace(r, r * spitz, 5), k, **kw)
    if tiefe > 0:
        for i in (2, 3, 4):
            neu = e + np.array([rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(-0.25, 0.6)])
            zweig(f, pts[i], neu, l * rng.uniform(0.4, 0.62), r * (1 - i * 0.13) * 0.72, rng, tiefe - 1, k, wild, spitz, **kw)
    return pts


# ---------- Modelle ----------

def kroete(koenigin=False, v=0.0105):
    """Moorkröte; als Königin mit Wurzelkrone, Irrlichtern und mehr Falten."""
    rng = random.Random(7)
    f = Feld((-1.15, -1.25, -0.06), (1.15, 1.05, 2.05 if koenigin else 1.45), v)
    f.ei((0, 0.18, 0.56), (0.66, 0.74, 0.52), rot=dreh(x=-14))
    f.ei((0, 0.05, 0.42), (0.74, 0.66, 0.36), 0.2)                        # hängender Bauch
    f.ei((0, -0.5, 0.78), (0.56, 0.44, 0.27), 0.16, dreh(x=8))              # breiter Kopf
    f.ei((0, -0.42, 0.55), (0.50, 0.42, 0.26), 0.14)                       # Kehlsack
    for s in (-1, 1):
        f.ei((0.33 * s, -0.47, 1.0), (0.17, 0.18, 0.16), 0.08)              # Augenwulst
        f.ei((0.36 * s, 0.1, 0.96), (0.13, 0.26, 0.09), 0.08, dreh(z=-14 * s))   # Ohrdrüse
        # Hinterbein: Schenkel, Unterschenkel, Fuß
        f.ast([(0.46 * s, 0.52, 0.5), (0.92 * s, 0.16, 0.6)], (0.27, 0.19), 0.12)
        f.ast([(0.92 * s, 0.16, 0.6), (0.82 * s, 0.62, 0.16)], (0.18, 0.11), 0.07)
        f.ast([(0.82 * s, 0.62, 0.16), (0.92 * s, 0.2, 0.07)], (0.11, 0.09), 0.05)
        for z in range(5):
            a = math.radians(-50 + z * 25)
            e = np.array((0.94 * s + math.sin(a) * 0.3 * s * 0.9, 0.18 - math.cos(a) * 0.36, 0.03))
            f.ast([(0.92 * s, 0.22, 0.07), e], (0.055, 0.026), 0.035).ei(e, 0.042, 0.02)
        # Vorderbein
        f.ast([(0.5 * s, -0.3, 0.55), (0.78 * s, -0.42, 0.34), (0.66 * s, -0.72, 0.08)], (0.2, 0.14, 0.1), 0.09)
        for z in range(4):
            a = math.radians(-55 + z * 36)
            e = np.array((0.66 * s + math.sin(a) * 0.24 * s, -0.74 - math.cos(a) * 0.25, 0.03))
            f.ast([(0.66 * s, -0.73, 0.07), e], (0.055, 0.03), 0.03).ei(e, 0.044, 0.02)
        for i in range(3 if koenigin else 2):                              # Hautfalten an der Flanke
            y = -0.05 + i * 0.2
            f.ast(krumm((0.52 * s, y, 0.9), (0.72 * s, y + 0.1, 0.3), rng, 5, 0.06), (0.03, 0.05, 0.055, 0.05, 0.03), 0.06)
    # Maul: breite Kerbe rundherum
    maul = [(0.56 * math.sin(a), -0.47 - 0.45 * math.cos(a), 0.70 + 0.09 * abs(math.sin(a)) ** 2) for a in np.linspace(-1.5, 1.5, 17)]
    f.ast(maul, [0.022] * 17, 0.03, weg=True)
    for s in (-1, 1):
        f.ei((0.075 * s, -0.925, 0.85), 0.02, 0.02, weg=True)
    f.verforme(lambda p: 0.028 * fbm(p * 4.5, 3, 3) + 0.012 * fbm(p * 17, 3, 9))
    # Warzen: am Rücken groß, an den Seiten klein
    for p in f.oberflaeche(rng, 330 if koenigin else 230, lambda q: (q[:, 2] > 0.35) & ((q[:, 1] > -0.75) | (q[:, 2] > 0.95)) & (np.abs(q[:, 0]) > 0.02)):
        r = rng.uniform(0.012, 0.03) * (1.7 if p[2] > 0.8 and p[1] > -0.2 else 1.0)
        f.ei(p, r, r * 0.9, akzent=0.55 if r > 0.034 else 0.0)
    for s in (-1, 1):                                                       # Augen mit Lid
        c = np.array((0.36 * s, -0.545, 1.03))
        f.ei(c, 0.115, 0.0, licht=1.0)
        f.licht[-1] = (f.licht[-1][0], 1.0, 0.004)
        f.ei(c + (0, 0.035, 0.05), (0.145, 0.13, 0.09), 0.02, dreh(x=-22))
        f.kasten(c + (0.0, -0.115, -0.01), (0.075, 0.03, 0.014), 0.012, 0.0, weg=True)   # quere Pupille
    if koenigin:
        for i in range(9):                                                 # Wurzelkrone
            a = math.radians(-105 + i * 26)
            o = np.array((0.30 * math.sin(a), -0.2 - 0.24 * math.cos(a), 1.02))
            l = 0.62 if i == 4 else rng.uniform(0.34, 0.52)
            pts = zweig(f, o, (0.55 * math.sin(a), -0.3 * math.cos(a), 1.0), l, 0.05, rng, 1, 0.03, 0.12, 0.3)
            if i % 2 == 0:
                f.ei(pts[-1], 0.05, 0.02, licht=1.0)
        for i in range(16):                                                # Algenbärte unter dem Maul und am Bauch
            a = rng.uniform(-1.3, 1.3)
            o = np.array((0.5 * math.sin(a), -0.46 - 0.40 * math.cos(a), 0.62))
            f.ast(krumm(o, o + (0, -0.02, -rng.uniform(0.18, 0.42)), rng, 5, 0.12), (0.022, 0.02, 0.018, 0.014, 0.008), 0.02, akzent=0.3)
    return f


def glocke():
    """Versunkene Glocke: Bronze mit Zierbändern, Riss, Muscheln, Tang; Klöppel als Zunge, Augen im Metall."""
    rng = random.Random(3)
    f = Feld((-0.95, -0.95, 0.0), (0.95, 0.95, 1.95), 0.0095)
    aussen = [(0.0, 1.50), (0.30, 1.485), (0.41, 1.42), (0.46, 1.30), (0.49, 1.10), (0.53, 0.85), (0.60, 0.62), (0.70, 0.45), (0.80, 0.36), (0.82, 0.31), (0.77, 0.29)]
    innen = [(0.69, 0.34), (0.60, 0.46), (0.51, 0.66), (0.45, 0.9), (0.41, 1.15), (0.37, 1.32), (0.0, 1.38)]
    f.drehkoerper(aussen + innen)
    for z, r, d in ((1.36, 0.452, 0.018), (1.31, 0.468, 0.012), (0.98, 0.516, 0.014), (0.93, 0.525, 0.02), (0.56, 0.645, 0.022), (0.50, 0.68, 0.014), (0.38, 0.785, 0.024)):
        f.ring((0, 0, z), r, d, k=0.012, akzent=0.8)
    for i in range(28):                                                     # Notenband
        a = i * 2 * math.pi / 28
        n, r = np.array((math.sin(a), -math.cos(a), 0)), 0.482
        z = 1.145 + 0.05 * math.sin(i * 2.4)
        f.ei(n * (r + 0.004) + (0, 0, z), (0.026, 0.02, 0.02), 0.008, akzent=0.9)
        f.ast([n * (r + 0.008) + (0.024 * math.cos(a), 0.024 * math.sin(a), z), n * (r - 0.008) + (0.024 * math.cos(a), 0.024 * math.sin(a), z + 0.085)], (0.007, 0.007), 0.004, akzent=0.9)
    for i in range(6):                                                      # Krone aus Henkeln
        a = i * math.pi / 3
        c, e = np.array((0.15 * math.cos(a), 0.15 * math.sin(a), 1.53)), np.array((math.cos(a), math.sin(a), 0))
        f.ast([c + e * 0.11, c + e * 0.13 + (0, 0, 0.11), c + (0, 0, 0.2), c - e * 0.12 + (0, 0, 0.15)], (0.038, 0.034, 0.034, 0.04), 0.03, akzent=0.35)
    f.zylinder((0, 0, 1.46), (0, 0, 1.76), 0.055, 0.02, 0.03)
    f.ring((0, 0, 1.83), 0.09, 0.03, (0, 1, 0), 0.02)
    # Gesicht: schräge Augenschlitze und Brauenwülste, das Innere glimmt
    for s in (-1, 1):
        f.ei((0.19 * s, -0.50, 0.83), (0.125, 0.16, 0.05), 0.012, dreh(y=18 * s), weg=True)
        f.ast([(0.06 * s, -0.545, 0.845), (0.2 * s, -0.55, 0.93), (0.33 * s, -0.47, 0.945)], (0.03, 0.036, 0.018), 0.03)
        f.ei((0.19 * s, -0.43, 0.83), (0.14, 0.05, 0.07), 0.0, dreh(y=18 * s), licht=1.0)
    # Riss vom Rand hinauf
    p, riss = np.array((0.34, -0.72, 0.28)), []
    for i in range(9):
        riss.append(p.copy())
        z = p[2] + 0.085
        r = float(np.interp(z, [q[1] for q in aussen[::-1]], [q[0] for q in aussen[::-1]])) - 0.02
        a = math.atan2(p[0], -p[1]) + (0.13 if i % 2 else -0.10)
        p = np.array((r * math.sin(a), -r * math.cos(a), z))
    f.ast(riss, np.linspace(0.05, 0.008, 9), 0.0, weg=True)
    f.licht.append(((lambda q, w=np.array(riss, np.float32): np.min([np.linalg.norm(q - b, axis=-1) for b in np.concatenate([w[:-1] + (w[1:] - w[:-1]) * t for t in (0, .25, .5, .75)])], axis=0) - 0.004), 0.9, 0.028))
    f.ast([(0, 0, 1.38), (0.02, -0.02, 0.9), (0.03, -0.05, 0.34)], (0.03, 0.035, 0.05), 0.02)      # Klöppel
    f.ei((0.03, -0.05, 0.22), (0.13, 0.13, 0.12), 0.05, akzent=0.6)
    f.verforme(lambda p: 0.007 * fbm(p * 7, 4, 5) - 0.012 * np.clip(fbm(p * 5, 3, 21) - 0.28, 0, 1))
    for p in f.oberflaeche(rng, 60, lambda q: (np.hypot(q[:, 0], q[:, 1]) > 0.44) & (q[:, 2] < 1.4) & (fbm(q * 2.2, 2, 8) > 0.05) & ~((np.abs(q[:, 0]) < 0.36) & (q[:, 1] < 0) & (q[:, 2] > 0.7))):
        r = rng.uniform(0.018, 0.045)                                       # Seepocken
        n = np.array((p[0], p[1], 0.0)) / np.hypot(p[0], p[1])
        f.ast([p, p + n * r * 1.1], (r, r * 0.55), r * 0.4).ei(p + n * r * 1.5, r * 0.42, 0.004, weg=True)
    for i in range(20):                                                     # Tang
        a = rng.uniform(0, 2 * math.pi)
        z = rng.choice((0.95, 1.4, 0.52))
        r = float(np.interp(z, [q[1] for q in aussen[::-1]], [q[0] for q in aussen[::-1]])) + 0.012
        if z > 0.6 and math.cos(a) > 0.45:
            continue
        l, pts = rng.uniform(0.25, 0.6), []
        for t in np.linspace(0, 1, 7):
            zz = z - l * t
            rr = max(r, float(np.interp(max(zz, 0.31), [q[1] for q in aussen[::-1]], [q[0] for q in aussen[::-1]]))) + 0.012
            b = a + 0.06 * math.sin(t * 7 + i)
            pts.append((rr * math.sin(b), -rr * math.cos(b), max(zz, 0.03)))
        f.ast(pts, (0.02, 0.026, 0.024, 0.026, 0.02, 0.016, 0.006), 0.012, akzent=0.0)
    return f


def wurzelvater():
    """Baumgeist: Stamm mit hohlem Gesicht, Kern in der Brust, Wurzelbeine, Astarme, Geweihkrone."""
    rng = random.Random(11)
    f = Feld((-1.35, -1.0, -0.05), (1.35, 1.1, 2.75), 0.0115)
    f.ast([(0, 0.05, 0.42), (0.02, 0.06, 0.8), (-0.02, 0.0, 1.15), (0.0, -0.1, 1.42)], (0.29, 0.33, 0.4, 0.25), 0.1)
    f.ei((0, -0.2, 1.5), (0.25, 0.27, 0.32), 0.1, dreh(x=12))
    for s in (-1, 1):
        f.ei((0.38 * s, 0.02, 1.27), (0.24, 0.24, 0.2), 0.14)
    for i in range(9):                                                      # Wurzelbeine
        a = i * 2 * math.pi / 9 + 0.2
        e = np.array((math.sin(a), -math.cos(a), 0))
        l = rng.uniform(0.55, 0.85)
        pts = [e * 0.16 + (0, 0.05, 0.56), e * 0.36 + (0, 0.05, 0.36), e * (l * 0.75) + (0, 0.03, 0.12), e * l + (rng.uniform(-.1, .1), 0, 0.03), e * (l + 0.2) + (rng.uniform(-.2, .2), rng.uniform(-.1, .1), 0.0)]
        f.ast(pts, (0.17, 0.14, 0.09, 0.06, 0.02), 0.07)
        for _ in range(3):
            o = pts[rng.choice((1, 2, 3))]
            f.ast(krumm(o, o + e * 0.24 + (rng.uniform(-.25, .25), rng.uniform(-.2, .2), -o[2]), rng, 4, 0.15), (0.05, 0.035, 0.024, 0.01), 0.03)
    for s in (-1, 1):                                                       # Arme bis fast zum Boden
        arm = [(0.46 * s, 0.0, 1.28), (0.82 * s, 0.04, 1.12), (0.9 * s, -0.2, 0.74), (0.84 * s, -0.42, 0.46)]
        f.ast(arm, (0.16, 0.13, 0.11, 0.1), 0.08)
        f.ast(krumm(arm[0], arm[2], rng, 6, 0.16), (0.05,) * 6, 0.03)
        for z in range(5):
            w = math.radians(-50 + z * 25)
            o = np.array(arm[-1])
            m = o + (math.sin(w) * 0.17, -math.cos(w) * 0.13, -0.13)
            f.ast([o, m, m + (math.sin(w) * 0.05, -0.02, -0.2)], (0.055, 0.04, 0.012), 0.03)
    for i in range(26):                                                     # Ranken um den Stamm
        a0, z0, d = rng.uniform(0, 6.28), rng.uniform(0.45, 1.1), rng.choice((-1, 1))
        pts = []
        for t in np.linspace(0, 1, 7):
            z = z0 + 0.42 * t
            r = float(np.interp(z, (0.42, 0.8, 1.15, 1.42), (0.29, 0.33, 0.39, 0.27))) + 0.012
            a = a0 + d * 0.8 * t
            pts.append((r * math.sin(a), 0.03 - r * math.cos(a), z))
        f.ast(pts, (0.018, 0.028, 0.034, 0.036, 0.032, 0.026, 0.012), 0.028)
    # Hohlkern in der Brust, Augen, Maul
    f.ei((0.0, -0.40, 1.08), (0.15, 0.24, 0.20), 0.03, dreh(y=10), weg=True)
    f.ei((0.0, -0.20, 1.08), 0.115, 0.0, licht=1.0)
    for i in range(4):
        f.ast(krumm((-0.17 + i * 0.1, -0.36, 1.27), (-0.12 + i * 0.09, -0.36, 0.88), rng, 5, 0.12), (0.024, 0.016, 0.013, 0.016, 0.024), 0.02)
    for s in (-1, 1):
        f.ei((0.095 * s, -0.46, 1.555), (0.062, 0.12, 0.036), 0.012, dreh(y=22 * s), weg=True)
        f.ei((0.09 * s, -0.375, 1.55), 0.036, 0.0, licht=1.0)
        f.ast([(0.02 * s, -0.475, 1.575), (0.11 * s, -0.46, 1.64), (0.21 * s, -0.35, 1.66)], (0.028, 0.032, 0.02), 0.02)
    f.ast([(0, -0.47, 1.60), (0.0, -0.54, 1.46), (0.0, -0.49, 1.43)], (0.024, 0.045, 0.03), 0.03)                  # Nase
    f.ast([(-0.12, -0.42, 1.345), (-0.05, -0.47, 1.375), (0.05, -0.47, 1.37), (0.12, -0.42, 1.335)], (0.016, 0.032, 0.032, 0.016), 0.01, weg=True)
    for i in range(16):                                                     # Moosbart
        x = rng.uniform(-0.15, 0.15)
        o = np.array((x, -0.43 + abs(x) * 0.5, 1.31))
        f.ast(krumm(o, o + (rng.uniform(-.04, .04), 0.02, -rng.uniform(0.12, 0.34)), rng, 4, 0.1), (0.022, 0.02, 0.016, 0.007), 0.02, akzent=0.9)

    def rinde(p):   # Längsrisse der Borke
        q = p * np.array((15, 15, 2.6), np.float32) + 1.3 * fbm(p * 4, 2, 4)[:, None]
        return -0.026 * np.clip(1 - np.abs(rauschen(q, 6)) * 3.2, 0, 1) + 0.02 * fbm(p * 6, 3, 2)
    f.verforme(rinde)
    for s in (-1, 1):                                                       # Zweige und Geweih erst jetzt, sonst frisst die Borke die Spitzen
        zweig(f, (0.42 * s, 0.1, 1.38), (0.7 * s, 0.35, 0.8), 0.42, 0.06, rng, 2)
        zweig(f, (0.14 * s, -0.12, 1.74), (0.55 * s, 0.1, 1.0), 0.6, 0.062, rng, 2)             # Geweih
    f.moos = 0.9
    for p in f.oberflaeche(rng, 45, lambda q: (q[:, 2] > 1.1) & (q[:, 2] < 1.6) & (q[:, 1] > -0.1)):
        r = rng.uniform(0.025, 0.05)                                        # Moospolster
        f.ei(p, (r, r, r * 0.6), 0.05, akzent=0.8)
    return f


def schmelzer():
    """Hüttenkonstrukt: genieteter Ofenbauch mit glühendem Rost, Schornsteine, Kolbenarme, Hammerfäuste."""
    rng = random.Random(5)
    f = Feld((-1.25, -0.95, -0.03), (1.25, 0.95, 2.3), 0.0112)
    f.drehkoerper([(0, 0.52), (0.42, 0.52), (0.60, 0.68), (0.64, 0.95), (0.60, 1.22), (0.44, 1.42), (0, 1.46)], k=0.0)
    for z, r in ((0.7, 0.612), (0.95, 0.64), (1.2, 0.606)):
        f.ring((0, 0, z), r, 0.03, k=0.008, akzent=0.25)
        for i in range(26):
            a = i * 2 * math.pi / 26
            f.ei(((r + 0.024) * math.sin(a), -(r + 0.024) * math.cos(a), z), 0.018, 0.004, akzent=0.35)
    # Ofenmaul: Rahmen, Glut, Stäbe
    f.kasten((0, -0.60, 0.93), (0.31, 0.12, 0.22), 0.05, 0.01)
    f.kasten((0, -0.70, 0.93), (0.245, 0.2, 0.155), 0.05, 0.0, weg=True)
    f.kasten((0, -0.50, 0.93), (0.25, 0.03, 0.16), 0.02, 0.0, licht=1.0)
    for i in range(14):
        f.ei((rng.uniform(-0.2, 0.2), -0.54, rng.uniform(0.79, 0.95)), rng.uniform(0.03, 0.06), 0.01, licht=0.9)
    for i in range(6):
        x = -0.2 + i * 0.08
        f.zylinder((x, -0.70, 0.76), (x, -0.70, 1.10), 0.016, 0.006, 0.006)
    # Kopf: Helmkessel mit Sehschlitz
    f.zylinder((0, -0.06, 1.38), (0, -0.06, 1.5), 0.27, 0.02, 0.01)
    f.drehkoerper([(0, 1.46), (0.235, 1.46), (0.25, 1.62), (0.2, 1.76), (0.09, 1.82), (0, 1.83)], (0, -0.08, 0))
    f.kasten((0, -0.31, 1.62), (0.19, 0.08, 0.036), 0.012, 0.0, weg=True)
    f.kasten((0, -0.24, 1.62), (0.18, 0.03, 0.05), 0.01, 0.0, licht=1.0)
    f.ast([(-0.24, -0.27, 1.69), (0.0, -0.36, 1.685), (0.24, -0.27, 1.69)], (0.028, 0.034, 0.028), 0.01, akzent=0.3)
    f.kasten((0, -0.33, 1.51), (0.13, 0.05, 0.05), 0.02, 0.01)
    # Schornsteine und Rohre auf dem Rücken
    for s, h in ((-1, 2.16), (1, 1.98)):
        f.zylinder((0.27 * s, 0.32, 1.2), (0.32 * s, 0.4, h), 0.105, 0.01, 0.01)
        f.ring((0.32 * s, 0.4, h - 0.02), 0.108, 0.026, (0.05 * s, 0.08, 1), 0.006, akzent=0.3)
        f.zylinder((0.315 * s, 0.39, h - 0.16), (0.325 * s, 0.405, h + 0.06), 0.072, 0.01, weg=True)
        f.ei((0.313 * s, 0.388, h - 0.17), (0.075, 0.075, 0.04), 0.0, licht=0.8)
        f.ring((0.29 * s, 0.35, 1.55), 0.11, 0.018, (0.05 * s, 0.08, 1), 0.006)
        f.ast([(0.5 * s, 0.38, 0.75), (0.64 * s, 0.5, 0.95), (0.55 * s, 0.48, 1.25), (0.36 * s, 0.36, 1.36)], (0.05,) * 4, 0.02)
        # Beine: Hüfte, Kolben, Stiefel
        f.ei((0.33 * s, 0.0, 0.52), 0.19, 0.03)
        f.zylinder((0.36 * s, 0.0, 0.5), (0.40 * s, 0.0, 0.14), 0.1, 0.01, 0.01)
        f.ring((0.38 * s, 0.0, 0.32), 0.108, 0.026, k=0.006, akzent=0.3)
        f.kasten((0.42 * s, -0.08, 0.11), (0.19, 0.29, 0.115), 0.05, 0.02)
        for i in range(3):
            f.kasten((0.42 * s + (i - 1) * 0.12, -0.38, 0.07), (0.05, 0.05, 0.065), 0.02, 0.01)
        # Schulter mit Panzerplatte, Kolbenarm, Hammerfaust
        f.ei((0.68 * s, 0.02, 1.24), 0.21, 0.02)
        for i in range(3):
            f.ei((0.72 * s, 0.02, 1.28 - i * 0.075), (0.27 - i * 0.02, 0.28 - i * 0.02, 0.1), 0.006, dreh(y=24 * s))
        for i in range(8):
            a = i * 2 * math.pi / 8
            f.ei((0.74 * s + 0.19 * math.cos(a), 0.02 + 0.2 * math.sin(a), 1.37 - 0.09 * math.cos(a) * s), 0.02, 0.004, akzent=0.4)
        f.zylinder((0.80 * s, 0.0, 1.15), (0.90 * s, -0.12, 0.8), 0.1, 0.01, 0.02)
        f.zylinder((0.74 * s, 0.08, 1.12), (0.86 * s, 0.0, 0.76), 0.032, 0.006, 0.004, akzent=0.5)
        f.ei((0.91 * s, -0.12, 0.78), 0.135, 0.02)
        f.zylinder((0.91 * s, -0.13, 0.78), (0.90 * s, -0.34, 0.54), 0.105, 0.01, 0.01)
        f.ring((0.905 * s, -0.25, 0.64), 0.112, 0.028, (0, -0.66, -0.75), 0.006, akzent=0.3)
        f.kasten((0.89 * s, -0.43, 0.43), (0.18, 0.2, 0.17), 0.045, 0.015, dreh(x=40))
        for i in range(4):
            f.kasten((0.89 * s + (i - 1.5) * 0.088, -0.585, 0.40), (0.038, 0.06, 0.09), 0.022, 0.008, dreh(x=40))
    for s in (-1, 1):
        lo, hi = sorted((0.13 * s, 0.63 * s))
        f.glied((lo, -0.6, -0.05), (hi, 0.4, 0.55), s)
        lo, hi = sorted((0.68 * s, 1.2 * s))
        f.glied((lo, -0.75, 0.2), (hi, 0.4, 1.15), -s)
    # Gussnähte und Glutadern
    for i in range(7):
        a = rng.uniform(0.7, 5.6)
        pts = [((0.615 + 0.02 * math.sin(t * 9)) * math.sin(a + 0.15 * math.sin(t * 6 + i)), -(0.615 + 0.02 * math.sin(t * 9)) * math.cos(a + 0.15 * math.sin(t * 6 + i)), 0.72 + 0.44 * t) for t in np.linspace(0, 1, 9)]
        f.ast(pts, (0.004, 0.012, 0.016, 0.012, 0.018, 0.012, 0.014, 0.01, 0.004), 0.0, weg=True, licht=0.75)
    f.verforme(lambda p: 0.0055 * fbm(p * 9, 4, 5) - 0.012 * np.clip(fbm(p * 6, 3, 17) - 0.3, 0, 1))
    return f


def vierbeiner(art):
    """Hund, Fuchs, Echohund oder Bär aus demselben Skelett."""
    baer, fuchs, echo = art == "baer", art == "fuchs", art == "echo"
    rng = random.Random({"hund": 21, "fuchs": 22, "echo": 23, "baer": 24}[art])
    f = Feld((-0.75, -1.45, -0.03), (0.75, 1.6, 1.85), 0.0095 if not baer else 0.0105)
    b = 1.55 if baer else (0.88 if fuchs else 1.0)                          # Fülle
    # Rumpf: Brustkorb, Bauch, Kruppe
    f.ei((0, -0.32, 0.86), (0.235 * b, 0.36, 0.30 * (1.2 if baer else 1)))
    f.ei((0, 0.12, 0.90), (0.185 * b, 0.42, 0.225 * b), 0.15)
    f.ei((0, 0.48, 0.90), (0.205 * b, 0.27, 0.25 * (1.25 if baer else 1)), 0.13)
    if baer:
        f.ei((0, -0.35, 1.16), (0.26, 0.32, 0.20), 0.16)                    # Schulterbuckel
    kopf = np.array((0, -0.92, 1.08)) if baer else np.array((0, -0.86, 1.26))
    f.ast([(0, -0.48, 0.98), (0, -0.70, 1.13), kopf + (0, 0.06, 0)], (0.21 * b, 0.165 * b, 0.13 * b), 0.12)
    # Kopf: Schädel, Stirnabsatz, Schnauze, Kiefer
    s = 1.45 if baer else 1.0
    f.ei(kopf, (0.142 * s, 0.17 * s, 0.13 * s), 0.05)
    sl = 0.30 if fuchs else (0.27 if not baer else 0.29)
    f.ast([kopf + (0, -0.09 * s, -0.015), kopf + (0, -0.13 - sl, -0.055)], (0.085 * s, 0.043 * s if fuchs else 0.056 * s), 0.05)
    f.ast([kopf + (0, -0.04, -0.09 * s), kopf + (0, -0.11 - sl * 0.88, -0.125 * s * 0.95)], (0.055 * s, 0.03 * s), 0.02)
    f.ei(kopf + (0, -0.145 - sl, -0.035), (0.034 * s, 0.028 * s, 0.026 * s), 0.008)
    for v in (-1, 1):
        maul = [kopf + (0.075 * s * v * (1 - t * 0.55), -0.09 - (sl + 0.03) * t, -0.088 * s + 0.004 * t) for t in np.linspace(0, 1, 6)]
        f.ast(maul, [0.011 * s] * 6, 0.008, weg=True)
        for i in range(4):                                                  # Zähne
            q = kopf + (0.062 * s * v * (1 - i * 0.14), -0.13 - (sl - 0.02) * (0.4 + i * 0.2), -0.082 * s)
            f.ast([q, q + (0, 0, -0.042 * s if i == 3 else -0.026 * s)], (0.0105 * s, 0.004), 0.003, akzent=0.95)
        # Ohren
        if baer:
            f.ei(kopf + (0.15 * v, 0.06, 0.155), (0.062, 0.035, 0.065), 0.03)
            f.ei(kopf + (0.153 * v, 0.022, 0.16), (0.036, 0.024, 0.04), 0.012, weg=True)
        else:
            oh = 0.23 if fuchs else (0.19 if echo else 0.13)
            basis = kopf + (0.083 * v, 0.055, 0.085)
            f.ast([basis, basis + (0.03 * v, 0.02, oh * 0.55), basis + (0.045 * v, 0.03, oh)], (0.058, 0.04, 0.009), 0.03)
            f.ast([basis + (0.006 * v, -0.045, 0.035), basis + (0.032 * v, -0.014, oh * 0.6)], (0.032, 0.012), 0.012, weg=True)
        # Auge unter der Braue
        a = kopf + (0.078 * s * v, -0.112 * s, 0.035 * s)
        f.ei(a, 0.036 * s, 0.01, weg=True)
        f.ei(a + (-0.006 * v, 0.008, 0), 0.027 * s, 0.0, licht=1.0)
        f.licht[-1] = (f.licht[-1][0], 1.0, 0.004)
        f.ast([a + (-0.03 * v, -0.03 * s, 0.03 * s), a + (0.035 * v, 0.012, 0.034 * s)], (0.018 * s, 0.014 * s), 0.014)
        # Vorderbein: Schulter, Ellbogen, Karpus, Pfote
        x = 0.16 * b
        d = 1.55 if baer else (0.8 if fuchs else 1.0)
        f.ei((x * v, -0.40, 0.86), (0.095 * d, 0.15 * d, 0.2), 0.07)
        f.ast([(x * v, -0.38, 0.78), (x * v * 1.06, -0.30, 0.54), (x * v * 1.04, -0.37, 0.24), (x * v * 1.04, -0.38, 0.07)], (0.095 * d, 0.066 * d, 0.043 * d, 0.045 * d), 0.05)
        # Hinterbein: Schenkel, Knie, Sprunggelenk
        f.ei((x * v, 0.52, 0.76), (0.10 * d, 0.19, 0.23), 0.07)
        f.ast([(x * v, 0.50, 0.74), (x * v * 1.08, 0.37, 0.52), (x * v * 1.05, 0.66, 0.31), (x * v * 1.05, 0.58, 0.07)], (0.115 * d, 0.078 * d, 0.042 * d, 0.044 * d), 0.05)
        for y in (-0.42, 0.54):
            f.ei((x * v * 1.05, y - 0.02, 0.05), (0.066 * d, 0.095 * d, 0.05), 0.03)
            for i in range(4):
                q = np.array((x * v * 1.05 + (i - 1.5) * 0.031 * d, y - 0.095 * d + abs(i - 1.5) * 0.012, 0.034))
                f.ei(q, (0.02 * d, 0.032 * d, 0.026), 0.008)
                f.ast([q + (0, -0.025 * d, 0.004), q + (0, -0.055 * d - (0.04 if baer else 0), -0.02)], (0.0095 * d, 0.004), 0.004, akzent=0.6)
        paar = 1 if v > 0 else -1
        lo, hi = sorted((0.02 * v, 0.7 * v))
        f.glied((lo, -0.75, -0.05), (hi, -0.12, 0.72), paar).glied((lo, 0.12, -0.05), (hi, 0.95, 0.72), -paar)
    # Rute
    if fuchs:
        f.ast([(0, 0.70, 0.95), (0, 0.95, 0.86), (0.02, 1.2, 0.78), (0.03, 1.42, 0.86)], (0.06, 0.125, 0.135, 0.03), 0.05)
        f.merke(lambda p: np.linalg.norm(p - np.array((0.03, 1.40, 0.85), np.float32), axis=-1) - 0.17, akzent=0.9)
        f.akzent[-1] = (f.akzent[-1][0], 0.9, 0.08)
    elif baer:
        f.ei((0, 0.80, 0.98), (0.07, 0.09, 0.07), 0.05)
    else:
        f.ast([(0, 0.70, 0.98), (0, 0.92, 1.0), (0, 1.10, 1.1), (0, 1.2, 1.24)], (0.055, 0.045, 0.036, 0.014), 0.04)
    fl = {"hund": 0.055, "fuchs": 0.085, "echo": 0.05, "baer": 0.10}[art]
    rumpf = lambda q: (q[:, 2] > 0.5) & (q[:, 1] > -0.72)
    kopfende = -0.72 if not baer else -0.80

    def lang(p):
        k = np.where(p[:, 1] < kopfende, np.clip(1 + (p[:, 1] - kopfende) * 3.2, 0, 1) * 0.55, 1.0)           # Schnauze kahl, Kopf kurz
        k = k * np.clip((p[:, 2] - 0.07) / 0.55, 0.0, 1) ** 0.7                                              # Läufe kurz, Pfoten kahl
        hals = np.clip(1 - np.abs(p[:, 1] + 0.55) / 0.25, 0, 1) * (p[:, 2] < 1.25)
        rute = (p[:, 1] > 0.82) * (0.9 if fuchs else 0.25)
        return k * (1 + 0.55 * hals + rute)

    def strich(p):
        bein, kopfteil = (p[:, 2] < 0.62)[:, None], (p[:, 1] < kopfende)[:, None]
        r = np.where(bein, (0, 0.25, -1.0), (0, 0.85, -0.5))
        return np.where(kopfteil, (0, 1.0, 0.05), r)
    f.pelz = (70000 if baer else 60000, fl * (1.0 if fuchs else 1.15), 0.0055 if not baer else 0.0075, lang, strich)
    if echo:
        f.pelz = (34000,) + f.pelz[1:]
    if fuchs:
        for i in range(9):                                                  # Eiskristalle auf Nacken und Rücken
            y = -0.55 + i * 0.13
            for _ in range(2):
                f.splitter((rng.uniform(-.04, .04), y, 1.02 - abs(y) * 0.05), (rng.uniform(-.4, .4), 0.55, 1.0), rng.uniform(0.014, 0.026), rng.uniform(0.10, 0.2), 5, 0.5, 0.004, akzent=1.0)
    f.verforme(lambda p: 0.006 * rauschen(p * np.array((34, 9, 20), np.float32), 3) + 0.010 * fbm(p * 6, 3, 5))
    if echo:                                                                # Körper reißt auf, Licht darunter; Stachelkamm aus Klangwellen
        for i in range(11):
            y = -0.66 + i * 0.13
            h = 0.13 + 0.07 * math.sin(i * 2.1)
            f.splitter((0, y, 1.06), (0, 0.5, 1), 0.02, h, 4, 0.8, 0.012, akzent=1.0)
        for i in range(10):
            v = rng.choice((-1, 1))
            o = np.array((0.21 * v, rng.uniform(-0.5, 0.55), rng.uniform(0.75, 1.0)))
            f.ast(krumm(o, o + (0.0, rng.uniform(0.12, 0.25), rng.uniform(-.16, .1)), rng, 6, 0.25), (0.006, 0.014, 0.018, 0.016, 0.012, 0.004), 0.004, weg=True, licht=0.8)
    if baer:                                                                # Rindenpanzer auf dem Rücken, Moos und Pilze
        for i in range(6):
            for v in (-1, 0, 1):
                y = -0.52 + i * 0.22 + 0.06 * abs(v)
                f.ei((0.235 * v, y, 1.27 - 0.115 * abs(v) - 0.05 * max(0, i - 1)), (0.17, 0.16, 0.055), 0.008, dreh(x=-14, y=36 * v), akzent=0.0)
        rueck = lambda p: np.clip((p[:, 2] - 1.02) * 9, 0, 1)
        f.verforme(lambda p: -0.024 * np.clip(1 - np.abs(rauschen(p * np.array((17, 5, 17), np.float32) + fbm(p * 5, 2, 4)[:, None], 6)) * 3, 0, 1) * rueck(p))
        for p in f.oberflaeche(rng, 9, lambda q: (q[:, 2] > 1.22) & (q[:, 1] > -0.6)):
            h = rng.uniform(0.05, 0.1)
            f.ast([p, p + (0, 0, h)], (0.014, 0.011), 0.01).ei(p + (0, 0, h), (h * 0.6, h * 0.6, h * 0.35), 0.004, akzent=0.7)
        f.akzent.append((lambda p: 0.16 - np.clip(p[..., 2] - 1.12, 0, 0.16) - 0.10 * np.clip(fbm(p * 5, 3, 12) + 0.2, 0, 1), 0.7, 0.1))
    return f


def pilz(f, p, r, h, rng, k=0.02, licht=False):
    """Ein Pilz mit Hut, Lamellen, Tupfen und krummem Stiel."""
    p = np.array(p, float)
    o = p + (rng.uniform(-.12, .12) * h, rng.uniform(-.12, .12) * h, h)
    f.ast(krumm(p, o, rng, 4, 0.08), (r * 0.42, r * 0.3, r * 0.27, r * 0.33), k)
    f.drehkoerper([(0, 0.62 * r), (0.45 * r, 0.55 * r), (0.8 * r, 0.32 * r), (1.0 * r, 0.0), (0.97 * r, -0.10 * r), (0.55 * r, 0.05 * r), (0, 0.1 * r)], o, 0.01)
    n = max(10, int(r * 110))
    for i in range(n):
        a = i * 2 * math.pi / n
        e = np.array((math.cos(a), math.sin(a), 0))
        f.ast([o + e * r * 0.3 + (0, 0, 0.06 * r), o + e * r * 0.9 + (0, 0, -0.02 * r)], (0.013 * r + 0.003, 0.010 * r + 0.003), 0.002, licht=0.35 if licht else 0.0)
    for _ in range(int(9 + r * 30)):
        a, q = rng.uniform(0, 6.28), rng.uniform(0.1, 0.85)
        z = float(np.interp(q, (0, 0.45, 0.8, 1.0), (0.62, 0.55, 0.32, 0)))
        s = r * rng.uniform(0.05, 0.13)
        f.ei(o + (math.cos(a) * q * r, math.sin(a) * q * r, z * r), (s, s, s * 0.6), 0.004, akzent=1.0)
    return o


def pilzbrut(mutter=False):
    rng = random.Random(31)
    f = Feld((-1.0, -1.0, -0.03), (1.0, 1.0, 1.95), 0.0098)
    f.ei((0, 0.02, 0.52), (0.44, 0.42, 0.42))
    f.ei((0, 0.04, 0.32), (0.52, 0.48, 0.24), 0.15)
    pilz(f, (0, 0.03, 0.8), 0.74, 0.34, rng, 0.1, True)
    for i in range(6):                                                      # Laufwurzeln
        a = math.radians(30 + i * 60)
        e = np.array((math.sin(a), -math.cos(a), 0))
        f.ast([e * 0.3 + (0, 0, 0.34), e * 0.56 + (0, 0, 0.36), e * 0.74 + (0, 0, 0.12), e * 0.86 + (0, 0, 0.015)], (0.12, 0.09, 0.06, 0.03), 0.05)
        f.glied((min(0.02 * e[0], e[0]), e[1] - 0.36, -0.05), (max(0.02 * e[0], e[0]) + 0.01, e[1] + 0.36, 0.36), 1 if i % 2 else -1)
    for s in (-1, 1):                                                       # Glupschaugen
        c = np.array((0.17 * s, -0.36, 0.66))
        f.ei(c, 0.115, 0.05)
        f.ei(c + (0.005 * s, -0.045, 0.005), 0.085, 0.0, licht=1.0)
        f.licht[-1] = (f.licht[-1][0], 1.0, 0.004)
        f.ast([c + (-0.09 * s, -0.09, 0.05), c + (0.09 * s, -0.05, 0.10)], (0.034, 0.03), 0.02)
    f.ei((0, -0.40, 0.42), (0.20, 0.16, 0.075), 0.02, weg=True)               # Maul mit Zähnchen
    for i in range(9):
        a = (i - 4) * 0.2
        o = np.array((0.185 * math.sin(a * 1.1), -0.41 + abs(a) * 0.05, 0.485 - abs(a) * 0.03))
        f.ast([o, o + (0, 0, -0.055)], (0.016, 0.003), 0.004, akzent=0.9)
        f.ast([o + (0.015, 0, -0.13 + abs(a) * 0.05), o + (0.015, 0, -0.08 + abs(a) * 0.03)], (0.014, 0.003), 0.004, akzent=0.9)
    for i in range(16 if mutter else 5):                                    # Nachwuchs auf Leib und Hut
        a = rng.uniform(0.7, 5.6)
        z = rng.uniform(0.3, 0.7)
        pilz(f, (0.42 * math.sin(a), -0.40 * math.cos(a), z), rng.uniform(0.07, 0.15 if mutter else 0.1), rng.uniform(0.12, 0.22), rng, 0.02, True)
    if mutter:
        for i in range(7):                                                  # Sporensäcke
            a = 1.0 + i * 0.7
            c = np.array((0.47 * math.sin(a), -0.44 * math.cos(a), 0.36 + 0.07 * (i % 3)))
            f.ei(c, rng.uniform(0.09, 0.14), 0.04, licht=0.55)
        for i in range(5):
            a = i * 1.26 + 0.4
            pilz(f, (0.42 * math.sin(a), -0.42 * math.cos(a), 1.33), rng.uniform(0.13, 0.2), rng.uniform(0.2, 0.32), rng, 0.03, True)
    f.verforme(lambda p: 0.012 * fbm(p * 8, 4, 5) + 0.006 * rauschen(p * np.array((24, 24, 5), np.float32), 9) * (p[:, 2] < 0.9))
    return f


def fels(f, c, h, rng, k=0.012, rot=None, **kw):
    """Behauener Block, schief gesetzt, mit abgeschlagenen Ecken."""
    r = dreh(*(rng.uniform(-9, 9) for _ in range(3)))
    r = r if rot is None else rot @ r
    f.kasten(c, h, 0.035, k, r, **kw)
    for _ in range(3):
        e = np.array([rng.choice((-1, 1)) for _ in range(3)])
        f.kasten(np.array(c) + r @ (np.array(h) * e * 1.14), np.array(h) * 0.42, 0.01, 0.01, r @ dreh(45, rng.uniform(20, 60), 45), weg=True)


def golem(art):
    """Steinwächter (mit oder ohne Saiten) oder Scherbengolem, der aus Kristallen besteht."""
    rng = random.Random({"stein": 41, "saiten": 42, "scherben": 43}[art])
    f = Feld((-1.2, -0.8, -0.03), (1.2, 0.8, 2.15), 0.0105)
    kristall = art == "scherben"

    def teil(c, h, rot=None):
        if not kristall:
            fels(f, c, h, rng, 0.012, rot)
            return
        n = max(4, int(sum(h) * 11))
        for _ in range(n):
            e = np.array([rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 1.1)])
            e /= np.linalg.norm(e)
            o = np.array(c) + np.array([rng.uniform(-.55, .55) for _ in range(3)]) * h
            l = float(np.mean(h)) * rng.uniform(1.1, 1.9)
            f.splitter(o - e * l * 0.35, e, l * rng.uniform(0.2, 0.32), l, rng.choice((5, 6)), rng.uniform(0.25, 0.5), 0.0, rng.uniform(0, 1), akzent=rng.choice((0, 0, 0.35, 0.8)))
        f.ei(c, np.array(h) * 0.72, 0.03)
    teil((0, 0.02, 1.33), (0.40, 0.27, 0.24))                                # Brust
    teil((0.0, 0.04, 0.98), (0.27, 0.21, 0.15))
    teil((0, 0.03, 0.80), (0.30, 0.22, 0.11))
    teil((0, -0.10, 1.71), (0.17, 0.18, 0.16))                               # Kopf
    if not kristall:
        fels(f, (0, -0.24, 1.80), (0.19, 0.08, 0.045), rng)                 # Brauenbalken
        fels(f, (0, -0.24, 1.585), (0.12, 0.07, 0.05), rng)
    for s in (-1, 1):
        f.ei((0.075 * s, -0.275, 1.72), (0.05, 0.05, 0.026), 0.01, dreh(y=14 * s), weg=True)
        f.ei((0.075 * s, -0.245, 1.72), (0.046, 0.04, 0.03), 0.0, licht=1.0)
        teil((0.56 * s, 0.03, 1.47), (0.19, 0.22, 0.17), dreh(y=12 * s))        # Schulter
        teil((0.71 * s, 0.0, 1.12), (0.125, 0.14, 0.19), dreh(y=-6 * s))
        teil((0.77 * s, -0.08, 0.76), (0.15, 0.17, 0.21), dreh(x=10))
        teil((0.78 * s, -0.14, 0.47), (0.18, 0.19, 0.14))                      # Faust
        teil((0.23 * s, 0.03, 0.58), (0.13, 0.15, 0.17))
        teil((0.26 * s, -0.01, 0.28), (0.145, 0.16, 0.15))
        teil((0.28 * s, -0.07, 0.085), (0.18, 0.25, 0.08))
        for a, b2, r in (((0.40 * s, 0.03, 1.4), (0.71 * s, 0.0, 1.0), 0.085), ((0.71 * s, 0, 1.05), (0.78 * s, -0.12, 0.5), 0.075), ((0.2 * s, 0.03, 0.8), (0.27 * s, -0.02, 0.15), 0.085)):
            f.ast([a, b2], (r, r), 0.01)                                    # Kern der Glieder
        lo, hi = sorted((0.03 * s, 0.47 * s))
        f.glied((lo, -0.6, -0.05), (hi, 0.6, 0.70), s)
        lo, hi = sorted((0.5 * s, 1.2 * s))
        f.glied((lo, -0.7, 0.2), (hi, 0.6, 1.35), -s)
    f.ast([(0, 0.03, 0.75), (0, 0.02, 1.4), (0, -0.05, 1.7)], (0.13, 0.15, 0.10), 0.01)
    # Kern in der Brust
    f.ei((0, -0.30, 1.33), (0.13, 0.13, 0.13), 0.012, weg=True)
    f.ei((0, -0.20, 1.33), 0.10, 0.0, licht=1.0)
    if art == "saiten":
        f.ring((0, -0.27, 1.33), 0.155, 0.02, (0, 1, 0), 0.006, akzent=0.9)
        for i in range(7):                                                  # Harfe quer über Brust und Rücken
            x = -0.27 + i * 0.09
            if abs(x) > 0.05:
                f.zylinder((x, -0.335, 1.06), (x * 1.15, -0.335, 1.56), 0.0095, 0.002, akzent=1.0, licht=0.35)
        for z in (1.055, 1.565):
            f.ast([(-0.36, -0.32, z), (0, -0.35, z), (0.36, -0.32, z)], (0.028, 0.034, 0.028), 0.012, akzent=0.6)
        for s in (-1, 1):                                                   # Stimmgabel-Hörner
            f.ast([(0.13 * s, -0.05, 1.82), (0.22 * s, 0.0, 1.95), (0.2 * s, 0.02, 2.1)], (0.042, 0.034, 0.024), 0.02, akzent=0.8)
    if not kristall:
        for i in range(22):                                                 # Runenrillen, glimmen
            s, a = rng.choice((-1, 1)), rng.uniform(-0.3, 0.3)
            c = np.array(rng.choice(((0.56 * s, -0.20, 1.47), (0.77 * s, -0.25, 0.78), (0.26 * s, -0.18, 0.32), (0.24 * s, -0.25, 1.2))))
            c = c + (rng.uniform(-.07, .07), 0, rng.uniform(-.1, .1))
            e = rng.choice(((0.07, 0, 0), (0, 0, 0.08), (0.05, 0, 0.06)))
            f.ast([c - e, c + e], (0.0135, 0.0135), 0.0, weg=True)
            f.licht.append((lambda q, m=c.astype(np.float32), l=float(np.linalg.norm(e)): np.linalg.norm((q - m) * np.array((1, 0.45, 1), np.float32), axis=-1) - l * 0.7, 0.0, 0.02))
        f.verforme(lambda p: 0.013 * fbm(p * 7, 4, 5) - 0.016 * np.clip(1 - np.abs(rauschen(p * 5 + fbm(p * 6, 2, 4)[:, None], 6)) * 12, 0, 1))
    return f


def erzkriecher():
    """Bergassel: Panzerringe, Erzkristalle, sechs Beine, Zangen."""
    rng = random.Random(51)
    f = Feld((-1.1, -1.35, -0.03), (1.1, 1.25, 1.3), 0.0098)
    for i in range(7):
        y = -0.52 + i * 0.235
        b = (0.40, 0.50, 0.56, 0.57, 0.52, 0.42, 0.27)[i]
        f.ei((0, y, 0.40), (b, 0.21, 0.34 * (0.75 + b * 0.5)), 0.006, dreh(x=-16))
        f.ei((0, y + 0.03, 0.36), (b * 1.07, 0.13, 0.2), 0.008)
    f.ei((0, 0.15, 0.33), (0.4, 0.8, 0.2), 0.03)
    f.ei((0, -0.80, 0.38), (0.29, 0.24, 0.20), 0.03)                          # Kopf
    f.ei((0, -0.78, 0.50), (0.33, 0.26, 0.12), 0.01, dreh(x=10))
    for s in (-1, 1):
        f.ast([(0.17 * s, -0.93, 0.32), (0.32 * s, -1.10, 0.29), (0.24 * s, -1.27, 0.27), (0.07 * s, -1.30, 0.26)], (0.07, 0.058, 0.036, 0.008), 0.03, akzent=0.25)
        for i in range(3):
            c = np.array((0.11 * s + 0.045 * i * s, -0.985 + i * 0.05, 0.43 + 0.012 * i))
            f.ei(c, 0.034 - i * 0.006, 0.004, licht=1.0)
        f.ast([(0.14 * s, -0.95, 0.52), (0.30 * s, -1.12, 0.74), (0.5 * s, -1.2, 0.80)], (0.02, 0.013, 0.006), 0.01)
        for i in range(3):
            y = -0.36 + i * 0.42
            v = (-0.16, 0.0, 0.18)[i]
            f.ast([(0.42 * s, y, 0.30), (0.78 * s, y + v * 0.6, 0.50), (0.95 * s, y + v, 0.16), (1.02 * s, y + v * 1.2, 0.0)], (0.085, 0.062, 0.042, 0.010), 0.03)
            f.ei((0.78 * s, y + v * 0.6, 0.50), 0.075, 0.02)
            lo, hi = sorted((0.42 * s, 1.1 * s))
            f.glied((lo, y - 0.2, -0.05), (hi, y + 0.21, 0.52), s if i % 2 else -s)
    for _ in range(46):                                                     # Erz bricht aus dem Panzer
        y, x = rng.uniform(-0.45, 0.85), rng.uniform(-0.34, 0.34)
        z = 0.36 + 0.36 * math.sqrt(max(0, 1 - (x / 0.55) ** 2)) * (1 - 0.35 * max(0, y))
        l = rng.uniform(0.1, 0.3) * (1.2 - abs(x))
        f.splitter((x, y, z - 0.05), (x * 1.6 + rng.uniform(-.25, .25), 0.35 + rng.uniform(-.2, .3), 1), l * 0.22, l, rng.choice((5, 6)), 0.4, 0.004, rng.uniform(0, 1), akzent=1.0, licht=0.45 if rng.random() < 0.4 else 0.0)
    f.verforme(lambda p: 0.011 * fbm(p * 8, 4, 5) - 0.01 * np.clip(1 - np.abs(rauschen(p * 6, 6)) * 9, 0, 1))
    return f


def glasnatter():
    """Gläserne Natter: gewundener Leib, aufgerichteter Hals, Nackenschild, Kristallkamm."""
    rng = random.Random(61)
    f = Feld((-0.75, -1.15, -0.03), (0.75, 1.75, 1.45), 0.0092)
    pts = [(0.0, -0.62, 1.02), (0.0, -0.52, 0.82), (0.02, -0.32, 0.55), (0.04, -0.16, 0.28), (0.12, 0.02, 0.13)]
    for t in np.linspace(0, 1, 22)[1:]:
        pts.append((0.12 + 0.34 * math.sin(t * 9.2) * (1 - 0.35 * t) - 0.12 * t, 0.02 + 1.55 * t, 0.115 * (1 - 0.6 * t)))
    rad = [0.085, 0.098, 0.115, 0.128, 0.13] + [0.13 * (1 - t) ** 0.7 + 0.012 for t in np.linspace(0, 1, 22)[1:]]
    f.ast(pts, rad, 0.05)
    f.ei((0, -0.70, 1.09), (0.115, 0.20, 0.075), 0.05, dreh(x=6))              # Kopf
    f.ei((0, -0.86, 1.07), (0.075, 0.10, 0.045), 0.04)
    f.ast([(-0.10, -0.80, 1.06), (0, -0.97, 1.055), (0.10, -0.80, 1.06)], (0.009,) * 3, 0.006, weg=True)
    for s in (-1, 1):
        f.ei((0.082 * s, -0.80, 1.115), 0.026, 0.0, licht=1.0)
        f.licht[-1] = (f.licht[-1][0], 1.0, 0.005)
        f.ast([(0.06 * s, -0.86, 1.14), (0.10 * s, -0.73, 1.155)], (0.016, 0.02), 0.012)
        f.ast([(0.035 * s, -0.94, 1.05), (0.033 * s, -0.95, 0.985)], (0.011, 0.003), 0.004, akzent=1.0)
        for i in range(6):                                                  # Nackenschild aus Glasrippen
            z = 1.02 - i * 0.075
            f.splitter((0.05 * s, -0.56 + i * 0.05, z), (0.9 * s, 0.45, 0.35 - i * 0.11), 0.024, 0.30 - abs(i - 2) * 0.045, 4, 0.7, 0.012, akzent=0.9)
            f.ei((0.13 * s, -0.53 + i * 0.05, z + 0.02), (0.12, 0.014, 0.055), 0.016, dreh(y=-16 * s, z=24 * s), akzent=0.5)
    for i, (p, r) in enumerate(zip(pts, rad)):
        if i > 1:
            f.splitter(np.array(p) + (0, 0.02, r * 0.6), (0, 0.5, 1), r * 0.24, r * 1.5, 4, 0.7, 0.008, akzent=1.0)
    # Schuppen: versetztes Rautenmuster
    f.verforme(lambda p: 0.006 * np.abs(np.sin(p[:, 1] * 62 + p[:, 2] * 40) * np.sin(p[:, 0] * 62 - p[:, 2] * 40)) + 0.004 * fbm(p * 9, 2, 5))
    return f


def mensch(f, breit=1.0, arm=((0.30, 0.0, 1.38), (0.38, 0.03, 1.10), (0.40, -0.08, 0.84)), k=0.05, schmal=1.0):
    """Schlichte Menschengestalt als Grundlage: Rumpf, Hals, Kopf, Glieder."""
    f.ei((0, 0.0, 1.27), (0.19 * breit, 0.125, 0.21), k).ei((0, 0.0, 1.03), (0.145 * breit, 0.105, 0.17), 0.08).ei((0, 0.01, 0.90), (0.165 * breit, 0.12, 0.12), 0.07)
    f.ast([(0, 0.01, 1.42), (0, -0.01, 1.56)], (0.062, 0.054), 0.04)
    f.ei((0, -0.02, 1.68), (0.092, 0.112, 0.132), 0.025)
    for s in (-1, 1):
        q = [np.array(p) * (s, 1, 1) for p in arm]
        f.ei((0.215 * s * breit, 0, 1.39), 0.078, 0.05)
        f.ast([(0.215 * s * breit, 0, 1.38)] + q[1:], (0.062 * schmal, 0.046 * schmal, 0.034 * schmal), 0.03)
        f.ei(q[-1] + (0, -0.01, -0.05), (0.036, 0.045, 0.06), 0.02)
        for i in range(4):
            o = q[-1] + ((i - 1.5) * 0.019, -0.02, -0.09)
            f.ast([o, o + (0.0, -0.012, -0.05), o + (0, -0.03, -0.095)], (0.0125, 0.011, 0.007), 0.006)
        f.ast([(0.095 * s, 0.01, 0.88), (0.11 * s, -0.01, 0.50), (0.115 * s, 0.02, 0.10)], (0.092 * schmal, 0.06 * schmal, 0.042 * schmal), 0.04)
        f.ei((0.12 * s, -0.05, 0.045), (0.05, 0.125, 0.045), 0.025)
        lo, hi = sorted((0.012 * s, 0.25 * s))
        f.glied((lo, -0.4, -0.05), (hi, 0.4, 0.80), s)
        lo, hi = sorted((0.255 * s, 0.7 * s))
        f.glied((lo, -0.5, 0.5), (hi, 0.4, 1.30), -s)
    return f


def marionette():
    """Gliederpuppe aus Holz in Flickenkittel, Kugelgelenke, gemaltes Lächeln, gerissene Fäden nach oben."""
    rng = random.Random(71)
    f = Feld((-0.8, -0.6, -0.03), (0.8, 0.5, 2.5), 0.0078)
    hand = ((0.30, 0, 1.38), (0.47, -0.02, 1.20), (0.50, -0.26, 1.34))
    mensch(f, 0.95, hand, 0.03, 0.85)
    for s in (-1, 1):
        for p, r in (((0.47 * s, -0.02, 1.20), 0.056), ((0.50 * s, -0.25, 1.33), 0.043), ((0.22 * s, 0, 1.385), 0.082), ((0.11 * s, -0.01, 0.50), 0.074), ((0.115 * s, 0.015, 0.13), 0.054)):
            f.ei(p, r, 0.004, akzent=0.15)                                  # Kugelgelenke
            f.ring(p, r, 0.006, (0.3, 0.1, 1), 0.002)
        f.ei((0.038 * s, -0.128, 1.70), (0.027, 0.03, 0.03), 0.006, weg=True)
        f.ei((0.038 * s, -0.112, 1.70), 0.018, 0.0, licht=1.0)
        f.ei((0.055 * s, -0.112, 1.645), (0.02, 0.012, 0.018), 0.004, akzent=0.9)   # rote Bäckchen
    f.ast([(-0.052, -0.112, 1.645), (-0.028, -0.128, 1.617), (0.028, -0.128, 1.617), (0.052, -0.112, 1.645)], (0.007,) * 4, 0.003, weg=True)
    for s in (-1, 1):
        f.ast([(0.03 * s, -0.125, 1.61), (0.032 * s, -0.10, 1.555)], (0.005, 0.005), 0.0, weg=True)      # Kieferspalt
    f.ast([(0, -0.13, 1.685), (0, -0.165, 1.665)], (0.012, 0.014), 0.008)
    # Kittel
    f.drehkoerper([(0.0, 1.40), (0.17, 1.40), (0.195, 1.2), (0.18, 1.02), (0.25, 0.80), (0.30, 0.66), (0.285, 0.655), (0.0, 0.75)], k=0.02)
    f.ring((0, 0, 1.0), 0.186, 0.018, k=0.008, akzent=0.6)
    for i in range(11):
        a, z = rng.uniform(0, 6.28), rng.uniform(0.75, 1.32)
        r = float(np.interp(z, (0.66, 0.8, 1.02, 1.2, 1.4), (0.30, 0.25, 0.185, 0.198, 0.17)))
        f.kasten((r * math.sin(a), -r * math.cos(a), z), (0.05, 0.012, 0.05), 0.006, 0.003, dreh(z=math.degrees(a)) @ dreh(y=rng.uniform(-25, 25)), akzent=rng.choice((0.35, 0.7)))
    for i in range(60):                                                     # Strohhaar
        a, q = rng.uniform(0.9, 5.4), rng.uniform(0.0, 0.8)
        o = np.array((0.09 * math.sin(a) * (0.4 + q), -0.02 - 0.10 * math.cos(a) * (0.4 + q), 1.80 - 0.07 * q))
        f.ast([o, o + (0.05 * math.sin(a), -0.05 * math.cos(a), 0.0), o + (0.07 * math.sin(a), -0.07 * math.cos(a), -0.14)], (0.012, 0.011, 0.004), 0.004, akzent=0.4)
    f.verforme(lambda p: 0.0035 * rauschen(p * np.array((60, 60, 7), np.float32), 4) + 0.012 * np.sin(np.arctan2(p[:, 0], -p[:, 1]) * 13) * np.clip((0.95 - p[:, 2]) * 4, 0, 1) * (p[:, 2] > 0.6) * (np.hypot(p[:, 0], p[:, 1]) > 0.19))
    for p, l in (((0.50, -0.27, 1.27), 1.0), ((-0.50, -0.27, 1.27), 1.05), ((0, -0.02, 1.80), 0.6), ((0.22, 0.0, 1.45), 0.8), ((-0.22, 0.0, 1.45), 0.75)):
        o = np.array(p)
        f.ast([o, o * (0.75, 0.6, 1) + (0, 0, l * 0.55), o * (0.45, 0.3, 1) + (0, 0, l)], (0.0085, 0.0085, 0.006), 0.002, licht=0.55)
    return f


def blassling():
    """Porzellanglatt, kein Gesicht, nur ein runder Mund; aus dem Leib ragen Scherben verlorener Dinge."""
    rng = random.Random(81)
    f = Feld((-0.75, -0.6, -0.03), (0.75, 0.6, 1.95), 0.0085)
    mensch(f, 0.85, ((0.27, 0, 1.36), (0.36, 0.03, 0.98), (0.37, -0.10, 0.58)), 0.05, 0.78)
    f.ei((0, -0.03, 1.70), (0.105, 0.125, 0.165), 0.03)
    f.ei((0, -0.145, 1.645), (0.036, 0.05, 0.046), 0.018, weg=True)
    f.ring((0, -0.137, 1.645), 0.042, 0.009, (0, 1, 0.2), 0.012)
    f.licht.append((lambda p: np.linalg.norm(p - np.array((0, -0.09, 1.645), np.float32), axis=-1) - 0.03, 0.6, 0.015))
    for i in range(7):                                                      # Rippen
        z = 1.36 - i * 0.048
        for s in (-1, 1):
            f.ast([(0.015 * s, -0.115, z - 0.02), (0.11 * s, -0.098, z), (0.165 * s, -0.01, z + 0.03)], (0.009, 0.012, 0.009), 0.014)
    for i in range(16):                                                     # Sprünge im Porzellan
        p = f.oberflaeche(rng, 1, lambda q: q[:, 2] > 0.5)[0]
        for _ in range(3):
            n = p + np.array([rng.uniform(-.09, .09), rng.uniform(-.03, .03), rng.uniform(-.1, .1)])
            f.ast([p, n], (0.0065, 0.005), 0.0, weg=True)
            p = n
    for i in range(34):                                                     # Scherben auf Schultern und Rücken
        s = rng.choice((-1, 1))
        o = np.array((rng.uniform(0.02, 0.22) * s, rng.uniform(0.04, 0.10), rng.uniform(1.0, 1.44)))
        f.splitter(o, (rng.uniform(-.7, .7) + 0.3 * s, 1.0, rng.uniform(-0.2, 1.0)), rng.uniform(0.016, 0.036), rng.uniform(0.10, 0.25), rng.choice((3, 4, 5)), 0.7, 0.003, rng.uniform(0, 1), akzent=rng.choice((0.4, 1.0)))
    for s, z in ((-1, 1.18), (1, 1.32)):                                    # Löffel und Schlüssel
        o = np.array((0.12 * s, 0.09, z))
        e = np.array((0.35 * s, 0.75, 0.5))
        f.ast([o, o + e * 0.3], (0.010, 0.009), 0.003, akzent=0.8)
        if s < 0:
            f.ei(o + e * 0.36, (0.036, 0.05, 0.022), 0.004, dreh(x=35), akzent=0.8)
        else:
            f.ring(o + e * 0.35, 0.036, 0.010, (1, 0, 0), 0.003, akzent=0.8)
    return f


def echogestalt():
    """Klangschatten in Robe: Kapuze ohne Gesicht, Saum zerfließt in Fetzen, Notenlinien umkreisen den Leib."""
    rng = random.Random(91)
    f = Feld((-0.8, -0.75, -0.03), (0.8, 0.8, 1.95), 0.0088)
    f.drehkoerper([(0, 1.50), (0.10, 1.49), (0.22, 1.40), (0.23, 1.2), (0.19, 1.0), (0.26, 0.6), (0.38, 0.22), (0.36, 0.2), (0.0, 0.5)], k=0.0)
    f.ei((0, 0.02, 1.68), (0.155, 0.185, 0.20), 0.08).ei((0, 0.14, 1.74), (0.08, 0.15, 0.09), 0.06, dreh(x=-20))
    f.ei((0, -0.15, 1.655), (0.098, 0.14, 0.135), 0.02, weg=True)
    for s in (-1, 1):
        f.ei((0.038 * s, -0.10, 1.675), (0.022, 0.02, 0.011), 0.0, dreh(y=16 * s), licht=1.0)
        f.ast([(0.21 * s, 0, 1.37), (0.36 * s, 0.0, 1.12), (0.34 * s, -0.22, 0.98)], (0.10, 0.10, 0.13), 0.05)     # weite Ärmel
        f.ei((0.335 * s, -0.33, 0.95), (0.085, 0.10, 0.09), 0.02, weg=True)
        for i in range(4):
            o = np.array((0.335 * s + (i - 1.5) * 0.025, -0.28, 0.95))
            f.ast([o + (0, 0.05, 0.01), o + (0, -0.05, 0.0), o + (0, -0.11, -0.04)], (0.016, 0.012, 0.004), 0.006, akzent=0.8, licht=0.3)
        lo, hi = sorted((0.24 * s, 0.7 * s))
        f.glied((lo, -0.6, 0.6), (hi, 0.4, 1.3), -s * 0.6)
    for i in range(30):                                                     # Saumfetzen
        a = i * 2 * math.pi / 30
        r, l = 0.35, rng.uniform(0.08, 0.2)
        o = np.array((r * math.sin(a), -r * math.cos(a), 0.27))
        f.ast([o, o * (1.08, 1.08, 1) + (0, 0, -l * 0.6), o * (1.2, 1.2, 1) + (0, 0.03, -l)], (0.034, 0.026, 0.006), 0.03)
    f.verforme(lambda p: 0.026 * np.sin(np.arctan2(p[:, 0], -p[:, 1]) * 11 + 1.5 * fbm(p * 3, 2, 3)) * np.clip((1.15 - p[:, 2]) * 1.3, 0, 1) * (np.hypot(p[:, 0], p[:, 1]) > 0.12) + 0.008 * fbm(p * 7, 3, 5))
    for j, (z0, r) in enumerate(((0.62, 0.50), (1.06, 0.47))):              # leuchtende Notenbänder
        for k in range(3):
            pts = [(r * math.sin(a), -r * math.cos(a), z0 + 0.035 * k + 0.07 * math.sin(a * 2 + j)) for a in np.linspace(0.4 + j * 2, 5.4 + j * 2, 30)]
            f.ast(pts, [0.0075] * 30, 0.0, licht=0.7)
        for i in range(7):
            a = 0.7 + j * 2 + i * 0.68
            c = np.array((r * math.sin(a), -r * math.cos(a), z0 + 0.035 * (i % 3) + 0.07 * math.sin(a * 2 + j)))
            f.ei(c, (0.024, 0.024, 0.017), 0.004, licht=1.0).ast([c + (0.02 * math.cos(a), 0.02 * math.sin(a), 0), c + (0.02 * math.cos(a), 0.02 * math.sin(a), 0.11)], (0.0075, 0.0075), 0.002, licht=1.0)
    return f


# Name: (Bau, Materialplatz = MI_Akad_Kreatur… aus build_kreaturen.py)
def hase():
    """Verwandlung ("critter"): Hase in echter Größe, sitzt auf den Hinterläufen."""
    rng = random.Random(41)
    f = Feld((-0.24, -0.36, -0.02), (0.24, 0.34, 0.68), 0.0042)
    f.ei((0, 0.10, 0.17), (0.115, 0.15, 0.14))
    f.ei((0, -0.04, 0.20), (0.085, 0.13, 0.11), 0.06)
    f.ei((0, -0.13, 0.20), (0.062, 0.06, 0.085), 0.04, akzent=0.6)      # helle Brust
    f.ast([(0, -0.10, 0.25), (0, -0.17, 0.33)], [0.06, 0.05], 0.05)
    f.ei((0, -0.20, 0.36), (0.056, 0.078, 0.058), 0.03, dreh(x=12))
    f.ei((0, -0.265, 0.342), (0.034, 0.035, 0.03), 0.02, akzent=0.7)     # Schnauze
    f.ei((0, -0.299, 0.352), (0.009, 0.007, 0.007), 0.004)
    f.ei((0, 0.25, 0.17), 0.045, 0.012, akzent=1.0)                      # Blume
    for s in (-1, 1):
        f.ast([(s * 0.026, -0.165, 0.40), (s * 0.045, -0.125, 0.50), (s * 0.055, -0.10, 0.60)], [0.017, 0.027, 0.011], 0.012)
        f.ast([(s * 0.030, -0.188, 0.42), (s * 0.050, -0.158, 0.50), (s * 0.058, -0.128, 0.58)], [0.006, 0.017, 0.005], 0.004, weg=True)
        f.ei((s * 0.049, -0.225, 0.372), (0.013, 0.016, 0.016), 0.003, licht=0.12)
        f.ei((s * 0.040, -0.262, 0.335), (0.022, 0.024, 0.020), 0.012, akzent=0.6)
        f.ei((s * 0.088, 0.10, 0.12), (0.052, 0.105, 0.095), 0.03)       # Keule
        f.ast([(s * 0.095, 0.13, 0.03), (s * 0.095, -0.03, 0.022)], [0.026, 0.021], 0.02, akzent=0.3)
        f.ast([(s * 0.048, -0.11, 0.18), (s * 0.046, -0.13, 0.09), (s * 0.044, -0.155, 0.02)], [0.036, 0.022, 0.019], 0.02, akzent=0.3)
    f.pelz = (52000, 0.030, 0.0021, lambda p: np.where(p[:, 2] > 0.42, 0.35, np.where(p[:, 1] < -0.24, 0.4, 1.0)) * np.clip(p[:, 2] / 0.06, 0.2, 1),
              lambda p: np.where((p[:, 2] > 0.41)[:, None], (0, 0.2, 1.0), (0, 0.9, -0.35)))
    return f


def eis():
    """Eingefroren: Kristalle wachsen vom Boden um die Figur (Radius 0,5, Höhe 2)."""
    rng = random.Random(9)
    f = Feld((-0.95, -0.95, -0.03), (0.95, 0.95, 2.1), 0.0125)
    for i in range(26):
        a = i * 2.39996
        r = 0.30 + 0.24 * rng.random()
        l = (1.55 if i % 5 == 0 else rng.uniform(0.35, 1.05)) * (1.15 - r * 0.5)
        kipp = rng.uniform(0.10, 0.42)
        f.splitter((r * math.cos(a), r * math.sin(a), -0.02), (kipp * math.cos(a + rng.uniform(-0.5, 0.5)), kipp * math.sin(a), 1), rng.uniform(0.06, 0.13) * (0.7 + l * 0.35), l, rng.choice((5, 6, 6)), rng.uniform(0.18, 0.35), dreh0=rng.uniform(0, 1))
    return f


MODELLE = {"Moorkoenigin": (lambda: kroete(True), "KreaturHaut"), "Kroete": (kroete, "KreaturHaut"), "Seeglocke": (glocke, "KreaturBronze"),
           "Wurzelvater": (wurzelvater, "KreaturBorke"), "Schmelzer": (schmelzer, "KreaturEisen"),
           "Hund": (lambda: vierbeiner("hund"), "KreaturFell"), "Fuchs": (lambda: vierbeiner("fuchs"), "KreaturFell"),
           "Echohund": (lambda: vierbeiner("echo"), "KreaturFell"), "Baer": (lambda: vierbeiner("baer"), "KreaturFell"),
           "Pilzbrut": (pilzbrut, "KreaturHaut"), "Pilzmutter": (lambda: pilzbrut(True), "KreaturHaut"),
           "Steinwache": (lambda: golem("stein"), "KreaturStein"), "Klangwaechter": (lambda: golem("saiten"), "KreaturStein"),
           "Scherbengolem": (lambda: golem("scherben"), "KreaturGlatt"), "Erzkriecher": (erzkriecher, "KreaturStein"),
           "Glasnatter": (glasnatter, "KreaturSchlange"), "Marionette": (marionette, "KreaturHolz"),
           "Blassling": (blassling, "KreaturHaut"), "Echogestalt": (echogestalt, "KreaturMatt"),
           "Hase": (hase, "KreaturFell"), "Eis": (eis, "KreaturGlatt")}


# ---------- Ausgabe ----------

FARBEN = {"Moorkoenigin": ("2E3A26", "8FD860", "C8FF60"), "Kroete": ("3A4A30", "8FD860", "C8FFB0"), "Seeglocke": ("6A5A34", "E8C870", "9AF0FF"),
          "Wurzelvater": ("3E2E1E", "8FA85A", "8A4DFF"), "Schmelzer": ("2A2420", "FF5A1E", "FFA040"),
          "Hund": ("5A4030", "C89A6A", "FFD080"), "Fuchs": ("DCEBF5", "9AD8FF", "FF4040"), "Echohund": ("D8E8E4", "40FFD0", "40FFD0"), "Baer": ("5A4028", "8FA85A", "FFC860"),
          "Pilzbrut": ("8A6A4A", "C9E06A", "F4FFB0"), "Pilzmutter": ("6A4A38", "B6D458", "F4FFB0"), "Steinwache": ("8C8476", "FFD27A", "FFD27A"), "Klangwaechter": ("6A6A70", "8AD8FF", "BFE8FF"),
          "Scherbengolem": ("5A88A8", "D0F0FF", "FFFFFF"), "Erzkriecher": ("5A5048", "FF7A30", "FFB060"), "Glasnatter": ("7AB8B0", "BFF0E8", "FFFFFF"), "Marionette": ("8A6A48", "F0C8E0", "F0C8E0"),
          "Blassling": ("E8E8EC", "B0B0C0", "101014"), "Echogestalt": ("12301F", "8CFFB8", "D8FFE6"),
          "Hase": ("7A5A3C", "E8D8C0", "100804"), "Eis": ("6AA8D0", "E0F6FF", "FFFFFF")}


def bild(obs, ziel):
    """Vorschau: jede Kreatur von schräg vorne, seitlich und hinten."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = 24, True
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "OPTIX"
        p.get_devices()
        for d in p.devices:
            d.use = True
        s.cycles.device = "GPU"
    except Exception as e:
        print("ohne GPU:", e)
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.42, 0.55, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    for rot, e in (((50, 0, -35), 4.0), ((60, 0, 150), 2.0)):
        l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
        l.data.energy, l.data.angle, l.rotation_euler = e, 0.1, [math.radians(a) for a in rot]
        s.collection.objects.link(l)
    lin = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)) + (1,)
    for i, ob in enumerate(obs):
        m = bpy.data.materials.new(ob.name)
        m.use_nodes = True
        nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
        vc, sep = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeSeparateColor")
        vc.layer_name = "Col"
        nt.links.new(vc.outputs[0], sep.inputs[0])
        f = FARBEN.get(ob.name, FARBEN["Kroete"])
        mix, hell = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix")
        for n in (mix, hell):
            n.data_type = "RGBA"
        mix.inputs[6].default_value, mix.inputs[7].default_value = lin(f[0]), lin(f[1])
        nt.links.new(sep.outputs[1], mix.inputs[0])
        hell.blend_type = "MULTIPLY"
        hell.inputs[0].default_value = 1
        nt.links.new(mix.outputs[2], hell.inputs[6])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.12, 0.12, 0.12, 1), (2.2, 2.2, 2.2, 1)
        nt.links.new(sep.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], hell.inputs[7])
        nt.links.new(hell.outputs[2], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.45
        b.inputs["Metallic"].default_value = 0.8 if ob.name in ("Seeglocke", "Schmelzer") else 0.0
        b.inputs["Emission Color"].default_value = lin(f[2])
        mal = nt.nodes.new("ShaderNodeMath")
        mal.operation = "MULTIPLY"
        mal.inputs[1].default_value = 4
        nt.links.new(sep.outputs[2], mal.inputs[0])
        nt.links.new(mal.outputs[0], b.inputs["Emission Strength"])
        ob.data.materials.append(m)
        for j, z in enumerate((-28, 75, 170)):
            k = ob if j == 0 else bpy.data.objects.new(ob.name + str(j), ob.data)
            if j:
                s.collection.objects.link(k)
            k.location, k.rotation_euler = (j * 2.9 + (i % 2) * 9.2, 0, -(i // 2) * 2.75), (0, 0, math.radians(z))
    zeilen, spalten = (len(obs) + 1) // 2, min(2, len(obs))
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    s.camera, c.data.type = c, "ORTHO"
    breite, hoehe = (9.2 * spalten, 2.75 * zeilen)
    c.data.ortho_scale = max(breite, hoehe)
    m = np.array((-1.6 + breite / 2, 0, 2.55 - hoehe / 2))
    c.location, c.rotation_euler = tuple(m + (0, -20 * math.cos(0.12), 20 * math.sin(0.12))), (math.pi / 2 - 0.12, 0, 0)
    s.render.resolution_x, s.render.resolution_y = 1900, int(1900 * hoehe / breite)
    s.view_settings.view_transform = "AgX"
    s.render.filepath = ziel
    s.render.image_settings.file_format = "JPEG"
    bpy.ops.render.render(write_still=True)


def main():
    ziel = os.path.abspath(ARGS[0])
    os.makedirs(ziel, exist_ok=True)
    namen = [a for a in ARGS[1:] if a in MODELLE] or list(MODELLE)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = []
    for n in namen:
        ob = MODELLE[n][0]().netz(n)
        obs.append(ob)
        d = np.array([v.co for v in ob.data.vertices])
        print("KREATUR %s: %d Dreiecke, %s bis %s" % (n, sum(len(p.vertices) - 2 for p in ob.data.polygons), d.min(0).round(2), d.max(0).round(2)))
        assert len(ob.data.polygons) > 5000 and abs(d[:, 2].min()) < 0.35, n
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        ob.data.materials.append(bpy.data.materials.get(MODELLE[n][1]) or bpy.data.materials.new(MODELLE[n][1]))
        bpy.ops.export_scene.fbx(filepath=os.path.join(ziel, "SM_Kreatur_%s.fbx" % n), use_selection=True, colors_type="LINEAR", prioritize_active_color=True, mesh_smooth_type="FACE", use_mesh_modifiers=False)
        ob.data.materials.clear()
    if "bild" in ARGS:
        bild(obs, os.path.join(ziel, "kreaturen.jpg"))


main()
