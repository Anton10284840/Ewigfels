"""
Baut das Dorf Kesselbrunn als eigene Karte /Game/Maps/L_Kesselbrunn.
  1. material  neue Oberflächen (Putz, Balken, Kopfstein, Stoffe, Dampf …) zusätzlich zu denen der Akademie
  2. import    FBX-Teile nach /Game/Environment/Kesselbrunn (Nanite, Eckenfarben)
  3. karte     alle Teile nach dem Plan (kesselbrunn_plan.py, Content/Data/World/Kesselbrunn_Dorf.json), Licht, Start, Wegfindung
Alles Gesetzte: Tag und Ordner "Kesselbrunn", wird beim nächsten Lauf ersetzt. Beliebig wiederholbar.

Vorher nötig: Akademie-Baukasten (build_akademie.py import material) und
  blender -b --factory-startup -P Scripts/Blender/kesselbrunn_bauteile.py -- Saved/Kesselbrunn
Im Editor (Cmd):
  py "<Projekt>/Scripts/Python/build_kesselbrunn.py" [material] [import] [karte] [abend|nacht]   (ohne Angabe: alles, abend)
  py "<Projekt>/Scripts/Python/build_kesselbrunn.py" licht nacht                                 (nur Licht umschalten)
FBX-Ordner: Umgebungsvariable EWIGFELS_KESSEL_FBX, sonst Saved/Kesselbrunn.
"""
import copy
import importlib
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import build_akademie as ak  # noqa: E402
import create_benchmark_scene as szene  # noqa: E402
import kesselbrunn_plan as kp  # noqa: E402

for _m in (ak, szene, kp):   # Editor merkt sich alte Fassungen
    importlib.reload(_m)

TAG = "Kesselbrunn"
MAP_PATH = "/Game/Maps/L_Kesselbrunn"
DEST = "/Game/Environment/Kesselbrunn"
AKAD = "/Game/Environment/Academy"
eal, mel = ak.eal, ak.mel

ak.TAG, ak.FOLDER, ak.DEST = TAG, TAG, DEST
ak.FBX_DIR = os.environ.get("EWIGFELS_KESSEL_FBX") or os.path.abspath(os.path.join(unreal.Paths.project_saved_dir(), "Kesselbrunn"))
szene.TAG, szene.MAP_PATH = TAG, MAP_PATH


def log(msg):
    unreal.log("[Ewigfels Kesselbrunn] " + msg)


def warn(msg):
    unreal.log_warning("[Ewigfels Kesselbrunn] " + msg)


# ---------- Materialien ----------

# Verwittertes Holz: Maserung folgt dem Balken. Eckenfarbe B sagt die Richtung an der Wand: 0 senkrecht, 0.25 /, 0.5 waagrecht, 0.75 \
BALKEN = ak.RAUSCH + """
float2 h2 = normalize(N.xy + 1e-3); float3 H = float3(h2.y, -h2.x, 0), Z = float3(0, 0, 1);
float3 A = VC.b < 0.13 ? Z : (VC.b < 0.38 ? normalize(H + Z) : (VC.b < 0.63 ? H : normalize(H - Z)));
float l = dot(P, A); float3 q = P - A * l;
float3 s = q * 0.62 + A * l * 0.022 + VC.r * 91;
float faser = R.f(s), fein = R.f(q * 2.6 + A * l * 0.05 + VC.g * 57), gross = R.f(P / 160);
float riss = smoothstep(0.60, 0.72, R.n(q * 0.34 + A * l * 0.008 + VC.g * 133)) * smoothstep(0.35, 0.6, faser);
float3 col = Tint * lerp(0.5, 1.55, faser) * lerp(0.75, 1.25, fein) * lerp(0.7, 1.35, VC.r) * lerp(0.75, 1.25, gross);
float grau = smoothstep(0.4, 0.75, gross * 0.6 + fein * 0.4) * Alter;                       // Sonne bleicht das Holz aus
col = lerp(col, dot(col, 0.4) * float3(1.35, 1.25, 1.12) * 1.25, grau * 0.65);
col *= 1 - 0.72 * riss * Alter;
float hoehe = faser * 0.6 + fein * 0.4 - riss * 1.2 * Alter;
float3 dpx = ddx(P), dpy = ddy(P), r1 = cross(dpy, N), r2 = cross(N, dpx); float det = dot(dpx, r1);
Nout = normalize(abs(det) * N - NStr * sign(det) * (clamp(ddx(hoehe), -0.4, 0.4) * r1 + clamp(ddy(hoehe), -0.4, 0.4) * r2));
Rout = lerp(saturate(Rau + (fein - 0.5) * 0.3), 0.3, Wet * 0.7);
return saturate(col) * lerp(1, 0.55, Wet);
"""

GLATT = ak.RAUSCH + """
float3 q = P + VC.b * 370; float a = R.f(q / 9), b = R.n(q / 0.8);
Rout = lerp(saturate(Rau + (b - 0.5) * 0.2), 0.2, Wet * 0.6);
return Tint * lerp(0.6, 1.4, VC.r) * lerp(0.7, 1.3, a) * lerp(0.88, 1.12, b) * lerp(float3(0.9, 1.05, 0.9), float3(1.1, 0.95, 1), VC.g);
"""

# Ziehende Schwaden; Eckenfarbe: R = Rand, G = Fläche, B = Höhe
DAMPF = ak.RAUSCH + """
float3 s = float3(P.xy / 34, P.z / 46 - T * Tempo) + VC.g * 13;
float n = R.f(s + 0.9 * R.f(s * 0.7 + float3(0, 0, T * 0.05)));
float rand = 1 - smoothstep(0.1, 1.0, VC.r), hoch = smoothstep(0.0, 0.12, VC.b) * pow(saturate(1 - VC.b), 1.4);
float kante = saturate(abs(dot(normalize(N), normalize(V))) * 1.8 - 0.25);
return smoothstep(0.38, 0.78, n) * rand * hoch * kante * Deckung;
"""


def mat_balken():
    g = ak.Graph("M_Kessel_Balken")
    g.m.set_editor_property("tangent_space_normal", False)
    i = g.basis()
    i.update(Tint=g.farbe("Tint", (0.1, 0.06, 0.035)), Rau=g.scalar("Rau", 0.8), NStr=g.scalar("NStr", 0.5), Alter=g.scalar("Alter", 1.0), Wet=g.wetter("Wetness"))
    c = g.custom(BALKEN, i, {"Nout": 3, "Rout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS")):
        g.out(c, pin, p)
    return g.fertig()


def mat_glatt():
    g = ak.Graph("M_Kessel_Glatt")
    i = {"P": (g.node("LocalPosition"), ""), "VC": (g.node("VertexColor"), "")}
    i.update(Tint=g.farbe("Tint", (0.4, 0.2, 0.1)), Rau=g.scalar("Rau", 0.5), Wet=g.wetter("Wetness"))
    c = g.custom(GLATT, i, {"Rout": 1})
    g.out(c, "return", "MP_BASE_COLOR")
    g.out(c, "Rout", "MP_ROUGHNESS")
    return g.fertig()


def mat_dampf():
    g = ak.Graph("M_Kessel_Dampf")
    g.m.set_editor_property("used_with_nanite", False)
    g.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    g.m.set_editor_property("two_sided", True)
    g.m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    p = g.node("TruncateLWC", -700)
    g.link(g.node("WorldPosition"), p, "")
    c = g.custom(DAMPF, {"P": (p, ""), "VC": (g.node("VertexColor"), ""), "N": (g.node("VertexNormalWS"), ""), "V": (g.node("CameraVectorWS"), ""),
                         "T": (g.node("Time"), ""), "Tempo": g.scalar("Tempo", 0.35), "Deckung": g.scalar("Deckung", 0.4)}, {})
    fade = g.node("DepthFade", -100, fade_distance_default=60.0)
    maske = g.node("ComponentMask", -200, r=True, g=False, b=False, a=False)
    g.link(c, maske, "")
    g.link(maske, fade, "")   # erster Eingang = Deckkraft
    g.out(fade, "", "MP_OPACITY")
    g.out(g.farbe("Tint", (0.85, 0.87, 0.9))[0], "", "MP_BASE_COLOR")
    g.out(g.scalar("Rauheit", 1.0)[0], "", "MP_ROUGHNESS")
    return g.fertig()


def mat_boden():
    """Wie die Erde der Akademie, dazu Wiese über Eckenfarbe B."""
    alt = "smoothstep(0.5, 0.68, m * 0.5 + g * 0.5)"
    if ak.ERDE.count(alt) != 1:
        raise RuntimeError("ERDE in build_akademie.py hat sich geändert, mat_boden anpassen")
    return ak.mat_stein("M_Kessel_Boden", ak.ERDE.replace(alt, "saturate(%s + VC.b * smoothstep(0.1, 0.45, m + VC.b * 0.3))" % alt), False)


def do_material():
    def hol(name):
        m = ak.load("%s/%s" % (ak.MAT, name))
        if not m:
            raise RuntimeError("Material %s fehlt: zuerst build_akademie.py material laufen lassen" % name)
        return m
    stein, ding, blatt, rune = hol("M_Akad_Stein"), hol("M_Akad_Ding"), hol("M_Akad_Blatt"), hol("M_Akad_Rune")
    kies = "/Game/NiagaraExamples/Gallery/Megascans/Surfaces/Gravel_Ground_xbnefjm/Medium/xbnefjm_tier_2/Textures/T_xbnefjm_2K_"
    I = ak.inst
    for n, t in (("PutzOcker", (0.56, 0.37, 0.17)), ("PutzCreme", (0.62, 0.54, 0.4)), ("PutzRose", (0.53, 0.32, 0.22)), ("PutzGelb", (0.66, 0.44, 0.14)),
                 ("PutzGruen", (0.29, 0.4, 0.23)), ("PutzBlau", (0.23, 0.35, 0.46)), ("PutzLila", (0.39, 0.26, 0.43))):
        I(n, stein, {"Tile": 120, "Detail": 0.45, "NStr": 0.4, "Streuung": 0.16, "Moos": 0.08, "Schmutz": 0.75, "RauMul": 1.15}, {"Tint": t})
    # Einzeln geformte Mauersteine: starke Farbwechsel von Stein zu Stein, kräftiges Relief, Flechten; Mauerfuge = Kalkmörtel dazwischen
    I("Mauer", stein, {"Tile": 75, "Detail": 0.85, "NStr": 0.95, "Streuung": 0.42, "Moos": 0.35, "Schmutz": 0.55, "RauMul": 1.05, "Ader": 0.25}, {"Tint": (0.33, 0.285, 0.225)})
    I("Flussstein", stein, {"Tile": 55, "Detail": 0.6, "NStr": 0.5, "Streuung": 0.5, "Moos": 0.25, "Schmutz": 0.5, "RauMul": 0.8, "Ader": 0.3}, {"Tint": (0.3, 0.285, 0.26)})
    I("Mauerfuge", stein, {"Tile": 40, "Detail": 0.9, "NStr": 0.8, "Streuung": 0.1, "Moos": 0.45, "Schmutz": 0.6}, {"Tint": (0.2, 0.17, 0.13)})
    I("Kopfstein", stein, {"Tile": 60, "Detail": 0.65, "NStr": 0.4, "Streuung": 0.42, "Moos": 0.3, "Schmutz": 0.0, "PfuetzeAn": 1.0}, {"Tint": (0.21, 0.195, 0.175)})
    I("Fuge", stein, {"Tile": 45, "Detail": 0.9, "NStr": 0.7, "Streuung": 0.1, "Moos": 0.6, "Schmutz": 0.0, "PfuetzeAn": 1.0}, {"Tint": (0.15, 0.125, 0.092)})
    I("Ziegel", stein, {"Tile": 70, "Detail": 0.6, "NStr": 0.5, "Streuung": 0.4, "Moos": 0.2, "Schmutz": 0.6}, {"Tint": (0.3, 0.125, 0.075)})
    for n, t in (("DachRot", (0.29, 0.085, 0.05)), ("DachGruen", (0.065, 0.16, 0.115)), ("DachBlau", (0.055, 0.115, 0.22)), ("DachLila", (0.155, 0.08, 0.195))):
        I(n, stein, {"Tile": 130, "Detail": 0.6, "NStr": 0.4, "Streuung": 0.4, "Moos": 0.3, "Schmutz": 0.3, "RauMul": 0.75}, {"Tint": t})
    I("Bronze", stein, {"Tile": 80, "Detail": 0.35, "NStr": 0.15, "Streuung": 0.15, "Moos": 0.0, "Schmutz": 0.5, "RauMul": 0.5, "Metall": 0.9}, {"Tint": (0.4, 0.23, 0.09)})
    b = mat_balken()
    I("Balken", b, {"Alter": 1.0}, {"Tint": (0.105, 0.063, 0.037)})
    I("Rahmen", b, {"Alter": 0.35, "Rau": 0.6, "NStr": 0.25}, {"Tint": (0.46, 0.41, 0.32)})
    for n, t in (("LadenGruen", (0.06, 0.13, 0.07)), ("LadenBlau", (0.07, 0.135, 0.21)), ("LadenRot", (0.27, 0.05, 0.035)), ("LadenBraun", (0.16, 0.08, 0.036)),
                 ("LadenLila", (0.2, 0.07, 0.27)), ("LadenTuerkis", (0.03, 0.26, 0.26)), ("LadenGelb", (0.56, 0.33, 0.05))):
        I(n, b, {"Alter": 0.45, "Rau": 0.6, "NStr": 0.3}, {"Tint": t})
    for n, t in (("StoffRot", (0.42, 0.05, 0.035)), ("StoffCreme", (0.66, 0.58, 0.43)), ("StoffBlau", (0.06, 0.14, 0.27)), ("StoffGold", (0.6, 0.34, 0.07)), ("Papier", (0.6, 0.52, 0.37))):
        I(n, ding, {"Art": 2.0, "Rau": 0.92}, {"Tint": t})
    g = mat_glatt()
    for n, t, r in (("Brot", (0.42, 0.2, 0.07), 0.65), ("Apfel", (0.4, 0.045, 0.02), 0.3), ("Kohl", (0.17, 0.28, 0.08), 0.55), ("Kuerbis", (0.6, 0.21, 0.03), 0.45)):
        I(n, g, {"Rau": r}, {"Tint": t})
    I("Bluete", blatt, {"Selten": 0.12, "Durch": 0.5}, {"FarbeA": (0.45, 0.02, 0.03), "FarbeB": (0.75, 0.22, 0.3), "FarbeC": (0.8, 0.75, 0.65)})
    I("Lampe", rune, {"Glow": 30.0}, {"Color": (1.0, 0.45, 0.13)})
    I("Quarz", rune, {"Glow": 0.6}, {"Color": (0.35, 0.75, 1.0)})
    # Eigenes Leuchten: Zaubertränke schwach, Lampions kräftig, Sud dazwischen
    for n, t, glow in (("TrankRot", (0.9, 0.06, 0.08), 0.9), ("TrankGruen", (0.12, 0.8, 0.2), 0.8), ("TrankBlau", (0.08, 0.35, 0.95), 0.9), ("TrankLila", (0.5, 0.12, 0.9), 0.9),
                       ("LampionRot", (1.0, 0.07, 0.025), 5.0), ("LampionGold", (1.0, 0.4, 0.05), 6.0), ("LampionBlau", (0.05, 0.25, 1.0), 5.0), ("LampionGruen", (0.1, 0.75, 0.12), 4.0),
                       ("SudGruen", (0.2, 1.0, 0.25), 4.0), ("SudLila", (0.65, 0.2, 1.0), 4.5)):
        I(n, rune, {"Glow": glow}, {"Color": t})
    d = mat_dampf()
    I("Dampf", d, {"Tempo": 0.35, "Deckung": 0.38}, {"Tint": (0.86, 0.88, 0.9)})
    I("Rauch", d, {"Tempo": 0.5, "Deckung": 0.3}, {"Tint": (0.42, 0.42, 0.44)})
    for n, t in (("Rosa", (0.95, 0.35, 0.6)), ("Gruen", (0.35, 0.85, 0.4)), ("Blau", (0.3, 0.55, 0.95)), ("Gold", (0.95, 0.7, 0.25)), ("Lila", (0.62, 0.35, 0.95))):
        I("Rauch" + n, d, {"Tempo": 0.5, "Deckung": 0.5}, {"Tint": t})
    I("Boden", mat_boden(), {"Tile": 220, "NStr": 1.2}, None, {"TexC": ak.load(kies + "B"), "TexN": ak.load(kies + "N")})
    # Girlandenstücke sind Instanzen: ohne die Freigabe wären sie im gepackten Spiel grau
    for m in (stein, ding, rune, b):
        m.set_editor_property("used_with_instanced_static_meshes", True)
        mel.recompile_material(m)
        eal.save_loaded_asset(m)
    log("Materialien fertig")


# ---------- Karte ----------

def pfad(teil):
    if teil.startswith("/"):
        return teil
    if teil.startswith(("Akad_", "Kampf_")):
        return "%s/SM_%s" % (AKAD, teil)
    return "%s/SM_Kessel_%s" % (DEST, teil)


class Dorf(ak.Bau):
    """Setzt den Plan. Meter/Norden aus dem Plan werden hier zu cm und Y nach Süden."""

    def __init__(self):
        self.plan = kp.Plan()
        self.cfg = self.plan.cfg
        self.eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.cache, self.n = {}, 0

    def teil(self, teil, o, n, z, dreh, s, gruppe):
        p = pfad(teil)
        m = self.mesh(p)
        if not m:
            return False
        z *= 100.0
        if isinstance(s, tuple):   # Größe als Höhe in Metern (Felsen)
            bb = m.get_bounding_box()
            s = s[1] * 100 / max(bb.max.z - bb.min.z, 1)
            z += -bb.min.z * s - 0.18 * (bb.max.z - bb.min.z) * s
        b = kp.bewegung(teil)
        if b and hasattr(unreal, "EwigfelsMagicProp"):
            return self.zauberding(m, teil, b, unreal.Vector(o * 100.0, -n * 100.0, z), -dreh, s, gruppe)
        a = self.setze(p, o * 100.0, -n * 100.0, z, -dreh, s, gruppe)
        if a and (gruppe in ("Dampf", "Rasen", "Schilder", "Magie", "Laeden") or gruppe.startswith(("Wald/Farn", "Wald/Hochgras", "Wald/Laub"))):   # nichts zum Hängenbleiben
            a.set_actor_enable_collision(False)
        if a and gruppe == "Dampf":
            a.static_mesh_component.set_editor_property("cast_shadow", False)
        return bool(a)

    def zauberding(self, mesh, teil, b, ort, yaw, s, gruppe):
        """Teil, das sich im Spiel von selbst bewegt (AEwigfelsMagicProp)."""
        a = self.eas.spawn_actor_from_class(unreal.EwigfelsMagicProp, ort, unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        art, weite, tempo, radius = b
        a.setup(mesh, getattr(unreal.EwigfelsMagicMotion, art.upper()), weite, tempo, radius)
        a.set_actor_scale3d(unreal.Vector(s, s, s))
        a.set_editor_property("tags", [unreal.Name(TAG)])
        a.set_folder_path(TAG + "/" + gruppe)
        a.set_actor_label("%s_%04d" % (teil, self.n))
        self.n += 1
        return True

    def girlanden(self):
        """Fliegende Girlanden (AEwigfelsMagicGarland): ein Darsteller je Girlande, die Stücke bewegt das Spiel."""
        if not hasattr(unreal, "EwigfelsMagicGarland"):
            return warn("AEwigfelsMagicGarland fehlt: erst C++ bauen, sonst gibt es keine Girlanden")
        cm = lambda p: unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)
        for i, (muster, start, ende, radius, anzahl, phase) in enumerate(self.plan.girlanden()):
            teile = [self.mesh(pfad(m)) for m in muster]
            if not all(teile):
                warn("Girlande %d: Teil fehlt" % i)
                continue
            a = self.eas.spawn_actor_from_class(unreal.EwigfelsMagicGarland, cm(start), unreal.Rotator(roll=0, pitch=0, yaw=0))
            a.setup(teile, cm(ende), radius * 100.0, anzahl, phase)
            a.set_editor_property("tags", [unreal.Name(TAG)])
            a.set_folder_path(TAG + "/Magie")
            a.set_actor_label("Girlande_%02d" % i)

    def grenzen(self):
        """Unsichtbare Wand am Kesselrand."""
        wuerfel = unreal.load_asset("/Engine/BasicShapes/Cube")
        for i, (o, n, dreh, l) in enumerate(self.plan.rand()):
            a = self.eas.spawn_actor_from_object(wuerfel, unreal.Vector(o * 100, -n * 100, 2500), unreal.Rotator(roll=0, pitch=0, yaw=-dreh))
            a.set_actor_scale3d(unreal.Vector(l, 1, 80))
            a.set_actor_hidden_in_game(True)
            a.static_mesh_component.set_editor_property("visible", False)
            a.static_mesh_component.set_editor_property("cast_shadow", False)
            a.set_editor_property("tags", [unreal.Name(TAG)])
            a.set_folder_path(TAG + "/Rand")
            a.set_actor_label("Rand_%02d" % i)

    def start(self):
        s = self.cfg["start"]
        ort, dreh = unreal.Vector(s["o"] * 100, -s["n"] * 100, 110), unreal.Rotator(roll=0, pitch=0, yaw=-s["dreh"])
        a = self.eas.spawn_actor_from_class(unreal.PlayerStart, ort, dreh)
        a.set_editor_property("tags", [unreal.Name(TAG)])
        a.set_folder_path(TAG + "/Start")
        a.set_actor_label("Start_Marktplatz")

    def wege(self):
        (o, n), (b, t) = self.cfg["kessel"]["mitte"], self.cfg["kessel"]["halb"]
        v = self.eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(o * 100, -n * 100, 400), unreal.Rotator(0, 0, 0))
        v.set_actor_scale3d(unreal.Vector(b * 1.15, t * 1.15, 10))   # Grundwürfel 2 m
        v.set_actor_label("Dorf_Wegfindung")
        v.set_folder_path(TAG)
        v.tags = [TAG]

    def los(self):
        for a in self.eas.get_all_level_actors():
            if TAG in [str(t) for t in a.tags] and not str(a.get_folder_path()).startswith((TAG + "/Licht", TAG + "/Kamera")):
                self.eas.destroy_actor(a)
        fehlt = {}
        for t in self.plan.teile_fest():
            if not self.teil(*t):
                fehlt[t[0]] = fehlt.get(t[0], 0) + 1
        self.girlanden()
        self.grenzen()
        self.start()
        self.wege()
        if not hasattr(unreal, "EwigfelsMagicProp"):
            warn("AEwigfelsMagicProp fehlt: erst C++ bauen, sonst stehen Schilder, Laternen und Löffel still")
        for k, v in fehlt.items():
            warn("nicht gesetzt, Asset fehlt: %s (%d x)" % (k, v))
        log("Dorf: %d Teile gesetzt" % self.n)


def mische(basis, neu):
    for k, v in neu.items():
        if isinstance(v, dict) and isinstance(basis.get(k), dict):
            mische(basis[k], v)
        else:
            basis[k] = v
    return basis


def do_licht(name):
    plan = kp.Plan()
    l = plan.cfg["licht"][name]
    pr = mische(copy.deepcopy(szene.load_presets()[l["basis"]]), l["aendern"])
    szene.WINDOWS = []
    szene.LANTERNS = [(o * 100, -n * 100, z * 100) for o, n, z in plan.lampen()]
    szene.RUNE = (0, 0, 345)   # Grubenlampe auf dem Marktbrunnen
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    szene.build_light(eas, pr)
    for i, (o, n, z, radius) in enumerate(plan.kleinlichter()):   # Schaufenster und Lampions, ohne Schatten
        szene.point(eas, (o * 100, -n * 100, z * 100), pr["lanterns"]["lumen"] * 0.6, "Kleinlicht_%02d" % i, kelvin=pr["lanterns"]["kelvin"] + 300, radius=radius * 100, shadows=False)
    szene.apply_weather(pr["weather"])
    szene.build_camera(eas, pr["camera"])


def kameras():
    """Kamerapunkte in das Format von benchmark_bilder.py umrechnen (EWIGFELS_BILD_KAMERAS)."""
    out = [{"name": k["name"], "loc": [k["o"] * 100, -k["n"] * 100, k["z"] * 100], "rot": [k["neigung"], -k["dreh"]], "fov": k["fov"]} for k in kp.lade()["kameras"]]
    ziel = os.path.abspath(os.path.join(unreal.Paths.project_saved_dir(), "Kesselbrunn_Kameras.json"))
    with open(ziel, "w", encoding="utf-8") as f:
        json.dump({"kameras": out}, f, indent=1)
    log("Kameras: " + ziel)


def main():
    args = [a.lower() for a in sys.argv[1:]]
    stimmung = "nacht" if "nacht" in args else "abend"
    was = [a for a in args if a in ("material", "import", "karte", "licht")] or ["material", "import", "karte"]
    if "material" in was:
        do_material()
    if "import" in was:
        ak.do_import()
    if "karte" in was or "licht" in was:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        if not szene.open_map(les):
            return
        if "karte" in was:
            Dorf().los()
        do_licht(stimmung)
        kameras()
        les.save_current_level()
        log("Fertig: %s, %s" % (MAP_PATH, stimmung))


if __name__ == "__main__":
    main()
