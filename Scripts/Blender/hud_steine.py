"""Runensteine und Runenkreis der Anzeige: Höhenkarten aus hud_runen.py als echte Geometrie rendern (Cycles, von oben, freigestellt).

    blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/hud_steine.py -- <Ordner>
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

ORDNER = Path(sys.argv[sys.argv.index("--") + 1])


def material():
    m = bpy.data.materials.new("Stein")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    c = n.new("ShaderNodeVertexColor")
    c.layer_name = "Col"
    t = n.new("ShaderNodeSeparateColor")
    l.new(c.outputs["Color"], t.inputs[0])

    def misch(fac, a, b):
        x = n.new("ShaderNodeMix")
        x.data_type = "RGBA"
        l.new(fac, x.inputs[0])
        for wert, i in ((a, 6), (b, 7)):
            if isinstance(wert, tuple):
                x.inputs[i].default_value = (*wert, 1)
            else:
                l.new(wert, x.inputs[i])
        return x.outputs[2]
    stein = misch(t.outputs[2], (0.030, 0.034, 0.046), (0.085, 0.090, 0.108))
    stein = misch(t.outputs[1], stein, (0.006, 0.006, 0.009))
    messing = misch(t.outputs[2], (0.42, 0.25, 0.09), (0.80, 0.56, 0.27))
    l.new(misch(t.outputs[0], stein, messing), p.inputs["Base Color"])
    l.new(t.outputs[0], p.inputs["Metallic"])
    l.new(t.outputs[0], (r := n.new("ShaderNodeMapRange")).inputs[0])
    r.inputs[3].default_value, r.inputs[4].default_value = 0.58, 0.30
    l.new(r.outputs[0], p.inputs["Roughness"])
    return m


def netz(h, metall, form, kerbe, ort, mat):
    ny, nx = h.shape
    y, x = np.mgrid[0:ny, 0:nx]
    co = np.stack([x + 0.5 + ort[0], -(y + 0.5) + ort[1], h], -1).reshape(-1, 3) / 512
    i = np.arange(nx * ny).reshape(ny, nx)
    f = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1)[form[1:, 1:] & form[:-1, :-1]].reshape(-1, 4)
    behalten, f = np.unique(f, return_inverse=True)
    me = bpy.data.meshes.new("Netz")
    me.vertices.add(len(behalten))
    me.vertices.foreach_set("co", co[behalten].astype(np.float32).ravel())
    f = f.reshape(-1, 4)
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32))
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    g = np.random.default_rng(3).random((ny // 6 + 2, nx // 6 + 2))
    fleck = np.clip(np.kron(g, np.ones((6, 6)))[:ny, :nx] * 0.25 + 0.45 + h * 0.035, 0, 1)
    col = np.stack([metall, kerbe * 0.85, fleck, np.ones_like(h)], -1).reshape(-1, 4)[behalten]
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", col.astype(np.float32).ravel())
    me.shade_smooth()
    me.materials.append(mat)
    ob = bpy.data.objects.new("Netz", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def licht(ort, groesse, kraft, farbe, breite):
    d = bpy.data.lights.new("L", "SUN")
    d.energy, d.color, d.angle = kraft, farbe, math.radians(groesse)
    o = bpy.data.objects.new("L", d)
    o.rotation_euler = (math.radians(ort[0]), 0, math.radians(ort[1]))
    bpy.context.scene.collection.objects.link(o)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    s.cycles.device = "GPU"
    s.cycles.samples = 96
    s.cycles.use_denoising = True
    s.render.film_transparent = True
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    w = bpy.data.worlds.new("W")
    s.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    hg = next(x for x in n if x.type == "BACKGROUND")
    k, v = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise")          # wolkige Umgebung: das Messing hat etwas zu spiegeln
    r = n.new("ShaderNodeValToRGB")
    v.inputs["Scale"].default_value = 1.6
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.38, 0.66
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (0.05, 0.06, 0.10, 1), (1.0, 0.95, 0.86, 1)
    l.new(k.outputs["Generated"], v.inputs["Vector"])
    l.new(v.outputs[0], r.inputs[0])
    l.new(r.outputs[0], hg.inputs[0])
    hg.inputs[1].default_value = 0.9
    licht((52, 40), 12, 4.2, (1.0, 0.93, 0.82), 0)                            # warm von links oben
    licht((60, 215), 20, 0.9, (0.55, 0.68, 1.0), 0)                           # kühl von rechts unten
    cam = bpy.data.objects.new("K", bpy.data.cameras.new("K"))
    cam.data.type = "ORTHO"
    s.collection.objects.link(cam)
    s.camera = cam
    mat = material()

    def rendern(ob, breite, hoehe, px, py, ziel):
        cam.location = (breite / 1024, -hoehe / 1024, 5)
        cam.data.ortho_scale = max(breite, hoehe) / 512
        s.render.resolution_x, s.render.resolution_y = px, py
        s.render.filepath = str(ziel)
        bpy.ops.render.render(write_still=True)
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)

    a = {q: x for q, x in np.load(ORDNER / "steine.npz").items()}
    for z in range(a["form"].shape[0] // 512):
        t = np.s_[z * 512:(z + 1) * 512]
        if a["form"][t].any():
            rendern(netz(a["hoehe"][t], a["metall"][t], a["form"][t], a["kerbe"][t], (0, 0), mat), 4096, 512, 4096, 512, ORDNER / f"reihe{z}.png")
    a = {q: x for q, x in np.load(ORDNER / "kreis.npz").items()}
    rendern(netz(a["hoehe"], a["metall"], a["form"], a["kerbe"], (0, 0), mat), 1536, 1536, 2048, 2048, ORDNER / "T_HUD_Kreis.png")
    print("HUD Bilder fertig")


main()
