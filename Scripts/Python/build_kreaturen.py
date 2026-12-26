"""
Kreaturen ohne Menschengestalt: Material und Import der Modelle aus Scripts/Blender/kreaturen.py nach /Game/Environment/Kreaturen.
Farben (Haut, Akzent, Augen) und Glut setzt das Spiel aus "look" der Kreatur (UEwigfelsPlaceholderBody).

Im Editor (Cmd):  py "<Projekt>/Scripts/Python/build_kreaturen.py" [import] [material]     (ohne Angabe: beides)
FBX-Ordner: Umgebungsvariable EWIGFELS_KREATUREN_FBX, sonst Saved/Kreaturen.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.project_dir(), "Scripts", "Python"))
import build_akademie as ak  # noqa: E402

ak.DEST = "/Game/Environment/Kreaturen"
ak.FBX_DIR = os.environ.get("EWIGFELS_KREATUREN_FBX") or os.path.abspath(os.path.join(unreal.Paths.project_saved_dir(), "Kreaturen"))

# Eckenfarbe R = Wölbung, G = Akzentfarbe, B = Leuchten, A = Schwung der Glieder (0,5 = keiner). Muster klebt am Körper. Art: 0 nasse Haut, 1 Metall mit Patina, 2 Borke, 3 Fell/Stein (matt)
KREATUR = ak.RAUSCH + """
float gross = R.f(P / 26), fein = R.f(P / 4.5), korn = R.n(P / 0.9);
bool metall = Art > 0.5 && Art < 1.5, borke = Art > 1.5 && Art < 2.5;
float tief = 1 - smoothstep(0.25, 0.6, VC.r), kante = smoothstep(0.6, 0.85, VC.r);
float faser = borke ? R.f(float3(P.xy / 1.6, P.z / 14)) : fein;
float3 col = lerp(Haut, Akzent, saturate(VC.g * lerp(0.7, 1.15, fein)));
col *= lerp(0.55, 1.45, faser) * lerp(0.75, 1.2, gross) * lerp(1, 0.36, tief) * lerp(1, 1.4, kante);
float patina = metall ? saturate(smoothstep(0.42, 0.68, gross * 0.65 + fein * 0.35 + tief * 0.3) * Patina) : 0;
col = lerp(col, PatinaFarbe * lerp(0.6, 1.3, korn), patina);
float flecken = Art < 0.5 ? smoothstep(0.5, 0.62, R.f(P / 9 + 40)) : 0;
col *= lerp(1, 0.55, flecken);
// Foto-Struktur, dreifach projiziert: Helligkeit moduliert die Farbe, Normale das Relief
float3 w = pow(abs(N), 5); w /= max(dot(w, 1), 1e-4);
float2 ux = P.yz / Tile, uy = P.xz / Tile, uz = P.xy / Tile;
float3 c = w.x * Texture2DSample(TexC, TexCSampler, ux).rgb + w.y * Texture2DSample(TexC, TexCSampler, uy).rgb + w.z * Texture2DSample(TexC, TexCSampler, uz).rgb;
float3 mw = Texture2DSampleLevel(TexC, TexCSampler, float2(0.5, 0.5), 11).rgb;
col *= lerp(1, clamp(c / max(mw, 0.02), 0.25, 2.2), Foto * (1 - 0.6 * patina));
col = lerp(dot(col, float3(0.3, 0.59, 0.11)), col, Satt) * Hell;
float3 tx = UnpackNormalMap(Texture2DSample(TexN, TexNSampler, ux)).xyz, ty = UnpackNormalMap(Texture2DSample(TexN, TexNSampler, uy)).xyz, tz = UnpackNormalMap(Texture2DSample(TexN, TexNSampler, uz)).xyz;
float3 bump = (w.x * float3(0, tx.xy) + w.y * float3(ty.x, 0, ty.y) + w.z * float3(tz.xy, 0)) * Relief3;
float h = faser * 0.6 + korn * (metall ? 0.12 : 0.4);
float3 dpx = ddx(P), dpy = ddy(P), r1 = cross(dpy, N), r2 = cross(N, dpx); float det = dot(dpx, r1);
Nout = normalize(abs(det) * N - Rau2 * sign(det) * (clamp(ddx(h), -0.5, 0.5) * r1 + clamp(ddy(h), -0.5, 0.5) * r2));
Nout = normalize(Nout + bump);
Rout = saturate(lerp(Rau + (fein - 0.5) * 0.3 + patina * 0.35 + tief * 0.15, 0.22, Wet * 0.6));
Mout = metall ? 1 - patina : 0;
float puls = 0.85 + 0.15 * sin(T * 2.3 + gross * 6);
Eout = Augen * pow(VC.b, 1.5) * Glow * puls * lerp(0.6, 1.25, fein);
return saturate(col) * lerp(1, 0.65, Wet) * (1 - 0.7 * VC.b);
"""


# VA = Eckenfarbe A (eigener Ausgang, der Hauptausgang hat nur RGB). Vorne ist +Y im Modell. Schritt (Bogenmaß) und Lauf (0-1) setzt das Spiel; Schlange schlängelt auch im Stand ein wenig.
SCHWUNG = """
float g = (VA - 0.502) * 2; g = abs(g) < 0.01 ? 0 : g;
float3 o = float3(0, sin(Schritt) * g * 17, max(0, cos(Schritt) * sign(g)) * abs(g) * 8) * Lauf;
o.x += Schlange * sin(P.y / 17 - T * lerp(1.2, 6, Lauf)) * saturate(1.2 - P.z / 45) * lerp(0.35, 1, Lauf);
return o;
"""


def material():
    g = ak.Graph("M_Kreatur")
    g.m.set_editor_property("tangent_space_normal", False)
    raum = lambda von, nach: g.node("Transform", -600, transform_source_type=getattr(unreal.MaterialVectorCoordTransformSource, "TRANSFORMSOURCE_" + von), transform_type=getattr(unreal.MaterialVectorCoordTransform, "TRANSFORM_" + nach))
    nl = raum("WORLD", "LOCAL")   # alles klebt am Körper, auch das Relief
    g.link(g.node("VertexNormalWS"), nl, "")
    foto = lambda pfad: unreal.load_asset("/Game/" + pfad)
    fels = "Environment/Textures/ambientCG/Rock058/T_Rock058_"
    borke = "NiagaraExamples/StaticMesh/Pine_Bark_Piece_wjtsdevs/T_Pine_Bark_Piece_wjtsdevs_2K_"
    holz = "Environment/Textures/Eigen/T_Holz_"
    haut = "Characters/Echo/Materials/SkinMaterials/T_skin_"
    i = {"P": (g.node("LocalPosition"), ""), "N": (nl, ""), "VC": (g.node("VertexColor"), ""), "T": (g.node("Time"), ""),
         "Haut": g.farbe("Haut", (0.03, 0.05, 0.02)), "Akzent": g.farbe("Akzent", (0.2, 0.4, 0.1)), "Augen": g.farbe("Augen", (0.6, 1.0, 0.15)), "PatinaFarbe": g.farbe("PatinaFarbe", (0.06, 0.2, 0.16)),
         "Glow": g.scalar("Glow", 4.0), "Art": g.scalar("Art", 0.0), "Rau": g.scalar("Rau", 0.4), "Rau2": g.scalar("Relief", 0.35), "Patina": g.scalar("Patina", 0.0), "Wet": g.wetter("Wetness"),
         "TexC": g.textur("TexC", foto(fels + "BaseColor"), "c"), "TexN": g.textur("TexN", foto(fels + "Normal"), "n"), "Tile": g.scalar("Tile", 60.0), "Foto": g.scalar("Foto", 0.5), "Relief3": g.scalar("FotoRelief", 0.6), "Satt": g.scalar("Satt", 0.82), "Hell": g.scalar("Hell", 1.25)}
    c = g.custom(KREATUR, i, {"Nout": 3, "Rout": 1, "Mout": 1, "Eout": 3})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Rout", "MP_ROUGHNESS"), ("Mout", "MP_METALLIC"), ("Eout", "MP_EMISSIVE_COLOR")):
        g.out(c, pin, p)
    nw = raum("LOCAL", "WORLD")
    g.link(c, nw, "", "Nout")
    g.out(nw, "", "MP_NORMAL")
    s = g.custom(SCHWUNG, {"P": i["P"], "VA": (g.node("VertexColor"), "A"), "T": i["T"], "Schritt": g.scalar("Schritt", 0.0), "Lauf": g.scalar("Lauf", 0.0), "Schlange": g.scalar("Schlange", 0.0)}, {})
    w = g.node("Transform", -100, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    g.link(s, w, "")
    g.out(w, "", "MP_WORLD_POSITION_OFFSET")
    m = g.fertig()
    stein = {"TexC": foto(fels + "BaseColor"), "TexN": foto(fels + "Normal")}
    rinde = {"TexC": foto(borke + "D"), "TexN": foto(borke + "N")}
    for name, zahlen, farben, bilder in (
            ("Haut", {"Art": 0.0, "Rau": 0.30, "Relief": 0.3, "Hell": 1.8, "Tile": 14.0, "Foto": 0.0, "FotoRelief": 0.9}, {}, {"TexN": foto(haut + "N")}),
            ("Bronze", {"Art": 1.0, "Rau": 0.34, "Relief": 0.2, "Patina": 1.0, "Tile": 85.0, "Foto": 0.35, "FotoRelief": 0.22}, {}, stein),
            ("Eisen", {"Art": 1.0, "Rau": 0.45, "Relief": 0.3, "Patina": 0.75, "Tile": 70.0, "Foto": 0.4, "FotoRelief": 0.3}, {"PatinaFarbe": (0.1, 0.035, 0.014)}, stein),
            ("Borke", {"Art": 2.0, "Rau": 0.85, "Relief": 0.4, "Tile": 48.0, "Foto": 0.9, "FotoRelief": 1.3}, {}, rinde),
            ("Stein", {"Art": 3.0, "Rau": 0.85, "Relief": 0.2, "Tile": 75.0, "Foto": 0.95, "FotoRelief": 1.1, "Satt": 0.55}, {}, stein),
            ("Holz", {"Art": 2.0, "Rau": 0.6, "Relief": 0.2, "Hell": 1.5, "Tile": 40.0, "Foto": 0.8, "FotoRelief": 0.8}, {}, {"TexC": foto(holz + "B"), "TexN": foto(holz + "N")}),
            ("Fell", {"Art": 3.0, "Rau": 0.72, "Relief": 0.12, "Hell": 2.0, "Foto": 0.0, "FotoRelief": 0.0}, {}, {}),
            ("Matt", {"Art": 3.0, "Rau": 0.88, "Relief": 0.45, "Foto": 0.2, "FotoRelief": 0.2}, {}, {}),
            ("Schlange", {"Art": 3.0, "Rau": 0.16, "Relief": 0.12, "Schlange": 9.0, "Foto": 0.15, "FotoRelief": 0.15}, {}, {}),
            ("Glatt", {"Art": 3.0, "Rau": 0.12, "Relief": 0.08, "Foto": 0.55, "FotoRelief": 0.35}, {}, stein)):
        ak.inst("Kreatur" + name, m, zahlen, farben, bilder)


was = [a for a in sys.argv[1:] if a in ("import", "material")] or ["material", "import"]
if "material" in was:
    material()
if "import" in was:
    ak.do_import()
