"""Realistische Köpfe, Haare, Brauen und Bärte der Spielfigur aus den MetaHuman-Vorlagen, die mit Unreal kommen.

    cd <Ordner mit den Körper-FBX (uefn, gesicht, koerper …)>
    blender -b --factory-startup -P Scripts/Blender/figur_mh.py -- mh=<Saved/MH> [aus=<Ordner>] [nur=<id,id>]

Vorher im Editor: Scripts/Python/mh_ausgeben.py (schreibt Köpfe, Hautbilder und Haarkarten nach Saved/MH).
Alle MetaHuman-Köpfe haben dieselbe UV-Karte: darüber finden sich gleiche Stellen, und Haare, Hüte und Brillen
bekommen für jeden Kopf eine Form (Morph-Target mit der Id des Kopfs).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figur_kleidung as kl  # noqa: E402
from figur_basis import *  # noqa: F401,F403
from figur_kleidung import Schrank, stufe  # noqa: E402
from mathutils.kdtree import KDTree

GMAT = ("Haut", "Zaehne", "Traenen", "AugeL", "AugeR", "Augenschatten", "Wimpern", "Traenen2", "Knorpel")
HMAT = ("Haar", "Kappe")
KOEPFE = {"kopf_01": "Vivian", "kopf_02": "Celeste", "kopf_03": "Kelvin", "kopf_04": "Sunita", "kopf_05": "Mateo", "kopf_06": "Grace",
          "kopf_07": "Dominic", "kopf_08": "Sook-ja", "kopf_09": "Walter", "kopf_10": "Victor", "kopf_11": "Omari", "kopf_12": "Bruce",
          "kopf_13": "Ada", "kopf_14": "Aera", "kopf_15": "Orlando", "kopf_16": "Jelena"}
# Id -> Haarkarten, Kappe auf der Kopfhaut (Meter Abstand zum Haar, 0 = keine)
HAARE = {"haar_kurz": (["Hair_S_BrushCut"], .007), "haar_kurz_wirr": (["Hair_S_Messy"], .007), "haar_locken_kurz": (["Hair_S_Coil"], .007),
         "haar_locken_lang": (["Hair_M_BobCurly"], .007), "haar_afro": (["Hair_L_AfroCurly"], .007), "haar_zopf": (["Hair_S_LowPonytail"], .007),
         "haar_knoten": (["Hair_S_Updo"], .007), "haar_schulter": (["Hair_M_BobStraight"], .007), "haar_lang_glatt": (["Hair_L_Straight"], .007),
         "haar_seitenscheitel": (["Hair_S_SideSweptFringe"], .007), "haar_flechtkranz": (["Hair_S_UpdoBraids"], .007),
         "haar_zwei_zoepfe": (["Hair_S_UpdoBuns"], .007), "haar_rasiert_seite": (["Hair_M_FauxMohawk"], .007), "haar_dreadlocks": (["Hair_M_TwistedBraids"], .007),
         "haar_wild_lang": (["Hair_L_MessyClumps"], .007),
         "bart_flaum": (["Mustache_S_PencilThin"], 0), "bart_dreitage": (["Beard_S_Uneven", "Mustache_S_Uneven"], 0), "bart_kinn": (["Goatee_M_Pointed"], 0),
         "bart_voll_kurz": (["Beard_S_Full", "Mustache_S_Full"], 0), "bart_schnurr": (["Mustache_L_Full"], 0),
         "brauen_fein": (["Eyebrows_M_Thin"], 0), "brauen_mittel": (["Eyebrows_M_Natural"], 0), "brauen_buschig": (["Eyebrows_M_Thick"], 0),
         "brauen_gerade": (["Eyebrows_M_FlatThick"], 0), "brauen_geteilt": (["Eyebrows_M_Slit"], 0)}


def lies(pfad):
    """FBX -> (Armature oder None, Netz)."""
    vorher = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(pfad))
    neu = [o for o in bpy.data.objects if o not in vorher]
    netze = sorted((o for o in neu if o.type == "MESH"), key=lambda o: -len(o.data.vertices))
    return next((o for o in neu if o.type == "ARMATURE"), None), netze[0], neu


def weg(objekte):
    for o in objekte:
        bpy.data.objects.remove(o)


def baum(punkte):
    k = KDTree(len(punkte))
    for i, p in enumerate(punkte):
        k.insert(p, i)
    k.balance()
    return k


def haut(teil):
    """Hautpunkte mit ihrer Stelle auf der UV-Karte."""
    t, uv = teil.t[teil.m == 0].reshape(-1), teil.uv[teil.m == 0].reshape(-1, 2)
    nr, erste = np.unique(t, return_index=True)
    return nr, teil.v[nr], uv[erste]


def zuordnen(uv, teil):
    """Punkte der Haut von `teil` an den Stellen `uv` der gemeinsamen UV-Karte."""
    t, e = teil.t[teil.m == 0], teil.uv[teil.m == 0]
    flach = np.concatenate([e, np.zeros((len(e), 3, 1))], -1).reshape(-1, 3)
    b = BVHTree.FromPolygons(flach.tolist(), np.arange(len(flach)).reshape(-1, 3).tolist())
    aus = np.empty((len(uv), 3))
    for i, (u, v) in enumerate(uv):
        o, _, k, _ = b.find_nearest((u, v, 0))
        x, y, z = flach[k * 3:k * 3 + 3, :2]
        m = np.array([y - x, z - x]).T
        g = np.linalg.lstsq(m, np.array(o[:2]) - x, rcond=None)[0]
        p, q, r = teil.v[t[k]]
        aus[i] = p + (q - p) * g[0] + (r - p) * g[1]
    return aus


class Feld:
    """Verschiebung im Raum von einem Bezugskopf zu einem anderen, aus den Hautpunkten fortgesetzt."""
    def __init__(self, bezug, uv):
        self.p, self.uv, self.k = bezug, uv, baum(bezug)

    def nachbarn(self, q, n=14):
        f = [self.k.find_n(p, n) for p in q]
        i = np.array([[x[1] for x in z] for z in f])
        d = np.array([[x[2] for x in z] for z in f])
        w = 1 / (d ** 2 + 0.002 ** 2)
        return i, w / w.sum(1, keepdims=True), d[:, 0]

    @staticmethod
    def anwenden(q, delta, nb):
        return q + (delta[nb[0]] * nb[1][..., None]).sum(1)


def straehnenbild(karten, ordner, ziel):
    """Eine Textur je Frisur: R Deckung, G Strähne (Zufall), B Wurzel -> Spitze."""
    teile = []
    for k in karten:
        g = 2048
        a, b = (bpy.data.images.load(str(ordner / f"{k}_CardsAtlas_{x}.png")) for x in ("Attribute", "Tangent"))
        a.colorspace_settings.name = b.colorspace_settings.name = "Non-Color"
        a.scale(g, g)
        b.scale(g, g)
        p, q = (np.array(x.pixels[:]).reshape(g, g, 4) for x in (a, b))
        teile.append(np.stack([np.clip(p[..., 0] * 1.4, 0, 1), p[..., 2], q[..., 3], np.ones((g, g))], -1))
    z = teile[0] if len(teile) == 1 else np.concatenate([t[:, ::2] for t in teile], 1)
    i = bpy.data.images.new("T", z.shape[1], z.shape[0], alpha=False)
    i.colorspace_settings.name = "Non-Color"
    i.pixels = z.ravel()
    i.filepath_raw, i.file_format = str(ziel), "PNG"
    i.save()


class MH:
    def __init__(self, F, ordner):
        self.F, self.o = F, Path(ordner)
        self.kellan = haut(F.gesicht)
        self.auf = json.loads((self.o / "Haar" / "bindungen.json").read_text())
        self.muster = {}   # Köpfe, auf denen Epic die Haare gebaut hat
        self.feld_kellan = Feld(self.kellan[1], self.kellan[2])
        self.koepfe = {}

    def kopf(self, kid):
        if kid not in self.koepfe:
            arm, netz, neu = lies(self.o / f"{KOEPFE[kid].replace('-', '_')}_Head.fbx")
            x = self.F._teil(arm, netz)
            weg(neu)
            x = x.nur(maske_t=x.m < len(GMAT))
            nr, p, uv = haut(x)
            z = zuordnen(uv, self.F.gesicht)
            unten = 1 - stufe(p[:, 2], 1.415, 1.475)   # Halsansatz bleibt, dort sitzen Körper und Kragen
            x.v[nr] = p + (z - p) * unten[:, None]
            self.koepfe[kid] = x
        return self.koepfe[kid]

    def musterkopf(self, name):
        if name not in self.muster:
            arm, netz, neu = lies(self.o / "Haar" / f"{name}.fbx")
            x = self.F._teil(arm, netz, passen=False)
            weg(neu)
            self.muster[name] = x, Feld(*haut(x)[1:]), {}
        return self.muster[name]

    def delta(self, feld, kid):
        return zuordnen(feld.uv, self.F.gesicht if kid is None else self.kopf(kid)) - feld.p

    def haar(self, name):
        karten, kappe = HAARE[name]
        teile, namen = [], {self.auf[k] for k in karten}
        assert len(namen) == 1, namen
        muster, feld, deltas = self.musterkopf(namen.pop())
        for kid in (None, *KOEPFE):
            if kid not in deltas:
                deltas[kid] = self.delta(feld, kid)
        for nr, k in enumerate(karten):
            for datei in sorted((self.o / "Haar").glob(f"{k}_CardsMesh_Group?_LOD0.fbx")):
                arm, netz, neu = lies(datei)
                me = netz.data
                me.calc_loop_triangles()
                mw = np.array(netz.matrix_world)
                v = np.array([p.co for p in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
                t = np.array([x.vertices[:] for x in me.loop_triangles])
                uv = np.array([d.uv[:] for d in me.uv_layers[0].data])[np.array([x.loops[:] for x in me.loop_triangles])]
                if len(karten) > 1:   # zwei Karten (Bart und Schnurrbart) teilen sich eine Textur
                    uv = uv * (0.5, 1) + (0.5 * nr, 0)
                weg(neu)
                teile.append(Teil(v, t, np.zeros((len(v), len(self.F.knochen)), np.float32), np.zeros(len(t), int), uv))
        x = plus(*teile) if len(teile) > 1 else teile[0]
        if kappe:
            k = muster.nur(maske_t=muster.m == 0).verschweisst(1e-5)
            b = bpy.data.images.load(str(self.o / "Haar" / f"{karten[0]}_CardsAtlas_Tangent.png"))
            b.colorspace_settings.name = "Non-Color"
            g = b.size[0]
            ecke = np.clip((x.uv.reshape(-1, 2) * g).astype(int), 0, g - 1)
            tiefe = np.array(b.pixels[:]).reshape(g, g, 4)[ecke[:, 1], ecke[:, 0], 3]   # 0 = Wurzel, 1 = Spitze
            nah = baum(x.v[np.unique(x.t.reshape(-1)[tiefe < 0.12])])   # nur wo Haar wächst
            d = np.array([nah.find(p)[2] for p in k.v])
            k.v = k.v + k.normalen() * 0.0006
            ohr = np.isin(np.arange(len(k.v)), k.t[(np.abs(np.abs(k.uv[:, :, 0] - 0.5) - 0.36) < 0.05).all(1) & (np.abs(k.uv[:, :, 1] - 0.54) < 0.12).all(1)])
            s = np.clip(1.5 - d / kappe, 0, 1) * (k.v[:, 2] > k.v[:, 2].max() - 0.215) * ~ohr
            nr, _, uv = haut(k)
            s[nr] *= stufe(np.hypot((uv[:, 0] - 0.5) / 0.31, (uv[:, 1] - 0.54) / 0.29), 0.97, 1.05)   # Gesicht bleibt frei
            for _ in range(4):   # weicher Rand
                m = s[k.t].mean(1)
                s = np.minimum(s, np.bincount(k.t.ravel(), np.repeat(m, 3), len(s)) / np.bincount(k.t.ravel(), minlength=len(s)))
            k.uv = np.stack([s, np.zeros(len(s))], -1)[k.t]
            k = k.nur(maske_t=(s[k.t] > 0).any(1))
            k.m[:] = 1
            x = plus(x, k)
        else:   # Bart und Brauen einen Hauch vor die Haut, sonst verschluckt sie einzelne Härchen
            h = muster.nur(maske_t=muster.m == 0).verschweisst(1e-5)
            nah, no = baum(h.v), h.normalen()
            x.v = x.v + np.array([no[nah.find(p)[1]] for p in x.v]) * 0.0009
        nb = feld.nachbarn(x.v)
        formen = {kid: Feld.anwenden(x.v, deltas[kid], nb) for kid in KOEPFE}
        x.v = Feld.anwenden(x.v, deltas[None], nb)
        kopf, tief = self.F.nr["head"], stufe(-x.v[:, 2], -1.50, -1.40)   # langes Haar liegt unten auf Hals und Schultern
        x.w = np.zeros((len(x.v), len(self.F.knochen)), np.float32)
        x.w[:, kopf], x.w[:, self.F.nr["spine_05"]] = 1 - tief * .7, tief * .7
        return x, formen

    def zubehoer(self, x):
        """Hut, Brille, Maske: Form je Kopf."""
        nb = self.feld_kellan.nachbarn(x.v, 60)
        return {kid: Feld.anwenden(x.v, self.delta(self.feld_kellan, kid), nb) for kid in KOEPFE}


if __name__ == "__main__":
    arg = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[sys.argv.index("--") + 1:])
    F = kl.FIG = Figur()
    S = Schrank(F)
    M = MH(F, arg["mh"])
    if "aus" in arg:
        (Path(arg["aus"]) / "koepfe.json").write_text(json.dumps(KOEPFE))   # welches Hautbild: build_figur.py
    zub = [n for n in kl.STUECKE if n.startswith(("kopf_", "gesicht_"))]
    for n in arg["nur"].split(",") if arg.get("nur") else [*KOEPFE, *HAARE, *zub]:
        if n in KOEPFE:
            x, formen, name, dicke, mats = M.kopf(n), None, "SK_" + n.capitalize(), 0, GMAT
        elif n in HAARE:
            (x, formen), name, dicke, mats = M.haar(n), n, 0, HMAT
        else:
            (x, dicke), name, mats = getattr(S, n)(), "SK_" + n, kl.MATERIALIEN
            formen = M.zubehoer(x)
        assert np.isfinite(x.v).all()
        print("FIG", n, len(x.v), len(x.t), x.v.min(0).round(3), x.v.max(0).round(3), flush=True)
        if "aus" in arg:
            if n in HAARE:
                straehnenbild(HAARE[n][0], M.o / "Haar", Path(arg["aus"]) / f"T_{n}.png")
            F.schreiben(x, name, arg["aus"], dicke, mats, formen=formen)
