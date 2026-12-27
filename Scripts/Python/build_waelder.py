"""
Baut die drei Wälder nach Content/Data/World/Waelder.json (Plan: wald_plan.py, Modelle: Scripts/Blender/wald_bauteile.py).
  Magisch    kommt zusätzlich in den Waldweg von L_Benchmark_Hof (nach build_akademie.py hof und build_hof.py laufen lassen)
  Froehlich  eigene Karte L_Wald_Froehlich,  Duester  eigene Karte L_Wald_Duester
Alles Gesetzte trägt den Tag Wald_<Name> und wird beim nächsten Lauf ersetzt. Pflanzen stehen als Instanzen (ein Objekt je Teil).

Im Editor (Cmd):  py "<Projekt>/Scripts/Python/build_waelder.py" [material] [import] [Magisch] [Froehlich] [Duester] [flucht]   (ohne Angabe: alles)
FBX-Ordner: Saved/Waelder. Ablauf und Prüfliste: docs/WAELDER_BAU.md
"""
import copy
import importlib
import json
import math
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import build_akademie as ak  # noqa: E402
import create_benchmark_scene as szene  # noqa: E402
import wald_plan as wp  # noqa: E402

for _m in (ak, szene, wp):   # Editor merkt sich alte Fassungen
    importlib.reload(_m)

SAVED = os.path.abspath(unreal.Paths.project_saved_dir())
HOEHEN = os.path.join(SAVED, "Akademie", "waldhoehe.json")
DEST = "/Game/Environment/Waelder"
ak.DEST, ak.PRAEFIX, ak.FBX_DIR = DEST, "MI_Wald_", os.path.join(SAVED, "Waelder")
GLUT = 3.2   # Leuchtstärke aus der Vorschau auf die Belichtung im Spiel umgerechnet; hier drehen, wenn alles zu hell oder dunkel leuchtet
FEST = ("Raunbaum", "Wurzelbogen", "Birke", "Schaukelbaum", "Buche", "Dornbaum", "Kahlfichte", "Runenstein", "Leuchtpilz_Riese", "Fliegenpilz_B", "Totholz", "Fels", "Wichtelhaus", "Mondquell", "Bruecke", "Schild", "Boden")
WEIT = {"Gras_Teppich": 4500, "Gras": 7000, "Schwebelaterne": 12000, "Leuchtpilz": 9000, "Bleichpilz": 4000, "Laub_Tot": 5000, "Laub_Falter": 5000, "Laub_Sonnenstaub": 4000, "Laub_Glimmlichter": 7000, "Fliegenpilz_A": 6000, "Dornranke": 9000}   # ab hier unsichtbar (cm)
OHNE_SCHATTEN = ("Gras_Moos", "Gras_Teppich", "Laub_Tot", "Laub_Glimmlichter", "Laub_Falter", "Laub_Sonnenstaub", "Bach")


def log(msg):
    unreal.log("[Ewigfels Waelder] " + msg)


def warn(msg):
    unreal.log_warning("[Ewigfels Waelder] " + msg)


# ---------- Materialien ----------

NORMALE = """
float3 dpx = ddx(WP), dpy = ddy(WP), r1 = cross(dpy, N), r2 = cross(N, dpx); float det = dot(dpx, r1);
Nout = normalize(abs(det) * N - NStr * sign(det) * (clamp(ddx(h), -0.4, 0.4) * r1 + clamp(ddy(h), -0.4, 0.4) * r2));
"""

# P = Ort im Teil (Maserung klebt am Baum), WP = Ort in der Welt
RINDE = ak.RAUSCH + """
float3 q = float3(P.xy, P.z * 0.16);
float riss = R.f(q / 30 + VC.r * 7), fein = R.f(float3(P.xy, P.z * 0.4) / 4.2), h = smoothstep(0.32, 0.62, riss) + fein * 0.35;
float3 col = lerp(A, B, smoothstep(0.25, 1.05, h)) * lerp(0.8, 1.2, VC.r);
if (Birke > 0.5) {
  float strich = smoothstep(0.60, 0.66, R.f(float3(P.xy, P.z * 5.5) / 44)), fuss = saturate(1 - P.z / 160) * smoothstep(0.4, 0.5, riss);
  col = lerp(lerp(float3(0.45, 0.40, 0.33), B, fein), A, max(strich, fuss)); h = fein * 0.3 - strich * 0.5;
}
float m = smoothstep(0.52, 0.64, N.z * 0.34 + R.f(WP / 58)) * Moos;
col = lerp(col, lerp(float3(0.035, 0.06, 0.012), float3(0.13, 0.17, 0.035), fein), m);
Rout = lerp(lerp(0.85, 0.96, m), 0.38, Wet * 0.7);
""" + NORMALE + "return saturate(col) * lerp(1, 0.6, Wet);"

BLATT = ak.RAUSCH + """
float3 col = lerp(A, B, VC.r); col = lerp(col, C, step(1 - Selten, VC.g));
col *= lerp(0.72, 1.28, R.f(WP / 260));
Sout = col * Durch * float3(1.3, 1.2, 0.7);
Rout = lerp(0.6, 0.28, Wet);
return col * lerp(1, 0.75, Wet);
"""

GLIMM = ak.RAUSCH + """
float f = lerp(0.55, 1.25, smoothstep(0.3, 0.7, R.f(P / 7)));
Eout = A * Glow * VC.b * f * (1 + Puls * sin(T * 0.9 + (WP.x + WP.y) / 130 + VC.r * 3));
Rout = 0.35;
return Haut * lerp(0.8, 1.5, R.f(P / 11));
"""

DING = ak.RAUSCH + """
float3 p = P + VC.b * 370; float a = R.f(p / 9), h = R.f(p / 1.6);
Rout = lerp(saturate(Rau + (h - 0.5) * 0.25), 0.22, Wet * 0.6);
""" + NORMALE + "return saturate(A * lerp(0.62, 1.35, VC.r) * lerp(0.72, 1.15, a)) * lerp(1, 0.65, Wet);"

# Schweben: jedes Teil zieht seine eigene Bahn (Zufall in R und G), B hebt die Flügelspitzen
SCHWEBEN = """
float a = T * Tempo * lerp(0.7, 1.5, VC.r) + VC.g * 40;
float3 weg = float3(sin(a) + 0.5 * sin(a * 2.3 + VC.r * 9), cos(a * 0.8) + 0.4 * sin(a * 1.9), 0.5 * sin(a * 1.3 + VC.r * 5)) * Weit;
return weg + float3(0, 0, VC.b * 5.0 * sin(T * 22 * step(0.1, Flattern) + VC.g * 30) * step(0.1, Flattern));
"""


class Material(ak.Graph):
    def __init__(self, name):
        super().__init__(name)
        self.m.set_editor_property("used_with_instanced_static_meshes", True)   # Pflanzen stehen als Instanzen, sonst Karomuster im Spiel

    def eingaben(self):
        i = self.basis()
        i.update(WP=i["P"], P=(self.node("LocalPosition"), ""), Wet=self.wetter("Wetness"), T=(self.node("Time"), ""))
        return i

    def raus(self, c, **ziele):
        self.out(c, "return", "MP_BASE_COLOR")
        for pin, ziel in ziele.items():
            self.out(c, pin, "MP_" + ziel)
        return self.fertig()

    def nimm(self, i, namen):
        return {k: i[k] for k in namen.split()}


def mat_flaeche(name, code, zahlen, farben, relief=True, extra="", ausgaben=None, ziele=None, schweb=False):
    g = Material("M_Wald_" + name)
    g.m.set_editor_property("tangent_space_normal", False)
    i = g.nimm(g.eingaben(), "P WP N VC Wet" + extra)
    i.update({k: g.farbe(k, v) for k, v in farben.items()})
    i.update({k: g.scalar(k, v) for k, v in zahlen.items()})
    if schweb:   # ganzes Teil hebt und senkt sich; auf 30 cm Breite bleibt die Welle praktisch gleich
        g.out(g.custom("float w = (WP.x + WP.y) / 700; return float3(0.35 * sin(T * 0.5 + w), 0.35 * cos(T * 0.43 + w), sin(T * 0.8 + w)) * Schweb;",
                       dict(WP=g.basis()["P"], T=(g.node("Time"), ""), Schweb=g.scalar("Schweb", 9.0)), {}), "", "MP_WORLD_POSITION_OFFSET")
    aus, wohin = {"Rout": 1}, {"Rout": "ROUGHNESS"}
    if relief:
        i["NStr"] = g.scalar("NStr", 0.6)
        aus["Nout"], wohin["Nout"] = 3, "NORMAL"
    aus.update(ausgaben or {})
    wohin.update(ziele or {})
    return g.raus(g.custom(code, i, aus), **wohin)


def mat_blatt():
    g = Material("M_Wald_Blatt")
    g.m.set_editor_property("two_sided", True)
    g.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    grund = g.eingaben()
    i = g.nimm(grund, "WP VC Wet")
    i.update({k: g.farbe(k, (0.1, 0.1, 0.05)) for k in "ABC"})
    i.update(Selten=g.scalar("Selten", 0.1), Durch=g.scalar("Durch", 0.8))
    wind = g.custom("""float s = sin(T * 0.7 + WP.x / 900 + WP.y / 1300) * 0.6 + 0.4 * sin(T * 1.9 + WP.x / 260);
return float3(0.8, 0.45, -0.15) * (s + 0.35 * sin(T * 5.1 + VC.r * 30 + WP.y / 90)) * VC.b * Wind;""",
                    dict(g.nimm(grund, "WP VC T"), Wind=g.scalar("Wind", 5.0)), {})
    g.out(wind, "", "MP_WORLD_POSITION_OFFSET")
    return g.raus(g.custom(BLATT, i, {"Sout": 3, "Rout": 1}), Sout="SUBSURFACE_COLOR", Rout="ROUGHNESS")


def mat_schwebend():
    g = Material("M_Wald_Schwebend")
    g.m.set_editor_property("two_sided", True)
    i = g.nimm(g.eingaben(), "VC T")
    farbe = {"VC": i["VC"], "A": g.farbe("A", (1, 1, 1)), "B": g.farbe("B", (1, 1, 1))}
    g.out(g.custom("return lerp(A, B, step(0.55, VC.r));", farbe, {}), "", "MP_BASE_COLOR")
    g.out(g.custom("return lerp(A, B, step(0.55, VC.r)) * Glow * (0.6 + 0.4 * sin(T * 1.7 + VC.g * 40));", dict(farbe, T=i["T"], Glow=g.scalar("Glow", 5.0)), {}), "", "MP_EMISSIVE_COLOR")
    g.out(g.scalar("Rau", 0.7)[0], "", "MP_ROUGHNESS")
    i.update({k: g.scalar(k, v) for k, v in (("Tempo", 0.3), ("Weit", 60.0), ("Flattern", 0.0))})
    g.out(g.custom(SCHWEBEN, i, {}), "", "MP_WORLD_POSITION_OFFSET")
    return g.fertig()


def mat_boden():
    """Die Erde der Akademie, eingefärbt je Wald; Eckenfarbe G = Weg, B = Bewuchs."""
    code = ak.ERDE
    for alt, neu in (("lerp(humus, kies, weg)", "lerp(humus * Erde, kies * Weg, weg)"), ("float3(0.05, 0.07, 0.022)", "Gruen"),
                     ("smoothstep(0.5, 0.68, m * 0.5 + g * 0.5)", "saturate(smoothstep(0.5, 0.68, m * 0.5 + g * 0.5) + Wiese * smoothstep(0.25, 0.6, VC.b * 0.7 + m * 0.4))")):
        if code.count(alt) != 1:
            raise RuntimeError("ERDE in build_akademie.py hat sich geändert, mat_boden anpassen: " + alt)
        code = code.replace(alt, neu)
    g = Material("M_Wald_Boden")
    g.m.set_editor_property("tangent_space_normal", False)
    kies = "/Game/NiagaraExamples/Gallery/Megascans/Surfaces/Gravel_Ground_xbnefjm/Medium/xbnefjm_tier_2/Textures/T_xbnefjm_2K_"
    i = g.basis()
    i.update(TexC=g.textur("TexC", ak.load(kies + "B"), "c"), TexN=g.textur("TexN", ak.load(kies + "N"), "n"), Tile=g.scalar("Tile", 220), NStr=g.scalar("NStr", 1.2),
             Wet=g.wetter("Wetness"), Puddle=g.wetter("Puddles"), Erde=g.farbe("Erde", (1, 1, 1)), Weg=g.farbe("Weg", (1, 1, 1)), Gruen=g.farbe("Gruen", (0.05, 0.07, 0.022)), Wiese=g.scalar("Wiese", 0.5))
    return g.raus(g.custom(code, i, {"Nout": 3, "Rout": 1, "Aout": 1}), Nout="NORMAL", Rout="ROUGHNESS", Aout="AMBIENT_OCCLUSION")


def do_material():
    def hol(name):
        m = ak.load(ak.MAT + "/" + name)
        if not m:
            raise RuntimeError("Material %s fehlt: zuerst build_akademie.py material laufen lassen" % name)
        return m
    eltern = {
        "rinde": mat_flaeche("Rinde", RINDE, {"Moos": 0.5, "Birke": 0.0}, {"A": (0.03, 0.025, 0.02), "B": (0.2, 0.15, 0.11)}),
        "ding": mat_flaeche("Ding", DING, {"Rau": 0.8}, {"A": (0.3, 0.2, 0.1)}),
        "glimm": mat_flaeche("Glimm", GLIMM, {"Glow": 10.0, "Puls": 0.25}, {"A": (0.1, 0.8, 0.9), "Haut": (0.05, 0.3, 0.35)}, False, " T", {"Eout": 3}, {"Eout": "EMISSIVE_COLOR"}),
        "ding_schweb": mat_flaeche("DingSchweb", DING, {"Rau": 0.8}, {"A": (0.3, 0.2, 0.1)}, schweb=True),
        "glimm_schweb": mat_flaeche("GlimmSchweb", GLIMM, {"Glow": 10.0, "Puls": 0.25}, {"A": (1.0, 0.5, 0.1), "Haut": (0.5, 0.25, 0.05)}, False, " T", {"Eout": 3}, {"Eout": "EMISSIVE_COLOR"}, True),
        "blatt": mat_blatt(), "schwebend": mat_schwebend(), "boden": mat_boden(), "stein": hol("M_Akad_Stein"), "bach": hol("M_Akad_See")}
    for m in (eltern["stein"], eltern["bach"]):   # fremde Materialien, hier ebenfalls als Instanzen gesetzt
        if not m.get_editor_property("used_with_instanced_static_meshes"):
            m.set_editor_property("used_with_instanced_static_meshes", True)
            unreal.MaterialEditingLibrary.recompile_material(m)
            unreal.EditorAssetLibrary.save_loaded_asset(m)
    fest = {"stein": {"Tile": 130, "Detail": 0.9, "NStr": 1.0, "Streuung": 0.15, "Schmutz": 0.6}, "bach": {"Klar": 1.0}}
    for name, s in wp.lade()["stoffe"].items():
        art = s["art"]
        farben = {k: v for k, v in s.items() if isinstance(v, list)}
        zahlen = dict(fest.get(art, {}), **{k: v for k, v in s.items() if isinstance(v, (int, float))})
        if art == "stein":
            farben = {"Tint": farben["A"]}
        if art == "glimm":
            farben.setdefault("Haut", [c * 0.5 for c in s["A"]])
        if "Glow" in zahlen and not s.get("Flattern"):   # Falter leuchten nicht
            zahlen["Glow"] *= GLUT
        ak.inst(name, eltern[art + ("_schweb" if "Schweb" in s else "")], zahlen, farben)
    log("Materialien fertig")


# ---------- Karte ----------

class Pflanzer:
    """Setzt einen Wald. Meter aus dem Plan werden hier zu cm, die Achsen stimmen schon."""

    def __init__(self, name):
        hoehen = None
        if "gelaende" not in wp.lade()["waelder"][name]:
            with open(HOEHEN) as f:
                hoehen = json.load(f)
        self.name, self.tag, self.plan = name, "Wald_" + name, wp.Wald(name, hoehen)
        self.cfg, self.eas = self.plan.cfg, unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        szene.TAG, szene.MAP_PATH = self.tag, "/Game/Maps/" + self.cfg["karte"]

    def marke(self, a, ordner, label):
        a.set_editor_property("tags", [unreal.Name(self.tag)])
        a.set_folder_path(self.tag + ("/" + ordner if ordner else ""))
        a.set_actor_label(label)
        return a

    def instanzen(self, teil, orte):
        """Ein Objekt mit allen Exemplaren eines Teils."""
        mesh = ak.load("%s/SM_Wald_%s" % (DEST, teil))
        if not mesh:
            return 0
        a = self.eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
        sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        wurzel = sub.k2_gather_subobject_data_for_instance(a)[0]
        neu, grund = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=wurzel, new_class=unreal.InstancedStaticMeshComponent))
        c = a.get_component_by_class(unreal.InstancedStaticMeshComponent)
        if not c:
            raise RuntimeError("Instanzen für %s nicht angelegt: %s" % (teil, grund))
        c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
        c.set_static_mesh(mesh)
        c.add_instances([unreal.Transform(unreal.Vector(x * 100, y * 100, z * 100), unreal.Rotator(roll=0, pitch=0, yaw=yaw), unreal.Vector(s, s, s)) for x, y, z, yaw, s in orte], False, True)
        fest = teil.startswith(FEST)
        c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if fest else unreal.CollisionEnabled.NO_COLLISION)
        c.set_editor_property("can_ever_affect_navigation", fest)
        szene.setp(c, "cast_shadow", not teil.startswith(OHNE_SCHATTEN))
        szene.setp(c, "world_position_offset_disable_distance", 5000)   # Wind nur in der Nähe
        szene.setp(c, "shadow_cache_invalidation_behavior", unreal.ShadowCacheInvalidationBehavior.STATIC)
        weit = next((w for k, w in WEIT.items() if teil.startswith(k)), 0)
        if weit:
            c.set_cull_distances(int(weit * 0.8), weit)
        self.marke(a, "Teile", teil)
        return len(orte)

    def faellen(self, teile):
        """Vorhandene Bäume weichen den großen neuen (nur Laubbäume aus build_akademie.py)."""
        frei = [(x, y, r) for gruppe, r in self.cfg.get("faellen", []) for teil, x, y, _, _, _, g in teile if g == gruppe and not teil.startswith("Laub_")]
        n = 0
        for a in self.eas.get_all_level_actors():
            if "Tree_" in a.get_actor_label() and str(a.get_folder_path()) == "Benchmark/Akademie/Wald":
                o = a.get_actor_location()
                if any(math.hypot(o.x / 100 - x, o.y / 100 - y) < r for x, y, r in frei):
                    self.eas.destroy_actor(a)
                    n += 1
        log("%d vorhandene Bäume gefällt" % n)

    def los(self):
        szene.clear(self.eas)
        teile, je = self.plan.teile(), {}
        if self.cfg.get("faellen"):
            self.faellen(teile)
        for teil, x, y, z, yaw, s, _ in teile:
            je.setdefault(teil, []).append((x, y, z, yaw, s))
        if self.plan.gelaende:
            je["Boden_" + self.name] = [(0, 0, 0, 0, 1)]
        n = sum(self.instanzen(t, o) for t, o in je.items())
        if self.plan.gelaende:
            self.eigene_karte()
        for i, (x, y, z, farbe, lumen, radius) in enumerate(self.plan.lichter()):
            szene.point(self.eas, (x * 100, y * 100, z * 100), lumen, "Schein_%02d" % i, rgb=farbe, radius=radius * 100, shadows=False)
        self.klangzone()
        self.kameras()
        log("%s: %d Teile als %d Objekte" % (self.name, n, len(je)))

    def klangzone(self):
        """Unsichtbarer Quader: seine Ausdehnung ist die Zone für Musik und Geräusche (Tag Klang.Wald_<Name>)."""
        g = self.plan.gelaende
        x0, x1, b = (0, g["lang"], g["breit"]) if g else (52, 119, 60)
        a = self.quader((x0 + x1) / 2, 0, 0, (x1 - x0, b, 60), "Klangzone", "Klang")
        a.static_mesh_component.set_collision_profile_name("NoCollision")   # set_collision_enabled hält nicht: beim Laden gilt sonst wieder die Einstellung des Modells
        a.static_mesh_component.set_editor_property("can_ever_affect_navigation", False)
        a.set_editor_property("tags", list(a.tags) + [unreal.Name("Klang.Wald_" + self.name)])

    def quader(self, x, y, yaw, groesse, label, ordner):
        a = self.eas.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), unreal.Vector(x * 100, y * 100, 1000), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        a.set_actor_scale3d(unreal.Vector(*groesse))
        a.set_actor_hidden_in_game(True)
        for k in ("visible", "cast_shadow"):
            a.static_mesh_component.set_editor_property(k, False)
        return self.marke(a, ordner, label)

    def schwade(self, i, x, y, z, radius, dicht):
        a = self.eas.spawn_actor_from_class(unreal.LocalFogVolume, unreal.Vector(x * 100, y * 100, z * 100))
        a.set_actor_scale3d(unreal.Vector(radius / 5.0, radius / 5.0, 0.55))   # Grundkugel 5 m, flach am Boden
        c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
        szene.setp(c, "radial_fog_extinction", dicht)
        szene.setp(c, "height_fog_extinction", dicht)
        szene.setp(c, "fog_albedo", szene.col((0.80, 0.90, 0.88)))
        self.marke(a, "Nebel", "Schwade_%02d" % i)

    def eigene_karte(self):
        """Licht, Nebel, Spielstart, Wegfindung und Rand für Wälder mit eigener Karte."""
        l = self.cfg["licht"]
        szene.WINDOWS, szene.LANTERNS, szene.RUNE = [], [], (0, 0, -5000)
        pr = mische(copy.deepcopy(szene.load_presets()[l["basis"]]), l["aendern"])
        szene.build_light(self.eas, pr)
        szene.build_camera(self.eas, pr["camera"])
        for a in szene.tagged(self.eas, "Licht"):   # der Himmel behält dann die Nebelfarbe dieser Karte (EwigfelsSky.cpp)
            if isinstance(a, unreal.ExponentialHeightFog):
                a.set_editor_property("tags", list(a.tags) + [unreal.Name("Stimmung")])
        for i, (x, quer, radius, dicht) in enumerate(self.cfg.get("nebel", [])):
            y = self.plan.weg_y(x) + quer
            self.schwade(i, x, y, self.plan.hoehe(x, y), radius, dicht)
        x, quer, yaw = self.cfg["start"]
        y = self.plan.weg_y(x) + quer
        a = self.eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(x * 100, y * 100, self.plan.hoehe(x, y) * 100 + 110), unreal.Rotator(roll=0, pitch=0, yaw=yaw + self.plan.weg_yaw(x)))
        self.marke(a, "Start", "Start")
        g = self.plan.gelaende
        v = self.eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(g["lang"] * 50, 0, 300), unreal.Rotator(0, 0, 0))
        v.set_actor_scale3d(unreal.Vector(g["lang"] / 2, g["breit"] / 2, 10))   # Grundwürfel 2 m
        self.marke(v, "", "Wegfindung")
        for i, (x, y, yaw, lang) in enumerate(self.plan.grenzen()):
            self.quader(x, y, yaw, (lang, 1, 60), "Rand_%d" % i, "Rand")

    def kameras(self):
        """Kamerapunkte im Format von benchmark_bilder.py (EWIGFELS_BILD_KAMERAS)."""
        out = [{"name": k["name"], "loc": [k["x"] * 100, k["y"] * 100, k["z"] * 100], "rot": [k["neigung"], k["dreh"]], "fov": k["fov"]} for k in self.plan.kameras()]
        with open(os.path.join(SAVED, self.tag + "_Kameras.json"), "w", encoding="utf-8") as f:
            json.dump({"kameras": out}, f, indent=1)


class Fluchtwald(Pflanzer):
    """Der düstere Wald noch einmal auf der Hof-Karte, für die Flucht in M101 (gleicher Ort wie in anfang_welt.py)."""
    ORT, LAGER, DICHTER = (-450, -900, -39), 40, ("Duerrgras", "Toter Farn", "Laubreste")

    def __init__(self):
        super().__init__("Duester")
        self.tag = szene.TAG = "Wald_Flucht"
        szene.MAP_PATH = "/Game/Maps/L_Benchmark_Hof"

    def instanzen(self, teil, orte):
        a, b, c = self.ORT
        return super().instanzen(teil, [(x + a, y + b, z + c, yaw, s) for x, y, z, yaw, s in orte])

    def quader(self, x, y, yaw, groesse, label, ordner):
        q = super().quader(x + self.ORT[0], y + self.ORT[1], yaw, groesse, label, ordner)
        q.add_actor_world_offset(unreal.Vector(0, 0, self.ORT[2] * 100), False, False)
        return q

    def los(self):
        szene.clear(self.eas)
        rng, je = random.Random(7), {"Boden_Duester": [(0, 0, 0, 0, 1)]}
        lager = (self.LAGER, self.plan.weg_y(self.LAGER))
        for teil, x, y, z, yaw, s, gruppe in self.plan.teile():
            if teil == "Schild_Artig" or math.dist((x, y), lager) < (2.5 if gruppe == "Laubreste" else 8.5):
                continue
            je.setdefault(teil, []).append((x, y, z, yaw, s))
            for _ in range(3 if gruppe in self.DICHTER else 0):
                u, v = x + rng.gauss(0, 1.3), y + rng.gauss(0, 1.3)
                if abs(v - self.plan.weg_y(u)) > 1.7 and math.dist((u, v), lager) > (2.5 if gruppe == "Laubreste" else 7):
                    je[teil].append((u, v, z + self.plan.hoehe(u, v) - self.plan.hoehe(x, y), rng.uniform(0, 360), s * rng.uniform(0.7, 1.05)))
        for ende, aus in ((0, -1), (self.plan.gelaende["lang"], 1)):   # die Wegenden liegen offen: Findlinge davor, dahinter Fichten
            mitte = self.plan.weg_y(ende)
            for quer, fels in ((-5, "Fels_C"), (-1.6, "Fels_A"), (2, "Fels_C"), (5.5, "Fels_B")):
                je[fels].append((ende - aus * rng.uniform(0, 1.5), mitte + quer, -0.5, rng.uniform(0, 360), rng.uniform(1.7, 2.3)))
            for i in range(70):
                x, y, art = ende + aus * rng.uniform(1, 22), mitte + rng.uniform(-38, 38), rng.choice("ABC")
                stamm = (x, y, rng.uniform(-3, -0.5), rng.uniform(0, 360), rng.uniform(0.9, 1.35))
                je["Kahlfichte_" + art].append(stamm)
                je["Laub_Kahlfichte_" + art].append(stamm)
        n = sum(self.instanzen(t, o) for t, o in je.items())
        for i, (x, quer, radius, dicht) in enumerate(self.cfg["nebel"]):
            self.schwade(i, x + self.ORT[0], self.plan.weg_y(x) + quer + self.ORT[1], self.plan.hoehe(x, self.plan.weg_y(x) + quer) + self.ORT[2], radius, dicht)
        self.klangzone()
        log("Fluchtwald: %d Teile als %d Objekte" % (n, len(je)))


def mische(basis, neu):
    for k, v in neu.items():
        if isinstance(v, dict) and isinstance(basis.get(k), dict):
            mische(basis[k], v)
        else:
            basis[k] = v
    return basis


def main():
    args = [a.lower() for a in sys.argv[1:]]
    alle = list(wp.lade()["waelder"])
    waelder = [w for w in alle if w.lower() in args]
    if not args:
        args, waelder = ["material", "import"], alle
    if "material" in args:
        do_material()
    if "import" in args:
        ak.do_import()
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    for p in (Fluchtwald() if w == "flucht" else Pflanzer(w) for w in waelder + ["flucht"] * ("flucht" in args)):
        if szene.open_map(les):
            p.los()
            les.save_current_level()
            log("Fertig: " + szene.MAP_PATH)


if __name__ == "__main__":
    main()
