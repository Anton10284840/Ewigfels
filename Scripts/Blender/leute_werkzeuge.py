"""
Handwerkszeug der Leute (docs/BEWEGUNGEN_LEUTE.md): SM_Hand_<Name>, Ursprung am Handgelenk, Achsen wie der Knochen hand_r (Notizbuch: hand_l).
  python Scripts/Tools/leute_posen.py                     # schreibt die Lage der Hand nach Saved/Treffer/griff.json
  blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/leute_werkzeuge.py -- <Projekt>/Saved [Name,Name]
Gebaut wird in Metern mit der Faust im Ursprung: x = Finger nach vorn, y = wohin die Handfläche zeigt, z = am Griff entlang zum Daumen.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ZIEL, *NUR = sys.argv[sys.argv.index("--") + 1:]
import bpy  # noqa: E402
import prolog_bauteile as pb  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from prolog_bauteile import Teil, rng  # noqa: E402

T2 = 2 * math.pi
QUER = Matrix.Rotation(math.pi / 2, 3, "Y")          # Drehteil liegt entlang x


def stab(t, a, b, r, mat="Holz", krumm=0.004):
    a, b = Vector(a), Vector(b)
    n = max(3, int((b - a).length / 0.05))
    s = rng.random() * 50
    t.rohr([a + (b - a) * i / n + Vector((pb.rausch((i * .4, s, 0)), pb.rausch((0, s, i * .4)), 0)) * krumm for i in range(n + 1)], r, mat, 12)


def buegel(t, breite, hoch, r, achse="z"):
    """Henkel: läuft durch die Faust, die Last hängt in x-Richtung (Finger nach unten) oder y (Handfläche nach unten)."""
    p = [(breite * math.cos(math.pi * i / 16), hoch * (1 - math.sin(math.pi * i / 16))) for i in range(17)]
    t.rohr([(h, 0, q) if achse == "x" else (0, h, q) for q, h in p], r, "Eisen", 8)


def besen():
    t = Teil()
    stab(t, (0, 0, .22), (0, 0, -.98), .013)
    for i in range(150):
        q, s = rng.random() * T2, math.sqrt(rng.random())
        c, d = math.cos(q) * s, math.sin(q) * s
        l = rng.uniform(.36, .42)
        t.rohr([(c * .02, d * .02, -.88), (c * .034, d * .03, -1.0), (c * .075 + rng.uniform(-.01, .01), d * .055, -.94 - l)], .0022, "Holz", 5, .0011, farbe=pb.ton(rng.uniform(.55, .9)))
    for z in (-.93, -.99):
        t.rohr([(math.cos(T2 * i / 20) * .036, math.sin(T2 * i / 20) * .033, z + .004 * math.sin(i)) for i in range(41)], .0035, "Seil", 6)
    return t


def offenes_buch(t, breite, hoehe, einband):
    """Aufgeschlagen auf der Hand: Rücken entlang x, Seiten wölben sich nach links und rechts (z), oben = y."""
    for s in (-1, 1):
        t.bohle((-hoehe / 2, .004, s * breite / 2), (hoehe / 2, .004, s * breite / 2), breite, .005, einband, oben=Vector((0, 1, 0)), r=.002, wetter=.3)
        for lage, hoch in ((0, .022), (1, .0255), (2, .028)):
            p = [[(x, .008 + hoch * (math.sin(min(1, i / 5) * math.pi / 2) * (1 - .55 * (i / 12) ** 2)), s * i / 12 * (breite - .008 - lage * .003)) for i in range(13)] for x in (-hoehe / 2 + .006, hoehe / 2 - .006)]
            t.gitter(p if s > 0 else p[::-1], "Papier")
        rand = [[(x, y, s * z) for x, y, z in ((e, .008, .004), (e, .008 + .022, .03), (e, .008 + .016, breite - .012), (e, .008, breite - .01))] for e in (-hoehe / 2 + .006, hoehe / 2 - .006)]
        for i, r in enumerate(rand):
            t.netz(r, [[0, 1, 2, 3] if (i == 0) == (s > 0) else [3, 2, 1, 0]], [[(0, 0), (.02, 0), (.02, .1), (0, .1)]], "Papier")


def verschoben(o, *d):
    return Teil().dazu(o, Matrix.Translation(d))


def buch():
    t = Teil()
    offenes_buch(t, .155, .23, "LederRot")
    return verschoben(t, .02, .012, -.085)


def notizbuch():
    t = Teil()
    offenes_buch(t, .11, .17, "LederBraun")
    return verschoben(t, .02, .012, -.03)


def eimer():
    t = Teil()
    buegel(t, .14, .16, .0045, "x")
    kipp = Matrix.Rotation(math.pi / 2, 3, "Y")     # Drehteil-z zeigt nach +x (unten)
    t.dreh([(.142, .15), (.146, .16), (.118, .42), (.108, .43), (0, .43), (0, .415), (.106, .413), (.132, .165), (.142, .15)], (0, 0, 0), "Holz", 40, kipp, eier=.02)
    for h, r in ((.2, .141), (.36, .1275)):
        t.dreh([(r, h - .012), (r + .003, h - .012), (r + .001, h + .012), (r - .002, h + .012)], (0, 0, 0), "Eisen", 40, kipp)
    return t


def giesskanne():
    t = Teil()
    kipp = Matrix.Rotation(math.pi / 2, 3, "Y")
    t.rohr([(.09, 0, -.09), (.02, 0, -.085), (0, 0, -.04), (0, 0, .04), (.02, 0, .085), (.09, 0, .09)], .008, "Kupfer", 10)
    t.dreh([(0, .085), (.06, .085), (.085, .095), (.095, .11), (.1, .27), (.095, .285), (0, .285)], (0, 0, 0), "Kupfer", 36, kipp)
    t.rohr([(.25, 0, .09), (.2, 0, .17), (.12, 0, .25), (.07, 0, .3)], .016, "Kupfer", 14, .01)
    v = Vector((-.55, 0, .83)).normalized()
    t.dreh([(.01, 0), (.012, .01), (.034, .045), (.03, .052), (0, .055)], (.075, 0, .295), "Kupfer", 20, v.to_track_quat("Z", "Y").to_matrix())
    return t


def handlaterne():
    t, o = Teil(), Teil()
    pb.laterne_kopf(o)
    pb.kerze(o, 0, 0, .03, .12, .02)
    unten = Matrix(((0, 1, 0, 0), (0, 0, -1, .4), (-1, 0, 0, 0), (0, 0, 0, 1)))    # Laterne-z zeigt nach -y (Handfläche nach unten = Last in +y)
    return t.dazu(o, unten @ Matrix.Scale(.82, 4))


def hammer():
    t = Teil()
    stab(t, (0, 0, -.1), (0, 0, .2), .0125, krumm=.001)
    t.quader(-.035, .06, -.016, .016, .185, .222, "Eisen", r=.004)
    t.dreh([(0, 0), (.02, 0), (.022, .006), (.017, .014), (.014, .03)], (.075, 0, .2035), "Eisen", 20, Matrix.Rotation(-math.pi / 2, 3, "Y"))
    return t


def kochloeffel():
    t = Teil()
    stab(t, (0, 0, .1), (0, 0, -.17), .007, krumm=.001)
    p = []
    for j in range(9):
        w = math.pi * j / 8
        p.append([(.026 * math.sin(w) * math.cos(T2 * i / 20), .007 * math.sin(w) * math.sin(T2 * i / 20) + .006 * math.sin(w), -.21 + .045 * math.cos(w)) for i in range(20)])
    t.gitter(p, "Holz", zu=True)
    return t


def lappen():
    t = Teil()
    s = rng.random() * 40
    p = [[(x * .012 - .09 + .012 * pb.rausch((y * .3, x * .1, s)), .004 + .02 * abs(pb.rausch((x * .16, y * .16, s))) + (.004 if abs(x - 8) + abs(y - 8) > 11 else -.0), y * .013 - .105) for x in range(17)] for y in range(17)]
    t.gitter(p, "StoffSilberquell")
    t.gitter([[(a, b - .003, c) for a, b, c in r] for r in p][::-1], "StoffSilberquell")
    return t


def nadel():
    t = Teil()
    t.rohr([(.05, .015, .02), (.115, .02, .025)], .0011, "Eisen", 6, .0004)
    t.rohr([(.05, .015, .02), (.02, .04, -.03), (.03, .06, -.1), (.06, .05, -.16)], .0009, "StoffAschenhain", 5)
    return t


def flasche():
    t = Teil()
    t.dreh([(0, -.075), (.034, -.075), (.04, -.068), (.041, .03), (.036, .055), (.016, .08), (.014, .115), (.019, .118), (.019, .128), (.013, .13)], mat="BuntTuerkis", segs=28)
    t.dreh([(.0125, .112), (.0135, .132), (.012, .15), (0, .152)], mat="Holz", segs=16)
    t.dreh([(.0415, -.045), (.0422, -.045), (.0422, .012), (.0415, .012)], mat="Papier", segs=28)
    return t


def schere():
    t = Teil()
    for s in (-1, 1):
        t.rohr([(.0 + .022 * math.cos(T2 * i / 18), 0, s * .026 + .02 * math.sin(T2 * i / 18)) for i in range(19)], .0038, "Eisen", 8)
        t.bohle((.02, s * .0015, s * .014), (.075, s * .0015, 0), .008, .003, "Eisen", oben=Vector((0, 1, 0)), r=.001)
        t.netz([(.07, s * .0016, s * .006), (.07, s * .0016, -s * .007), (.19, s * .0016, -s * .012), (.13, s * .0016, -s * .002)], [[0, 1, 2, 3], [3, 2, 1, 0]], [[(0, 0), (.1, 0), (.1, .1), (0, .1)]] * 2, "Eisen")
    t.dreh([(0, -.004), (.005, -.003), (.005, .003), (0, .004)], (.075, 0, 0), "Eisen", 12, Matrix.Rotation(math.pi / 2, 3, "X"))
    return t


def schnitzmesser():
    t = Teil()
    t.dreh([(0, -.055), (.011, -.052), (.0135, -.02), (.0115, .02), (.013, .045), (.009, .052), (0, .053)], mat="Holz", segs=16)
    q = [(-.007, .05), (.007, .05), (.007, .1), (-.004, .135), (-.007, .11)]
    for s in (-1, 1):
        t.netz([(x, s * (.0014 if x < 0 else .0003), z) for x, z in q], [[0, 1, 2, 3, 4][::s]], [[(x, z) for x, z in q][::s]], "Eisen")
    return t


def teekanne():
    t = Teil()
    m = Vector((.1, 0, 0))
    t.rohr([(.06, 0, -.05), (.01, 0, -.05), (-.005, 0, -.02), (-.003, 0, .025), (.02, 0, .045), (.055, 0, .035)], .007, "Kupfer", 10)
    t.dreh([(0, -.075), (.045, -.075), (.05, -.07), (.075, -.035), (.08, 0), (.068, .035), (.045, .055), (.04, .06), (.042, .064), (.03, .078), (.01, .085), (.006, .092), (.011, .1), (0, .106)], m, "Kupfer", 36)
    t.rohr([m + Vector(p) for p in ((.06, 0, -.03), (.1, 0, -.01), (.115, 0, .03), (.14, 0, .06))], .016, "Kupfer", 12, .008)
    return t


def ruder():
    t = Teil()
    stab(t, (0, 0, .42), (0, 0, -1.35), .017, krumm=.006)
    prof = [(-1.25, .02, .017), (-1.35, .045, .014), (-1.5, .075, .011), (-1.8, .085, .008), (-1.9, .075, .007), (-1.93, .03, .005)]
    t.gitter([[(b * math.cos(T2 * i / 20), d * math.sin(T2 * i / 20), z) for i in range(20)] for z, b, d in prof], "Holz", zu=True)
    return t


def zettel():
    t = Teil()
    p = [[(x * .02 - .02, .012 + .008 * math.sin(x * .5) * (x / 10) ** 2, y * .02 - .07) for x in range(10)] for y in range(8)]
    t.gitter(p, "Papier")
    t.gitter([[(a, b - .0008, c) for a, b, c in r] for r in p][::-1], "Papier")
    return t


BAU = {"Besen": besen, "Buch": buch, "Eimer": eimer, "Flasche": flasche, "Giesskanne": giesskanne, "Hammer": hammer, "Handlaterne": handlaterne, "Kochloeffel": kochloeffel, "Lappen": lappen,
       "Nadel": nadel, "Notizbuch": notizbuch, "Ruder": ruder, "Schere": schere, "Schnitzmesser": schnitzmesser, "Teekanne": teekanne, "Zettel": zettel}

GRIFF = json.load(open(os.path.join(ZIEL, "Treffer", "griff.json")))


def an_die_hand(name):
    g = GRIFF["l" if name == "Notizbuch" else "r"]
    f, n, s, mitte = (Vector(q) for q in (*g["achsen"], g["mitte"]))     # im Knochen, cm
    m = Matrix.Identity(4)
    for i, q in enumerate((f, n, -s)):
        for z in range(3):
            m[z][i] = q[z] * (-1 if z == 1 else 1)                       # Unreal spiegelt y
    m.translation = Vector((mitte.x, -mitte.y, mitte.z)) / 100
    assert m.determinant() > .99
    return m


def main():
    ordner = os.path.join(ZIEL, "Werkzeuge")
    os.makedirs(ordner, exist_ok=True)
    fertig = []
    for name, bau in BAU.items():
        if NUR and name not in NUR[0].split(","):
            continue
        rng.seed(name)
        teil = bau()
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        fertig.append((name, teil))
        ob = Teil().dazu(teil, an_die_hand(name)).objekt("SM_Hand_" + name)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(ordner, "SM_Hand_%s.fbx" % name), use_selection=True, use_mesh_modifiers=True, colors_type="LINEAR", prioritize_active_color=True, mesh_smooth_type="OFF",
                                 add_leaf_bones=False, bake_anim=False, axis_forward="-Y", axis_up="Z", apply_unit_scale=True)
        print("WERKZEUG %s: %d Flächen, %s" % (name, len(teil.f), teil.mats), flush=True)


main()
