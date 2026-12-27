"""Ganze Kostüme für Personen: Bild (Puppe angezogen) -> TripoSG -> hier ausrichten, bemalen (tier_farbe.py mensch), an das UEFN-Skelett hängen.

    blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/figur_kostuem.py -- form <Name> <Ordner>
        <Ordner>/<Name>_roh.glb auf die Umrisse von <Name>_roh.png legen -> <Name>.blend (Objekt "Koerper")
    … -- binden <Name> <Ordner> <Figur-Ordner> [bild]
        Kopf und Hände abschneiden, echte Hände vom Körper einsetzen, Gewichte vom Körper holen -> <Figur-Ordner>/SK_Body_K_<Name>.fbx (Material Kostuem + Haut)
Das Bild ist mit der Kamera der Puppe gemacht: 1024 x 1344, orthografisch 2,0 m hoch, Mitte z = 0,92 m.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figur_basis import *  # noqa: F401,F403
import figur_basis  # noqa: E402

ARG = sys.argv[sys.argv.index("--") + 1:]
WAS, NAME, ORDNER_ = ARG[0], ARG[1], Path(ARG[2])
MASS, MITTE_Z = 2.0 / 1344, 0.92


def ecken(me):
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    return v.reshape(-1, 3).astype(float)


def bild(datei):
    b = bpy.data.images.load(str(datei))
    p = np.empty(b.size[0] * b.size[1] * 4, np.float32)
    b.pixels.foreach_get(p)
    return p.reshape(b.size[1], b.size[0], 4)


def form():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ORDNER_ / (NAME + "_roh.glb")))
    ob = next(o for o in bpy.data.objects if o.type == "MESH")
    me = ob.data
    me.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world.identity()
    for o in list(bpy.data.objects):
        if o is not ob:
            bpy.data.objects.remove(o)
    v = ecken(me)
    weit = np.abs(v[:, 1] - np.median(v[:, 1])) > 0.5                        # TripoSG lässt manchmal Splitter vor der Figur schweben
    if weit.any():
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(weit)[0]], context="VERTS")
        bm.to_mesh(me)
        bm.free()
        v = ecken(me)
        print("KOSTUEM %d Ecken Splitter weg" % weit.sum())
    dunkel = bild(ORDNER_ / (NAME + "_roh.png"))[..., :3].min(2) < 0.80      # Schatten am Boden sind heller
    x = np.nonzero(dunkel.sum(0) > 2)[0]
    z = np.nonzero(dunkel.sum(1) > 2)[0]
    zx = (x[[0, -1]] - 511.5) * MASS
    zz = (z[[0, -1]] - 671.5) * MASS + MITTE_Z
    lo, hi = v.min(0), v.max(0)
    k = ((zx[1] - zx[0]) / (hi[0] - lo[0]), (zz[1] - zz[0]) / (hi[2] - lo[2]))
    print("KOSTUEM Umriss x %s z %s, Maßstab %.3f / %.3f" % (zx.round(3), zz.round(3), *k))
    assert abs(k[0] / k[1] - 1) < 0.12, "Form und Bild passen nicht zusammen"
    v = np.stack([(v[:, 0] - lo[0]) * k[0] + zx[0], v[:, 1] * (k[0] + k[1]) / 2, (v[:, 2] - lo[2]) * k[1] + zz[0]], 1)
    kopf = v[(v[:, 2] > 1.56) & (np.abs(v[:, 0]) < 0.12)]
    v[:, 1] += 0.005 - (kopf[:, 1].min() + kopf[:, 1].max()) / 2              # Kopfmitte wie bei den Köpfen
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.materials.clear()
    me.shade_smooth()
    me.update()
    ob.name = me.name = "Koerper"
    bpy.ops.wm.save_as_mainfile(filepath=str(ORDNER_ / (NAME + ".blend")))


def glatt(x, k, runden, staerke=1.0):
    """Werte über die Kanten mitteln; staerke je Ecke (0 = bleibt)."""
    m = np.maximum(np.bincount(k.ravel(), minlength=len(x)), 1)[:, None]
    for _ in range(runden):
        n = np.stack([np.bincount(k[:, 0], s[k[:, 1]], len(x)) + np.bincount(k[:, 1], s[k[:, 0]], len(x)) for s in x.T], 1) / m
        x = x + (n - x) * staerke
    return x


def binden():
    bpy.ops.wm.open_mainfile(filepath=str(ORDNER_ / (NAME + ".blend")))
    me = bpy.data.objects["Koerper"].data
    v = ecken(me)
    me.calc_loop_triangles()
    t = np.array([x.vertices[:] for x in me.loop_triangles])
    c = np.empty(len(v) * 4, np.float32)
    me.color_attributes["Col"].data.foreach_get("color", c)
    c = c.reshape(-1, 4)[:, :3].astype(float)
    k = np.array([e.vertices[:] for e in me.edges])

    figur_basis.ORDNER = ORDNER_
    f = Figur()
    koepfe = lade(Path(ARG[3]) / "SK_Kopf_06.fbx")
    kopf = np.concatenate([np.array([o.matrix_world @ p.co for p in o.data.vertices]) for o in koepfe])
    for o in koepfe:
        bpy.data.objects.remove(o)

    # Haut des gemalten Menschen: Kopf ganz, am Hals und an den Armen nach der Farbe
    gesicht = np.median(c[(np.abs(v[:, 0]) < 0.05) & (v[:, 1] < -0.04) & (np.abs(v[:, 2] - 1.545) < 0.03)], 0)
    ton = lambda q: q / np.maximum(q.sum(-1, keepdims=True), 1e-3)
    nah = np.linalg.norm(ton(c) - ton(gesicht), axis=1)
    haut = (nah < 0.075) & (c.sum(1) > gesicht.sum() * 0.25)
    hals = (v[:, 2] > 1.33) & (np.abs(v[:, 0]) < 0.17)
    arm = np.abs(v[:, 0]) > 0.33
    kinn = (np.abs(v[:, 0]) < 0.09) & (v[:, 2] > np.where(v[:, 1] < 0.0, 1.445, 1.475))   # hier malt der Schatten unterm Kinn grau statt hautfarben
    weg = np.where((v[:, 2] > 1.50) | kinn, 1.0, haut * (hals | arm)).astype(float)
    weg[np.abs(v[:, 0]) > 0.535] = 1
    weg = (glatt(weg[:, None], k, 60)[:, 0] > 0.5) & ~arm
    ende = []
    for seite, zeichen in (("l", 1), ("r", -1)):                             # Ärmel als sauberer Ring kürzen: vom Handgelenk zurück, solange der Ring überwiegend Haut ist
        hand, elle = f.u["hand_" + seite], f.u["lowerarm_" + seite]
        hier = v[:, 0] * zeichen > 0.30
        entlang = (v - hand) @ ((hand - elle) / np.linalg.norm(hand - elle))
        schnitt = 0.008
        while schnitt > -0.26:
            ring = hier & (entlang > schnitt - 0.012) & (entlang <= schnitt)
            if not ring.any() or haut[ring].mean() < 0.45:
                break
            schnitt -= 0.006
        ende.append((hier, entlang, schnitt))
    schnitt = min(x[2] for x in ende)                                        # beide Ärmel gleich lang; hochgekrempelt noch 1 cm weiter in den Umschlag
    schnitt -= 0.01 if schnitt < -0.03 else 0
    for hier, entlang, _ in ende:
        weg |= hier & (entlang > schnitt)
    print("KOSTUEM Ärmel enden %s mm vor dem Handgelenk" % [round(-x[2] * 1000) for x in ende])
    print("KOSTUEM Hautton %s, %d von %d Ecken weg" % (gesicht.round(2), weg.sum(), len(v)))
    haende = echte_haende(f, v[weg & arm], v[~weg & arm])
    t = t[~weg[t].any(1)]
    # Krümel, die beim Schneiden übrig bleiben: nur große Stücke behalten
    vater = np.arange(len(v))
    kk = np.concatenate([t[:, :2], t[:, 1:]])
    while True:
        m = np.minimum(vater[kk[:, 0]], vater[kk[:, 1]])
        neu = vater.copy()
        np.minimum.at(neu, kk[:, 0], m)
        np.minimum.at(neu, kk[:, 1], m)
        neu = neu[neu]
        if (neu == vater).all():
            break
        vater = neu
    gross = np.bincount(vater[t[:, 0]], minlength=len(v))
    t = t[gross[vater[t[:, 0]]] > 1500]

    # Gewichte: nächste Stelle auf dem Körper; je weiter der Stoff absteht, desto weicher verteilt
    # Gerechnet wird auf 8-mm-Zellen, sonst dauert das Glätten eine Viertelstunde
    p = f.puppe
    baum = BVHTree.FromPolygons(p.v.tolist(), p.t.tolist())
    ok = np.zeros(len(v), bool)
    ok[t.ravel()] = True
    _, zelle = np.unique(np.floor(v / 0.008).astype(int), axis=0, return_inverse=True)
    zelle = zelle.ravel()
    zahl = np.bincount(zelle)
    zv = np.stack([np.bincount(zelle, q) for q in v.T], 1) / zahl[:, None]
    kz = zelle[k[ok[k].all(1)]]
    kz = np.unique(np.sort(kz[kz[:, 0] != kz[:, 1]], 1), axis=0)
    zw, ab = np.zeros((len(zv), len(f.knochen))), np.zeros(len(zv))
    for i, q in enumerate(zv.tolist()):
        ort, _, j, ab[i] = baum.find_nearest(q)
        g = 1 / (np.linalg.norm(p.v[p.t[j]] - np.array(ort), axis=1) + 1e-4)
        zw[i] = (p.w[p.t[j]] * g[:, None]).sum(0) / g.sum()
    behalten = np.nonzero(zw.any(0))[0]
    ww = glatt(zw[:, behalten], kz, 15, np.clip((ab - 0.015) / 0.05, 0.05, 1)[:, None])
    # Schulter: über dem Gelenk gehört der Stoff zum Schlüsselbein, sonst wandert er bei hängendem Arm nach außen und steht als Beule ab
    for x in "lr":
        gelenk, elle = f.u["upperarm_" + x], f.u["lowerarm_" + x]
        r = np.clip(((zv - gelenk) @ ((elle - gelenk) / np.linalg.norm(elle - gelenk)) + 0.02) / 0.13, 0, 1)
        grenze = r * r * (3 - 2 * r)
        arm_ = [i for i, j in enumerate(behalten) if f.knochen[j].endswith("_" + x) and f.knochen[j].startswith(("upperarm", "lowerarm", "hand"))]
        schluessel = list(behalten).index(f.nr["clavicle_" + x])
        summe = ww[:, arm_].sum(1)
        neu = np.minimum(summe, grenze)
        ww[:, arm_] *= (neu / np.maximum(summe, 1e-6))[:, None]
        ww[:, schluessel] += summe - neu
    unten = np.clip((0.95 - zv[:, 2]) / 0.1, 0, 1) * np.clip((ab - 0.03) / 0.05, 0, 1) * np.clip((zv[:, 2] - 0.16) / 0.06, 0, 1)    # Rock und Mantelschoß: kräftig glätten, links und rechts dürfen sich nicht zerren
    hoehe = np.clip((zv[:, 2] / 0.02).astype(int), 0, 99)                     # nur Höhen, in denen Stoff zwischen den Beinen hängt: weite Hosen und Waden bleiben am Bein
    mitte = np.bincount(hoehe, np.abs(zv[:, 0]) < 0.012, 100) > 0
    unten *= np.convolve(mitte, np.ones(5) / 5, "same")[hoehe]
    ww = glatt(ww, kz, 800, unten[:, None])
    fein = glatt(np.concatenate([ww, unten[:, None]], 1)[zelle], k[ok[k].all(1)], 8)
    w = np.zeros((len(v), len(f.knochen)))
    w[:, behalten], unten = fein[:, :-1], fein[:, -1]
    print("KOSTUEM Gewichte fertig", len(zv), flush=True)
    pk = f.nr["pelvis"]
    a = (0.30 * unten)[:, None]
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-6) * (1 - a)
    w[:, pk] += a[:, 0]

    # Büste und Unterarme liegen darunter: der Stoff bleibt 1 cm darüber
    from mathutils.kdtree import KDTree
    kb = KDTree(len(kopf))
    for i, q in enumerate(kopf.tolist()):
        kb.insert(q, i)
    kb.balance()
    achse = np.array((0, 0.035, 0))
    for i in np.nonzero(ok & (v[:, 2] > 1.25) & (np.abs(v[:, 0]) < 0.21))[0]:
        q = np.array(kb.find(v[i].tolist())[0])
        r = (q - achse) * (1, 1, 0.4 if q[2] < 1.42 else 0) - (0, 0, 0.4 * 1.25 if q[2] < 1.42 else 0)
        r /= np.linalg.norm(r)
        tief = (q - v[i]) @ r + 0.010
        if 0 < tief < 0.06:
            v[i] += r * tief
    n = np.zeros(len(v), int)
    benutzt = np.unique(t)
    n[benutzt] = np.arange(len(benutzt))
    t, v, w, c = n[t], v[benutzt], w[benutzt], c[benutzt]
    c = innen_bemalen(v, t, c)
    lin = np.clip(c * 0.9, 0, 1)
    s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-6) ** (1 / 2.4) - 0.055)[t]
    hv, ht, hw, huv = haende
    uv2 = np.concatenate([np.stack([s[..., 2], np.zeros(s.shape[:2])], -1), np.zeros((len(ht), 3, 2))])
    teil = Teil(np.concatenate([v, hv]), np.concatenate([t, ht + len(v)]), np.concatenate([w, hw]), m=np.r_[np.zeros(len(t), int), np.ones(len(ht), int)],
                uv=np.concatenate([np.stack([s[..., 0], 1 - s[..., 1]], -1), huv]))
    ob = f.schreiben(teil, "SK_Body_K_" + NAME, ARG[3], mats=("Kostuem", "Haut"), uv2=uv2)
    lin = np.concatenate([lin, np.full((len(hv), 3), (0.5, 0.3, 0.2))])
    print("KOSTUEM %s: %d Dreiecke, %s bis %s" % (NAME, len(t), v.min(0).round(2), v.max(0).round(2)))
    if "bild" in ARG:
        vorschau(f, ob, lin)


def innen_bemalen(v, t, c):
    """Zwischen den Beinen sieht keine Ansicht hin, dort landen helle und dunkle Flecken: Farbe von der nächsten gut gesehenen Stelle desselben Beins."""
    from mathutils.kdtree import KDTree
    q = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    n = np.stack([np.bincount(t.ravel(), np.repeat(q[:, i], 3), len(v)) for i in range(3)], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    c0, c, hier = c, c.copy(), (v[:, 2] > 0.13) & (v[:, 2] < 0.95) & (np.abs(v[:, 0]) < 0.25)
    for s in (-1, 1):
        seite = hier & (v[:, 0] * s >= 0)
        anteil = np.clip((-n[:, 0] * s - 0.15) / 0.25, 0, 1) * seite
        gut = np.nonzero(seite & (np.abs(n[:, 1]) > 0.75) & (anteil == 0))[0][::4]
        if len(gut) < 200:
            continue
        b = KDTree(len(gut))
        for j, i in enumerate(gut):
            b.insert(v[i].tolist(), j)
        b.balance()
        for i in np.nonzero(anteil > 0)[0]:
            soll = np.median(c0[gut[[x[1] for x in b.find_n(v[i].tolist(), 9)]]], 0)
            fremd = np.clip((abs(np.log((c0[i].sum() + 0.05) / (soll.sum() + 0.05))) - 0.35) / 0.35, 0, 1)   # nur Ausreißer, das Gewebe bleibt scharf
            c[i] += (soll - c[i]) * anteil[i] * fremd
    return c


def echte_haende(f, weg, stoff):
    """Hände und freie Unterarme aus SK_Body_Mittel: alles, was näher an der abgeschnittenen Haut liegt als am Stoff (1,5 cm Zugabe unter dem Ärmel)."""
    from mathutils.kdtree import KDTree

    def baum(q):
        b = KDTree(len(q))
        for i, x in enumerate(q.tolist()):
            b.insert(x, i)
        b.balance()
        return b
    o = lade(Path(ARG[3]) / "SK_Body_Mittel.fbx")[0]
    me = o.data
    me.calc_loop_triangles()
    v = ecken(me) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
    t = np.array([x.vertices[:] for x in me.loop_triangles])
    l = np.array([x.loops[:] for x in me.loop_triangles])
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv)
    w = np.zeros((len(v), len(f.knochen)))
    platz = {g.index: f.nr[g.name] for g in o.vertex_groups if g.name in f.nr}
    for i, e in enumerate(me.vertices):
        for g in e.groups:
            if g.group in platz:
                w[i, platz[g.group]] = g.weight
    # Hand und Unterarm sind zwei Stücke mit einem Spalt am Handgelenk: offene Ränder aufeinanderziehen
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    e, zahl = np.unique(e, axis=0, return_counts=True)
    rand = np.unique(e[zahl == 1])
    teil = np.arange(len(v))
    while True:
        m = np.minimum(teil[e[:, 0]], teil[e[:, 1]])
        neu = teil.copy()
        np.minimum.at(neu, e[:, 0], m)
        np.minimum.at(neu, e[:, 1], m)
        neu = neu[neu]
        if (neu == teil).all():
            break
        teil = neu
    ziel = v.copy()
    for i in rand:
        andere = rand[(teil[rand] != teil[i])]
        if len(andere):
            d = np.linalg.norm(v[andere] - v[i], axis=1)
            if d.min() < 0.02:
                j = andere[d.argmin()]
                if teil[i] > teil[j]:
                    ziel[i] = v[j]
    print("KOSTUEM Handgelenk: %d Randpunkte geschlossen" % (ziel != v).any(1).sum())
    v = ziel
    a, b = baum(weg), baum(stoff)
    nah = np.array([a.find(x)[2] < b.find(x)[2] + 0.015 for x in v.tolist()]) & (v[:, 2] > 0.7)
    behalten = nah[t].all(1)
    t, uv = t[behalten], uv.reshape(-1, 2)[l[behalten]]
    n, neu = np.unique(t, return_inverse=True)
    w = w[n]
    bpy.data.objects.remove(o)
    print("KOSTUEM Hände: %d Dreiecke bis x = %.2f" % (len(t), np.abs(v[n][:, 0]).min()))
    return v[n], neu.reshape(-1, 3), w / np.maximum(w.sum(1, keepdims=True), 1e-6), uv


def lade(datei):
    alt = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(datei))
    return [o for o in bpy.data.objects if o not in alt and o.type == "MESH"]


def vorschau(f, ob, lin):
    """Kostüm mit Kopf und Händen, einmal in Ruhe von vorn und hinten, einmal im Schritt."""
    s = bpy.context.scene
    if ob.data.vertices[0].co.length > 5:                          # schreiben() hat das Netz in den Raum des Skeletts gelegt
        ob.matrix_parent_inverse.identity()
    col = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    col.data.foreach_set("color", np.concatenate([lin, np.ones((len(lin), 1))], 1).astype(np.float32).ravel())
    m = ob.data.materials[0]
    ob.data.materials[1] = m
    m.use_nodes = True
    a = m.node_tree.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Col"
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    m.node_tree.links.new(a.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    h = bpy.data.materials.new("H")
    h.use_nodes = True
    next(x for x in h.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.5, 0.3, 0.2, 1)
    for d in ("SK_Kopf_06",):
        for o in lade(Path(ARG[3]) / (d + ".fbx")):
            for x in o.material_slots:
                x.material = h
            for x in o.modifiers:
                if x.type == "ARMATURE":
                    x.object = f.arm
    s.render.engine, s.cycles.samples = "CYCLES", 32
    s.view_settings.view_transform = "AgX"
    w = s.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.55, 0.62, 1)
    l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
    l.data.energy, l.data.angle, l.rotation_euler = 3.5, 0.1, (0.9, 0.1, 0.7)
    s.collection.objects.link(l)
    kam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(kam)
    s.camera, kam.data.lens = kam, 70
    s.render.resolution_x, s.render.resolution_y = 700, 1000
    s.render.image_settings.file_format = "JPEG"

    def dreh(k, achse, grad):
        q = f.arm.pose.bones[k]
        q.rotation_mode = "QUATERNION"
        welt = Matrix.Rotation(math.radians(grad), 3, achse)
        ruhe = (f.arm.matrix_world @ q.bone.matrix_local).to_3x3().normalized()
        q.rotation_quaternion = (ruhe.inverted() @ welt @ ruhe).to_quaternion()

    for i, (weg, pose) in enumerate((((0.9, -4.6), 0), ((-1.6, 4.4), 0), ((2.6, -3.9), 1), ((-3.4, 3.2), 1))):
        if pose:
            for k, a_, g in (("thigh_l", "X", -28), ("thigh_r", "X", 24), ("calf_r", "X", 30), ("upperarm_l", "Y", 38), ("upperarm_r", "Y", -38), ("lowerarm_l", "X", -20), ("lowerarm_r", "X", -20)):
                dreh(k, a_, g)
        kam.location = (*weg, 1.25)
        kam.rotation_euler = (Vector((0, 0, 0.86)) - kam.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = str(ORDNER_ / ("vor_%s_%d.jpg" % (NAME, i)))
        bpy.ops.render.render(write_still=True)


form() if WAS == "form" else binden()
