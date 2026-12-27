"""
Phase 4 – baut den Akademie-Hof der Benchmark-Szene aus dem eigenen Baukasten (Scripts/Blender/akademie_bauteile.py).
  1. import    FBX-Teile nach /Game/Environment/Academy (Nanite, Eckenfarben)
  2. material  Stein, Dach, Kupfer, Glas, Holz, Eisen, Wasser, Laub … (Texturen: create_photoreal.py)
  3. hof       Teile, Bäume, Farn, Felsen nach Content/Data/World/Benchmark_Hof.json in L_Benchmark_Hof setzen
Alles Gesetzte: Tag "Benchmark", Ordner Benchmark/Akademie, wird beim nächsten Lauf ersetzt. Beliebig wiederholbar.

Im Editor (Cmd):  py "<Projekt>/Scripts/Python/build_akademie.py" [import] [material] [hof]     (ohne Angabe: alles)
FBX-Ordner: Umgebungsvariable EWIGFELS_AKADEMIE_FBX, sonst Saved/Akademie.
"""
import json
import math
import os
import random
import sys

import unreal

MAP_PATH = "/Game/Maps/L_Benchmark_Hof"
DEST = "/Game/Environment/Academy"
MAT = "/Game/Environment/Materials"
PRAEFIX = "MI_Akad_"   # build_prolog.py nimmt einen eigenen
ACG = "/Game/Environment/Textures/ambientCG"
TAG, FOLDER = "Benchmark", "Benchmark/Akademie"
FBX_DIR = os.environ.get("EWIGFELS_AKADEMIE_FBX") or os.path.abspath(os.path.join(unreal.Paths.project_saved_dir(), "Akademie"))

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log("[Ewigfels Akademie] " + msg)


def warn(msg):
    unreal.log_warning("[Ewigfels Akademie] " + msg)


def load(path):
    if path and eal.does_asset_exist(path):
        return unreal.load_asset(path)
    warn("fehlt: %s" % path)
    return None


# ---------- 1. Import ----------

def do_import():
    files = sorted(f for f in os.listdir(FBX_DIR) if f.lower().endswith(".fbx"))
    tasks = []
    for f in files:
        ui = unreal.FbxImportUI()
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_as_skeletal", False)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("import_materials", False)
        ui.set_editor_property("import_textures", False)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        d = ui.static_mesh_import_data
        d.set_editor_property("combine_meshes", True)
        d.set_editor_property("auto_generate_collision", False)
        d.set_editor_property("generate_lightmap_u_vs", False)
        d.set_editor_property("build_nanite", True)
        d.set_editor_property("remove_degenerates", False)
        d.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        d.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        t = unreal.AssetImportTask()
        t.filename, t.destination_path = os.path.join(FBX_DIR, f), DEST
        t.automated, t.replace_existing, t.save, t.options = True, True, False, ui
        tasks.append(t)
    tools.import_asset_tasks(tasks)
    for f in files:
        m = load(DEST + "/" + f[:-4])
        if not m:
            continue
        ns = m.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", not any(k in f for k in ("Regen", "Dampf", "Kreatur_Eis", "Voegel")))   # Nanite kann nicht durchsichtig, Vögel bewegen sich weit
        if any(k in f for k in ("Gras", "gras", "Efeu", "Laub", "Bluete", "Wiese", "Kuebel", "Tanne")):   # dünne Blätter behalten in der Ferne ihre Fläche
            try:
                ns.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
            except Exception:
                warn("Nanite-Flächenerhalt nicht verfügbar")
        m.set_editor_property("nanite_settings", ns)
        b = m.get_editor_property("body_setup")
        if b and "Kampf" in f:   # beweglich: einfache Hülle, sonst rechnet die Physik nicht
            unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_convex_decomposition_collisions(m, 1, 24, 100000)
            b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        elif b:   # genaue Kollision: Durchgänge und Bögen bleiben begehbar
            b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assign_slots(m)
        eal.save_loaded_asset(m)
    log("Import: %d Teile" % len(files))


def assign_slots(mesh):
    slots = mesh.get_editor_property("static_materials")
    for i, s in enumerate(slots):
        name = str(s.get_editor_property("imported_material_slot_name")) or str(s.get_editor_property("material_slot_name"))
        path = "%s/%s%s" % (MAT, PRAEFIX, name)
        if eal.does_asset_exist(path):
            mesh.set_material(i, unreal.load_asset(path))
        else:
            warn("%s: kein Material für %s" % (mesh.get_name(), name))


# ---------- 2. Material ----------

RAUSCH = """
struct FR {
  float h(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
  float f(float3 p) { return n(p) * 0.55 + n(p * 2.13 + 7.1) * 0.28 + n(p * 4.31 + 3.7) * 0.17; }
}; FR R;
"""

# Weltbezogen, drei Projektionen, echte Welt-Normalen; Schmutz unten, Moos oben, Nässe und Pfützen aus MPC_Weather
STEIN = RAUSCH + """
float3 w = pow(abs(N), 6); w /= max(dot(w, 1), 1e-4);
float2 ux = P.yz / Tile, uy = P.xz / Tile, uz = P.xy / Tile;
float3 c = w.x * Texture2DSample(TexC, TexCSampler, ux).rgb + w.y * Texture2DSample(TexC, TexCSampler, uy).rgb + w.z * Texture2DSample(TexC, TexCSampler, uz).rgb;
float3 mw = Texture2DSampleLevel(TexC, TexCSampler, float2(0.5, 0.5), 11).rgb;
c = lerp(c, dot(c, float3(0.3, 0.6, 0.1)) * float3(1.03, 1.0, 0.95), Fels * 0.8);   // Fels: Rostadern des Fotos dämpfen
c = lerp(c, dot(c, float3(0.3, 0.6, 0.1)) * float3(1.03, 1.0, 0.95), Ader); mw = lerp(mw, dot(mw, float3(0.3, 0.6, 0.1)) * float3(1.03, 1.0, 0.95), Ader);
float3 detail = lerp(1, c / max(mw, 0.02), Detail);
float ro = w.x * Texture2DSample(TexR, TexRSampler, ux).r + w.y * Texture2DSample(TexR, TexRSampler, uy).r + w.z * Texture2DSample(TexR, TexRSampler, uz).r;
float ao = w.x * Texture2DSample(TexA, TexASampler, ux).r + w.y * Texture2DSample(TexA, TexASampler, uy).r + w.z * Texture2DSample(TexA, TexASampler, uz).r;
float3 tx = UnpackNormalMap(Texture2DSample(TexN, TexNSampler, ux)).xyz, ty = UnpackNormalMap(Texture2DSample(TexN, TexNSampler, uy)).xyz, tz = UnpackNormalMap(Texture2DSample(TexN, TexNSampler, uz)).xyz;
float gross = R.f(P / 420), mittel = R.f(P / 95 + 31), fein = R.n(P / 11);
float3 col = Tint * detail * lerp(1 - Streuung, 1 + Streuung, VC.r) * lerp(float3(0.93, 0.98, 1.06), float3(1.08, 1.0, 0.88), VC.g);
col *= lerp(0.74, 1.2, gross);
// Mauerfugen auf glatten Flächen: 42 cm hohe Lagen, versetzte Quader, jeder mit eigenem Ton und gebrochener Kante
float3 U = abs(N.x) > abs(N.y) ? float3(0, 1, 0) : float3(1, 0, 0);
float px = max(length(ddx(P)), length(ddy(P))), ft = Fuge * (1 - saturate(abs(N.z) * 1.6)) * saturate(1.5 - px / 3);
float lage = P.z / 42, zeile = floor(lage), laenge = dot(P, U) / 86 + R.h(float3(zeile, 5, 1)), spalte = floor(laenge);
float2 fr = float2(frac(laenge), frac(lage)), fd = min(fr, 1 - fr) * float2(86, 42) + (mittel - 0.5) * 1.6;
col *= lerp(1, lerp(0.76, 1.22, R.h(float3(zeile, spalte, 9))), ft) * (1 - 0.62 * ft * smoothstep(1.5, 0.4, min(fd.x, fd.y)));
float2 fase = saturate(1 - fd / 3.5) * (step(0.5, fr) * 2 - 1) * 0.5 * ft;
float lauf = R.f(float3(P.x / 26, P.y / 26, P.z / 480)) * (1 - abs(N.z));      // Regenspuren
col *= lerp(1, 0.5, smoothstep(0.5, 0.8, lauf) * Schmutz);
float unten = saturate(1 - P.z / 230) * (1 - saturate(N.z));
col *= lerp(1, 0.52, unten * Schmutz * smoothstep(0.25, 0.75, mittel));
float moos = smoothstep(0.56, 0.74, mittel * 0.62 + gross * 0.24 + saturate(N.z) * 0.2 + unten * 0.2) * Moos;
col = lerp(col, float3(0.055, 0.075, 0.022) * lerp(0.6, 1.6, fein) * lerp(0.8, 1.25, detail.g), moos);
float weit = R.f(P / 2600 + 5);                                               // Fels in der Ferne: Gesteinsbänke und Bergwiese
col *= lerp(1, lerp(0.62, 1.22, smoothstep(0.35, 0.65, R.f(float3(P.xy / 5200, P.z / 340)))), Fels);
float3 felsN = 0;
if (Fels > 0.5) {   // Klippen: grobe Brüche als Relief, tiefe senkrechte Risse, helle Kanten
  float3 q = float3(P.xy / 480, P.z / 260), q2 = float3(P.xy / 1500, P.z / 900) + 7; float e = 0.14, a = R.f(q), b = R.f(q2);
  felsN = -float3(R.f(q + float3(e, 0, 0)) - a, R.f(q + float3(0, e, 0)) - a, R.f(q + float3(0, 0, e)) - a) * 3.2
        - float3(R.f(q2 + float3(e, 0, 0)) - b, R.f(q2 + float3(0, e, 0)) - b, R.f(q2 + float3(0, 0, e)) - b) * 3.0;
  float riss = smoothstep(0.045, 0.0, abs(R.f(float3(P.xy / 620, P.z / 2400) + 3) - 0.5));
  col *= (1 - 0.6 * riss) * lerp(0.62, 1.3, smoothstep(0.3, 0.68, a));
}
float wiese = smoothstep(0.5, 0.72, N.z + felsN.z * 0.25 + (weit - 0.5) * 0.7) * Fels;
col = lerp(col, lerp(float3(0.05, 0.068, 0.018), float3(0.13, 0.14, 0.04), weit) * lerp(0.75, 1.25, mittel), wiese); moos = max(moos, wiese);
float rough = lerp(saturate(ro * RauMul), 0.95, moos);
float oben = saturate(N.z * 1.6 - 0.5);
float nass = Wet * lerp(0.55, 1, oben);
col *= lerp(1, 0.5, nass);
rough = lerp(rough, rough * 0.42 + 0.05, nass);
float pf = smoothstep(0.52, 0.6, R.f(float3(P.xy / 210, 3.3)) + 0.05 * mittel) * saturate(N.z * 6 - 5) * Puddle * step(P.z, 30) * PfuetzeAn;
rough = lerp(rough, 0.03, pf); col *= lerp(1, 0.6, pf); ao = lerp(ao, 1, pf);
float3 nn = N + NStr * (w.x * float3(0, tx.x, tx.y) + w.y * float3(ty.x, 0, ty.y) + w.z * float3(tz.x, tz.y, 0)) * (1 - 0.94 * pf) * (1 - 0.5 * moos);
nn += U * fase.x + float3(0, 0, fase.y) + felsN * (1 - 0.6 * wiese);
Nout = normalize(lerp(nn, float3(0, 0, 1), pf * 0.9));
Rout = rough; Aout = lerp(1, ao, 0.8);
return saturate(col);
"""

# Waldboden/Beeterde: Kies-Weg (Eckenfarbe G) gegen Laub-Erde
ERDE = RAUSCH + """
float2 u = P.xy / Tile, u2 = float2(P.x * 0.8 - P.y * 0.6, P.x * 0.6 + P.y * 0.8) / (Tile * 2.7);
float3 a = Texture2DSample(TexC, TexCSampler, u).rgb, b = Texture2DSample(TexC, TexCSampler, u2).rgb;
float g = R.f(P / 330), m = R.f(P / 60 + 9), f = R.n(P / 7);
float k = smoothstep(0.35, 0.65, g);
float3 kies = lerp(a, b, k) * float3(0.95, 0.88, 0.78);
float3 humus = lerp(float3(0.045, 0.031, 0.02), float3(0.11, 0.07, 0.038), m) * lerp(0.6, 1.4, f) * lerp(0.7, 1.4, dot(a, 0.6));
float3 gruen = float3(0.05, 0.07, 0.022) * lerp(0.6, 1.6, f);
humus = lerp(humus, gruen, smoothstep(0.5, 0.68, m * 0.5 + g * 0.5));
float weg = saturate(VC.g * 1.4 - m * 0.55);
float3 col = lerp(humus, kies, weg);
float3 ta = UnpackNormalMap(Texture2DSample(TexN, TexNSampler, u)).xyz, tb = UnpackNormalMap(Texture2DSample(TexN, TexNSampler, u2)).xyz;
float2 t = lerp(ta.xy, tb.xy, k);
float pf = smoothstep(0.55, 0.63, R.f(float3(P.xy / 170, 1.7))) * saturate(N.z * 8 - 7) * Puddle * saturate(weg + 0.3);
Nout = normalize(lerp(N + NStr * float3(t, 0), float3(0, 0, 1), pf));
Rout = lerp(lerp(0.92, 0.45, Wet), 0.03, pf); Aout = 1;
return col * lerp(1, 0.55, Wet);
"""

# Bleiverglasung: Rauten, je Scheibe eigener Ton, vereinzelt farbig; leuchtet von innen
GLAS = RAUSCH + """
float q = (P.x + P.y) / 17.0, v = P.z / 22.0;
float2 d = float2(q + v, q - v), i = floor(d), f = abs(frac(d) - 0.5);
float blei = smoothstep(0.455, 0.475, max(f.x, f.y));
float z = R.h(float3(i, 2.0)), z2 = R.h(float3(i, 7.0));
float3 t = lerp(float3(1.0, 0.62, 0.26), float3(1.0, 0.78, 0.45), z);
t = lerp(t, float3(0.95, 0.2, 0.06), step(0.93, z2)); t = lerp(t, float3(0.2, 0.55, 0.75), step(z2, 0.06));
float raum = lerp(0.35, 1.3, R.f(P / 130 + VC * 40));
Eout = t * Glow * raum * lerp(0.7, 1.15, z) * (1 - blei);
Rout = lerp(0.12 + 0.1 * z, 0.6, blei);
Nout = normalize(N + (1 - blei) * 0.045 * float3(z - 0.5, z2 - 0.5, z - z2));
return lerp(float3(0.02, 0.025, 0.03), float3(0.015, 0.015, 0.016), blei);
"""

WASSER = RAUSCH + """
float3 p = float3(P.xy / 14, T * 0.9); float e = 0.35;
float a = R.f(p), dx = R.f(p + float3(e, 0, 0)) - a, dy = R.f(p + float3(0, e, 0)) - a;
Nout = normalize(N + float3(dx, dy, 0) * -0.55);
Rout = 0.04;
return float3(0.01, 0.028, 0.03);
"""


class Graph:
    def __init__(self, name):
        path = "%s/%s" % (MAT, name)
        self.m = unreal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
        mel.delete_all_material_expressions(self.m)
        self.m.set_editor_property("used_with_nanite", True)
        self.y = -900

    def node(self, cls, x=-900, **props):
        n = mel.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + cls), x, self.y)
        self.y += 130
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def link(self, a, b, pin, out=""):
        if not mel.connect_material_expressions(a, out, b, pin):
            warn("%s: Verbindung %s fehlgeschlagen" % (self.m.get_name(), pin))

    def custom(self, code, inputs, outputs):
        """inputs: Name -> (Knoten, Ausgang); outputs: Name -> 1|3"""
        c = self.node("Custom", -300, code=code, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        ins = []
        for k in inputs:
            i = unreal.CustomInput()
            i.set_editor_property("input_name", k)
            ins.append(i)
        c.set_editor_property("inputs", ins)
        outs = []
        for k, n in outputs.items():
            o = unreal.CustomOutput()
            o.set_editor_property("output_name", k)
            o.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3 if n == 3 else unreal.CustomMaterialOutputType.CMOT_FLOAT1)
            outs.append(o)
        c.set_editor_property("additional_outputs", outs)
        for k, (n, out) in inputs.items():
            self.link(n, c, k, out)
        return c

    def basis(self):
        """Weltposition (gekürzt), Normale, Eckenfarbe."""
        p = self.node("TruncateLWC", -700)
        self.link(self.node("WorldPosition"), p, "")
        return {"P": (p, ""), "N": (self.node("VertexNormalWS"), ""), "VC": (self.node("VertexColor"), "")}

    def scalar(self, name, val):
        return (self.node("ScalarParameter", parameter_name=name, default_value=val), "")

    def farbe(self, name, rgb):
        return (self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*rgb, 1)), "")

    def textur(self, name, default, kind):
        st = {"c": unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "n": unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "m": unreal.MaterialSamplerType.SAMPLERTYPE_MASKS}[kind]
        return (self.node("TextureObjectParameter", parameter_name=name, texture=default, sampler_type=st), "")

    def wetter(self, name):
        return (self.node("CollectionParameter", collection=unreal.load_asset("/Game/Environment/Materials/MPC_Weather"), parameter_name=name), "")

    def out(self, node, pin, prop):
        mel.connect_material_property(node, pin, getattr(unreal.MaterialProperty, prop))

    def fertig(self):
        mel.recompile_material(self.m)
        eal.save_loaded_asset(self.m)
        return self.m


def tex(asset, kind):
    return load("%s/%s/T_%s_%s" % (ACG, asset, asset, kind))


def mat_stein(name, code, extra):
    g = Graph(name)
    g.m.set_editor_property("tangent_space_normal", False)
    i = g.basis()
    i.update(TexC=g.textur("TexC", tex("Rock058", "BaseColor"), "c"), TexN=g.textur("TexN", tex("Rock058", "Normal"), "n"),
             Tile=g.scalar("Tile", 250), NStr=g.scalar("NStr", 1.0), Wet=g.wetter("Wetness"), Puddle=g.wetter("Puddles"))
    if extra:
        i.update(TexR=g.textur("TexR", tex("Rock058", "Roughness"), "m"), TexA=g.textur("TexA", tex("Rock058", "AO"), "m"), Tint=g.farbe("Tint", (0.3, 0.3, 0.3)),
                 Detail=g.scalar("Detail", 0.7), Streuung=g.scalar("Streuung", 0.25), Schmutz=g.scalar("Schmutz", 0.8), Moos=g.scalar("Moos", 0.8),
                 RauMul=g.scalar("RauMul", 1.0), PfuetzeAn=g.scalar("PfuetzeAn", 0.0), Fels=g.scalar("Fels", 0.0), Ader=g.scalar("Ader", 0.65), Fuge=g.scalar("Fuge", 0.0))
    c = g.custom(code, i, {"Nout": 3, "Rout": 1, "Aout": 1})
    g.out(c, "return", "MP_BASE_COLOR")
    g.out(c, "Nout", "MP_NORMAL")
    g.out(c, "Rout", "MP_ROUGHNESS")
    g.out(c, "Aout", "MP_AMBIENT_OCCLUSION")
    if extra:
        g.out(g.scalar("Metall", 0.0)[0], "", "MP_METALLIC")
    return g.fertig()


def mat_ding():
    """Bewegliche Kleinteile (Fass, Kiste, Schild, Puppe): Muster klebt am Teil, nicht an der Welt. Art: 0 Holz, 1 Metall, 2 Stoff."""
    g = Graph("M_Akad_Ding")
    g.m.set_editor_property("tangent_space_normal", False)
    i = {"P": (g.node("LocalPosition"), ""), "N": (g.node("VertexNormalWS"), ""), "VC": (g.node("VertexColor"), "")}
    i.update(Tint=g.farbe("Tint", (0.2, 0.12, 0.06)), Art=g.scalar("Art", 0.0), Rau=g.scalar("Rau", 0.7), Wet=g.wetter("Wetness"))
    c = g.custom(RAUSCH + """
float3 q = P + VC.b * 370; float gross = R.f(q / 23), fein = R.n(q / 1.1);
float faser = R.f(float3(q.x * 1.1, q.y * 1.1, q.z * 0.07)), ring = frac(R.n(float3(q.xy * 0.16, q.z * 0.012)) * 7);
float gewebe = 0.5 + 0.25 * sin(P.x * 11) * sin(P.z * 11) + 0.25 * sin(P.y * 11);
float3 holz = Tint * lerp(0.45, 1.5, faser) * lerp(0.8, 1.1, ring) * lerp(0.6, 1.4, VC.r);
float rost = smoothstep(0.52, 0.72, gross * 0.7 + fein * 0.3);
float3 metall = Tint * lerp(0.7, 1.25, gross) * lerp(1, 0.55, rost);
float3 stoff = Tint * lerp(0.75, 1.15, gewebe) * lerp(0.55, 1.25, gross) * lerp(0.7, 1.3, VC.r);
float3 col = Art < 0.5 ? holz : (Art < 1.5 ? metall : stoff);
float h = Art < 0.5 ? faser : (Art < 1.5 ? fein * 0.35 : gewebe * 0.7);
float3 g3 = float3(ddx(h), ddy(h), 0); float3 dpx = ddx(WP), dpy = ddy(WP);
float3 r1 = cross(dpy, N), r2 = cross(N, dpx); float det = dot(dpx, r1);
Nout = normalize(abs(det) * N - 0.35 * sign(det) * clamp(g3.x, -0.5, 0.5) * r1 - 0.35 * sign(det) * clamp(g3.y, -0.5, 0.5) * r2);
Rout = lerp(saturate(Rau + (fein - 0.5) * 0.25 + (Art > 0.5 && Art < 1.5 ? rost * 0.3 : 0)), 0.25, Wet * 0.6);
Mout = (Art > 0.5 && Art < 1.5) ? 1 - 0.5 * rost : 0;
return saturate(col) * lerp(1, 0.6, Wet);
""", dict(i, WP=(g.node("WorldPosition"), "")), {"Nout": 3, "Rout": 1, "Mout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS"), ("Mout", "MP_METALLIC")):
        g.out(c, pin, p)
    return g.fertig()


def mat_huelle():
    """Farbschild um Gegner: Rand leuchtet, Wabenlinien wandern, Flash hellt beim Treffer auf. Color, Glow, Flash setzt der Code."""
    g = Graph("M_Kampf_Huelle")
    g.m.set_editor_property("used_with_nanite", False)
    g.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    g.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.m.set_editor_property("two_sided", True)
    c = g.custom(RAUSCH + """
float f = pow(1 - saturate(abs(dot(normalize(N), normalize(V)))), 2.6);
float2 u = float2(atan2(L.y, L.x) * 3.82, L.z / 14 + T * 0.05); u.x += 0.5 * fmod(floor(abs(u.y) + 100), 2);
float2 k = abs(frac(u) - 0.5); float wabe = smoothstep(0.40, 0.49, max(k.x, k.y));
float lauf = smoothstep(0.55, 0.8, R.f(float3(L.xy / 26, L.z / 26 - T * 0.5)));
float a = f * 0.9 + wabe * (0.035 + 0.3 * lauf + 0.25 * f) + Flash * (0.25 + wabe * 0.8);
return Color * Glow * a;
""", {"N": (g.node("PixelNormalWS"), ""), "V": (g.node("CameraVectorWS"), ""), "L": (g.node("LocalPosition"), ""), "T": (g.node("Time"), ""),
      "Color": g.farbe("Color", (1, 0.2, 0.1)), "Glow": g.scalar("Glow", 3.0), "Flash": g.scalar("Flash", 0.0)}, {})
    g.out(c, "", "MP_EMISSIVE_COLOR")
    return g.fertig()


def mat_glas():
    g = Graph("M_Akad_Glas")
    g.m.set_editor_property("tangent_space_normal", False)
    i = g.basis()
    i["Glow"] = g.scalar("Glow", 6.0)
    c = g.custom(GLAS, i, {"Nout": 3, "Rout": 1, "Eout": 3})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS"), ("Eout", "MP_EMISSIVE_COLOR")):
        g.out(c, pin, p)
    return g.fertig()


def mat_wasser():
    g = Graph("M_Akad_Wasser")
    g.m.set_editor_property("tangent_space_normal", False)
    i = g.basis()
    i["T"] = (g.node("Time"), "")
    c = g.custom(WASSER, i, {"Nout": 3, "Rout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS")):
        g.out(c, pin, p)
    return g.fertig()


def mat_see():
    """Bergsee: drei Wellengrößen mit wandernden Böen, am Ufer ein Schaumsaum (Abstand aus den Distanzfeldern)."""
    g = Graph("M_Akad_See")
    g.m.set_editor_property("tangent_space_normal", False)
    i = g.basis()
    i.update(V=(g.node("CameraVectorWS"), ""), Klar=g.scalar("Klar", 0.0), T=(g.node("Time"), ""), Weit=(g.node("PixelDepth"), ""), Ufer=(g.node("DistanceToNearestSurface"), ""), Wet=g.wetter("Wetness"),
             Fall1=g.farbe("Fall1", (0, 0, 1)), Fall2=g.farbe("Fall2", (0, 0, 1)))   # Wasserfälle: x, y, Breite
    c = g.custom(RAUSCH + """
struct KI {   // Kiesel: Voronoi-Zellen; x = Rand, yz = Zufall je Stein
  float3 k(float2 q) { float2 i = floor(q), f = frac(q); float a = 9, b = 9; float2 id = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float2 c = i + float2(x, y); FR R; float2 h = float2(R.h(float3(c, 1)), R.h(float3(c, 4)));
      float2 d = float2(x, y) + 0.15 + 0.7 * h - f; float l = dot(d, d); if (l < a) { b = a; a = l; id = h; } else if (l < b) b = l; }
    return float3(sqrt(b) - sqrt(a), id); }
}; KI K;
float2 k = 0; float e = 0.3, boe = smoothstep(0.35, 0.7, R.f(float3(P.xy / 9000 + T * 0.01, T * 0.02)));
float3 p; float a;
p = float3((P.xy + T * float2(60, 35)) / 420, T * 0.25); a = R.n(p); k += float2(R.n(p + float3(e, 0, 0)) - a, R.n(p + float3(0, e, 0)) - a) * 0.10;
p = float3((P.xy + T * float2(-25, 40)) / 110, T * 0.5); a = R.n(p); k += float2(R.n(p + float3(e, 0, 0)) - a, R.n(p + float3(0, e, 0)) - a) * 0.13 * lerp(0.3, 1, boe) * saturate(1 - Weit / 30000);
p = float3(P.xy / 24, T * 1.1); a = R.n(p); k += float2(R.n(p + float3(e, 0, 0)) - a, R.n(p + float3(0, e, 0)) - a) * 0.10 * lerp(0.2 + Wet, 1, boe) * saturate(1 - Weit / 5000);
float u = max(Ufer, 0);
float saum = smoothstep(0.5, 0.72, R.f(float3(P.xy / 60, T * 0.35)) + 0.32 * sin(u / 45 - T * 1.3) * exp(-u / 260) + 0.45 * exp(-u / 70) - 0.12 - 0.35 * smoothstep(0.35, 0.65, R.f(float3(P.xy / 170 + 9, T * 0.12)))) * exp(-u / 200) * 0.6 * smoothstep(0, 12, Ufer);
float3 fall[2] = {Fall1, Fall2};
for (int n = 0; n < 2; n++) {   // Schaum und Ringwellen am Fuß der Wasserfälle
  float2 r = P.xy - fall[n].xy; float l = length(r) / fall[n].z, nah = exp(-l * 0.4);
  k += r / max(length(r), 1) * sin(l * 16 - T * 5) * 0.12 * nah * saturate(1 - Weit / 30000);
  saum = max(saum, smoothstep(0.5, 0.85, nah * 0.95 + (R.f(float3(P.xy / 110, T * 0.6)) - 0.5) * 0.9));
}
Nout = normalize(float3(-k, 1));
Rout = lerp(lerp(0.05, 0.16, saturate(Weit / 60000)), 0.6, saum);
float3 tiefblau = float3(0.002, 0.008, 0.009);
if (Klar > 0.5) {   // Grund durchs Wasser: Blick gebrochen, Kiesel, Lichtnetz, mit der Tiefe grün und dunkel
  float t = VC.r * 300;
  float2 q = P.xy - k * t * 0.7 - V.xy / max(V.z, 0.18) * t * 0.72;
  float3 g1 = K.k(q / 34), g2 = K.k(q / 11 + 5); float gross = step(0.45, g1.y);
  float3 st = lerp(g2, g1, gross);
  float3 grund = lerp(float3(0.11, 0.095, 0.07), float3(0.30, 0.27, 0.21), st.y) * lerp(1, float3(0.75, 0.95, 0.7), st.z * 0.7) * lerp(0.28, 1, smoothstep(0.02, 0.22, st.x));
  grund *= lerp(0.6, 1.2, R.f(float3(q / 130, 1)));
  float2 w = q / 48 + float2(R.f(float3(q / 60, T * 0.35)), R.f(float3(q / 60 + 9, T * 0.3))) * 1.6;
  grund *= 1 + 1.6 * exp(-t / 110) * pow(1 - abs(2 * R.n(float3(w, T * 0.4)) - 1), 7);
  tiefblau = lerp(grund * 0.85, tiefblau, 1 - exp(-(t + 4) * float3(0.017, 0.0095, 0.012)));
  tiefblau = lerp(tiefblau, tiefblau * 0.5, smoothstep(9, 0, t));   // nasser Rand
  saum *= 0.55;
}
return lerp(tiefblau, float3(0.7, 0.76, 0.76), saum);
""", i, {"Nout": 3, "Rout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS")):
        g.out(c, pin, p)
    return g.fertig()


def mat_blatt():
    """Gras, Efeu, Laub: zweiseitig mit durchscheinendem Licht. Eckenfarbe R/G = Ton, B = Höhe am Halm (nur Gras)."""
    g = Graph("M_Akad_Blatt")
    g.m.set_editor_property("two_sided", True)
    g.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    g.m.set_editor_property("tangent_space_normal", False)
    i = g.basis()
    i.update(A=g.farbe("FarbeA", (0.05, 0.1, 0.02)), B=g.farbe("FarbeB", (0.12, 0.17, 0.04)), C=g.farbe("FarbeC", (0.25, 0.2, 0.07)),
             Selten=g.scalar("Selten", 0.12), Halm=g.scalar("Halm", 0.0), Wet=g.wetter("Wetness"), Durch=g.scalar("Durch", 0.8))
    c = g.custom(RAUSCH + """
float3 col = lerp(A, B, VC.r); col = lerp(col, C, step(1 - Selten, VC.g));
col *= lerp(0.7, 1.3, R.f(P / 160));
col *= lerp(1, lerp(0.35, 1.25, VC.b), Halm);
Sout = col * Durch * lerp(float3(1, 1, 1), float3(1.3, 1.25, 0.6), 0.6);
Nout = normalize(lerp(N, float3(0, 0, 1), 0.55 * Halm));
Rout = lerp(0.62, 0.28, Wet);
return col * lerp(1, 0.75, Wet);
""", i, {"Sout": 3, "Rout": 1, "Nout": 3})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Sout", "MP_SUBSURFACE_COLOR"), ("Rout", "MP_ROUGHNESS"), ("Nout", "MP_NORMAL")):
        g.out(c, pin, p)
    return g.fertig()


def mat_regen():
    """Fallende Tropfen-Striche: durchscheinend, vom Licht getroffen; Bewegung im Material (Fall = 0: steht still)."""
    g = Graph("M_Akad_Regen")
    g.m.set_editor_property("used_with_instanced_static_meshes", True)   # AEwigfelsSky setzt die Zellen als Instanzen
    g.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    g.m.set_editor_property("two_sided", True)
    g.m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    g.out(g.farbe("Color", (0.75, 0.85, 1.0))[0], "", "MP_BASE_COLOR")
    g.out(g.scalar("Deckung", 0.4)[0], "", "MP_OPACITY")
    g.out(g.scalar("Rauheit", 0.4)[0], "", "MP_ROUGHNESS")
    c = g.custom("float h = 1000; return float3(0, 0, Fall * h * (frac(VC.r - T * lerp(0.95, 1.15, frac(VC.r * 37))) - VC.r));",
                 {"VC": (g.node("VertexColor"), ""), "T": (g.node("Time"), ""), "Fall": g.scalar("Fall", 1.0)}, {})
    g.out(c, "", "MP_WORLD_POSITION_OFFSET")
    return g.fertig()


def mat_wasserfall():
    """Fallendes Wasser: Strähnen laufen in der Welt nach unten, Eckenfarbe R = Dichte (Rand franst aus)."""
    g = Graph("M_Akad_Wasserfall")
    g.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    g.m.set_editor_property("two_sided", True)
    i = g.basis()
    i["T"] = (g.node("Time"), "")
    c = g.custom(RAUSCH + """
float3 q = float3(P.xy / 55, (P.z + T * 1400) / 900);
float a = R.f(q), b = R.f(q * 2.7 + 11), s = a * 0.65 + b * 0.35;
Mout = smoothstep(0.62, 0.95, VC.r + s);
Rout = lerp(0.12, 0.7, s);
return lerp(float3(0.16, 0.27, 0.3), float3(0.82, 0.88, 0.9), smoothstep(0.38, 0.62, s));
""", i, {"Mout": 1, "Rout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Mout", "MP_OPACITY_MASK"), ("Rout", "MP_ROUGHNESS")):
        g.out(c, pin, p)
    return g.fertig()


def mat_strahl():
    """Brunnenstrahl: Strähnen laufen im Strahl nach unten, reißen unten zu Tropfen auf; G = Schaumteller mit Ringen.
    Gerastert statt durchscheinend, weil das Teil Nanite ist."""
    g = Graph("M_Akad_Strahl")
    g.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    g.m.set_editor_property("two_sided", True)
    i = g.basis()
    i.update(T=(g.node("Time"), ""), V=(g.node("CameraVectorWS"), ""))
    c = g.custom(RAUSCH + """
float k = VC.r, fall = sqrt(k + 0.04) * 9 - T * 7;   // gleichmäßig beschleunigt
float a = R.f(float3(P.xy / 1.6, fall * 0.9 + VC.b * 40)), b = R.f(float3(P.xy / 4, fall * 2.4 + VC.b * 17));
float rand = 1 - saturate(abs(dot(N, V)));
float dicht = 0.28 + 0.5 * rand + 0.75 * smoothstep(0.45, 0.7, a) - 0.95 * smoothstep(0.35, 1.0, k) * smoothstep(0.62, 0.4, b);
float hell = smoothstep(0.5, 0.72, a) * 0.6 + smoothstep(0.55, 1.0, k) * 0.35;
if (VC.g > 0.5) {
  float r = VC.r;
  float s = R.f(float3(P.xy / 3.2, T * 2.2)), welle = 0.5 + 0.5 * sin(r * 22 - T * 11);
  dicht = smoothstep(1.0, 0.1, r) * (smoothstep(0.42, 0.62, s) * 1.2 + welle * 0.25) + smoothstep(0.25, 0.0, r) * 0.6;
  hell = 0.55 * smoothstep(0.4, 0.7, s);
}
float2 px = Parameters.SvPosition.xy + 5.588238 * (View.StateFrameIndexMod8);
Mout = dicht - frac(52.9829189 * frac(dot(px, float2(0.06711056, 0.00583715)))) + 0.5;
Rout = lerp(0.08, 0.5, hell);
return lerp(float3(0.10, 0.17, 0.19), float3(0.72, 0.8, 0.84), saturate(hell));
""", i, {"Mout": 1, "Rout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Mout", "MP_OPACITY_MASK"), ("Rout", "MP_ROUGHNESS")):
        g.out(c, pin, p)
    return g.fertig()


def mat_dunst():
    """Wasserdunst: Kugel, die zum Rand und an Flächen weich ausläuft, mit aufsteigenden Schwaden."""
    g = Graph("M_Akad_Dunst")
    g.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    g.m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    i = g.basis()
    weich = g.node("DepthFade", fade_distance_default=500.0)
    i.update(T=(g.node("Time"), ""), V=(g.node("CameraVectorWS"), ""), Tief=(weich, ""), Dicht=g.scalar("Dicht", 0.55))
    c = g.custom(RAUSCH + """
float s = R.f(float3(P.xy / 420, (P.z - T * 130) / 420 + T * 0.05));
Oout = pow(saturate(dot(N, V)), 2.5) * smoothstep(0.25, 0.75, s) * Tief * Dicht;
return float3(0.86, 0.9, 0.93);
""", i, {"Oout": 1})
    g.out(c, "return", "MP_BASE_COLOR")
    g.out(c, "Oout", "MP_OPACITY")
    return g.fertig()


def mat_fernberg():
    """Bergkette am Horizont: Bergwald, Fels, Schnee nach Höhe und Neigung. Billig, weil nur aus der Ferne zu sehen."""
    g = Graph("M_Akad_Fernberg")
    g.m.set_editor_property("tangent_space_normal", False)
    i = g.basis()
    i.pop("VC")
    i.update(Schnee=g.scalar("Schnee", 86000.0), Wet=g.wetter("Wetness"))
    c = g.custom(RAUSCH + """
float a = R.f(P / 21000), b = R.f(P / 5200 + 4), f = R.f(P / 1500 + 9); float e = 0.2; float3 q = P / 5200 + 4;
float3 rel = -float3(R.n(q + float3(e, 0, 0)) - R.n(q), R.n(q + float3(0, e, 0)) - R.n(q), R.n(q + float3(0, 0, e)) - R.n(q)) * 1.1;
float3 fels = float3(0.17, 0.17, 0.175) * lerp(0.6, 1.4, R.f(float3(P.xy / 26000, P.z / 6500))) * lerp(0.7, 1.25, f);
float3 wald = lerp(float3(0.012, 0.024, 0.014), float3(0.05, 0.068, 0.026), a) * lerp(0.55, 1.4, f);
float w = smoothstep(0.62, 0.8, N.z + (b - 0.5) * 0.45) * smoothstep(0.85, 0.6, P.z / Schnee + (a - 0.5) * 0.3);
float3 n2 = normalize(N + rel * (1 - w * 0.4));
float s = smoothstep(-0.03, 0.06, P.z / Schnee - 1 + (n2.z - 0.72) * 0.9 + (b - 0.5) * 0.35);
Nout = normalize(lerp(n2, N, s * 0.5));
Rout = lerp(0.95, 0.7, s);
return lerp(lerp(fels, wald, w), float3(0.72, 0.76, 0.82), s) * lerp(1, 0.75, Wet * (1 - s));
""", i, {"Nout": 3, "Rout": 1})
    for pin, p in (("return", "MP_BASE_COLOR"), ("Nout", "MP_NORMAL"), ("Rout", "MP_ROUGHNESS")):
        g.out(c, pin, p)
    return g.fertig()


def mat_vogel():
    """Vogelschwarm: Der ganze Schwarm kreist um den Ursprung, die Flügel schlagen. Eckenfarbe R = Weg zur Flügelspitze, G = Takt."""
    g = Graph("M_Akad_Vogel")
    g.m.set_editor_property("two_sided", True)
    f = g.farbe("Color", (0.018, 0.018, 0.02))[0]
    g.out(f, "", "MP_BASE_COLOR")
    c = g.custom("""
float w = T * Tempo; float2 r = float2(O.x * cos(w) - O.y * sin(w), O.x * sin(w) + O.y * cos(w)) - O.xy;
float gleiten = smoothstep(-0.2, 0.5, sin(T * 0.6 + VC.g * 40));   // mal schlagen, mal segeln
return float3(r, VC.r * VC.r * sin(T * 9 + VC.g * 50) * 110 * gleiten + sin(T * 0.4 + VC.g * 30) * 350);
""", {"T": (g.node("Time"), ""), "O": (g.node("LocalPosition"), ""), "VC": (g.node("VertexColor"), ""), "Tempo": g.scalar("Tempo", 0.11)}, {})
    v = g.node("Transform", -100, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    g.link(c, v, "")
    g.out(v, "", "MP_WORLD_POSITION_OFFSET")
    return g.fertig()


def mat_runenkreis():
    """Zauberkreis auf dem Boden: drei Ringe, Runenband, drehender Stern. Platte mit UV 0-1, Farbe und Opacity setzt das Spiel."""
    g = Graph("M_Akad_Runenkreis")
    g.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    g.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.m.set_editor_property("two_sided", True)
    c = g.custom("""
float2 p = (UV - 0.5) * 2;
float r = length(p), w = max(fwidth(r), 0.0015), a = atan2(p.y, p.x) / 6.2831853;
#define LINIE(d, b) (1 - smoothstep(b, b + w * 1.5, abs(d)))
float s = LINIE(r - 0.97, 0.012) + 0.7 * LINIE(r - 0.8, 0.006) + 0.5 * LINIE(r - 0.4, 0.005);
// Runenband: 26 Zeichen aus wenigen Strichen
float z = (a + 0.5 + T * 0.02) * 26, id = floor(z);
float2 q = float2((frac(z) - 0.5) * 2, (r - 0.885) / 0.06);
float h = frac(sin(id * 12.9898) * 43758.5453), h2 = frac(h * 57.3), b = w / 0.06 + 0.12;
float innen = step(abs(q.y), 0.8) * step(abs(q.x), 0.7);
float zeichen = LINIE(q.x + 0.35, 0.09) + LINIE(q.x - 0.45 * (h - 0.3), 0.09) * step(0.4, h2)
  + LINIE(q.y - q.x * (h > 0.5 ? 1.2 : -1.2), 0.12) + LINIE(q.y - (h2 - 0.5), 0.1) * step(0.5, h);
s += saturate(zeichen) * innen * 0.9;
// Zwei gegenläufig verdrehte Dreiecke im inneren Feld
for (int k = 0; k < 2; k++)
{
  float dreh = T * 0.25 + k * 1.0471976, seite = -1;
  for (int j = 0; j < 3; j++) { float u = dreh + j * 2.0943951; seite = max(seite, dot(p, float2(cos(u), sin(u)))); }
  s += 0.8 * LINIE(seite - 0.4, 0.006) * step(r, 0.8);
}
float fuell = 0.05 + 0.13 * smoothstep(0.5, 0.97, r);
return Farbe * (s * 5 + fuell) * step(r, 0.985) * Opacity;
""", {"UV": (g.node("TextureCoordinate"), ""), "T": (g.node("Time"), ""), "Farbe": g.farbe("Color", (0.4, 0.8, 1.0)), "Opacity": g.scalar("Opacity", 1.0)}, {})
    g.out(c, "", "MP_EMISSIVE_COLOR")
    return g.fertig()


def mat_rune():
    g = Graph("M_Akad_Rune")
    f = g.farbe("Color", (0.35, 0.8, 1.0))[0]
    m = g.node("Multiply", -500)
    g.link(f, m, "A")
    g.link(g.scalar("Glow", 25.0)[0], m, "B")
    g.out(f, "", "MP_BASE_COLOR")
    g.out(m, "", "MP_EMISSIVE_COLOR")
    return g.fertig()


def inst(name, parent, scal=None, vec=None, texs=None):
    n = PRAEFIX + name
    path = "%s/%s" % (MAT, n)
    mi = unreal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(n, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.clear_all_material_instance_parameters(mi)
    mel.set_material_instance_parent(mi, parent)
    for k, v in (scal or {}).items():
        mel.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (vec or {}).items():
        mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v, 1))
    for k, v in (texs or {}).items():
        if v:
            mel.set_material_instance_texture_parameter_value(mi, k, v)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)


def do_material():
    s = mat_stein("M_Akad_Stein", STEIN, True)
    kies = "/Game/NiagaraExamples/Gallery/Megascans/Surfaces/Gravel_Ground_xbnefjm/Medium/xbnefjm_tier_2/Textures/T_xbnefjm_2K_"
    e = mat_stein("M_Akad_Erde", ERDE, False)
    inst("Stein", s, {"Tile": 210, "Detail": 0.75, "NStr": 0.8, "Streuung": 0.3}, {"Tint": (0.27, 0.262, 0.245)})
    inst("Zier", s, {"Tile": 160, "Detail": 0.45, "NStr": 0.4, "Streuung": 0.14, "Moos": 0.55, "Schmutz": 0.9, "Fuge": 0.75, "Ader": 0.95}, {"Tint": (0.42, 0.385, 0.32)})
    inst("Moertel", s, {"Tile": 120, "Detail": 0.6, "NStr": 0.5, "Fuge": 1.0, "Ader": 0.95}, {"Tint": (0.13, 0.125, 0.115)})
    inst("Dach", s, {"Tile": 130, "Detail": 0.6, "NStr": 0.4, "Streuung": 0.4, "Moos": 0.4, "Schmutz": 0.3, "RauMul": 0.75}, {"Tint": (0.085, 0.1, 0.115)})
    inst("Kupfer", s, {"Tile": 200, "Detail": 0.35, "NStr": 0.15, "Streuung": 0.12, "Moos": 0.0, "Schmutz": 1.0, "RauMul": 0.7, "Metall": 0.15}, {"Tint": (0.12, 0.27, 0.215)})
    inst("Pflaster", s, {"Tile": 190, "Detail": 0.7, "NStr": 0.55, "Streuung": 0.32, "Moos": 0.45, "Schmutz": 0.0, "PfuetzeAn": 1.0}, {"Tint": (0.25, 0.235, 0.21)})
    inst("Holz", s, {"Tile": 90, "Detail": 0.8, "NStr": 0.4, "Moos": 0.15, "Schmutz": 0.5, "RauMul": 0.8}, {"Tint": (0.095, 0.05, 0.026)})
    inst("Eisen", s, {"Tile": 60, "Detail": 0.4, "NStr": 0.2, "Moos": 0.0, "RauMul": 0.55, "Metall": 0.9}, {"Tint": (0.05, 0.05, 0.055)})
    inst("Erde", e, {"Tile": 220, "NStr": 1.2}, None, {"TexC": load(kies + "B"), "TexN": load(kies + "N")})
    gl = mat_glas()
    inst("Glas", gl, {"Glow": 0.8})
    inst("GlasDunkel", gl, {"Glow": 0.12})
    inst("Wasser", mat_wasser())
    pfad = os.path.join(FBX_DIR, "berg_plaetze.json")
    faelle = json.load(open(pfad)).get("gischt", []) if os.path.exists(pfad) else []
    see = mat_see()
    inst("Uferwasser", see, {"Klar": 1.0})
    inst("See", see, None, {"Fall%d" % (i + 1): f for i, f in enumerate(faelle)})
    ru = mat_rune()
    inst("Rune", ru)
    inst("RuneFern", ru, {"Glow": 9.0})
    inst("LichtWarm", ru, {"Glow": 7.0}, {"Color": (1.0, 0.45, 0.13)})
    inst("Fernberg", mat_fernberg())
    inst("Vogel", mat_vogel())
    inst("Wasserfall", mat_wasserfall())
    inst("Dunst", mat_dunst())
    inst("Strahl", mat_strahl())
    mat_runenkreis()
    inst("Fels", s, {"Tile": 900, "Detail": 0.85, "NStr": 1.3, "Streuung": 0.12, "Moos": 0.35, "Schmutz": 0.5, "Fels": 1.0}, {"Tint": (0.215, 0.2, 0.178)})
    rg = mat_regen()
    inst("Regen", rg)
    inst("Gischt", rg, {"Fall": 0.0, "Deckung": 0.55})
    b = mat_blatt()
    inst("Gras", b, {"Halm": 1.0, "Selten": 0.07}, {"FarbeA": (0.07, 0.125, 0.022), "FarbeB": (0.15, 0.21, 0.045), "FarbeC": (0.34, 0.28, 0.12)})
    inst("Efeu", b, {"Selten": 0.05, "Durch": 0.8}, {"FarbeA": (0.028, 0.062, 0.015), "FarbeB": (0.08, 0.135, 0.03), "FarbeC": (0.2, 0.045, 0.02)})
    inst("Laub", b, {"Selten": 0.25, "Durch": 0.6}, {"FarbeA": (0.16, 0.06, 0.018), "FarbeB": (0.32, 0.15, 0.035), "FarbeC": (0.3, 0.05, 0.02)})
    inst("Nadel", b, {"Selten": 0.06, "Durch": 0.35}, {"FarbeA": (0.014, 0.034, 0.016), "FarbeB": (0.034, 0.066, 0.026), "FarbeC": (0.085, 0.075, 0.03)})
    d = mat_ding()
    inst("DingHolz", d, {"Art": 0.0, "Rau": 0.72}, {"Tint": (0.17, 0.09, 0.042)})
    inst("DingEisen", d, {"Art": 1.0, "Rau": 0.42}, {"Tint": (0.23, 0.225, 0.22)})
    inst("DingStoff", d, {"Art": 2.0, "Rau": 0.92}, {"Tint": (0.42, 0.31, 0.17)})
    inst("DingGold", d, {"Art": 1.0, "Rau": 0.3}, {"Tint": (0.75, 0.48, 0.19)})
    inst("Banner", d, {"Art": 2.0, "Rau": 0.88}, {"Tint": (0.36, 0.022, 0.03)})
    mat_huelle()
    log("Materialien fertig")


# ---------- 3. Hof ----------

class Bau:
    def __init__(self):
        with open(os.path.join(unreal.Paths.project_content_dir(), "Data", "World", "Benchmark_Hof.json"), encoding="utf-8") as f:
            self.cfg = json.load(f)
        self.rng = random.Random(self.cfg["seed"])
        self.eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.cache, self.n = {}, 0
        hp = os.path.join(FBX_DIR, "waldhoehe.json")
        self.hoehe = json.load(open(hp)) if os.path.exists(hp) else None

    def mesh(self, name):
        path = name if name.startswith("/") else "%s/SM_Akad_%s" % (DEST, name)
        if path not in self.cache:
            self.cache[path] = load(path)
        return self.cache[path]

    def setze(self, name, x, y, z=0.0, yaw=0.0, scale=1.0, gruppe="Hof", neig=0.0, roll=0.0):
        m = self.mesh(name)
        if not m:
            return None
        a = self.eas.spawn_actor_from_object(m, unreal.Vector(x, y, z), unreal.Rotator(roll=roll, pitch=neig, yaw=yaw))
        s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
        a.set_actor_scale3d(unreal.Vector(*s))
        a.set_editor_property("tags", [unreal.Name(TAG)])
        a.set_folder_path(FOLDER + "/" + gruppe)
        a.set_actor_label("%s_%04d" % (name.split("/")[-1].replace("SM_Akad_", ""), self.n))
        self.n += 1
        return a

    def boden(self, x, y):
        """Geländehöhe im Wald (cm)."""
        h, w = self.hoehe, self.cfg["wald"]["ursprung_x"]
        if not h or x < w:
            return 0.0
        i, j = (x - w) / 100.0 / h["schritt"], (y / 100.0 - h["y0"]) / h["schritt"]
        i, j = min(max(i, 0), h["nx"] - 1.001), min(max(j, 0), h["ny"] - 1.001)
        a, b = int(i), int(j)
        g = lambda p, q: h["h"][min(p, h["nx"] - 1) * h["ny"] + min(q, h["ny"] - 1)]
        u, v = i - a, j - b
        return 100.0 * ((g(a, b) * (1 - v) + g(a, b + 1) * v) * (1 - u) + (g(a + 1, b) * (1 - v) + g(a + 1, b + 1) * v) * u)

    # --- Gruppen ---
    def gebaeude(self):
        g = self.cfg["gebaeude"]
        for seite in g["fluegel"]:
            (x0, y0), (dx, dy) = seite["start"], seite["schritt"]
            for i in range(seite["anzahl"]):
                v = "ABACABBC"[(i * 5 + seite["versatz"]) % 8]
                self.setze("Fluegel_" + v, x0 + dx * i, y0 + dy * i, 0, seite["yaw"], gruppe="Gebaeude")
        for m in g["mauer"]:
            (x0, y0), (dx, dy) = m["start"], m["schritt"]
            for i in range(m["anzahl"]):
                self.setze("Mauer", x0 + dx * i, y0 + dy * i, 0, m["yaw"], gruppe="Gebaeude")
        for t in g["einzeln"]:
            self.setze(t["teil"], *t["ort"], yaw=t.get("yaw", 0), scale=t.get("groesse", 1.0), gruppe="Gebaeude")
        for e in g["efeu"]:
            self.setze("Efeu_" + e[0], e[1], e[2], e[3], e[4], e[5] if len(e) > 5 else 1.0, gruppe="Efeu")

    def schloss(self):
        """Schlossberg hinter dem Westflügel: nur Kulisse, einzeln neu setzbar (Aufruf mit „schloss“)."""
        for a in self.eas.get_all_level_actors():
            if str(a.get_folder_path()) == FOLDER + "/Schloss":
                self.eas.destroy_actor(a)
        g = self.cfg["gebaeude"]
        for seite in g["schloss_fluegel"]:
            (x0, y0), (dx, dy) = seite["start"], seite["schritt"]
            for i in range(seite["anzahl"]):
                self.setze("Fluegel_" + "ABACABBC"[(i * 5 + seite["versatz"]) % 8], x0 + dx * i, y0 + dy * i, seite["z"], seite["yaw"], gruppe="Schloss")
        for t in g["schloss"]:
            a = self.setze(t["teil"], *t["ort"], yaw=t.get("yaw", 0), scale=t.get("groesse", 1.0), gruppe="Schloss", neig=t.get("neig", 0))
            fern = t["teil"] in ("Lichter", "Voegel", "Fernberge")
            if fern or t["teil"] in ("Berg", "Waldfels", "Uferweg", "Wasserfall", "Runenring", "Bastion", "Freitreppe", "Giebel", "Rueckwand", "Baum_Bluete"):
                self.nur_ansehen(a, fern or t["teil"] in ("Wasserfall", "Runenring", "Baum_Bluete"))
            if fern and a:
                c = a.static_mesh_component
                c.set_editor_property("cast_shadow", False)
                c.set_editor_property("affect_distance_field_lighting", False)
                if t["teil"] == "Voegel":   # Material bewegt den Schwarm über seine Hülle hinaus
                    c.set_editor_property("bounds_scale", 1.6)
            self.anbauten(t)
        see = self.setze("/Engine/BasicShapes/Plane", *g["see"]["ort"], scale=g["see"]["groesse"], gruppe="Schloss")
        if see:
            see.static_mesh_component.set_material(0, load(MAT + "/MI_Akad_See"))
            see.static_mesh_component.set_editor_property("cast_shadow", False)
            see.static_mesh_component.set_editor_property("affect_distance_field_lighting", False)   # sonst misst das Ufer den See selbst
            self.nur_ansehen(see, True)
        pfad = os.path.join(FBX_DIR, "berg_plaetze.json")   # Tannen und Weglaternen, von bergschloss_bauteile.py am Hang verteilt
        if not os.path.exists(pfad):
            return warn("fehlt: %s" % pfad)
        with open(pfad) as f:
            plaetze = json.load(f)
        for x, y, breit in plaetze.get("gischt", []):   # Gischt am Fuß der Wasserfälle
            for hoch, seit, gross in ((0, 0, 2.6), (500, -0.35, 2.0), (300, 0.5, 1.7)):   # Vielfache der Fallbreite
                a = self.nur_ansehen(self.setze("/Engine/BasicShapes/Sphere", x + seit * breit, y - 0.2 * breit, self.cfg["gebaeude"]["see"]["ort"][2] + hoch, 0, [breit * gross / 100.0] * 3, gruppe="Schloss"), True)
                a.static_mesh_component.set_material(0, load(MAT + "/MI_Akad_Dunst"))
                a.static_mesh_component.set_editor_property("cast_shadow", False)
                a.static_mesh_component.set_editor_property("affect_distance_field_lighting", False)
        for teil, x, y, z, yaw, s in plaetze["tannen"] + plaetze["laternen"] + plaetze.get("brocken", []) + plaetze.get("buesche", []):
            self.nur_ansehen(self.setze(teil, x, y, z, yaw, s, gruppe="Schloss"), True)

    def anbauten(self, t):
        """„dran“: Efeu, Banner, Wimpel, Erker, die mit Turm oder Mauer mitwandern. [Teil, x, y, z, yaw] im Maß und in der Drehung des Trägers."""
        (x0, y0, z0), g, yaw = t["ort"], t.get("groesse", 1.0), t.get("yaw", 0)
        co, si = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for teil, x, y, z, *dreh in t.get("dran", []):
            self.nur_ansehen(self.setze(teil, x0 + g * (x * co - y * si), y0 + g * (x * si + y * co), z0 + g * z, yaw + (dreh[0] if dreh else 0), g, gruppe="Schloss"), True)

    @staticmethod
    def nur_ansehen(a, durchlaessig):
        """Kulisse außer Reichweite: kein Wegnetz, auf Wunsch keine Kollision."""
        if not a:
            return
        c = a.static_mesh_component
        c.set_editor_property("can_ever_affect_navigation", False)
        if durchlaessig:
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        return a

    def im_beet(self, x, y, rand=0.0):
        b = self.cfg["beete"]
        ax, ay = abs(x), abs(y)
        return b["x"][0] + rand <= ax <= b["x"][1] - rand and b["y"][0] + rand <= ay <= b["y"][1] - rand and math.hypot(x, y) >= b["radius"] + rand

    def pflaster(self):
        p = self.cfg["pflaster"]
        x = p["x"][0]
        while x < p["x"][1]:
            y = p["y"][0]
            while y < p["y"][1]:
                r = self.rng.randrange(4)   # Platte liegt mit Ecke im Ursprung: beim Drehen Ecke mitwandern lassen
                ox, oy = ((0, 400), (0, 0), (400, 0), (400, 400))[r]
                mitte = max(abs(x + 200), 1), max(abs(y + 200), 1)
                tief = -4.0 if math.hypot(*mitte) < 1150 else 0.0
                if not all(self.im_beet(x + a, y + b, 30) for a in (0, 400) for b in (0, 400)):
                    self.setze("Pflaster_" + self.rng.choice("ABC"), x + ox, y + oy, tief, r * 90, gruppe="Boden")
                y += 400
            x += 400
        self.setze("Platz", 0, 0, 0, gruppe="Boden")

    def beete(self):
        b = self.cfg["beete"]
        (x0, x1), (y0, y1), rad = b["x"], b["y"], b["radius"]
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.setze("Beet", 0, 0, 0, 0, (sx, sy, 1), gruppe="Boden")
                # Einfassung: Geraden und Kreisbogen
                rand = []
                ax, ay = math.sqrt(rad ** 2 - y0 ** 2), math.sqrt(rad ** 2 - x0 ** 2)
                rand += [((x0, ay), (x0, y1)), ((x0, y1), (x1, y1)), ((x1, y1), (x1, y0)), ((x1, y0), (ax, y0))]
                w0, w1 = math.atan2(y0, ax), math.atan2(ay, x0)
                n = max(2, round(rad * (w1 - w0) / 100))
                pk = [(rad * math.cos(w0 + (w1 - w0) * i / n), rad * math.sin(w0 + (w1 - w0) * i / n)) for i in range(n + 1)]
                rand += list(zip(pk[:-1], pk[1:]))
                for (ax_, ay_), (bx, by) in rand:
                    l = math.hypot(bx - ax_, by - ay_)
                    k = max(1, round(l / 200))
                    for i in range(k):
                        t = (i + 0.5) / k
                        yaw = math.degrees(math.atan2((by - ay_) * sy, (bx - ax_) * sx))
                        self.setze("Bordstein", (ax_ + (bx - ax_) * t) * sx, (ay_ + (by - ay_) * t) * sy, 0, yaw, (l / k / 200, 1, 1), gruppe="Boden")
                # Rasen: 2-m-Stücke, am Rand kleinere
                for schritt, gr in ((200, 1.0), (100, 0.5)):
                    x = x0
                    while x < x1:
                        y = y0
                        while y < y1:
                            ecken = lambda X, Y, S: all(self.im_beet(X + a, Y + c, 6) for a in (8, S - 8) for c in (8, S - 8))
                            if schritt == 200:
                                ok = ecken(x, y, 200)
                            else:
                                gx, gy = x0 + (x - x0) // 200 * 200, y0 + (y - y0) // 200 * 200
                                ok = ecken(x, y, 100) and not ecken(gx, gy, 200)
                            if ok:
                                self.setze("Gras_" + self.rng.choice("AB"), (x + schritt / 2) * sx, (y + schritt / 2) * sy, 9, self.rng.randrange(4) * 90, (gr, gr, self.rng.uniform(0.85, 1.15)), gruppe="Rasen")
                            y += schritt
                        x += schritt
        for k in b["buesche"]:
            self.setze(k[0], k[1], k[2], 8, self.rng.uniform(0, 360), k[3], gruppe="Rasen")

    def requisiten(self):
        for p in self.cfg["requisiten"]:
            m = self.mesh(p["teil"])
            if not m:
                continue
            z = -m.get_bounding_box().min.z if p.get("aufsetzen") else 0
            for o in p["orte"]:
                self.setze(p["teil"], o[0], o[1], (o[3] if len(o) > 3 else 0) + z, o[2], p.get("groesse", 1.0), gruppe="Requisiten")
        l = self.cfg["laub"]
        for (x0, x1, y0, y1, n) in l["felder"]:
            for _ in range(n):
                x, y = self.rng.uniform(x0, x1), self.rng.uniform(y0, y1)
                self.setze("Laub_" + self.rng.choice("AAB"), x, y, 11 if self.im_beet(x, y) else 1, self.rng.uniform(0, 360), self.rng.uniform(0.7, 1.2), gruppe="Laub")

    def wald(self):
        w = self.cfg["wald"]
        ux = w["ursprung_x"]
        self.setze("Waldboden", ux, 0, 0, gruppe="Wald")
        belegt = []
        for g in w["gruppen"]:
            teile = [t for t in g["teile"] if self.mesh(t)]
            if not teile:
                continue
            n, versuche = 0, 0
            (x0, x1), (y0, y1) = g["x"], g["y"]
            while n < g["anzahl"] and versuche < g["anzahl"] * 40:
                versuche += 1
                x = x0 + (x1 - x0) * self.rng.random() ** g.get("dichte_vorn", 1.0)
                y = self.rng.uniform(y0, y1)
                weg = abs(y + 600 * math.sin((x - ux) / 100 * 0.035))   # Weg schlängelt sich wie im Blender-Gelände (Y gespiegelt)
                if weg < g["weg_frei"]:
                    continue
                ab = g.get("abstand", 0)
                if ab and any((x - a) ** 2 + (y - b) ** 2 < max(ab, c) ** 2 for a, b, c in belegt):
                    continue
                if ab:
                    belegt.append((x, y, ab if g.get("sperrt") else 0))
                t = self.rng.choice(teile)
                if "Rock_Formation" in t and weg < 1600:   # breite Felsplatte: ragt sonst über den Weg
                    continue
                s = self.rng.uniform(*g["groesse"])
                m = self.mesh(t)
                z = self.boden(x, y) - g.get("versenkt", 0) * s
                if g.get("meter"):   # Größe als Höhe in Metern
                    try:
                        bb = m.get_bounding_box()
                        s = s * 100 / max(bb.max.z - bb.min.z, 1)
                        z = self.boden(x, y) - bb.min.z * s - 0.18 * (bb.max.z - bb.min.z) * s
                    except Exception:
                        pass
                self.setze(t, x, y, z, self.rng.uniform(0, 360), s, gruppe="Wald")
                n += 1
            log("%s: %d" % (g["name"], n))
        self.felsen()

    def felsen(self):
        """Felsen im vorhandenen Wald nach ihrer echten Mitte aufsetzen (Scans haben den Drehpunkt bis 14 m daneben), Weg frei, kein Rand schwebt."""
        ux = self.cfg["wald"]["ursprung_x"]
        for a in self.eas.get_all_level_actors():
            if TAG not in [str(t) for t in a.tags] or not isinstance(a, unreal.StaticMeshActor):
                continue
            m = a.static_mesh_component.static_mesh
            if not m or not ("plFhY" in m.get_name() or "boulder" in m.get_name()) or "FelsFest" in [str(t) for t in a.tags]:
                continue
            o, e = a.get_actor_bounds(False)
            soll = a.get_actor_location() if math.hypot(o.x - a.get_actor_location().x, o.y - a.get_actor_location().y) > max(e.x, e.y) else o
            r = max(e.x, e.y)
            weg = soll.y + 600 * math.sin((soll.x - ux) / 100 * 0.035)
            y = soll.y + (0 if abs(weg) > r + 250 else (r + 250 - abs(weg)) * (1 if weg >= 0 else -1))
            tief = min(self.boden(soll.x + e.x * 0.8 * math.cos(w), y + e.y * 0.8 * math.sin(w)) for w in [k * math.pi / 4 for k in range(8)])
            z = tief - 0.3 * e.z   # Unterkante leicht im Boden
            a.add_actor_world_offset(unreal.Vector(soll.x - o.x, y - o.y, z - (o.z - e.z)), False, False)
            a.set_editor_property("tags", list(a.tags) + [unreal.Name("FelsFest")])   # beim nächsten Lauf nicht noch einmal schieben
            if abs(soll.x - o.x) + abs(y - o.y) > 50:
                log("Fels %s: %d %d nach %d %d" % (m.get_name()[:12], o.x, o.y, soll.x, y))

    def wege(self):
        """Wegfindung der Gegner: ein Volumen über dem Hof, das Netz baut sich beim Spielstart selbst."""
        v = self.eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(0, 0, 150), unreal.Rotator(0, 0, 0))
        v.set_actor_scale3d(unreal.Vector(48, 36, 4))   # Grundwürfel 2 m
        v.set_actor_label("Hof_Wegfindung")
        v.set_folder_path(FOLDER)
        v.tags = [TAG]

    def los(self):
        for a in self.eas.get_all_level_actors():
            f = str(a.get_folder_path())
            if TAG in [str(t) for t in a.tags] and (f.startswith(FOLDER) or f.startswith("Benchmark/Megascans") or (f.startswith("Benchmark/Grundform") and "Start" not in f)):
                self.eas.destroy_actor(a)
        for a in self.eas.get_all_level_actors():   # Spielstart auf dem Weg zum Brunnen, Blick zum Tor
            if isinstance(a, unreal.PlayerStart):
                a.set_actor_location_and_rotation(unreal.Vector(-1650, 0, 110), unreal.Rotator(0, 0, 0), False, False)
        for schritt in (self.gebaeude, self.schloss, self.pflaster, self.beete, self.requisiten, self.wald, self.wege):
            schritt()
        log("Hof: %d Teile gesetzt" % self.n)


def main():
    was = [a for a in sys.argv[1:] if a in ("import", "material", "hof", "wege", "schloss", "felsen")] or ["material", "import", "hof"]
    if "material" in was:
        do_material()
    if "import" in was:
        do_import()
    if "hof" in was:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        les.load_level(MAP_PATH)
        Bau().los()
        les.save_current_level()
    elif "schloss" in was:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        les.load_level(MAP_PATH)
        bau = Bau()
        bau.schloss()
        les.save_current_level()
        log("Schloss: %d Teile gesetzt" % bau.n)
    elif "felsen" in was:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        les.load_level(MAP_PATH)
        Bau().felsen()
        les.save_current_level()
    elif "wege" in was:   # nur die Wegfindung nachrüsten
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        les.load_level(MAP_PATH)
        bau = Bau()
        for a in bau.eas.get_all_level_actors():
            if isinstance(a, unreal.NavMeshBoundsVolume):
                bau.eas.destroy_actor(a)
        bau.wege()
        les.save_current_level()


if __name__ == "__main__":   # build_figur.py nutzt nur die Helfer
    main()
