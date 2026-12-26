"""
Vorschau der drei Wälder ohne Unreal: setzt die FBX-Teile nach wald_plan.py zusammen und rendert mit Cycles.
Farben kommen aus Waelder.json, die Oberflächen sind nur Näherungen. Buchen stehen für die Megaplants des Akademie-Walds.

  blender -b --factory-startup -P Scripts/Blender/wald_vorschau.py -- <Wald> <Ordner Wald-FBX> <Ordner Akademie-FBX> <Zielordner> [Kamera,Kamera|alle] [Breite] [Samples]
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HIER, "..", "Python")]
import wald_plan as wp  # noqa: E402

A = sys.argv[sys.argv.index("--") + 1:]
NAME, WALD, AKAD, ZIEL = A[:4]
NUR = [k for k in (A[4] if len(A) > 4 else "alle").split(",") if k != "alle"]
BREIT, SAMPLES = int(A[5]) if len(A) > 5 else 960, int(A[6]) if len(A) > 6 else 48
hp = os.path.join(AKAD, "waldhoehe.json")
PLAN = wp.Wald(NAME, json.load(open(hp)) if os.path.exists(hp) else None)
STOFFE = wp.lade()["stoffe"]
FREMD = {"Erde": dict(art="boden", Weg=[.95, .85, .7], Erde=[1, 1, 1], Gruen=[.05, .08, .025], Wiese=0), "Stein": dict(art="stein", A=[.27, .262, .245], Moos=.4), "Zier": dict(art="stein", A=[.42, .385, .32], Moos=.2),
         "Pflaster": dict(art="stein", A=[.25, .235, .21], Moos=.45), "Dach": dict(art="stein", A=[.085, .1, .115], Moos=.1), "Kupfer": dict(art="stein", A=[.12, .27, .215], Moos=0), "Glas": dict(art="glimm", A=[1, .55, .2], Glow=1.5),
         "Efeu": dict(art="blatt", A=[.028, .062, .015], B=[.08, .135, .03], C=[.2, .045, .02], Durch=.8)}
LICHT = {   # Sonne (Richtung wie in Unreal), Himmel, Dunst
    "Magisch": dict(yaw=158, pitch=-15, sonne=7.0, farbe=(1.0, .72, .42), himmel=(.30, .42, .55), hell=.8, dunst=.0070, dunstfarbe=(.62, .85, .95), belichtung=.9),
    "Froehlich": dict(yaw=122, pitch=-34, sonne=10.0, farbe=(1.0, .83, .56), himmel=(.17, .38, .85), hell=.75, dunst=.0011, dunstfarbe=(1, .95, .82), belichtung=.35),
    "Duester": dict(yaw=168, pitch=-24, sonne=1.3, farbe=(.75, .9, .95), himmel=(.42, .50, .50), hell=.36, dunst=.014, dunstfarbe=(.78, .90, .88), belichtung=.95)}[NAME]


class Baum:
    """Kleiner Helfer für Knotenbäume."""

    def __init__(self, m):
        m.use_nodes = True
        self.N, self.L = m.node_tree.nodes, m.node_tree.links

    def __call__(self, art, eingaben=None, aus=0, **werte):
        n = self.N.new("ShaderNode" + art)
        for k, v in werte.items():
            setattr(n, k, v)
        for k, v in (eingaben or {}).items():
            if isinstance(v, bpy.types.NodeSocket):
                self.L.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = (*v, 1) if isinstance(v, (list, tuple)) and len(v) == 3 and n.inputs[k].type == "RGBA" else v
        return n.outputs[aus]

    def rech(self, op, a, b=0.0):
        return self("Math", {0: a, 1: b}, operation=op)

    def stufe(self, x, a, b, von=0.0, bis=1.0):
        return self("MapRange", {0: x, 1: a, 2: b, 3: von, 4: bis})

    def misch(self, f, a, b, art="MIX"):
        return self("Mix", {0: f, 6: a, 7: b}, 2, data_type="RGBA", blend_type=art)

    def rausch(self, f, detail=4, streck=(1, 1, 1), ort=None):
        p = ort or self("NewGeometry")
        if streck != (1, 1, 1):
            p = self("Mapping", {0: p, 3: streck})
        return self("TexNoise", {0: p, "Scale": f, "Detail": detail})


def material(name):
    n = name.split(".")[0]
    m = bpy.data.materials.get("V_" + n)
    if m:
        return m
    m = bpy.data.materials.new("V_" + n)
    b = Baum(m)
    s, bsdf = STOFFE.get(n) or FREMD.get(n) or dict(art="ding", A=[.2, .16, .12], Rau=.8), b.N["Principled BSDF"]
    vc = b("SeparateColor", {0: b("VertexColor", layer_name="Col")}).node.outputs
    zufall = b("ObjectInfo").node.outputs["Random"]
    farbe, rau, hoehe, stark = None, .8, None, .5
    art = s["art"]
    ort = b("TexCoord", aus=3)
    if art == "rinde":
        riss = b.rausch(3.2, 9, (1, 1, .16), ort)
        fein = b.rausch(26, 6, (1, 1, .4), ort)
        hoehe = b.rech("ADD", b.stufe(riss, .32, .62), b.rech("MULTIPLY", fein, .35))
        farbe = b.misch(b.stufe(hoehe, .25, 1.05), s["A"], s["B"])
        if s.get("Birke"):
            strich = b.stufe(b.rausch(2.2, 5, (1, 1, 5.5), ort), .60, .66)
            fuss = b.stufe(b("SeparateXYZ", {0: ort}, 2), 0, 1.6, 1, 0)
            farbe = b.misch(b.rech("MAXIMUM", strich, b.rech("MULTIPLY", fuss, b.stufe(riss, .4, .5))), b.misch(fein, [.45, .40, .33], s["B"]), s["A"])
            hoehe, stark = b.rech("SUBTRACT", b.rech("MULTIPLY", fein, .3), b.rech("MULTIPLY", strich, .5)), .35
        moos = b.stufe(b.rech("ADD", b.rech("MULTIPLY", b("SeparateXYZ", {0: b("NewGeometry", aus=1)}, 2), .34), b.rausch(1.7, 6)), .52, .64, 0, s["Moos"])
        farbe, rau = b.misch(moos, farbe, b.misch(fein, [.035, .06, .012], [.13, .17, .035])), .85
    elif art == "blatt":
        farbe = b.misch(vc[0], s["A"], s["B"])
        farbe = b.misch(b.rech("GREATER_THAN", vc[1], 1 - s.get("Selten", .1)), farbe, s["C"])
        farbe = b.misch(1.0, farbe, b("CombineColor", {0: b.stufe(zufall, 0, 1, .75, 1.2), 1: b.stufe(zufall, 0, 1, .85, 1.1), 2: b.stufe(zufall, 0, 1, 1.1, .8)}), "MULTIPLY")
        d = b("BsdfDiffuse", {0: farbe})
        t = b("BsdfTranslucent", {0: b.misch(1.0, farbe, [1.35, 1.25, .7], "MULTIPLY")})
        g = b("BsdfGlossy", {0: [.5, .5, .5], "Roughness": .42})
        x = b("MixShader", {0: .42 * s.get("Durch", .8), 1: d, 2: t})
        b.L.new(b("MixShader", {0: .05, 1: x, 2: g}), b.N["Material Output"].inputs[0])
        return m
    elif art == "glimm":
        fleck = b.stufe(b.rausch(14, 4), .3, .7, .55, 1.25)
        farbe = s.get("Haut") or [c * .5 for c in s["A"]]
        bsdf.inputs["Emission Color"].default_value = (*s["A"], 1)
        b.L.new(b.rech("MULTIPLY", b.rech("MULTIPLY", vc[2], fleck), s["Glow"]), bsdf.inputs["Emission Strength"])
        farbe, rau = b.misch(b.stufe(b.rausch(9, 4), .35, .65), farbe, [c * 1.7 for c in farbe]), .35
    elif art == "schwebend":
        e = b("Emission", {0: b.misch(vc[0], s["A"], s["B"]), 1: s["Glow"] * (1.3 if s["Flattern"] == 0 else 1)})
        if s["Flattern"]:
            e = b("BsdfDiffuse", {0: b.misch(b.rech("GREATER_THAN", vc[0], .55), s["A"], s["B"])})
        b.L.new(e, b.N["Material Output"].inputs[0])
        return m
    elif art == "stein":
        grob, fein = b.rausch(1.4, 8), b.rausch(16, 9)
        hoehe = b.rech("ADD", grob, b.rech("MULTIPLY", fein, .35))
        farbe = b.misch(b.stufe(hoehe, .4, .95), [c * .5 for c in s["A"]], [c * 1.35 for c in s["A"]])
        moos = b.stufe(b.rech("ADD", b.rech("MULTIPLY", b("SeparateXYZ", {0: b("NewGeometry", aus=1)}, 2), .28), b.rausch(2.1, 7)), .62, .74, 0, s["Moos"])
        farbe, rau = b.misch(moos, farbe, b.misch(fein, [.035, .06, .012], [.14, .18, .04])), .85
    elif art == "boden":
        g, f, k = b.rausch(.35, 5), b.rausch(9, 9), b.rausch(34, 6)
        erde = b.misch(1.0, b.misch(b.stufe(f, .3, .7), [.035, .024, .015], [.125, .080, .045]), s["Erde"], "MULTIPLY")
        gr = b.rech("MULTIPLY", b.stufe(b.rech("ADD", b.rech("MULTIPLY", vc[2], .5), b.rech("MULTIPLY", g, .7)), .48, .68), .5 + .5 * s["Wiese"])
        erde = b.misch(gr, erde, b.misch(f, [c * .5 for c in s["Gruen"]], [c * 1.5 for c in s["Gruen"]]))
        weg = b.misch(1.0, b.misch(b.stufe(k, .35, .65), [.10, .078, .055], [.30, .24, .175]), s["Weg"], "MULTIPLY")
        fak = b.stufe(b.rech("ADD", vc[1], b.rech("MULTIPLY", b.rech("SUBTRACT", b.rausch(1.6, 6), .5), 1.4)), .45, .75)
        farbe, hoehe, rau, stark = b.misch(fak, erde, weg), b.rech("ADD", f, b.rech("MULTIPLY", k, .4)), .92, .7
    elif art == "bach":
        w = b.rausch(3.2, 3, (1, .5, 1))
        farbe, rau, hoehe, stark = b.misch(b.stufe(vc[0], .02, .16), [.09, .10, .06], [.008, .05, .05]), .05, w, .22
    else:
        fein = b.rausch(18, 7, ort=ort)
        farbe = b.misch(1.0, b.misch(vc[0], [c * .62 for c in s["A"]], [min(c * 1.35, .95) for c in s["A"]]), b.misch(b.stufe(fein, .3, .7), [.72] * 3, [1.12] * 3), "MULTIPLY")
        rau, hoehe, stark = s.get("Rau", .8), fein, .25
    if isinstance(farbe, list):
        bsdf.inputs["Base Color"].default_value = (*farbe, 1)
    else:
        b.L.new(farbe, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rau
    if hoehe:
        b.L.new(b("Bump", {"Height": hoehe, "Strength": stark, "Distance": .05}), bsdf.inputs["Normal"])
    return m


def netz(teil, cache={}):
    if teil not in cache:
        p = os.path.join(WALD, "SM_Wald_%s.fbx" % teil)
        if not os.path.exists(p):
            p = os.path.join(AKAD, "SM_Akad_%s.fbx" % teil)
        vor = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=p, use_custom_normals=True)
        neu = [o for o in bpy.data.objects if o not in vor]
        o = next(o for o in neu if o.type == "MESH")
        me = o.data
        me.transform(o.matrix_world)
        for i, s in enumerate(me.materials):
            me.materials[i] = material(s.name)
        for q in neu:
            bpy.data.objects.remove(q)
        cache[teil] = me
    return cache[teil]


def setze(teil, x, y, z, yaw=0, s=1.0):
    ob = bpy.data.objects.new(teil, netz(teil))
    ob.matrix_world = Matrix.Translation((x, -y, z)) @ Matrix.Rotation(math.radians(-yaw), 4, "Z") @ Matrix.Scale(s, 4)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def szene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    teile = PLAN.teile()
    for teil, x, y, z, yaw, s, _ in teile:
        setze(teil, x, y, z, yaw, s)
    if PLAN.gelaende:
        setze("Boden_" + NAME, 0, 0, 0)
        return
    # vorhandener Akademie-Wald als Umgebung
    r = random.Random(3)
    setze("Waldboden", 48, 0, 0)
    setze("Torhaus", 40, 0, 0, 90)
    for i in range(5):
        for s in (-1, 1):
            setze("Mauer", 41, s * (10 + 5 * i), 0, 90)
    for x, y, g, h in ((43.3, 35, 1, 0), (43.3, -35, 1, 0), (-35, 25, 1.3, 0), (-20, -14, 1.5, 0), (-60, 8, 2.6, 6), (-75, -22, 2.2, 14), (-95, 24, 2.9, 18)):
        setze("Turm", x, y, h, 0, g)
    belegt = [(t[1], t[2], 7 if "baum" in t[0].lower() else 4) for t in teile if t[0].startswith(("Raunbaum", "Wurzelbogen", "Leuchtpilz_Riese"))]
    n = 0
    while n < 150:
        x, quer = r.uniform(52, 165), r.choice((-1, 1)) * r.uniform(5.2, 60)
        y = PLAN.weg_y(x) + quer
        if all(math.hypot(x - a, y - b) > c for a, b, c in belegt):
            belegt.append((x, y, 5.6))
            art, yaw, s, z = r.choice("AB"), r.uniform(0, 360), r.uniform(.9, 1.4), PLAN.hoehe(x, y) - .15
            for t in ("Buche_", "Laub_Buche_"):
                setze(t + art, x, y, z, yaw, s)
            n += 1
    for i in range(80):
        x = 51 + .92 * i
        for quer in (-1.05, 0, 1.05):
            if r.random() < (.86 if quer == 0 else .68):
                xx = x + r.uniform(-.14, .14) + (.46 if quer == 0 else 0)
                y = PLAN.weg_y(xx) + quer + r.uniform(-.12, .12)
                setze("Weg_Platte_" + r.choice("ABCDE"), xx, y, PLAN.hoehe(xx, y) - .02, r.choice((0, 180)) + r.uniform(-15, 15), r.uniform(.88, 1.05))


def licht():
    sc, l = bpy.context.scene, LICHT
    sc.world = w = bpy.data.worlds.new("W")
    b = Baum(w)
    h = b("SeparateXYZ", {0: b("NewGeometry", aus=4)}, 2)
    b.N["Background"].inputs[1].default_value = l["hell"]
    b.L.new(b.misch(b.stufe(h, -.25, .15), [c * 1.5 + .25 for c in l["himmel"]], list(l["himmel"])), b.N["Background"].inputs[0])
    s = bpy.data.lights.new("Sonne", "SUN")
    s.energy, s.angle, s.color = l["sonne"], .012 if NAME != "Duester" else .08, l["farbe"]
    so = bpy.data.objects.new("Sonne", s)
    yaw, pitch = math.radians(-l["yaw"]), math.radians(l["pitch"])
    so.rotation_euler = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch))).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(so)
    for x, y, z, farbe, lumen, radius in PLAN.lichter():
        p = bpy.data.lights.new("L", "POINT")
        p.energy, p.color, p.shadow_soft_size = lumen * .55, farbe, .25
        ob = bpy.data.objects.new("L", p)
        ob.location = (x, -y, z)
        sc.collection.objects.link(ob)
    if NAME == "Magisch":   # Lichtbahnen, die die Mission M101 am Weg setzt
        with open(os.path.join(wp.ORDNER, "Missionen", "M101.json"), encoding="utf-8") as f:
            bahnen = [q for q in json.load(f)["lights"] if "rot" in q and "s4_tor" in q["stages"]]
        for q in bahnen:
            p = bpy.data.lights.new("Bahn", "SPOT")
            p.energy, p.color, p.spot_size, p.spot_blend, p.shadow_soft_size = 16000, (1.0, .74, .42), math.radians(22), .6, .3
            ob = bpy.data.objects.new("Bahn", p)
            ob.location = (q["loc"][0] / 100, -q["loc"][1] / 100, q["loc"][2] / 100)
            n, d = math.radians(q["rot"][0]), math.radians(-q["rot"][1])
            ob.rotation_euler = Vector((math.cos(d) * math.cos(n), math.sin(d) * math.cos(n), math.sin(n))).to_track_quat("-Z", "Y").to_euler()
            sc.collection.objects.link(ob)
    # Dunst: ein Quader, unten dichter
    me = bpy.data.meshes.new("Dunst")
    me.from_pydata([(x, y, z) for x in (-5, 170) for y in (-62, 62) for z in (-4, 26)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    m = bpy.data.materials.new("Dunst")
    b = Baum(m)
    b.N.remove(b.N["Principled BSDF"])
    z = b("SeparateXYZ", {0: b("NewGeometry")}, 2)
    d = b.rech("MULTIPLY", b.stufe(z, -1, 16 if NAME != "Duester" else 9, 1.6, .35), b.stufe(b.rausch(.09, 3), .3, .7, .5, 1.5))
    v = b("VolumeScatter", {0: l["dunstfarbe"], "Density": b.rech("MULTIPLY", d, l["dunst"]), "Anisotropy": .45})
    b.L.new(v, b.N["Material Output"].inputs["Volume"])
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new("Dunst", me))


def main():
    os.makedirs(ZIEL, exist_ok=True)
    szene()
    licht()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces, c.volume_bounces = SAMPLES, True, 5, 3, 0
    c.use_adaptive_sampling, c.adaptive_threshold, c.sample_clamp_indirect = True, .03, 6
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = BREIT, BREIT * 9 // 16
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = LICHT["belichtung"]
    cam = bpy.data.objects.new("K", bpy.data.cameras.new("K"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 700
    for k in PLAN.kameras():
        if NUR and k["name"] not in NUR:
            continue
        cam.location = (k["x"], -k["y"], k["z"])
        cam.rotation_euler = (math.radians(90 + k["neigung"]), 0, math.radians(-k["dreh"] - 90))
        cam.data.angle = math.radians(k["fov"])
        sc.render.filepath = os.path.join(ZIEL, "%s_%s.png" % (NAME, k["name"]))
        bpy.ops.render.render(write_still=True)
        print("BILD", sc.render.filepath)


if __name__ == "__main__":
    main()
