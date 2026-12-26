"""Köpfe, Hautbilder und Haarkarten der MetaHuman-Vorlagen (Optional-Inhalte des Plugins MetaHumanCharacter) nach Saved/MH ausgeben.

    MHN=Mateo,Vivian (Umgebungsvariable, leer = alle)  py Scripts/Python/mh_ausgeben.py [koepfe] [haare]
Läuft ohne Anmeldung: nur Ausgabe der mitgelieferten Vorlagen, kein Auto-Rig. Weiter mit Scripts/Blender/figur_mh.py.
"""
import json
import os
import sys

import unreal

E, R = unreal.EditorAssetLibrary, unreal.RenderingLibrary
ZIEL = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "MH/"
PLUGIN, ROH = "/MetaHumanCharacter/Optional/", "/Game/MetaHumans/Roh"
BILDER = ("BASECOLOR", "NORMAL", "CAVITY")


def fbx(objekt, name, art):
    o = unreal.FbxExportOption()
    o.collision, o.level_of_detail, o.vertex_color = False, False, False
    t = unreal.AssetExportTask()
    t.object, t.filename, t.automated, t.prompt, t.replace_identical, t.options, t.exporter = objekt, ZIEL + name + ".fbx", True, False, True, o, art
    unreal.log("[MH] %s %s" % (name, unreal.Exporter.run_asset_export_task(t)))


def bild(textur, name):
    """Berechnete Texturen haben keine Quelldaten: auf eine Leinwand zeichnen."""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    g, f = textur.blueprint_get_size_x(), unreal.TextureRenderTargetFormat
    rt = R.create_render_target2d(w, g, g, f.RTF_RGBA8_SRGB if textur.get_editor_property("srgb") else f.RTF_RGBA8)
    leinwand, _, k = R.begin_draw_canvas_to_render_target(w, rt)
    leinwand.draw_texture(textur, unreal.Vector2D(0, 0), unreal.Vector2D(g, g), unreal.Vector2D(0, 0), unreal.Vector2D(1, 1), unreal.LinearColor(1, 1, 1, 1), unreal.BlendMode.BLEND_OPAQUE)
    R.end_draw_canvas_to_render_target(w, k)
    R.export_render_target(w, rt, ZIEL, name + ".png")


def koepfe(namen):
    s = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    for n in namen:
        kopie = "/Game/MetaHumans/Vorlagen/" + n.replace("-", "_")
        if not E.does_asset_exist(kopie):
            E.duplicate_asset(PLUGIN + "Presets/" + n, kopie)
        c = unreal.load_asset(kopie)
        if not s.try_add_object_to_edit(c):
            unreal.log_error("[MH] nicht bearbeitbar: " + n)
            continue
        g = unreal.MetaHumanGeometryExportParams()
        g.project_path, g.head_skeletal_mesh, g.body_skeletal_mesh, g.full_body_skeletal_mesh, g.overwrite_existing_assets = ROH, True, False, False, True
        unreal.MetaHumanCharacterExportBlueprintLibrary.export_geometry(c, g)
        for art, t in c.get_editor_property("synthesized_face_textures").items():
            art = str(art).split(".")[-1].split(":")[0]
            if t and art in BILDER:
                bild(t, "%s_%s" % (n, art))
        s.remove_object_to_edit(c)
        k = n.replace("-", "_") + "_Head"
        fbx(unreal.load_asset("%s/%s" % (ROH, k)), k, unreal.SkeletalMeshExporterFBX())


def haare():
    os.makedirs(ZIEL + "Haar", exist_ok=True)
    for k in ("MH_Groom_Head", "SKM_Groom_Head_Legacy01", "SKM_Groom_Head_Legacy02"):   # Köpfe, auf denen Epic die Haare gebaut hat
        fbx(unreal.load_asset(PLUGIN + "Grooms/GroomMesh/" + k), "Haar/" + k, unreal.SkeletalMeshExporterFBX())
    auf = {}   # Frisur -> Kopf, auf dem sie sitzt
    for a in E.list_assets(PLUGIN + "Grooms/Bindings", recursive=True):
        o = unreal.load_asset(a)
        if isinstance(o, unreal.GroomBindingAsset) and o.get_editor_property("source_skeletal_mesh"):
            auf[a.split(".")[-1].removesuffix("_Binding")] = o.get_editor_property("source_skeletal_mesh").get_name()
    with open(ZIEL + "Haar/bindungen.json", "w") as f:
        json.dump(auf, f, indent=1)
    for a in E.list_assets(PLUGIN + "Grooms/GroomAssets", recursive=True):
        n = a.split(".")[-1]
        if n.endswith(("_CardsMesh_Group0_LOD0", "_CardsMesh_Group1_LOD0")):
            fbx(unreal.load_asset(a), "Haar/" + n, unreal.StaticMeshExporterFBX())
        elif n.endswith(("_CardsAtlas_Attribute", "_CardsAtlas_Tangent")):
            t = unreal.AssetExportTask()
            t.object, t.filename, t.automated, t.prompt, t.replace_identical = unreal.load_asset(a), ZIEL + "Haar/" + n + ".png", True, False, True
            unreal.Exporter.run_asset_export_task(t)


os.makedirs(ZIEL, exist_ok=True)
was = [a for a in sys.argv[1:] if a in ("koepfe", "haare")] or ["koepfe", "haare"]
if "koepfe" in was:
    koepfe(os.environ["MHN"].split(",") if os.environ.get("MHN") else [a.split(".")[-1] for a in E.list_assets(PLUGIN + "Presets")])
if "haare" in was:
    haare()
