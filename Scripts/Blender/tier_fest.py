"""
Wesen ohne Skelett (Pilzbrut, Pilzmutter): bemalte Form aus tier_farbe.py als festes Netz ausgeben, hüpfen lässt es das Spiel.
  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/tier_fest.py -- <tier.blend> <Name> <Ausgabeordner> [bild.jpg]
Farbe in den UV-Sätzen wie in tiere.py, V des zweiten Satzes = Leuchten (Augen, Sporensäcke). Import: Scripts/Python/build_tiere.py fest <Name>
"""
import math
import os
import sys

import bpy
import numpy as np

datei, name, ordner, *bild = sys.argv[sys.argv.index("--") + 1:]
# Leuchtet: gelb genug (Blau höchstens x mal Rot) und im Gesicht (y, z von, z bis) oder überall
LEUCHTEN = {"Pilzbrut": (0.80, (-0.30, 0.86, 1.14)), "Pilzmutter": (0.45, None)}[name]
bpy.ops.wm.open_mainfile(filepath=datei)
ob = bpy.data.objects["Koerper"]
me = ob.data
p, c, e = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 4, np.float32), np.empty(len(me.loops), np.int32)
me.vertices.foreach_get("co", p)
me.color_attributes["Col"].data.foreach_get("color", c)
me.loops.foreach_get("vertex_index", e)
p, c = p.reshape(-1, 3), np.clip(c.reshape(-1, 4)[:, :3], 0, 1)
stamm = p[(p[:, 2] > 0.35) & (p[:, 2] < 0.9)]
p[:, :2] -= (np.percentile(stamm[:, :2], 3, 0) + np.percentile(stamm[:, :2], 97, 0)) / 2     # Leib über dem Drehpunkt
me.vertices.foreach_set("co", p.ravel())
s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - 0.055)
glut = np.clip((s[:, 1] - 0.55) / 0.15, 0, 1) * np.clip((LEUCHTEN[0] - s[:, 2] / np.maximum(s[:, 0], 0.01)) / 0.12, 0, 1) * (s[:, 1] > 0.82 * s[:, 0])
if LEUCHTEN[1]:
    y, z0, z1 = LEUCHTEN[1]
    glut *= (p[:, 1] < y) & (p[:, 2] > z0) & (p[:, 2] < z1)
for lage in list(me.uv_layers):
    me.uv_layers.remove(lage)
me.uv_layers.new(name="FarbeRG").data.foreach_set("uv", np.stack([s[:, 0], 1 - s[:, 1]], 1)[e].astype(np.float32).ravel())
me.uv_layers.new(name="FarbeB").data.foreach_set("uv", np.stack([s[:, 2], glut], 1)[e].astype(np.float32).ravel())
me.materials.clear()
me.materials.append(bpy.data.materials.new("KreaturHaut"))
me.shade_smooth()
print("FEST %s: %d Dreiecke, %s bis %s, leuchtend %.2f %%" % (name, len(me.polygons), p.min(0).round(2), p.max(0).round(2), 100 * (glut > 0.5).mean()))
assert abs(p[:, 2].min()) < 0.05 and (glut > 0.5).any()
os.makedirs(ordner, exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=os.path.join(ordner, "SM_Kreatur_%s.fbx" % name), use_selection=True, colors_type="LINEAR", prioritize_active_color=True, mesh_smooth_type="FACE", use_mesh_modifiers=False)
if bild:
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 32, True
    m = me.materials[0]
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Col"
    nt.links.new(a.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.4
    w = sc.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.55, 0.62, 1)
    l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
    l.data.energy, l.rotation_euler = 3, (0.9, 0.1, -0.5)
    sc.collection.objects.link(l)
    for i, w in enumerate((-30, 25, 90, 180)):
        k = bpy.data.objects.new("k%d" % i, me)
        sc.collection.objects.link(k)
        k.location, k.rotation_euler = (2.4 * i, 0, 0), (0, 0, math.radians(w))
    ob.hide_render = True
    k = bpy.data.objects.new("k", bpy.data.cameras.new("k"))
    sc.collection.objects.link(k)
    k.location, k.rotation_euler, k.data.type, k.data.ortho_scale, sc.camera = (3.6, -20, 3.4), (math.radians(83), 0, 0), "ORTHO", 9.8, k
    sc.render.resolution_x, sc.render.resolution_y = 2000, 470
    sc.render.image_settings.file_format = "JPEG"
    sc.render.filepath = bild[0]
    bpy.ops.render.render(write_still=True)
