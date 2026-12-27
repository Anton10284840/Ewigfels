"""
Tier, Schritt 3: Skelett, Gewichte, Fell, Augen und Bewegungen für die bemalten Körper aus tier_form.py / tier_farbe.py.
  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/tiere.py -- <Name> [netz] [bewegung] [bild]
Eingabe Saved/Tiere/<Name>.blend, Ausgabe Saved/Tiere/<Name>/SK_<Name>.fbx, A_<Name>_*.fbx, <Name>.json (Tempo der Gangarten).
Einheiten: 1,8 = Größe 1 im Spiel, vorne = -Y, links = +X. Gelenke (y, z) stammen aus dem Gitterbild von tier_form.py.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ARG = sys.argv[sys.argv.index("--") + 1:]
NAME, WAS = ARG[0], set(ARG[1:]) or {"netz", "bewegung"}
BASIS = Path(__file__).resolve().parents[2] / "Saved" / "Tiere"
ZIEL = BASIS / NAME
RATE = 60

# rumpf: Gelenke von hinten nach vorn; vorder/hinter: Schulterblatt, Oberarm, Ellbogen, Handgelenk, Ballen, Zehenspitze
TIERE = {
    "Firnfuchs": dict(
        groesse=0.6,
        rumpf=[("pelvis", 0.30, 0.90), ("spine_02", 0.04, 0.90), ("spine_03", -0.22, 0.90), ("neck_01", -0.44, 0.98), ("head", -0.66, 1.19)], nase=(-1.08, 1.10),
        maul=((-0.74, 1.10), (-1.04, 1.055)), ohr=((-0.68, 1.33), (-0.70, 1.53)),
        rute=[(0.40, 0.95), (0.55, 0.84), (0.70, 0.75), (0.86, 0.75), (1.06, 0.88)],
        vorder=[(-0.26, 0.92), (-0.42, 0.70), (-0.29, 0.56), (-0.34, 0.18), (-0.42, 0.055), (-0.51, 0.02)],
        hinter=[(0.32, 0.84), (0.20, 0.57), (0.49, 0.33), (0.40, 0.055), (0.32, 0.02)],
        auge=(-0.845, 1.208), schlitz=True, dunkel=((0.012, 0.012, 0.014), 0.10, 0.52), augradius=0.030, lid=(0.35, 0.35, 0.37), iris=(0.20, 0.46, 0.66), zahn=0.036,
        fell=dict(zahl=290000, breite=0.0025, laenge=dict(pelvis=.075, spine_02=.065, spine_03=.075, neck_01=.13, head=.030, maul=.012, ear=.022, tail=.15, clavicle=.06, upperarm=.035, lowerarm=.014, paw=.010, ball=.008, thigh=.05, calf=.02, foot=.012, toe=.008)),
        gang=dict(schritt=("trab", 0.33, 0.37, 0.10, 14), lauf=("galopp", 0.46, 0.52, 0.13, 14)), wucht=1.0),
    "Borkenbaer": dict(
        groesse=1.5,
        rumpf=[("pelvis", 0.48, 1.02), ("spine_02", 0.18, 1.02), ("spine_03", -0.12, 1.08), ("neck_01", -0.32, 1.05), ("head", -0.52, 1.10)], nase=(-0.90, 0.98),
        maul=((-0.60, 0.96), (-0.84, 0.90)), ohr=((-0.46, 1.20), (-0.44, 1.28)),
        rute=[(0.80, 0.94), (0.86, 0.84)],
        vorder=[(-0.05, 1.16), (-0.20, 0.84), (-0.02, 0.60), (-0.07, 0.17), (-0.20, 0.06), (-0.33, 0.03)],
        hinter=[(0.58, 0.90), (0.52, 0.54), (0.76, 0.20), (0.66, 0.06), (0.50, 0.03)],
        auge=(-0.672, 1.096), dunkel=None, augradius=0.028, lid=(0.05, 0.03, 0.02), iris=(0.40, 0.17, 0.03), zahn=0.055,
        fell=dict(zahl=300000, breite=0.0034, laenge=dict(pelvis=.10, spine_02=.095, spine_03=.10, neck_01=.11, head=.035, maul=.012, ear=.03, tail=.06, clavicle=.10, upperarm=.085, lowerarm=.07, paw=.022, ball=.010, thigh=.09, calf=.06, foot=.022, toe=.010)),
        borke=True, gang=dict(schritt=("schritt", 0.30, 0.31, 0.10, 30), lauf=("galopp", 0.34, 0.36, 0.12, 20)), wucht=1.35),
    "Wildererhund": dict(
        groesse=0.65,
        rumpf=[("pelvis", 0.40, 1.00), ("spine_02", 0.10, 0.99), ("spine_03", -0.18, 0.98), ("neck_01", -0.42, 1.05), ("head", -0.62, 1.29)], nase=(-1.00, 1.24),
        maul=((-0.75, 1.185), (-0.965, 1.175)), ohr=((-0.67, 1.41), (-0.65, 1.245)), ohrx=0.165,
        rute=[(0.49, 1.07), (0.59, 0.92), (0.67, 0.81), (0.80, 0.755), (1.00, 0.785)],
        vorder=[(-0.30, 1.05), (-0.49, 0.84), (-0.37, 0.62), (-0.43, 0.19), (-0.49, 0.05), (-0.57, 0.02)],
        hinter=[(0.42, 0.90), (0.40, 0.60), (0.645, 0.31), (0.56, 0.045), (0.51, 0.02)],
        glatt=(0.28, 0.78, 0.11), auge=(-0.812, 1.341), dunkel=None, augradius=0.026, lid=(0.05, 0.03, 0.02), iris=(0.42, 0.20, 0.04), zahn=0.034, halsband=(-0.5425, 1.1275, 0.774, -0.634, 0.045),
        fell=dict(zahl=300000, breite=0.0026, laenge=dict(pelvis=.035, spine_02=.032, spine_03=.036, neck_01=.040, head=.018, maul=.014, ear=.010, tail=.040, clavicle=.030, upperarm=.024, lowerarm=.014, paw=.010, ball=.007, thigh=.030, calf=.018, foot=.011, toe=.007)),
        gang=dict(schritt=("trab", 0.35, 0.37, 0.10, 15), lauf=("galopp", 0.50, 0.54, 0.13, 14)), wucht=1.0),
    "Echohund": dict(
        groesse=0.7,
        rumpf=[("pelvis", 0.42, 0.90), ("spine_02", 0.10, 0.91), ("spine_03", -0.18, 0.90), ("neck_01", -0.36, 0.97), ("head", -0.59, 1.21)], nase=(-0.965, 1.11),
        maul=((-0.70, 1.10), (-0.945, 1.085)), ohr=((-0.596, 1.273), (-0.508, 1.437)),
        rute=[(0.48, 0.955), (0.59, 0.845), (0.68, 0.72), (0.80, 0.615), (0.945, 0.665)],
        vorder=[(-0.26, 0.94), (-0.42, 0.75), (-0.30, 0.56), (-0.335, 0.20), (-0.405, 0.055), (-0.49, 0.02)],
        hinter=[(0.43, 0.84), (0.385, 0.58), (0.625, 0.32), (0.535, 0.05), (0.47, 0.02)],
        umform=dict(kopf=(0.075, -0.115), hals=1.22, bauch=0.42, ohr=0.74, bein=1.36), glatt=(0.31, 0.68, 0.14), auge=(-0.738, 1.227), dunkel=None, augradius=0.025, lid=(0.03, 0.035, 0.035), iris=(0.02, 0.75, 0.55), zahn=0.042,
        fell=dict(zahl=290000, breite=0.0025, laenge=dict(pelvis=.050, spine_02=.048, spine_03=.065, neck_01=.095, head=.020, maul=.009, ear=.012, tail=.095, clavicle=.050, upperarm=.032, lowerarm=.015, paw=.010, ball=.007, thigh=.042, calf=.018, foot=.011, toe=.007)),
        gang=dict(schritt=("trab", 0.36, 0.39, 0.11, 14), lauf=("galopp", 0.54, 0.58, 0.13, 13)), wucht=0.9),
    # ohne Fell und Ohren; fest: Beingelenke genau wie angegeben (Hocke), starr: ab dieser Höhe gehört alles zum Kopf (Hörner)
    "Erzkriecher": dict(
        groesse=0.5,
        rumpf=[("pelvis", 0.284, 0.93), ("spine_02", 0.0, 0.88), ("spine_03", -0.22, 0.86), ("neck_01", -0.46, 0.95), ("head", -0.66, 1.04)], nase=(-1.08, 1.00),
        maul=((-0.70, 1.005), (-1.065, 0.985)), ohr=None,
        rute=[(0.37, 0.90), (0.49, 0.82), (0.65, 0.755), (0.85, 0.735), (1.07, 0.71)],
        vorder=[(-0.28, 0.90), (-0.44, 0.745), (-0.27, 0.52), (-0.315, 0.145), (-0.37, 0.05), (-0.50, 0.012)],
        hinter=[(0.25, 0.85), (0.19, 0.50), (0.41, 0.27), (0.36, 0.07), (0.19, 0.03)],
        auge=(-0.805, 1.115), dunkel=None, augradius=0.034, lid=(0.02, 0.016, 0.014), iris=(0.85, 0.30, 0.03), schlitz=True, zahn=0.035, fell=None,
        gang=dict(schritt=("schritt", 0.24, 0.26, 0.08, 20), lauf=("trab", 0.30, 0.32, 0.10, 12)), wucht=1.2, schlaengel=2.6),
    "Moorlicht_Unke": dict(
        groesse=0.9, fest=True,
        rumpf=[("pelvis", 0.65, 0.55), ("spine_02", 0.25, 0.68), ("spine_03", -0.10, 0.78), ("neck_01", -0.38, 0.85), ("head", -0.50, 0.95)], nase=(-1.04, 0.95),
        maul=((-0.575, 0.906), (-1.04, 0.911)), ohr=None, rute=[(0.9, 0.5)],
        vorder=[(-0.25, 0.75), (-0.32, 0.64), (-0.09, 0.48), (-0.35, 0.09), (-0.50, 0.05), (-0.66, 0.02)],
        hinter=[(0.80, 0.42), (0.25, 0.40), (0.60, 0.08), (0.10, 0.04), (-0.05, 0.02)],
        auge=(-0.683, 1.167), dunkel=None, augradius=0.088, lid=(0.17, 0.14, 0.05), iris=(0.70, 0.42, 0.06), quer=True, zahn=0, fell=None,
        gang=dict(schritt=("sprung", 1.25, 0.34, 0.42, 22), lauf=("sprung", 2.20, 0.55, 0.36, 16)), wucht=1.0),
    "Moorkoenigin": dict(
        groesse=3.0, fest=True, starr=1.36, rund=0.26,
        rumpf=[("pelvis", 0.65, 0.60), ("spine_02", 0.25, 0.80), ("spine_03", -0.05, 0.92), ("neck_01", -0.28, 1.08), ("head", -0.42, 1.17)], nase=(-1.06, 1.16),
        maul=((-0.52, 1.087), (-1.045, 1.090)), ohr=None, rute=[(0.9, 0.5)],
        vorder=[(-0.12, 0.95), (-0.20, 0.84), (0.06, 0.47), (-0.14, 0.095), (-0.33, 0.06), (-0.55, 0.02)],
        hinter=[(0.75, 0.44), (0.23, 0.44), (0.42, 0.09), (0.08, 0.055), (-0.12, 0.02)],
        auge=(-0.630, 1.262), dunkel=None, augradius=0.080, lid=(0.13, 0.13, 0.06), iris=(0.80, 0.62, 0.20), quer=True, zahn=0.05, fell=None,
        gang=dict(schritt=("sprung", 0.70, 0.24, 0.62, 62), lauf=("sprung", 0.95, 0.34, 0.52, 56)), wucht=1.0),
    # sprung: (Art, Sprungweite, Höhe, Bodenanteil, Bilder)
    # Schlange: keine Beine, der liegende Leib ist die Rute. gang: (Art, Wellenlänge, Ausschlag, ungenutzt, Bilder)
    "Glasnatter": dict(
        groesse=0.6,
        rumpf=[("pelvis", -0.4725, 0.16), ("spine_02", -0.487, 0.36), ("spine_03", -0.445, 0.545), ("neck_01", -0.387, 0.73), ("head", -0.473, 0.91)], nase=(-0.816, 0.92),
        maul=((-0.53, 0.885), (-0.80, 0.885)), ohr=((-0.42, 0.945), (0.11, 1.10)), ohrx=0.21,
        rute=[(-0.30 + 0.31 * i, 0.13 - 0.006 * i) for i in range(11)], vorder=None, hinter=None,
        auge=(-0.62, 0.961), dunkel=None, augradius=0.028, lid=(0.03, 0.10, 0.08), iris=(0.62, 0.78, 0.80), schlitz=True, zahn=0.026, fell=None,
        gang=dict(schritt=("natter", 1.5, 0.75, 0, 16), lauf=("natter", 2.4, 0.66, 0, 12)), wucht=1.0),
}
T = TIERE[NAME]


def dreh(x=0.0, y=0.0, z=0.0):
    return np.array(Matrix.Rotation(z, 3, "Z") @ Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X"))


def bogen(a, b):
    """Kürzeste Drehung von a nach b."""
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())


def rausch(p, saat=0):
    from mathutils import noise
    return np.array([noise.noise(Vector(q) + Vector((saat * 7.3, saat * 1.7, 0))) for q in p])


# ---------------------------------------------------------------- Körper und Gelenke
bpy.ops.wm.open_mainfile(filepath=str(BASIS / (NAME + ".blend")))
koerper = bpy.data.objects["Koerper"]
me = koerper.data


def feld(sammlung, name, k):
    a = np.empty(len(sammlung) * k, np.float32)
    sammlung.foreach_get(name, a)
    return a.reshape(-1, k)


V = feld(me.vertices, "co", 3)
if "glatt" in T:                                                   # (y, z, Radius): Bauchstelle samt Farbe glattziehen
    gy, gz, gr = T["glatt"]
    innen_ = (np.hypot(V[:, 1] - gy, V[:, 2] - gz) < gr) & (np.abs(V[:, 0]) < 0.065)
    kante = np.array([e.vertices[:] for e in me.edges])
    kante = kante[innen_[kante].any(1)]
    farbe_ = np.empty(len(V) * 4, np.float32)
    me.color_attributes["Col"].data.foreach_get("color", farbe_)
    wert = np.concatenate([V, farbe_.reshape(-1, 4)], 1).astype(np.float64)
    anzahl = np.maximum(np.bincount(kante.ravel(), minlength=len(V)), 1)[:, None]
    for _ in range(1500):
        summe = np.stack([np.bincount(kante[:, 0], wert[kante[:, 1], i], len(V)) + np.bincount(kante[:, 1], wert[kante[:, 0], i], len(V)) for i in range(7)], 1)
        wert[innen_] = (summe / anzahl)[innen_]
    V = wert[:, :3].astype(np.float32)
    me.vertices.foreach_set("co", V.ravel())
    me.color_attributes["Col"].data.foreach_set("color", wert[:, 3:].astype(np.float32).ravel())
    me.update()
if "rund" in T:                                                    # TripoSG schneidet das Hinterteil flach ab: zur Kuppel wölben
    flach = np.nonzero(V[:, 1] > V[:, 1].max() - 0.035)[0]
    q = V[flach][:, [0, 2]]
    d = q - (q.min(0) + q.max(0)) / 2
    wk = ((np.arctan2(d[:, 1], d[:, 0]) / (2 * math.pi) + 1) * 72).astype(int) % 72
    weit = np.array([np.linalg.norm(d[wk == i], axis=1).max() if (wk == i).any() else 0.5 for i in range(72)])
    weit = np.convolve(np.r_[weit[-4:], weit, weit[:4]], np.ones(9) / 9, "valid")
    innen_ = np.clip(1 - (np.linalg.norm(d, axis=1) / weit[wk]) ** 2, 0, 1)
    V[flach, 1] += T["rund"] * innen_ ** 0.75 + 0.05 * innen_ ** 0.5 * np.maximum(rausch(V[flach] * 7, 31), 0)
    me.vertices.foreach_set("co", V.ravel())
    me.update()
if "umform" in T:                                                  # Körperbau nachträglich ändern; Gelenke, Augen und Maul wandern mit
    U = T["umform"]
    weich = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
    oa, ob = np.array(T["ohr"][0]), np.array(T["ohr"][1])
    na, nb = np.array(T["rumpf"][3][1:]), np.array(T["rumpf"][4][1:])

    def umform(y, z):
        """Ohren kürzen, Kopf auf kürzerem Hals nach hinten unten, Bauch hochziehen."""
        y, z = np.asarray(y, float), np.asarray(z, float)
        t = ((y - oa[0]) * (ob - oa)[0] + (z - oa[1]) * (ob - oa)[1]) / ((ob - oa) @ (ob - oa))
        k = np.maximum(t, 0) * (1 - U["ohr"]) * (z > oa[1] - 0.03)
        y, z = y - k * (ob - oa)[0], z - k * (ob - oa)[1]
        t = weich(((y - na[0]) * (nb - na)[0] + (z - na[1]) * (nb - na)[1]) / ((nb - na) @ (nb - na)), -0.15, 1.0)
        b = weich(y, -0.14, 0.06) * (1 - weich(y, 0.20, 0.36)) * U["bauch"] * weich(z, 0.42, 0.56)
        return y + U["kopf"][0] * t, z + U["kopf"][1] * t + b * np.maximum(0.86 - z, 0)

    # Beine kräftiger: jeden Querschnitt um seine Mitte weiten
    for seite in (1, -1):
        for vorn in (True, False):
            am = (V[:, 0] * seite > 0.01) & (V[:, 2] < 0.62) & ((V[:, 1] < 0.0) == vorn) & (V[:, 1] < 0.72)
            hoehen = np.linspace(0.02, 0.62, 31)
            mit = []
            for h in hoehen:
                q = V[am & (np.abs(V[:, 2] - h) < 0.014)]
                mit.append((q.min(0) + q.max(0))[:2] / 2 if len(q) else mit[-1])
            mit = np.array(mit)
            for i in (0, 1):
                mit[:, i] = np.convolve(np.r_[[mit[0, i]] * 2, mit[:, i], [mit[-1, i]] * 2], np.ones(5) / 5, "valid")
            z = V[am, 2]
            f = (U["bein"] - 1) * (0.5 + 0.5 * weich(z, 0.05, 0.16)) * (1 - weich(z, 0.40, 0.60))
            for i in (0, 1):
                V[am, i] += f * (V[am, i] - np.interp(z, hoehen, mit[:, i]))
    # Hals und Brust breiter
    hals_ = weich(V[:, 2], 0.78, 0.95) * (1 - weich(V[:, 2], 1.10, 1.24)) * weich(-V[:, 1], 0.22, 0.38) * (1 - weich(-V[:, 1], 0.60, 0.70))
    V[:, 0] *= 1 + (U["hals"] - 1) * hals_
    V[:, 1], V[:, 2] = umform(V[:, 1], V[:, 2])
    paar = lambda q: tuple(float(x) for x in umform(*q))
    T["rumpf"] = [(n, *paar((y, z))) for n, y, z in T["rumpf"]]
    T.update(nase=paar(T["nase"]), auge=paar(T["auge"]), maul=tuple(map(paar, T["maul"])), ohr=tuple(map(paar, T["ohr"])))
    me.vertices.foreach_set("co", V.ravel())
    me.update()
BAUM = BVHTree.FromPolygons(V.tolist(), [tuple(f.vertices) for f in me.polygons])


def mitte_x(y, z, seite, dicke=0.16):
    """Mitte des Beins bei (y, z): Strahl von außen, erste Ein- und Austrittsstelle."""
    ort, treffer = Vector((2 * seite, y, z)), []
    for _ in range(2):
        h = BAUM.ray_cast(ort, Vector((-seite, 0, 0)), 4)[0]
        if h is None:
            break
        treffer.append(h.x)
        ort = h - Vector((seite * 1e-3, 0, 0))
    if not treffer:
        return None
    innen = treffer[1] if len(treffer) == 2 else treffer[0]
    return (treffer[0] + (innen if abs(treffer[0] - innen) < dicke else treffer[0] - seite * dicke)) / 2


def bein(punkte, seite):
    """Gelenke eines Beins; unter dem Bauch wird y an den wirklichen Querschnitt angepasst (Beine stehen links und rechts leicht versetzt)."""
    out, x = [], None
    for i, (y, z) in enumerate(punkte):
        if T.get("fest"):
            m = mitte_x(y, max(z, 0.03), seite)
            x = m if m is not None else x
        elif 0.09 < z < 0.45:
            q = V[(np.abs(V[:, 2] - z) < 0.012) & (V[:, 0] * seite > 0.02) & (np.abs(V[:, 1] - y) < 0.17)]
            if len(q) > 20:
                y = float(q[:, 1].min() + q[:, 1].max()) / 2
                x = float(q[:, 0].min() + q[:, 0].max()) / 2
        elif z >= 0.45:
            m = mitte_x(y, z, seite)
            x = m if m is not None else x
        elif out:
            y += out[-1][1] - punkte[i - 1][0] if i else 0
            m = mitte_x(y, max(z, 0.03), seite)
            x = m if m is not None and abs(m - x) < 0.1 else x
        out.append((x if x is not None else seite * 0.12, y, z))
    return out


KNOCHEN = {}                                                    # Name -> (Kopf, Ende, Elternteil)
r = T["rumpf"]
for i, (n, y, z) in enumerate(r):
    ende = (r[i + 1][1], r[i + 1][2]) if i + 1 < len(r) else T["nase"]
    KNOCHEN[n] = ((0, y, z), (0, *ende), r[i - 1][0] if i else None)
KNOCHEN["maul"] = ((0, *T["maul"][0]), (0, *T["maul"][1]), "head")
ru = T["rute"]
RUTE = ["tail_%02d" % (i + 1) for i in range(len(ru) - 1)]


def rute_x(y, z):
    q = V[(np.abs(V[:, 1] - y) < 0.03) & (np.abs(V[:, 2] - z) < 0.2)]
    return float(np.median(q[:, 0])) if y > r[0][1] + 0.2 and len(q) else 0.0


rx = [rute_x(*q) for q in ru]
for i, n in enumerate(RUTE):
    KNOCHEN[n] = ((rx[i], *ru[i]), (rx[i + 1], *ru[i + 1]), RUTE[i - 1] if i else "pelvis")
BEINE = {}
for s, seite in (("l", 1), ("r", -1)):
    if T["ohr"]:
        q = V[(V[:, 0] * seite > 0) & (V[:, 1] < T["ohr"][0][0] + 0.12) & (V[:, 2] > T["ohr"][1][1] - 0.06)]
        ox = seite * T["ohrx"] if "ohrx" in T else float(q[:, 0].mean()) if len(q) else seite * 0.15   # ohrx: Hängeohren
        KNOCHEN["ear_" + s] = ((ox * 0.8, *T["ohr"][0]), (ox, *T["ohr"][1]), "head")
    for art, namen, eltern in (("vorder", ("clavicle", "upperarm", "lowerarm", "paw", "ball"), "spine_03"), ("hinter", ("thigh", "calf", "foot", "toe"), "pelvis")):
        if not T[art]:
            continue
        g = bein(T[art], seite)
        if art == "vorder":
            g[0] = (g[1][0] * 0.75, *g[0][1:])
        for i, n in enumerate(namen):
            KNOCHEN[n + "_" + s] = (g[i], g[i + 1], namen[i - 1] + "_" + s if i else eltern)
        BEINE[art[0] + s] = [n + "_" + s for n in namen]
print("TIER Gelenke", {k: tuple(round(x, 2) for x in v[0]) for k, v in KNOCHEN.items() if k.endswith("_l")})

arm_d = bpy.data.armatures.new("Skelett")
arm = bpy.data.objects.new("root", arm_d)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for n, (a, b, e) in KNOCHEN.items():
    k = arm_d.edit_bones.new(n)
    k.head, k.tail = Vector(a) * 100, Vector(b) * 100
    k.roll = 0
    if e:
        k.parent = arm_d.edit_bones[e]
bpy.ops.object.mode_set(mode="OBJECT")
arm.scale = (0.01, 0.01, 0.01)
bpy.context.view_layer.update()
NAMEN = list(KNOCHEN)


def gewichte():
    """Wärmegewichte auf einem groben, geschlossenen Ersatzkörper rechnen und auf das feine Netz übertragen."""
    ersatz = koerper.copy()
    ersatz.data = me.copy()
    bpy.context.scene.collection.objects.link(ersatz)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ersatz
    ersatz.select_set(True)
    m = ersatz.modifiers.new("v", "REMESH")
    m.mode, m.voxel_size = "VOXEL", 0.018
    bpy.ops.object.modifier_apply(modifier="v")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    d = ersatz.data
    w = np.zeros((len(d.vertices), len(NAMEN)), np.float32)
    idx = {g.index: NAMEN.index(g.name) for g in ersatz.vertex_groups}
    for v in d.vertices:
        for g in v.groups:
            w[v.index, idx[g.group]] = g.weight
    leer = w.sum(1) < 0.05
    print("TIER Ersatzkörper %d Ecken, %d ohne Gewicht" % (len(w), leer.sum()))
    assert leer.mean() < 0.2, "Wärmegewichte fehlgeschlagen"
    baum = KDTree(int((~leer).sum()))
    for i in np.nonzero(~leer)[0]:
        baum.insert(d.vertices[int(i)].co, int(i))
    baum.balance()
    out = np.zeros((len(V), len(NAMEN)), np.float32)
    for i, p in enumerate(V.tolist()):
        for _, j, a in baum.find_n(p, 5):
            out[i] += w[j] / (a + 1e-3)
    bpy.data.objects.remove(ersatz)
    out[out < out.max(1, keepdims=True) * 0.04] = 0
    grenze = -np.sort(-out, 1)[:, 4:5]
    out[out <= grenze] = 0
    if T.get("fest"):                                             # Hocke: Füße und Bauch berühren sich, dürfen aber nicht aneinander hängen
        for i, k in enumerate(NAMEN):
            if k.split("_")[0] in ("paw", "ball", "foot", "toe"):
                a, b = (np.array(x) for x in KNOCHEN[k][:2])
                q = V - (a + np.clip((V - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a))
                out[:, i] *= np.clip((0.26 - np.linalg.norm(q, axis=1)) / 0.06, 0, 1)
        gruppe = lambda *n: [i for i, k in enumerate(NAMEN) if k.split("_")[0] in n]
        vo, hi = gruppe("upperarm", "lowerarm", "paw", "ball"), gruppe("thigh", "calf", "foot", "toe")
        vorn_ = (out[:, vo].sum(1) > out[:, hi].sum(1))[:, None]
        out[:, hi] *= ~vorn_
        out[:, vo] *= vorn_
        out[out.sum(1) < 1e-6, NAMEN.index("spine_02")] = 1
    if "starr" in T:
        a = np.clip((V[:, 2] - T["starr"]) / 0.05, 0, 1)[:, None]
        out = out / out.sum(1, keepdims=True) * (1 - a)
        out[:, NAMEN.index("head")] += a[:, 0]
    return out / out.sum(1, keepdims=True)


def gewichte_kette():
    """Schlange: jede Ecke hängt am nächsten Punkt der Wirbelkette von Schwanz bis Nase, über jedem Gelenk weich verteilt; der Kragen an den Ohrknochen."""
    kette = RUTE[::-1] + [q[0] for q in r]
    ecken = np.array([KNOCHEN[RUTE[-1]][1]] + [KNOCHEN[k][0] for k in RUTE[::-1]] + [KNOCHEN[x[0]][0] for x in r] + [KNOCHEN["head"][1]], float)
    a, d = ecken[:-1], np.diff(ecken, axis=0)
    lang = np.linalg.norm(d, axis=1)
    besitzer = RUTE[::-1] + [RUTE[0]] + kette[len(RUTE):]        # Stück zwischen Becken und erstem Glied gehört zum ersten Glied
    t = np.clip(((V[:, None] - a) * d).sum(2) / lang ** 2, 0, 1)
    ab = np.linalg.norm(V[:, None] - (a + t[..., None] * d), axis=2)
    k = ab.argmin(1)
    s0 = np.concatenate([[0], np.cumsum(lang)])
    weg = s0[k] + t[np.arange(len(V)), k] * lang[k]
    out = np.zeros((len(V), len(NAMEN)))
    stufe = np.stack([np.ones(len(V))] + [(lambda q: q * q * (3 - 2 * q))(np.clip((weg - g) / 0.14 + 0.5, 0, 1)) for g in s0[1:-1]] + [np.zeros(len(V))], 1)
    for i, n in enumerate(besitzer):
        out[:, NAMEN.index(n)] += stufe[:, i] - stufe[:, i + 1]
    flosse = np.clip((ab.min(1) - 0.125) / 0.06, 0, 1) * (V[:, 2] > 0.62) * (V[:, 1] > -0.46)
    for n, seite in (("ear_l", 1), ("ear_r", -1)):
        f = flosse * (V[:, 0] * seite > 0)
        out *= 1 - f[:, None]
        out[:, NAMEN.index(n)] += f
    kante = np.array([x.vertices[:] for x in me.edges])
    zahl = np.maximum(np.bincount(kante.ravel(), minlength=len(V)), 1)[:, None]
    for _ in range(25):
        out = np.stack([np.bincount(kante[:, 0], o[kante[:, 1]], len(V)) + np.bincount(kante[:, 1], o[kante[:, 0]], len(V)) for o in out.T], 1) / zahl
    out[out <= -np.sort(-out, 1)[:, 4:5]] = 0
    return (out / out.sum(1, keepdims=True)).astype(np.float32)


def borke(v, n, c, w):
    """Rindenplatten und Moos auf Buckel und Rücken: hebt die Haut an und färbt sie. Rückgabe v, c, Maske."""
    oben = np.clip((n[:, 2] - 0.15) / 0.5, 0, 1) * np.clip((v[:, 1] + 0.42) / 0.15, 0, 1) * np.clip((0.75 - v[:, 1]) / 0.2, 0, 1) * np.clip((v[:, 2] - 0.85) / 0.15, 0, 1)
    wo = np.nonzero(oben > 0.02)[0]
    p = v[wo]
    insel = rausch(p * (4.2, 2.6, 4.2), 1) + 0.35 * rausch(p * 13, 2)
    platte = np.clip((insel * oben[wo] - 0.02) / 0.10, 0, 1)
    um = np.arctan2(p[:, 0], p[:, 2] - 0.65) * 0.5                 # Weg rund um den Rumpf: Furchen laufen längs, auch an den Flanken
    laengs = np.abs(rausch(np.stack([um * 36 + 0.7 * rausch(p * 5, 5), p[:, 1] * 5, um * 0], 1), 3))
    riss = np.clip(laengs / 0.24, 0, 1)
    fein = rausch(np.stack([um * 70, p[:, 1] * 14, um * 0], 1), 4)
    v, c = v.copy(), c.copy()
    v[wo] += n[wo] * (platte * (0.016 + 0.030 * riss + 0.012 * fein))[:, None]
    farbe = np.array((0.016, 0.012, 0.009)) + riss[:, None] * np.array((0.085, 0.066, 0.048)) * (1 + 1.3 * fein[:, None])
    moos = np.clip((rausch(p * 7, 6) - 0.12) / 0.2, 0, 1) * platte
    farbe = farbe * (1 - moos[:, None]) + np.array((0.055, 0.085, 0.018)) * (1 + 0.6 * fein[:, None]) * moos[:, None]
    c[wo, :3] = c[wo, :3] * (1 - platte[:, None]) + np.clip(farbe, 0.01, 1) * platte[:, None]
    maske, m2 = np.zeros(len(v)), np.zeros(len(v))
    maske[wo], m2[wo] = platte, moos
    return v, c, maske, m2


def fell(v, n, c, t, w, nackt, moos):
    """Haarbüschel: je 3 Dreiecke, Länge und Strich folgen den Knochen, Farbe kommt von der Haut darunter."""
    f, rng = T["fell"], np.random.default_rng(5)
    lang, strich = np.zeros(len(NAMEN)), np.zeros((len(NAMEN), 3))
    for i, k in enumerate(NAMEN):
        a, b = np.array(KNOCHEN[k][0]), np.array(KNOCHEN[k][1])
        d = (b - a) / np.linalg.norm(b - a)
        kurz = k.split("_")[0]
        lang[i] = f["laenge"].get(k, f["laenge"].get(kurz, 0.03))
        if kurz in ("pelvis", "spine", "neck", "head", "maul"):
            d = -d if kurz != "pelvis" else np.array((0, 1.0, 0))
            d = d + np.array((0, 0, -0.75 if kurz in ("spine", "neck", "pelvis") else -0.2))
            if kurz in ("head", "maul"):
                d = np.array((0, 1.0, 0.25))
        elif kurz == "clavicle":
            d = np.array((0, 0.5, -1.0))
        strich[i] = d / np.linalg.norm(d)
    ecke = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    fl = np.linalg.norm(ecke, axis=1) * (0.35 + 1 / (0.02 + (w[t[:, 0]] @ lang)) * 0.03)   # kurzes Fell steht dichter
    anz = f["zahl"]
    dreieck = t[rng.choice(len(t), anz, p=fl / fl.sum())]
    b = rng.dirichlet((1, 1, 1), anz).astype(np.float32)
    p, m, fa, ww, kahl, mo = ((x[dreieck] * b.reshape(b.shape + (1,) * (x.ndim - 1))).sum(1) for x in (v, n, c, w, nackt, moos))
    l = (ww @ lang) * (1 - kahl) * rng.uniform(0.55, 1.2, anz) + mo * 0.03 * rng.uniform(0.4, 1.2, anz)
    gut = l > 0.004
    p, m, fa, ww, l, mo = p[gut], m[gut], fa[gut, :3], ww[gut], l[gut][:, None], mo[gut][:, None]
    anz = len(p)
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    welle = np.stack([rausch(p * 9, 11), rausch(p * 9, 12), rausch(p * 9, 13)], 1)          # Büschel legen sich gemeinsam zur Seite
    d = ww @ strich + welle * 0.55
    d -= m * (d * m).sum(1, keepdims=True)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
    d = d + m * (rng.uniform(0.14, 0.40, (anz, 1)) + mo * 1.2) + rng.normal(0, 0.10, (anz, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    q = np.cross(d, m)
    q *= f["breite"] * rng.uniform(0.6, 1.3, (anz, 1)) * np.clip(l / 0.05, 0.45, 1.25) / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-6)
    ecken = np.stack([p - m * 0.004 - q, p - m * 0.004 + q, p + d * l * 0.55 - q * 0.8, p + d * l * 0.55 + q * 0.8, p + d * l - m * l * 0.14 + np.array((0, 0, -0.06)) * l], 1)
    ton = np.exp(rng.normal(0, 0.10, (anz, 1, 1)))
    far = fa[:, None] * np.array((0.72, 0.72, 0.95, 0.95, 1.18))[None, :, None] * ton
    o = np.arange(anz)[:, None] * 5
    dr = np.concatenate([o + (0, 1, 3), o + (0, 3, 2), o + (2, 3, 4)])
    if (np.cross(ecken[:, 1] - ecken[:, 0], ecken[:, 3] - ecken[:, 0]) * m).sum(1).mean() < 0:
        dr = dr[:, ::-1]
    weich = m[:, None] * 0.85 + rng.normal(0, 0.12, (anz, 1, 3)) + d[:, None] * np.array((0, 0, 0.12, 0.12, 0.35))[None, :, None]
    weich /= np.linalg.norm(weich, axis=2, keepdims=True)
    return ecken.reshape(-1, 3), weich.reshape(-1, 3), far.reshape(-1, 3), dr, np.repeat(ww, 5, 0)


def augen():
    """Augäpfel mit Iris und Pupille, darüber Lider mit dunklem Rand (Ausschnitt einer etwas größeren Kugel)."""
    teile, rad = [], T["augradius"]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=160, radius=1)
    k = bpy.context.object
    kn = feld(k.data.vertices, "co", 3).astype(np.float64)
    k.data.calc_loop_triangles()
    kt = np.empty(len(k.data.loop_triangles) * 3, np.int32)
    k.data.loop_triangles.foreach_get("vertices", kt)
    kt = kt.reshape(-1, 3)
    bpy.data.objects.remove(k)
    x, y = kn[:, 0], kn[:, 1]
    w = np.arccos(np.clip(kn[:, 2], -1, 1))
    wink = np.arctan2(y, x)
    pup = np.hypot(x / 0.13, y / 0.36) if T.get("schlitz") else np.hypot(x / 0.48, y / 0.17) if T.get("quer") else np.hypot(x, y) / 0.30
    iris = np.array(T["iris"]) * (0.8 + 0.3 * np.sin(wink * 23 + np.sin(wink * 7) * 2))[:, None] * (0.55 + 0.6 * (w / 0.85))[:, None]
    stufe = lambda x, g, b: np.clip((g + b - x) / (2 * b), 0, 1)[:, None]                 # weiche Kante, 1 innen
    ig = 1.15 if T.get("quer") else 0.92
    far = np.array((0.13, 0.10, 0.09)) * (1 - stufe(w, ig + 0.13, 0.03)) + 0.008 * stufe(w, ig + 0.13, 0.03)
    far = far * (1 - stufe(w, ig, 0.03)) + iris * stufe(w, ig, 0.03)
    far = far * (1 - stufe(pup, 1, 0.10)) + 0.002 * stufe(pup, 1, 0.10)
    spalt = np.clip(1 - (x / 0.93) ** 2, 0, 1)
    zu = np.maximum(y - 0.40 * spalt, -y - 0.50 * spalt)          # > 0: Lid
    lid = kt[(zu[kt] > 0).any(1)]
    for seite in (1, -1):
        h, nn, *_ = BAUM.ray_cast(Vector((2 * seite, *T["auge"])), Vector((-seite, 0, 0)), 4)
        blick = Vector((nn.x, nn.y - 0.5, 0.10)).normalized()
        quer = Vector((0, 0, 1)).cross(blick).normalized()
        neig = Matrix.Rotation(0.16 * seite, 3, blick)            # äußerer Augenwinkel etwas höher
        m = np.array((neig @ quer, neig @ blick.cross(quer), blick)).T
        c = np.array(h) - np.array(nn) * rad * 0.62
        haut = np.array(T["lid"])
        teile.append((kn @ m.T * rad + c, kn @ m.T, far, kt, 2))
        lf = 0.006 + (haut - 0.006) * np.clip((zu - 0.16) / 0.25, 0, 1)[:, None]
        teile.append((kn @ m.T * rad * 1.09 + c, kn @ m.T, lf, lid, 0))
    return teile


def maul(v, t, w):
    """Maul aufschneiden: Unterkiefer eigene Gewichte, Dreiecke über der Mundlinie weg, dahinter Gaumen, Zunge und Zähne."""
    (ya, za), (yb, zb) = T["maul"]
    j, h = NAMEN.index("maul"), NAMEN.index("head")
    linie = lambda y: za + (y - ya) * (zb - za) / (yb - ya)
    vorn = np.clip((ya - v[:, 1]) / (0.30 * (ya - yb)), 0, 1)
    kopfteil = w[:, j] + w[:, h]
    nah = np.clip((v[:, 2] - (linie(v[:, 1]) - 0.20)) / 0.06, 0, 1)      # Hals unter dem Kinn bleibt am Kopf
    unten = (v[:, 2] < linie(v[:, 1])) & (kopfteil > 0.3)
    w = w.copy()
    w[:, h] = kopfteil
    w[:, j] = 0
    a = np.where(unten, vorn * nah, 0) * kopfteil
    w[:, j], w[:, h] = a, kopfteil - a
    drin = (v[:, 1] < ya) & (kopfteil > 0.3)
    u = unten[t]
    weg = drin[t].all(1) & u.any(1) & ~u.all(1)
    offen, w0 = t[weg], w                                         # Dreiecke über der Mundlinie doppelt: einmal am Ober-, einmal am Unterkiefer, geschlossen ohne Spalt
    t = t[~weg]
    ys = np.linspace(ya - 0.01, yb + 0.012, 14)
    mitte, halb = [], []
    for y in ys:
        q = v[(np.abs(v[:, 1] - y) < 0.012) & (np.abs(v[:, 2] - linie(y)) < 0.014) & drin]
        x0, x1 = (q[:, 0].min(), q[:, 0].max()) if len(q) else (-0.03, 0.03)
        mitte.append((x0 + x1) / 2)
        halb.append((x1 - x0) / 2)
    mitte, halb = np.array(mitte), np.array(halb)
    tief = np.minimum(halb, 0.11) * np.clip((ys - yb) / (0.35 * (ya - yb)), 0.05, 1)      # vorn flach, sonst stößt der Mundboden durchs Kinn
    teile, rot = [], np.array((0.10, 0.018, 0.016))

    def gew(y, unterer):
        g = np.zeros((len(y), len(NAMEN)))
        k = np.clip((ya - y) / (0.30 * (ya - yb)), 0, 1) if unterer else np.zeros(len(y))
        g[:, j], g[:, h] = k, 1 - k
        return g

    q = np.linspace(-1, 1, 9)
    for unterer in (False, True):                                 # Gaumen und Mundboden
        x = mitte[:, None] + halb[:, None] * 0.93 * q
        z = linie(ys)[:, None] + (1 - q ** 2) * tief[:, None] * (-0.45 if unterer else 0.40) + (-0.001 if unterer else 0.001)
        pv = np.stack([x, np.repeat(ys[:, None], 9, 1), z], 2).reshape(-1, 3)
        i = np.arange(13)[:, None] * 9 + np.arange(8)
        i = i.ravel()
        tt = np.concatenate([np.stack([i, i + 1, i + 10], 1), np.stack([i, i + 10, i + 9], 1)])
        n = np.tile((0, 0, 1.0 if unterer else -1.0), (len(pv), 1))
        if not unterer:
            tt = tt[:, ::-1]
        if (np.cross(pv[tt[0, 1]] - pv[tt[0, 0]], pv[tt[0, 2]] - pv[tt[0, 0]]) @ n[0]) < 0:
            tt = tt[:, ::-1]
        teile.append((pv, n, np.tile(rot, (len(pv), 1)), tt, gew(pv[:, 1], unterer), 2))
        for s in (-1, 1) if T["zahn"] else ():                    # Zähne: vorn Fangzahn, dahinter Reihe
            for u in np.concatenate([[0.10], np.linspace(0.24, 0.80, 7), [0.03]]):
                y = yb + 0.012 + (ya - yb) * u + (0.006 if unterer else 0)
                hb, mx = np.interp(-y, -ys, halb), np.interp(-y, -ys, mitte)
                gr = (T["zahn"] if u == 0.10 else T["zahn"] * 0.42) * (0.85 if unterer else 1)
                k = np.linspace(0, 2 * math.pi, 8, endpoint=False)
                breit = gr * 0.24
                fuss = np.array((mx + s * hb * (0.68 if u > 0.05 else 0.25), y, linie(y)))
                richt = 1 if unterer else -1
                zv = np.concatenate([[fuss + (breit * math.cos(b), breit * math.sin(b), -richt * gr * 0.25) for b in k], [fuss + (breit * 0.7 * math.cos(b), breit * 0.7 * math.sin(b) + gr * 0.04, richt * gr * 0.5) for b in k], [fuss + (0, gr * 0.16, richt * gr)]])
                e = [(a, (a + 1) % 8, (a + 1) % 8 + 8) for a in range(8)] + [(a, (a + 1) % 8 + 8, a + 8) for a in range(8)] + [(a + 8, (a + 1) % 8 + 8, 16) for a in range(8)]
                e = np.array(e)[:, :: 1 if unterer else -1]
                zn = zv - fuss * (1, 1, 0) - (0, 0, 1) * zv[:, 2:3]
                zn = zn / (np.linalg.norm(zn, axis=1, keepdims=True) + 1e-6) + (0, 0, 0.2 * richt)
                teile.append((zv, zn, np.tile((0.62, 0.55, 0.42), (17, 1)), e, gew(zv[:, 1], unterer), 2))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1)      # Zunge
    k = bpy.context.object
    kn = feld(k.data.vertices, "co", 3).astype(np.float64)
    k.data.calc_loop_triangles()
    kt = np.empty(len(k.data.loop_triangles) * 3, np.int32)
    k.data.loop_triangles.foreach_get("vertices", kt)
    bpy.data.objects.remove(k)
    y = (ya + yb) / 2 + kn[:, 1] * (ya - yb) * 0.40
    b = np.interp(-y, -ys, halb) * 0.55
    zv = np.stack([np.interp(-y, -ys, mitte) + kn[:, 0] * b, y, linie(y) - 0.25 * b + kn[:, 2] * b * 0.28 - 0.10 * b * (np.abs(kn[:, 0]) < 0.12)], 1)
    teile.append((zv, kn, np.tile((0.30, 0.07, 0.065), (len(zv), 1)), kt.reshape(-1, 3), gew(y, True), 2))
    lippen = []
    for unterer in (False, True):
        ecken = offen.ravel()
        g = w0[ecken].copy()
        g[:, j] = np.clip((ya - v[ecken, 1]) / (0.30 * (ya - yb)), 0, 1) * kopfteil[ecken] * unterer
        g[:, h] = kopfteil[ecken] - g[:, j]
        lippen.append((ecken, np.arange(len(ecken)).reshape(-1, 3), g))
    return t, w, teile, lippen


def netz():
    w = gewichte() if T["vorder"] else gewichte_kette()
    n = feld(me.vertex_normals, "vector", 3)
    c = np.empty(len(V) * 4, np.float32)
    me.color_attributes["Col"].data.foreach_get("color", c)
    c = c.reshape(-1, 4)[:, :3].astype(np.float64)
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    t = t.reshape(-1, 3)
    if T["dunkel"]:                                                # Läufe einfärben: die Bilder von vorn und von der Seite sind sich dort nicht einig
        f, unten, oben = T["dunkel"]
        bein_ = w[:, [i for i, k in enumerate(NAMEN) if k.split("_")[0] in ("lowerarm", "paw", "ball", "calf", "foot", "toe", "upperarm", "thigh")]].sum(1)
        a = np.clip((oben - V[:, 2] + 0.05 * rausch(V * 14, 21)) / (oben - unten), 0, 1) ** 0.6 * np.clip(bein_ * 1.5 - 0.3, 0, 1)
        c = c * (1 - 0.92 * a[:, None]) + np.array(f) * 0.92 * a[:, None]
    sp = np.array(T["nase"])
    nah = np.clip((V[:, 1].min() + 0.050 - V[:, 1] + 0.25 * (V[:, 2] - sp[1])) / 0.012, 0, 1) * np.clip((V[:, 2] - sp[1] + 0.035) / 0.01, 0, 1)
    nah *= bool(T["fell"])
    c = c * (1 - nah[:, None]) + np.minimum(c * 0.30, 0.03) * nah[:, None]              # Nasenspiegel
    v, nackt, moos = V.astype(np.float64), np.zeros(len(V)), np.zeros(len(V))
    if T.get("borke"):
        v, c, nackt, moos = borke(v, n, c, w)
    # kahl: Nasenspiegel, Augen, Ballen und Krallen
    y0 = V[:, 1].min()
    nackt = np.maximum(nackt, np.clip((y0 + 0.07 - V[:, 1]) / 0.03, 0, 1))
    for s in (1, -1):
        h = np.array(BAUM.ray_cast(Vector((2 * s, *T["auge"])), Vector((-s, 0, 0)), 4)[0])
        nackt = np.maximum(nackt, np.clip(2.2 - np.linalg.norm(V - h, axis=1) / T["augradius"], 0, 1))
    nackt = np.maximum(nackt, np.clip((0.035 - V[:, 2]) / 0.02, 0, 1))
    if "halsband" in T:                                            # (y, z), Richtung quer zum Band, halbe Breite: Leder bleibt ohne Fell
        hy, hz, ny, nz, hb = T["halsband"]
        nackt = np.maximum(nackt, (np.abs((V[:, 1] - hy) * ny + (V[:, 2] - hz) * nz) < hb) & (np.hypot(V[:, 1] - hy, V[:, 2] - hz) < 0.25))
    if T.get("fest"):
        teil = np.array([{"paw": 1, "ball": 1, "lowerarm": 1, "foot": 2, "toe": 2}.get(k.split("_")[0], 3 if k.split("_")[0] in ("pelvis", "spine") else 0) for k in NAMEN])[w.argmax(1)][t]
        naht = ((teil == 1).any(1) & (teil == 2).any(1)) | ((teil == 3).any(1) & ((teil == 1) | (teil == 2)).any(1))
        zipfel, t = t[naht], t[~naht]
    t, w, innen, lippen = maul(v, t, w)
    if T.get("fest") and len(zipfel):                              # verschmolzene Stellen folgen nur einer Seite, so bleibt in Ruhe kein Riss
        lippen.append((zipfel.ravel(), np.arange(zipfel.size).reshape(-1, 3), np.repeat(w[zipfel[:, 0]], 3, 0)))
    teile = [(v, n, c * 0.8, t, w, 0)]
    teile += [(v[i], n[i], c[i] * 0.8, d, g, 0) for i, d, g in lippen]
    if T["fell"]:
        teile.append((*fell(v, n, c, t, w, nackt, moos), 1))
    kopf = np.zeros(len(NAMEN))
    kopf[NAMEN.index("head")] = 1
    teile += [(a, b, f, d, np.tile(kopf, (len(a), 1)), mat) for a, b, f, d, mat in augen()] + innen
    versatz = np.cumsum([0] + [len(x[0]) for x in teile])
    alle = [np.concatenate([x[i] for x in teile]) for i in (0, 1, 2)]
    dr = np.concatenate([x[3] + versatz[i] for i, x in enumerate(teile)])
    gw = np.concatenate([x[4] for x in teile])
    neu = bpy.data.meshes.new("SK_" + NAME)
    neu.from_pydata((alle[0] * 100).tolist(), [], dr.tolist())
    for m in ("Haut", "Fell", "Auge"):
        neu.materials.append(bpy.data.materials.new("Tier" + m))
    neu.polygons.foreach_set("material_index", np.concatenate([np.full(len(x[3]), x[5]) for x in teile]))
    # Nanite mit Knochen kennt in UE 5.8 keine Eckenfarben: Farbe steckt sRGB-kodiert in zwei UV-Sätzen (Rot, Grün) und (Blau, frei)
    lin = np.clip(alle[2], 0, 1)
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-6) ** (1 / 2.4) - 0.055)[dr.ravel()]
    neu.uv_layers.new(name="FarbeRG").data.foreach_set("uv", np.stack([srgb[:, 0], 1 - srgb[:, 1]], 1).astype(np.float32).ravel())
    neu.uv_layers.new(name="FarbeB").data.foreach_set("uv", np.stack([srgb[:, 2], np.zeros(len(srgb))], 1).astype(np.float32).ravel())
    col = neu.color_attributes.new("Col", "BYTE_COLOR", "CORNER")   # nur für die Vorschau in Blender
    lin = np.concatenate([np.clip(alle[2], 0, 1), np.ones((len(alle[2]), 1))], 1).astype(np.float32)
    col.data.foreach_set("color", lin[dr.ravel()].ravel())
    neu.color_attributes.active_color = col
    neu.shade_smooth()
    neu.normals_split_custom_set_from_vertices(alle[1].tolist())
    ob = bpy.data.objects.new("SK_" + NAME, neu)
    bpy.context.scene.collection.objects.link(ob)
    for j, k in enumerate(NAMEN):
        g = ob.vertex_groups.new(name=k)
        stufen = np.round(gw[:, j] * 100).astype(int)               # gleiche Gewichte zusammen eintragen, sonst dauert es Minuten
        for s in np.unique(stufen[stufen > 0]):
            g.add(np.nonzero(stufen == s)[0].tolist(), s / 100, "REPLACE")
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    print("TIER Netz %d Dreiecke, davon Haut %d" % (len(dr), len(t)))
    return ob


def ausgeben(name, mit_netz=None, bewegung=False):
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    if mit_netz:
        mit_netz.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=str(ZIEL / (name + ".fbx")), use_selection=True, object_types={"ARMATURE", "MESH"} if mit_netz else {"ARMATURE"}, add_leaf_bones=False,
                             bake_anim=bewegung, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                             mesh_smooth_type="FACE", colors_type="SRGB", primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False, armature_nodetype="NULL")


# ---------------------------------------------------------------- Bewegung
RUHE = {k: np.array(v[0], float) for k, v in KNOCHEN.items()}
ENDE = {k: np.array(v[1], float) for k, v in KNOCHEN.items()}
ACHSE = {k: np.array(arm_d.bones[k].matrix_local.to_3x3()) for k in KNOCHEN}


def kurve(t, *punkte):
    """Weiche Kurve durch (Zeit, Wert): monotone Hermite-Kurve, die an Zwischenpunkten nicht stehen bleibt."""
    if t <= punkte[0][0]:
        return punkte[0][1]
    if t >= punkte[-1][0]:
        return punkte[-1][1]
    st = [(y - x) / (b - a) for (a, x), (b, y) in zip(punkte, punkte[1:])]
    m = [0.0] + [2 * p * q / (p + q) if p * q > 0 else 0.0 for p, q in zip(st, st[1:])] + [0.0]
    k = next(i for i in range(len(st)) if t <= punkte[i + 1][0])
    (a, x), (b, y) = punkte[k], punkte[k + 1]
    h, u = b - a, (t - a) / (b - a)
    return x * (1 + 2 * u) * (1 - u) ** 2 + m[k] * h * u * (1 - u) ** 2 + y * u * u * (3 - 2 * u) + m[k + 1] * h * u * u * (u - 1)


def gelenk2(s, w, a0, b0):
    """Mittelgelenk zwischen s und w; Knickrichtung und Längen wie in Ruhe (a0 = s->m, b0 = m->w)."""
    la, lb = np.linalg.norm(a0), np.linalg.norm(b0)
    d = w - s
    l, ganz = max(np.linalg.norm(d), abs(la - lb) * 1.05), la + lb
    if l > 0.92 * ganz:                                              # weich auslaufen, sonst schnappt das Knie beim Strecken
        l = ganz * (0.92 + 0.075 * (1 - math.exp(-(l / ganz - 0.92) / 0.075)))
    e = d / (np.linalg.norm(d) + 1e-9)
    r0 = (a0 + b0) / np.linalg.norm(a0 + b0)
    knick = a0 - r0 * (a0 @ r0)
    knick = bogen(r0, e) @ knick
    knick -= e * (knick @ e)
    knick /= np.linalg.norm(knick) + 1e-9
    x = (la * la - lb * lb + l * l) / (2 * l)
    return s + e * x + knick * math.sqrt(max(la * la - x * x, 0)), s + e * l


def pose(b):
    """b: off, nick, gier, roll (Becken); sp, sg, sr (je Wirbel); hals, kopf (x, y, z); maul; ohr (l, r); rute (nick, gier je Glied); pfote {vl: (dx, dy, dz, kipp)}; zehen; schulter. Rückgabe: Drehung je Knochen im Elternraum."""
    g, ort, lokal = {}, {}, {}

    def setze(k, eltern, dr, versatz=(0, 0, 0)):
        ge, oe = (np.eye(3), None) if eltern is None else (g[eltern], ort[eltern])
        ort[k] = RUHE[k] + versatz if eltern is None else oe + ge @ (RUHE[k] - RUHE[eltern])
        g[k] = ge @ dr
        lokal[k] = dr

    setze("pelvis", None, dreh(b.get("nick", 0), b.get("roll", 0), b.get("gier", 0)), np.array(b.get("off", (0, 0, 0)), float))
    sp, sg, sr = b.get("sp", 0), b.get("sg", 0), b.get("sr", 0)
    setze("spine_02", "pelvis", dreh(sp, sr, sg))
    setze("spine_03", "spine_02", dreh(sp, sr, sg))
    setze("neck_01", "spine_03", dreh(*b.get("hals", (0, 0, 0))))
    setze("head", "neck_01", dreh(*b.get("kopf", (0, 0, 0))))
    setze("maul", "head", dreh(b.get("maul", 0)))
    for s, o in zip("lr" if T["ohr"] else "", b.get("ohr", (0, 0))):
        setze("ear_" + s, "head", dreh(o, o * 0.4 * (1 if s == "l" else -1)))
    for i, k in enumerate(RUTE):
        n, y = b["rute"](i) if "rute" in b else (0, 0)
        setze(k, KNOCHEN[k][2], dreh(n, 0, y))
    for bk, ks in BEINE.items():
        dx, dy, dz, kipp = b.get("pfote", {}).get(bk, (0, 0, 0, 0))
        vorn = bk[0] == "v"
        if vorn:
            setze(ks[0], "spine_03", dreh(np.clip(dy, -0.4, 0.4) * 0.55 + b.get("schulter", 0)))
            ks = ks[1:]
        o1, o2, fuss, zeh = ks
        el = KNOCHEN[o1][2]
        s = ort[el] + g[el] @ (RUHE[o1] - RUHE[el])
        gf = dreh(kipp)
        ballen = RUHE[zeh] + (dx, dy, dz)
        gelenk = ballen - gf @ (RUHE[zeh] - RUHE[fuss])
        a0, b0 = RUHE[o2] - RUHE[o1], RUHE[fuss] - RUHE[o2]
        mitte, gelenk = gelenk2(s, gelenk, a0, b0)
        ga, gb = bogen(a0, mitte - s), bogen(b0, gelenk - mitte)
        setze(o1, el, g[el].T @ ga)
        setze(o2, o1, ga.T @ gb)
        setze(fuss, o2, gb.T @ gf)
        setze(zeh, fuss, gf.T @ dreh(b.get("zehen", {}).get(bk, 0.0)))
    return lokal, np.array(b.get("off", (0, 0, 0)), float)


GANG = {  # Versatz je Bein, Bodenanteil
    "schritt": (dict(hl=0.0, vl=0.25, hr=0.5, vr=0.75), 0.58),
    "trab": (dict(hl=0.0, vr=0.02, hr=0.5, vl=0.52), 0.37),
    "galopp": (dict(hl=0.0, hr=0.10, vl=0.48, vr=0.60), 0.25),
}


def laufen(p, art, sv, sh, hub, richtung=(0, 1), rueck=False):
    """Zustand bei Phase p (0-1). richtung: Weg der Pfote am Boden relativ zum Körper (x, y)."""
    vers, boden = GANG[art]
    p = -p if rueck else p
    zwei = 2 * math.pi
    pf, zeh = {}, {}

    def pfote(q, s, vorn):
        """Weg, Höhe, Ballen- und Zehenkipp bei Beinphase q."""
        q %= 1.0
        if q < boden:
            u = q / boden
            kipp = 0.55 * (max(0, u - 0.55) / 0.45) ** 2
            return np.array((-s + 2 * s * u, 0.035 * kipp, kipp, 0.0))
        u = (q - boden) / (1 - boden)
        m = 0.7 * 2 * s * (1 - boden) / boden                        # schwingt mit dem Bodentempo aus und setzt mitlaufend auf
        weg = s * (1 - 6 * u * u + 4 * u ** 3) + m * (u * (1 - u) ** 2 + u * u * (u - 1))
        kipp = kurve(u, (0, 0.55), (0.35, 1.25 if vorn else 0.75), (0.8, 0.0), (1, 0.0))
        return np.array((weg, hub * math.sin(math.pi * u ** 0.8) ** 1.5 + 0.019 * (1 - u) ** 3, kipp, kurve(u, (0, 0), (0.35, 1.3 if vorn else 0.9), (0.85, -0.12), (1, 0))))

    for bk, o in vers.items():
        # über ein kurzes Stück der Phase mitteln: nimmt die Knicke beim Abheben und Aufsetzen
        weg, z, kipp, zeh[bk] = sum(g * pfote(p + o + d * 0.014, sv if bk[0] == "v" else sh, bk[0] == "v") for d, g in ((-2, 1 / 9), (-1, 2 / 9), (0, 3 / 9), (1, 2 / 9), (2, 1 / 9)))
        if T.get("fest"):                                         # lange Füße in der Hocke: starkes Kippen würde den Schenkel hochdrücken
            kipp, zeh[bk] = kipp * 0.25, zeh[bk] * 0.3
        pf[bk] = (weg * richtung[0], weg * richtung[1], z, kipp)
    w = T["wucht"]
    if art == "galopp":
        sp = 0.17 * math.sin(zwei * (p + 0.02))
        b = dict(off=(0, 0.03 * math.sin(zwei * p), 0.045 * math.cos(zwei * (p - 0.86)) - 0.03), nick=0.13 * math.sin(zwei * (p + 0.12)), sp=sp, sg=0.0, sr=0.02 * math.sin(zwei * p),
                 hals=(0.22 - sp * 1.1, 0, 0), kopf=(-0.18 - sp * 0.9 - 0.10 * math.sin(zwei * (p + 0.12)), 0, 0), ohr=(-0.0 + 0.5, 0.5),
                 rute=lambda i: (-0.10 + 0.16 * math.sin(zwei * (p - 0.10 * i)), 0.05 * math.sin(zwei * (p - 0.12 * i))))
    else:
        k = 2 if art == "trab" else 1
        seit = math.sin(zwei * (p + 0.1))
        b = dict(off=(0.014 * w * seit, 0, (0.016 if art == "trab" else 0.010) * math.cos(2 * zwei * p + 0.6) - 0.018), nick=0.02 * math.sin(2 * zwei * p), roll=0.045 * w * seit, gier=0.06 * w * math.cos(zwei * p),
                 sp=0.012 * math.sin(2 * zwei * p), sg=-0.055 * w * T.get("schlaengel", 1) * math.cos(zwei * p), sr=-0.03 * w * seit,
                 hals=(0.05 * w + 0.035 * math.sin(2 * zwei * p + 0.8), 0, 0.03 * math.sin(zwei * p)), kopf=(-0.04 - 0.03 * math.sin(2 * zwei * p + 0.4), 0.03 * seit, 0.02 * math.cos(zwei * p)),
                 ohr=(0.06 * math.sin(k * zwei * p), 0.06 * math.sin(k * zwei * p + 1)),
                 rute=lambda i: (0.03 * math.sin(2 * zwei * p - 0.7 * i), 0.11 * T.get("schlaengel", 1) * math.sin(zwei * p - 0.8 * i)))
    b.update(pfote=pf, zehen=zeh)
    return b


def sprung(p, weite, hoch, boden, richtung=(0, -1)):
    """Echter Sprung bei Phase p (0-1): landen und stauchen, stillsitzen, abstoßen, gestreckt fliegen. Das Spiel schiebt den Körper
    gleichmäßig, deshalb hängt er hier am Boden zurück und holt in der Luft auf. richtung: wohin es geht (x, y)."""
    am_boden = 0.16                                                  # Anteil der Weite, den der Rumpf über den stehenden Füßen macht
    flug = (1 - am_boden) / (1 - boden)

    def rumpf(q):
        """Weg des Rumpfs in der Welt; 0 = genau über den Füßen."""
        k, q = math.floor(q), q % 1.0
        if q < boden:
            u, m = q / boden, flug * boden
            return k + am_boden * (3 * u * u - 2 * u ** 3) + m * (u * (1 - u) ** 2 + u * u * (u - 1)) - am_boden / 2
        return k + am_boden / 2 + flug * (q - boden)

    def fuss(q, ab, auf, streck):
        """Fuß relativ zum Rumpf und Höhe: steht von auf-1 bis ab, sonst in der Luft."""
        q = q % 1.0
        if q >= auf:
            return 1 - rumpf(q), 0.0
        if q <= ab:
            return -rumpf(q), 0.0
        u = (q - ab) / (auf - ab)
        a, b = -rumpf(ab), 1 - rumpf(auf)
        return a + (b - a) * u * u * (3 - 2 * u) - streck / weite * math.sin(math.pi * u ** 0.6) ** 2, u

    luft = max(0.0, (p - boden) / (1 - boden))
    bogen_z = 4 * luft * (1 - luft) * hoch
    sitz = math.sin(math.pi * min(p / boden, 1.0)) if p < boden else 0.0
    steigt = kurve(p, (0, 0.55), (boden * 0.35, 0.0), (boden * 0.8, -0.15), (boden + 0.12 * (1 - boden), -1.0), (boden + 0.5 * (1 - boden), -0.2), (0.97, 0.55), (1, 0.55))   # + = Nase nach unten
    vor = sum(rumpf(i / 40) - i / 40 for i in range(40)) / 40
    y = (rumpf(p) - p - vor) * weite
    pf, zeh = {}, {}
    for bk in BEINE:
        vorn = bk[0] == "v"
        rel, u = fuss(p, boden * (0.72 if vorn else 1.0), 0.95 if vorn else 0.999, 0.06 if vorn else 0.10)   # klein: das Modell ist in der Hocke geformt, weites Strecken reißt an der Flanke
        z = bogen_z * (kurve(u, (0, 0.5), (0.4, 1.05), (1, 0.6)) if vorn else kurve(u, (0, 0.15), (0.35, 0.75), (0.8, 1.1), (1, 0.9)))
        if vorn and 0 < u < 1:
            z += 0.10 * math.sin(math.pi * u)
        w = y + rel * weite
        kipp = 0.0 if u in (0.0, 1.0) else (0.5 if vorn else 0.9) * math.sin(math.pi * u ** 0.6)
        pf[bk], zeh[bk] = (w * richtung[0], w * richtung[1], z, kipp), kipp * 0.4
    n = -richtung[1]                                                 # seitwärts ohne Nicken
    return dict(off=(y * richtung[0], y * richtung[1], bogen_z - 0.13 * sitz), nick=0.26 * steigt * n, sp=0.05 * sitz - 0.05 * luft * (1 - luft) * 4,
                hals=(-0.16 * steigt * n, 0, 0), kopf=(-0.14 * steigt * n, 0, 0), maul=0.02 + 0.05 * sitz, pfote=pf, zehen=zeh)


def alle_beine(dx=0, dy=0, dz=0, kipp=0):
    return {k: (dx, dy, dz, kipp) for k in BEINE}


def stehen(p):
    z = 2 * math.pi * p
    zuck = lambda a: math.exp(-((p - a) / 0.012) ** 2) - 0.6 * math.exp(-((p - a - 0.03) / 0.014) ** 2)
    blick = kurve(p, (0, 0), (0.18, 0), (0.26, 0.42), (0.44, 0.38), (0.52, -0.25), (0.70, -0.30), (0.82, 0), (1, 0))
    schnuppern = kurve(p, (0, 0), (0.50, 0), (0.58, 1), (0.72, 1), (0.84, 0), (1, 0))
    atem = math.sin(z * 2)
    return dict(off=(0.016 * math.sin(z), 0, 0.006 * atem - 0.006), roll=0.02 * math.sin(z), sp=0.014 * atem, sg=0.02 * math.sin(z), hals=(0.03 * atem + 0.22 * schnuppern, 0, blick * 0.45),
                kopf=(-0.02 * atem + 0.10 * schnuppern + 0.03 * schnuppern * math.sin(z * 14), 0.10 * blick, blick * 0.55), maul=0.03 + 0.03 * atem,
                ohr=(0.45 * zuck(0.12) + 0.35 * zuck(0.62), 0.4 * zuck(0.35) + 0.3 * zuck(0.64)),
                rute=lambda i: (0.03 * math.sin(z * 2 - i * 0.7), 0.16 * math.sin(z * 2 - i * 0.75)))


def biss(t):
    """Kopfstoß mit Zuschnappen, Treffer bei 0,45 s."""
    a = kurve(t, (0, 0), (0.30, 1), (0.38, 1), (0.47, 0), (1, 0))        # ducken
    v = kurve(t, (0.36, 0), (0.46, 1), (0.60, 0.8), (0.95, 0))           # vor
    w = T["wucht"]
    return dict(off=(0, 0.12 * a - 0.20 * v, -0.10 * a + 0.01 * v), nick=0.05 * a - 0.04 * v, sp=0.07 * a - 0.05 * v, hals=(-0.30 * a + 0.28 * v, 0, 0.10 * a), kopf=(0.10 * a - 0.10 * v, 0.25 * v, 0),
                maul=kurve(t, (0.12, 0), (0.36, 0.62), (0.44, 0.70), (0.485, 0.02), (1, 0)), ohr=(0.7 * max(a, v), 0.7 * max(a, v)), rute=lambda i: (-0.12 * a, 0.12 * math.sin(t * 9 - i)),
                pfote=dict(vl=(0, -0.20 * v / w, 0.10 * math.sin(math.pi * np.clip((t - 0.36) / 0.10, 0, 1)), 0), vr=(0, -0.06 * v, 0, 0), hl=(0, 0, 0, 0.35 * v), hr=(0, 0, 0, 0.35 * v)))


def prankenhieb(t):
    """Vorne hochgehen, dann schlägt die rechte Pranke schräg durch, Treffer bei 0,50 s."""
    a = kurve(t, (0, 0), (0.36, 1), (0.42, 1), (0.54, 0.12), (0.75, 0.05), (1.1, 0))
    s = kurve(t, (0.38, 0), (0.52, 1), (0.66, 1), (1.05, 0))
    return dict(off=(0, 0.10 * a - 0.08 * s, -0.05 * a), nick=-0.30 * a, sp=-0.10 * a + 0.03 * s, sg=-0.10 * a + 0.12 * s, sr=0.06 * a, hals=(0.22 * a, 0, 0.05), kopf=(0.18 * a, 0, 0.12 * s),
                maul=kurve(t, (0.1, 0), (0.4, 0.5), (0.7, 0.35), (1.0, 0)), ohr=(0.7 * a, 0.7 * a), schulter=-0.15 * a, rute=lambda i: (0.10 * a, 0.1 * s),
                pfote=dict(vr=(-0.12 * a + 0.22 * s, -0.12 * a - 0.24 * s, 0.62 * a + 0.12 * math.sin(math.pi * s), 0.9 * a - 0.3 * s), vl=(0, -0.05 * a, 0.30 * a, 0.7 * a), hl=(0, 0, 0, 0), hr=(0, 0, 0, 0)))


def treffer(t, x, y):
    """Gestauchter Ruck weg vom Treffer; (x, y) = Richtung der Wucht."""
    k = kurve(t, (0, 0), (0.07, 1), (0.16, 0.8), (0.42, -0.12), (0.62, 0))
    return dict(off=(0.13 * x * k, 0.13 * y * k, -0.06 * abs(k)), roll=0.16 * x * k, nick=0.06 * y * k, sg=0.12 * x * k, sp=0.08 * abs(k), hals=(-0.25 * y * k + 0.05 * k, 0, 0.35 * x * k), kopf=(0.18 * abs(k), 0.25 * x * k, 0.2 * x * k),
                maul=0.35 * abs(k), ohr=(0.8 * abs(k), 0.8 * abs(k)), rute=lambda i: (-0.15 * abs(k), -0.15 * x * k))


def benommen(p):
    z = 2 * math.pi * p
    return dict(off=(0.03 * math.sin(z), 0, -0.10 + 0.01 * math.sin(2 * z)), roll=0.06 * math.sin(z), nick=0.05, sp=0.05, hals=(0.42 + 0.05 * math.sin(2 * z), 0, 0.12 * math.sin(z + 0.7)), kopf=(0.12, 0.18 * math.sin(z + 1.2), 0.15 * math.sin(z + 1.0)),
                maul=0.22, ohr=(0.8, 0.8), rute=lambda i: (-0.12, 0.05 * math.sin(z - i)), pfote=dict(vl=(0.05, -0.04, 0, 0), vr=(-0.05, -0.02, 0, 0), hl=(0.03, 0, 0, 0), hr=(-0.03, 0, 0, 0)))


def luft(p):
    z = 2 * math.pi * p
    return dict(off=(0, 0, 0.02 * math.sin(z)), nick=-0.05, sp=-0.05, hals=(-0.1, 0, 0), kopf=(0.1, 0, 0), ohr=(0.5, 0.5), rute=lambda i: (-0.08, 0.12 * math.sin(z - i)), maul=0.12,
                pfote=dict(vl=(0.02, -0.16 + 0.03 * math.sin(z), 0.10, 0.4), vr=(-0.02, -0.10 + 0.03 * math.cos(z), 0.14, 0.5), hl=(0.02, 0.18, 0.08, 0.6), hr=(-0.02, 0.13 + 0.02 * math.sin(z), 0.11, 0.6)))


def aufstehen(t):
    """Liegt auf der Seite, rollt auf den Bauch, stemmt sich erst vorn, dann hinten hoch und schüttelt sich."""
    lieg = kurve(t, (0, 1), (0.40, 0), (2, 0))
    tief = kurve(t, (0, 1), (0.42, 0.9), (0.95, 0), (2, 0))
    vorn = kurve(t, (0.35, 0), (0.62, 1), (0.95, 0))
    sch = math.sin(t * 38) * kurve(t, (0.95, 0), (1.08, 1), (1.35, 0))
    hoch = r[0][2]
    return dict(off=(0, 0, -hoch * 0.62 * tief), roll=1.25 * lieg + 0.12 * sch, nick=-0.22 * vorn, sr=-0.10 * lieg - 0.10 * sch, hals=(0.25 * tief, 0, 0.2 * lieg), kopf=(0.1 * tief, 0.35 * sch, 0), ohr=(0.6 * tief + 0.5 * sch, 0.6 * tief - 0.5 * sch),
                rute=lambda i: (-0.05 * tief, 0.15 * sch), pfote=dict(vl=(0.10 * lieg, -0.18 * tief, 0.30 * lieg, 0.9 * tief), vr=(0.25 * lieg, -0.18 * tief, 0.05 * lieg, 0.9 * tief), hl=(0.10 * lieg, -0.12 * tief, 0.28 * lieg, -0.3 * tief), hr=(0.25 * lieg, -0.12 * tief, 0.05 * lieg, -0.3 * tief)))


# ---------------------------------------------------------------- Schlange
GLIED = 0.17 + 0.31 * (np.arange(len(RUTE)) + 0.5)                # Weg vom Becken bis zur Mitte jedes Glieds


def natter(p, welle, ausschlag, rueck=False):
    """Jeder Punkt des Leibs folgt genau der Spur des Kopfs, deshalb rutscht nichts zur Seite."""
    p = 1 - p if rueck else p
    q = 2 * math.pi / welle
    kurs = lambda u: ausschlag * np.sin(q * u)
    u = np.linspace(0, welle, 241)
    schritt = welle / 240
    x, y = (np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2) * schritt]) for f in (np.sin(kurs(u)), np.cos(kurs(u))))
    w = p * welle
    k0, k = float(kurs(w)), kurs(w - GLIED)
    zug = np.diff(np.concatenate([[k0], k]))
    return dict(off=(np.interp(w, u, x) - x.mean(), -(np.interp(w, u, y) - y[-1] * p), 0), gier=k0, sg=-0.30 * k0, sp=0.03, hals=(0.03, 0, -0.25 * k0),
                kopf=(-0.09 + 0.02 * math.sin(4 * math.pi * p), 0, -0.15 * k0), ohr=(0.05 * math.sin(4 * math.pi * p),) * 2, rute=lambda i: (0, float(zug[i])))


def ruhelage(i, phase=0.0, mass=1.0):
    """Der Leib liegt in weichen Bögen, nie gerade wie ein Stock."""
    kurs = lambda s: 0.62 * mass * math.sin(2 * math.pi * s / 1.9 + phase) - 0.62 * mass * math.sin(phase)
    return kurs(GLIED[i]) - (kurs(GLIED[i - 1]) if i else 0)


def schlange(b, mass=1.0, phase=0.0):
    """Zustand auf die Schlange übertragen: Leib bleibt am Boden und in Bögen."""
    b["off"] = (*b.get("off", (0, 0, 0))[:2], 0)
    b.pop("nick", 0)
    alt_ = b.get("rute", lambda i: (0, 0))
    b["roll"] = b.get("roll", 0) * 0.4
    b["rute"] = lambda i: (0, ruhelage(i, phase, mass) + 0.35 * alt_(i)[1])
    b.pop("pfote", None)
    return b


def natter_stehen(p):
    z = 2 * math.pi * p
    blick = kurve(p, (0, 0), (0.18, 0), (0.28, 0.4), (0.44, 0.36), (0.54, -0.3), (0.70, -0.32), (0.84, 0), (1, 0))
    zisch = kurve(p, (0.44, 0), (0.48, 1), (0.53, 0), (1, 0)) + kurve(p, (0.80, 0), (0.84, 1), (0.89, 0), (1, 0))
    return schlange(dict(off=(0.03 * math.sin(z), 0, 0), sp=0.05 * math.sin(2 * z), sg=0.10 * math.sin(z), hals=(0.06 * math.sin(2 * z - 0.8), 0, 0.3 * blick), kopf=(-0.14 * math.sin(2 * z - 0.4) - 0.08 * zisch, 0.08 * blick, 0.5 * blick),
                         maul=0.22 * zisch, ohr=(0.06 * math.sin(2 * z) + 0.3 * zisch,) * 2), phase=0.28 * math.sin(z))


def natter_biss(t):
    """Hals weit zurück, dann schnellt der Kopf vor, Treffer bei 0,45 s."""
    a = kurve(t, (0, 0), (0.28, 1), (0.36, 1), (0.45, 0), (1, 0))
    v = kurve(t, (0.36, 0), (0.45, 1), (0.56, 0.9), (1.0, 0))
    return schlange(dict(off=(0, 0.14 * a - 0.38 * v, 0), sp=-0.22 * a + 0.42 * v, hals=(-0.30 * a + 0.30 * v, 0, 0), kopf=(0.62 * a - 1.05 * v, 0, 0), maul=kurve(t, (0.10, 0), (0.34, 0.75), (0.43, 0.95), (0.49, 0.05), (1, 0)),
                         ohr=(0.45 * max(a, v),) * 2), mass=1 + 0.25 * a - 0.40 * v)


def natter_hieb(t):
    """Bäumt sich auf, spreizt den Kragen und schlägt den Hals quer durch, Treffer bei 0,50 s."""
    a = kurve(t, (0, 0), (0.34, 1), (0.42, 1), (0.54, 0), (1.1, 0))
    s = kurve(t, (0.40, 0), (0.52, 1), (0.66, 0.9), (1.1, 0))
    return schlange(dict(off=(0.10 * a - 0.12 * s, -0.16 * s, 0), sp=-0.10 * a + 0.30 * s, sg=0.35 * a - 0.35 * s, sr=0.14 * a - 0.22 * s, hals=(-0.15 * a + 0.2 * s, 0, 0.2 * a - 0.3 * s), kopf=(0.3 * a - 0.65 * s, 0, -0.6 * a + 0.5 * s),
                         maul=kurve(t, (0.1, 0), (0.34, 0.8), (0.60, 0.6), (1.0, 0)), ohr=(0.5 * max(a, s),) * 2), phase=0.5 * a - 0.5 * s)


def natter_benommen(p):
    z = 2 * math.pi * p
    return schlange(dict(sp=0.22 + 0.05 * math.sin(z), sr=0.14 * math.sin(z), hals=(0.30, 0.12 * math.sin(z - 0.6), 0.2 * math.sin(z - 0.4)), kopf=(-0.25 + 0.08 * math.sin(2 * z), 0.25 * math.sin(z - 1), 0.2 * math.sin(z - 0.8)), maul=0.2, ohr=(-0.3, -0.3)),
                    phase=0.1 * math.sin(z))


def natter_luft(p):
    z = 2 * math.pi * p
    return schlange(dict(sp=-0.1, hals=(-0.1, 0, 0), kopf=(0.25, 0, 0), maul=0.3, ohr=(0.4, 0.4)), mass=1.2, phase=z)


def natter_auf(t):
    """Liegt flach mit dem Hals am Boden, windet sich und richtet sich auf."""
    l = kurve(t, (0, 1), (0.25, 0.95), (0.95, 0), (2, 0))
    s = math.sin(t * 9) * kurve(t, (0, 0), (0.3, 1), (1.3, 0))
    return schlange(dict(off=(0.05 * s, 0, 0), sp=0.48 * l, sg=0.12 * s, hals=(0.40 * l, 0, 0.12 * s), kopf=(-1.22 * l, 0.5 * l, 0.15 * s), maul=0.1 * l, ohr=(-0.35 * l,) * 2), phase=0.6 * s)


def natter_bewegungen():
    (_, ws, aus, _, ts), (_, wl, al, _, tl) = T["gang"]["schritt"], T["gang"]["lauf"]
    getroffen = lambda x, y: lambda t: schlange(treffer(t, x, y))
    alle = {
        "Stehen": (150, True, natter_stehen), "Gehen": (ts, True, lambda p: natter(p, ws, aus)), "Rennen": (tl, True, lambda p: natter(p, wl, al)),
        "Rueckwaerts": (ts + 8, True, lambda p: natter(p, ws, aus, True)), "Links": (ts + 4, True, lambda p: natter(p, 1.2, 0.9)), "Rechts": (ts + 4, True, lambda p: natter(p, 1.2, -0.9)),
        "Luft": (30, True, natter_luft), "Benommen": (60, True, natter_benommen), "Aufstehen": (45, False, natter_auf), "Biss": (32, False, natter_biss), "Hieb": (36, False, natter_hieb),
        "TrefferVorn": (20, False, getroffen(0, 1)), "TrefferHinten": (20, False, getroffen(0, -1)), "TrefferLinks": (20, False, getroffen(-1, 0.2)), "TrefferRechts": (20, False, getroffen(1, 0.2)),
    }
    return {k: (n * RATE // 30, s, f) for k, (n, s, f) in alle.items()}


def bewegungen():
    (gs, sv, sh, hub, ts), (gl, lv, lh, lhub, tl) = T["gang"]["schritt"], T["gang"]["lauf"]
    if gs == "sprung":
        gehen, rennen = lambda p: sprung(p, sv, sh, hub), lambda p: sprung(p, lv, lh, lhub)
        zurueck, links, rechts = (lambda p, r=r: sprung(p, sv * 0.6, sh * 0.7, hub, r) for r in ((0, 1), (1, 0), (-1, 0)))
    else:
        lauf = lambda *a, **k: (lambda p: laufen(p, *a, **k))
        quer = 0.45 * sv
        gehen, rennen, zurueck = lauf(gs, sv, sh, hub), lauf(gl, lv, lh, lhub), lauf(gs, sv * 0.7, sh * 0.7, hub * 0.8, rueck=True)
        links, rechts = lauf(gs, quer, quer, hub * 0.8, richtung=(-1, 0)), lauf(gs, quer, quer, hub * 0.8, richtung=(1, 0))
    alle = {  # Name: (Bilder bei 30 je Sekunde, Schleife, Funktion; Schleifen bekommen die Phase, die anderen Sekunden)
        "Stehen": (150, True, stehen), "Gehen": (ts, True, gehen), "Rennen": (tl, True, rennen),
        "Rueckwaerts": (ts + 6, True, zurueck), "Links": (ts + 4, True, links), "Rechts": (ts + 4, True, rechts),
        "Luft": (30, True, luft), "Benommen": (60, True, benommen), "Aufstehen": (45, False, aufstehen), "Biss": (32, False, biss), "Hieb": (36, False, prankenhieb),
        "TrefferVorn": (20, False, lambda t: treffer(t, 0, 1)), "TrefferHinten": (20, False, lambda t: treffer(t, 0, -1)),
        "TrefferLinks": (20, False, lambda t: treffer(t, -1, 0.2)), "TrefferRechts": (20, False, lambda t: treffer(t, 1, 0.2)),
    }
    return {k: (n * RATE // 30, s, f) for k, (n, s, f) in alle.items()}


def setze_pose(b, bild):
    lokal, off = pose(b)
    for k, d in lokal.items():
        pb = arm.pose.bones[k]
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Matrix(ACHSE[k].T @ d @ ACHSE[k]).to_quaternion()
        pb.keyframe_insert("rotation_quaternion", frame=bild)
    pb = arm.pose.bones["pelvis"]
    pb.location = Vector(ACHSE["pelvis"].T @ off) * 100
    pb.keyframe_insert("location", frame=bild)


def spiele(name):
    bilder, schleife, fn = BEW[name]
    if arm.animation_data:
        arm.animation_data_clear()
    for i in range(bilder + 1):
        setze_pose(fn(i / bilder) if schleife else fn(i / RATE), i)
    s = bpy.context.scene
    s.frame_start, s.frame_end, s.render.fps = 0, bilder, RATE
    return bilder


NATTER = T["gang"]["lauf"][0] == "natter"
BEW = natter_bewegungen() if NATTER else bewegungen()
ZIEL.mkdir(exist_ok=True)
sicht = None
if "netz" in WAS or "bild" in WAS:
    sicht = netz()
    if "netz" in WAS:
        ausgeben("SK_" + NAME, sicht)
if "bewegung" in WAS:
    for n in BEW:
        spiele(n)
        ausgeben("A_%s_%s" % (NAME, n), bewegung=True)
    # Tempo in cm/s, bei dem die Pfoten nicht rutschen
    tempo = {}
    for k, n in (("schritt", "Gehen"), ("lauf", "Rennen")):
        art, a, b, _, bilder = T["gang"][k]
        if art == "sprung":
            tempo[n] = round(a * 100 * T["groesse"] / (bilder / 30))
            continue
        if NATTER:                                               # Weg je Welle = Wellenlänge x mittlerer Vortrieb
            tempo[n] = round(a * np.cos(b * np.sin(np.linspace(0, 2 * math.pi, 240, endpoint=False))).mean() * 100 * T["groesse"] / (bilder / 30))
            continue
        tempo[n] = round(2 * (a + b) / 2 * 100 * T["groesse"] / (GANG[art][1] * bilder / 30))
    (ZIEL / (NAME + ".json")).write_text(json.dumps(tempo))
    print("TIER Bewegungen", len(BEW), tempo)
if "bild" in WAS:
    koerper.hide_render = True
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else s.render.engine
    s.render.engine, s.cycles.samples = "CYCLES", 24
    try:
        bpy.context.preferences.addons["cycles"].preferences.compute_device_type = "OPTIX"
        bpy.context.preferences.addons["cycles"].preferences.get_devices()
        for d in bpy.context.preferences.addons["cycles"].preferences.devices:
            d.use = True
        s.cycles.device = "GPU"
    except Exception as e:
        print("TIER ohne Grafikkarte", e)
    s.view_settings.view_transform = "AgX"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.36, 0.42, 1)
    for i, m in enumerate(sicht.data.materials):
        m.use_nodes = True
        nt = m.node_tree
        a = nt.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Col"
        p = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
        nt.links.new(a.outputs[0], p.inputs["Base Color"])
        p.inputs["Roughness"].default_value = (0.6, 0.6, 0.06)[i]
    for e, dr in ((4.0, (0.9, 0.15, 0.9)), (1.5, (1.1, 0, -2.4))):
        l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
        l.data.energy, l.data.angle, l.rotation_euler = e, 0.1, dr
        s.collection.objects.link(l)
    bpy.ops.mesh.primitive_plane_add(size=300)
    boden = bpy.data.materials.new("b")
    boden.use_nodes = True
    next(x for x in boden.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.12, 0.11, 0.10, 1)
    bpy.context.object.data.materials.append(boden)
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    s.camera = c
    s.render.image_settings.file_format = "JPEG"

    def knips(datei, von, nach, mm, gross=(960, 640)):
        c.location, c.data.lens = von, mm
        c.rotation_euler = (Vector(nach) - Vector(von)).to_track_quat("-Z", "Y").to_euler()
        s.render.resolution_x, s.render.resolution_y = gross
        s.render.filepath = str(ZIEL / "bild" / datei)
        bpy.ops.render.render(write_still=True)

    y, z = T["rumpf"][-1][1:]
    knips("0_ganz.jpg", (3.4, -3.4, 1.5), (0, 0, 0.70), 58, (1440, 960))
    knips("1_kopf.jpg", (1.25, y - 1.45, z + 0.10), (0, y - 0.18, z - 0.03), 50 if T.get("fest") else 85, (1440, 960))
    k = 2
    for n, zeiten in (("Gehen", (0, .25, .5, .75)), ("Rennen", (0, .25, .5, .75)), ("Biss", (.3, .47)), ("Hieb", (.38, .52)), ("Aufstehen", (0, .5)), ("Benommen", (.2,)), ("TrefferLinks", (.08,)), ("Luft", (0,)), ("Stehen", (.3,))):
        bilder = spiele(n)
        for t in zeiten:
            s.frame_set(round(t * bilder) if BEW[n][1] else round(t * RATE))
            knips("%d_%s.jpg" % (k, n), (5.2, -0.9, 1.3), (0, 0, 0.72), 62, (600, 400))
            k += 1
    spiele("Biss")
    s.frame_set(26)
    knips("%d_Maul.jpg" % k, (1.3, y - 1.9, z), (0, y - 0.15, z - 0.12), 75, (960, 640))
print("TIER fertig", NAME)
