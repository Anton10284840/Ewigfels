"""
Leben im Akademie-Hof: importiert die Modelle aus Scripts/Blender/hof_bauteile.py (Saved/Hof/Akademie, Saved/Hof/Prolog),
baut ihre Materialien und setzt Bewuchs, Blütenbaum, Banner, Karren nach Benchmark_Hof.json ("bewuchs") in L_Benchmark_Hof.
Läuft nach build_akademie.py hof (das räumt den ganzen Ordner auf); "faellen" nimmt alte Bäume weg. Beliebig wiederholbar.

Im Editor (Cmd):  py "<Projekt>/Scripts/Python/build_hof.py" [material] [import] [setzen]     (ohne Angabe: alles)
"""
import math
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.project_dir(), "Scripts", "Python"))
import build_akademie as ak  # noqa: E402

SAVED = os.path.abspath(os.path.join(unreal.Paths.project_saved_dir(), "Hof"))
PROLOG = "/Game/Environment/Prolog"
GRUPPE = "Bewuchs"


def mat_fallend():
    """Sinkende Blütenblätter und Pollen: Bewegung im Material, Eckenfarbe R = Starthöhe (7 m), GB = Zufall."""
    g = ak.Graph("M_Akad_Fallend")
    g.m.set_editor_property("two_sided", True)
    g.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    farbe = g.farbe("Farbe", (0.85, 0.25, 0.36))
    for pin in ("MP_BASE_COLOR", "MP_SUBSURFACE_COLOR"):
        g.out(farbe[0], "", pin)
    g.out(g.custom("return Farbe * Glow;", {"Farbe": farbe, "Glow": g.scalar("Glow", 0.0)}, {}), "", "MP_EMISSIVE_COLOR")
    g.out(g.scalar("Rau", 0.6)[0], "", "MP_ROUGHNESS")
    c = g.custom("""float t = T * Tempo * lerp(0.7, 1.3, VC.g), z = 700 * (frac(VC.r - t) - VC.r);
float a = T * lerp(0.7, 1.5, VC.b) + VC.g * 40;
return float3((sin(a) + 0.5 * sin(a * 2.3)) * Weit, (cos(a * 0.8) + 0.4 * sin(a * 1.9)) * Weit, z);""",
                 {"VC": (g.node("VertexColor"), ""), "T": (g.node("Time"), ""), "Tempo": g.scalar("Tempo", 0.07), "Weit": g.scalar("Weit", 45.0)}, {})
    g.out(c, "", "MP_WORLD_POSITION_OFFSET")
    return g.fertig()


def material():
    f = mat_fallend()
    ak.inst("Fallend", f)
    ak.inst("Pollen", f, {"Glow": 2.2, "Tempo": 0.012, "Weit": 70.0}, {"Farbe": (1.0, 0.72, 0.36)})
    b = ak.load(ak.MAT + "/M_Akad_Blatt")
    for name, werte, a, bb, c in (
            ("Kirsche", {"Selten": 0.2, "Durch": 0.95}, (0.62, 0.085, 0.17), (0.86, 0.27, 0.38), (0.95, 0.6, 0.62)),
            ("Rose", {"Selten": 0.1, "Durch": 0.5}, (0.30, 0.008, 0.015), (0.58, 0.03, 0.045), (0.7, 0.16, 0.14)),
            ("Busch", {"Selten": 0.08, "Durch": 0.6}, (0.022, 0.05, 0.012), (0.065, 0.105, 0.024), (0.14, 0.15, 0.035)),
            ("Farn", {"Selten": 0.06, "Durch": 0.9}, (0.035, 0.08, 0.014), (0.085, 0.145, 0.028), (0.2, 0.17, 0.05)),
            ("Weide", {"Selten": 0.1, "Durch": 0.9}, (0.05, 0.075, 0.02), (0.13, 0.155, 0.045), (0.25, 0.22, 0.07)),
            ("Seerose", {"Selten": 0.1, "Durch": 0.3}, (0.03, 0.075, 0.02), (0.075, 0.12, 0.03), (0.16, 0.07, 0.03)),
            ("Blume", {"Selten": 0.1, "Durch": 0.6}, (0.70, 0.67, 0.58), (0.82, 0.79, 0.70), (0.8, 0.55, 0.12)),
            ("Hortensie", {"Selten": 0.15, "Durch": 0.6}, (0.66, 0.42, 0.42), (0.80, 0.66, 0.58), (0.72, 0.25, 0.34))):
        ak.inst(name, b, werte, {"FarbeA": a, "FarbeB": bb, "FarbeC": c})
    ak.inst("Rinde", ak.load(ak.MAT + "/M_Akad_Stein"), {"Tile": 45, "Detail": 0.95, "NStr": 1.6, "Streuung": 0.1, "Schmutz": 0.6, "Moos": 0.75, "RauMul": 1.2, "Ader": 0.9}, {"Tint": (0.105, 0.075, 0.056)})
    leder = ak.load(PROLOG + "/M_Prolog_Stoff")
    t = lambda n: {"Tex" + k: ak.load("/Game/Environment/Textures/Eigen/T_%s_%s" % (n, x)) for k, x in (("C", "B"), ("N", "N"), ("O", "ORM"))}
    mat, praefix = ak.MAT, ak.PRAEFIX
    ak.MAT, ak.PRAEFIX = PROLOG, "MI_Prolog_"
    ak.inst("Banner", leder, {"KU": 0.3, "KV": 0.3, "NStr": 1.0, "Kante": 0.0, "Fleck": 0.45, "Flaum": 1.0, "Streu": 0.0}, {"Tint": (0.24, 0.018, 0.035)}, t("Wolle"))
    ak.inst("Goldborte", leder, {"KU": 0.08, "KV": 0.08, "NStr": 1.4, "RauMul": 0.6, "Kante": 0.0, "Fleck": 0.4, "Metall": 0.55, "Streu": 0.0}, {"Tint": (0.85, 0.54, 0.17)}, t("Leinen"))
    ak.MAT, ak.PRAEFIX = mat, praefix
    ak.log("Hof-Materialien fertig")


def importieren():
    ziel, mat, praefix, ordner = ak.DEST, ak.MAT, ak.PRAEFIX, ak.FBX_DIR
    ak.FBX_DIR = os.path.join(SAVED, "Akademie")
    ak.do_import()
    ak.FBX_DIR, ak.DEST, ak.MAT, ak.PRAEFIX = os.path.join(SAVED, "Prolog"), PROLOG, PROLOG, "MI_Prolog_"
    ak.do_import()
    ak.DEST, ak.MAT, ak.PRAEFIX, ak.FBX_DIR = ziel, mat, praefix, ordner


class Bewuchs(ak.Bau):
    def pflanze(self, teil, x, y, z=0.0, yaw=0.0, s=1.0):
        return self.nur_ansehen(self.setze(teil, x, y, z, yaw, s, gruppe=GRUPPE), True)

    def los(self):
        self.b = self.cfg["bewuchs"]
        for a in self.eas.get_all_level_actors():
            ort = a.get_actor_location()
            alt = "Hornbeam" in a.get_actor_label() and any(math.hypot(ort.x - x, ort.y - y) < 100 for x, y in self.b["faellen"])
            if alt or str(a.get_folder_path()) == ak.FOLDER + "/" + GRUPPE:
                self.eas.destroy_actor(a)
        for schritt in (self.fassaden, self.einzeln, self.beete_fuellen, self.fugen, self.waldweg):
            schritt()
        ak.log("Hof-Bewuchs: %d Teile gesetzt" % self.n)

    def fassaden(self):
        """Ranken übernehmen die Lage des Bauteils, an dem sie wachsen."""
        folge, k = self.b["joche"], 0
        for seite in self.cfg["gebaeude"]["fluegel"]:
            (x0, y0), (dx, dy) = seite["start"], seite["schritt"]
            for i in range(seite["anzahl"]):
                art, k = folge[k % len(folge)], k + 1
                if art != "-":
                    self.pflanze("Efeu_Joch_" + art, x0 + dx * i, y0 + dy * i, 0, seite["yaw"])
        tor = next(t for t in self.cfg["gebaeude"]["einzeln"] if t["teil"] == "Torhaus")
        (x, y, z), yaw = tor["ort"], tor["yaw"]
        self.pflanze("Efeu_Tor", x, y, z, yaw)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for quer, hoch, gross in self.b["banner"]:   # Meter in der Torfassade
            self.pflanze(PROLOG + "/SM_Banner", x + c * quer * 100, y + s * quer * 100, z + hoch * 100, yaw, gross)

    def einzeln(self):
        for liste, pfad in ((self.b["teile"], ""), (self.b["holz"], PROLOG + "/SM_")):
            for p in liste:
                for x, y, yaw, s, z in p["orte"]:
                    a = self.setze(pfad + p["teil"], x, y, z, yaw, s, gruppe=GRUPPE)
                    if "Laub" in p["teil"]:
                        self.nur_ansehen(a, True)
                    if p["teil"] in ("Laub_Fallend", "Laub_Pollen"):
                        a.static_mesh_component.set_editor_property("cast_shadow", False)

    def frei(self, x, y, platz=60):
        feste = [(o[0], o[1], 90) for p in self.cfg["requisiten"] for o in p["orte"]] + self.b["frei"]
        return all(math.hypot(x - a, y - b) > r + platz for a, b, r in feste)

    def beete_fuellen(self):
        """Pflanzen wachsen in Inseln: eine Mitte, darum herum nach außen dünner. Büsche nur zum Kreuzgang hin."""
        b = self.cfg["beete"]
        (x0, x1), (y0, y1) = b["x"], b["y"]
        mitten = [(sx * self.rng.uniform(x0, x1), sy * self.rng.uniform(y0, y1)) for sx in (-1, 1) for sy in (-1, 1) for _ in range(12)]
        for teil, zahl, klein, gross, rand in self.b["streu"]:
            n = versuch = 0
            while n < zahl and versuch < zahl * 60:
                versuch += 1
                if rand:
                    x, y = self.rng.choice((-1, 1)) * self.rng.uniform(x0, x1), self.rng.choice((-1, 1)) * (y1 - abs(self.rng.gauss(40, rand * 0.4)))
                    if math.sin(x / 210.0) + 0.6 * math.sin(x / 97.0 + 2) < 0.1:   # Lücken in der Hecke
                        continue
                else:
                    mx, my = self.rng.choice(mitten)
                    x, y = self.rng.gauss(mx, 130), self.rng.gauss(my, 110)
                if self.im_beet(x, y, 30) and self.frei(x, y):
                    self.pflanze(teil, x, y, 7, self.rng.uniform(0, 360), self.rng.uniform(klein, gross))
                    n += 1

    def fugen(self):
        """Grün am Bordstein und in Pflasterfugen."""
        b, zufall = self.cfg["beete"], self.rng
        (x0, x1), (y0, y1), rad = b["x"], b["y"], b["radius"]
        for sx in (-1, 1):
            for sy in (-1, 1):
                kanten = [(x, y, 0) for y in (y0 - 16, y1 + 16) for x in range(int(x0) + 100, int(x1), 200)] + [(x, y, 90) for x in (x0 - 16, x1 + 16) for y in range(int(y0) + 100, int(y1), 200)]
                for x, y, yaw in kanten:
                    if math.hypot(x, y) > rad + 60 and zufall.random() < 0.62:
                        self.pflanze("Gras_Fuge_" + zufall.choice("AB"), x * sx, y * sy, 0, yaw + zufall.choice((0, 180)), zufall.uniform(0.7, 1.2))
        n = 0
        while n < self.b["fugen"]:
            x, y = zufall.uniform(-3900, 3900), zufall.uniform(-2500, 2500)
            if not self.im_beet(x, y, -30) and math.hypot(x, y) > 480 and math.sin(x / 300.0 + 1) * math.sin(y / 260.0) > -0.1:
                self.pflanze("Gras_Polster", x, y, 0, zufall.choice((0, 90, 180, 270)), zufall.uniform(0.5, 1.4))
                n += 1

    def am_boden(self, teil, x, y, tief=0.0, yaw=None, s=1.0, schraeg=False, fest=False):
        """Auf den Waldboden setzen; anderes als der Boden (Fels, Baum, Bauwerk) bleibt frei."""
        welt = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        t = unreal.SystemLibrary.line_trace_single(welt, unreal.Vector(x, y, 1500), unreal.Vector(x, y, -1500), unreal.TraceTypeQuery.ECC_VISIBILITY, True, [], unreal.DrawDebugTrace.NONE, True)
        t = t and t.to_tuple()
        if not t or not t[9] or "Waldboden" not in t[9].get_actor_label():
            return False
        yaw = self.rng.uniform(0, 360) if yaw is None else yaw
        a = self.setze(teil, x, y, t[4].z - tief, yaw, s, gruppe=GRUPPE)
        if a and schraeg:
            c = math.radians(yaw)
            a.set_actor_rotation(unreal.MathLibrary.make_rot_from_zx(t[7], unreal.Vector(math.cos(c), math.sin(c), 0)), False)
        if a and not fest:
            self.nur_ansehen(a, True)
        return bool(a)

    def waldweg(self):
        """Der Weg vom Ufer zum Tor: eingesunkene Platten, Wegsteine, am Rand Blumen, Farn und hohes Gras."""
        b, z, vorher = self.b["waldweg"], self.rng, self.n
        mitte = lambda x: -600 * math.sin((x - self.cfg["wald"]["ursprung_x"]) / 100 * 0.035)   # wie im Blender-Gelände
        x0, x1 = b["x"]
        for x in range(x0, x1, 92):
            for quer in (-105, 0, 105):
                if z.random() < b["platten"] - 0.18 * (quer != 0):   # Lücken: der Wald holt sich den Weg zurück
                    xx = x + z.uniform(-14, 14) + (46 if quer == 0 else 0)
                    self.am_boden("Weg_Platte_" + z.choice("ABCDE"), xx, mitte(xx) + quer + z.uniform(-12, 12), z.uniform(1.0, 3.0), z.choice((0, 180)) + z.uniform(-15, 15), z.uniform(0.88, 1.05), True)
        for x, seite in b["steine"]:
            self.am_boden("Weg_Stein", x, mitte(x) + seite * 235, 4, z.uniform(70, 110), z.uniform(0.95, 1.2), fest=True)
        for teil, zahl, klein, gross, nah, fern in b["rand"]:
            inseln = [(z.uniform(x0, x1), z.choice((-1, 1))) for _ in range(max(3, zahl // 7))]
            n = versuch = 0
            while n < zahl and versuch < zahl * 20:
                versuch += 1
                mx, seite = z.choice(inseln)
                x = z.gauss(mx, 150)
                if x0 < x < x1:
                    n += self.am_boden(teil, x, mitte(x) + seite * z.uniform(nah, fern), 2, None, z.uniform(klein, gross))
        ak.log("Waldweg: %d Teile" % (self.n - vorher))


was = sys.argv[1:] or ["material", "import", "setzen"]
if "material" in was:
    material()
if "import" in was:
    importieren()
if "setzen" in was:
    karte = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    karte.load_level(ak.MAP_PATH)
    Bewuchs().los()
    karte.save_current_level()
