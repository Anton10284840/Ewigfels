"""
Tier, Schritt 1: Rohform (TripoSG) säubern, ausrichten (vorne = -Y, Füße auf z = 0), auf Größe bringen.
  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/tier_form.py -- <roh.glb> <ziel.blend> <Drehung um z in Grad> <Höhe> [raster.jpg]
raster.jpg: Seite und Vorderansicht mit Gitter (0,1 Einheiten), daraus die Gelenke für Scripts/Blender/tiere.py ablesen.
"""
import math
import sys

import bmesh
import bpy
import numpy as np

roh, ziel, grad, hoehe, *bild = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=roh)
ob = next(o for o in bpy.data.objects if o.type == "MESH")
me = ob.data
me.transform(ob.matrix_world)
for o in list(bpy.data.objects):
    if o is not ob:
        bpy.data.objects.remove(o)
ob.parent = None
ob.matrix_world.identity()
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
offen, teile = set(bm.verts), []
while offen:                                                    # nur der größte Körper bleibt (Schnurrhaare und Krümel weg)
    teil, rand = [], [offen.pop()]
    while rand:
        v = rand.pop()
        teil.append(v)
        for e in v.link_edges:
            o = e.other_vert(v)
            if o in offen:
                offen.discard(o)
                rand.append(o)
    teile.append(teil)
teile.sort(key=len, reverse=True)
bmesh.ops.delete(bm, geom=[v for t in teile[1:] for v in t], context="VERTS")
bm.to_mesh(me)
bm.free()
p = np.empty(len(me.vertices) * 3, np.float32)
me.vertices.foreach_get("co", p)
p = p.reshape(-1, 3)
a = math.radians(float(grad))
p = p @ np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]], np.float32)
lo, hi = p.min(0), p.max(0)
p = (p - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * float(hoehe) / (hi[2] - lo[2])
rumpf = p[(np.abs(p[:, 1]) < 0.25 * (hi[1] - lo[1]) / (hi[2] - lo[2]) * float(hoehe)) & (p[:, 2] > 0.5 * float(hoehe))]
p[:, 0] -= np.median(rumpf[:, 0])                              # Rumpf mittig, auch wenn Kopf oder Rute zur Seite zeigen
me.vertices.foreach_set("co", p.ravel())
me.materials.clear()
me.shade_smooth()
me.update()
ob.name = me.name = "Koerper"
print("TIER %d Teile, %d Dreiecke, %s bis %s" % (len(teile), len(me.polygons), p.min(0).round(2), p.max(0).round(2)))
bpy.ops.wm.save_as_mainfile(filepath=ziel)
if bild:
    s = bpy.context.scene
    s.render.engine, s.cycles.samples = "CYCLES", 12
    w = s.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
    l.data.energy, l.rotation_euler = 3, (0.8, 0.2, 0.6)
    s.collection.objects.link(l)
    breit = max(np.abs(p[:, 1]).max(), 0.5) * 2 + 0.2
    schwarz = bpy.data.materials.new("s")
    schwarz.use_nodes = True
    schwarz.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.05, 0.02, 1)
    for i in range(-20, 21):                                    # Gitter vor dem Tier: rot, jede fünfte Linie dicker
        for richt in range(4):
            d = 0.004 if i % 5 == 0 else 0.0015
            wert = i * 0.1
            if (richt in (1, 3)) and wert < -0.01:
                continue
            o = {0: (3, wert, 1), 1: (3, 0, wert), 2: (wert, -3, 1), 3: (0, -3, wert)}[richt]
            g = {0: (0.001, d, 2.4), 1: (0.001, 4, d), 2: (d, 0.001, 2.4), 3: (4, 0.001, d)}[richt]
            bpy.ops.mesh.primitive_cube_add(size=1, location=o)
            c = bpy.context.object
            c.scale = g
            c.data.materials.append(schwarz)
    for name, ort, dreh in (("seite", (6, 0, float(hoehe) / 2), (math.pi / 2, 0, math.pi / 2)), ("vorn", (0, -6, float(hoehe) / 2), (math.pi / 2, 0, 0))):
        c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        s.collection.objects.link(c)
        c.location, c.rotation_euler, c.data.type, s.camera = ort, dreh, "ORTHO", c
        b = breit if name == "seite" else float(hoehe) * 0.9
        h = float(hoehe) + 0.12
        c.data.ortho_scale = max(b, h)
        s.render.resolution_x, s.render.resolution_y = (1500, int(1500 * h / b)) if b >= h else (int(1100 * b / h), 1100)
        s.render.image_settings.file_format = "JPEG"
        s.render.filepath = bild[0].replace(".jpg", "_%s.jpg" % name)
        bpy.ops.render.render(write_still=True)
