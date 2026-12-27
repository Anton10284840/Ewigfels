"""Baut die menschlichen Gegner in Unreal ein -> /Game/Characters/Gegner.

Im Editor:  py Scripts/Python/build_gegner.py [material] [netz] [bewegung] [nur=<Name,…>]   (ohne Angabe: alles)
Quelle: Saved/Figur/SK_Gegner_<Name>.fbx (Scripts/Blender/figur_gegner.py), Saved/Gegner/*.json (Scripts/Tools/gegner_posen.py).
"""
import glob
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import build_akademie as ak  # noqa: E402
import build_figur as bf  # noqa: E402

ZIEL = "/Game/Characters/Gegner"
MAT = ZIEL + "/Materials"
FIGUR = bf.MAT
EIGEN = "/Game/Environment/Textures/Eigen"
SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
eal, mel, tools = ak.eal, ak.mel, ak.tools
UEFN = "/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin"

# Wollstoff: UV in Metern, zweiter UV-Satz = wie frei das Stück hängt
WOLLE = ak.RAUSCH + """
float2 u = UV * Dichte; float3 q = P / 9;
float3 c = Texture2DSample(TexC, TexCSampler, u).rgb; float hell = dot(c, 0.333);
float4 n = Texture2DSample(TexN, TexNSampler, u); float2 nx = n.xy * 2 - 1; float3 o = Texture2DSample(TexO, TexOSampler, u).rgb;
float gross = R.f(q), fein = R.n(P * 2.3);
float saum = saturate((95 - P.z) / 60);                                   // unten Straßenschmutz
float schmutz = smoothstep(0.35, 0.75, gross * 0.6 + saum * 0.75);
float3 col = Tint * lerp(0.55, 1.45, saturate(hell * 1.6)) * lerp(0.72, 1.25, gross);
col = lerp(col, float3(0.055, 0.043, 0.030), schmutz * Schmutz);
float rand = pow(1 - saturate(abs(dot(normalize(N), normalize(V)))), 3.0);
col += Tint * rand * 0.9 * (1 - Wet * 0.7);                                // feiner Flor am Umriss
Nout = normalize(float3(nx * NStr, 1));
Rout = lerp(lerp(0.88, 0.97, fein), 0.42, Wet * 0.75);
Oout = lerp(0.55, 1, o.r);
return saturate(col) * lerp(1, 0.55, Wet);
"""
WIND = """
float t = T * 1.6 + dot(WP.xy, 0.010); float s = Frei * Frei * Wind;
return float3(sin(t) + 0.5 * sin(t * 2.3 + P.x * 0.11 + P.z * 0.05), cos(t * 0.83 + P.x * 0.09) + 0.4 * sin(t * 2.9 + P.z * 0.08), 0.2 * sin(t * 1.9)) * s;
"""
PORZELLAN = ak.RAUSCH + """
// Haarrisse in der Glasur: Abstand zur Zellgrenze
float3 p = P * 0.62 + (R.n(P * 0.9) - 0.5) * 0.7; float3 z = floor(p); float a = 9, b = 9;
for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) for (int k = -1; k <= 1; k++) {
  float3 g = z + float3(i, j, k); float3 m = g + float3(R.h(g), R.h(g + 17.3), R.h(g + 41.7)); float d = length(m - p); if (d < a) { b = a; a = d; } else if (d < b) b = d; }
float nah = saturate(1.4 - fwidth(p.x) * 14);
float riss = (1 - smoothstep(0.0, 0.045, b - a)) * smoothstep(0.42, 0.62, R.f(P / 6 + 3)) * nah;
float fleck = R.f(P / 4.5), unten = saturate((154 - P.z) / 9);
float3 col = Tint * lerp(0.90, 1.04, fleck);
col = lerp(col, Tint * float3(0.62, 0.50, 0.36), saturate(unten * 0.35 + smoothstep(0.55, 0.85, fleck) * 0.4));   // vergilbt und angefasst
col = lerp(col, float3(0.10, 0.07, 0.05), riss * 0.65);
Rout = lerp(0.16, 0.36, fleck) + riss * 0.3;
return col;
"""


def wolle():
    g = bf.Graph("M_Gegner_Wolle", zweiseitig=True)
    g.m.set_editor_property("used_with_nanite", True)
    t = lambda art: ak.load("%s/T_Wolle_%s" % (EIGEN, art))
    p = g.fest("Position")
    c = g.custom(WOLLE, {"UV": (g.node("TextureCoordinate"), ""), "P": p, "N": (g.node("VertexNormalWS"), ""), "V": (g.node("CameraVectorWS"), ""), "Tint": g.farbe("Tint", (.05, .052, .06)), "Dichte": g.scalar("Dichte", 3.2),
                         "TexC": g.textur("TexC", t("B"), "c"), "TexN": g.textur("TexN", t("N"), "n"), "TexO": g.textur("TexO", t("ORM"), "m"), "NStr": g.scalar("NStr", 1.2), "Schmutz": g.scalar("Schmutz", .6), "Wet": g.wetter("Wetness")},
                 {"Nout": 3, "Rout": 1, "Oout": 1})
    for pin, prop in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS"), ("Oout", "MP_AMBIENT_OCCLUSION")):
        g.out(c, pin, prop)
    g.out(g.scalar("Spec", .25)[0], "", "MP_SPECULAR")
    frei = g.node("ComponentMask", -500, r=True, g=False, b=False, a=False)
    g.link(g.node("TextureCoordinate", coordinate_index=1), frei, "")
    g.out(g.custom(WIND, {"P": (g.node("PreSkinnedPosition"), ""), "WP": (g.node("WorldPosition"), ""), "T": (g.node("Time"), ""), "Frei": (frei, ""), "Wind": g.scalar("Wind", 3.0)}, {}), "", "MP_WORLD_POSITION_OFFSET")
    return g.fertig()


def materialien():
    ak.MAT = MAT
    m = wolle()
    g = bf.Graph("M_Gegner_Porzellan")
    g.m.set_editor_property("used_with_nanite", True)
    c = g.custom(PORZELLAN, {"P": g.fest("Position"), "Tint": g.farbe("Tint", (.70, .67, .61))}, {"Rout": 1})
    g.out(c, "return", "MP_BASE_COLOR"); g.out(c, "Rout", "MP_ROUGHNESS"); g.out(g.scalar("Spec", .5)[0], "", "MP_SPECULAR")
    porzellan = g.fertig()
    g = bf.Graph("M_Gegner_Gold")
    g.m.set_editor_property("used_with_nanite", True)
    g.out(g.farbe("Tint", (.95, .58, .18))[0], "", "MP_BASE_COLOR"); g.out(g.scalar("Metall", 1)[0], "", "MP_METALLIC"); g.out(g.scalar("Rau", .24)[0], "", "MP_ROUGHNESS")
    glut = g.node("Multiply", -500)
    g.link(g.farbe("Glut", (1, .45, .10))[0], glut, "A"); g.link(g.scalar("Staerke", .5)[0], glut, "B")
    g.out(glut, "", "MP_EMISSIVE_COLOR")
    gold = g.fertig()
    for n in ("M_Figur_AugeL", "M_Figur_AugeR", "M_Figur_Leder"):          # Nanite-Körper tragen auch Augen und Handschuhe
        x = ak.load(FIGUR + "/" + n)
        if not x.get_editor_property("used_with_nanite"):
            x.set_editor_property("used_with_nanite", True)
            mel.recompile_material(x)
            eal.save_loaded_asset(x)
    def inst(name, eltern, scal=None, vec=None):
        p = "%s/MI_Gegner_%s" % (MAT, name)
        mi = unreal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset("MI_Gegner_" + name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.clear_all_material_instance_parameters(mi)
        mel.set_material_instance_parent(mi, eltern)
        for k, v in (scal or {}).items():
            mel.set_material_instance_scalar_parameter_value(mi, k, v)
        for k, v in (vec or {}).items():
            mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v, 1))
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
    inst("Wolle", m, {"Wind": 1.6, "Schmutz": .45, "NStr": 2.0}, {"Tint": (.040, .043, .054)})
    inst("Umhang", m, {"Wind": 4.0, "Schmutz": .8, "NStr": 1.8}, {"Tint": (.024, .026, .034)})
    inst("Futter", m, {"Wind": 0, "Schmutz": .1}, {"Tint": (.016, .016, .020)})
    inst("Handschuh", ak.load(FIGUR + "/M_Figur_Leder"), None, {"Tint": (.016, .014, .013), "Dye3": (.03, .025, .02)})
    inst("Maske", porzellan)
    inst("Gold", gold)
    ak.log("Gegner-Materialien fertig")


FREMD = {"Haut": FIGUR + "/MI_Figur_Haut_Kopf_06", "AugeL": FIGUR + "/M_Figur_AugeL", "AugeR": FIGUR + "/M_Figur_AugeR", "Kostuem": "/Game/Characters/Tiere/Materialien/M_Tier_Stoff"}


def netze(nur):
    for datei in sorted(glob.glob(os.path.join(SAVED, "Figur", "SK_Gegner_*.fbx"))):
        n = os.path.basename(datei)[:-4]
        if nur and n[10:] not in nur:
            continue
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=True, import_as_skeletal=True, import_animations=False, import_materials=False, import_textures=False, create_physics_asset=False,
                         mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, skeleton=unreal.load_asset(bf.SKELETT)).items():
            ui.set_editor_property(k, v)
        d = ui.skeletal_mesh_import_data
        for k, v in dict(normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, update_skeleton_reference_pose=False, use_t0_as_ref_pose=False, preserve_smoothing_groups=True, import_morph_targets=False).items():
            d.set_editor_property(k, v)
        a = unreal.AssetImportTask()
        a.filename, a.destination_path, a.options = datei, ZIEL, ui
        a.automated, a.replace_existing, a.save = True, True, False
        tools.import_asset_tasks([a])
        m = ak.load("%s/%s" % (ZIEL, n))
        liste = []
        for s in m.materials:
            slot = str(s.material_slot_name).split(".")[0]
            s.material_interface = ak.load(FREMD.get(slot, "%s/MI_Gegner_%s" % (MAT, slot)))
            liste.append(s)
        m.set_editor_property("materials", liste)
        nan = m.get_editor_property("nanite_settings")
        for k, v in dict(enabled=True, fallback_target=unreal.NaniteFallbackTarget.PERCENT_TRIANGLES, fallback_percent_triangles=0.012).items():
            nan.set_editor_property(k, v)
        m.set_editor_property("nanite_settings", nan)
        eal.save_loaded_asset(m)
        b = m.get_bounds()
        unreal.log("GEGNER %s h=%.0f mats=%s" % (n, b.box_extent.z * 2, [(str(x.material_slot_name), x.material_interface.get_name() if x.material_interface else "-") for x in m.materials]))


def bewegungen():
    uefn = unreal.load_asset(UEFN)
    for datei in sorted(glob.glob(os.path.join(SAVED, "Gegner", "*.json"))):
        name, ordner = "A_Gegner_" + os.path.basename(datei)[:-5], ZIEL + "/Bewegung"
        daten = json.load(open(datei))
        n = len(next(iter(daten["spuren"].values())))
        if eal.does_asset_exist(ordner + "/" + name):
            eal.delete_asset(ordner + "/" + name)
        f = unreal.AnimSequenceFactory()
        f.set_editor_property("target_skeleton", uefn.get_editor_property("skeleton"))
        f.set_editor_property("preview_skeletal_mesh", uefn)
        seq = tools.create_asset(name, ordner, unreal.AnimSequence, f)
        ctl = seq.get_editor_property("controller")
        ctl.open_bracket(unreal.Text("Gegner"), False)
        ctl.set_frame_rate(unreal.FrameRate(daten["bildrate"], 1), False)
        ctl.set_number_of_frames(unreal.FrameNumber(n - 1), False)
        for b, ws in daten["spuren"].items():
            ctl.add_bone_curve(b, False)
            ctl.set_bone_track_keys(b, [unreal.Vector(*x[:3]) for x in ws], [unreal.Quat(*x[3:]) for x in ws], [unreal.Vector(1, 1, 1)] * n, False)
        ctl.close_bracket(False)
        eal.save_loaded_asset(seq)
        unreal.log("GEGNER %s %.2f s" % (name, seq.get_play_length()))


if __name__ == "__main__":
    was = [a for a in sys.argv[1:] if a in ("material", "netz", "bewegung")] or ["material", "netz", "bewegung"]
    nur = next((a[4:].split(",") for a in sys.argv if a.startswith("nur=")), None)
    if "material" in was:
        eal.make_directory(MAT)
        materialien()
    if "netz" in was:
        netze(nur)
    if "bewegung" in was:
        bewegungen()
