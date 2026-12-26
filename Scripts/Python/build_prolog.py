"""
Prolog (M101): Texturen, Materialien und Modelle für Schlafsaal, Steg und Boot nach /Game/Environment/Prolog.
Vorher: Scripts/Tools/texturen_innen.py (nach Saved/Prolog/Texturen) und Scripts/Blender/prolog_bauteile.py (nach Saved/Prolog).

Im Editor (Cmd):  py "<Projekt>/Scripts/Python/build_prolog.py" [texturen] [material] [import]     (ohne Angabe: alles)
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.project_dir(), "Scripts", "Python"))
import build_akademie as ak  # noqa: E402

ORDNER = os.path.abspath(os.path.join(unreal.Paths.project_saved_dir(), "Prolog"))
ak.DEST = ak.MAT_PROLOG = "/Game/Environment/Prolog"
ak.FBX_DIR = ORDNER
TEX = "/Game/Environment/Textures/Eigen"

# UV in Metern. Eckenfarbe: R Helligkeit des Stücks, G Kante, B Zufall. Flicken: Steppdecke aus 17-cm-Stücken in vier Farben.
STOFF = ak.RAUSCH + """
float2 uv = UV / float2(KU, KV);
float3 c = Texture2DSample(TexC, TexCSampler, uv).rgb, o = Texture2DSample(TexO, TexOSampler, uv).rgb;
float3 n; n.xy = (Texture2DSample(TexN, TexNSampler, uv).rg * 2 - 1) * NStr;
float gross = R.f(P / 85 + VC.b * 7), mittel = R.f(P / 13), fein = R.n(P / 1.7);
c = lerp(c, dot(c, 0.333) * 1.7, Grau) * Tint;
if (Flicken > 0.5) {
  float2 z = UV / 0.17, k = floor(z), f = frac(z); float h = R.h(float3(k, 3 + VC.b * 9)), h2 = R.h(float3(k.yx, 11));
  float3 s = h < 0.25 ? F1 : (h < 0.5 ? F2 : (h < 0.75 ? F3 : F4)), s2 = h < 0.5 ? F4 : F1;
  float m = h2 < 0.3 ? step(0.5, frac(f.x * 6)) : (h2 < 0.55 ? step(length(frac(f * 5) - 0.5), 0.2) : (h2 < 0.75 ? step(0.5, frac(f.x * 4)) * 0.5 + step(0.5, frac(f.y * 4)) * 0.5 : 0));
  c *= lerp(s, s2, m * 0.6);
  float naht = smoothstep(0.035, 0.0, min(min(f.x, 1 - f.x), min(f.y, 1 - f.y))); c *= 1 - 0.55 * naht;
}
if (Zwirn > 0) { float w = frac(UV.x * 28 + UV.y * Zwirn); float t = abs(w - 0.5) * 2; c *= lerp(0.35, 1.1, sqrt(1 - t * t)); n.x += (w - 0.5) * 1.1; n.y += (w - 0.5) * 0.7; }
c *= lerp(1 - Streu, 1 + Streu, VC.r) * lerp(1, lerp(0.62, 1.22, gross), Fleck);
c *= lerp(1, o.r, 0.85);
float kante = VC.g * Kante * smoothstep(0.38, 0.66, mittel);
c = lerp(c, c * 1.75 + 0.012, kante);
float moos = Moos * smoothstep(0.35, 0.9, N.z) * smoothstep(0.45, 0.68, gross * 0.6 + mittel * 0.4);
c = lerp(c, float3(0.045, 0.07, 0.018) * lerp(0.6, 1.5, fein), moos);
float nass = Nass * smoothstep(0.3, 0.7, gross);
c *= lerp(1, 0.55, nass);
c += c * Flaum * pow(1 - saturate(dot(N, V)), 2.5);
Nout = normalize(float3(n.xy, sqrt(saturate(1 - dot(n.xy, n.xy))) + 0.001));
Rout = saturate(lerp(o.g * RauMul + (gross - 0.5) * 0.12 - kante * 0.1 + moos * 0.3, 0.24, nass * 0.8));
Mout = Metall * (1 - 0.6 * smoothstep(0.58, 0.8, mittel) * Rost);
return saturate(c);
"""

# Art 0: Flamme/Glut (hell von unten nach oben), 1: Laternenglas, 2: Blick aus dem Fenster auf einen dunstigen Morgen
LICHT = ak.RAUSCH + """
if (Art > 1.5) {
  float3 d = normalize(P - Cam); d += (R.f(P / 9) - 0.5) * 0.035;
  float az = atan2(d.y, d.x), h = d.z;
  float3 s = lerp(float3(1.0, 0.74, 0.44), float3(0.52, 0.68, 0.9), smoothstep(-0.05, 0.5, h));
  float3 baum[3] = { float3(0.62, 0.55, 0.42), float3(0.33, 0.34, 0.27), float3(0.10, 0.12, 0.08) };
  for (int i = 0; i < 3; i++) {
    float k = 5 + i * 5; float g = 0.16 - i * 0.09 + (0.12 - i * 0.02) * R.f(float3(az * k, i * 9, 1)) + 0.05 * abs(frac(az * k * 1.7) - 0.5);
    s = lerp(s, baum[i], smoothstep(0.012, -0.012, h - g));
  }
  float schmutz = 1 - 0.4 * smoothstep(0.25, 0.0, min(min(UV.x, 1 - UV.x), min(UV.y, 1 - UV.y))) * R.f(P / 5);
  return s * Glow * schmutz;
}
float puls = 0.9 + 0.1 * sin(T * 7 + VC.b * 40) * sin(T * 11.3 + VC.b * 17);
if (Art > 0.5) { float m = exp(-pow((UV.y - 0.5) * 2.4, 2) - pow((UV.x - 0.5) * 1.6, 2)); return Farbe * Glow * puls * lerp(0.25, 1.4, m) * lerp(0.7, 1.15, R.f(P / 4)); }
return Farbe * Glow * puls;
"""


def texturen():
    aufgaben, namen = [], ("Holz", "Putz", "Leinen", "Wolle", "Teppich")
    for n in namen:
        for art in ("B", "N", "ORM"):
            t = unreal.AssetImportTask()
            t.filename, t.destination_path = os.path.join(ORDNER, "Texturen", "T_%s_%s.png" % (n, art)), TEX
            t.automated, t.replace_existing, t.save = True, True, False
            aufgaben.append(t)
    ak.tools.import_asset_tasks(aufgaben)
    for n in namen:
        for art, komp in (("B", "TC_BC7"), ("N", "TC_NORMALMAP"), ("ORM", "TC_MASKS")):
            t = ak.load("%s/T_%s_%s" % (TEX, n, art))
            t.set_editor_property("compression_settings", getattr(unreal.TextureCompressionSettings, komp))
            t.set_editor_property("srgb", art == "B")
            if art == "N":
                t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
            ak.eal.save_loaded_asset(t)
    ak.log("Texturen fertig")


def mat_stoff():
    g = ak.Graph("M_Prolog_Stoff")
    g.m.set_editor_property("two_sided", True)
    tex = lambda art: ak.load("%s/T_Holz_%s" % (TEX, art))
    i = {"UV": (g.node("TextureCoordinate"), ""), "P": g.basis()["P"], "N": (g.node("VertexNormalWS"), ""), "V": (g.node("CameraVectorWS"), ""), "VC": (g.node("VertexColor"), ""),
         "TexC": g.textur("TexC", tex("B"), "c"), "TexN": g.textur("TexN", tex("N"), "n"), "TexO": g.textur("TexO", tex("ORM"), "m"), "Tint": g.farbe("Tint", (1, 1, 1))}
    for k, v in (("KU", 1), ("KV", 2), ("NStr", 1), ("RauMul", 1), ("Grau", 0), ("Streu", 0.3), ("Fleck", 0.6), ("Kante", 0.5), ("Moos", 0), ("Nass", 0), ("Flaum", 0), ("Metall", 0), ("Rost", 0), ("Zwirn", 0), ("Flicken", 0)):
        i[k] = g.scalar(k, float(v))
    for k in ("F1", "F2", "F3", "F4"):
        i[k] = g.farbe(k, (0.5, 0.5, 0.5))
    c = g.custom(STOFF, i, {"Nout": 3, "Rout": 1, "Mout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS"), ("Mout", "MP_METALLIC")):
        g.out(c, pin, p)
    return g.fertig()


def mat_licht():
    g = ak.Graph("M_Prolog_Licht")
    g.m.set_editor_property("two_sided", True)
    i = {"UV": (g.node("TextureCoordinate"), ""), "P": g.basis()["P"], "Cam": (g.node("CameraPositionWS"), ""), "VC": (g.node("VertexColor"), ""), "T": (g.node("Time"), ""),
         "Farbe": g.farbe("Farbe", (1.0, 0.55, 0.2)), "Glow": g.scalar("Glow", 10.0), "Art": g.scalar("Art", 0.0)}
    g.out(g.custom(LICHT, i, {}), "", "MP_EMISSIVE_COLOR")
    g.out(g.scalar("Rau", 0.2)[0], "", "MP_ROUGHNESS")
    return g.fertig()


def material():
    fels = ak.load(ak.MAT + "/M_Akad_Stein")
    ak.MAT, ak.PRAEFIX, mat = ak.MAT_PROLOG, "MI_Prolog_", ak.MAT
    s, l = mat_stoff(), mat_licht()
    t = lambda n: {"Tex" + k: ak.load("%s/T_%s_%s" % (TEX, n, a)) for k, a in (("C", "B"), ("N", "N"), ("O", "ORM"))}
    holz, putz, leinen, wolle = t("Holz"), t("Putz"), t("Leinen"), t("Wolle")
    kiste = {"KU": 0.8, "KV": 1.6}
    ak.inst("Holz", s, dict(kiste, NStr=1.0, RauMul=0.85, Kante=0.6, Grau=0.3), {"Tint": (0.72, 0.65, 0.57)}, holz)
    ak.inst("Dielen", s, {"NStr": 1.3, "RauMul": 0.95, "Kante": 0.55, "Streu": 0.4, "Fleck": 0.85, "Grau": 0.35}, {"Tint": (0.66, 0.60, 0.54)}, holz)
    ak.inst("Balken", s, {"NStr": 1.8, "RauMul": 1.15, "Kante": 0.8, "Fleck": 0.9, "Grau": 0.45}, {"Tint": (0.33, 0.29, 0.25)}, holz)
    ak.inst("HolzGrau", s, {"NStr": 2.2, "RauMul": 1.2, "Kante": 0.8, "Streu": 0.42, "Fleck": 0.9, "Grau": 0.72, "Moos": 0.5, "Nass": 0.55}, {"Tint": (0.62, 0.57, 0.50)}, holz)
    ak.inst("HolzNass", s, {"NStr": 2.2, "Kante": 0.5, "Fleck": 0.9, "Grau": 0.5, "Moos": 0.8, "Nass": 0.9}, {"Tint": (0.36, 0.32, 0.26)}, holz)
    ak.inst("Bootsholz", s, {"NStr": 1.2, "RauMul": 0.7, "Kante": 0.8, "Streu": 0.32, "Nass": 0.35, "Grau": 0.45, "Moos": 0.45}, {"Tint": (0.56, 0.46, 0.35)}, holz)
    ak.inst("Rinde", s, {"KU": 0.3, "KV": 0.6, "NStr": 3.0, "RauMul": 1.4, "Grau": 0.4}, {"Tint": (0.4, 0.32, 0.25)}, holz)
    ak.inst("Putz", s, {"KU": 2.0, "KV": 2.0, "NStr": 1.6, "Fleck": 0.5, "Streu": 0.0, "Kante": 0.0}, {"Tint": (0.86, 0.80, 0.70)}, putz)
    ak.inst("Dunkel", s, {"Grau": 1.0, "NStr": 0.0}, {"Tint": (0.01, 0.008, 0.006)}, putz)
    stoff = {"KU": 0.3, "KV": 0.3, "Kante": 0.0, "Fleck": 0.3, "Flaum": 0.5}
    ak.inst("Leinen", s, dict(stoff, NStr=0.8), {"Tint": (0.86, 0.80, 0.69)}, leinen)
    ak.inst("Vorhang", s, dict(stoff, NStr=0.9, Flaum=0.8), {"Tint": (0.30, 0.055, 0.05)}, leinen)
    ak.inst("FlickenA", s, dict(stoff, Flicken=1.0), {"Tint": (1, 1, 1), "F1": (0.45, 0.07, 0.06), "F2": (0.09, 0.15, 0.30), "F3": (0.62, 0.42, 0.16), "F4": (0.78, 0.70, 0.55)}, leinen)
    ak.inst("FlickenB", s, dict(stoff, Flicken=1.0), {"Tint": (1, 1, 1), "F1": (0.08, 0.19, 0.13), "F2": (0.42, 0.20, 0.30), "F3": (0.22, 0.33, 0.42), "F4": (0.74, 0.66, 0.50)}, leinen)
    ak.inst("Wolldecke", s, dict(stoff, NStr=1.4, Flaum=1.2), {"Tint": (0.085, 0.145, 0.24)}, wolle)
    ak.inst("Teppich", s, {"KU": 1.0, "KV": 1.0, "NStr": 1.6, "Kante": 0.0, "Flaum": 0.7, "Fleck": 0.4}, None, t("Teppich"))
    ak.inst("Seil", s, {"KU": 0.2, "KV": 0.2, "NStr": 0.6, "Zwirn": 26.0, "Kante": 0.0, "Fleck": 0.7}, {"Tint": (0.46, 0.34, 0.20)}, wolle)
    glatt = {"KU": 0.45, "KV": 0.45, "Grau": 1.0, "Kante": 0.8, "Fleck": 0.5}
    ak.inst("Papier", s, dict(glatt, NStr=0.25, Kante=0.0), {"Tint": (0.72, 0.62, 0.43)}, putz)
    ak.inst("Wachs", s, dict(glatt, NStr=0.2, RauMul=0.45), {"Tint": (0.80, 0.70, 0.50)}, putz)
    ak.inst("Keramik", s, dict(glatt, NStr=0.12, RauMul=0.16, Streu=0.05), {"Tint": (0.78, 0.77, 0.72)}, putz)
    ak.inst("Schiefer", s, dict(glatt, NStr=1.5, RauMul=0.8), {"Tint": (0.09, 0.095, 0.105)}, putz)
    for n, f in (("Rot", (0.25, 0.03, 0.025)), ("Blau", (0.03, 0.06, 0.14)), ("Gruen", (0.03, 0.085, 0.045)), ("Braun", (0.14, 0.065, 0.03))):
        ak.inst("Leder" + n, s, dict(glatt, KU=0.2, KV=0.2, NStr=1.0, RauMul=0.55, Kante=1.0), {"Tint": f}, putz)
    ak.inst("Eisen", s, dict(glatt, NStr=0.8, RauMul=0.55, Metall=0.9, Rost=0.7), {"Tint": (0.10, 0.095, 0.09)}, putz)
    ak.inst("Messing", s, dict(glatt, NStr=0.35, RauMul=0.34, Metall=1.0, Rost=0.3), {"Tint": (0.80, 0.52, 0.22)}, putz)
    ak.inst("Spiegel", s, dict(glatt, NStr=0.02, RauMul=0.06, Metall=1.0, Fleck=0.1, Kante=0.0), {"Tint": (0.95, 0.95, 0.92)}, putz)
    ak.inst("Flamme", l, {"Glow": 38.0}, {"Farbe": (1.0, 0.58, 0.20)})
    ak.inst("Glut", l, {"Glow": 9.0}, {"Farbe": (1.0, 0.25, 0.04)})
    ak.inst("Laternenglas", l, {"Art": 1.0, "Glow": 7.0}, {"Farbe": (1.0, 0.52, 0.17)})
    ak.inst("Fensterlicht", l, {"Art": 2.0, "Glow": 3.0})
    ak.inst("Uferfels", fels, {"Tile": 330, "Detail": 0.8, "NStr": 1.2, "Streuung": 0.15, "Moos": 0.75, "Schmutz": 0.4, "Fels": 1.0}, {"Tint": (0.19, 0.18, 0.16)})
    for n, parent in (("Schilf", "MI_Akad_Gras"), ("Ufererde", "MI_Akad_Erde")):
        ak.inst(n, ak.load(mat + "/" + parent))
    ak.MAT = mat
    ak.log("Materialien fertig")


was = sys.argv[1:] or ["texturen", "material", "import"]
if "texturen" in was:
    texturen()
if "material" in was:
    material()
if "import" in was:
    ak.MAT, ak.PRAEFIX = ak.MAT_PROLOG, "MI_Prolog_"
    ak.do_import()
