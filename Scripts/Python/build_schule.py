"""
Schulräume (M102, M103): Materialien und Modelle aus Scripts/Blender/schule_bauteile.py nach /Game/Environment/Schule.
Vorher: blender -b --factory-startup -P Scripts/Blender/schule_bauteile.py -- <Projekt>/Saved/Schule
Braucht die Materialien aus build_akademie.py und build_prolog.py.

Im Editor (Cmd):  py "<Projekt>/Scripts/Python/build_schule.py" [material] [import]     (ohne Angabe: beides)
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.project_dir(), "Scripts", "Python"))
import build_akademie as ak  # noqa: E402

ZIEL, PROLOG, AKADEMIE = "/Game/Environment/Schule", "/Game/Environment/Prolog", "/Game/Environment/Materials"
TEX = "/Game/Environment/Textures/Eigen"


def stein_innen():
    """Wie die Mauern im Hof, aber ohne Regen, Pfützen und Schmutz vom Boden her."""
    code = ak.STEIN
    for alt, neu in (("float nass = Wet *", "float nass = 0 * Wet *"), ("saturate(1 - P.z / 230)", "0")):
        if alt not in code:
            ak.warn("Steinmaterial hat sich geändert, '%s' fehlt" % alt)
        code = code.replace(alt, neu)
    return ak.mat_stein("M_Schule_Stein", code, True)


def material():
    stein = stein_innen()
    stoff, licht = ak.load(PROLOG + "/M_Prolog_Stoff"), ak.load(PROLOG + "/M_Prolog_Licht")
    t = lambda n: {"Tex" + k: ak.load("%s/T_%s_%s" % (TEX, n, a)) for k, a in (("C", "B"), ("N", "N"), ("O", "ORM"))}
    putz, wolle, leinen = t("Putz"), t("Wolle"), t("Leinen")

    innen = {"Moos": 0.0, "Schmutz": 0.12, "Ader": 0.95}
    for n, scal, tint in (
            ("Mauer", {"Tile": 210, "Detail": 0.75, "NStr": 0.8, "Streuung": 0.26}, (0.33, 0.295, 0.24)),
            ("Werkstein", {"Tile": 160, "Detail": 0.45, "NStr": 0.4, "Streuung": 0.12}, (0.47, 0.42, 0.335)),
            ("Fuge", {"Tile": 120, "Detail": 0.6, "NStr": 0.5}, (0.14, 0.125, 0.105)),
            ("Fliese", {"Tile": 190, "Detail": 0.6, "NStr": 0.35, "Streuung": 0.24, "RauMul": 0.6}, (0.34, 0.295, 0.235)),
            ("FlieseDunkel", {"Tile": 190, "Detail": 0.6, "NStr": 0.35, "Streuung": 0.2, "RauMul": 0.5}, (0.065, 0.07, 0.092))):
        ak.inst(n, stein, dict(innen, **scal), {"Tint": tint})

    glatt = {"KU": 0.45, "KV": 0.45, "Grau": 1.0, "Kante": 0.6, "Fleck": 0.5}
    for n, scal, tint in (
            ("Himmelputz", {"KU": 2.0, "KV": 2.0, "NStr": 1.2, "RauMul": 1.0, "Kante": 0.0}, (0.018, 0.035, 0.11)),
            ("Blattgold", {"NStr": 0.4, "RauMul": 0.35, "Metall": 1.0, "Rost": 0.15}, (0.95, 0.66, 0.24)),
            ("Kreide", {"NStr": 0.5, "Kante": 0.0}, (0.78, 0.84, 0.84)),
            ("Tinte", {"NStr": 0.1, "Kante": 0.0, "RauMul": 0.5}, (0.015, 0.018, 0.05)),
            ("Bronze", {"NStr": 0.5, "RauMul": 0.42, "Metall": 1.0, "Rost": 0.5}, (0.46, 0.27, 0.11)),
            ("Kupfer", {"NStr": 0.35, "RauMul": 0.3, "Metall": 1.0, "Rost": 0.3}, (0.80, 0.36, 0.19)),
            ("Gebaeck", {"KU": 0.2, "KV": 0.2, "NStr": 1.4, "RauMul": 0.8, "Kante": 0.8}, (0.58, 0.31, 0.11)),
            ("Rosine", {"NStr": 1.5, "RauMul": 0.6, "Kante": 0.0}, (0.05, 0.02, 0.03)),
            ("Apfel", {"NStr": 0.1, "RauMul": 0.28, "Kante": 0.0, "Fleck": 0.8}, (0.46, 0.045, 0.02)),
            ("Birne", {"NStr": 0.2, "RauMul": 0.4, "Kante": 0.0, "Fleck": 0.8}, (0.46, 0.42, 0.08)),
            ("Pflaume", {"NStr": 0.15, "RauMul": 0.45, "Kante": 0.0, "Fleck": 0.8}, (0.12, 0.035, 0.15)),
            ("Putzweiss", {"NStr": 0.3, "Kante": 0.0}, (0.82, 0.80, 0.74))):
        ak.inst(n, stoff, dict(glatt, **scal), {"Tint": tint}, putz)

    tuch = {"KU": 0.3, "KV": 0.3, "NStr": 1.0, "Kante": 0.0, "Fleck": 0.45, "Flaum": 1.0, "Streu": 0.0}
    for n, tint in (("StoffAschenhain", (0.52, 0.11, 0.025)), ("StoffSilberquell", (0.03, 0.075, 0.28)), ("StoffSturmkamm", (0.20, 0.215, 0.25)),
                    ("StoffMoosgrund", (0.06, 0.14, 0.04)), ("StoffUniform", (0.035, 0.04, 0.065))):
        ak.inst(n, stoff, tuch, {"Tint": tint}, wolle)
    ak.inst("Leinensack", stoff, dict(tuch, NStr=1.5, Flaum=0.4), {"Tint": (0.46, 0.35, 0.21)}, leinen)
    ak.inst("Goldborte", stoff, dict(tuch, KU=0.08, KV=0.08, NStr=1.4, RauMul=0.6, Metall=0.55, Flaum=0.0), {"Tint": (0.85, 0.54, 0.17)}, leinen)

    ak.inst("Kristall", licht, {"Glow": 2.6, "Rau": 0.08}, {"Farbe": (1.0, 0.80, 0.50)})
    ak.inst("Runenlicht", licht, {"Glow": 7.0}, {"Farbe": (0.40, 0.82, 1.0)})
    for n, farbe in (("Gold", (1.0, 0.60, 0.14)), ("Blau", (0.035, 0.11, 0.75)), ("Rot", (0.80, 0.045, 0.025)), ("Gruen", (0.05, 0.42, 0.11)), ("Tuerkis", (0.04, 0.48, 0.58))):
        ak.inst("Bunt" + n, licht, {"Art": 1.0, "Glow": 1.5, "Rau": 0.12}, {"Farbe": farbe})
    ak.log("Materialien fertig")


def slots(mesh):
    """Eigenes Material, sonst das aus dem Prolog, sonst das der Akademie."""
    for i, s in enumerate(mesh.get_editor_property("static_materials")):
        name = str(s.get_editor_property("imported_material_slot_name")) or str(s.get_editor_property("material_slot_name"))
        pfad = next((p for p in (ZIEL + "/MI_Schule_" + name, PROLOG + "/MI_Prolog_" + name, AKADEMIE + "/MI_Akad_" + name) if ak.eal.does_asset_exist(p)), None)
        if pfad:
            mesh.set_material(i, unreal.load_asset(pfad))
        else:
            ak.warn("%s: kein Material für %s" % (mesh.get_name(), name))


ak.DEST = ak.MAT = ZIEL
ak.PRAEFIX = "MI_Schule_"
ak.FBX_DIR = os.path.abspath(os.path.join(unreal.Paths.project_saved_dir(), "Schule"))
ak.assign_slots = slots
was = sys.argv[1:] or ["material", "import"]
if "material" in was:
    material()
if "import" in was:
    ak.do_import()
