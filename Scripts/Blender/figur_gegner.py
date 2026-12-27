"""Menschliche Gegner: gebundenes Kostüm (figur_kostuem.py) + Kapuze mit Schulterkragen, Umhang und Maske, alles als eigener Stoff auf die Figur gefallen.

    blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/figur_gegner.py -- <Name> <Ordner Kostuem> <Figur-Ordner> [bild]
        <Figur-Ordner>/SK_Body_K_<GEGNER[Name].koerper>.fbx -> <Figur-Ordner>/SK_Gegner_<Name>.fbx
Materialien: Kostuem, Handschuh, Wolle, Umhang, Futter, Maske, Gold, Haut (um die Augen), AugeL, AugeR.
UV2.x ist bei Stoff, wie frei er hängt (weht im Material), beim Kostüm wie gehabt der Blauanteil.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figur_basis import *  # noqa: F401,F403
import figur_basis  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

ARG = sys.argv[sys.argv.index("--") + 1:]

NAME, ORDNER_, FIGUR = ARG[0], Path(ARG[1]), Path(ARG[2])
MATS = ("Kostuem", "Handschuh", "Wolle", "Umhang", "Futter", "Maske", "Gold", "Haut", "AugeL", "AugeR")
KOSTUEM, HANDSCHUH, WOLLE, UMHANG, FUTTER, MASKE, GOLD, HAUT, AUGE_L, AUGE_R = range(10)
GEGNER = {
    "Haescher": dict(koerper="Jaeger", kopf="06", umhang=0.40, kragen=0.18, saat=3),
}
G = GEGNER[NAME]
rng = np.random.default_rng(G["saat"])
TAU = 2 * math.pi


def stufe(x, a, b):
    y = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return y * y * (3 - 2 * y)


def lies(datei, f):
    """FBX mit Gewichten -> je Netz (Teil, uv2, Materialnamen)."""
    alt = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(datei))
    neu = [o for o in bpy.data.objects if o not in alt]
    o = next(o for o in neu if o.type == "MESH")
    me, mw = o.data, np.array(o.matrix_world)
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    n = len(me.loop_triangles)
    t, l, m = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32), np.empty(n, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    me.loop_triangles.foreach_get("loops", l)
    me.loop_triangles.foreach_get("material_index", m)
    uvs = []
    for lage in me.uv_layers:
        u = np.empty(len(me.loops) * 2, np.float32)
        lage.data.foreach_get("uv", u)
        uvs.append(u.reshape(-1, 2)[l].reshape(-1, 3, 2))
    w = np.zeros((len(v), len(f.knochen)), np.float32)
    platz = {g.index: f.nr[g.name] for g in o.vertex_groups if g.name in f.nr}
    for i, e in enumerate(me.vertices):
        for g in e.groups:
            if g.group in platz:
                w[i, platz[g.group]] = g.weight
    namen = [x.name.split(".")[0] for x in me.materials]
    for q in neu:
        bpy.data.objects.remove(q)
    return Teil(v, t.reshape(-1, 3), w / np.maximum(w.sum(1, keepdims=True), 1e-6), m, uvs[0]), uvs[1] if len(uvs) > 1 else np.zeros((n, 3, 2)), namen


def netz(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist())
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def ausgewertet(o):
    """(Ecken, Flächen) nach den Modifikatoren."""
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return np.array([p.co[:] for p in me.vertices]), [tuple(p.vertices) for p in me.polygons]


def stosskoerper(teile, zelle=0.010):
    """Gefüllte, geschlossene Hülle aus allem, worauf der Stoff liegen soll, ohne Unterarme. Hohle Netze würden den Stoff nach innen ziehen."""
    punkte = []
    for x in teile:
        e = x.v[x.t]
        lang = np.linalg.norm(e - np.roll(e, 1, 1), axis=2).max(1)
        for n in range(1, 13):                                               # große Dreiecke dichter abtasten
            q = e[np.ceil(lang / (zelle * 0.8)).clip(1, 12) == n]
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    punkte.append((q[:, 0] * i + q[:, 1] * j + q[:, 2] * (n - i - j)) / n)
    p = np.concatenate(punkte)
    p = p[np.abs(p[:, 0]) < 0.36]
    null = p.min(0) - 6 * zelle
    g = np.zeros(((p.max(0) - null) / zelle).astype(int) + 7, bool)
    g[tuple(((p - null) / zelle).astype(int).T)] = True

    def wachsen(a, runden, sperre=None):
        for _ in range(runden):
            b = a.copy()
            for achse in range(3):
                for r in (1, -1):
                    b |= np.roll(a, r, achse)
            if sperre is not None:
                b &= ~sperre
                if (b == a).all():
                    break
            a = b
        return a
    dick = wachsen(g, 3)                                                      # schließt Hals, Ärmel und Säume
    aussen = np.zeros_like(g)
    aussen[0], aussen[-1], aussen[:, 0], aussen[:, -1], aussen[:, :, 0], aussen[:, :, -1] = (True,) * 6
    aussen = wachsen(aussen & ~dick, 5000, dick)
    voll = ~wachsen(aussen, 3) | g
    ecken_, flaechen = {}, []
    for achse in range(3):
        for r in (1, -1):
            for i in np.argwhere(voll & ~np.roll(voll, -r, achse)):
                u, v = np.eye(3, dtype=int)[(achse + 1) % 3], np.eye(3, dtype=int)[(achse + 2) % 3]
                o = i + np.eye(3, dtype=int)[achse] * (r > 0)
                q = [tuple(o), tuple(o + u), tuple(o + u + v), tuple(o + v)]
                flaechen.append([ecken_.setdefault(k, len(ecken_)) for k in (q if r > 0 else q[::-1])])
    o = netz("roh", (np.array(list(ecken_)) * zelle + null), flaechen)
    m = o.modifiers.new("g", "SMOOTH")
    m.iterations = 5
    v, fl = ausgewertet(o)
    bpy.data.objects.remove(o)
    return v, fl


def fallen(v, fl, halt, stoss, bilder, steif=1.0, dichte=0.35):
    """Stoff fallen lassen; halt je Ecke: 1 = fest, dazwischen = Feder."""
    s = bpy.context.scene
    k = netz("stoss", *stoss)
    k.modifiers.new("C", "COLLISION")
    k.collision.thickness_outer, k.collision.thickness_inner, k.collision.cloth_friction = 0.006, 0.03, 12
    o = netz("stoff", v, fl)
    g = o.vertex_groups.new(name="halt")
    for i in np.nonzero(halt > 0.001)[0]:
        g.add([int(i)], float(halt[i]), "REPLACE")
    c = o.modifiers.new("Stoff", "CLOTH")
    e = c.settings
    e.quality, e.mass, e.air_damping = 7, dichte, 1.5
    e.tension_stiffness = e.compression_stiffness = 30
    e.shear_stiffness, e.bending_stiffness = 10, 1.6 * steif
    e.vertex_group_mass, e.pin_stiffness = "halt", 1.0
    h = c.collision_settings
    h.collision_quality, h.distance_min, h.use_self_collision, h.self_distance_min = 2, 0.006, True, 0.005
    c.point_cache.frame_end = bilder
    for b in range(1, bilder + 1):
        s.frame_set(b)
    aus, _ = ausgewertet(o)
    s.frame_set(0)
    bpy.data.objects.remove(o)
    bpy.data.objects.remove(k)
    weit = np.linalg.norm(aus - v, axis=1)
    assert np.isfinite(aus).all() and weit.max() < 0.6, "Stoff ist weggeflogen: %.2f m" % weit.max()
    print("GEGNER Stoff gefallen: Weg im Mittel %.3f, größter %.3f" % (weit.mean(), weit.max()), flush=True)
    return aus


def verfeinert(v, fl, uv, dicke, mat):
    """Einmal unterteilen und dick machen. uv je Ecke des Gitters."""
    o = netz("fein", v, fl)
    u = o.data.uv_layers.new(name="UV")
    u.data.foreach_set("uv", uv[[l.vertex_index for l in o.data.loops]].ravel())
    m = o.modifiers.new("u", "SUBSURF")
    m.levels = 1
    if dicke:
        m = o.modifiers.new("d", "SOLIDIFY")
        m.thickness, m.offset, m.use_rim = dicke, -1, True
    m = o.modifiers.new("t", "TRIANGULATE")
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    p = np.array([q.co[:] for q in me.vertices])
    t = np.array([q.vertices[:] for q in me.polygons])
    l = np.array([q.loop_indices[:] for q in me.polygons])
    uvs = np.array([q.uv[:] for q in me.uv_layers[0].data])[l]
    bpy.data.objects.remove(o)
    return Teil(p, t, np.zeros((len(p), 1)), np.full(len(t), mat), uvs)


def fransen(rand_punkte, mat, abstand=0.0035, lang=(0.008, 0.030)):
    """Lose Fäden am Saum: dünne dreikantige Schläuche nach unten."""
    p = np.asarray(rand_punkte)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    stellen = np.arange(0, l[-1], abstand) + rng.uniform(-0.4, 0.4, int(np.ceil(l[-1] / abstand))) * abstand
    teile = []
    for q in np.clip(stellen, 0, l[-1]):
        a = np.array([np.interp(q, l, p[:, i]) for i in range(3)]) + (0, 0, 0.004)
        r = rng.normal(0, 0.22, 2)
        k = rng.uniform(*lang) * (1.8 if rng.random() < 0.06 else 1)
        weg = [a + np.array((r[0] * j / 3 + rng.normal(0, 0.05), r[1] * j / 3 + rng.normal(0, 0.05), -j / 3 * (1 - 0.1 * j / 3))) * k for j in range(4)]
        teile.append(schlauch(weg, np.linspace(0.0011, 0.0005, 4), 3, mat, oben=(0.3, 1, 0)))
    x = plus(*teile)
    x.uv = np.repeat(rng.random((len(x.t), 1, 2)), 3, 1)
    return x


def weich(w, t, runden, staerke=1.0):
    """Gewichte über die Kanten glätten."""
    e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
    n = np.maximum(np.bincount(e.ravel(), minlength=len(w)), 1)[:, None]
    ja = np.nonzero(w.any(0))[0]
    x = w[:, ja].astype(float)
    for _ in range(runden):
        y = np.stack([np.bincount(e[:, 0], s[e[:, 1]], len(x)) + np.bincount(e[:, 1], s[e[:, 0]], len(x)) for s in x.T], 1) / n
        x += (y - x) * staerke
    w = np.zeros_like(w)
    w[:, ja] = x / np.maximum(x.sum(1, keepdims=True), 1e-9)
    return w


def kapuze(f, stoss, rumpf):
    """Kapuze und Schulterkragen aus einem Stück: Kuppel über dem Kopf, dann ein Teller über den Schultern, vorn eine Öffnung."""
    n, k = 132, G["kragen"]
    prof = np.array(((0.0004, 1.724), (0.050, 1.721), (0.090, 1.708), (0.116, 1.682), (0.130, 1.645), (0.134, 1.600), (0.137, 1.550), (0.142, 1.510), (0.158, 1.485),
                     (0.158 + k * 0.5, 1.485 - k * 0.22), (0.158 + k, 1.485 - k * 0.52)))
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
    reihen = int(l[-1] / 0.0115)
    s = np.linspace(0, l[-1], reihen)
    r, z = np.interp(s, l, prof[:, 0]), np.interp(s, l, prof[:, 1])
    for _ in range(4):
        r[1:-1], z[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4, (z[:-2] + 2 * z[1:-1] + z[2:]) / 4
    th = np.arange(n) * TAU / n
    R, T = np.meshgrid(r, th, indexing="ij")
    Z = np.repeat(z[:, None], n, 1)
    kopf = stufe(Z, 1.47, 1.52)                                              # vorn ragt der Rand über die Maske, hinten liegt Fülle
    R = R * (1 + kopf * np.where(np.cos(T) > 0, 0.30 * np.maximum(np.cos(T), 0) ** 1.5, 0.12 * np.maximum(-np.cos(T), 0)))
    X, Y = R * np.sin(T), 0.022 - R * np.cos(T)
    auf = (Y < 0.0) & (Z > 1.40)
    feld = np.where(auf, 1 - np.sqrt((X / 0.083) ** 2 + ((Z - 1.578) / np.where(Z > 1.578, 0.104, 0.104)) ** 2), -1)
    # Rand der Öffnung: Ecken dicht an der Ellipse genau darauf ziehen, was innen liegt, fällt weg
    nah = np.abs(feld) < 0.07
    g = 1 / np.maximum(1 - feld, 0.2)
    X = np.where(nah, X * g, X)
    Z = np.where(nah, 1.578 + (Z - 1.578) * g, Z)
    weg = (feld > 0.07).ravel()
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    baum = BVHTree.FromPolygons(np.asarray(stoss[0]).tolist(), stoss[1])
    for i in np.nonzero(v[:, 2] < 1.50)[0]:                                   # der Teller startet über den Schultern
        o, *_ = baum.ray_cast(Vector((v[i, 0], v[i, 1], 1.9)), Vector((0, 0, -1)), 0.8)
        if o is not None and np.hypot(v[i, 0], v[i, 1] - 0.022) > 0.13:
            v[i, 2] = max(v[i, 2], o.z + 0.012)
    fl = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(reihen - 1) for j in range(n)]
    fl = [q for q in fl if not weg[list(q)].any()]
    benutzt = np.unique(np.array(fl))
    neu = -np.ones(len(v), int)
    neu[benutzt] = np.arange(len(benutzt))
    fl = neu[np.array(fl)]
    uv = np.stack([(T * 0.16).ravel(), np.repeat(s, n)], 1)[benutzt]          # Meter; die Naht liegt vorn in der Öffnung
    reihe = np.repeat(np.arange(reihen), n)[benutzt]
    v, feld0 = v[benutzt], feld.ravel()[benutzt]
    rand_ = (np.abs(feld0) < 0.075) & (v[:, 2] > 1.45) & (v[:, 1] < 0)
    halt = np.where(rand_, 0.55, 0) * stufe(v[:, 2], 1.48, 1.56) + 0.25 * stufe(v[:, 2], 1.58, 1.66) * ~rand_
    a = fallen(v, fl, halt, stoss, 60, 4.0)
    x = verfeinert(a, fl, uv, 0.004, WOLLE)
    # Saum oben an der Öffnung: gerollte Kante
    kante = np.nonzero(rand_)[0]
    m = a[kante]
    ordnung = np.argsort(np.arctan2(v[kante, 0], v[kante, 2] - 1.578))
    pfad = m[ordnung]
    pfad = pfad[np.r_[True, np.linalg.norm(np.diff(pfad, axis=0), axis=1) > 0.003]]
    for _ in range(3):
        pfad = (np.roll(pfad, 1, 0) + 2 * pfad + np.roll(pfad, -1, 0)) / 4
    print("GEGNER Kapuzenrand %d Punkte, %s bis %s" % (len(pfad), pfad.min(0).round(3), pfad.max(0).round(3)))
    rolle = schlauch(pfad, 0.0048, 10, WOLLE, oben=(0, 1, 0), zu=True)
    rolle.uv = np.stack([rolle.v[rolle.t][..., 0] + rolle.v[rolle.t][..., 2], rolle.v[rolle.t][..., 1]], -1)
    saum = a[reihe == reihen - 1]
    fr = fransen(np.concatenate([saum, saum[:1]]), WOLLE)
    alles = plus(x, rolle, fr)
    x_ = alles.v[:, 2]
    alles.glaetten(25, 0.5, stufe(x_, 1.675, 1.70))                          # Scheitel ohne Knopf, wo die Bahnen zusammenlaufen
    # Gewichte: Kragen wie die Schulter darunter, Kapuze dreht mit dem Kopf
    alles.gewichte_von(rumpf, 8)
    h = alles.v[:, 2]
    for name, tief, hoch in (("neck_01", 1.40, 1.46), ("neck_02", 1.44, 1.51), ("head", 1.49, 1.58)):
        q = (stufe(h, tief, hoch) * stufe(-np.abs(alles.v[:, 0]), -0.20, -0.15))[:, None]
        alles.w *= 1 - q
        alles.w[:, f.nr[name]] += q[:, 0]
    alles.w = weich(alles.w, alles.t, 60)
    d = np.linalg.norm(alles.v - (0, 0.02, 1.45), axis=1)
    return alles, 0.35 * stufe(d, 0.16, 0.36) * (h < 1.45)


def halstuch(f, rumpf):
    """Dunkles Tuch, locker um den Hals gewickelt: füllt die Öffnung unter dem Kinn."""
    teile = []
    for lage, (z0, rx, ry, dick) in enumerate(((1.440, 0.088, 0.092, 0.024), (1.462, 0.078, 0.084, 0.022), (1.425, 0.100, 0.100, 0.022))):
        n, m = 160, 28
        q, a = np.meshgrid(np.arange(n) * TAU / n, np.arange(m) * TAU / m, indexing="ij")
        falte = 0.0030 * np.sin(a * 5 + 3 * np.sin(q * 2 + lage)) + 0.0022 * np.sin(a * 9 + q * 4 + lage) + 0.0035 * np.sin(q * 5 + a * 2 + lage * 2)
        r = dick * (1 + 0.18 * np.sin(q * 3 + lage)) + falte
        mitte_y = 0.022 - 0.012 * np.cos(q)
        x = (rx + r * np.cos(a)) * np.sin(q)
        y = mitte_y - (ry + r * np.cos(a)) * np.cos(q)
        z = z0 - 0.014 * np.cos(q) + 0.006 * np.sin(q * 2 + lage) + r * 1.15 * np.sin(a)
        t = [(i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + (j + 1) % m) for i in range(n) for j in range(m)] + [(i * m + j, (i + 1) % n * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]
        s = Teil(np.stack([x, y, z], -1).reshape(-1, 3), t, np.zeros((n * m, 1)), np.full(len(t), FUTTER))
        if ((s.v - (0, 0.022, z0)) * s.normalen()).sum() < 0:
            s.t = s.t[:, ::-1]
        s.uv = np.stack([np.arctan2(s.v[s.t][..., 0], -s.v[s.t][..., 1]) * 0.1, s.v[s.t][..., 2]], -1)
        teile.append(s)
    x = plus(*teile)
    x.w = np.zeros((len(x.v), len(f.knochen)), np.float32)
    h = stufe(x.v[:, 2], 1.41, 1.49)
    x.w[:, f.nr["spine_05"]], x.w[:, f.nr["neck_01"]] = 0.5 * (1 - h), 0.5 + 0.0 * h
    x.w[:, f.nr["neck_02"]] = 0.5 * h
    return x


def umhang(f, stoss, rumpf):
    """Bahn hinter den Armen, von den Schultern bis zur Wade, mit Falten, unten ausgefranst."""
    n, hem = 140, G["umhang"]
    u = np.linspace(-1, 1, n)
    baum = BVHTree.FromPolygons(np.asarray(stoss[0]).tolist(), stoss[1])
    reihen = int((1.47 - hem) / 0.0125)
    q = np.linspace(0, 1, reihen)
    v = np.zeros((reihen, n, 3))
    zeile = 1.468 - (1.468 - hem) * q
    ruecken = np.zeros(reihen)                                                # je Höhe die hinterste Stelle, nach unten nie wieder nach vorn: die Bahn startet glatt dahinter
    for i, z in enumerate(zeile):
        for x in np.linspace(-0.26, 0.26, 40):
            o, *_ = baum.ray_cast(Vector((x, 0.6, z)), Vector((0, -1, 0)), 0.75)
            ruecken[i] = max(ruecken[i], o.y if o is not None else 0)
    ruecken = np.maximum.accumulate(ruecken)
    ruecken = np.convolve(np.pad(ruecken, 4, mode="edge"), np.ones(9) / 9, "valid")
    falten = 0.65 * np.sin(u * 9 * math.pi / 2 + 0.6) + 0.35 * np.sin(u * 15 * math.pi / 2 + 2.0)
    for i, a in enumerate(q):
        tief = 0.004 + 0.032 * stufe(a, 0.02, 0.9)
        v[i] = np.stack([u * (0.225 + 0.10 * a), ruecken[i] + 0.016 - 0.05 * u ** 2 * (1 - a) ** 4 + tief * (1 + falten), np.full(n, zeile[i]) - 0.055 * u ** 2 * (1 - a)], 1)
    v = v.reshape(-1, 3)
    fl = np.array([(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(reihen - 1) for j in range(n - 1)])
    ab = np.repeat(np.arange(reihen), n)
    halt = np.maximum(np.clip(1.4 - ab / 5, 0, 1), 0.10 + 0.20 * stufe(np.abs(np.tile(u, reihen)), 0.75, 1.0))   # leichte Federn halten die Bahn breit
    a = fallen(v, fl, halt, stoss, 80, 6.0, 0.3)
    for i in range(0, reihen, reihen // 6):
        print("GEGNER Umhang Reihe %d: x %.2f..%.2f -> %.2f..%.2f, y %.2f..%.2f" % (i, v[i * n, 0], v[i * n + n - 1, 0], *a[i * n:i * n + n, 0][[0, -1]], a[i * n:i * n + n, 1].min(), a[i * n:i * n + n, 1].max()))
    a[:, 1] += 0.04 * stufe(-a[:, 2], -0.85, -0.35)                           # Platz für die Beine beim Laufen
    breite = np.r_[0, np.cumsum(np.linalg.norm(np.diff(v.reshape(reihen, n, 3)[reihen // 2], axis=0), axis=1))]
    uv = np.stack([np.tile(breite, reihen), np.repeat(q * (1.47 - hem), n)], 1)
    # zerschlissener Saum: Zacken bis 5 cm, vereinzelt ein Riss
    zack = 0.018 + 0.016 * rausch(np.stack([breite, breite * 0, breite * 0], 1), 14, G["saat"]) + 0.012 * rausch(np.stack([breite, breite * 0, breite * 0], 1), 55, 4)
    for stelle in rng.uniform(-0.9, 0.9, 6):
        zack += rng.uniform(0.02, 0.06) * np.exp(-((u - stelle) / 0.010) ** 2)
    zack = np.maximum(zack, 0)
    # letzte Reihen auf die Saumlinie zusammenziehen, das Gitter bleibt sauber
    g = a.reshape(reihen, n, 3).copy()
    hoehe = (1.47 - hem) / (reihen - 1)
    for j in range(n):
        ende = reihen - 1 - zack[j] / hoehe
        ab_ = reihen - 9
        wo = np.r_[np.arange(ab_), np.linspace(ab_, ende, 9)]
        g[:, j] = np.stack([np.interp(wo, np.arange(reihen), a.reshape(reihen, n, 3)[:, j, c]) for c in range(3)], 1)
    a = g.reshape(-1, 3)
    x = verfeinert(a, fl, uv, 0.0032, UMHANG)
    alles = plus(x, fransen(g[-1], UMHANG, 0.004, (0.008, 0.035)))
    alles.gewichte_von(rumpf, 8)
    h, x_ = alles.v[:, 2], alles.v[:, 0]
    tief = stufe(-h, -1.28, -0.98)[:, None]
    p, b = np.zeros_like(alles.w), np.zeros_like(alles.w)
    p[:, f.nr["spine_03"]], p[:, f.nr["pelvis"]] = 0.45, 0.55
    links = stufe(x_, -0.18, 0.18)
    b[:, f.nr["thigh_l"]], b[:, f.nr["thigh_r"]] = links, 1 - links
    bein = (stufe(-h, -0.95, -0.35) * 0.40)[:, None]
    alles.w = (alles.w * (1 - tief) + p * tief) * (1 - bein) + b * bein
    alles.w = weich(alles.w, alles.t, 80)
    return alles, stufe(-h, -1.25, -0.40)


def maske(f, kopf, augen):
    """Glattes Porzellangesicht ohne Mund: Strahlen von der Kopfachse auf das echte Gesicht, Mund weggeglättet, Augenschlitze geschnitten."""
    from numpy.lib.stride_tricks import sliding_window_view as fenster
    baum = BVHTree.FromPolygons(kopf.v.tolist(), kopf.t.tolist())
    ny, nx = 230, 190
    zz, tt = np.linspace(1.462, 1.692, ny), np.linspace(-1.32, 1.32, nx)
    R = np.full((ny, nx), np.nan)
    for i, z in enumerate(zz):
        for j, a in enumerate(tt):
            d = Vector((math.sin(a), -math.cos(a), 0))
            o, *_ = baum.ray_cast(Vector((0, 0.03, z)) + d * 0.3, -d, 0.3)
            if o is not None:
                R[i, j] = (o - Vector((0, 0.03, z))).length
    # Unterm Kinn geht der Strahl zum Hals: Kinnlinie nach unten fortsetzen
    voll_ = np.nan_to_num(R)
    kinn = np.argmax(voll_[: ny // 3] > 0.80 * voll_[ny // 4 : ny // 3].max(0), 0) + 3
    for j in range(nx):
        R[: kinn[j], j] = R[kinn[j], j] - 0.0006 * np.arange(kinn[j], 0, -1)
        R[:, j] = np.where(np.isnan(R[:, j]), np.nanmean(R[:, j]), R[:, j])

    def weichzeichnen(A, s):
        k = np.exp(-0.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2)
        k /= k.sum()
        for achse in (0, 1):
            P = np.pad(A, [(3 * s, 3 * s) if q == achse else (0, 0) for q in (0, 1)], mode="edge")
            A = (fenster(P, len(k), axis=achse) * k).sum(-1)
        return A
    Z, A = np.meshgrid(zz, tt, indexing="ij")
    fein, mittel, grob = weichzeichnen(R, 2), weichzeichnen(R, 6), weichzeichnen(R, 15)
    mund = np.exp(-((Z - 1.512) / 0.020) ** 2 - (A / 0.62) ** 4)
    nase = np.exp(-(A / 0.24) ** 4) * stufe(Z, 1.525, 1.540) * stufe(-Z, -1.60, -1.585)
    X0 = R * np.sin(A)
    auge = sum(np.exp(-(((X0 - q[0]) / 0.024) ** 2 + ((Z - q[2]) / 0.015) ** 2) ** 2) for q in augen)
    r = mittel + (fein - mittel) * nase
    r = r + (grob - r) * np.clip(mund, 0, 1)
    r = r - 0.0035 * auge                                                    # Augenhöhlen
    for q in augen:                                                          # Brauenbogen und Wangenknochen als klare, ruhige Linien
        bogen = q[2] + 0.021 + 0.10 * (np.abs(X0) - 0.030) - 9 * (np.abs(X0) - 0.030) ** 2
        r = r + 0.0026 * np.exp(-((Z - bogen) / 0.0055) ** 2) * stufe(-np.abs(X0 - q[0]), -0.030, -0.014)
        r = r + 0.0018 * np.exp(-((Z - (q[2] - 0.024 + 0.35 * (np.abs(X0) - 0.034))) / 0.009) ** 2) * stufe(-np.abs(X0 - q[0] * 1.2), -0.028, -0.010)
    r = weichzeichnen(r, 2) + 0.0065
    V = np.stack([r * np.sin(A), 0.03 - r * np.cos(A), Z], -1)
    t = []
    for i in range(ny - 1):
        for j in range(nx - 1):
            a = i * nx + j
            t += [(a, a + 1, a + nx + 1), (a, a + nx + 1, a + nx)]
    x = Teil(V.reshape(-1, 3), t, np.zeros((ny * nx, 1)), np.full(len(t), MASKE))
    z, xx = x.v[:, 2], x.v[:, 0]
    a = A.ravel()
    umriss = 1 - (np.abs(a) / np.where(z > 1.575, 1.10, 1.10 * (1 - 0.40 * ((1.575 - np.minimum(z, 1.575)) / 0.11) ** 1.6))) ** 2.6 - np.abs((z - 1.575) / np.where(z > 1.575, 0.105, 0.107)) ** 2.8
    x = x.ohne(-umriss)
    for q in augen:
        s = math.copysign(1, q[0])
        dx, dz = (x.v[:, 0] - q[0]) * s, x.v[:, 2] - q[2] - 0.001
        dz = dz - 0.16 * dx                                                  # außen leicht nach oben gezogen
        halb = 0.0072 * np.maximum(1 - (np.abs(dx) / 0.0185) ** 2, -1) * np.where(dz > 0, 0.85, 1.0)
        x = x.ohne(halb - np.abs(dz))
    o = netz("m", x.v, x.t)
    m = o.modifiers.new("d", "SOLIDIFY")
    m.thickness, m.offset = 0.0032, 1 if x.normalen()[len(x.v) // 2][1] > 0 else -1
    m = o.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit = 0.0009, 2, "ANGLE", math.radians(50)
    o.modifiers.new("t", "TRIANGULATE")
    v, fl = ausgewertet(o)
    bpy.data.objects.remove(o)
    x = Teil(v, fl, np.zeros((len(v), 1)), np.full(len(fl), MASKE))
    vorn = BVHTree.FromPolygons(x.v.tolist(), x.t.tolist())

    def riss(punkte, dick):
        p = []
        for (x0, z0), (x1, z1) in zip(punkte[:-1], punkte[1:]):
            for q in np.linspace(0, 1, 7)[:-1]:
                p.append((x0 + (x1 - x0) * q, z0 + (z1 - z0) * q))
        p = np.array(p + [punkte[-1]]) + rng.normal(0, 0.0005, (len(p) + 1, 2))
        weg = []
        for a_, b_ in p:
            o_, *_ = vorn.ray_cast(Vector((a_, -0.4, b_)), Vector((0, 1, 0)), 0.5)
            if o_ is not None:
                weg.append((o_.x, o_.y - 0.0002, o_.z))
        d = dick * np.interp(np.linspace(0, 1, len(weg)), [0, 0.1, 0.85, 1], [0.35, 1, 0.8, 0.15]) * rng.uniform(0.75, 1.25, len(weg))
        return schlauch(weg, d, 8, GOLD, 0.7, oben=(0, -1, 0))
    haupt = [(0.012, 1.676), (0.009, 1.655), (0.015, 1.640), (0.010, 1.622), (0.013, 1.605), (0.008, 1.592), (0.013, 1.575), (0.016, 1.556), (0.020, 1.541), (0.017, 1.525), (0.021, 1.508), (0.016, 1.492), (0.018, 1.474)]
    x = plus(x, riss(haupt, 0.0011), riss([(0.010, 1.622), (0.020, 1.630), (0.027, 1.643), (0.040, 1.648)], 0.0008), riss([(0.020, 1.541), (0.031, 1.534), (0.039, 1.521), (0.050, 1.517)], 0.0008),
             riss([(0.017, 1.525), (0.008, 1.516), (0.003, 1.503)], 0.0007))
    x.uv = np.stack([x.v[x.t][..., 0], x.v[x.t][..., 2]], -1)
    return f.fest(x, head=1)


def bauen():
    figur_basis.ORDNER = ORDNER_
    f = Figur()
    kost, kuv2, _ = lies(FIGUR / ("SK_Body_K_%s.fbx" % G["koerper"]), f)     # Material 0 Kostuem, 1 Haut der Hände
    # Stiefelspitzen biegen sich im Bild nach oben: Sohle flach ziehen
    for z in (1, -1):
        fuss = (kost.v[:, 0] * z > 0) & (kost.v[:, 2] < 0.16)
        ys = np.linspace(kost.v[fuss, 1].min(), kost.v[fuss, 1].max(), 26)
        tief = np.array([kost.v[fuss & (np.abs(kost.v[:, 1] - y) < 0.009), 2].min() for y in ys])
        vorn = ys < np.median(ys)                                            # nur der Ballen, der Absatz bleibt
        heb = np.where(vorn, tief - np.quantile(tief, 0.15), 0).clip(0)
        kost.v[:, 2] -= fuss * np.interp(kost.v[:, 1], ys, heb) * (1 - stufe(kost.v[:, 2], 0.07, 0.16))
        oben_ = np.array([kost.v[fuss & (np.abs(kost.v[:, 1] - y) < 0.009), 2].max() for y in ys])
        ziel_ = np.minimum.accumulate(oben_[::-1])[::-1].clip(0.035)          # Kappe nie höher als der Spann dahinter
        kost.v[:, 2] *= np.where(fuss, np.interp(kost.v[:, 1], ys, np.where(oben_ < 0.15, ziel_ / oben_, 1)), 1)
        spitze = stufe(kost.v[:, 1], np.quantile(kost.v[fuss, 1], 0.42), np.quantile(kost.v[fuss, 1], 0.12)) * fuss
        kost.glaetten(90, 0.5, spitze)                                       # Knick hinter der Kappe
        kost.v[fuss, 2] = kost.v[fuss, 2].clip(0.002)
    # Hautreste im Ärmelbund dunkel wie das Futter
    farbe = np.concatenate([kost.uv, kuv2[..., :1]], 2)
    r, g_, b_ = farbe[..., 0], 1 - farbe[..., 1], farbe[..., 2]
    sohle = (kost.m == 0) & (kost.v[kost.t][..., 2].mean(1) < 0.16) & (farbe.mean((1, 2)) > 0)   # Innenseiten der Stiefel sieht keine Ansicht: helle Flecken abdunkeln
    hell = np.stack([r, g_, b_], -1)
    k_ = np.where(sohle[:, None], np.minimum(1, 0.24 / np.maximum(hell.mean(-1), 0.01)) ** 0.75, 1)[..., None]
    hell = hell * k_
    kost.uv = np.stack([hell[..., 0], 1 - hell[..., 1]], -1)
    kuv2[..., 0] = hell[..., 2]
    haut_ = (kost.m == 0) & ((np.abs(kost.v[kost.t][..., 0]) > 0.46) & (r > 0.25) & (r > g_ * 1.35)).any(1)
    kost.uv[haut_], kuv2[haut_, :, 0] = (0.10, 0.90), 0.10
    kopf, _, namen = lies(FIGUR / ("SK_Kopf_%s.fbx" % G["kopf"]), f)
    haut = kopf.nur(maske_t=np.isin(kopf.m, [i for i, n in enumerate(namen) if n == "Haut"]))
    aug = {s: kopf.nur(maske_t=kopf.m == namen.index("Auge" + s)) for s in "LR"}
    augen = [aug[s].v.mean(0) * (1, 1, 1) for s in "LR"]
    print("GEGNER Augen", [q.round(3) for q in augen], flush=True)
    m = maske(f, haut, augen)
    # rund um die Augen echte Haut, sonst eine dunkle Haube
    nah = np.min([np.linalg.norm((haut.v - q) * (1, 0.6, 1.2), axis=1) for q in augen], 0)
    lider = haut.nur(nah < 0.030)
    lider.m[:] = HAUT
    haube = haut.nur((nah > 0.024) & (haut.v[:, 2] > 1.40) & ~((haut.v[:, 1] < -0.035) & (haut.v[:, 2] > 1.455) & (haut.v[:, 2] < 1.556))).glaetten(6, 0.5).aufblasen(0.0022)
    haube.m[:] = FUTTER
    haube.uv = np.stack([haube.v[haube.t][..., 0] + haube.v[haube.t][..., 1], haube.v[haube.t][..., 2]], -1)
    aug["L"].m[:], aug["R"].m[:] = AUGE_L, AUGE_R

    stoss = stosskoerper([kost, haut.nur(haut.v[:, 2] > 1.42), m])
    print("GEGNER Stoßkörper %d Flächen" % len(stoss[1]), flush=True)
    arme = f.anteil(kost, "lowerarm", "hand", *FINGER)
    probe = kost.nur((kost.v[:, 2] > 0.8) & (arme < 0.3))
    wahl = rng.choice(len(probe.v), min(len(probe.v), 40000), replace=False)
    rumpf = Teil(probe.v[wahl], np.zeros((0, 3)), probe.w[wahl])
    ohne = rumpf.kopie()                                                      # der Umhang hängt an Schulter und Rücken, nie am Arm
    for i, n in enumerate(f.knochen):
        if n.startswith("upperarm"):
            ohne.w[:, f.nr["clavicle_" + n[-1]]] += ohne.w[:, i]
            ohne.w[:, i] = 0
    k, k_frei = kapuze(f, stoss, rumpf)
    unter = stosskoerper([Teil(np.array(stoss[0]), [d for q in stoss[1] for d in ((q[0], q[1], q[2]), (q[0], q[2], q[-1]))], np.zeros((len(stoss[0]), 1)))])
    c, c_frei = umhang(f, unter, ohne)
    # der Kragen liegt über dem Umhang
    kv = k.kopie()
    tief = (kv.v[:, 2] < 1.47) & (kv.v[:, 1] > 0.02)
    cb = BVHTree.FromPolygons(c.v.tolist(), c.t.tolist())
    schub = np.zeros(len(k.v))
    for i in np.nonzero(tief)[0]:
        o, _, _, d = cb.find_nearest(Vector(k.v[i]), 0.05)
        if o is not None:
            schub[i] = max(0.016 - (k.v[i][1] - o.y), 0)
    schub = weich(np.stack([schub, 1 - schub], 1), k.t, 12)[:, 0]
    k.v[:, 1] += np.maximum(schub, 0)

    tuch = halstuch(f, rumpf)
    # Was unter dem Kragen durchsticht (Siegel, Nieten), nach innen drücken
    kb = BVHTree.FromPolygons(k.v.tolist(), k.t.tolist())
    saum_z = np.quantile(k.v[:, 2], 0.02) + 0.03
    for i in np.nonzero((kost.v[:, 2] > saum_z) & (np.abs(kost.v[:, 0]) < 0.27))[0]:
        o, nn, _, d = kb.find_nearest(Vector(kost.v[i]), 0.03)
        if o is not None:
            aus = np.array((o.x, o.y - 0.03, 0)) / max(math.hypot(o.x, o.y - 0.03), 1e-4)
            tiefe = float((np.array(o) - kost.v[i]) @ aus)
            if tiefe < 0.007 and o.z < 1.47:
                kost.v[i] -= aus * (0.007 - tiefe)
    teile = [kost, k, c, tuch, haube, lider, aug["L"], aug["R"], m]
    frei = [None, k_frei, c_frei] + [None] * 6
    uv2 = np.concatenate([kuv2] + [np.stack([z[x.t], np.zeros((len(x.t), 3))], -1) if z is not None else np.zeros((len(x.t), 3, 2)) for x, z in zip(teile[1:], frei[1:])])
    alles = plus(*teile)
    alles.w /= np.maximum(alles.w.sum(1, keepdims=True), 1e-6)
    ob = f.schreiben(alles, "SK_Gegner_" + NAME, str(FIGUR), mats=MATS, uv2=uv2)
    print("GEGNER %s: %d Dreiecke, Stoff %d, Maske %d" % (NAME, len(alles.t), len(k.t) + len(c.t), len(m.t)), flush=True)
    if "bild" in ARG:
        vorschau(f, ob)


def vorschau(f, ob):
    s = bpy.context.scene
    ob.matrix_parent_inverse.identity()
    farben = {"Handschuh": (0.012, 0.011, 0.011, 0.45), "Wolle": (0.055, 0.056, 0.062, 0.95), "Umhang": (0.035, 0.035, 0.040, 0.95), "Futter": (0.006, 0.006, 0.007, 0.95), "Maske": (0.72, 0.68, 0.60, 0.32),
              "Gold": (0.95, 0.62, 0.22, 0.25), "Haut": (0.45, 0.28, 0.2, 0.5), "AugeL": (0.1, 0.1, 0.1, 0.05), "AugeR": (0.1, 0.1, 0.1, 0.05)}
    for m in ob.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
        name = m.name.split(".")[0]
        if name == "Kostuem":
            u, u2 = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeUVMap")
            u.uv_map, u2.uv_map = "UV", "UV2"
            t, t2, r, i = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineColor"), nt.nodes.new("ShaderNodeMath")
            g = nt.nodes.new("ShaderNodeGamma")
            g.inputs[1].default_value = 2.2
            i.operation, i.inputs[0].default_value = "SUBTRACT", 1.0
            for x, y in ((u.outputs[0], t.inputs[0]), (u2.outputs[0], t2.inputs[0]), (t.outputs[0], r.inputs[0]), (t.outputs[1], i.inputs[1]), (i.outputs[0], r.inputs[1]), (t2.outputs[0], r.inputs[2]), (r.outputs[0], g.inputs[0]), (g.outputs[0], b.inputs["Base Color"])):
                nt.links.new(x, y)
            b.inputs["Roughness"].default_value = 0.75
        else:
            *c, rau = farben[name]
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*c, 1), rau
            b.inputs["Metallic"].default_value = 1.0 if name == "Gold" else 0
            if name in ("Wolle", "Umhang"):
                n, h = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
                n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, h.inputs["Strength"].default_value, h.inputs["Distance"].default_value = 420, 3, 0.5, 0.002 / 0.01
                nt.links.new(n.outputs[0], h.inputs["Height"])
                nt.links.new(h.outputs[0], b.inputs["Normal"])
    s.render.engine, s.cycles.samples = "CYCLES", 40
    w = s.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.48, 0.58, 1)
    l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
    l.data.energy, l.data.angle, l.rotation_euler = 4.5, 0.1, (0.9, 0.1, 0.7)
    s.collection.objects.link(l)
    kam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(kam)
    s.camera = kam
    s.render.resolution_x, s.render.resolution_y = 700, 1000
    s.render.image_settings.file_format = "JPEG"

    def dreh(k, achse, grad):
        q = f.arm.pose.bones[k]
        q.rotation_mode = "QUATERNION"
        welt = Matrix.Rotation(math.radians(grad), 3, achse)
        ruhe = (f.arm.matrix_world @ q.bone.matrix_local).to_3x3().normalized()
        q.rotation_quaternion = (ruhe.inverted() @ welt @ ruhe).to_quaternion()

    for i, weg, ziel, brenn, pose in ((6, (1.6, -0.9, 0.35), (0, -0.05, 0.10), 60, 0), (7, (0, 4.6, 1.2), (0, 0, 0.88), 70, 0), *sorted(((i, *q) for i, q in enumerate((((0.9, -4.6, 1.25), (0, 0, 0.88), 70, 0), ((-1.6, 4.4, 1.25), (0, 0, 0.88), 70, 0), ((2.6, -3.9, 1.25), (0, 0, 0.88), 70, 1), ((-3.4, 3.2, 1.25), (0, 0, 0.88), 70, 1),
                                                  ((0.35, -1.5, 1.62), (0, 0, 1.53), 85, 0), ((1.35, -0.75, 1.62), (0, 0, 1.53), 85, 1)))), key=lambda q: q[-1])):
        if pose:
            for k, a, g in (("thigh_l", "X", -28), ("thigh_r", "X", 24), ("calf_r", "X", 30), ("upperarm_l", "Y", 38), ("upperarm_r", "Y", -38), ("lowerarm_l", "X", -20), ("lowerarm_r", "X", -20), ("head", "Z", 18)):
                dreh(k, a, g)
        kam.location, kam.data.lens = weg, brenn
        kam.rotation_euler = (Vector(ziel) - kam.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = str(ORDNER_ / ("vor_G_%s_%d.jpg" % (NAME, i)))
        bpy.ops.render.render(write_still=True)


bauen()
