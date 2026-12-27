"""
Tiere aus Scripts/Blender/tiere.py (Saved/Tiere/<Name>/SK_*.fbx, A_*.fbx) nach /Game/Characters/Tiere/<Name> holen: Netz mit Nanite, Ragdoll-Körper, Bewegungen, Material.
Aufruf im Editor: build_tiere.py <Name> ... [nurbewegung]
"""
import glob
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
alt_argv, sys.argv = sys.argv, ["x", "nichts"]
import build_akademie as ak  # noqa: E402

sys.argv = alt_argv
eal, tools = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()
ZIEL = "/Game/Characters/Tiere"
QUELLE = os.path.join(unreal.SystemLibrary.get_project_directory(), "Saved", "Tiere")
ak.MAT = ZIEL + "/Materialien"

# Farbe steckt fertig in den UV-Sätzen (sRGB), siehe tiere.py. Nässe dunkelt das Fell und macht es glänzend.
TIER = """
float3 c = pow(saturate(float3(RG, B.x)), 2.2) * Hell;
c += Boden * exp(-c / max(Boden, 0.0001)) * (0.5 + 0.5 * c / max(max(c.r, max(c.g, c.b)), 0.002));   // echter Stoff ist nie ganz schwarz, sonst bleibt in Räumen nur ein Umriss
Rout = lerp(Rau, 0.22, Wet * 0.6);
float rand = pow(1 - saturate(dot(normalize(N), normalize(V))), 3) * (0.65 + 0.35 * sin(T * 5 + Hoehe * 0.09));
float hoch = max(c.r, max(c.g, c.b)), satt = (hoch - min(c.r, min(c.g, c.b))) / max(hoch, 0.001);
float ader = smoothstep(0.80, 0.93, satt) * smoothstep(0.22, 0.45, hoch) * (0.8 + 0.2 * sin(T * 1.7 + Hoehe * 0.02));
Eout = c * (Glut + Ader * ader + Glow * (1 - B.y)) + Geist * rand;   // B.y: Leuchtmaske der festen Wesen (tier_fest.py), bei allen anderen 1
return c * lerp(1, 0.6, Wet);
"""


def material(name, rau, spec, glut=0.0, zweiseitig=False, hell=1.0, geist=(0, 0, 0), ader=0.0, boden=0.0):
    """geist: Farbe des flimmernden Umrisses für Wesen aus dem Nachbild; ader: Leuchten der kräftig bunten Stellen (Glutadern, Leuchtblasen)"""
    g = ak.Graph(name)
    g.m.set_editor_property("used_with_skeletal_mesh", True)
    g.m.set_editor_property("two_sided", zweiseitig)
    wet = (g.node("CollectionParameter", collection=unreal.load_asset("/Game/Environment/Materials/MPC_Weather"), parameter_name="Wetness"), "")
    p, hoehe = g.node("TruncateLWC", -700), g.node("ComponentMask", -500, r=False, g=False, b=True, a=False)
    g.link(g.node("WorldPosition"), p, "")
    g.link(p, hoehe, "")
    c = g.custom(TIER, {"RG": (g.node("TextureCoordinate", coordinate_index=0), ""), "B": (g.node("TextureCoordinate", coordinate_index=1), ""), "Hell": g.scalar("Hell", hell), "Rau": g.scalar("Rau", rau), "Wet": wet, "Glut": g.scalar("Glut", glut), "Ader": g.scalar("Ader", ader), "Boden": g.scalar("Boden", boden), "Glow": g.scalar("Glow", 0.0),
                        "Geist": g.farbe("Geist", geist), "N": (g.node("PixelNormalWS"), ""), "V": (g.node("CameraVectorWS"), ""), "T": (g.node("Time"), ""), "Hoehe": (hoehe, "")}, {"Rout": 1, "Eout": 3})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Rout", "MP_ROUGHNESS"), ("Eout", "MP_EMISSIVE_COLOR")):
        g.out(c, pin, p)
    g.out(g.scalar("Spec", spec)[0], "", "MP_SPECULAR")
    return g.fertig()


def aufgabe(datei, ziel, ui):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.options = datei, ziel, ui
    t.automated, t.replace_existing, t.save = True, True, False
    tools.import_asset_tasks([t])


def netz(name, stoffe):
    ordner = "%s/%s" % (ZIEL, name)
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=True, import_animations=False, import_materials=False, import_textures=False, create_physics_asset=False,
                     automated_import_should_detect_type=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH).items():
        ui.set_editor_property(k, v)
    d = ui.skeletal_mesh_import_data
    d.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    aufgabe(os.path.join(QUELLE, name, "SK_%s.fbx" % name), ordner, ui)
    m = unreal.load_asset("%s/SK_%s" % (ordner, name))
    liste = []
    for s in m.materials:
        s.set_editor_property("material_interface", stoffe[str(s.material_slot_name).split(".")[0]])
        liste.append(s)
    m.set_editor_property("materials", liste)
    n = m.get_editor_property("nanite_settings")
    n.set_editor_property("enabled", True)
    n.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)   # kleines Ersatznetz für Raytracing
    n.set_editor_property("fallback_percent_triangles", 0.04)
    m.set_editor_property("nanite_settings", n)
    pa = "%s/PA_%s" % (ordner, name)
    if not eal.does_asset_exist(pa):                             # Ragdoll-Körper am Netz bauen und umbenennen
        neu = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).create_physics_asset(m, True)
        eal.rename_loaded_asset(neu, pa)
    m.set_editor_property("physics_asset", unreal.load_asset(pa))
    koerper = [str(b.get_editor_property("bone_name")) for b in (unreal.find_object(unreal.load_asset(pa), "SkeletalBodySetup_%d" % i) for i in range(80)) if b]
    eal.save_directory(ordner, only_if_is_dirty=False)
    unreal.log("TIERE %s Netz, Grenzen %s, Körper %d: %s" % (name, m.get_bounds().box_extent, len(koerper), ",".join(koerper)))
    return m


def bewegungen(name):
    ordner = "%s/%s" % (ZIEL, name)
    skelett = unreal.load_asset("%s/SK_%s" % (ordner, name)).get_editor_property("skeleton")
    for datei in sorted(glob.glob(os.path.join(QUELLE, name, "A_*.fbx"))):
        ui = unreal.FbxImportUI()
        for k, v in dict(import_animations=True, import_mesh=False, import_materials=False, import_textures=False, automated_import_should_detect_type=False,
                         skeleton=skelett, mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION).items():
            ui.set_editor_property(k, v)
        ui.anim_sequence_import_data.set_editor_property("import_bone_tracks", True)
        ui.anim_sequence_import_data.set_editor_property("remove_redundant_keys", False)
        aufgabe(datei, ordner, ui)
        a = unreal.load_asset("%s/%s" % (ordner, os.path.basename(datei)[:-4]))
        eal.save_loaded_asset(a)
        unreal.log("TIERE %s %.2f s" % (a.get_name(), a.get_play_length()))


def fest(namen):
    """Wesen ohne Skelett (tier_fest.py): ersetzt SM_Kreatur_<Name>; Glow setzt das Spiel beim Ausholen."""
    ak.FBX_DIR, ak.DEST = os.path.join(QUELLE + "Fest"), "/Game/Environment/Kreaturen"
    stoff = material("M_Tier_Pilz", 0.42, 0.45, hell=1.25)
    for n in namen:                                              # frisch anlegen, sonst bleibt der alte Materialplatz vorn und die Farbe fehlt
        if eal.does_asset_exist("%s/SM_Kreatur_%s" % (ak.DEST, n)):
            eal.delete_asset("%s/SM_Kreatur_%s" % (ak.DEST, n))
    ak.do_import()
    for n in namen:
        m = unreal.load_asset("%s/SM_Kreatur_%s" % (ak.DEST, n))
        m.set_material(0, stoff)
        eal.save_loaded_asset(m, only_if_is_dirty=False)
        unreal.log("TIERE fest %s, Grenzen %s" % (n, m.get_bounds().box_extent))


unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
arg = sys.argv[1:]
if "fest" in arg:
    fest([a for a in arg if a != "fest"])
    arg = ["nurbewegung"]
if "nurbewegung" not in arg:
    STOFFE = {"TierHaut": material("M_Tier_Haut", 0.55, 0.35), "TierFell": material("M_Tier_Fell", 0.62, 0.25, zweiseitig=True), "TierAuge": material("M_Tier_Auge", 0.06, 0.6, glut=0.10)}
    TUERKIS = (0.05, 1.3, 0.9)
    GEIST = {"TierHaut": material("M_Tier_Geist_Haut", 0.5, 0.35, hell=0.7, geist=TUERKIS), "TierFell": material("M_Tier_Geist_Fell", 0.55, 0.25, zweiseitig=True, hell=0.7, geist=TUERKIS), "TierAuge": material("M_Tier_Geist_Auge", 0.06, 0.6, glut=2.5)}
    GLUT = {**STOFFE, "TierHaut": material("M_Tier_Glut_Haut", 0.55, 0.35, hell=1.4, ader=3.5)}
    SUMPF = {**STOFFE, "TierHaut": material("M_Tier_Sumpf_Haut", 0.34, 0.45, hell=1.15, ader=1.3)}
    GLAS = {**STOFFE, "TierHaut": material("M_Tier_Glas_Haut", 0.24, 0.6, hell=1.1, ader=0.6)}
    EIGEN = {"Echohund": GEIST, "Erzkriecher": GLUT, "Moorlicht_Unke": SUMPF, "Moorkoenigin": SUMPF, "Glasnatter": GLAS}
for tier in [a for a in arg if a != "nurbewegung"]:
    if "nurbewegung" not in arg:
        netz(tier, EIGEN.get(tier, STOFFE))
    bewegungen(tier)
