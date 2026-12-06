"""
Fotorealistischer Look (einmalig, kann gefahrlos wiederholt werden). Legt im Editor an:
  - /Game/Environment/Materials/M_EwigfelsTriplanar   PBR-Master: Farbe, Normal, Rauheit, AO, weltbezogen (keine Kachel-Nähte,
                                                       egal wie groß Boden/Wand skaliert sind)
  - /Game/Environment/Materials/MI_Ewigfels_<Fläche>   Ground, Wall, Pillar, Rock, Paving – lädt die Arena automatisch
  - /Game/VFX/Materials/M_EwigfelsIce                 durchsichtiges Eis mit Lichtbrechung (Status "Gefroren")
  - /Game/VFX/Materials/M_EwigfelsHeat                Hitzeflimmern (Glutweise, Brennen)
  - /Game/VFX/Materials/M_EwigfelsSoftSprite          weicher Leucht-Halo (Kamera-Sprite) um Geschosse und Blitze
Texturen: ambientCG, CC0 (CREDITS.md). Werden in Content/Environment/Textures/ambientCG/ geladen (nicht im Repo).

Ausführen (Editor offen): Tools > Execute Python Script… > diese Datei
"""
import io
import json
import os
import tempfile
import urllib.parse
import urllib.request
import zipfile

import unreal

TEX_DIR = "/Game/Environment/Textures/ambientCG"
MAT_DIR = "/Game/Environment/Materials"
VFX_DIR = "/Game/VFX/Materials"
API = "https://ambientcg.com/api/v2/full_json?type=Material&q={q}&sort=Popular&limit=8&include=downloadData"

ID_API = "https://ambientcg.com/api/v2/full_json?id={q}&include=downloadData"

# Fläche -> (feste Asset-ID "id:…" zuerst, dann Suchbegriffe als Rückfall, Kachelgröße in cm). Erstes Ergebnis mit 2K-JPG gewinnt.
# Feste IDs nach Vorschaubild ausgesucht (Suche liefert sonst z. B. Ground111 für "rock" oder weiße Badfliesen für "tiles stone").
SURFACES = {
    "Ground": (["id:PavingStones150", "cobblestone", "paving stones"], 300.0),  # Kopfsteinpflaster
    "Wall":   (["id:Bricks113A", "bricks stone"], 260.0),                       # grobe Steinquader
    "Pillar": (["id:PavingStones128", "marble"], 180.0),                        # helle Sandstein-Quader
    "Rock":   (["id:Rock058", "cliff"], 220.0),                                 # dunkler Fels
    "Paving": (["id:Tiles130", "paving stones"], 160.0),                        # alte, gebrochene Steinplatten
}
MAPS = {"Color": "BaseColor", "NormalDX": "Normal", "Roughness": "Roughness", "AmbientOcclusion": "AO"}

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary


def log(msg):
    unreal.log("[Ewigfels Foto] " + msg)


def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "EwigfelsEditorScript/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def http_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": "EwigfelsEditorScript/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def find_download(queries):
    for q in queries:
        if q.startswith("id:"):
            data = http_json(ID_API.format(q=urllib.parse.quote(q[3:])))
        else:
            data = http_json(API.format(q=urllib.parse.quote(q)))
        for asset in data.get("foundAssets", []):
            cats = (asset.get("downloadFolders", {}).get("default", {}) or {}).get("downloadFiletypeCategories", {})
            for d in (cats.get("zip", {}) or {}).get("downloads", []):
                if d.get("attribute") == "2K-JPG":
                    return asset["assetId"], d["downloadLink"]
    return None, None


def import_texture(path, dest, name, kind):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = False
    asset_tools.import_asset_tasks([task])
    tex = eal.load_asset(dest + "/" + name)
    if not tex:
        return None
    if kind == "Normal":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    elif kind in ("Roughness", "AO"):
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    eal.save_loaded_asset(tex)
    return tex


def fetch_surface(surface, queries):
    asset_id, link = find_download(queries)
    if not link:
        unreal.log_warning("[Ewigfels Foto] keine Textur für %s gefunden" % surface)
        return asset_id, {}
    log("%s: lade %s" % (surface, asset_id))
    blob = http_bytes(link)
    out = {}
    tmp = tempfile.mkdtemp(prefix="ewigfels_")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for member in z.namelist():
            for suffix, kind in MAPS.items():
                if member.lower().endswith("_%s.jpg" % suffix.lower()):
                    target = os.path.join(tmp, os.path.basename(member))
                    with open(target, "wb") as f:
                        f.write(z.read(member))
                    tex = import_texture(target, TEX_DIR + "/" + asset_id, "T_%s_%s" % (asset_id, kind), kind)
                    if tex:
                        out[kind] = tex
    return asset_id, out


# ---------------------------------------------------------------------------
# Material-Bausteine

def node(mat, cls, x, y):
    return mel.create_material_expression(mat, cls, x, y)


def connect(a, a_out, b, b_in):
    mel.connect_material_expressions(a, a_out, b, b_in)


def fresh(path_dir, name, cls=unreal.Material, factory=None):
    path = path_dir + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return asset_tools.create_asset(name, path_dir, cls, factory or unreal.MaterialFactoryNew())


def weather_mpc():
    """MPC_Weather (ART_BIBLE §4.2) holen oder anlegen; Wetness muss existieren, sonst kompiliert das Material nicht."""
    path = "/Game/Environment/Materials/MPC_Weather"
    if not eal.does_asset_exist(path):
        asset_tools.create_asset("MPC_Weather", "/Game/Environment/Materials", unreal.MaterialParameterCollection,
                                 unreal.MaterialParameterCollectionFactoryNew())
    mpc = unreal.load_asset(path)
    params = list(mpc.get_editor_property("scalar_parameters"))
    if "Wetness" not in [str(p.get_editor_property("parameter_name")) for p in params]:
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", "Wetness")
        params.append(p)
        mpc.set_editor_property("scalar_parameters", params)
        eal.save_loaded_asset(mpc)
    return mpc


def make_triplanar(defaults):
    """Weltbezogenes PBR: drei Projektionen (oben, vorne, seitlich), nach Flächennormale überblendet."""
    mat = fresh(MAT_DIR, "M_EwigfelsTriplanar")
    wp = node(mat, unreal.MaterialExpressionWorldPosition, -2000, 0)
    tiling = node(mat, unreal.MaterialExpressionScalarParameter, -2000, 150)
    tiling.set_editor_property("parameter_name", "TileSize")
    tiling.set_editor_property("default_value", 250.0)
    scaled = node(mat, unreal.MaterialExpressionDivide, -1800, 50)
    connect(wp, "", scaled, "A")
    connect(tiling, "", scaled, "B")
    uv = {}
    for i, (key, r, g) in enumerate((("xy", True, True), ("xz", True, False), ("yz", False, True))):
        m = node(mat, unreal.MaterialExpressionComponentMask, -1600, i * 120)
        m.set_editor_property("r", key in ("xy", "xz"))
        m.set_editor_property("g", key in ("xy", "yz"))
        m.set_editor_property("b", key in ("xz", "yz"))
        connect(scaled, "", m, "")
        uv[key] = m
    # Gewichte = |Normale|^4, normiert
    nrm = node(mat, unreal.MaterialExpressionVertexNormalWS, -1600, 500)
    absn = node(mat, unreal.MaterialExpressionAbs, -1450, 500)
    connect(nrm, "", absn, "")
    pw = node(mat, unreal.MaterialExpressionPower, -1300, 500)
    pw.set_editor_property("const_exponent", 4.0)
    connect(absn, "", pw, "Base")
    weights = {}
    for i, ch in enumerate(("b", "g", "r")):  # xy-Projektion zählt mit Z, xz mit Y, yz mit X
        m = node(mat, unreal.MaterialExpressionComponentMask, -1150, 450 + i * 80)
        m.set_editor_property("r", ch == "r")
        m.set_editor_property("g", ch == "g")
        m.set_editor_property("b", ch == "b")
        connect(pw, "", m, "")
        weights[("xy", "xz", "yz")[i]] = m
    s1 = node(mat, unreal.MaterialExpressionAdd, -1000, 450)
    connect(weights["xy"], "", s1, "A")
    connect(weights["xz"], "", s1, "B")
    s2 = node(mat, unreal.MaterialExpressionAdd, -900, 450)
    connect(s1, "", s2, "A")
    connect(weights["yz"], "", s2, "B")
    for k in list(weights):
        d = node(mat, unreal.MaterialExpressionDivide, -800, 450)
        connect(weights[k], "", d, "A")
        connect(s2, "", d, "B")
        weights[k] = d

    def triplanar(param, x, y, sampler):
        # Ohne passende Standard-Textur kompiliert das Material nicht ("Sampler type is Normal, should be Color").
        acc = None
        for i, k in enumerate(("xy", "xz", "yz")):
            t = node(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y + i * 180)
            t.set_editor_property("parameter_name", param)
            if defaults.get(param):
                t.set_editor_property("texture", defaults[param])
            t.set_editor_property("sampler_type", sampler)
            connect(uv[k], "", t, "UVs")
            mul = node(mat, unreal.MaterialExpressionMultiply, x + 250, y + i * 180)
            connect(t, "RGB", mul, "A")
            connect(weights[k], "", mul, "B")
            if acc is None:
                acc = mul
            else:
                add = node(mat, unreal.MaterialExpressionAdd, x + 400, y + i * 180)
                connect(acc, "", add, "A")
                connect(mul, "", add, "B")
                acc = add
        return acc

    color = triplanar("BaseColor", -600, -900, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    tint = node(mat, unreal.MaterialExpressionVectorParameter, -150, -1000)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    tinted = node(mat, unreal.MaterialExpressionMultiply, 50, -900)
    connect(color, "", tinted, "A")
    connect(tint, "", tinted, "B")
    normal = triplanar("Normal", -600, -300, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    rough = triplanar("Roughness", -600, 300, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    rmask = node(mat, unreal.MaterialExpressionComponentMask, 50, 300)
    rmask.set_editor_property("r", True)
    connect(rough, "", rmask, "")
    ao = triplanar("AO", -600, 900, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    amask = node(mat, unreal.MaterialExpressionComponentMask, 50, 900)
    amask.set_editor_property("r", True)
    connect(ao, "", amask, "")
    # Nässe aus MPC_Weather (Regennacht): dunkler + glatter, nach oben zeigende Flächen stärker (Pfützen-Glanz)
    wet = node(mat, unreal.MaterialExpressionCollectionParameter, -150, 500)
    wet.set_editor_property("collection", weather_mpc())
    wet.set_editor_property("parameter_name", "Wetness")
    vn = node(mat, unreal.MaterialExpressionVertexNormalWS, -150, 620)
    vz = node(mat, unreal.MaterialExpressionComponentMask, 0, 620)
    vz.set_editor_property("b", True)
    connect(vn, "", vz, "")
    up = node(mat, unreal.MaterialExpressionLinearInterpolate, 150, 620)
    up.set_editor_property("const_a", 0.6)
    up.set_editor_property("const_b", 1.0)
    connect(vz, "", up, "Alpha")
    wmask = node(mat, unreal.MaterialExpressionMultiply, 300, 560)
    connect(wet, "", wmask, "A")
    connect(up, "", wmask, "B")
    rwet = node(mat, unreal.MaterialExpressionLinearInterpolate, 450, 300)
    rwet.set_editor_property("const_b", 0.06)
    connect(rmask, "", rwet, "A")
    connect(wmask, "", rwet, "Alpha")
    dark = node(mat, unreal.MaterialExpressionLinearInterpolate, 250, -800)
    dark.set_editor_property("const_a", 1.0)
    dark.set_editor_property("const_b", 0.5)
    connect(wmask, "", dark, "Alpha")
    # Makro-Variation (ART_BIBLE §4.1): großflächiges Rauschen in Weltkoordinaten bricht das Kachelmuster auf
    noise = node(mat, unreal.MaterialExpressionNoise, -150, -700)
    noise.set_editor_property("scale", 0.0015)
    noise.set_editor_property("levels", 3)
    noise.set_editor_property("output_min", 0.0)
    noise.set_editor_property("output_max", 1.0)
    macro = node(mat, unreal.MaterialExpressionLinearInterpolate, 50, -700)
    macro.set_editor_property("const_a", 0.72)
    macro.set_editor_property("const_b", 1.15)
    connect(noise, "", macro, "Alpha")
    varied = node(mat, unreal.MaterialExpressionMultiply, 250, -950)
    connect(tinted, "", varied, "A")
    connect(macro, "", varied, "B")
    cwet = node(mat, unreal.MaterialExpressionMultiply, 450, -900)
    connect(varied, "", cwet, "A")
    connect(dark, "", cwet, "B")
    mel.connect_material_property(cwet, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(normal, "", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(rwet, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(amask, "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    log("M_EwigfelsTriplanar angelegt")
    return mat


def make_instance(parent, surface, textures, tile):
    name = "MI_Ewigfels_" + surface
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mi = asset_tools.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    for kind, tex in textures.items():
        mel.set_material_instance_texture_parameter_value(mi, kind, tex)
    mel.set_material_instance_scalar_parameter_value(mi, "TileSize", tile)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    log(name + " angelegt")


def make_ice():
    """Klares Eis: durchscheinend, bricht das Licht (Refraktion), helle Kanten, leicht bläulich."""
    mat = fresh(VFX_DIR, "M_EwigfelsIce")
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", False)
    mat.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    try:
        mat.set_editor_property("refraction_method", unreal.RefractionMode.RM_INDEX_OF_REFRACTION)
    except Exception:
        pass
    color = node(mat, unreal.MaterialExpressionVectorParameter, -900, 0)
    color.set_editor_property("parameter_name", "Color")
    color.set_editor_property("default_value", unreal.LinearColor(0.75, 0.9, 1.0, 1.0))
    fres = node(mat, unreal.MaterialExpressionFresnel, -900, 250)
    fres.set_editor_property("exponent", 3.0)
    opac = node(mat, unreal.MaterialExpressionLinearInterpolate, -600, 250)
    opac.set_editor_property("const_a", 0.25)
    opac.set_editor_property("const_b", 0.85)
    connect(fres, "", opac, "Alpha")
    glow = node(mat, unreal.MaterialExpressionMultiply, -600, 100)
    connect(color, "", glow, "A")
    connect(fres, "", glow, "B")
    glow_amt = node(mat, unreal.MaterialExpressionScalarParameter, -900, 400)
    glow_amt.set_editor_property("parameter_name", "Glow")
    glow_amt.set_editor_property("default_value", 1.6)
    emis = node(mat, unreal.MaterialExpressionMultiply, -400, 100)
    connect(glow, "", emis, "A")
    connect(glow_amt, "", emis, "B")
    ior = node(mat, unreal.MaterialExpressionConstant, -600, 500)
    ior.set_editor_property("r", 1.31)
    mel.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(opac, "", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(ior, "", unreal.MaterialProperty.MP_REFRACTION)
    rough = node(mat, unreal.MaterialExpressionConstant, -600, 650)
    rough.set_editor_property("r", 0.05)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    spec = node(mat, unreal.MaterialExpressionConstant, -600, 750)
    spec.set_editor_property("r", 1.0)
    mel.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    log("M_EwigfelsIce angelegt")


def make_heat():
    """Hitzeflimmern: unsichtbar, verzerrt nur das Bild dahinter (wandernde Störung, am Rand weich)."""
    mat = fresh(VFX_DIR, "M_EwigfelsHeat")
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    try:
        mat.set_editor_property("refraction_method", unreal.RefractionMode.RM_PIXEL_NORMAL_OFFSET)
    except Exception:
        pass
    wp = node(mat, unreal.MaterialExpressionWorldPosition, -1200, 0)
    t = node(mat, unreal.MaterialExpressionTime, -1200, 200)
    up = node(mat, unreal.MaterialExpressionMultiply, -1000, 200)
    up.set_editor_property("const_b", 60.0)
    connect(t, "", up, "A")
    off = node(mat, unreal.MaterialExpressionAppendVector, -850, 200)
    zero = node(mat, unreal.MaterialExpressionConstant2Vector, -1000, 320)
    connect(zero, "", off, "A")
    connect(up, "", off, "B")
    moved = node(mat, unreal.MaterialExpressionSubtract, -700, 100)
    connect(wp, "", moved, "A")
    connect(off, "", moved, "B")
    noise = node(mat, unreal.MaterialExpressionNoise, -500, 100)
    noise.set_editor_property("scale", 0.02)
    noise.set_editor_property("levels", 3)
    connect(moved, "", noise, "Position")
    fres = node(mat, unreal.MaterialExpressionFresnel, -500, 300)
    fres.set_editor_property("exponent", 1.5)
    # Ohne eigene Normale nimmt Fresnel PixelNormalWS -> Kreis, weil wir hier selbst Normal ausgeben.
    vnrm = node(mat, unreal.MaterialExpressionVertexNormalWS, -700, 350)
    connect(vnrm, "", fres, "Normal")
    inv =node(mat, unreal.MaterialExpressionOneMinus, -350, 300)
    connect(fres, "", inv, "")
    strength = node(mat, unreal.MaterialExpressionScalarParameter, -500, 450)
    strength.set_editor_property("parameter_name", "Strength")
    strength.set_editor_property("default_value", 0.06)
    a = node(mat, unreal.MaterialExpressionMultiply, -200, 200)
    connect(noise, "", a, "A")
    connect(inv, "", a, "B")
    b = node(mat, unreal.MaterialExpressionMultiply, -50, 250)
    connect(a, "", b, "A")
    connect(strength, "", b, "B")
    nrm = node(mat, unreal.MaterialExpressionAppendVector, 100, 250)
    connect(b, "", nrm, "A")
    connect(b, "", nrm, "B")
    one = node(mat, unreal.MaterialExpressionConstant, -50, 400)
    one.set_editor_property("r", 1.0)
    nrm3 = node(mat, unreal.MaterialExpressionAppendVector, 250, 300)
    connect(nrm, "", nrm3, "A")
    connect(one, "", nrm3, "B")
    zero_op = node(mat, unreal.MaterialExpressionConstant, 100, 500)
    zero_op.set_editor_property("r", 0.0)
    ior = node(mat, unreal.MaterialExpressionConstant, 100, 600)
    ior.set_editor_property("r", 1.0)
    mel.connect_material_property(nrm3, "", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(zero_op, "", unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(ior, "", unreal.MaterialProperty.MP_REFRACTION)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    log("M_EwigfelsHeat angelegt")


def make_soft_sprite():
    """Weicher Leuchtpunkt für Kamera-Sprites (Halos um Geschosse, Blitze, Einschläge): radial, additiv,
    blendet an Wänden/Boden weich aus (Depth Fade), damit nichts hart abgeschnitten aussieht."""
    mat = fresh(VFX_DIR, "M_EwigfelsSoftSprite")
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    uv = node(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 0)
    center = node(mat, unreal.MaterialExpressionConstant2Vector, -1100, 120)
    center.set_editor_property("r", 0.5)
    center.set_editor_property("g", 0.5)
    dist = node(mat, unreal.MaterialExpressionDistance, -900, 50)
    connect(uv, "", dist, "A")
    connect(center, "", dist, "B")
    scaled = node(mat, unreal.MaterialExpressionMultiply, -750, 50)
    scaled.set_editor_property("const_b", 2.0)
    connect(dist, "", scaled, "A")
    inv = node(mat, unreal.MaterialExpressionOneMinus, -600, 50)
    connect(scaled, "", inv, "")
    clamp = node(mat, unreal.MaterialExpressionSaturate, -480, 50)
    connect(inv, "", clamp, "")
    soft = node(mat, unreal.MaterialExpressionPower, -360, 50)
    soft.set_editor_property("const_exponent", 2.2)
    connect(clamp, "", soft, "Base")
    fade = node(mat, unreal.MaterialExpressionDepthFade, -360, 250)
    fade.set_editor_property("fade_distance_default", 40.0)
    color = node(mat, unreal.MaterialExpressionVectorParameter, -600, -250)
    color.set_editor_property("parameter_name", "Color")
    color.set_editor_property("default_value", unreal.LinearColor(1.0, 0.85, 0.55, 1.0))
    glow = node(mat, unreal.MaterialExpressionScalarParameter, -600, -120)
    glow.set_editor_property("parameter_name", "Glow")
    glow.set_editor_property("default_value", 6.0)
    opacity = node(mat, unreal.MaterialExpressionScalarParameter, -600, 350)
    opacity.set_editor_property("parameter_name", "Opacity")
    opacity.set_editor_property("default_value", 1.0)
    vcol = node(mat, unreal.MaterialExpressionVertexColor, -600, 450)
    m1 = node(mat, unreal.MaterialExpressionMultiply, -200, -200)
    connect(color, "", m1, "A")
    connect(glow, "", m1, "B")
    m2 = node(mat, unreal.MaterialExpressionMultiply, -50, -100)
    connect(m1, "", m2, "A")
    connect(soft, "", m2, "B")
    m3 = node(mat, unreal.MaterialExpressionMultiply, 100, 0)
    connect(m2, "", m3, "A")
    connect(fade, "", m3, "B")
    m4 = node(mat, unreal.MaterialExpressionMultiply, 250, 100)
    connect(m3, "", m4, "A")
    connect(opacity, "", m4, "B")
    m5 = node(mat, unreal.MaterialExpressionMultiply, 400, 150)
    connect(m4, "", m5, "A")
    connect(vcol, "A", m5, "B")
    mel.connect_material_property(m5, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    log("M_EwigfelsSoftSprite angelegt")


def main():
    # Erst alle Texturen laden, dann den Master mit echten Standard-Texturen bauen (sonst kompiliert er nicht).
    fetched = []
    for surface, (queries, tile) in SURFACES.items():
        try:
            asset_id, textures = fetch_surface(surface, queries)
        except Exception as e:  # Netz weg o. ä.: Fläche bleibt beim Platzhalter
            unreal.log_warning("[Ewigfels Foto] %s: Download fehlgeschlagen: %s" % (surface, e))
            continue
        if textures:
            fetched.append((surface, asset_id, textures, tile))
    defaults = {}
    for _, _, textures, _ in fetched:
        for kind, tex in textures.items():
            defaults.setdefault(kind, tex)
    if fetched:
        # Alte Instanzen zuerst weg, sonst hängt der Master beim Neuanlegen noch an ihnen.
        for surface in SURFACES:
            if eal.does_asset_exist(MAT_DIR + "/MI_Ewigfels_" + surface):
                eal.delete_asset(MAT_DIR + "/MI_Ewigfels_" + surface)
        parent = make_triplanar(defaults)
        for surface, asset_id, textures, tile in fetched:
            make_instance(parent, surface, textures, tile)
            log("%s = ambientCG %s (CC0)" % (surface, asset_id))
    make_ice()
    make_heat()
    make_soft_sprite()
    log("Fertig. Testarena neu laden (oder Play drücken), dann sind die echten Oberflächen da.")


main()
