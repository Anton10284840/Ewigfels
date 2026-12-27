"""
Baut den Anfang (Mission M101) auf: Stube am stillen Ufer, Fluchtwald mit Lager, dazu alle Etappen, Figuren, Dinge und Gegner.
Schreibt Content/Data/World/Missionen/M101.json. Steg, Ufer und Bootsfahrt stammen aus prolog_welt.py und bleiben stehen.

  python Scripts/Tools/anfang_welt.py
"""
import json
import math
import sys
from pathlib import Path
from ablauf import tut  # noqa: E402

WURZEL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WURZEL / "Scripts/Python"))
import wald_plan as wp  # noqa: E402

M101 = WURZEL / "Content/Data/World/Missionen/M101.json"
PROLOG, AKADEMIE, WALD, SCHULE = "/Game/Environment/Prolog/", "/Game/Environment/Academy/", "/Game/Environment/Waelder/", "/Game/Environment/Schule/"
STUBE, FLUCHT = ["s0_falter", "s0b_ueberfall"], ["s0c_wald"]          # als Kind
LAGER, ENTDECKT, EDDA = "s0d_lager", "s0e_entdeckt", "s0f_edda"        # acht Jahre später
IM_LAGER = [LAGER, ENTDECKT, EDDA]
WALD_ALLE = FLUCHT + IM_LAGER
WEG = ["s4_tor", "s4b_angriff", "s5_edda"]
kulisse, lichter = [], []


def T(de, en):
    return {"de": de, "en": en}


def teil(name, x, y, z, yaw=0, etappen=STUBE, ordner=PROLOG, s=1.0, **mehr):
    e = {"mesh": f"{ordner}{name}.{name}", "loc": [round(x), round(y), round(z)]}
    if yaw:
        e["rot"] = [0, yaw, 0]
    if s != 1.0:
        e["scale"] = [s, s, s]
    kulisse.append({**e, **mehr, "stages": etappen})


def licht(x, y, z, farbe, lumen, radius, etappen, **mehr):
    lichter.append({"loc": [round(x), round(y), round(z)], "color": farbe, "lumens": lumen, "radius": radius, **mehr, "stages": etappen})


# ---------- Stube: der frühere Schlafsaal als Wohnraum, die Mitte bleibt frei zum Kämpfen ----------
SX, SY, SZ = -20000, -60000, -3000


def stube():
    def t(name, x, y, yaw=0, z=0, **mehr):
        teil(name, SX + x, SY + y, SZ + z, yaw, **mehr)
    t("SM_Saal_Boden", 0, 0)
    t("SM_Saal_Dach", 0, 0)
    for y, yaw in ((-450, 0), (450, 180)):
        t("SM_Saal_Wand", 0, y, yaw)
        t("SM_Saal_Scheiben", 0, y, yaw, collision=False, shadow=False)
    t("SM_Saal_GiebelTuer", 650, 0, 90)
    t("SM_Saal_Giebel", -650, 0, -90)
    t("SM_Teppich", 0, 0, 90, collision=False)
    for name, x, y, yaw in (("Bett_A", -400, -336, 0), ("Nachttisch", -308, -412, 0), ("Truhe", -400, -190, 4), ("Bett_B", -400, 336, 180), ("Bett_B", -285, 336, 180), ("Nachttisch", -190, 412, 180),
                            ("Kommode", -612, 60, -90), ("Ofen", 585, 235, 90)):
        t("SM_" + name, x, y, yaw)
    t("SM_Schul_Rundtisch", 150, -330, ordner=SCHULE)
    for x, y in ((30, -330), (150, -215), (270, -330)):
        t("SM_Schul_Hocker", x, y, ordner=SCHULE)
    t("SM_Schul_Regal", 420, -420, ordner=SCHULE)
    t("SM_Kampf_Fass", 560, -390, ordner=AKADEMIE)
    t("SM_Kampf_Kiste", 480, 400, 12, ordner=AKADEMIE)
    for x, y in ((-360, 150), (0, -150), (360, 150)):
        t("SM_Haengelampe", x, y, z=285, collision=False)
        licht(SX + x, SY + y, SZ + 222, "FFB066", 1100, 1000, STUBE, shadow=True, haze=0.4)
    for x in (-400, 0, 400):   # Mondlicht durch die Fenster
        licht(SX + x + 130, SY - 880, SZ + 400, "9FB8E8", 7000, 1700, STUBE, rot=[-26, 106.5, 0], cone=11, shadow=True, haze=0.7)
    licht(SX + 545, SY + 235, SZ + 45, "FF6A20", 160, 500, STUBE)


# ---------- Fluchtwald: das Gelände des düsteren Waldes, dünner bepflanzt ----------
FX, FY, FZ = -45000, -90000, -3900
wald = wp.Wald("Duester")


LAGER_X = 40   # Meter entlang des Wegs


def im_wald(x, quer=0.0, z=0.0):
    y = wald.weg_y(x) + quer
    return [round(FX + 100 * x), round(FY + 100 * y), round(FZ + 100 * (wald.hoehe(x, y) + z))]


def fluchtwald():
    # Boden, Bäume und Bewuchs stehen fest in der Karte: build_waelder.py flucht
    for x in range(20, 136, 9):   # die kleinen Lichter, die den Weg zeigen
        quer = 1.6 if (x // 9) % 2 else -1.6
        p = im_wald(x, quer, 1.5)
        kulisse.append({"shape": "sphere", "loc": p, "scale": [0.07, 0.07, 0.07], "color": "BFE0FF", "glow": 22, "collision": False, "shadow": False, "bob": 22, "phase": round(x / 140, 2), "stages": FLUCHT})
        licht(*p, "9FC8FF", 450, 900, FLUCHT, haze=1.2)
    for x, quer in ((8, -3), (6, 3)):   # Fackeln der Verfolger
        licht(*im_wald(x, quer, 2.2), "FF7A2A", 500, 1500, FLUCHT, shadow=True, haze=1.5)


def lager():
    """Das Versteck: rund um die Feuerstelle ist Platz zum Kämpfen, der Kram steht am Rand."""
    for name, ordner, x, quer, yaw in (("SM_Truhe", PROLOG, -5.6, -5.2, 40), ("SM_Bett_B", PROLOG, -6.4, 4.6, 75), ("SM_Kampf_Fass", AKADEMIE, -3.8, -6.6, 0), ("SM_Kampf_Kiste", AKADEMIE, -2.2, -7.0, 20),
                                       ("SM_Wald_Totholz_Kahl", WALD, 6.5, -7.2, 15)):
        teil(name, *im_wald(LAGER_X + x, quer), yaw, IM_LAGER, ordner)
    for x, quer in ((-6, -4), (-6, 4), (5.5, -5), (5.5, 5)):
        licht(*im_wald(LAGER_X + x, quer, 4.5), "8FB4E8", 1100, 1900, IM_LAGER, haze=0.8)
    licht(*im_wald(LAGER_X, 0, 1.4), "FF9A4A", 2600, 1600, IM_LAGER, shadow=True, haze=0.8)


# ---------- Etappen ----------

RISS = {"kind": "rift", "report": "interact", "prompt": T("In den Riss greifen", "Reach into the rift"), "flame_height": 115, "spell": "ur_riss"}
SCHALE = AKADEMIE + "SM_Akad_Schale.SM_Akad_Schale"
LATERNE = AKADEMIE + "SM_Akad_Laterne.SM_Akad_Laterne"


def main():
    alt = json.loads(M101.read_text(encoding="utf-8"))
    aussehen = {n["id"]: n["look"] for n in alt["npcs"]}
    aussehen["Jost"] = {"body": "koerper_kraeftig", "face": "kopf_12", "hair": "haar_kurz", "beard": "bart_voll_kurz", "hair_color": "6A5A48", "skin_color": "D3A488", "outfit": [{"slot": "oberkoerper", "item": "kost_jorin"}]}
    namen = {"Hanne": T("Hanne Brook", "Hanne Brook"), "Jost": T("Jost Brook", "Jost Brook"), "Lio": T("Lio", "Lio"), "Faehrmann": T("Der Fährmann", "The Ferryman"), "Edda": T("Magistra Vornholt", "Magistra Vornholt")}

    def wer(id_, ort, yaw, etappen, **mehr):
        return {"id": id_, "name": namen[id_], **mehr, "loc": ort, "yaw": yaw, **({"height": 0.96} if id_ == "Lio" else {}), "stages": etappen, "look": aussehen[id_]}

    def gegner(art, ort, etappe, welle=0, **mehr):
        return {"creature": art, "loc": [round(q) for q in ort], "wave": welle, **mehr, "stages": [etappe]}

    s = lambda x, y, z=0: [SX + x, SY + y, SZ + z]
    stube()
    fluchtwald()
    lager()
    rest = lambda liste: [e for e in liste if not e["stages"][0].startswith("s0")]
    lichter_rest = rest(alt["lights"])
    for e in lichter_rest:
        if e["stages"][0] == "s4_tor":
            e["stages"] = WEG

    stages = [
        {"id": "s0_falter", "spawn": s(-430, 0), "yaw": 0, "figure": "Kind", "magic": False, "rescue_z": -3300, "say": T("Deine Kerze hat Flügel bekommen. Schon wieder. Fang sie!", "Your candle has grown wings. Again. Catch it!")},
        {"id": "s0b_ueberfall", "spawn": s(-430, 0), "yaw": 0, "checkpoint": True, "figure": "Kind", "magic": False, "delay": 0.6, "rescue_z": -3300, "say": T("Die Tür kracht auf! In der Luft reißt etwas auf. Fass hinein!", "The door bursts open! Something tears open in the air. Reach in!")},
        {"id": "s0c_wald", "spawn": im_wald(13), "yaw": round(wald.weg_yaw(13)), "hour": 22, "figure": "Kind", "magic": False, "delay": 0.4, "fog": 0.5, "rescue_z": FZ - 900, "say": T("LAUF! Folge den kleinen Lichtern!", "RUN! Follow the little lights!")},
        {"id": LAGER, "spawn": im_wald(LAGER_X - 5), "yaw": round(wald.weg_yaw(LAGER_X - 5)), "delay": 3, "fog": 1.5, "rescue_z": FZ - 900,
         "say": T("Acht Jahre später. Der Wald ist dein Zuhause. Und heute klappt das mit dem Feuer.", "Eight years later. The forest is your home. And today the fire thing will work.")},
        {"id": ENTDECKT, "spawn": im_wald(LAGER_X - 5), "yaw": round(wald.weg_yaw(LAGER_X - 5)), "checkpoint": True, "delay": 1.5, "fog": 1.5, "rescue_z": FZ - 900,
         "say": T("Weiße Masken! Du kannst nur schnippen, also bleib in Bewegung. Hinter die Schilde kommst du nur von der Seite.", "White masks! All you can do is snap, so keep moving. The only way past those shields is from the side.")},
        {"id": EDDA, "spawn": im_wald(LAGER_X - 5), "yaw": round(wald.weg_yaw(LAGER_X - 5)), "checkpoint": True, "delay": 1, "fog": 1.5, "rescue_z": FZ - 900, "say": T("Jemand klatscht. Langsam. Einmal.", "Someone claps. Slowly. Once.")},
        {"id": "s1_boot", "spawn": [0, -50400, -3880], "yaw": 90, "fog": 2.6, "rescue_z": -3960, "delay": 0.4, "say": T("Da ist das Boot! Edda hält sie auf, aber nicht alle. RENN!", "There is the boat! Edda is holding them off, but not all of them. RUN!")},
        {"id": "s2_lio", "fog": 2.6, "rescue_z": -3960},
        {"id": "s3_laterne", "spawn": [0, -38170, -3920], "yaw": 108, "fog": 1.8, "rescue_z": -3990, "say": T("Der Nebel frisst das Licht. Zeig Lio, was du im Wald gelernt hast.", "The fog eats the light. Show Lio what you learned in the forest.")},
        {"id": "s4_tor", "spawn": [12000, -349, 0], "yaw": 180, "ground": True, "delay": 4, "fog": 1.2, "rescue_z": -900, "say": T("Sie haben euch gefunden. Kämpf dich mit Lio zum Tor durch!", "They have found you. Fight your way to the gate with Lio!")},
        {"id": "s4b_angriff", "spawn": [6600, -290, 0], "yaw": 175, "ground": True, "checkpoint": True, "delay": 0.3, "fog": 1.1, "rescue_z": -900,
         "say": T("Das Tor ist zu! Zünde die drei Torlaternen an, schnell, sonst gehen sie wieder aus!", "The gate is shut! Light the three gate lanterns, fast, or they go out again!")},
        {"id": "s5_edda", "delay": 2, "fog": 1, "rescue_z": -900},
    ]
    for e in stages[3:]:                                        # im Wald und bis zur Aufnahme: geflickte Waldkleidung
        e["figure"] = "Wald"
    for e in stages[3:6]:
        e["hour"] = 18.4
    lio_weg = next(n["path"] for n in alt["npcs"] if n.get("path"))
    npcs = [
        wer("Hanne", s(330, 60), 180, ["s0_falter"], dialogue="D_M101_Hanne", after="o_kerze", routine=[tut("Ruehren", 10, 16, yaw=180), tut("Verschraenkt", 5, 8, yaw=170), tut("Lachen", 4, 6, yaw=180)]),
        wer("Jost", s(430, -170), 160, ["s0_falter"], routine=[tut("Schnitzen", 10, 16, yaw=160), tut("Staunen", 4, 7, yaw=150), tut("Lachen", 4, 6, yaw=170)]),
        wer("Hanne", s(-500, 200), -20, ["s0b_ueberfall"], routine=[tut("Ducken", 5, 8, yaw=340), tut("Winken", 3, 5, yaw=340)]),
        wer("Jost", s(-540, 110), -10, ["s0b_ueberfall"], routine=[tut("Schuetzen", 8, 14, yaw=350)]),
        wer("Edda", im_wald(LAGER_X + 5.5, -1.2), round(wald.weg_yaw(LAGER_X) + 168) % 360, [EDDA], dialogue="D_M101_Wald", routine=[tut("Verschraenkt", 8, 12), tut("Spaehen", 4, 7)]),
        wer("Lio", [0, -47850, -3920], -90, ["s1_boot", "s2_lio"], dialogue="D_M101_Lio", after="o_steg", routine=[tut("Winken", 6, 10, yaw=270), tut("Spaehen", 4, 6, yaw=270)]),
        wer("Lio", [75, -37860, -3920], -120, ["s3_laterne"], routine=[tut("Staunen", 6, 9, yaw=240), tut("Spaehen", 5, 8, yaw=200), tut("Ducken", 3, 5, yaw=240)]),
        wer("Lio", [11600, -334, 0], 180, WEG, ground=True, walk_speed=260, path=lio_weg, routine=[tut("Ducken", 4, 6, yaw=180), tut("Anfeuern", 6, 9, yaw=0)]),
        wer("Faehrmann", [-60, -47420, -3920], -90, ["s1_boot", "s2_lio"], routine=[tut("Spaehen", 7, 11, yaw=270), tut("Winken", 4, 6, yaw=270), tut("Dehnen", 4, 6, yaw=270)]),
        wer("Faehrmann", [-75, -38290, -3920], 90, ["s3_laterne"], routine=[tut("Rudern", 20, 30, yaw=90), tut("Spaehen", 5, 8, yaw=90)]),
        wer("Edda", [4540, -60, 0], 0, WEG, dialogue="D_M101_Edda", ground=True, routine=[tut("Abwehr", 10, 16, yaw=0), tut("Spaehen", 4, 7, yaw=0)]),
    ]
    # Der Schlüssel "after" gilt nur für Ziele derselben Etappe: in s2_lio ist o_steg unbekannt, darum zwei Einträge
    i = next(i for i, n in enumerate(npcs) if n["id"] == "Lio")
    lio = npcs[i]
    npcs[i:i + 1] = [{k: v for k, v in lio.items() if k not in ("dialogue", "after")} | {"stages": ["s1_boot"]}, {k: v for k, v in lio.items() if k != "after"} | {"stages": ["s2_lio"]}]

    puzzles = [
        {"id": "Lagerkreis", "report": "interact", "target": "Lagerkreis", "seconds": 13, "fail": T("Die Pilzbrut hat es ausgetreten. Noch mal!", "The sporelings stamped it out. Again!"),
         "solved": T("Ein Ring aus Feuer. Sie weichen zurück.", "A ring of fire. They shrink back."), "hint": T("Tipp: Erst die Pilzbrut wegschubsen, dann in einem Zug im Kreis laufen.", "Tip: Push the sporelings away first, then run the circle in one go.")},
        {"id": "Irrlichter", "report": "interact", "target": "Irrlichter", "seconds": 9, "fail": T("Der Nebel schluckt sie wieder. Schneller!", "The fog swallows them again. Faster!"),
         "solved": T("Der Nebel reißt auf. Eine Stimme, ganz leise: „Hier entlang.“", "The fog tears open. A voice, very quiet: “This way.”"), "hint": T("Tipp: Stell dich in die Mitte des Boots und dreh dich reihum.", "Tip: Stand in the middle of the boat and turn in a circle.")},
        {"id": "Wegfeuer", "report": "interact", "target": "Wegfeuer", "seconds": 40, "fail": T("Die Wegfeuer sind wieder aus. Schneller zum nächsten!", "The way fires are out again. Get to the next one faster!"),
         "solved": T("Der ganze Weg leuchtet. Lio jubelt.", "The whole path is glowing. Lio cheers."), "hint": T("Tipp: Räum erst den Weg frei, dann lauf alle drei am Stück ab.", "Tip: Clear the path first, then run all three in one go.")},
        {"id": "Torlicht", "report": "interact", "target": "Torlaternen", "seconds": 14, "fail": T("Aus! Alle drei müssen gleichzeitig brennen.", "Out! All three must burn at the same time."),
         "solved": T("Das Tor erwacht. Und jemand tritt aus dem Schatten.", "The gate awakens. And someone steps out of the shadows."), "hint": T("Tipp: Räum erst die Häscher weg, dann bleibt dir ein Moment für die Laternen.", "Tip: Clear the Seizers first, then you have a moment for the lanterns.")},
    ]
    props = [
        {"id": "Falter", "kind": "moth", "report": "interact", "target": "Kerzenfalter", "marker": "M101_Falter", "prompt": T("Kerze fangen", "Catch the candle"), "spots": [s(-60, 40, 130), s(230, -230, 170), s(-250, 230, 150), s(420, 120, 160)], "steps": 4,
         "says": [T("Sie flattert davon!", "It flutters off!"), T("Hanne: „Nicht über den Tisch!“", "Hanne: “Not over the table!”"), T("Jost: „Das ist die dritte Kerze diese Woche.“", "Jost: “That is the third candle this week.”"), T("Gefangen. Jetzt ist es wieder nur Wachs.", "Got it. Now it is just wax again.")], "stages": ["s0_falter"]},
        {"id": "Riss_Ausbruch", **RISS, "target": "Riss_Ausbruch", "marker": "M101_Riss", "spots": [s(-60, 0)], "recharge": 600, "says": [T("Was war DAS? Es kam aus dir.", "What was THAT? It came out of you.")], "stages": ["s0b_ueberfall"]},
        {"id": "Riss_Versagt", **RISS, "target": "Riss_Versagt", "marker": "M101_Riss", "after": "o_riss", "spots": [s(180, 40)], "recharge": 600, "fizzles": 9,
         "says": [T("Nichts. Es flackert nur. Hanne: „In den Wald, Kind! LAUF!“", "Nothing. It only flickers. Hanne: “Into the woods, child! RUN!”")], "stages": ["s0b_ueberfall"]},
        {"id": "Riss_Wald_1", **RISS, "after": "o_wald1", "spots": [im_wald(61)], "recharge": 600, "fizzles": 9, "says": [T("Es flackert nur! Weiter, weiter!", "It only flickers! Keep going!")], "stages": FLUCHT},
        {"id": "Riss_Wald_2", **RISS, "after": "o_wald2", "spots": [im_wald(102)], "recharge": 600, "says": [T("Da! Es gehorcht! Für einen Herzschlag.", "There! It obeys! For one heartbeat.")], "stages": FLUCHT},
        {"id": "Lagerfeuer", "kind": "lantern", "report": "cast", "target": "A_Funkenschnipp", "marker": "M101_Lagerfeuer", "prompt": T("Schnippen", "Snap your fingers"), "spots": [im_wald(LAGER_X)], "mesh": SCHALE, "steps": 3, "flame_height": 72,
         "says": [T("Nichts. Wie an den letzten zweihundert Abenden.", "Nothing. Like the last two hundred evenings."), T("Ein Funke! Eine Stimme im Laub: „Lockerer.“", "A spark! A voice in the leaves: “Looser.”"),
                  T("Feuer! Dein erstes, das tut, was du willst.", "Fire! The first that does what you want.")], "stages": IM_LAGER},
        {"id": "Riss_Lager", **RISS, "spots": [im_wald(LAGER_X - 2.5, 3)], "recharge": 24, "fizzles": 1,
         "says": [T("Es flackert! Halt durch, bis es sich fängt.", "It flickers! Hold on until it settles."), T("JETZT!", "NOW!")], "stages": [ENTDECKT]},
        {"id": "Bootslaterne", "kind": "lantern", "report": "cast", "target": "A_Funkenschnipp", "marker": "M101_Bootslaterne", "prompt": T("Schnippen", "Snap your fingers"), "spots": [[0, -37740, -3920]], "steps": 3,
         "says": [T("Lio: „Hey! Wer hat dir DAS beigebracht?“", "Lio: “Hey! Who taught you THAT?”"), T("Lio: „Ein Baum? Du nimmst mich auf den Arm.“", "Lio: “A tree? You're pulling my leg.”"), T("Sie brennt! In deiner Farbe.", "It's lit! In your colour.")], "flame_height": 130, "stages": ["s3_laterne"]},
    ]
    for i, (x, quer) in enumerate(((34, 3.4), (74, -3.6), (116, 3.4))):   # freiwillig: die Kerzen sind dem Kind nachgeflogen
        props.append({"id": f"Waldkerze_{i + 1}", "kind": "moth", "report": "interact", "target": "Kerzen_Wald", "marker": "M101_Waldkerze", "prompt": T("Kerze fangen", "Catch the candle"), "spots": [im_wald(x, quer, 1.5), im_wald(x + 6, -quer, 1.6)], "steps": 2,
                      "says": [T("Sie hat Angst. Du auch.", "It is scared. So are you."), T("Ab in die Jacke!", "Into your jacket!")], "stages": FLUCHT})
    for i, (x, y) in enumerate(((9750, -330), (8050, -690), (6950, -130))):   # freiwillig: Wegfeuer, während gekämpft wird
        props.append({"id": f"Wegfeuer_{i + 1}", "kind": "lantern", "puzzle": "Wegfeuer", "marker": "M101_Wegfeuer", "prompt": T("Wegfeuer anschnippen", "Light the way fire"), "spots": [[x, y, 0]], "ground": True, "mesh": SCHALE, "flame_height": 72, "stages": WEG[:1]})
    for i, (x, quer) in enumerate(((-4.2, -4), (-4.2, 4), (4.2, 4), (4.2, -4))):
        props.append({"id": f"Lagerschale_{i + 1}", "kind": "lantern", "puzzle": "Lagerkreis", "after": "o_feuer", "marker": "M101_Lagerschale", "prompt": T("Feuerschale anschnippen", "Light the fire bowl"), "spots": [im_wald(LAGER_X + x, quer)], "mesh": SCHALE, "flame_height": 72, "stages": [LAGER]})
    for i, (x, y) in enumerate(((-190, -38130), (190, -38130), (-190, -37880), (190, -37880))):
        props.append({"id": f"Irrlicht_{i + 1}", "kind": "lantern", "puzzle": "Irrlichter", "after": "o_schnipp", "marker": "M101_Irrlicht", "prompt": T("Irrlicht anschnippen", "Snap at the wisp"), "spots": [[x, y, -3920]], "flame_height": 58, "stages": ["s3_laterne"]})
    for i, (x, y) in enumerate(((6400, -529), (5650, 260), (5300, -430))):
        props.append({"id": f"Torlaterne_{i + 1}", "kind": "lantern", "puzzle": "Torlicht", "marker": "M101_Torlaterne", "prompt": T("Laterne anschnippen", "Light the lantern"), "spots": [[x, y, 0]], "ground": True, "mesh": LATERNE, "flame_height": 305, "stages": WEG[1:]})
    props.append({"id": "Riss_Tor", **RISS, "spots": [[5850, -150, 0]], "ground": True, "recharge": 28, "fizzles": 1,
                  "says": [T("Es flackert nur! Warte, bis es sich fängt …", "It only flickers! Wait until it settles …"), T("Lio: „Was hast du da angefasst? Da ist doch nichts!“", "Lio: “What did you just touch? There is nothing there!”")], "stages": ["s4b_angriff"]})

    zones = [{"target": "M101_Haustuer", "loc": s(540, 0), "radius": 150, "after": "o_versagt", "stages": ["s0b_ueberfall"]}]
    zones += [{"target": f"M101_Wald_{i + 1}", "loc": im_wald(x), "radius": 520, **({"after": f"o_wald{i}"} if i else {}), "stages": FLUCHT} for i, x in enumerate((48, 88, 130))]
    zones += [{"target": "M101_Steg", "loc": [0, -48190, -3880], "radius": 230, "stages": ["s1_boot"]}, {"target": "M101_Tor", "loc": [6000, -200, 0], "radius": 480, "after": "o_weg", "stages": ["s4_tor"]}]

    haus, flucht, steg, tor = "s0b_ueberfall", "s0c_wald", "s1_boot", "s4_tor"
    enemies = [gegner("Haescher", s(500, y), haus) for y in (-70, 70)]
    enemies += [gegner("Haescher", s(x, y), haus, 1, after="o_riss", until="o_raus", respawn=5) for x, y in ((520, -110), (440, 0), (520, 110))]
    enemies += [gegner("Haescher", im_wald(x, q), flucht, until="o_wald3", respawn=9) for x, q in ((7, -1), (6, 1.2))]
    enemies += [gegner("Haescher", im_wald(x, q), flucht, after="o_wald1") for x, q in ((63, -3.2), (66, 3.0))]
    enemies += [gegner("Haescher", im_wald(x, q), flucht, after="o_wald2") for x, q in ((107, -2.5), (108, 0), (107, 2.5))]
    enemies += [gegner("Pilzbrut", im_wald(LAGER_X + x, q), LAGER, after="o_feuer", until="o_brut", respawn=5) for x, q in ((9, -2), (9.5, 1.5), (-9, 2), (-9.5, -1.5))]
    enemies += [gegner("Pilzbrut_Mutter", im_wald(LAGER_X + 13, 0), LAGER, after="o_feuer")]   # freiwillig
    # Drei Wellen. Keine Farbschilde: hier kann man erst einen Zauber (Zauber_Lernen.json)
    enemies += [gegner("Haescher", im_wald(LAGER_X + x, q), ENTDECKT, w) for x, q, w in ((10, -1.5, 0), (-10, 0, 0), (10, 0, 1), (11, -2, 1), (-10, 1.5, 1), (10, 1, 2), (-10, -1.5, 2))]
    enemies += [gegner("Schildtraeger", im_wald(LAGER_X + x, q), ENTDECKT, w) for x, q, w in ((-10.5, -1.5, 1), (11, -1, 2))]
    enemies += [gegner("Haescher_Netz", im_wald(LAGER_X + x, q), ENTDECKT, w) for x, q, w in ((12, 2, 1), (-12, 1, 2))]
    enemies += [gegner("Haescher", (x, -50700, -3872), steg, until="o_steg", respawn=5) for x in (-120, 120)] + [gegner("Haescher", (0, -49050, -3880), steg)]
    enemies += [gegner("Pilzbrut", o, tor) for o in ((9500, -658, 0), (9250, -510, 0), (9380, -380, 0))]
    enemies += [gegner("Haescher", o, tor, 1) for o in ((8000, -600, 0), (7900, -380, 0))] + [gegner("Pilzbrut", (8100, -480, 0), tor, 1)]
    enemies += [gegner("Haescher", o, tor, 2) for o in ((6900, -480, 0), (6850, -260, 0), (6750, -380, 0))]
    enemies += [gegner("Haescher_Netz", (7700, -470, 0), tor, 1), gegner("Schildtraeger", (6950, -370, 0), tor, 2), gegner("Haescher_Netz", (6700, -300, 0), tor, 2)]
    enemies += [gegner("Haescher", o, WEG[1], until="o_torlicht", respawn=7) for o in ((5100, -350, 0), (5150, 220, 0))]
    enemies += [gegner("Haescher_Netz", (5050, -60, 0), WEG[1], until="o_torlicht", respawn=12)]
    enemies += [gegner("Haescher_Kord", (5250, -80, 0), WEG[1], 1, after="o_torlicht")]

    welt = {k: v for k, v in alt.items() if k not in ("stages", "npcs", "props", "puzzles", "zones", "enemies", "reward_lines", "scenery", "lights")}
    welt["_kommentar"] = "Welt der Mission M101. Erzeugt von Scripts/Tools/anfang_welt.py (alles außer Steg und Bootsfahrt: prolog_welt.py), dort ändern. Format: docs/QUEST_FORMAT.md §7."
    welt.update(stages=stages, npcs=npcs, puzzles=puzzles, props=props, zones=zones, enemies=enemies,
                reward_lines=[T("Hannes Wollschal", "Hanne's wool scarf"), T("Neue Zauber: Funkenstoß, Runenschild", "New spells: Spark Burst, Rune Shield"), T("Du siehst Risse, die sonst niemand sieht", "You see rifts nobody else can see")],
                scenery=rest(alt["scenery"]) + kulisse, lights=lichter_rest + lichter)
    zeile = lambda v: json.dumps(v, ensure_ascii=False)
    block = lambda v: "[\n    " + ",\n    ".join(map(zeile, v)) + "\n  ]" if isinstance(v, list) and v and "de" not in v[0] else zeile(v)
    M101.write_text("{\n  " + ",\n  ".join(f'"{k}": {block(v)}' for k, v in welt.items()) + "\n}\n", encoding="utf-8", newline="\n")
    print("M101:", len(welt["scenery"]), "Teile, davon Fluchtwald", sum(e["stages"] == FLUCHT for e in kulisse), "·", len(welt["lights"]), "Lichter ·", len(enemies), "Gegner")


if __name__ == "__main__":
    main()
