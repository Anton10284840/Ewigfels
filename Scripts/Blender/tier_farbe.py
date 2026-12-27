"""
Tier, Schritt 2: Farbe. Zwei Aufrufe:
  tier_farbe.py -- ansichten <tier.blend> <ordner>   Tonbilder aus fünf Richtungen (Vorlage für die Bemalung)
  tier_farbe.py -- backen <tier.blend> <ordner> [hell] [fein]  <ordner>/farbe_<sicht>.png von allen Seiten auf die Ecken legen (Attribut "Col")
kopf=<y>,<z>,<breite> (beide Aufrufe): lange Tiere nur von den Seiten malen, dazu drei Nahbilder vom Vorderteil.
ohne=<sicht>,<sicht>: diese Ansichten nicht verwenden. gesicht=<y>,<z0>,<z1>: davor und dazwischen zählt fast nur die Ansicht von vorn.
mensch (beide Aufrufe): Hochformat, von vorn, hinten und den Seiten, für Scripts/Blender/figur_kostuem.py.
Beide Male dieselben Kameras, deshalb passt die Bemalung genau auf den Körper.
"""
import math
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

was, datei, ordner = sys.argv[sys.argv.index("--") + 1:][:3]
MENSCH = "mensch" in sys.argv

W, H = (1024, 1344) if MENSCH else (1344, 1024)
bpy.ops.wm.open_mainfile(filepath=datei)
ob = bpy.data.objects["Koerper"]
me = ob.data
if "fein" in sys.argv and len(me.polygons) < 400000:             # Tiere ohne Fell: jedes Dreieck vierteln, damit die Haut scharf bleibt
    import bmesh
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=1, use_grid_fill=True, smooth=0.6)
    b.to_mesh(me)
    b.free()
p, n = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32)
me.vertices.foreach_get("co", p)
me.vertex_normals.foreach_get("vector", n)
p, n = p.reshape(-1, 3), n.reshape(-1, 3)
mitte = (p.min(0) + p.max(0)) / 2
breit = max(np.ptp(p[:, 0]) if MENSCH else np.ptp(p[:, 1]), np.ptp(p[:, 2]) * W / H) * 1.08
# Name: (Richtung zur Kamera, rechts, oben)
SICHT = {"links": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "rechts": ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), "vorn": ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
         "hinten": ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), "oben": ((0, 0, 1), (0, 1, 0), (-1, 0, 0))}
SICHT = {k: (*v, mitte, breit) for k, v in SICHT.items()}
NAH = next((a[5:].split(",") for a in sys.argv if a.startswith("kopf=")), None)
if MENSCH:
    SICHT.pop("oben")
if NAH:
    y_, z_, b_ = map(float, NAH)
    SICHT = {k: SICHT[k] for k in ("links", "rechts")} | {"kopf_" + k: (*SICHT[k][:3], np.array((0, y_, z_), np.float32), b_) for k in ("links", "rechts", "vorn")}

if was == "ansichten":
    from mathutils import Matrix, Vector
    s = bpy.context.scene
    s.render.engine, s.cycles.samples = "CYCLES", 32
    s.view_settings.view_transform = "Standard"
    w = s.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    m = bpy.data.materials.new("Ton")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    me.materials.append(m)
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y = W, H
    s.render.image_settings.file_format = "PNG"
    for name, (r, x, y, mitte, breit) in SICHT.items():
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        s.collection.objects.link(c)
        c.data.type, c.data.ortho_scale = "ORTHO", breit * max(1, H / W)          # Blender misst die längere Bildseite
        c.matrix_world = Matrix.Translation(Vector(mitte) + Vector(r) * 6) @ Matrix((x, y, r)).transposed().to_4x4()
        s.camera = c
        l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
        s.collection.objects.link(l)
        l.data.energy, l.data.angle = 1.6, 1.0
        l.matrix_world = Matrix((x, y, r)).transposed().to_4x4() @ Matrix.Rotation(-0.7, 4, "X")
        s.render.filepath = "%s/ton_%s.png" % (ordner, name)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(l)
    print("FARBE Ansichten fertig", *mitte, breit)
else:
    baum = BVHTree.FromPolygons(p.tolist(), [tuple(f.vertices) for f in me.polygons])
    summe, gew = np.zeros((len(p), 3)), np.full(len(p), 1e-6)
    from mathutils import Vector
    OHNE = next((a[5:].split(",") for a in sys.argv if a.startswith("ohne=")), [])
    GESICHT = next((tuple(map(float, a[8:].split(","))) for a in sys.argv if a.startswith("gesicht=")), None)
    for name, (r, x, y, mitte, breit) in SICHT.items():
        if name in OHNE:
            continue
        r, x, y = (np.array(k, np.float32) for k in (r, x, y))
        b = bpy.data.images.load("%s/farbe_%s.png" % (ordner, name))
        bw, bh = b.size
        px = np.empty(bw * bh * 4, np.float32)
        b.pixels.foreach_get(px)
        px = roh = px.reshape(bh, bw, 4)[..., :3]
        px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
        maske = bpy.data.images.load("%s/ton_%s.png" % (ordner, name))
        a = np.empty(W * H * 4, np.float32)
        maske.pixels.foreach_get(a)
        a = a.reshape(H, W, 4)[..., 3]
        for _ in range(5):                                      # Rand meiden: dort steht schon Hintergrund im Bild
            a = np.minimum.reduce([a, np.roll(a, 1, 0), np.roll(a, -1, 0), np.roll(a, 1, 1), np.roll(a, -1, 1)])
        u, v = ((p - mitte) @ x) / breit + 0.5, ((p - mitte) @ y) / breit * W / H + 0.5
        ix, iy = np.clip((u * bw).astype(int), 0, bw - 1), np.clip((v * bh).astype(int), 0, bh - 1)
        g = np.clip(n @ r, 0, 1) ** (1.5 if NAH or MENSCH else 3) * (0.6 if name == "oben" else 4.0 if MENSCH and name in ("vorn", "hinten") else 1.0)
        if name.startswith("kopf"):                              # Nahbild gewinnt, zum Bildrand hin weicher Übergang
            g *= 30 * np.clip(np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) / 0.10, 0, 1) ** 2
        if GESICHT and name != "vorn":
            g *= np.where((p[:, 1] < GESICHT[0]) & (p[:, 2] > GESICHT[1]) & (p[:, 2] < GESICHT[2]), 0.02, 1)
        rand = a[np.clip((v * H).astype(int), 0, H - 1), np.clip((u * W).astype(int), 0, W - 1)]
        g *= np.where(rand > 0.5, 1, 0.01)
        if MENSCH:                                               # weiße Hemden sind erlaubt: Hintergrund ist nur Weiß nahe am Umriss
            weiss = (roh.min(2) > 0.80) & (np.ptp(roh, 2) < 0.035)   # cremefarbener Stoff hat einen Farbstich, der Hintergrund nicht
            innen = a > 0.5                                      # tiefer als 2 cm im Umriss ist nie Hintergrund
            for _ in range(10):
                innen = innen & np.roll(innen, 1, 0) & np.roll(innen, -1, 0) & np.roll(innen, 1, 1) & np.roll(innen, -1, 1)
            grund = weiss & ~innen[np.arange(bh) * H // bh][:, np.arange(bw) * W // bw]
            for _ in range(7):                                   # 1 cm Abstand vom Umriss
                grund[1:] |= grund[:-1].copy(); grund[:-1] |= grund[1:].copy(); grund[:, 1:] |= grund[:, :-1].copy(); grund[:, :-1] |= grund[:, 1:].copy()
            g *= np.where(grund[iy, ix], 0.003, 1)
            if name in ("links", "rechts"):                      # die gemalte Hand liegt nie genau auf der Hand der Form: Hautfarbe zählt hier nur am Arm
                q = px / np.maximum(px.sum(2, keepdims=True), 1e-3)
                bild = (q[..., 0] > 0.405) & (q[..., 0] < 0.75) & (q[..., 1] > q[..., 2]) & (px.sum(2) > 0.30)
                for _ in range(8):
                    bild[1:] |= bild[:-1].copy(); bild[:-1] |= bild[1:].copy(); bild[:, 1:] |= bild[:, :-1].copy(); bild[:, :-1] |= bild[:, 1:].copy()
                haut = bild[iy, ix] & (np.abs(p[:, 0]) < 0.36) & (p[:, 2] > 0.6) & (p[:, 2] < 1.2)
                g *= np.where(haut, 0.003, 1)
        else:
            g *= np.where(px[iy, ix].min(1) > (0.80 if "hell" in sys.argv else 0.34), 0.003, 1)   # fast weiße Stellen sind Hintergrund
        if NAH:                                                  # Oberseiten am Bildumriss: helle Pixel sind dort Hintergrund oder Glanz
            g *= np.where((n[:, 2] > 0.35) & (px[iy, ix].min(1) > 0.15), 0.003, 1)
        rv = Vector(r)
        for i in np.nonzero(g > 0.004)[0]:                       # verdeckt? dann zählt diese Ansicht hier nicht
            if baum.ray_cast(Vector(p[i]) + rv * 0.012, rv, 5)[0] or (name == "kopf_vorn" and baum.ray_cast(Vector(p[i]) + rv * 0.012 + Vector((0, 0, 0.16)), rv, 5)[0]):
                g[i] *= 0.002
            elif MENSCH:                                         # gleich daneben liegt etwas weit davor (Hand vor Mantel): gemalt ist es nie ganz deckungsgleich
                for d in (x, -x, y, -y):
                    h = baum.ray_cast(Vector(p[i] + d * 0.018) + rv * 0.012, rv, 5)
                    if h[0] and h[3] > 0.05:
                        g[i] *= 0.002
                        break
        summe += px[iy, ix] * g[:, None]
        gew += g
    c = summe / gew[:, None]
    # Lücken (Bauch, Beininnenseiten) von den Nachbarn füllen, danach alles ganz leicht glätten
    k = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", k)
    k = k.reshape(-1, 2)
    fest = gew > 0.02
    if MENSCH:                                                   # große Lücken: Farbe der nächsten bemalten Stelle
        from mathutils.kdtree import KDTree
        gut = np.nonzero(fest)[0]
        kd = KDTree(len(gut))
        for i in gut:
            kd.insert(p[i], i)
        kd.balance()
        for i in np.nonzero(~fest)[0]:
            c[i] = c[kd.find(p[i])[1]]
    else:
        c[~fest] = c[fest].mean(0)
    for _ in range(60 if MENSCH else 400):
        z, m = np.zeros_like(c), np.zeros(len(c))
        for i in range(3):
            z[:, i] = np.bincount(k[:, 0], c[k[:, 1], i], len(c)) + np.bincount(k[:, 1], c[k[:, 0], i], len(c))
        m = np.bincount(k.ravel(), minlength=len(c))
        c[~fest] = (z / np.maximum(m, 1)[:, None])[~fest]
    if "Col" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["Col"])
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    col.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    me.color_attributes.active_color = col
    print("FARBE gebacken, %.1f %% gefüllt, Mittel %s" % (100 * (~fest).mean(), c.mean(0).round(3)))
    bpy.ops.wm.save_as_mainfile(filepath=datei)
