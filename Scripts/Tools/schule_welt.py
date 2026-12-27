"""
Stellt die Schulräume aus Scripts/Blender/schule_bauteile.py auf und schreibt die Missions-Welten M102 und M103
(Content/Data/World/Missionen/<ID>.json, Format: docs/QUEST_FORMAT.md §7). Texte, Orte und Figuren hier ändern, dann neu ausführen.

  python Scripts/Tools/schule_welt.py
"""
import json
import math
from pathlib import Path
from ablauf import tut  # noqa: E402

ZIEL = Path(__file__).resolve().parents[2] / "Content/Data/World/Missionen"
SCHULE, PROLOG, AKADEMIE = "/Game/Environment/Schule/SM_Schul_", "/Game/Environment/Prolog/", "/Game/Environment/Academy/"
AP, B, WAND = 1000, 828.4, 800   # cm: Mitte bis Wand, Breite eines Wandfelds, Wandhöhe
TUERME = ("Aschenhain", "Silberquell", "Sturmkamm", "Moosgrund")
TURMWINKEL = dict(zip(TUERME, (45, 135, 225, 315)))
WARM, KERZE, MOND, ABEND, RUNE = "FFB066", "FFA04A", "8FAEF0", "FFC890", "8FE8FF"


def T(de, en):
    return {"de": de, "en": en}


def rund(v):
    return [round(x) for x in v]


class Welt:
    def __init__(self, quest, kommentar):
        self.d = {"_kommentar": kommentar, "quest": quest, "map": "L_Benchmark_Hof", "dialogue_path": "/Game/Data/Dialogues/Akt1",
                  "stages": [], "npcs": [], "puzzles": [], "props": [], "zones": [], "enemies": [], "reward_lines": [], "lights": [], "scenery": []}

    def schreibe(self):
        zeile = lambda v: json.dumps(v, ensure_ascii=False)
        block = lambda v: "[\n    " + ",\n    ".join(map(zeile, v)) + "\n  ]" if isinstance(v, list) and v and "de" not in v[0] else zeile(v)
        pfad = ZIEL / (self.d["quest"] + ".json")
        pfad.write_text("{\n  " + ",\n  ".join(f'"{k}": {block(v)}' for k, v in self.d.items()) + "\n}\n", encoding="utf-8", newline="\n")
        print(pfad.name, len(self.d["scenery"]), "Teile,", len(self.d["lights"]), "Lichter,", len(self.d["npcs"]), "Figuren")


class Raum:
    """Setzt Teile relativ zur Raummitte, alles in cm und um den Raummaßstab verkleinert."""

    def __init__(self, welt, mitte, etappen, s=1.0):
        self.w, self.m, self.e, self.s = welt, mitte, etappen, s

    def ort(self, x, y, z=0):
        return rund((self.m[0] + x, self.m[1] + y, self.m[2] + z))

    def teil(self, name, x, y, z=0, yaw=0, s=1.0, pfad=SCHULE, **mehr):
        mesh = pfad + name
        e = {"mesh": f"{mesh}.{mesh.split('/')[-1]}", "loc": self.ort(x, y, z)}
        if yaw % 360:
            e["rot"] = [0, round(yaw % 360, 1), 0]
        if s != 1.0:
            e["scale"] = [s, s, s]
        self.w.d["scenery"].append({**e, **mehr, "stages": self.e})

    def licht(self, x, y, z, farbe, lumen, radius, **mehr):
        self.w.d["lights"].append({"loc": self.ort(x, y, z), "color": farbe, "lumens": lumen, "radius": radius, **mehr, "stages": self.e})

    def wand(self, art, winkel, r=AP):
        """Wandfeld auf der Seite bei winkel, zeigt zur Mitte."""
        a = math.radians(winkel)
        self.teil(art, r * self.s * math.cos(a), r * self.s * math.sin(a), 0, winkel + 90, self.s)

    def an_wand(self, name, winkel, abstand, seite=0, z=0, s=1.0, **mehr):
        """Ding an der Wand: abstand von der Wandfläche nach innen, seite längs der Wand (alles in cm)."""
        a, r = math.radians(winkel), AP * self.s - abstand
        self.teil(name, r * math.cos(a) - seite * math.sin(a), r * math.sin(a) + seite * math.cos(a), z, winkel + 90, s, **mehr)

    def achteck(self, waende):
        s = self.s
        self.teil("Boden", 0, 0, 0, 0, s)
        for i, art in enumerate(waende):
            self.wand(art, 45 * i)
            self.wand("Gewoelbe", 45 * i)
            if art == "Wand_Fenster":   # Mondlicht durchs bunte Glas
                a = math.radians(45 * i)
                self.licht(0.86 * AP * s * math.cos(a), 0.86 * AP * s * math.sin(a), 430 * s, MOND, 900 * s * s, 1100 * s, haze=0.4)
        self.teil("Schlussstein", 0, 0, 0, 0, s, collision=False)

    def krone(self, z, s=1.0, lumen=9000):
        for art, dreh in (("Krone_A", 5), ("Krone_B", -8), ("Krone_C", 13)):
            self.teil(art, 0, 0, z, 0, s, collision=False, shadow=False, spin=dreh)
        self.teil("Kronenkern", 0, 0, z, 0, s, collision=False, shadow=False, spin=-20, bob=5)
        self.licht(0, 0, z - 70 * s, "FFE0A8", lumen, 2100 * s, shadow=True, haze=0.5)


# ---------- Figuren ----------

def look(koerper, kopf, haar, haarfarbe, haut, teile, bart="bart_keiner"):
    return {"body": "koerper_" + koerper, "face": f"kopf_{kopf:02d}", "hair": "haar_" + haar, "beard": bart, "hair_color": haarfarbe, "skin_color": haut,
            "outfit": [{"slot": s, "item": i, **({"color": f} if f else {})} for s, i, f in teile]}


def schueler(koerper, kopf, haar, haarfarbe, haut, farbe):
    return look(koerper, kopf, haar, haarfarbe, haut, [("oberkoerper", "kost_schueler" + farbe, None)])


GLUT, BLAU, STURM, MOOS = "rot", "blau", "grau", "gruen"
FARBE = dict(zip(TUERME, (GLUT, BLAU, STURM, MOOS)))
LEUTE = {
    "Lio": (T("Lio", "Lio"), 0.96, look("schmal", 3, "locken_kurz", "3A2417", "B07A52", [("oberkoerper", "kost_lio", None)])),
    "Edda": (T("Magistra Vornholt", "Magistra Vornholt"), 1.0, look("schmal", 8, "knoten", "8A8680", "DDC0AE", [("oberkoerper", "kost_edda", None)])),
    "Varga": (T("Rektorin Varga", "Headmistress Varga"), 1.02, look("schmal", 6, "kurz", "E6E4E0", "B08A62", [("oberkoerper", "kost_varga", None)])),
    "Greta": (T("Greta Kohlhammer", "Greta Kohlhammer"), 1.02, schueler("kraeftig", 1, "zwei_zoepfe", "8A3A1C", "E0B296", GLUT)),
    "Jonte": (T("Jonte Weißdorn", "Jonte Weißdorn"), 1.0, schueler("schmal", 5, "kurz", "2A1E16", "C89A74", BLAU)),
    "Fenja": (T("Fenja Brise", "Fenja Brise"), 0.97, schueler("schmal", 4, "locken_kurz", "1C1412", "8A5A3A", STURM)),
    "Hannes": (T("Hannes Wurzel", "Hannes Wurzel"), 1.04, schueler("kraeftig", 12, "kurz", "6A4A2C", "DDB092", MOOS)),
    "Aurelia": (T("Aurelia von Stauffen", "Aurelia von Stauffen"), 0.98, schueler("schmal", 2, "flechtkranz", "E8DDC0", "EBCDB8", BLAU)),
    "Grell": (T("Meister Grell", "Master Grell"), 1.06, look("kraeftig", 11, "kahl", "8A8680", "5A3A28", [("oberkoerper", "kost_grell", None)], "bart_voll_kurz")),
    "Bertil": (T("Bertil", "Bertil"), 0.95, schueler("schmal", 7, "kurz", "B08A50", "E2B89C", MOOS)),
    "Ollendorf": (T("Magister Ollendorf", "Magister Ollendorf"), 0.84, look("kraeftig", 9, "kurz", "D8D2C6", "E0B8A0", [("oberkoerper", "kost_ollendorf", None)])),
    "KesselKlaus": (T("Kessel Klaus", "Kettle Klaus"), 1.0, None),
}


# Beim Willkommensabend und am Rand des Duellsaals: jeder schaut auf seine Art zu
ZUSCHAUER = {
    "Lio": [("Anfeuern", 7, 11), ("Klatschen", 5, 8), ("Ducken", 3, 5), ("Lachen", 4, 6)],
    "Greta": [("Anfeuern", 8, 12), ("Klatschen", 5, 8), ("Verschraenkt", 6, 9)],
    "Jonte": [("Schreiben", 9, 14), ("Klatschen", 4, 6), ("Gruebeln", 6, 9)],
    "Fenja": [("Lachen", 4, 6), ("Anfeuern", 6, 10), ("Staunen", 5, 8)],
    "Hannes": [("Klatschen", 6, 9), ("Dehnen", 4, 6), ("Zuhoeren", 7, 10)],
    "Aurelia": [("Verschraenkt", 9, 14), ("Schreiben", 7, 11), ("Klatschen", 3, 5)],
    "Bertil": [("Ducken", 5, 8), ("Staunen", 5, 8), ("Anfeuern", 5, 8)],
}


def person(raum, wer, x, y, yaw, dialog=None, etappen=None, z=0, arbeit=(), **mehr):
    """arbeit: Tagesablauf (docs/QUEST_FORMAT.md §11) als (was, von, bis, Blick, dx, dy), dx/dy = Schritte vom Platz weg, fehlt = am Platz."""
    name, hoch, aussehen = LEUTE[wer]
    if arbeit:
        wandert = any(len(a) > 4 for a in arbeit)
        mehr["routine"] = [tut(a[0], a[1], a[2], yaw=round((a[3] if len(a) > 3 else yaw) % 360), path=[raum.ort(x + (a[4] if len(a) > 4 else 0), y + (a[5] if len(a) > 5 else 0), z)] if wandert else None) for a in arbeit]
        if wandert:
            mehr.setdefault("walk_speed", 120)
    e = {"id": wer, "name": name, **({"dialogue": dialog} if dialog else {}), "loc": raum.ort(x, y, z), "yaw": round(yaw % 360, 1), "height": hoch, **mehr, "stages": etappen or raum.e}
    if aussehen:
        e["look"] = aussehen
    else:
        e["mesh"], e["motion"] = SCHULE + "KesselKlaus.SM_Schul_KesselKlaus", "hop"
    raum.w.d["npcs"].append(e)


def ding(raum, id_, art, bericht, ziel, frage, spots, etappen=None, **mehr):
    raum.w.d["props"].append({"id": id_, "kind": art, "report": bericht, "target": ziel, "prompt": frage, "spots": [raum.ort(*p) for p in spots], **mehr, "stages": etappen or raum.e})


def riss(raum, id_, x, y, etappe, recharge=26, fizzles=1, z=0, **mehr):
    """Riss der Ur-Rune: flackert erst (fizzles), dann bricht die Kraft aus."""
    raum.w.d["props"].append({"id": id_, "kind": "rift", "report": "interact", "prompt": T("In den Riss greifen", "Reach into the rift"), "spots": [raum.ort(x, y, z)], "flame_height": 115, "spell": "ur_riss",
                              "recharge": recharge, "fizzles": fizzles, **mehr, "stages": [etappe]})


def verbund(welt, id_, sekunden=0, fehl=None, geloest=None, tipp=None, bericht="interact"):
    """Dinge, die zusammengehören und alle zugleich brennen bzw. fertig sein müssen (docs/QUEST_FORMAT.md §7)."""
    e = {"id": id_, "report": bericht, "target": id_, "seconds": sekunden, "fail": fehl, "solved": geloest, "hint": tipp}
    welt.d["puzzles"].append({k: v for k, v in e.items() if v})


def gegner(raum, art, x, y, etappe, welle=0, z=12, **mehr):
    raum.w.d["enemies"].append({"creature": art, "loc": raum.ort(x, y, z), "wave": welle, **mehr, "stages": [etappe]})


def zone(raum, ziel, x, y, radius, z=0, etappen=None):
    raum.w.d["zones"].append({"target": ziel, "loc": raum.ort(x, y, z), "radius": radius, "stages": etappen or raum.e})


def etappe(welt, id_, raum=None, x=0, y=0, yaw=0, say=None, tief=-250, z=0, **mehr):
    e = {"id": id_}
    if raum:
        e.update(spawn=raum.ort(x, y, z), yaw=yaw)
    e.update(mehr, rescue_z=(raum or welt.raum).m[2] + tief)
    if say:
        e["say"] = say
    if raum:
        welt.raum = raum
    welt.d["stages"].append(e)


def mesh(name, pfad=SCHULE):
    return f"{pfad}{name}.{(pfad + name).split('/')[-1]}"


# ---------- Räume ----------

def halle(w, etappen):
    r = Raum(w, (-30000, -60000, -3000), etappen)
    r.achteck(["Wand_Fenster", "Wand_Blind", "Wand_Fenster", "Wand_Blind", "Wand_Portal", "Wand_Blind", "Wand_Fenster", "Wand_Blind"])
    r.krone(790)
    for turm, a in TURMWINKEL.items():
        for t in ("Tafel", "Bank_A", "Bank_I", "Gedeck"):
            r.teil(t, 0, 0, 0, a, **({"collision": False} if t == "Gedeck" else {}))
        r.teil("Laeufer_" + turm, 0, 0, 0, a, collision=False)
        r.an_wand("Banner_" + turm, a, 22, z=700, collision=False)
        for d in (-24, 24):
            q = math.radians(a + d)
            r.licht(560 * math.cos(q), 560 * math.sin(q), 125, KERZE, 420, 700, haze=0.3)
        q = math.radians(a)
        r.licht(780 * math.cos(q), 780 * math.sin(q), 520, WARM, 800, 900, haze=0.3)
    return r


def treppe(w, etappen):
    r = Raum(w, (-30000, -56000, -3000), etappen)
    for x in (-414.2, 414.2):
        r.teil("Wand_Blind" if x < 0 else "Wand_Fenster", x, 414.2, 0, 180)
        r.teil("Wand_Blind" if x < 0 else "Wand_Fenster", x, -414.2, 0, 0)
        r.teil("Decke", x, 0, 800, collision=False)
    r.teil("Boden", -300, 0)
    r.teil("Wand_Portal", -828.4, 0, 0, 270)
    r.teil("Wand_Portal", 828.4, 0, 150, 90)
    for k in range(5):
        x, z = -35 + 125 * k, 30 * (k + 1)
        r.teil("Stufe", x, 0, z, 90)
        for y in (-165, -55, 55, 165):
            r.teil("Runenplatte", x, y, z, 90)
    r.teil("Podest", 678, 0, 150, 90)
    for y in (-252, 252):
        r.teil("Treppenwange", -97, y, 0, 90)
    for x, y, z in ((-560, -300, 330), (-560, 300, 330), (60, -330, 380), (60, 330, 380), (640, -300, 430), (640, 300, 430)):
        r.licht(x, y, z, WARM, 650, 1000, haze=0.4)
        r.teil("SM_Haengelampe", x, y, z + 60, pfad=PROLOG, collision=False)
    r.licht(700, 0, 560, "FFE0A8", 900, 1100, shadow=True, haze=0.5)
    r.licht(414, -330, 430, MOND, 900, 1100, haze=0.5)
    return r


def gemeinschaftsraum(w, etappen):
    s = 0.6
    r = Raum(w, (-34000, -60000, -3000), etappen, s)
    r.achteck(["Wand_Blind", "Wand_Blind", "Wand_Portal", "Wand_Fenster", "Wand_Portal", "Wand_Fenster", "Wand_Blind", "Wand_Blind"])
    r.an_wand("Kamin", 0, 12)
    r.licht(470, 0, 70, "FF7A2A", 1100, 1000, shadow=True, haze=0.6)
    for winkel in (45, 315):
        for seite in (-105, 105):
            r.an_wand("Regal", winkel, 14, seite)
    for turm in TUERME:   # derselbe Raum in vier Farben
        an = {"if": "flag:Tower_" + turm}
        r.teil("Teppich_" + turm, 190, 0, 0, collision=False, shadow=False, **an)
        r.an_wand("Banner_" + turm, 270, 16, z=440, s=0.75, collision=False, **an)
    r.teil("Sessel", 330, 235, 0, 145)
    r.teil("Sessel", 330, -235, 0, 35)
    r.teil("Sessel", 60, 285, 0, 170)
    r.teil("Rundtisch", 200, 0)
    r.teil("Rundtisch", -250, -330, 0, 40)
    for x, y in ((-330, -300), (-190, -400), (-180, -270)):
        r.teil("Hocker", x, y)
    r.teil("SM_Kommode", -330, 395, 0, 225 - 180, pfad=PROLOG)
    r.krone(440, 0.42, 1500)
    for x, y in ((360, 330), (360, -330), (-250, -330), (-330, 330)):
        r.licht(x, y, 200, KERZE, 420, 800, haze=0.4)
    return r


def turmzimmer(w, etappen):
    s = 0.5
    r = Raum(w, (-34000, -57000, -3000), etappen, s)
    r.achteck(["Wand_Fenster", "Wand_Blind", "Wand_Fenster", "Wand_Blind", "Wand_Portal", "Wand_Blind", "Wand_Blind", "Wand_Fenster"])
    r.teil("SM_Bett_A", 250, 285, 0, 180, pfad=PROLOG)
    r.teil("SM_Nachttisch", 130, 390, 0, 180, pfad=PROLOG)
    r.teil("SM_Truhe", 250, 130, 0, 180, pfad=PROLOG)
    r.teil("SM_Standspiegel", -250, 290, 0, 135, pfad=PROLOG)
    r.an_wand("Regal", 270, 14)
    r.teil("Pult", 300, -240, 0, 225)
    r.teil("Hocker", 255, -195)
    for turm in TUERME:
        an = {"if": "flag:Tower_" + turm}
        r.teil("Teppich_" + turm, 0, 0, 0, collision=False, shadow=False, **an)
        r.an_wand("Banner_" + turm, 135, 14, z=375, s=0.62, collision=False, **an)
    r.teil("SM_Haengelampe", 0, 0, 330, pfad=PROLOG, collision=False)
    r.licht(0, 0, 265, WARM, 2600, 1200, shadow=True, haze=0.4)
    r.licht(150, 370, 100, KERZE, 320, 520)
    r.licht(280, -250, 125, KERZE, 320, 520)
    return r


def klassenzimmer(w, etappen):
    """Zwei Wandfelder lang (x), eines breit, Fenster auf einer Seite."""
    r = Raum(w, (-30000, -64000, -3000), etappen)
    for x in (-414.2, 414.2):
        r.teil("Wand_Fenster", x, -414.2, 0, 0)
        r.teil("Wand_Blind", x, 414.2, 0, 180)
        r.teil("Decke", x, 0, 800, collision=False)
        r.licht(x, -330, 430, ABEND, 3200, 1500, haze=0.5)
    r.teil("Boden", 0, 0)
    r.teil("Wand_Blind", 828.4, 0, 0, 90)
    r.teil("Wand_Portal", -828.4, 0, 0, 270)
    r.teil("Tafelwand", 798, 0, 185, 90, 1.25, collision=False)
    r.teil("Lehrpult", 590, 0, 0, 90)
    for x in (110, 310):
        for y in (-270, -90, 90, 270):
            r.teil("Pult", x, y, 0, 270)
            r.teil("Hocker", x - 75, y)
    for y in (-330, 330):
        r.teil("Regal", 640, y * 1.16, 0, 0 if y < 0 else 180)
    for i in range(4):
        r.teil("Heimkreis", *HEIM[i], collision=False, shadow=False)
    for x, y in ((-520, 0), (0, -190), (0, 190), (520, 0)):
        r.teil("SM_Haengelampe", x, y, 430, pfad=PROLOG, collision=False)
        r.licht(x, y, 365, WARM, 2400, 1400, shadow=x == 0, haze=0.4)
    r.licht(700, 0, 330, "FFE8C8", 900, 600)
    return r


HEIM = [(-690, -250), (-690, 250), (-250, -300), (-250, 300)]


def duellsaal(w, etappen):
    r = Raum(w, (-34000, -64000, -3000), etappen)
    r.achteck(["Wand_Blind", "Wand_Fenster", "Wand_Blind", "Wand_Fenster", "Wand_Portal", "Wand_Fenster", "Wand_Blind", "Wand_Fenster"])
    r.krone(760, 1.0, 9000)
    r.teil("Duellkreis", 0, 0)
    for turm, a, seite in (("Aschenhain", 0, -230), ("Sturmkamm", 0, 230), ("Silberquell", 90, 0), ("Moosgrund", 270, 0)):
        r.an_wand("Banner_" + turm, a, 22, seite, z=690, collision=False)
    for a, seite in ((90, 260), (270, -260), (0, 0), (90, -280)):
        r.an_wand("Sandsaecke", a, 60, seite)
    r.an_wand("SM_Kampf_Fass", 270, 70, 300, pfad=AKADEMIE)
    r.an_wand("SM_Kampf_Kiste", 0, 80, 330, pfad=AKADEMIE)
    for a in range(0, 360, 45):
        q = math.radians(a + 22.5)
        r.licht(840 * math.cos(q), 840 * math.sin(q), 330, WARM, 700, 1000, haze=0.4)
    return r


# ---------- M102 ----------

def m102():
    w = Welt("M102", "Erzeugt von Scripts/Tools/schule_welt.py, dort ändern. Die Räume liegen 30 m unter und weit neben dem Akademie-Hof.")
    abend = ["s1_halle", "s2_sprecher", "s2b_glocke"]
    h = halle(w, abend)
    h.teil("Speisestein", 0, 0)
    platten = Raum(w, h.m, abend[1:])
    for i in range(12):   # Speisefluss: ein Ring über den Tafeln, ein kleiner gegenläufiger in der Mitte
        platten.teil("Teller_" + "ABC"[i % 3], 0, 0, 195, collision=False, circle=[560, 560, 48], phase=round(i / 12, 3), bob=14, spin=20)
    for i in range(6):
        platten.teil("Teller_" + "CAB"[i % 3], 0, 0, 270, collision=False, circle=[260, 260, 31], phase=round(i / 6, 3), bob=18, spin=-26)
    ding(h, "Speisestein", "lantern", "cast", "A_Tischlied", T("Tischzauber mitzeichnen", "Trace the Table Charm"), [(0, 0, 0)], ["s1_halle"], marker="M102_Speisestein", strokes=3, flame_height=118,
         says=[T("Die Teller heben ab! Moment. Warum haben die ZÄHNE?", "The platters take off! Hang on. Why do they have TEETH?")])
    for i in range(7):   # vier, dann drei
        a = math.radians(51 * i + 20)
        gegner(h, "Tollteller", 390 * math.cos(a), 390 * math.sin(a), "s1_halle", i // 4, after="o_tischlied", **({"ward": "kraft"} if i in (3, 6) else {}))
    # Freiwillig: Die Suppenschüssel rennt im Kreis, während gekämpft wird
    ding(h, "Terrine", "runner", "interact", "Suppenterrine", T("Suppenschüssel packen", "Grab the soup tureen"), [(435 * math.cos(math.radians(30 * i)), 435 * math.sin(math.radians(30 * i)), 0) for i in range(12)], ["s1_halle"], marker="M102_Terrine",
         after="o_tischlied", mesh=mesh("SM_Kessel_Topf", "/Game/Environment/Kesselbrunn/"), speed=430, home=h.ort(0, -120), flame_height=70, says=[T("Schwapp. Die Suppe gehört jetzt dir. Größtenteils.", "Slosh. The soup is yours now. Most of it.")])
    for a in (60, 180, 300):
        a = math.radians(a)
        gegner(h, "Tollteller", 400 * math.cos(a), 400 * math.sin(a), "s1_halle", after="o_teller", until="o_schalen", respawn=6)
    # Fünf Schalen im Ring: jeder Griff schaltet auch die beiden Nachbarn um. Nur Nr. 4 ist aus, drei Griffe lösen es (4, 1 und 2).
    verbund(w, "Bannschalen", geloest=T("Der Bannkreis steht! Die Teller fallen zusammen … und stapeln sich.", "The ward circle holds! The plates drop … and start stacking."),
            tipp=T("Tipp: Jede Schale schaltet ihre beiden Nachbarn mit um. Fang bei der dunklen an, dann die beiden gegenüber.", "Tip: Each bowl also flips its two neighbours. Start with the dark one, then the two opposite."))
    for i in range(5):
        a = math.radians(72 * i)
        h.w.d["props"].append({"id": f"Bannschale_{i + 1}", "kind": "lantern", "puzzle": "Bannschalen", "links": [f"Bannschale_{(i + d) % 5 + 1}" for d in (1, 4)], "lit": i != 3, "after": "o_teller", "marker": "M102_Bannschale",
                               "prompt": T("Feuerschale umschalten", "Switch the fire bowl"), "spots": [h.ort(300 * math.cos(a), 300 * math.sin(a))], "mesh": mesh("SM_Akad_Schale", AKADEMIE), "flame_height": 72, "stages": ["s1_halle"]})
    gegner(h, "Geschirrgolem", 330, 60, "s1_halle", after="o_schalen")
    riss(h, "Riss_Halle", -150, -170, "s1_halle", after="o_schalen", says=[T("Nicht jetzt! Es flackert nur!", "Not now! It only flickers!"), T("Die ganze Halle hält den Atem an.", "The whole hall holds its breath.")])
    zone(h, "Grosse_Halle_Neue", -330, 0, 380, etappen=["s1_halle"])
    person(h, "Lio", -190, 130, 215, "D_M102_Turmsprecher", abend[1:])
    person(h, "Lio", -190, 130, 215, None, ["s1_halle"], arbeit=[("Winken", 4, 7), ("Staunen", 5, 8, 90), ("Anfeuern", 6, 10)])
    person(h, "Varga", 760, 0, 180, arbeit=[("Verschraenkt", 10, 16), ("Klatschen", 4, 6), ("Reden", 6, 9, 90), ("Spaehen", 5, 8)])
    person(h, "Edda", 740, 190, 190, arbeit=[("Verschraenkt", 8, 14), ("Schreiben", 9, 14), ("Zuhoeren", 6, 9, 270)])
    for wer, turm in zip(("Greta", "Jonte", "Fenja", "Hannes"), TUERME):
        a = math.radians(TURMWINKEL[turm] + 9)
        person(h, wer, 800 * math.cos(a), 800 * math.sin(a), TURMWINKEL[turm] + 180, arbeit=ZUSCHAUER[wer])
    a = math.radians(TURMWINKEL["Silberquell"] - 12)
    person(h, "Aurelia", 790 * math.cos(a), 790 * math.sin(a), TURMWINKEL["Silberquell"] + 170, arbeit=ZUSCHAUER["Aurelia"])
    for turm in TUERME:
        a = math.radians(TURMWINKEL[turm])
        x, y = 835 * math.cos(a), 835 * math.sin(a)
        h.teil("Glocke", x, y, 0, TURMWINKEL[turm] + 90)
        ding(h, "Glocke_" + turm, "lantern", "interact", "Turmglocke", T("Hand auf die Glocke legen", "Lay your hand on the bell"), [(x, y, 0)], ["s2b_glocke"], marker="M102_Glocke", flame_height=100,
             says=[T(f"Eine neue Rune glimmt auf. Willkommen in {turm}!", f"A new rune lights up. Welcome to {EN_TURM[turm]}!")], **{"if": "flag:Tower_" + turm})
    etappe(w, "s1_halle", h, -820, 0, 0, T("Lio: „Hand flach, dann drücken. Mein bester Trick!“ Geh in die Mitte und zeichne den Tischzauber mit.", "Lio: “Hand flat, then push. My best trick!” Step into the middle and trace the Table Charm."), delay=4)
    etappe(w, "s2_sprecher", say=T("Varga: „Hier lernt man sehen, bevor man zeichnet.“", "Varga: “Here one learns to see before one draws.”"), delay=1.5)
    etappe(w, "s2b_glocke", say=T("Such die Glocke unter dem Banner deines Turms", "Find the bell beneath your tower's banner"), delay=0.5)

    t = treppe(w, ["s3_treppe"])
    folge = [1, 2, 1, 2, 3]   # Spalte je Stufe, von unten
    platz = lambda k, s: (-35 + 125 * k, -165 + 110 * s, 30 * (k + 1))
    falsch = [(k, s) for k in range(5) for s in range(4) if s != folge[k]]
    zeichen = lambda k, s: mesh("Rune_%d" % ((k * 3 + s) % 4 + 1))
    ding(t, "Runentreppe", "runes", "custom", "Notentreppe_Melodie", T("Runentreppe", "Rune Stair"), [platz(k, s) for k, s in enumerate(folge)], marker="Notentreppe", yaw=90, beat=0.45, fakes=True,
         wrong=[t.ort(*platz(k, s)) for k, s in falsch], plates=[zeichen(k, s) for k, s in enumerate(folge)] + [zeichen(k, s) for k, s in falsch],
         says=[T("Huiii! Die Treppe wird zur Rutsche. Noch mal!", "Wheee! The stair turns into a slide. Again!"), T("Sie glimmt!", "It glows!"), T("Weiter so …", "Keep going …"), T("Fast oben!", "Nearly there!"), T("Eine noch!", "One more!"),
               T("Die Treppe summt zufrieden", "The stair hums happily")])
    ding(t, "Turmlicht", "lantern", "cast", "A_Turmmelodie", T("Turmlicht zeichnen", "Draw the Towerlight"), [(745, 0, 150)], marker="Turmtuer", strokes=5, flame_height=150, after="o_treppe_teller",
         says=[T("Klack. Die Tür kennt dich jetzt.", "Click. The door knows you now.")])
    for wer, turm in zip(("Greta", "Jonte", "Fenja", "Hannes"), TUERME):
        person(t, wer, 640, 300, 190, z=150, arbeit=[("Winken", 5, 8), ("Anfeuern", 6, 10), ("Lachen", 4, 6)], **{"if": "flag:Tower_" + turm})
    person(t, "Lio", -420, -270, 30, arbeit=[("Anfeuern", 6, 10), ("Gruebeln", 5, 8), ("Staunen", 5, 8)])
    for y in (-170, 0, 170):   # Reste vom Abendessen lauern oben
        gegner(t, "Tollteller", 640, y, "s3_treppe", after="o_treppe", z=162)
    gegner(t, "Siegelteller", 690, 60, "s3_treppe", after="o_treppe", z=162)
    etappe(w, "s3_treppe", t, -640, 0, 0, T("Nur die weißen Zeichen zählen, die roten lügen. Dann lauf sie in derselben Folge!", "Only the white sigils count, the red ones lie. Then run them in the same order!"), delay=3)

    g = gemeinschaftsraum(w, ["s4_zimmer"])
    person(g, "KesselKlaus", 200, 0, 180, "D_M102_KesselKlaus", z=74)
    person(g, "Lio", 60, -230, 60, arbeit=[("Lachen", 4, 6), ("Staunen", 6, 9, 0), ("Dehnen", 4, 6)])
    zone(g, "Turmzimmer_Treppe", 0, 520, 130)
    etappe(w, "s4_zimmer", g, -480, 0, 0, T("Auf dem Tisch klappert jemand mit dem Deckel", "Someone on the table is rattling their lid"), delay=2.5)

    z = turmzimmer(w, ["s5_turmzimmer"])
    ding(z, "Uniform", "item", "interact", "Uniform_Bett", T("Uniform nehmen", "Take the uniform"), [(250, 235, 62)], marker="M102_Uniform", mesh=mesh("Uniform"), yaw=180,
         says=[T("Deine Uniform. Du kannst sie im Spiegel anziehen.", "Your uniform. You can put it on at a mirror.")])
    ding(z, "Falter", "moth", "interact", "Falter_Willkommen", T("Glimmfalter lesen", "Read the glimmermoth"), [(230, 330, 130)], marker="M102_Falter",
         says=[T("Von Hanne: „Acht Jahre haben wir jeden Abend eine Kerze ins Fenster gestellt. Komm uns besuchen. Jost weint, sagt aber, es ist Zugluft.“", "From Hanne: “For eight years we put a candle in the window every evening. Come and visit. Jost is crying but says it's a draught.”")])
    etappe(w, "s5_turmzimmer", z, -400, 0, 0, T("Dein eigenes Zimmer. Mit Blick auf den See.", "Your very own room. With a view of the lake."), delay=0.5)
    w.d["reward_lines"] = [T("Schuluniform und Turmschal", "School uniform and tower scarf"), T("Du hast den Geschirrgolem zerlegt", "You took the Crockery Golem apart"), T("Neue Zauber: Windstoß, Haltesiegel", "New spells: Gust, Holding Sigil"), T("Dein eigenes Turmzimmer", "Your very own tower room")]
    w.schreibe()


EN_TURM = {}
for _t in TUERME:   # Turmnamen auf Englisch aus dem Glossar
    EN_TURM[_t] = json.dumps(json.loads((Path(__file__).parent / "glossar_en.json").read_text(encoding="utf-8")), ensure_ascii=False).split(f'"{_t}": "', 1)[-1].split('"', 1)[0]


# ---------- M103 ----------

def m103():
    w = Welt("M103", "Erzeugt von Scripts/Tools/schule_welt.py, dort ändern. Gemeinschaftsraum wie in M102, daneben Klassenzimmer und Duellsaal.")
    stunde = ["s1_klangkunde", "s1b_griffel", "s1c_antwort", "s2_tische", "s2b_probieren"]
    k = klassenzimmer(w, stunde)
    dialog = {"s1_klangkunde": "D_M103_Edda", "s1c_antwort": "D_M103_Edda_Griffel", "s2b_probieren": "D_M103_Probieren"}
    for e in stunde:
        person(k, "Edda", 680, 0, 180, dialog.get(e), [e], arbeit=[("Unterrichten", 10, 16, 180, 0, 0), ("Verschraenkt", 6, 9, 190, 0, 110), ("Unterrichten", 9, 14, 180, 0, 20), ("Schreiben", 7, 11, 170, 0, -110)])
    person(k, "Lio", 150, 180, 10, arbeit=[("Schuetteln", 8, 12), ("Lachen", 4, 6, 60), ("Zauber_Ueben", 8, 12), ("Zuhoeren", 6, 9)])
    person(k, "Aurelia", 400, -190, 0, arbeit=[("Schreiben", 10, 16), ("Zuhoeren", 7, 10), ("Zauber_Ueben", 6, 9)])
    person(k, "Bertil", 400, 350, 350, arbeit=[("Gruebeln", 7, 11), ("Zauber_Ueben", 8, 12), ("Ducken", 4, 6), ("Zuhoeren", 6, 9)])
    person(k, "Ollendorf", -740, 90, 0, None, ["s2_tische", "s2b_probieren"], arbeit=[("Schuetteln", 8, 12, 0, 0, 0), ("Gruebeln", 6, 9, 20, 0, 90), ("Staunen", 4, 6, 0, 0, 40), ("Lachen", 4, 6, 340, 0, -60)])
    griffel = Raum(w, k.m, ["s1_klangkunde", "s1c_antwort", "s2_tische", "s2b_probieren"])
    griffel.teil("Griffel", 575, -45, 94.5, 90, collision=False)
    ding(k, "Griffel", "lantern", "cast", "K_Stimmgabel", T("Runengriffel anschlagen", "Strike the Rune Stylus"), [(575, -45, 94.5)], ["s1b_griffel"], marker="M103_Griffel", mesh=mesh("Griffel"), yaw=90, strokes=3, flame_height=45,
         says=[T("Der Griffel leuchtet kalt und hell", "The stylus glows cold and bright")])
    # Die Runden kreuzen sich nicht: zwei durch den Gang hinten, zwei um die Pulte
    runden = [[(-600, -120), (-600, 120), (-420, 120), (-420, -120)], [(-120, -330), (-120, 330), (-20, 330), (-20, -330)],
              [(-330, -350), (-330, -150), (-150, -150), (-150, -350)], [(-150, 150), (-330, 150), (-330, 350), (-150, 350)]]
    for i, weg in enumerate(runden):
        ding(k, f"Tisch_{i + 1}", "runner", "interact", "Tische_Herde", T("Leichtschein auf den Tisch", "Feather Shine on the table"), [(*p, 0) for p in weg], ["s2_tische"], marker="M103_Tisch", puzzle="Tische_Herde", mesh=mesh("Rundtisch"),
             speed=(300, 380, 270, 340)[i], home=k.ort(*HEIM[i]), flame_height=85,
             says=[(T("Ollendorf: „Braves Tischlein! Hier herüber!“", "Ollendorf: “Good little table! Over here!”"), T("Ollendorf: „Vorsicht, der da beißt!“", "Ollendorf: “Careful, that one bites!”"),
                    T("Lio: „Er schwebt! Er SCHWEBT!“", "Lio: “It floats! It FLOATS!”"), T("Edda: „Nicht gegen die Tafel, bitte.“", "Edda: “Not into the blackboard, please.”"))[i]])
    # Freiwillig: Ollendorfs Hut flitzt durch den Gang zwischen den Runden
    ding(k, "Hut", "runner", "interact", "Ollendorfs_Hut", T("Hut schnappen", "Snatch the hat"), [(-375, -360, 0), (-375, 360, 0), (-375, 0, 0), (-160, 0, 0), (-375, 0, 0)], ["s2_tische"], marker="M103_Hut", mesh=mesh("SM_Kessel_Ware_hut", "/Game/Environment/Kesselbrunn/"),
         speed=430, home=k.ort(-700, 0), flame_height=60, says=[T("Ollendorf: „Mein Hut! Sein Name ist Gustav.“", "Ollendorf: “My hat! His name is Gustav.”")])
    verbund(w, "Tische_Herde", 24, T("Einer reißt aus, und alle hinterher!", "One breaks loose and the rest follow!"), T("Alle vier stehen. Ollendorf verbeugt sich vor ihnen.", "All four stand still. Ollendorf bows to them."),
            T("Tipp: Fang den schnellsten zuerst, die langsamen holst du am Ende ein.", "Tip: Catch the fastest first, the slow ones are easy at the end."))
    verbund(w, "Graue_Kerzen", 11, T("Das Grau frisst sie wieder. Schneller!", "The grey eats them again. Faster!"), T("Farbe! Das Grau zischt durchs Fenster davon.", "Colour! The grey hisses away through the window."),
            T("Tipp: Lauf die Pulte in Schlangenlinie ab, nicht hin und her.", "Tip: Weave along the desks in one line, not back and forth."))
    for i, (x, y) in enumerate(((60, -270), (60, 0), (60, 270), (360, 180), (360, -180))):
        k.w.d["props"].append({"id": f"Graue_Kerze_{i + 1}", "kind": "lantern", "puzzle": "Graue_Kerzen", "after": "o_probieren", "marker": "M103_Kerze", "prompt": T("Kerze retten", "Save the candle"), "spots": [k.ort(x, y)], "flame_height": 105, "stages": ["s2b_probieren"]})
    heim = Raum(w, k.m, ["s2b_probieren"])
    for i in range(4):
        heim.teil("Rundtisch", *HEIM[i])
    etappe(w, "s1_klangkunde", k, -700, 0, 0, T("Deine erste Stunde. Magistra Vornholt wartet nicht gern.", "Your first lesson. Magistra Vornholt does not like waiting."), delay=4)
    etappe(w, "s1b_griffel", delay=0.3)
    etappe(w, "s1c_antwort", delay=1.5)
    etappe(w, "s2_tische", say=T("Fang alle vier Tische, bevor sich der erste wieder losreißt!", "Catch all four tables before the first one breaks loose again!"), delay=0.3)
    etappe(w, "s2b_probieren", say=T("Ollendorf: „Mein Hut ist ein Blumentopf. Schon wieder.“", "Ollendorf: “My hat is a flowerpot. Again.”"), delay=3)

    duell = ["s3_duell", "s3b_parade", "s3c_puppen"]
    d = duellsaal(w, duell)
    person(d, "Grell", -620, 170, 0, "D_M103_Grell", ["s3_duell"])
    person(d, "Grell", -620, 170, 0, None, duell[1:], arbeit=[("Verschraenkt", 9, 14, 0, 0, 0), ("Spaehen", 5, 8, 10, 0, 90), ("Anfeuern", 4, 6, 0, 0, 0), ("Schreiben", 6, 9, 350, 0, -90)])
    for wer, a in (("Bertil", 118), ("Lio", 135), ("Aurelia", 235), ("Fenja", 250)):
        q = math.radians(a)
        person(d, wer, 690 * math.cos(q), 690 * math.sin(q), a + 180, arbeit=ZUSCHAUER[wer])
    gegner(d, "Sandsackpuppe_Meister", 400, 0, "s3b_parade")
    # Jede Welle bringt mehr Schildfarben: Wer nur einen Zauber benutzt, kommt nicht durch
    for art, x, y, welle, farbe in (("Sandsackpuppe", 380, 0, 0, None), ("Sandsackpuppe", 330, -260, 0, "kontrolle"), ("Sandsackpuppe", 330, 260, 0, None),
                                    ("Rammpuppe", 350, -120, 1, "kraft"), ("Rammpuppe", 350, 120, 1, None), ("Sandsackpuppe", 480, 0, 1, "schaden"),
                                    ("Rammpuppe", 400, 0, 2, "schaden"), ("Rammpuppe", 0, -420, 2, "kraft"), ("Rammpuppe", 0, 420, 2, "kontrolle"), ("Sandsackpuppe", 480, 0, 2, None),
                                    ("Puppen_Goliath", 420, 0, 3, None)):
        gegner(d, art, x, y, "s3c_puppen", welle, **({"ward": farbe} if farbe else {}))
    riss(d, "Riss_Duell", -60, -200, "s3c_puppen", after="o_puppen", says=[T("Es flackert! Vor allen Leuten!", "It flickers! In front of everyone!"), T("Grell: „… Das stand in keinem Lehrbuch.“", "Grell: “… That was not in any textbook.”")])
    etappe(w, "s3_duell", d, -820, 0, 0, T("Der Duellsaal riecht nach Holz und blauen Flecken", "The duelling hall smells of wood and bruises"), delay=2.5)
    etappe(w, "s3b_parade", d, -300, 0, 0, T("Heb den Schild erst, kurz bevor der Sandsack dich trifft. Dreimal!", "Raise your shield only just before the sandbag hits you. Three times!"), z=20, delay=0.5)
    etappe(w, "s3c_puppen", say=T("Violett: Windstoß. Gelb: Haltesiegel. Rot: Glutsiegel. Grell: „Und holt den Großen.“", "Violet: Gust. Yellow: Holding Sigil. Red: Ember Sigil. Grell: “And fetch the big one.”"), delay=1.5)

    g = gemeinschaftsraum(w, ["s4_abend"])
    person(g, "KesselKlaus", 200, 0, 180, z=74)
    person(g, "Lio", 150, -130, 135, "D_M103_Lio")
    ding(g, "Grauer_Falter", "moth", "interact", "Grauer_Falter", T("Grauen Falter packen", "Grab the grey moth"), [(330, 60, 170), (-60, 250, 190), (-300, -60, 160), (60, -330, 180), (-100, 0, 150)], marker="M103_Falter", steps=5, after="o_lio",
         says=[T("Er lässt Asche fallen!", "It is shedding ash!"), T("Lio: „Der ist nicht von hier!“", "Lio: “That one's not from here!”"), T("Klaus: „NICHT in meinen Tee!“", "Klaus: “NOT in my tea!”"), T("Fast!", "Almost!"),
               T("Auf den Flügeln steht: „Wir wissen, wo du schläfst.“ Dann zerfällt er zu Staub.", "On its wings: “We know where you sleep.” Then it crumbles to dust.")])
    etappe(w, "s4_abend", g, -480, 0, 0, T("Lio winkt dich zum Kamin. Und kichert.", "Lio waves you over to the fire. And giggles."), delay=3)
    w.d["reward_lines"] = [T("Neue Zauber: Leichtschein, Glutsiegel", "New spells: Feather Shine, Ember Sigil"), T("Deine erste eigene Mischung", "Your first mixture of your own"), T("Edda hat „gut“ gesagt", "Edda said “good”"), T("Grells Goliath liegt am Boden", "Grell's Goliath is on the floor")]
    w.schreibe()


m102()
m103()
