"""
Feste Formen für die Zauber: Kristallsplitter, Eislanze, Felsbrocken, Sechseck-Schild, Wirbelbänder, Druckring.
  blender -b --factory-startup -P Scripts/Blender/zauber_formen.py -- <Zielordner> [bild]
Einheit cm im Spiel (1 m in Blender), Flugrichtung/Vorderseite = +X. Farbe R = Zufall je Teil, G = Abstand zur Mitte, B = Kante.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

arg = sys.argv[sys.argv.index("--") + 1:]
ziel = arg[0]
os.makedirs(ziel, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


class Form:
    def __init__(self):
        self.v, self.f, self.uv, self.c = [], [], [], []

    def flaeche(self, punkte, uvs, farben):
        i = len(self.v)
        self.v += [tuple(p) for p in punkte]
        self.f.append(tuple(range(i, i + len(punkte))))
        self.uv += uvs
        self.c += farben

    def netz(self, name, glatt=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        u = me.uv_layers.new(name="UV0")
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        for l in me.loops:
            u.data[l.index].uv = self.uv[l.vertex_index]
            col.data[l.index].color_srgb = (*self.c[l.vertex_index], 1)
        for p in me.polygons:
            p.use_smooth = glatt
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def kristall(f, rng, wurzel, richtung, laenge, dicke, seiten=6, zufall=None):
    """Spitzer Kristall mit ungleichen Flächen; Kanten kommen aus den harten Flächen."""
    x = Vector(richtung).normalized()
    y = x.orthogonal().normalized()
    z = x.cross(y)
    zufall = rng.random() if zufall is None else zufall
    w0 = rng.uniform(0, 6)
    rs = [rng.uniform(0.7, 1.15) for _ in range(seiten)]
    ringe = [(0.0, 0.45), (0.16, 1.0), (rng.uniform(0.6, 0.72), 0.8)]
    spitze = Vector(wurzel) + x * laenge + (y * rng.uniform(-1, 1) + z * rng.uniform(-1, 1)) * dicke * 0.3
    pk = [[Vector(wurzel) + x * laenge * (t + rng.uniform(-0.03, 0.03) * (t > 0)) + (y * math.cos(w0 + i / seiten * math.tau) + z * math.sin(w0 + i / seiten * math.tau)) * dicke * r * rs[i]
           for i in range(seiten)] for t, r in ringe]
    for k in range(len(ringe) - 1):
        for i in range(seiten):
            j = (i + 1) % seiten
            f.flaeche([pk[k][i], pk[k][j], pk[k + 1][j], pk[k + 1][i]], [(i / seiten, ringe[k][0]), ((i + 1) / seiten, ringe[k][0]), ((i + 1) / seiten, ringe[k + 1][0]), (i / seiten, ringe[k + 1][0])],
                      [(zufall, ringe[k][0], 0)] * 2 + [(zufall, ringe[k + 1][0], 0)] * 2)
    for i in range(seiten):
        j = (i + 1) % seiten
        f.flaeche([pk[-1][i], pk[-1][j], spitze], [(i / seiten, 0.7), ((i + 1) / seiten, 0.7), (i / seiten, 1)], [(zufall, 0.7, 0)] * 2 + [(zufall, 1, 1)])
    f.flaeche(list(reversed(pk[0])), [(0, 0)] * seiten, [(zufall, 0, 0)] * seiten)


def splitter(n):
    rng, f = random.Random(40 + n), Form()
    l = 0.10
    kristall(f, rng, (-l * 0.5, 0, 0), (1, 0, 0), l, 0.018 + n * 0.006, 5)
    if n:
        kristall(f, rng, (-l * 0.3, 0.01, 0), (0.9, 0.5, 0.2 * n), l * 0.55, 0.014, 4)
    return f.netz("SM_Fx_Splitter%d" % n)


def lanze():
    rng, f = random.Random(3), Form()
    kristall(f, rng, (-0.55, 0, 0), (1, 0, 0), 1.25, 0.055, 6, 0.5)
    for i in range(9):                                     # Nebenkristalle, nach hinten gestellt wie Federn
        w, x = i * 2.4, -0.42 + i * 0.055
        e = Vector((0.8, math.cos(w) * 0.55, math.sin(w) * 0.55))
        kristall(f, rng, (x, math.cos(w) * 0.03, math.sin(w) * 0.03), e, rng.uniform(0.18, 0.42) * (1 - i * 0.05), rng.uniform(0.018, 0.034), 5)
    return f.netz("SM_Fx_Eislanze")


def krone():
    """Eiskrone am Einschlag: Kristalle schießen aus einem Punkt (+X = Flächennormale) nach außen."""
    rng, f = random.Random(9), Form()
    for i in range(26):
        w = i * 2.39996
        a = math.radians(rng.uniform(18, 78)) * (0.4 + 0.6 * (i / 26))
        e = Vector((math.cos(a), math.sin(a) * math.cos(w), math.sin(a) * math.sin(w)))
        kristall(f, rng, e * 0.04, e, rng.uniform(0.35, 1.0) * (1.05 - 0.45 * i / 26), rng.uniform(0.03, 0.075), 6)
    return f.netz("SM_Fx_Eiskrone")


def brocken(n):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.05)
    o = bpy.context.object
    o.name = "SM_Fx_Brocken%d" % n
    t = bpy.data.textures.new("R%d" % n, "VORONOI")
    t.noise_scale = 0.05 + n * 0.012
    m = o.modifiers.new("d", "DISPLACE")
    m.texture, m.strength = t, -0.05
    m.texture_coords = "GLOBAL"
    o.location = (n * 3.0, 0, 0)
    bpy.context.view_layer.update()
    d = o.modifiers.new("dez", "DECIMATE")
    d.ratio = 0.35
    bpy.ops.object.modifier_apply(modifier="d")
    bpy.ops.object.modifier_apply(modifier="dez")
    o.location = (0, 0, 0)
    col = o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    for c in col.data:
        c.color_srgb = (n * 0.5, 0.5, 0, 1)
    return o


def schild():
    """Gewölbter Schild aus einzelnen, leicht versetzten Sechseck-Platten mit Fase. UV0 = Lage in der Platte."""
    rng, f = random.Random(5), Form()
    R, a = 1.05, 0.105                                       # Wölbungsradius, Sechseck-Außenkreis
    ausmass = 0.72

    def kugel(y, z, h):
        r = math.hypot(y, z)
        w = r / R
        n = Vector((math.cos(w), math.sin(w) * y / r if r else 0, math.sin(w) * z / r if r else 0))
        return n * (R + h) - Vector((R, 0, 0))
    for q in range(-7, 8):
        for s in range(-7, 8):
            cy, cz = a * 1.5 * q, a * math.sqrt(3) * (s + q / 2)
            # großer Umriss = Sechseck (Lichtschild-Form des Spiels)
            u = max(abs(cz) * 0.8660254 + abs(cy) * 0.5, abs(cy))
            if u > ausmass * 0.93:
                continue
            zuf, g, h = rng.random(), min(1, math.hypot(cy, cz) / ausmass), rng.uniform(-0.006, 0.012)
            ecken = [(math.cos(k * math.pi / 3), math.sin(k * math.pi / 3)) for k in range(6)]
            ringe = [(0.93, -0.012, 1.0), (0.93, 0.004, 1.0), (0.80, 0.014, 0.35), (0.0, 0.010, 0.0)]
            pk = [[kugel(cy + ey * a * r, cz + ez * a * r, h + d) for ey, ez in ecken] for r, d, _ in ringe[:3]]
            uvk = lambda r: [(0.5 + ey * r * 0.5, 0.5 + ez * r * 0.5) for ey, ez in ecken]
            for k in range(2):
                for i in range(6):
                    j = (i + 1) % 6
                    A, B = uvk(ringe[k][0]), uvk(ringe[k + 1][0])
                    f.flaeche([pk[k][i], pk[k][j], pk[k + 1][j], pk[k + 1][i]], [A[i], A[j], B[j], B[i]], [(zuf, g, ringe[k][2])] * 2 + [(zuf, g, ringe[k + 1][2])] * 2)
            m = kugel(cy, cz, h + ringe[3][1])
            U = uvk(0.80)
            for i in range(6):
                j = (i + 1) % 6
                f.flaeche([pk[2][i], pk[2][j], m], [U[i], U[j], (0.5, 0.5)], [(zuf, g, 0.35)] * 2 + [(zuf, g, 0)])
    return f.netz("SM_Fx_Schild")


def baender(name, n, laenge, r0, r1, windung, breite):
    """Spiralbänder um die X-Achse; UV.x läuft entlang, UV.y quer."""
    rng, f = random.Random(name), Form()
    for b in range(n):
        w0, zuf, dr, st = b / n * math.tau, rng.random(), rng.uniform(0.75, 1.2), 72
        pk = []
        for i in range(st + 1):
            t = i / st
            r = (r0 + (r1 - r0) * t) * dr
            w = w0 + t * windung * math.tau
            e = Vector((0, math.cos(w), math.sin(w)))
            q = breite * math.sin(math.pi * min(1, t * 1.02)) ** 0.7 + 0.001
            m = Vector((laenge * (t - 0.5), 0, 0)) + e * r
            quer = (Vector((0.75, 0, 0)) + e * 0.65).normalized()
            pk.append((m - quer * q, m + quer * q, t))
        for (a0, a1, ta), (b0, b1, tb) in zip(pk, pk[1:]):
            f.flaeche([a0, a1, b1, b0], [(ta, 0), (ta, 1), (tb, 1), (tb, 0)], [(zuf, ta, 0)] * 2 + [(zuf, tb, 0)] * 2)
    return f.netz(name, True)


def druckring():
    """Aufgewölbter Ring (Druckwelle) um die Z-Achse, Radius 1 m."""
    f, st, q = Form(), 96, 10
    prof = [(0.45 + 0.55 * i / q, 0.30 * math.sin(math.pi * i / q) ** 1.5 * (0.3 + 0.7 * i / q)) for i in range(q + 1)]
    for i in range(st):
        a, b = i / st * math.tau, (i + 1) / st * math.tau
        for k in range(q):
            (r0, h0), (r1, h1) = prof[k], prof[k + 1]
            f.flaeche([(r0 * math.cos(a), r0 * math.sin(a), h0), (r1 * math.cos(a), r1 * math.sin(a), h1), (r1 * math.cos(b), r1 * math.sin(b), h1), (r0 * math.cos(b), r0 * math.sin(b), h0)],
                      [(i / st, k / q), (i / st, (k + 1) / q), ((i + 1) / st, (k + 1) / q), ((i + 1) / st, k / q)], [(0.5, k / q, 0)] * 4)
    return f.netz("SM_Fx_Druckring", True)


alle = [splitter(0), splitter(1), splitter(2), lanze(), krone(), brocken(0), brocken(1), schild(),
        baender("SM_Fx_Wirbel", 5, 1.3, 0.10, 0.42, 1.4, 0.05), baender("SM_Fx_Kreisel", 4, 0.5, 0.42, 0.10, 1.1, 0.035), druckring()]
for o in alle:
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(ziel, o.name + ".fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", colors_type="LINEAR",
                             apply_scale_options="FBX_SCALE_NONE", axis_forward="-Y", axis_up="Z", bake_anim=False)
    print("FORM", o.name, len(o.data.polygons), [round(x, 2) for x in o.dimensions], flush=True)
if "bild" in arg:
    sc = bpy.context.scene
    for i, o in enumerate(alle):
        gr = max(o.dimensions)
        o.matrix_world = Matrix.Translation(((i % 4) * 1.4, 0, -(i // 4) * 1.4)) @ Matrix.Rotation(math.radians(-60), 4, "Z") @ Matrix.Rotation(math.radians(15), 4, "Y") @ Matrix.Scale(1.1 / gr, 4)
    m = bpy.data.materials.new("M")
    m.use_nodes = True
    m.use_backface_culling = False
    bpy.ops.object.select_all(action="DESELECT")
    kd = bpy.data.cameras.new("K")
    k = bpy.data.objects.new("K", kd)
    sc.collection.objects.link(k)
    sc.camera, kd.type, kd.ortho_scale = k, "ORTHO", 5.8
    k.location, k.rotation_euler = (2.1, -9, -1.4), (math.pi / 2, 0, 0)
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light, sc.display.shading.show_cavity, sc.display.shading.color_type = "STUDIO", True, "VERTEX"
    sc.render.resolution_x, sc.render.resolution_y = 1200, 900
    sc.render.filepath = os.path.join(ziel, "formen.png")
    bpy.ops.render.render(write_still=True)
