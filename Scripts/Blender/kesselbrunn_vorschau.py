"""
Vorschau von Kesselbrunn ohne Unreal: setzt die FBX-Teile nach demselben Plan zusammen und rendert mit Cycles.
Materialien sind nur Näherungen, Bäume sind Platzhalter (im Spiel: Megaplants). Zum Prüfen von Aufbau, Maßstab und Licht.

  blender -b --factory-startup -P Scripts/Blender/kesselbrunn_vorschau.py -- <Ordner Dorf-FBX> <Ordner Akademie-FBX> <Zielordner> [Kamera,Kamera] [Breite] [Samples] [nacht]
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HIER, "..", "Python")]
import kesselbrunn_plan as kp  # noqa: E402

A = sys.argv[sys.argv.index("--") + 1:]
DORF, AKAD, ZIEL = A[:3]
NUR = [k for k in (A[3] if len(A) > 3 else "").split(",") if k and k != "alle"]
BREIT = int(A[4]) if len(A) > 4 else 960
SAMPLES = int(A[5]) if len(A) > 5 else 48
NACHT = "nacht" in A
PLAN = kp.Plan()

# Farbe, Rauheit, Metall, Fleckigkeit
STOFF = {
    "Stein": ((0.27, 0.262, 0.245), 0.9), "Zier": ((0.42, 0.385, 0.32), 0.85), "Moertel": ((0.13, 0.125, 0.115), 0.95), "Dach": ((0.085, 0.1, 0.115), 0.6),
    "Kupfer": ((0.12, 0.27, 0.215), 0.6), "Holz": ((0.095, 0.05, 0.026), 0.7), "Eisen": ((0.05, 0.05, 0.055), 0.5), "Kopfstein": ((0.21, 0.195, 0.175), 0.7),
    "Fuge": ((0.16, 0.13, 0.095), 0.95), "Erde": ((0.07, 0.05, 0.035), 0.95), "Balken": ((0.085, 0.052, 0.032), 0.8), "PutzOcker": ((0.56, 0.37, 0.17), 0.95), "PutzCreme": ((0.64, 0.55, 0.4), 0.95),
    "PutzRose": ((0.55, 0.32, 0.22), 0.95), "LadenGruen": ((0.06, 0.13, 0.07), 0.6), "LadenBlau": ((0.07, 0.13, 0.2), 0.6), "LadenRot": ((0.27, 0.05, 0.035), 0.6),
    "LadenBraun": ((0.16, 0.08, 0.035), 0.6), "Rahmen": ((0.5, 0.45, 0.36), 0.6), "Ziegel": ((0.3, 0.12, 0.07), 0.9), "StoffRot": ((0.42, 0.05, 0.035), 0.9),
    "StoffCreme": ((0.68, 0.6, 0.45), 0.9), "StoffBlau": ((0.06, 0.14, 0.27), 0.9), "StoffGold": ((0.62, 0.35, 0.07), 0.9), "Brot": ((0.42, 0.2, 0.07), 0.7),
    "Apfel": ((0.42, 0.045, 0.02), 0.35), "Kohl": ((0.17, 0.28, 0.08), 0.6), "Kuerbis": ((0.62, 0.22, 0.03), 0.5), "Papier": ((0.62, 0.54, 0.38), 0.9),
    "Efeu": ((0.035, 0.075, 0.018), 0.6), "Gras": ((0.09, 0.15, 0.03), 0.7), "Laub": ((0.26, 0.11, 0.03), 0.7), "Bluete": ((0.6, 0.05, 0.07), 0.6),
    "DingHolz": ((0.17, 0.09, 0.042), 0.72), "DingEisen": ((0.2, 0.2, 0.2), 0.45), "DingGold": ((0.75, 0.48, 0.19), 0.3), "Bronze": ((0.32, 0.19, 0.08), 0.4),
    "Krone": ((0.09, 0.13, 0.03), 0.8), "Rinde": ((0.11, 0.09, 0.07), 0.9),
    "Mauer": ((0.33, 0.29, 0.235), 0.9), "Flussstein": ((0.3, 0.29, 0.27), 0.75), "Mauerfuge": ((0.2, 0.17, 0.13), 0.95),
    "PutzGelb": ((0.68, 0.46, 0.15), 0.95), "PutzGruen": ((0.3, 0.42, 0.24), 0.95), "PutzBlau": ((0.24, 0.37, 0.48), 0.95), "PutzLila": ((0.4, 0.27, 0.45), 0.95),
    "LadenLila": ((0.2, 0.07, 0.27), 0.6), "LadenTuerkis": ((0.03, 0.27, 0.27), 0.6), "LadenGelb": ((0.58, 0.34, 0.05), 0.6),
    "DachRot": ((0.3, 0.09, 0.05), 0.7), "DachGruen": ((0.07, 0.17, 0.12), 0.65), "DachBlau": ((0.06, 0.12, 0.23), 0.6), "DachLila": ((0.16, 0.08, 0.2), 0.65),
    "Busch": ((0.045, 0.09, 0.02), 0.6), "Farn": ((0.07, 0.14, 0.03), 0.6), "Blume": ((0.75, 0.7, 0.55), 0.6), "Rose": ((0.6, 0.07, 0.12), 0.6), "Hortensie": ((0.4, 0.3, 0.65), 0.6), "Kirsche": ((0.85, 0.42, 0.52), 0.6),
}
# Eigenes Leuchten: Farbe, Stärke am Abend, Stärke nachts (Farben wie in build_kesselbrunn.py)
LEUCHT = {"TrankRot": ((0.9, 0.06, 0.08), 0.35, 1.5), "TrankGruen": ((0.12, 0.8, 0.2), 0.3, 1.4), "TrankBlau": ((0.08, 0.35, 0.95), 0.35, 1.5), "TrankLila": ((0.5, 0.12, 0.9), 0.35, 1.5),
          "LampionRot": ((1.0, 0.07, 0.025), 0.8, 2.2), "LampionGold": ((1.0, 0.4, 0.05), 1.0, 2.6), "LampionBlau": ((0.05, 0.25, 1.0), 0.8, 2.2), "LampionGruen": ((0.1, 0.75, 0.12), 0.6, 1.6),
          "SudGruen": ((0.2, 1.0, 0.25), 1.6, 5.0), "SudLila": ((0.65, 0.2, 1.0), 1.8, 5.5)}
RAUCH = {"Dampf": (0.9, 0.9, 0.9), "Rauch": (0.6, 0.6, 0.62), "RauchRosa": (0.95, 0.35, 0.6), "RauchGruen": (0.35, 0.85, 0.4), "RauchBlau": (0.3, 0.55, 0.95), "RauchGold": (0.95, 0.7, 0.25), "RauchLila": (0.62, 0.35, 0.95)}
METALL = ("DingEisen", "DingGold", "Bronze", "Eisen")


def material(name):
    n = name.split(".")[0]
    m = bpy.data.materials.get("V_" + n)
    if m:
        return m
    m = bpy.data.materials.new("V_" + n)
    m.use_nodes = True
    t = m.node_tree
    N, L = t.nodes, t.links
    b = N["Principled BSDF"]
    leucht = {"Glas": ((1.0, 0.55, 0.22), 5.0 if NACHT else 0.22), "GlasDunkel": ((1.0, 0.5, 0.2), 0.3 if NACHT else 0.02), "Lampe": ((1.0, 0.45, 0.13), 60 if NACHT else 22),
              "Quarz": ((0.35, 0.75, 1.0), 1.6 if NACHT else 0.35), "Rune": ((0.35, 0.8, 1.0), 10), "RuneFern": ((0.3, 0.8, 1.0), 2.5), "LichtWarm": ((1.0, 0.45, 0.13), 14 if NACHT else 6)}
    if n in LEUCHT:
        leucht[n] = (LEUCHT[n][0], LEUCHT[n][2 if NACHT else 1])
    if n in leucht:
        b.inputs["Base Color"].default_value = (0.03, 0.035, 0.04, 1) if n.startswith("Glas") else (*leucht[n][0], 1)
        b.inputs["Roughness"].default_value = 0.08
        b.inputs["Emission Color"].default_value = (*leucht[n][0], 1)
        b.inputs["Emission Strength"].default_value = leucht[n][1]
        return m
    if n in ("Wasser", "Gischt"):
        b.inputs["Base Color"].default_value = (0.01, 0.03, 0.03, 1) if n == "Wasser" else (0.8, 0.9, 1, 1)
        b.inputs["Roughness"].default_value = 0.04 if n == "Wasser" else 0.3
        if n == "Wasser":
            w, u = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump")
            w.inputs["Scale"].default_value = 5
            u.inputs["Strength"].default_value = 0.12
            L.new(w.outputs[0], u.inputs["Height"])
            L.new(u.outputs[0], b.inputs["Normal"])
        return m
    if n in RAUCH:
        N.remove(b)
        tr, em, mi = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfDiffuse"), N.new("ShaderNodeMixShader")
        em.inputs[0].default_value = (*RAUCH[n], 1)
        vc, sp, no, ma = N.new("ShaderNodeVertexColor"), N.new("ShaderNodeSeparateColor"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMath")
        vc.layer_name = "Col"
        no.inputs["Scale"].default_value = 1.6
        no.inputs["Detail"].default_value = 5
        L.new(vc.outputs[0], sp.inputs[0])
        ma.operation = "MULTIPLY"
        rx = N.new("ShaderNodeMapRange")
        rx.inputs[1].default_value, rx.inputs[2].default_value, rx.inputs[3].default_value, rx.inputs[4].default_value = 1, 0, 0, 1
        ry = N.new("ShaderNodeMapRange")
        ry.inputs[1].default_value, ry.inputs[2].default_value, ry.inputs[3].default_value, ry.inputs[4].default_value = 1, 0.1, 0, 0.3 if n in ("Dampf", "Rauch") else 0.6
        rn = N.new("ShaderNodeMapRange")
        rn.inputs[1].default_value, rn.inputs[2].default_value = 0.42, 0.75
        L.new(sp.outputs[0], rx.inputs[0]); L.new(sp.outputs[2], ry.inputs[0]); L.new(no.outputs[0], rn.inputs[0])
        m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
        L.new(rx.outputs[0], ma.inputs[0]); L.new(ry.outputs[0], ma.inputs[1]); L.new(ma.outputs[0], m2.inputs[0]); L.new(rn.outputs[0], m2.inputs[1])
        L.new(m2.outputs[0], mi.inputs[0]); L.new(tr.outputs[0], mi.inputs[1]); L.new(em.outputs[0], mi.inputs[2])
        L.new(mi.outputs[0], N["Material Output"].inputs[0])
        return m
    farbe, rau = STOFF.get(n, ((0.5, 0.0, 0.5), 0.8))
    geo, vc, sep = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVertexColor"), N.new("ShaderNodeSeparateColor")
    vc.layer_name = "Col"
    L.new(vc.outputs[0], sep.inputs[0])

    def rausch(skala, detail=6, quelle=None):
        x = N.new("ShaderNodeTexNoise")
        x.inputs["Scale"].default_value = skala
        x.inputs["Detail"].default_value = detail
        L.new((quelle or geo.outputs["Position"]), x.inputs["Vector"])
        return x.outputs[0]

    def rechne(op, a, b_, c=None):
        x = N.new("ShaderNodeMath")
        x.operation = op
        for i, q in enumerate((a, b_, c)):
            if q is None:
                continue
            if isinstance(q, (int, float)):
                x.inputs[i].default_value = q
            else:
                L.new(q, x.inputs[i])
        return x.outputs[0]

    grob, fein = rausch(0.7), rausch(9, 10)
    hell = rechne("MULTIPLY", rechne("MULTIPLY_ADD", sep.outputs[0], 0.6, 0.7), rechne("MULTIPLY", rechne("MULTIPLY_ADD", grob, 0.9, 0.55), rechne("MULTIPLY_ADD", fein, 0.7, 0.65)))
    hoehe = fein
    if n in ("Balken", "Holz", "Rahmen", "DingHolz") or n.startswith("Laden"):   # Maserung über Generated-Koordinaten entlang der Balken
        mp = N.new("ShaderNodeMapping")
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (14, 14, 0.9)
        senk = rausch(1.6, 8, mp.outputs[0])
        mq = N.new("ShaderNodeMapping")
        L.new(geo.outputs["Position"], mq.inputs["Vector"])
        mq.inputs["Scale"].default_value = (0.9, 0.9, 14)
        waag = rausch(1.6, 8, mq.outputs[0])
        mx = N.new("ShaderNodeMix")
        L.new(rechne("GREATER_THAN", sep.outputs[2], 0.2), mx.inputs[0])
        L.new(senk, mx.inputs[2]); L.new(waag, mx.inputs[3])
        hell = rechne("MULTIPLY", rechne("MULTIPLY_ADD", sep.outputs[0], 0.6, 0.7), rechne("MULTIPLY_ADD", mx.outputs[0], 2.2, -0.1))
        hoehe = mx.outputs[0]
    f = N.new("ShaderNodeMix")
    f.data_type = "RGBA"
    f.blend_type = "MULTIPLY"
    f.inputs[0].default_value = 1
    grund = N.new("ShaderNodeRGB")
    grund.outputs[0].default_value = (*farbe, 1)
    quelle = grund.outputs[0]
    if n == "Boden":
        def misch(fak, a, b_):
            x = N.new("ShaderNodeMix")
            x.data_type = "RGBA"
            L.new(fak, x.inputs[0])
            for i, q in ((6, a), (7, b_)):
                if isinstance(q, tuple):
                    x.inputs[i].default_value = (*q, 1)
                else:
                    L.new(q, x.inputs[i])
            return x.outputs[2]
        quelle = misch(sep.outputs[1], misch(sep.outputs[2], (0.085, 0.055, 0.03), (0.09, 0.125, 0.035)), (0.24, 0.2, 0.15))
    if n in ("Bluete", "Krone"):
        r = N.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = (0.5, 0.02, 0.03, 1) if n == "Bluete" else (0.05, 0.085, 0.02, 1)
        r.color_ramp.elements[1].color = (0.85, 0.4, 0.45, 1) if n == "Bluete" else (0.3, 0.2, 0.04, 1)
        oi = N.new("ShaderNodeObjectInfo")
        L.new(sep.outputs[0] if n == "Bluete" else oi.outputs["Random"], r.inputs[0])
        quelle = r.outputs[0]
    comb = N.new("ShaderNodeCombineColor")
    for i in range(3):
        L.new(hell, comb.inputs[i])
    L.new(quelle, f.inputs[6])
    L.new(comb.outputs[0], f.inputs[7])
    L.new(f.outputs[2], b.inputs["Base Color"])
    if n in ("Mauer", "Flussstein", "Zier", "Stein") or n.startswith("Dach"):   # jeder Stein eigener Ton: grau, ocker, rostig, moosig
        r = N.new("ShaderNodeValToRGB")
        e = r.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0.72, 0.86, 1.05, 1)
        e[1].position, e[1].color = 1.0, (1.35, 1.0, 0.68, 1)
        for ort, c in ((0.35, (1, 1, 1, 1)), (0.7, (1.12, 1.0, 0.85, 1))):
            e.new(ort).color = c
        L.new(sep.outputs[1], r.inputs[0])
        x = N.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", "MULTIPLY"
        x.inputs[0].default_value = 0.45 if n.startswith("Dach") or n == "Zier" else 0.9
        L.new(f.outputs[2], x.inputs[6]); L.new(r.outputs[0], x.inputs[7])
        flecken = N.new("ShaderNodeMix")   # Flechten und Moos
        flecken.data_type = "RGBA"
        mr = N.new("ShaderNodeMapRange")
        mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[4].default_value = 0.6, 0.72, 0.55
        L.new(rausch(3.3, 9), mr.inputs[0]); L.new(mr.outputs[0], flecken.inputs[0]); L.new(x.outputs[2], flecken.inputs[6])
        flecken.inputs[7].default_value = (0.1, 0.115, 0.04, 1)
        L.new(flecken.outputs[2], b.inputs["Base Color"])
        poren = rausch(38, 4)
        hoehe = rechne("MULTIPLY_ADD", poren, 0.45, fein)
    if n.startswith("Putz"):
        hoehe = rechne("MULTIPLY_ADD", rausch(55, 3), 0.35, fein)
    b.inputs["Roughness"].default_value = rau
    b.inputs["Metallic"].default_value = 0.85 if n in METALL else 0
    if n in ("Efeu", "Gras", "Laub", "Bluete", "Krone", "Busch", "Farn", "Blume", "Rose", "Hortensie", "Kirsche"):
        b.inputs["Subsurface Weight"].default_value = 0.0
        b.inputs["Transmission Weight"].default_value = 0.0
    else:
        u = N.new("ShaderNodeBump")
        u.inputs["Strength"].default_value = 0.8 if n in ("Mauer", "Flussstein", "Zier") else 0.35
        u.inputs["Distance"].default_value = 0.02
        L.new(hoehe, u.inputs["Height"])
        L.new(u.outputs[0], b.inputs["Normal"])
    return m


def netz(teil, cache={}):
    if teil in cache:
        return cache[teil]
    if teil.startswith("/"):
        me = platzhalter(teil)
    else:
        akad = teil.startswith(("Akad_", "Kampf_"))
        pfad = os.path.join(AKAD if akad else DORF, ("SM_" if akad else "SM_Kessel_") + teil + ".fbx")
        vor = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=pfad, use_custom_normals=True)
        neu = [o for o in bpy.data.objects if o not in vor and o.type == "MESH"]
        me = neu[0].data
        me.transform(neu[0].matrix_world)
        for i, s in enumerate(me.materials):
            me.materials[i] = material(s.name)
        for o in neu:
            bpy.data.objects.remove(o)
    cache[teil] = me
    return me


def platzhalter(pfad):
    """Grobe Laubbäume, Büsche, Farn und Felsen anstelle der Megaplants/Megascans."""
    r = random.Random(pfad)
    vs, fs, ms = [], [], []

    def blatt(p, s):
        a = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        b = a.orthogonal().normalized()
        o = len(vs)
        vs.extend([tuple(p + a * s), tuple(p + b * s * 0.6), tuple(p - a * s), tuple(p - b * s * 0.6)])
        fs.append([o, o + 1, o + 2, o + 3])
        ms.append(0)

    def ast(a, b, ra, rb):
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        o = len(vs)
        for p, q in ((a, ra), (b, rb)):
            vs.extend(tuple(p + (u * math.cos(k * math.pi / 3) + w * math.sin(k * math.pi / 3)) * q) for k in range(6))
        for k in range(6):
            fs.append([o + k, o + (k + 1) % 6, o + 6 + (k + 1) % 6, o + 6 + k])
            ms.append(1)
    if "Sapling" in pfad or "_Tree_" in pfad or "Tree_" in pfad:
        klein = "Sapling" in pfad
        H = 2.6 if klein else r.uniform(12, 16)
        ast(Vector((0, 0, -0.5)), Vector((0, 0, H * 0.9)), H * 0.02, H * 0.006)
        for i in range(8 if klein else 30):
            z = H * r.uniform(0.2, 0.95)
            a = r.uniform(0, 6.283)
            l = H * 0.34 * math.sqrt(max(1 - ((z / H - 0.5) / 0.55) ** 2, 0.05)) * r.uniform(0.6, 1)
            e = Vector((l * math.cos(a), l * math.sin(a), z + l * 0.45))
            ast(Vector((0, 0, z)), e, H * 0.007, 0.01)
            for _ in range(60 if klein else 420):
                k = r.uniform(0.25, 1.1)
                p = Vector((0, 0, z)).lerp(e, k) + Vector((r.gauss(0, H * 0.045), r.gauss(0, H * 0.045), r.gauss(0, H * 0.035)))
                blatt(p, 0.09 if klein else 0.16)
        mats = ["Krone", "Rinde"]
    elif "Fern" in pfad:
        for i in range(11):
            a = i * 0.571 + r.random() * 0.3
            for k in range(1, 16):
                q = k / 16
                p = Vector((0.55 * q * math.cos(a), 0.55 * q * math.sin(a), 0.5 * math.sin(q * 2.3)))
                blatt(p, 0.07 * (1.15 - q))
        mats = ["Gras", "Gras"]
    else:
        import bmesh
        from mathutils import noise
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.5)
        me = bpy.data.meshes.new("fels")
        for v in bm.verts:
            v.co *= 1 + 0.5 * noise.noise(v.co * 2.1) + 0.15 * noise.noise(v.co * 7)
        bm.to_mesh(me)
        me.materials.append(material("Stein"))
        return me
    me = bpy.data.meshes.new("ph")
    me.from_pydata(vs, [], fs)
    for m in mats:
        me.materials.append(material(m))
    me.polygons.foreach_set("material_index", ms)
    c = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    v = []
    for p in me.polygons:
        q = r.random()
        v += [q, q, 0, 1] * len(p.vertices)
    c.data.foreach_set("color", v)
    return me


def szene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    col = bpy.context.scene.collection
    for i, (teil, o, n, z, dreh, s, gruppe) in enumerate(PLAN.teile_fest()):
        me = netz(teil)
        g = s[1] if isinstance(s, tuple) else s
        b = kp.bewegung(teil)
        if b:   # Standbild einer Bewegung: Schild schwingt gerade, Vogel ist irgendwo auf seinem Kreis
            w = i * 2.4
            if b[0] == "Kreisen":
                o, n, dreh = o + b[3] / 100 * math.cos(w), n + b[3] / 100 * math.sin(w), math.degrees(w) + 180
        ob = bpy.data.objects.new("%s_%04d" % (teil.split("/")[-1], i), me)
        ob.matrix_world = Matrix.Translation((o, n, z)) @ Matrix.Rotation(math.radians(dreh), 4, "Z") @ Matrix.Rotation(math.radians(b[1] * math.sin(i * 2.4)) if b and b[0] == "Tanzen" else 0, 4, "Y") @ Matrix.Scale(g, 4)
        col.objects.link(ob)
    for muster, start, ende, radius, anzahl, phase in PLAN.girlanden():
        for i in range(anzahl):
            o, n, z, dreh, flattern = PLAN.girlande_ort(ende, radius, anzahl, i, phase)
            ob = bpy.data.objects.new("Girlande", netz(muster[i % len(muster)]))
            ob.matrix_world = Matrix.Translation((start[0] + o, start[1] + n, start[2] + z)) @ Matrix.Rotation(math.radians(dreh), 4, "Z") @ Matrix.Rotation(math.radians(flattern), 4, "X")
            col.objects.link(ob)


def licht():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = N["Background"]
    if NACHT:
        bg.inputs[0].default_value = (0.02, 0.035, 0.075, 1)
        bg.inputs[1].default_value = 0.6
    else:
        sky = N.new("ShaderNodeTexSky")
        if hasattr(sky, "sun_disc"):
            sky.sun_disc = False
        for k in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
            try:
                sky.sky_type = k
                break
            except TypeError:
                pass
        l = PLAN.cfg["licht"]["abend"]["aendern"]["sun"]
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(-l["pitch"])
            sky.sun_rotation = math.radians(90 + l["yaw"] + 180)
        L.new(sky.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = 0.16
    l = PLAN.cfg["licht"]["abend"]["aendern"]["sun"]
    s = bpy.data.lights.new("Sonne", "SUN")
    s.energy = 0.12 if NACHT else 4.6
    s.angle = 0.012
    s.color = (0.6, 0.75, 1.0) if NACHT else (1.0, 0.79, 0.55)
    so = bpy.data.objects.new("Sonne", s)
    yaw, pitch = math.radians(-l["yaw"]), math.radians(l["pitch"])
    d = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))
    so.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(so)
    for o, n, z, *_ in PLAN.lampen() + PLAN.kleinlichter():
        p = bpy.data.lights.new("L", "POINT")
        p.energy, p.color, p.shadow_soft_size = (55 if NACHT else 14), (1.0, 0.5, 0.18), 0.1
        ob = bpy.data.objects.new("L", p)
        ob.location = (o, n, z)
        sc.collection.objects.link(ob)


def main():
    os.makedirs(ZIEL, exist_ok=True)
    szene()
    licht()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.cycles.transparent_max_bounces = 16
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = BREIT, BREIT * 9 // 16
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 1.0 if NACHT else 0.45
    cam = bpy.data.objects.new("K", bpy.data.cameras.new("K"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 600
    for k in PLAN.cfg["kameras"]:
        if NUR and k["name"] not in NUR:
            continue
        cam.location = (k["o"], k["n"], k["z"])
        cam.rotation_euler = (math.radians(90 + k["neigung"]), 0, math.radians(k["dreh"] - 90))
        cam.data.angle = math.radians(k["fov"])
        sc.render.filepath = os.path.join(ZIEL, k["name"] + ("_nacht" if NACHT else "") + ".png")
        bpy.ops.render.render(write_still=True)
        print("BILD", sc.render.filepath)


if __name__ == "__main__":   # schloss_vorschau.py nutzt nur die Materialien
    main()
