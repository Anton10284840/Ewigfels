"""
Stellt die Modelle aus Scripts/Blender/prolog_bauteile.py im Prolog auf: schreibt "scenery" und "lights" in Missionen/M101.json.

  python Scripts/Tools/prolog_welt.py <Saved/Prolog/ufer_plaetze.json> <Saved/Akademie/waldhoehe.json>
"""
import json
import math
import random
import sys
from pathlib import Path

M101 = Path(__file__).resolve().parents[2] / "Content/Data/World/Missionen/M101.json"
PROLOG, AKADEMIE, WALD = "/Game/Environment/Prolog/", "/Game/Environment/Academy/", "/Game/Environment/Waelder/"
SAAL, STEG, FAHRT = ["s0_falter"], ["s1_boot", "s2_lio"], ["s3_laterne"]
rng = random.Random(3)
kulisse, lichter = [], []


def teil(mesh, x, y, z, yaw=0, etappen=SAAL, ordner=PROLOG, **mehr):
    e = {"mesh": f"{ordner}{mesh}.{mesh}", "loc": [round(x), round(y), round(z)]}
    if yaw:
        e["rot"] = [0, yaw, 0]
    kulisse.append({**e, **mehr, "stages": etappen})


def licht(x, y, z, farbe, lumen, radius, etappen, **mehr):
    lichter.append({"loc": [round(x), round(y), round(z)], "color": farbe, "lumens": lumen, "radius": radius, **mehr, "stages": etappen})


def schlafsaal(X=-20000, Y=-60000, Z=-3000):
    def t(mesh, x, y, yaw=0, z=0, **mehr):
        teil(mesh, X + x, Y + y, Z + z, yaw, **mehr)
    t("SM_Saal_Boden", 0, 0)
    t("SM_Saal_Dach", 0, 0)
    for y, yaw in ((-450, 0), (450, 180)):
        t("SM_Saal_Wand", 0, y, yaw)
        t("SM_Saal_Scheiben", 0, y, yaw, collision=False, shadow=False)
    t("SM_Saal_GiebelTuer", 650, 0, 90)
    t("SM_Saal_Giebel", -650, 0, -90)
    t("SM_Teppich", 0, 0, 90, collision=False)
    for i, x in enumerate((-400, 0, 400)):
        for s in (-1, 1):
            yaw = 0 if s < 0 else 180
            t("SM_Bett_" + "ABC"[(i + (s > 0) * 2) % 3], x, s * 336, yaw)
            if x < 400 or s < 0:
                t("SM_Nachttisch", x + 92, s * 412, yaw)
            if (i + (s > 0)) % 2 == 0:
                t("SM_Truhe", x, s * 196, yaw + rng.uniform(-4, 4))
    t("SM_Kommode", -612, 215, -90)
    t("SM_Ofen", 585, 235, 90)
    t("SM_Saal_Kram", 0, 0, collision=False)
    for x, y in ((-360, 150), (0, -150), (360, 150)):
        t("SM_Haengelampe", x, y, z=285, collision=False)
        licht(X + x, Y + y, Z + 222, "FFB066", 210, 750, SAAL, shadow=True, haze=0.4)
    for x in (-400, 0, 400):   # Morgensonne durch die Fenster der einen Seite, kühler Himmel gegenüber
        licht(X + x + 130, Y - 880, Z + 400, "FFDDB0", 17000, 1700, SAAL, rot=[-26, 106.5, 0], cone=11, shadow=True, haze=0.7)
        licht(X + x, Y + 400, Z + 190, "BDD2F5", 200, 620, SAAL, haze=0.2)
    licht(X + 545, Y + 235, Z + 45, "FF6A20", 60, 330, SAAL)


def boot(y, etappen):
    teil("SM_Boot", 0, y, -3920, 180, etappen)


def steg():
    for k, art in enumerate("ABCAB"):
        teil("SM_Steg_" + art, 0, -50500 + 500 * k, -3880, 180, STEG)
    for x, y in ((-185, -50300), (185, -49150), (-185, -48150)):
        s = -1 if x < 0 else 1
        teil("SM_Steg_Laterne", x, y, -3880, 0 if s < 0 else 180, STEG)
        licht(x - s * 45, y, -3694, "FFA24E", 420, 1300, STEG, shadow=True, haze=1.5)
    teil("SM_Kampf_Kiste", 105, -49470, -3880, 12, STEG, AKADEMIE)
    teil("SM_Kampf_Fass", 100, -49360, -3880, 40, STEG, AKADEMIE)
    teil("SM_Kampf_Fass", -112, -48870, -3880, 0, STEG, AKADEMIE)
    boot(-47620, STEG)
    teil("SM_Ufer", 0, -50500, -3880, 180, STEG)
    teil("SM_Akad_Uferwasser", 0, -50500, -3999, 180, STEG, AKADEMIE, collision=False, shadow=False)
    teil("SM_Akad_Baum_Bluete_Weide", -640, -50560, -3905, 20, STEG, AKADEMIE, collision=False)
    teil("SM_Akad_Laub_Pollen", 0, -49900, -3900, 0, STEG, AKADEMIE, collision=False, shadow=False)
    for x, y, yaw in ((-420, -49750, 0), (430, -50050, 80), (520, -49300, 200), (-560, -49050, 130), (330, -48500, 20)):
        teil("SM_Akad_Laub_Seerosen", x, y, -3999, yaw, STEG, AKADEMIE, collision=False)
    mesh = {"gras": ("SM_Akad_Gras_A", "SM_Akad_Gras_B"), "hoch": ("SM_Akad_Gras_Hoch",), "schilf": ("SM_Schilf",),
            "baum": ("Birke_A", "Birke_B", "Buche_A", "Birke_C", "Birke_D"), "wand": ("Buche_A", "Buche_B", "Birke_B"), "busch": ("Busch_Weiss", "Busch_Rosa"), "wiese": ("Gras_Wiese_D",),
            "blume": ("Gras_Wiese_A", "Gras_Wiese_B", "Gras_Wiese_C"), "farn": ("Gras_Farn_Hell",), "pilz": ("Fliegenpilz_A",)}
    for art, x, y, z, yaw, g in json.loads(Path(sys.argv[1]).read_text()):   # Modell um 180 Grad gedreht, Y gespiegelt
        name = rng.choice(mesh[art])
        wald, baum = not name.startswith("SM_"), art in ("baum", "wand")
        g = round(g * 0.85, 2) if baum else g
        for n in ([f"SM_Wald_{name}", f"SM_Wald_Laub_{name}"] if baum else [f"SM_Wald_{name}"] if wald else [name]):   # Bäume: Holz und Laub getrennt
            teil(n, -100 * x, -50500 + 100 * y, -3880 + 100 * z - (12 if baum else 0), yaw, STEG, WALD if wald else PROLOG if art == "schilf" else AKADEMIE, scale=[g, g, g], collision=baum and "Laub" not in n)

    # Wegende: Buchen, Büsche und Findlinge verdecken den Rand des Geländes; der Weg verschwindet dahinter
    for name, x, y, yaw, g in (("Buche_B", 40, -1930, 40, 0.9), ("Buche_A", -330, -1880, 200, 0.95), ("Birke_B", 330, -1900, 90, 0.85), ("Buche_A", 180, -1720, 310, 0.6)):
        for n in ("SM_Wald_" + name, "SM_Wald_Laub_" + name):
            teil(n, x, -50500 + y, -3872, yaw, STEG, WALD, scale=[g, g, g], collision="Laub" not in n)
    for name, x, y, yaw, g in (("Busch_Rosa", -150, -1780, 0, 1.3), ("Busch_Weiss", 60, -1810, 80, 1.5), ("Busch_Rosa", 240, -1800, 160, 1.3), ("Busch_Weiss", -330, -1740, 30, 1.2), ("Fels_C", -40, -1690, 70, 0.7), ("Fels_A", 120, -1660, 10, 0.8)):
        teil("SM_Wald_" + name, x, -50500 + y, -3868, yaw, STEG, WALD, scale=[g, g, g], collision=name.startswith("Fels"))


def waldanfang():
    """Unterholz hinter dem Startpunkt im Wald; das der Karte endet bei X 11800."""
    r = random.Random(11)
    karte = json.loads(Path(sys.argv[2]).read_text())
    h, ny, ursprung = karte["h"], karte["ny"], 4800

    def boden(x, y):
        a, b = (x - ursprung) / 100, y / 100 - karte["y0"]
        i, j = int(a), int(b)
        p, q = a - i, b - j
        ecke = lambda i, j: h[i * ny + j]
        return 100 * ((1 - p) * ((1 - q) * ecke(i, j) + q * ecke(i, j + 1)) + p * ((1 - q) * ecke(i + 1, j) + q * ecke(i + 1, j + 1)))

    scan = "/Game/Fab/Megascans/Plants/Lady_Fern_wdvlditia/Raw/wdvlditia_tier_0/StaticMeshes/"
    jung = "/Game/Megaplant_Library/Tree_European_Beech/Tree_European_Beech_Saplings_01/"
    for ordner, namen, anzahl, frei, breit, bis, g0, g1, tief in (
            (scan, ["SM_wdvlditia_Var" + b for b in "ABCDEFGHI"], 150, 240, 1700, 15200, 0.9, 1.7, 3),
            (jung, ["Tree_European_Beech_Sapling_01_" + b for b in "ABCD"], 34, 330, 2000, 15800, 0.8, 1.4, 5),
            (AKADEMIE, ["SM_Akad_Gras_Hoch", "SM_Akad_Gras_Farn"], 90, 230, 1400, 14600, 0.8, 1.3, 4),
            (AKADEMIE, ["SM_Akad_Laub_A", "SM_Akad_Laub_B"], 70, 0, 900, 14800, 0.9, 1.5, 0),
            (WALD, ["SM_Wald_Fels_A", "SM_Wald_Fels_B", "SM_Wald_Fels_C"], 14, 420, 1500, 15000, 0.7, 1.5, 12),
            (WALD, ["SM_Wald_Busch_Weiss", "SM_Wald_Busch_Rosa"], 12, 380, 1300, 14800, 0.9, 1.4, 4)):
        for _ in range(anzahl):
            x = r.uniform(12150, bis)
            seite = r.choice((-1, 1)) * (frei + (breit - frei) * r.random() ** 1.4) if frei else r.uniform(-breit, breit)
            y = -600 * math.sin((x - ursprung) / 100 * 0.035) + seite   # Weg wie in akademie_bauteile.waldhoehe, Y gespiegelt
            g = round(r.uniform(g0, g1), 2)
            teil(r.choice(namen), x, y, boden(x, y) - tief * g, r.randrange(360), ["s4_tor", "s5_edda"], ordner, scale=[g, g, g], collision="Fels" in namen[0])


schlafsaal()
steg()
waldanfang()
boot(-38000, FAHRT)
for x, y in ((13300, 120), (11250, -260), (10350, -620), (9350, -420), (8300, -620), (7200, -260), (6100, -330)):   # Lichtbahnen durchs Blätterdach, hinter dem Spieler her
    licht(x + 1050, y - 430, 1150, "FFD9A0", 600, 2300, ["s4_tor", "s5_edda"], rot=[-45, 158, 0], cone=11, shadow=False, haze=3.0)
licht(0, -38290, -3730, "9FB8E8", 70, 900, FAHRT)
welt = json.loads(M101.read_text(encoding="utf-8"))
for e in welt["stages"]:
    if e["id"] in STEG:
        e["fog"] = 2.6
welt["scenery"], welt["lights"] = kulisse, lichter
zeile = lambda v: json.dumps(v, ensure_ascii=False)
block = lambda v: "[\n    " + ",\n    ".join(map(zeile, v)) + "\n  ]" if isinstance(v, list) and v and isinstance(v[0], dict) and "de" not in v[0] else zeile(v)
M101.write_text("{\n  " + ",\n  ".join(f'"{k}": {block(v)}' for k, v in welt.items()) + "\n}\n", encoding="utf-8", newline="\n")
print(len(kulisse), "Teile,", len(lichter), "Lichter")
