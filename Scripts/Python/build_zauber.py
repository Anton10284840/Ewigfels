"""
Bildfolgen und Formen der Zauber importieren (/Game/VFX/Neu/Sim und /Formen), danach Materialien und Niagara-Systeme bauen.
Vorher in Blender: zauber_sim.py (explosion, flamme, rauch, welle) und zauber_formen.py -> Saved/Zauber.
Aufruf im Editor: py Scripts/Python/build_zauber.py; Umgebungsvariable EWIGFELS_VFX="glutweise frostweise" baut nur diese, NURFX=1 ohne Import.
"""
import os

import unreal

QUELLE = os.path.join(unreal.SystemLibrary.get_project_directory(), "Saved", "Zauber")
SIM, FORMEN = "/Game/VFX/Neu/Sim", "/Game/VFX/Neu/Formen"


def auftrag(datei, ziel, optionen=None):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.options = os.path.join(QUELLE, datei), ziel, optionen
    t.automated, t.replace_existing, t.save = True, True, True
    return t


def importieren():
    dateien = sorted(os.listdir(QUELLE))
    bilder = [f for f in dateien if f.startswith("T_Fx_") and f.endswith(".png")]
    formen = [f for f in dateien if f.endswith(".fbx")]
    auftraege = [auftrag(f, SIM) for f in bilder]
    for f in formen:
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=True, import_as_skeletal=False, import_animations=False, import_materials=False, import_textures=False,
                         mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH).items():
            ui.set_editor_property(k, v)
        d = ui.static_mesh_import_data
        for k, v in dict(combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=False, remove_degenerates=False,
                         vertex_color_import_option=unreal.VertexColorImportOption.REPLACE,
                         normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
            d.set_editor_property(k, v)
        auftraege.append(auftrag(f, FORMEN, ui))
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(auftraege)
    for f in bilder:
        tex = unreal.load_asset(SIM + "/" + f[:-4])
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_EFFECTS)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
    for f in formen:
        m = unreal.load_asset(FORMEN + "/" + f[:-4])
        unreal.log("[Zauber] %s %s" % (f[:-4], m.get_bounding_box() if m else "FEHLT"))


if not os.environ.get("NURFX"):
    importieren()
unreal.SystemLibrary.execute_console_command(None, "Ewigfels.FX.Neu " + ("" if os.environ.get("NURFX") else "materialien ") + os.environ.get("EWIGFELS_VFX", ""))
