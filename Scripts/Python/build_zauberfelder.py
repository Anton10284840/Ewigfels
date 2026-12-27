"""
Stoffe für stehende Zauber (AEwigfelsSpellObject): Lichtwand aus Waben und Nebelschwaden. Ziel /Game/VFX/Materials.
Aufruf im Editor: build_zauberfelder.py
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
alt_argv, sys.argv = sys.argv, ["x", "nichts"]
import build_akademie as ak  # noqa: E402

sys.argv = alt_argv
ak.MAT = "/Game/VFX/Materials"

RAUSCH = """
struct F {
  float h(float3 p) { p = frac(p * 0.3183 + 0.1); p *= 17; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
  float fbm(float3 p) { return n(p) * 0.55 + n(p * 2.1 + 5) * 0.28 + n(p * 4.3 + 9) * 0.17; }
} f;
"""

# UV: x über die Breite, y von oben nach unten. Waben glühen am Rand, Lichtwellen laufen hindurch, die Oberkante zerfasert.
WAND = RAUSCH + """
float2 m = float2(UV.x * Breite, (1 - UV.y) * 3.0);
float2 q = m * 2.6, r = float2(1, 1.7320508), h = r * 0.5;
float2 a = fmod(q + 100 * r, r) - h, b = fmod(q + 100 * r - h, r) - h;
float2 g = dot(a, a) < dot(b, b) ? a : b;
float2 zelle = q - g;
float d = max(abs(g.x), dot(abs(g), h));
float kante = smoothstep(0.40, 0.495, d), linie = smoothstep(0.468, 0.488, d);
float eigen = f.n(float3(zelle * 3.1, floor(T * 0.7)));
float puls = 0.5 + 0.5 * sin(T * 1.3 + f.n(float3(zelle * 1.7, 2)) * 6.28);
float welle = pow(saturate(1 - abs(frac(m.x * 0.16 + m.y * 0.10 - T * 0.22) - 0.5) * 5), 3);
float wolke = f.fbm(float3(m * 1.1, T * 0.25));
float seite = smoothstep(0, 0.10, UV.x) * smoothstep(0, 0.10, 1 - UV.x);
float oben = smoothstep(0.0, 0.42, UV.y + (wolke - 0.5) * 0.30);
float boden = exp(-m.y * 5.0);
float form = seite * oben;
float e = (linie * (0.55 + 1.2 * welle) + kante * 0.18 * puls + welle * 0.16 + wolke * 0.07 + step(0.86, eigen) * 0.16) * form + boden * seite * 0.9;
Oout = saturate((0.05 + linie * 0.45 + kante * 0.12 + welle * 0.10 + step(0.86, eigen) * 0.08) * form + boden * seite * 0.5) * Opacity;
return lerp(Color, 1, saturate(linie * welle * 0.6 + boden * 0.4)) * e * Glow;
"""

# Kugelhülle, die zum Rand hin verschwindet: mehrere übereinander ergeben weichen Nebel ohne Kante.
NEBEL = RAUSCH + """
float3 p = P / 170 + float3(T * 0.05, T * 0.03, -T * 0.02);
float w = f.fbm(p + f.n(p * 0.7) * 0.8);
float mitte = pow(saturate(dot(normalize(N), normalize(V))), 2.2);
Oout = saturate(mitte * smoothstep(0.25, 0.75, w) * Opacity);
return lerp(Color, 1, 0.55) * (0.55 + 0.6 * w) * Glow;
"""


def feld(name, code, eingang, opacity, glow, tiefe):
    g = ak.Graph(name)
    m = g.m
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", name.endswith("Wand"))
    e = dict(eingang(g), T=(g.node("Time"), ""), Color=g.farbe("Color", (0.1, 0.4, 1)), Glow=g.scalar("Glow", glow), Opacity=g.scalar("Opacity", opacity))
    c = g.custom(code, e, {"Oout": 1})
    g.out(c, "return", "MP_EMISSIVE_COLOR")
    d = g.node("DepthFade", fade_distance_default=tiefe)         # weich, wo Boden und Figuren hindurchgehen
    g.link(c, d, "Opacity", "Oout")
    g.out(d, "", "MP_OPACITY")
    g.fertig()
    unreal.log("ZAUBERFELD %s" % name)


def welt(g):
    p = g.node("TruncateLWC", -700)
    g.link(g.node("WorldPosition"), p, "")
    return {"P": (p, ""), "N": (g.node("PixelNormalWS"), ""), "V": (g.node("CameraVectorWS"), "")}


feld("M_Zauber_Wand", WAND, lambda g: {"UV": (g.node("TextureCoordinate"), ""), "Breite": g.scalar("Breite", 5.2)}, 1.0, 5.0, 12.0)
feld("M_Zauber_Nebel", NEBEL, welt, 0.5, 0.55, 120.0)
