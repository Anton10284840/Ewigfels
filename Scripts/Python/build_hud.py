"""Bilder der Anzeige (Runensteine, Licht, Runenkreis) nach /Game/UI/HUD holen.

Vorher: python Scripts/Tools/hud_runen.py <Ordner>, python Scripts/Tools/hud_riss.py <Ordner>, dann Blender mit Scripts/Blender/hud_steine.py, Reihen zu T_HUD_Steine.png zusammensetzen.
Ordner steht in der Umgebungsvariable HUD_BILDER.
"""
import os

import unreal

ORDNER = os.environ.get("HUD_BILDER") or os.path.abspath(os.path.join(unreal.Paths.project_dir(), ".lokal/hud"))
LICHT = ("T_HUD_Rune", "T_HUD_Schein", "T_HUD_KreisLicht")

auftraege = []
for name in ("T_HUD_Steine", "T_HUD_Kreis", "T_HUD_Riss", *LICHT):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = os.path.join(ORDNER, name + ".png"), "/Game/UI/HUD", name
    t.automated = t.replace_existing = t.save = True
    auftraege.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(auftraege)
for t in auftraege:
    tex = unreal.load_asset("/Game/UI/HUD/" + t.destination_name)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
    tex.set_editor_property("srgb", True)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SHARPEN2)
    tex.set_editor_property("never_stream", True)
    unreal.EditorAssetLibrary.save_loaded_asset(tex)
    print("HUDBILD", t.destination_name, tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
