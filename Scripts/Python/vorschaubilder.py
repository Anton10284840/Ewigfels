"""
Vorschaubilder für die Kacheln im Charakter-Editor (/Game/UI/Creator/Thumbs/T_<Id>).
1. Spiel: Konsole „Ewigfels.Test.Katalog quit“ (1280x720), Bilder landen in Saved/Screenshots/Katalog
2. python Scripts/Python/vorschaubilder.py           schneidet zu (braucht Pillow) -> Saved/Vorschau
3. Editor: py Scripts/Python/vorschaubilder.py       importiert
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
QUELLE, ZIEL = os.path.join(ROOT, "Saved", "Screenshots", "Katalog"), os.path.join(ROOT, "Saved", "Vorschau")
MITTE = 853   # Figur steht in den rechten zwei Dritteln
# Slot -> (Mitte y, Kantenlänge) bei 720 px Höhe
SLOTS = {"kopf": (150, 170), "gesicht": (165, 130), "hals": (205, 170), "oberkoerper": (300, 270), "umhang": (380, 560), "guertel": (375, 220),
         "handschuhe": (400, 330), "beine": (460, 300), "schuhe": (600, 180), "tasche": (370, 260)}


def zuschneiden():
    from PIL import Image
    os.makedirs(ZIEL, exist_ok=True)
    slots = {}

    def lauf(o):
        if isinstance(o, dict):
            if "id" in o and "slot" in o:
                slots[o["id"]] = o["slot"]
            for v in o.values():
                lauf(v)
        elif isinstance(o, list):
            for v in o:
                lauf(v)
    for ordner, _, namen in os.walk(os.path.join(ROOT, "Content", "Data", "Appearance")):
        for n in namen:
            if n.endswith(".json"):
                lauf(json.load(open(os.path.join(ordner, n), encoding="utf-8-sig")))
    n = 0
    for f in sorted(os.listdir(QUELLE)):
        if not f.endswith("_a.png"):
            continue
        kennung = f[:-6]
        hinten = os.path.join(QUELLE, kennung + "_b.png")
        slot = slots.get(kennung)
        bild = Image.open(hinten if slot == "umhang" and os.path.exists(hinten) else os.path.join(QUELLE, f)).convert("RGB")
        s = bild.height / 720.0
        y, k = ((345, 640) if kennung.startswith("kost_") else SLOTS.get(slot, (360, 600)))   # Kostüme gehen bis zu den Schuhen
        bild.crop([int(v * s) for v in (MITTE - k / 2, y - k / 2, MITTE + k / 2, y + k / 2)]).resize((256, 256), Image.LANCZOS).save(os.path.join(ZIEL, "T_%s.png" % kennung))
        n += 1
    print("Vorschau: %d Bilder" % n)


def importieren(unreal):
    tasks = []
    for f in sorted(os.listdir(ZIEL)):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path = os.path.join(ZIEL, f), "/Game/UI/Creator/Thumbs"
        t.automated, t.replace_existing, t.save = True, True, True
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for t in tasks:
        tex = unreal.load_asset(t.destination_path + "/" + os.path.basename(t.filename)[:-4])
        if tex:
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            unreal.EditorAssetLibrary.save_loaded_asset(tex)
    unreal.log("[Vorschau] %d Bilder importiert" % len(tasks))


try:
    import unreal
except ImportError:
    zuschneiden()
else:
    importieren(unreal)
