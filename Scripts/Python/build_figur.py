"""Baut die Spielfigur aus den Blender-Teilen (Scripts/Blender/figur_*.py) in Unreal ein.

Im Editor:  py Scripts/Python/build_figur.py [import] [material] [nur=<Stück,…>]   (ohne Angabe: beides)
Quelle: Saved/Figur/*.fbx + T_*.png (Haarkarten) + koepfe.json, Hautbilder in Saved/MH. Ziel: /Game/Characters/Player/** (Pfade wie in Appearance.json).
Gesicht, Augen und Haut-Texturen kommen vom MetaHuman „Kellan“ im Projekt.
"""
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "Python"))
import build_akademie as ak  # noqa: E402

ZIEL = "/Game/Characters/Player"
MAT = ZIEL + "/Materials"
KELLAN = "/Game/MetaHumans/Kellan"
QUELLE = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Figur")
SKELETT = "/Game/Characters/UEFN_Mannequin/Meshes/SK_UEFN_Mannequin"
ak.MAT = MAT
eal, mel, tools, RAUSCH = ak.eal, ak.mel, ak.tools, ak.RAUSCH


def log(t):
    unreal.log("[Ewigfels Figur] " + t)


def ordner(name):
    for anfang, ziel in (("SK_Body", "Body"), ("SK_Kopf_", "Heads"), ("haar_", "Hair"), ("bart_", "Beard"), ("brauen_", "Brows")):
        if name.startswith(anfang):
            return "%s/%s" % (ZIEL, ziel)
    return ZIEL + "/Outfit"


class Graph(ak.Graph):
    def __init__(self, name, art=None, mischung=None, zweiseitig=False):
        super().__init__(name)
        m = self.m
        m.set_editor_property("used_with_nanite", False)
        m.set_editor_property("used_with_skeletal_mesh", True)
        m.set_editor_property("used_with_morph_targets", True)
        m.set_editor_property("shading_model", art or unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        m.set_editor_property("blend_mode", mischung or unreal.BlendMode.BLEND_OPAQUE)
        m.set_editor_property("two_sided", zweiseitig)

    def wetter(self, name):
        return (self.node("CollectionParameter", collection=unreal.load_asset("/Game/Environment/Materials/MPC_Weather"), parameter_name=name), "")

    def fest(self, art):
        """Lage/Normale vor der Bewegung: Muster kleben am Stoff."""
        i = self.node("VertexInterpolator", -700)
        self.link(self.node("PreSkinned" + art), i, "VS")
        return (i, "PS")


BUMP = """
struct FB { float3 b(float3 N, float3 WP, float h, float s) {
  float3 dpx = ddx(WP), dpy = ddy(WP); float3 r1 = cross(dpy, N), r2 = cross(N, dpx); float det = dot(dpx, r1);
  return normalize(max(abs(det), 1e-6) * N - s * sign(det) * (clamp(ddx(h), -0.5, 0.5) * r1 + clamp(ddy(h), -0.5, 0.5) * r2)); } }; FB B;
"""

STOFF = RAUSCH + BUMP + """
float3 a = abs(PN); float2 u = a.x > max(a.y, a.z) ? P.yz : (a.y > a.z ? P.xz : P.xy);
float3 d1 = Zone < 0.5 ? Dye1 : (Zone < 1.5 ? Dye2 : Dye3);
float gross = R.f(P / 13), fein = R.n(P * 3.1);
float f = FabricIndex; float gr = max(a.x, max(a.y, a.z));   // wo die Projektion kippt (Falten), blendet das Muster aus
float nah = saturate(1.6 - fwidth(u.x) * 9) * smoothstep(0.02, 0.2, gr - (a.x + a.y + a.z - gr - min(a.x, min(a.y, a.z))));
// Wolle: Fischgrat, Leinen: Leinwand, Leder: Narben, Samt: Flor
float2 q = u * 5.2; float grat = frac(q.y + abs(frac(q.x * 0.25) - 0.5) * 4); float wolle = smoothstep(0, 0.5, grat) * smoothstep(1, 0.5, grat);
float2 l = u * 14; float leinen = 0.5 + 0.25 * sin(l.x * 3.14159) * sin(l.y * 3.14159) + 0.25 * R.n(float3(u.x * 1.3, u.y * 17, 1));
float leder = R.f(P * 1.7) * 0.7 + R.n(P * 6) * 0.3;
float h = f < 0.5 ? wolle : (f < 1.5 ? leinen : (f < 2.5 ? leder : fein * 0.3));
float3 V1 = normalize(V); float sein = pow(1 - saturate(abs(dot(N, V1))), f > 2.5 ? 2.0 : 3.5);
float3 col = d1 * lerp(1, lerp(0.62, 1.22, h), (f > 2.5 ? 0.25 : 0.6) * nah) * lerp(0.80, 1.14, gross);
// Muster nur auf der Hauptfarbe
if (Zone < 0.5 && PatternIndex > 0.5) {
  float m = 0;
  if (PatternIndex < 1.5) m = smoothstep(0.40, 0.44, abs(frac(u.x / 3.2) - 0.5));
  else if (PatternIndex < 2.5) { float2 k = abs(frac(u / 5.0) - 0.5); m = 0.5 * smoothstep(0.36, 0.38, k.x) + 0.5 * smoothstep(0.36, 0.38, k.y) + 0.35 * step(0.485, max(1 - k.x * 2, 1 - k.y * 2) * 0.5); }
  else if (PatternIndex < 3.5) { float2 k = frac(u / 6.0) - 0.5; float w = atan2(k.y, k.x), r = length(k); m = smoothstep(0.025, 0.012, abs(r - 0.24 - 0.09 * cos(w * 6))) + smoothstep(0.02, 0.01, abs(r - 0.10 - 0.03 * cos(w * 6 + 3.14))); }
  else { float2 z = floor(u / 4.4), k = frac(u / 4.4) - 0.5; k += (float2(R.h(float3(z, 1)), R.h(float3(z, 2))) - 0.5) * 0.55; float w = atan2(k.y, k.x); float g = 0.05 + 0.07 * R.h(float3(z, 3)); m = smoothstep(g, g * 0.6, length(k) * (1 + 0.55 * cos(w * 5))); }
  float3 mc = PatternIndex > 2.5 ? Dye3 : Dye2; col = lerp(col, mc * lerp(0.8, 1.15, fein), saturate(m));
  Mout = PatternIndex > 2.5 ? saturate(m) * 0.55 : 0;
} else Mout = 0;
col += d1 * sein * (f > 2.5 ? 1.6 : 0.45);
Nout = B.b(N, WP, h * nah + gross * 0.5, f > 1.5 && f < 2.5 ? 0.10 : 0.05);
Rout = lerp(f > 1.5 && f < 2.5 ? 0.48 : (f > 2.5 ? 0.62 : 0.86), 0.38, Wet * 0.7) + (gross - 0.5) * 0.12;
return saturate(col) * lerp(1, 0.62, Wet);
"""

LEDER = RAUSCH + BUMP + """
float gross = R.f(P / 7), narbe = R.f(P * 2.3), fein = R.n(P * 7);
float kante = saturate(R.f(P / 2.2) * 1.6 - 0.75);
float3 c = Art < 0.5 ? lerp(Tint, Dye3 * 0.35 + Tint * 0.4, 0.18) * lerp(0.55, 1.45, gross) * lerp(0.8, 1.12, narbe) + kante * 0.035
                     : Tint * lerp(0.6, 1.2, gross);
Nout = B.b(N, WP, narbe * 0.7 + fein * 0.3, Art < 0.5 ? 0.09 : 0.03);
Rout = (Art < 0.5 ? lerp(0.62, 0.38, gross) : lerp(0.42, 0.20, gross)) * lerp(1, 0.6, Wet);
Mout = Art < 0.5 ? 0 : 1;
return saturate(c) * lerp(1, 0.7, Wet);
"""

HAUT = """
float3 c = Texture2DSample(Tex, TexSampler, UV).rgb, m = Texture2DSampleLevel(Tex, TexSampler, float2(Mx, My), 7).rgb;
float3 d = c / max(m, 0.004); float hell = dot(SkinColor, float3(0.3, 0.59, 0.11));
float3 col = pow(SkinColor, 0.8) * float3(0.45, 0.32, 0.30) * d;   // Farbfeld -> Rückstrahlung echter Haut (an den Vorlagen gemessen)
Rout = lerp(saturate(0.54 - (dot(d, 0.333) - 1) * 0.10), 0.26, Wet * 0.6);
Oout = lerp(0.42, 0.62, saturate(hell * 2));
return saturate(col);
"""

AUGE = """
float2 k = UV - 0.5; float r = length(k), w = atan2(k.y, k.x);
float iris = smoothstep(Iris, Iris - 0.012, r), pupille = smoothstep(Iris * 0.40, Iris * 0.33, r);
float f1 = 0.5 + 0.5 * sin(w * 43 + sin(w * 17) * 2), f2 = 0.5 + 0.5 * sin(w * 91 + r * 60);
float q = saturate(r / Iris);
float3 c = Farbe * lerp(0.55, 1.55, f1 * 0.6 + f2 * 0.4) * lerp(1.5, 0.75, q);
c = lerp(c, c * 0.18, smoothstep(0.80, 1.0, q)); c = lerp(c, 0.004, pupille);
float ader = smoothstep(0.5, 0.0, abs(sin(w * 7 + r * 18) + 0.6 * sin(w * 19 + r * 33))) * smoothstep(0.2, 0.45, r);
float3 weiss = float3(0.23, 0.215, 0.205) * lerp(1, 0.55, smoothstep(0.17, 0.36, r));   // kein Lidschatten im Modell: dunkler als echtes Weiß, sonst leuchten die Augen
weiss = lerp(weiss, float3(0.5, 0.2, 0.17), ader * 0.22);
Eout = Farbe * iris * (1 - pupille) * 0.03;
return lerp(weiss, c, iris);
"""

HAAR = """
float4 t = Texture2DSample(Tex, TexSampler, UV);
float3 c = lerp(HairColor, HairTipColor, smoothstep(0.35, 1, t.b));   // t: Deckung, Strähne, Wurzel -> Spitze
c *= lerp(0.7, 1.35, t.g) * lerp(0.6, 1.1, smoothstep(0, 0.3, t.b));
float n = frac(52.9829189 * frac(dot(SP.xy, float2(0.06711056, 0.00583715))) + 0.618 * fmod(FI, 8));
float3 hk = (P - float3(0, -1.2, 160)) / float3(8.9, 10.8, 11.6); bool weg = HutSchnitt < 0 ? (dot(hk, hk) > 1 || P.z < 148) : P.z > HutSchnitt;
Aout = weg ? 0 : saturate(t.r * Deckung) - (n - 0.5) * 0.5;
return saturate(c);
"""

KAPPE = RAUSCH + """
float s = UV.x; float fein = R.n(float3(P.xy * 22, P.z * 6)), gross = R.f(P / 2.5);
float3 c = HairColor * lerp(0.35, 0.8, fein);
float n = frac(52.9829189 * frac(dot(SP.xy, float2(0.06711056, 0.00583715))) + 0.618 * fmod(FI, 8));
Aout = (HutSchnitt >= 0 && P.z > HutSchnitt) ? 0 : saturate(s * Dichte * lerp(0.7, 1.25, gross) + (fein - 0.5) * 0.9 * (1 - s * 0.6)) - (n - 0.5) * 0.6;
return saturate(c);
"""


def tex(pfad):
    return ak.load(pfad)


def inst(name, eltern, scal=None, vec=None, texs=None):
    n = "MI_Figur_" + name
    p = "%s/%s" % (MAT, n)
    mi = unreal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset(n, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.clear_all_material_instance_parameters(mi)
    mel.set_material_instance_parent(mi, eltern)
    for k, v in (scal or {}).items():
        mel.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (vec or {}).items():
        mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v, 1))
    for k, v in (texs or {}).items():
        mel.set_material_instance_texture_parameter_value(mi, k, v)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    return mi


def bild(datei, name, wohin, art):
    """PNG -> Textur; art: haar, haut oder normal."""
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name, t.automated, t.replace_existing, t.save = datei, wohin, name, True, True, False
    tools.import_asset_tasks([t])
    x, C = ak.load("%s/%s" % (wohin, name)), unreal.TextureCompressionSettings
    x.set_editor_property("compression_settings", {"haar": C.TC_MASKS, "haut": C.TC_DEFAULT, "normal": C.TC_NORMALMAP}[art])
    x.set_editor_property("srgb", art == "haut")
    if art == "haar":
        x.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SHARPEN4)
    eal.save_loaded_asset(x)
    return x


def bau_material():
    SM, BM = unreal.MaterialShadingModel, unreal.BlendMode

    def stoffbasis(g):
        return {"P": g.fest("Position"), "N": (g.node("VertexNormalWS"), ""), "WP": (g.node("WorldPosition"), ""), "Wet": g.wetter("Wetness")}

    g = Graph("M_Figur_Stoff", zweiseitig=True)
    g.m.set_editor_property("tangent_space_normal", False)
    i = stoffbasis(g)
    seite = g.node("TwoSidedSign")
    n2 = g.node("Multiply", -600)
    g.link(i["N"][0], n2, "A"); g.link(seite, n2, "B")
    i.update(N=(n2, ""), PN=g.fest("Normal"), V=(g.node("CameraVectorWS"), ""), Zone=g.scalar("Zone", 0), Dye1=g.farbe("Dye1", (.03, .05, .12)),
             Dye2=g.farbe("Dye2", (.7, .65, .5)), Dye3=g.farbe("Dye3", (.55, .4, .1)), PatternIndex=g.scalar("PatternIndex", 0), FabricIndex=g.scalar("FabricIndex", 0))
    c = g.custom(STOFF, i, {"Nout": 3, "Rout": 1, "Mout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS"), ("Mout", "MP_METALLIC")):
        g.out(c, pin, p)
    # Wind: nur weit unten hängende Teile (Umhang, Rock) schwingen leicht
    wind = g.custom("""float t = T * 1.7 + dot(WP.xy, 0.012); float s = smoothstep(95, 25, P.z) * smoothstep(9, 24, length(P.xy - float2(0, 0)));
return float3(sin(t) + 0.5 * sin(t * 2.3 + P.x * 0.12), cos(t * 0.83 + P.y * 0.09), 0.25 * sin(t * 1.9)) * s * Wind;""",
                    {"P": (g.node("PreSkinnedPosition"), ""), "WP": (g.node("WorldPosition"), ""), "T": (g.node("Time"), ""), "Wind": g.scalar("Wind", 0.0)}, {})
    g.out(wind, "", "MP_WORLD_POSITION_OFFSET")
    stoff = g.fertig()

    g = Graph("M_Figur_Leder")
    g.m.set_editor_property("tangent_space_normal", False)
    i = stoffbasis(g)
    i.update(Tint=g.farbe("Tint", (.09, .045, .022)), Dye3=g.farbe("Dye3", (.55, .4, .1)), Art=g.scalar("Art", 0))
    c = g.custom(LEDER, i, {"Nout": 3, "Rout": 1, "Mout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS"), ("Mout", "MP_METALLIC")):
        g.out(c, pin, p)
    leder = g.fertig()

    prof = MAT + "/SSP_Figur_Haut"
    if not eal.does_asset_exist(prof):
        try:
            tools.create_asset("SSP_Figur_Haut", MAT, unreal.SubsurfaceProfile, unreal.SubsurfaceProfileFactory())
            eal.save_asset(prof)
        except Exception as e:
            ak.warn("Hautprofil: %s" % e)
    g = Graph("M_Figur_Haut", SM.MSM_SUBSURFACE_PROFILE)
    g.m.set_editor_property("used_with_nanite", True)            # Hände der Kostüme (SK_Body_K_*)
    if eal.does_asset_exist(prof):
        sp = unreal.load_asset(prof)
        st = sp.get_editor_property("settings")
        for k, v in (("mean_free_path_color", unreal.LinearColor(0.75, 0.32, 0.2, 1)), ("mean_free_path_distance", 0.7), ("roughness0", 0.8), ("roughness1", 1.25)):
            try:
                st.set_editor_property(k, v)
            except Exception as e:
                ak.warn("Hautprofil %s: %s" % (k, e))
        sp.set_editor_property("settings", st)
        eal.save_loaded_asset(sp)
        g.m.set_editor_property("subsurface_profile", unreal.load_asset(prof))
    uv = (g.node("TextureCoordinate"), "")
    c = g.custom(HAUT, {"Tex": g.textur("Farbe", tex(KELLAN + "/Face/Textures/T_HeadLOD1_BaseColor"), "c"), "UV": uv, "SkinColor": g.farbe("SkinColor", (.5, .25, .15)),
                        "Mx": g.scalar("MittelX", .5), "My": g.scalar("MittelY", .5), "Wet": g.wetter("Wetness")}, {"Rout": 1, "Oout": 1})
    g.out(c, "return", "MP_BASE_COLOR"); g.out(c, "Rout", "MP_ROUGHNESS"); g.out(c, "Oout", "MP_OPACITY")
    nt = g.node("TextureSampleParameter2D", parameter_name="Normal", texture=tex(KELLAN + "/Face/Textures/T_HeadLOD1_Normal"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    g.out(nt, "RGB", "MP_NORMAL")
    g.out(g.scalar("Spec", .30)[0], "", "MP_SPECULAR")
    haut = g.fertig()

    def auge(name, param):
        g = Graph(name)
        c = g.custom(AUGE, {"UV": (g.node("TextureCoordinate"), ""), "Farbe": g.farbe(param, (.12, .05, .02)), "Iris": g.scalar("Iris", .155)}, {"Eout": 3})
        g.out(c, "return", "MP_BASE_COLOR"); g.out(c, "Eout", "MP_EMISSIVE_COLOR")
        g.out(g.scalar("Rau", .06)[0], "", "MP_ROUGHNESS"); g.out(g.scalar("Spec", .4)[0], "", "MP_SPECULAR")
        return g.fertig()
    auge("M_Figur_AugeL", "EyeColorL"); auge("M_Figur_AugeR", "EyeColorR")

    def bildpunkt(g):
        return {"SP": (g.node("ScreenPosition"), "PixelPosition"), "FI": (g.node("Time"), "")}
    for name, code in (("M_Figur_Haar", HAAR), ("M_Figur_Kappe", KAPPE)):
        g = Graph(name, SM.MSM_HAIR if name.endswith("Haar") else SM.MSM_DEFAULT_LIT, BM.BLEND_MASKED, name.endswith("Haar"))
        g.m.set_editor_property("opacity_mask_clip_value", .33)
        sp = g.node("ScreenPosition")
        fi = g.custom("return View.StateFrameIndexMod8;", {}, {})
        i = {"UV": (g.node("TextureCoordinate"), ""), "HairColor": g.farbe("HairColor", (.06, .03, .015)), "P": g.fest("Position"), "HutSchnitt": g.scalar("HutSchnitt", 1000),
             "SP": (g.node("Custom", code="return Parameters.SvPosition.xyz;", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3), ""), "FI": (fi, "")}
        if name.endswith("Haar"):
            i.update(HairTipColor=g.farbe("HairTipColor", (.06, .03, .015)), Tex=g.textur("Straehnen", tex(ZIEL + "/Hair/T_Haar"), "m"), Deckung=g.scalar("Deckung", 1.5))
        else:
            i.update(Dichte=g.scalar("Dichte", 1.0))
        c = g.custom(code, i, {"Aout": 1})
        g.out(c, "return", "MP_BASE_COLOR"); g.out(c, "Aout", "MP_OPACITY_MASK")
        g.out(g.scalar("Rau", .42 if name.endswith("Haar") else .8)[0], "", "MP_ROUGHNESS"); g.out(g.scalar("Spec", .35)[0], "", "MP_SPECULAR")
        if name.endswith("Haar"):   # Haarmodell: Strähnenrichtung in der Normalen
            v = g.node("Constant3Vector", constant=unreal.LinearColor(0, 1, 0, 0))
            g.out(v, "", "MP_NORMAL")
            g.out(g.scalar("Durchlicht", .25)[0], "", "MP_METALLIC")
        g.fertig()

    g = Graph("M_Figur_Glas", mischung=BM.BLEND_TRANSLUCENT, zweiseitig=True)
    g.out(g.farbe("Tint", (.6, .75, .8))[0], "", "MP_BASE_COLOR"); g.out(g.scalar("Deckung", .10)[0], "", "MP_OPACITY"); g.out(g.scalar("Rau", .05)[0], "", "MP_ROUGHNESS")
    g.fertig()
    g = Graph("M_Figur_Quarz")
    c = g.custom("float f = pow(1 - saturate(dot(normalize(N), normalize(V))), 2); return MagicColor * (0.9 + f * 5);",
                 {"N": (g.node("PixelNormalWS"), ""), "V": (g.node("CameraVectorWS"), ""), "MagicColor": g.farbe("MagicColor", (1, .5, .15))}, {})
    g.out(c, "", "MP_EMISSIVE_COLOR"); g.out(g.farbe("Tint", (.3, .2, .1))[0], "", "MP_BASE_COLOR"); g.out(g.scalar("Rau", .1)[0], "", "MP_ROUGHNESS")
    g.fertig()

    for z in (1, 2, 3):
        inst("Stoff%d" % z, stoff, {"Zone": z - 1})
        inst("Wind%d" % z, stoff, {"Zone": z - 1, "Wind": 1.6})
    inst("Leder", leder)
    inst("Metall", leder, {"Art": 1}, {"Tint": (.78, .52, .22)})
    inst("Haut_Koerper", haut, None, None, {"Farbe": tex(KELLAN + "/Body/Textures/T_Body_BaseColor"), "Normal": tex(KELLAN + "/Body/Textures/T_Body_Normal")})
    log("Materialien fertig")


EIGEN = {"AugeL": "M_Figur_AugeL", "AugeR": "M_Figur_AugeR", "Haar": "M_Figur_Haar", "Kappe": "M_Figur_Kappe",
         "Glas": "M_Figur_Glas", "Quarz": "M_Figur_Quarz"}
FREMD = {"Zaehne": "teeth_shader", "Traenen": "saliva_shader", "Traenen2": "eyeEdge", "Augenschatten": "eyeshell", "Wimpern": "eyelashes_HiLOD", "Knorpel": "cartilage"}


HAARIG = ("haar_", "bart_", "brauen_")


def kostuem_material():
    argv, mat = sys.argv, ak.MAT
    sys.argv = ["x", "nurbewegung"]                              # nur die Funktionen holen, keine Tiere bauen
    import build_tiere
    m = build_tiere.material("M_Tier_Stoff", 0.82, 0.3, hell=1.15, boden=0.035)
    sys.argv, ak.MAT = argv, mat
    return m


def bau_import():
    nur = [a[4:].split(",") for a in sys.argv if a.startswith("nur=")]
    if not eal.does_asset_exist(ZIEL + "/Hair/T_Haar"):   # Vorgabe im Grundmaterial
        bild(os.path.join(QUELLE, "T_haar_kurz_wirr.png"), "T_Haar", ZIEL + "/Hair", "haar")
    if not eal.does_asset_exist(MAT + "/M_Figur_Haar"):
        bau_material()
    kellan = {str(m.material_slot_name): m.material_interface for m in unreal.load_asset(KELLAN + "/Face/Kellan_FaceMesh").materials}
    skel = unreal.load_asset(SKELETT)
    dateien = sorted(f[:-4] for f in os.listdir(QUELLE) if f.endswith(".fbx") and (not nur or f[:-4] in nur[0]))
    with open(os.path.join(QUELLE, "koepfe.json")) as f:
        vorlage = json.load(f)
    kostuem = None
    eigen = {}   # Stück -> eigenes Material mit seinen Bildern
    for n in dateien:
        kopf = vorlage.get(n[3:].lower()) if n.startswith("SK_Kopf_") else None
        if kopf:
            mh = os.path.join(os.path.dirname(QUELLE), "MH", kopf)
            eigen[n] = inst("Haut_" + n[3:], ak.load(MAT + "/M_Figur_Haut"), None, None, {"Farbe": bild(mh + "_BASECOLOR.png", "T_%s_Farbe" % n[3:], ordner(n), "haut"),
                                                                                         "Normal": bild(mh + "_NORMAL.png", "T_%s_Normal" % n[3:], ordner(n), "normal")})
        elif n.startswith(HAARIG):
            eigen[n] = inst("Haar_" + n, ak.load(MAT + "/M_Figur_Haar"), {"Deckung": 1.5 if n.startswith("haar_") else 3.5}, None, {"Straehnen": bild(os.path.join(QUELLE, "T_%s.png" % n), "T_" + n, ordner(n), "haar")})
    aufgaben = []
    for n in dateien:
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=True, import_as_skeletal=True, import_animations=False, import_materials=False, import_textures=False,
                         create_physics_asset=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, skeleton=skel).items():
            ui.set_editor_property(k, v)
        d = ui.skeletal_mesh_import_data
        d.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        d.set_editor_property("update_skeleton_reference_pose", False)
        d.set_editor_property("use_t0_as_ref_pose", False)
        d.set_editor_property("preserve_smoothing_groups", True)
        d.set_editor_property("import_morph_targets", n.startswith(HAARIG + ("SK_kopf_", "SK_gesicht_")))
        a = unreal.AssetImportTask()
        a.filename, a.destination_path = os.path.join(QUELLE, n + ".fbx"), ordner(n)
        a.automated, a.replace_existing, a.save, a.options = True, True, False, ui
        aufgaben.append(a)
    tools.import_asset_tasks(aufgaben)
    sms = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    for n in dateien:
        m = ak.load("%s/%s" % (ordner(n), n))
        if not m:
            continue
        liste = []
        for s in m.materials:
            name = str(s.material_slot_name)
            name = name.split(".")[0]
            mi = None
            if name in FREMD:
                mi = next((v for k, v in kellan.items() if k.startswith(FREMD[name])), None)
            elif name == "Kostuem":                              # Farbe steckt in den UV-Sätzen wie bei den Tieren
                mi = kostuem = kostuem or kostuem_material()
            elif name == "Haut" and n.startswith("SK_Body"):
                mi = ak.load(MAT + "/MI_Figur_Haut_Koerper")
            elif name.startswith("Stoff") and n.split("SK_")[-1].split("_")[0] in ("umhang",):
                mi = ak.load(MAT + "/MI_Figur_" + name.replace("Stoff", "Wind"))
            elif name in ("Haut", "Haar") and n in eigen:
                mi = eigen[n]
            else:
                mi = ak.load(MAT + "/" + EIGEN.get(name, "MI_Figur_" + name))
            s.material_interface = mi
            liste.append(s)
        m.set_editor_property("materials", liste)
        try:
            if n.startswith("SK_Body_K_"):
                nan = m.get_editor_property("nanite_settings")
                nan.set_editor_property("enabled", True)
                nan.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)   # Ersatznetz für Raytracing, sonst 60 MB je Person
                nan.set_editor_property("fallback_percent_triangles", 0.015)
                m.set_editor_property("nanite_settings", nan)
            elif not n.startswith(HAARIG):   # Haarkarten zerfallen beim Ausdünnen
                sms.regenerate_lod(m, 3, True, False)
        except Exception as e:
            ak.warn("LOD %s: %s" % (n, e))
        eal.save_loaded_asset(m)
        b = m.get_bounds()
        log("%s: h=%.0f mitte=%s mats=%s" % (n, b.box_extent.z * 2, tuple(round(x) for x in b.origin.to_tuple()), [x.material_interface.get_name() if x.material_interface else "-" for x in m.materials]))


if __name__ == "__main__":
    was = [a for a in sys.argv[1:] if a in ("import", "material")] or ["material", "import"]
    eal.make_directory(MAT)
    if "material" in was and eal.does_asset_exist(ZIEL + "/Hair/T_Haar"):
        bau_material()
    if "import" in was:
        bau_import()
