"""Spielfigur-Baukasten, Grundlage: lädt die aus Unreal exportierten Meshes (.lokal/figur/*.fbx),
passt sie an das UEFN-Skelett an und stellt Werkzeuge für Kleidung, Haare und Köpfe bereit.

Achsen in Blender: vorn = -Y, links = +X, oben = +Z, Meter.
"""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ORDNER = Path(bpy.path.abspath("//")) if bpy.data.filepath else Path.cwd()
FINGER = ("thumb", "index", "middle", "ring", "pinky")
MATERIALIEN = ("Stoff1", "Stoff2", "Stoff3", "Leder", "Metall", "Haut", "Haar", "Glas", "Quarz")


class Teil:
    """Dreiecksnetz mit Gewichten: v (n,3), t (m,3), w (n,B), m (m) Material je Dreieck, uv (m,3,2)."""

    def __init__(self, v, t, w, m=None, uv=None):
        self.v = np.asarray(v, float)
        self.t = np.asarray(t, int).reshape(-1, 3)
        self.w = np.asarray(w, np.float32)
        self.m = np.zeros(len(self.t), int) if m is None else np.asarray(m, int)
        self.uv = np.zeros((len(self.t), 3, 2)) if uv is None else np.asarray(uv, float)

    def kopie(self):
        return Teil(self.v.copy(), self.t.copy(), self.w.copy(), self.m.copy(), self.uv.copy())

    def normalen(self):
        a, b, c = (self.v[self.t[:, i]] for i in range(3))
        fn = np.cross(b - a, c - a)
        n = np.zeros_like(self.v)
        for i in range(3):
            np.add.at(n, self.t[:, i], fn)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    def nur(self, maske_v=None, maske_t=None):
        """Teilnetz: Dreiecke, deren Ecken alle in maske_v liegen (oder maske_t)."""
        mt = np.ones(len(self.t), bool) if maske_t is None else maske_t
        if maske_v is not None:
            mt = mt & maske_v[self.t].all(1)
        t = self.t[mt]
        benutzt = np.unique(t)
        neu = -np.ones(len(self.v), int)
        neu[benutzt] = np.arange(len(benutzt))
        return Teil(self.v[benutzt], neu[t], self.w[benutzt], self.m[mt], self.uv[mt])

    def schneiden(self, feld):
        """Teilt Dreiecke entlang der Nulllinie eines Punktfelds. Rückgabe: (Netz, Maske Dreiecke mit feld > 0)."""
        f = np.asarray(feld, float).copy()
        f[np.abs(f) < 1e-7] = 1e-7
        v, w, f = list(self.v), list(self.w), list(f)
        neu, t, m, uv, plus_ = {}, [], [], [], []

        def mitte(a, b):
            k = (min(a, b), max(a, b))
            if k not in neu:
                q = f[a] / (f[a] - f[b])
                v.append(v[a] + (v[b] - v[a]) * q); w.append(w[a] + (w[b] - w[a]) * q); f.append(0.0)
                neu[k] = len(v) - 1
            return neu[k]
        for i, (a, b, c) in enumerate(self.t):
            z = [f[a] > 0, f[b] > 0, f[c] > 0]
            if all(z) or not any(z):
                t.append((a, b, c)); m.append(self.m[i]); uv.append(self.uv[i]); plus_.append(z[0])
                continue
            e, u = [a, b, c], self.uv[i]
            k = next(j for j in range(3) if z[j] != z[(j + 1) % 3] and z[j] != z[(j + 2) % 3])
            p, q, r = e[k], e[(k + 1) % 3], e[(k + 2) % 3]
            up, uq, ur = u[k], u[(k + 1) % 3], u[(k + 2) % 3]
            pq, pr = mitte(p, q), mitte(p, r)
            a1, a2 = f[p] / (f[p] - f[q]), f[p] / (f[p] - f[r])
            u1, u2 = up + (uq - up) * a1, up + (ur - up) * a2
            for d, x, s in (((p, pq, pr), (up, u1, u2), z[k]), ((pq, q, r), (u1, uq, ur), not z[k]), ((pq, r, pr), (u1, ur, u2), not z[k])):
                t.append(d); m.append(self.m[i]); uv.append(x); plus_.append(s)
        return Teil(v, t, w, m, uv), np.array(plus_)

    def ohne(self, feld):
        """Schneidet alles weg, wo feld > 0 ist (glatte Kante)."""
        x, p = self.schneiden(feld)
        return x.nur(maske_t=~p)

    def faerben(self, feld, mat):
        x, p = self.schneiden(feld)
        x.m[p] = mat
        return x

    def band(self, werte, lo, hi, mat):
        """Streifen lo < werte < hi färben, auch wenn er schmaler ist als die Dreiecke."""
        x, _ = self.schneiden(werte(self) - lo)
        x, _ = x.schneiden(hi - werte(x))
        q = werte(x)[x.t].mean(1)
        x.m[(q > lo) & (q < hi)] = mat
        return x

    def verschweisst(self, eps=1e-5):
        k = np.round(self.v / eps).astype(np.int64)
        _, erste, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
        t = inv.reshape(-1)[self.t]
        ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
        return Teil(self.v[erste], t[ok], self.w[erste], self.m[ok], self.uv[ok])

    def rand(self):
        """Maske der Randpunkte."""
        e = np.concatenate([self.t[:, [0, 1]], self.t[:, [1, 2]], self.t[:, [2, 0]]])
        e = np.sort(e, 1)
        k, n = np.unique(e, axis=0, return_counts=True)
        r = np.zeros(len(self.v), bool)
        r[k[n == 1].ravel()] = True
        return r

    def glaetten(self, runden, staerke=0.5, maske=None, rand_fest=True):
        e = np.concatenate([self.t[:, [0, 1]], self.t[:, [1, 2]], self.t[:, [2, 0]]])
        e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0)
        grad = np.bincount(e[:, 0], minlength=len(self.v)).clip(1)[:, None]
        s = np.full((len(self.v), 1), staerke)
        if maske is not None:
            s = s * np.asarray(maske, float).reshape(-1, 1)
        if rand_fest:
            s[self.rand()] = 0
        for _ in range(runden):
            summe = np.zeros_like(self.v)
            np.add.at(summe, e[:, 0], self.v[e[:, 1]])
            self.v += s * (summe / grad - self.v)
        return self

    def aufblasen(self, d):
        self.v += self.normalen() * (np.asarray(d).reshape(-1, 1) if np.ndim(d) else d)
        return self

    def abstand(self, unten, d, runden=2):
        """Schiebt Punkte nach außen, bis sie mindestens d über der unteren Lage liegen."""
        baum = BVHTree.FromPolygons([Vector(p) for p in unten.v], unten.t.tolist())
        d = np.broadcast_to(np.asarray(d, float), (len(self.v),))
        for _ in range(runden):
            for i, p in enumerate(self.v):
                ort, n, _, _ = baum.find_nearest(Vector(p), 0.15)
                if ort is None:
                    continue
                h = (Vector(p) - ort).dot(n)
                if h < d[i]:
                    self.v[i] = np.array(Vector(p) + n * (d[i] - h))
        return self

    def gewichte_von(self, quelle, naechste=4):
        """Gewichte aus den nächsten Punkten der Quelle (Abstand-gewichtet)."""
        from mathutils.kdtree import KDTree
        k = KDTree(len(quelle.v))
        for i, p in enumerate(quelle.v):
            k.insert(p, i)
        k.balance()
        self.w = np.zeros((len(self.v), quelle.w.shape[1]), np.float32)
        for i, p in enumerate(self.v):
            for _, j, a in k.find_n(p, naechste):
                self.w[i] += quelle.w[j] / (a + 1e-4)
        self.w /= self.w.sum(1, keepdims=True)
        return self


def plus(*teile):
    breit = max(x.w.shape[1] for x in teile)
    for x in teile:
        if x.w.shape[1] < breit:
            x.w = np.zeros((len(x.v), breit), np.float32)
    v, t, w, m, uv, o = [], [], [], [], [], 0
    for x in teile:
        v.append(x.v); t.append(x.t + o); w.append(x.w); m.append(x.m); uv.append(x.uv)
        o += len(x.v)
    return Teil(np.concatenate(v), np.concatenate(t), np.concatenate(w), np.concatenate(m), np.concatenate(uv))


def _lies(name):
    vorher = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(ORDNER / f"{name}.fbx"))
    neu = [o for o in bpy.data.objects if o not in vorher]
    arm = next(o for o in neu if o.type == "ARMATURE")
    netz = next(o for o in neu if o.type == "MESH")
    return arm, netz


def _kette(name):
    """Knochen, zu dem die Richtung zeigt."""
    seite = name[-2:] if name[-2:] in ("_l", "_r") else ""
    b = name[: len(name) - len(seite)]
    fest = {"pelvis": "spine_01", "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "spine_04",
            "spine_04": "spine_05", "spine_05": "neck_01", "neck_01": "neck_02", "neck_02": "head",
            "clavicle": "upperarm", "upperarm": "lowerarm", "lowerarm": "hand", "hand": "middle_01",
            "thigh": "calf", "calf": "foot"}
    if b in fest:
        return fest[b] + seite
    for f in FINGER:
        if b == f"{f}_metacarpal":
            return f"{f}_01{seite}"
        if b == f"{f}_01":
            return f"{f}_02{seite}"
        if b == f"{f}_02":
            return f"{f}_03{seite}"
    return None


def _drehung(a, b):
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())


class Figur:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.arm, m = _lies("uefn")
        self.arm.name = "Armature"
        self.knochen = [b.name for b in self.arm.data.bones]
        self.nr = {n: i for i, n in enumerate(self.knochen)}
        self.u = {b.name: np.array(self.arm.matrix_world @ b.head_local) for b in self.arm.data.bones}
        self.puppe = self._teil(self.arm, m, passen=False)
        bpy.data.objects.remove(m)
        for n in ("mocap", "koerper", "gesicht", "hoodie", "hose", "schuhe"):
            arm, m = _lies(n)
            setattr(self, n, self._teil(arm, m))
            setattr(self, n + "_mat", [x.name for x in m.data.materials])
            bpy.data.objects.remove(m); bpy.data.objects.remove(arm)
        self.mocap = self.mocap.verschweisst()

    def _teil(self, arm, obj, passen=True):
        me = obj.data
        me.calc_loop_triangles()
        mw = np.array(obj.matrix_world)
        v = np.array([p.co for p in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
        t = np.array([x.vertices[:] for x in me.loop_triangles])
        mi = np.array([x.material_index for x in me.loop_triangles])
        uvl = np.array([d.uv[:] for d in me.uv_layers[0].data])
        uv = uvl[np.array([x.loops[:] for x in me.loop_triangles])]
        # Zusatz-Knochen auf den nächsten bekannten Vorfahren sammeln
        ziel = {}
        for b in arm.data.bones:
            x = b
            while x is not None and x.name not in self.nr:
                x = x.parent
            ziel[b.name] = self.nr[x.name] if x else self.nr["pelvis"]
        w = np.zeros((len(v), len(self.knochen)), np.float32)
        namen = {g.index: g.name for g in obj.vertex_groups}
        for p in me.vertices:
            for g in p.groups:
                if namen.get(g.group) in ziel:
                    w[p.index, ziel[namen[g.group]]] += g.weight
        w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
        if passen:
            v = self._anpassen(arm, v, w)
        return Teil(v, t, w, mi, uv)

    def _anpassen(self, arm, v, w):
        """Verformt das MetaHuman-Netz auf die Gelenkpunkte des UEFN-Skeletts."""
        q = {b.name: np.array(arm.matrix_world @ b.head_local) for b in arm.data.bones}
        aus = np.zeros_like(v)
        for i, n in enumerate(self.knochen):
            g = w[:, i]
            if not g.any():
                continue
            haupt = n
            for z in ("lowerarm", "upperarm", "thigh", "calf"):
                if n.startswith(z):
                    haupt = f"{z}_{n[-1]}"
            if haupt.startswith(("foot", "ball")):
                s = haupt[-1]
                a, b = q.get(f"foot_{s}"), self.u[f"foot_{s}"]
                p = np.stack([v[:, 0] + b[0] - a[0], b[1] + (v[:, 1] - a[1]) * 0.965, (v[:, 2] + 0.02) * 0.95], 1)
            else:
                while haupt not in q or haupt not in self.u:
                    haupt = self.arm.data.bones[haupt].parent.name
                a, b = q[haupt], self.u[haupt]
                k = _kette(haupt)
                fall = None
                if k is None and haupt.endswith(("03_l", "03_r")):
                    fall = haupt.replace("03", "02")
                    k, fall = haupt, fall
                if k and k in q and k in self.u:
                    da = q[k] - (q[fall] if fall else a)
                    db = self.u[k] - (self.u[fall] if fall else b)
                    la, lb = np.linalg.norm(da), np.linalg.norm(db)
                    R = _drehung(da, db)
                    d = da / la
                    r = v - a
                    if not fall:
                        r = r + np.outer(r @ d, d) * (lb / la - 1)
                    p = r @ R.T + b
                else:
                    p = v - a + b
            aus += p * g[:, None]
        return aus

    # --- Hilfen -----------------------------------------------------------------------
    def anteil(self, teil, *anfang):
        idx = [i for i, n in enumerate(self.knochen) if n.startswith(anfang)]
        return teil.w[:, idx].sum(1)

    def fest(self, teil, **gewichte):
        teil.w = np.zeros((len(teil.v), len(self.knochen)), np.float32)
        for k, g in gewichte.items():
            teil.w[:, self.nr[k]] = g
        teil.w /= teil.w.sum(1, keepdims=True)
        return teil

    def schreiben(self, teil, name, ziel, dicke=0.0, mats=MATERIALIEN, max_gewichte=8, formen=None, uv2=None):
        """Teil als FBX mit UEFN-Skelett speichern."""
        me = bpy.data.meshes.new(name)
        me.from_pydata(teil.v.tolist(), [], teil.t.tolist())
        benutzt = sorted(set(teil.m.tolist()))
        for b in benutzt:
            me.materials.append(bpy.data.materials.get(mats[b]) or bpy.data.materials.new(mats[b]))
        platz = {b: i for i, b in enumerate(benutzt)}
        me.polygons.foreach_set("material_index", [platz[x] for x in teil.m])
        me.polygons.foreach_set("use_smooth", [True] * len(teil.t))
        uv = me.uv_layers.new(name="UV")
        uv.data.foreach_set("uv", teil.uv.reshape(-1))
        if uv2 is not None:
            me.uv_layers.new(name="UV2").data.foreach_set("uv", uv2.reshape(-1))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        w = teil.w.copy()
        if max_gewichte < w.shape[1]:
            grenze = -np.sort(-w, axis=1)[:, max_gewichte - 1:max_gewichte]
            w[w < np.maximum(grenze, 0.004)] = 0
            w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
        for j in np.nonzero(w.any(0))[0]:
            vg = ob.vertex_groups.new(name=self.knochen[j])
            for i in np.nonzero(w[:, j])[0]:
                vg.add([int(i)], float(w[i, j]), "REPLACE")
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        if dicke:
            mod = ob.modifiers.new("Dicke", "SOLIDIFY")
            mod.thickness = dicke
            mod.offset = -1
            mod.use_even_offset = False
            bpy.ops.object.modifier_apply(modifier="Dicke")
        ob.parent = self.arm
        ob.modifiers.new("Armature", "ARMATURE").object = self.arm
        self.arm.select_set(True)
        if ziel:
            # Unreal: die Wurzel des Skeletts ist das Armature-Objekt selbst (Maßstab 0,01), also Netz in dessen Raum
            inv = self.arm.matrix_world.inverted()
            if formen:   # Name -> verschobene Punkte (Morph-Targets)
                co = np.empty(len(me.vertices) * 3)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                innen = np.arange(len(co)) % len(teil.v)   # die Dicke hängt die Innenseite in gleicher Reihenfolge an
                ob.shape_key_add(name="Basis")
                for f, punkte in formen.items():
                    ob.shape_key_add(name=f).data.foreach_set("co", (co + (punkte - teil.v)[innen]).reshape(-1))
            me.transform(inv, shape_keys=True)
            for alt in [o for o in bpy.data.objects if o.name == "root" and o is not self.arm]:
                alt.name = "alt"   # sonst heißt der Wurzelknochen in Unreal root_002 und die Figur dreht sich im Stand nicht mit
            self.arm.name = "root"
            assert self.arm.name == "root"
            bpy.ops.export_scene.fbx(filepath=str(Path(ziel) / f"{name}.fbx"), use_selection=True,
                                     object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False,
                                     mesh_smooth_type="FACE", primary_bone_axis="Y", secondary_bone_axis="X",
                                     use_armature_deform_only=False, armature_nodetype="NULL")
            self.arm.name = "Armature"
        return ob


def drehkoerper(profil, n=48, mat=0, mitte=(0, 0, 0), stauch=(1, 1)):
    """Rotationskörper aus (Radius, Höhe)-Punkten."""
    v, t = [], []
    for r, h in profil:
        for k in range(n):
            a = 2 * math.pi * k / n
            v.append((mitte[0] + r * math.cos(a) * stauch[0], mitte[1] + r * math.sin(a) * stauch[1], mitte[2] + h))
    for i in range(len(profil) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            t += [(a, b, b + n), (a, b + n, a + n)]
    return Teil(v, t, np.zeros((len(v), 1)), np.full(len(t), mat))


def schlauch(pfad, radius, n=8, mat=0, flach=1.0, oben=None, zu=False):
    """Schlauch entlang eines Pfads; flach < 1 macht ein Band (dünn entlang der Flächennormalen `oben`)."""
    pfad = np.asarray(pfad, float)
    k = len(pfad)
    radius = np.broadcast_to(np.asarray(radius, float), (k,))
    tang = np.roll(pfad, -1, 0) - np.roll(pfad, 1, 0) if zu else np.gradient(pfad, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
    if oben is None:
        oben = np.tile((0.0, 0.0, 1.0), (k, 1))
    oben = np.broadcast_to(np.asarray(oben, float), (k, 3))
    s = np.cross(tang, oben)
    s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
    o = np.cross(s, tang)
    v, t = [], []
    for i in range(k):
        for j in range(n):
            a = 2 * math.pi * j / n
            v.append(pfad[i] + radius[i] * (math.cos(a) * s[i] + math.sin(a) * flach * o[i]))
    for i in range(k if zu else k - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c, d = ((i + 1) % k) * n + j, ((i + 1) % k) * n + (j + 1) % n
            t += [(a, c, d), (a, d, b)]
    if not zu:
        for i, um in ((0, False), (k - 1, True)):
            v.append(pfad[i])
            for j in range(n):
                a, b = i * n + j, i * n + (j + 1) % n
                t.append((len(v) - 1, b, a) if um else (len(v) - 1, a, b))
    return Teil(v, t, np.zeros((len(v), 1)), np.full(len(t), mat))


def kiste(groesse, mitte, mat=0, rund=0.15):
    """Abgerundeter Quader."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for p in bm.verts:
        p.co = Vector((p.co.x * groesse[0], p.co.y * groesse[1], p.co.z * groesse[2]))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(groesse) * rund, segments=3, affect="EDGES", profile=0.6)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    v = np.array([p.co for p in bm.verts]) + np.array(mitte)
    t = [[p.index for p in f.verts] for f in bm.faces]
    bm.free()
    return Teil(v, t, np.zeros((len(v), 1)), np.full(len(t), mat))


def drehen(teil, achse, grad, um=(0, 0, 0)):
    R = np.array(Matrix.Rotation(math.radians(grad), 3, achse))
    teil.v = (teil.v - um) @ R.T + um
    return teil


def rausch(p, frequenz, saat=0):
    """Weiches Rauschen -1..1 je Punkt."""
    from mathutils import noise
    o = Vector((saat * 7.3, saat * 3.1, saat * 5.7))
    return np.array([noise.noise(Vector(x) * frequenz + o) for x in p])
