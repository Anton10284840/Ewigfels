"""
Stellt die Bewohner von Kesselbrunn und die Leute im Akademie-Hof auf (Content/Data/World/Laeden.json, "people" ohne "shop").
Jeder hat einen Tagesablauf (docs/QUEST_FORMAT.md §11) und plaudert (Content/Data/World/Gerede.json). Die Wege in Kesselbrunn sucht der Dorfplan um Häuser und Kram herum.
Händler behalten Platz und Aussehen, hier bekommen sie nur ihre Arbeit am Stand.

  python Scripts/Tools/bewohner_welt.py
"""
import heapq
import json
import math
import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WURZEL / "Scripts/Python"))
import kesselbrunn_plan as kp  # noqa: E402
from ablauf import tut  # noqa: E402

LAEDEN = WURZEL / "Content/Data/World/Laeden.json"
RASTER, ABSTAND = 0.5, 0.95   # Meter
WEICH = ("Fugengras", "Akad_Laub", "Wiese", "Gully", "Akad_Gras", "Ausleger", "Schild_", "Wandlaterne", "Dampf", "Gelaende", "Pflaster")


def T(de, en):
    return {"de": de, "en": en}


class Wegsuche:
    def __init__(self):
        self.plan = kp.Plan()
        self.frei_cache = {}
        self.kram = [(t[1], t[2]) for t in self.plan.teile() if t[6] in ("Requisiten", "Laternen", "Laeden", "Wald/Baeume", "Wald/Felsen", "Wald/Setzlinge") and t[3] < 1.5 and not t[0].startswith(WEICH)]
        self.kram += [(p["loc"][0] / 100, -p["loc"][1] / 100) for p in json.loads(LAEDEN.read_text(encoding="utf-8"))["places"]["L_Kesselbrunn"]["people"] if p.get("shop")]

    def frei(self, k):
        if k not in self.frei_cache:
            o, n = k[0] * RASTER, k[1] * RASTER
            self.frei_cache[k] = self.plan.gepflastert(o, n) and not self.plan.im_haus(o, n, 0.7) and all(math.hypot(o - a, n - b) > ABSTAND for a, b in self.kram)
        return self.frei_cache[k]

    def naechster(self, p):
        k = (round(p[0] / RASTER), round(p[1] / RASTER))
        return min(((k[0] + i, k[1] + j) for i in range(-6, 7) for j in range(-6, 7) if self.frei((k[0] + i, k[1] + j))), key=lambda q: math.dist(q, k))

    def sicht(self, a, b):
        n = max(1, int(math.dist(a, b) * 2))
        return all(self.frei((round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n))) for i in range(n + 1))

    def strecke(self, a, b):
        offen, her, kosten = [(0, a)], {a: None}, {a: 0}
        while offen:
            _, k = heapq.heappop(offen)
            if k == b:
                break
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                q, c = (k[0] + i, k[1] + j), kosten[k] + math.hypot(i, j)
                if self.frei(q) and c < kosten.get(q, 1e9):
                    kosten[q], her[q] = c, k
                    heapq.heappush(offen, (c + math.dist(q, b), q))
        assert b in her, f"kein Weg von {a} nach {b}"
        weg = [b]
        while her[weg[-1]]:
            weg.append(her[weg[-1]])
        weg.reverse()
        knapp = [weg[0]]   # nur Knicke behalten
        while knapp[-1] != weg[-1]:
            i = weg.index(knapp[-1])
            knapp.append(next(weg[j] for j in range(len(weg) - 1, i, -1) if j == i + 1 or self.sicht(weg[i], weg[j])))
        return knapp

    @staticmethod
    def welt(k):
        return [round(k[0] * RASTER * 100), round(-k[1] * RASTER * 100), 0]

    def ablauf(self, *aufgaben):
        """
        Aufgaben (was, Ort, von, bis, Zusatz) mit Wegen dazwischen, im Kreis. Ort in Dorfkoordinaten (m):
        (o, n) = hingehen, (o, n, o2, n2) = und zu o2/n2 schauen, "Haus Nord" = vor dessen Tür, ("Bank", o, n) = auf dieser Bank.
        """
        ziele = []
        for was, ort, *_ in aufgaben:
            genau, yaw = None, None
            if isinstance(ort, str):
                haus = next(h for h in self.plan.cfg["haeuser"] if h["name"] == ort)
                punkt = self.plan.ort(haus, 0, -0.9)
            elif ort[0] == "Bank":
                dreh = next(t[4] for t in self.plan.teile() if t[0] == "Bank" and math.dist(t[1:3], ort[1:]) < 0.1)
                vor = math.sin(math.radians(dreh)), -math.cos(math.radians(dreh))
                punkt = ort[1] + 0.6 * vor[0], ort[2] + 0.6 * vor[1]
                genau, yaw = [round(punkt[0] * 100), round(-punkt[1] * 100), 0], (90 - dreh) % 360
            else:
                punkt = ort[:2]
            k = self.naechster(punkt)
            if len(ort) == 4 and not isinstance(ort, str):
                yaw = round(math.degrees(math.atan2(-(ort[3] - k[1] * RASTER), ort[2] - k[0] * RASTER)) % 360)
            ziele.append((k, genau, yaw))
        aus = []
        for i, (was, _, von, bis, *mehr) in enumerate(aufgaben):
            k, genau, yaw = ziele[i]
            weg = [self.welt(q) for q in self.strecke(ziele[i - 1][0], k)[1:]] + ([genau] if genau else [])
            aus.append(tut(was, von, bis, path=weg or None, yaw=yaw, **(mehr[0] if mehr else {})))
        return ziele[-1][1] or self.welt(ziele[-1][0]), aus


def look(koerper, kopf, haar, haarfarbe, haut, tracht, bart="bart_keiner"):
    return {"body": "koerper_" + koerper, "face": "kopf_" + kopf, "hair": "haar_" + haar, "beard": bart, "hair_color": haarfarbe, "skin_color": haut, "outfit": [{"slot": "oberkoerper", "item": "kost_" + tracht}]}


def person(id_, name, rolle, stimme, ablauf, aussehen, **mehr):
    loc, routine = ablauf
    return {k: v for k, v in {"id": id_, "name": name, "role": rolle, "voice": stimme, "loc": loc, "yaw": 0, "routine": routine, **mehr, "look": aussehen}.items() if v}


NACHTS, TAGS = {"time": "night"}, {"time": "day"}
mit = lambda wer, szene=None, **mehr: {"with": wer, "scene": szene, **mehr}

# Arbeit am Stand: (was, von, bis, Drehung zum Stand; 180 = zum Regal dahinter)
HAENDLER = {
    "Hedda": [("Kneten", 12, 20, 0), ("Auslegen", 8, 12, 0), ("Wischen", 6, 9, 0), ("Einraeumen", 8, 12, 180)],
    "Obsthaendler": [("Auslegen", 10, 16, 0), ("Winken", 4, 6, 0), ("Einraeumen", 8, 12, 180), ("Dehnen", 4, 6, 0)],
    "Schneiderin": [("Naehen", 14, 22, 0), ("Auslegen", 7, 10, 0), ("Schneiden", 8, 12, 0), ("Gruebeln", 5, 8, 20)],
    "Ambros": [("Haemmern", 12, 20, 0), ("Gruebeln", 5, 8, 0), ("Haemmern", 8, 14, 0), ("Wischen", 6, 9, 0)],
    "Barbier": [("Schneiden", 12, 18, 0), ("Fegen", 9, 14, 40), ("Verschraenkt", 6, 9, 0), ("Winken", 4, 6, 0)],
    "Pippa": [("Ruehren", 12, 18, 0), ("Auslegen", 8, 12, 0), ("Winken", 4, 6, 0), ("Einraeumen", 8, 12, 180)],
    "Orlo": [("Schuetteln", 10, 16, 0), ("Ruehren", 10, 15, 0), ("Schreiben", 7, 11, 0), ("Staunen", 4, 6, 0)],
    "Theres": [("Eingiessen", 9, 14, 0), ("Wischen", 7, 11, 0), ("Einraeumen", 8, 12, 180), ("Zuhoeren", 5, 8, 0)],
    "Gundo": [("Auslegen", 9, 14, 0), ("Wischen", 8, 12, 0), ("Lachen", 4, 6, 0), ("Einraeumen", 8, 12, 180)],
    "Jorin": [("Schnitzen", 12, 20, 0), ("Auslegen", 8, 12, 0), ("Staunen", 4, 6, 0), ("Haemmern", 7, 10, 0)],
}


def main():
    w = Wegsuche()
    m101 = json.loads((WURZEL / "Content/Data/World/Missionen/M101.json").read_text(encoding="utf-8"))
    eltern = {n["id"]: n["look"] for n in m101["npcs"] if n["id"] in ("Hanne", "Jost")}
    dorf = [
        # Seit dem Überfall wohnen sie hier (D_M101_Wald)
        person("Hanne", T("Hanne Brook", "Hanne Brook"), "", "", w.ablauf(
            ("Schoepfen", (1.5, 1.5, 0, 0), 10, 14), ("Giessen", (8, 11, 9, 12.6), 12, 18), ("Reden", (6, 9.5), 14, 20, mit("Jost", "sz_zugluft")),
            ("Auslegen", (9.5, 6.5, 10.6, 7.6), 8, 12), ("Zuhause", "Gasse Nord 1", 0, 0, NACHTS)), eltern["Hanne"], walk_speed=125),
        person("Jost", T("Jost Brook", "Jost Brook"), "", "", w.ablauf(
            ("Haemmern", (16.6, -9.5, 16.6, -11), 14, 20), ("Dehnen", (17, -7, 18.4, -8), 5, 8), ("Zuhoeren", (5, 9), 14, 20, mit("Hanne")),
            ("Sitzen", ("Bank", 18.6, 8.2), 20, 30), ("Zuhause", "Gasse Nord 1", 0, 0, NACHTS)), eltern["Jost"], walk_speed=130),
        person("Marta", T("Marta", "Marta"), "buerger", "f", w.ablauf(
            ("Reden", (-8.8, 10, -7, 10), 14, 20, mit("Hedda", "sz_brot")), ("Auslegen", (-10, 5.6, -11.5, 6.6), 8, 12), ("Sitzen", ("Bank", -28.0, 3.4), 18, 28),
            ("Fegen", (-15, 12, -15.4, 14), 14, 22, TAGS), ("Zuhause", "Haus Nordwest", 0, 0, NACHTS)), look("mittel", "13", "zopf", "4A2E1E", "D8AE92", "hanne"), walk_speed=140),
        person("Wilm", T("Wilm", "Wilm"), "buerger", "m", w.ablauf(
            ("Sitzen", ("Bank", -25.4, 55.4), 24, 36), ("Reden", (-36, 52), 14, 20, mit("Rurik", "sz_wache")), ("Lesen", (-37.5, 54.5, -38.4, 56.5), 10, 16),
            ("Zuhause", "Laternengasse 3", 0, 0, NACHTS)), look("kraeftig", "14", "kurz", "8A8680", "C99C7C", "faehrmann", "bart_voll_kurz"), walk_speed=115),
        person("Selma", T("Selma", "Selma"), "buerger", "f", w.ablauf(
            ("Reden", (-1.5, -8.6, -0.3, -9.6), 14, 20, mit("Schneiderin", "sz_saum")), ("Anheften", (4.6, 10.4, 4.6, 11.6), 8, 12), ("Gruebeln", (45.5, 16, 43.5, 17.7), 7, 11),
            ("Giessen", (46.5, 42, 48.5, 44), 12, 18, TAGS), ("Zuhause", "Glimmgasse 9", 0, 0, NACHTS)), look("schmal", "16", "lang_glatt", "2A1E16", "9A6A48", "frieda"), walk_speed=150),
        person("Ture", T("Ture", "Ture"), "buerger", "m", w.ablauf(
            ("Reden", (10.8, -5.6, 12.4, -7.5), 14, 20, mit("Ambros", "sz_hammer")), ("Dehnen", (3, -8.5, 5.6, -9.6), 5, 8), ("Haemmern", (-10, -22, -10, -20), 14, 22, TAGS),
            ("Schnitzen", (-8, -36, -6, -38), 12, 18), ("Zuhause", "Gasse Sued 3", 0, 0, NACHTS)), look("mittel", "15", "rasiert_seite", "B0623A", "E2BEA6", "jorin", "bart_dreitage"), walk_speed=150),
        # Die beiden Kinder laufen dieselbe Runde und warten aufeinander
        person("Toni", T("Toni", "Toni"), "kind", "kind", w.ablauf(
            ("Haschen", (-6, 6), 6, 10, mit("Mieke", "sz_fangen")), ("Huepfen", (6, 7), 5, 8, mit("Mieke")), ("Staunen", (14, 2), 5, 8), ("Lachen", (4, -7), 5, 8, mit("Mieke")),
            ("Haschen", (-12, -2), 6, 9, mit("Mieke")), ("Zuhause", "Waisenhaus Zum Warmen Ofen", 0, 0, NACHTS)), look("schmal", "05", "kurz_wirr", "6A4A2C", "E0B898", "lio"), walk_speed=300, height=0.7),
        person("Mieke", T("Mieke", "Mieke"), "kind", "kind", w.ablauf(
            ("Huepfen", (-5, 7.5), 6, 10, mit("Toni")), ("Lachen", (7.5, 7), 5, 8, mit("Toni")), ("Haschen", (13, 3.5), 5, 8), ("Huepfen", (5, -6), 5, 8, mit("Toni")),
            ("Staunen", (-11, -3.5), 6, 9, mit("Toni")), ("Zuhause", "Waisenhaus Zum Warmen Ofen", 0, 0, NACHTS)), look("schmal", "04", "zwei_zoepfe", "D8B070", "EBCDB8", "fritzi"), walk_speed=290, height=0.66),
        person("Rurik", T("Wächter Rurik", "Guard Rurik"), "wache", "m", w.ablauf(
            ("Spaehen", (-24, 2, -40, 2), 8, 12, TAGS), ("Laterne", (-24, 1, -40, 1), 8, 12, NACHTS), ("Verschraenkt", (-50, 3, -40, 2), 9, 14, TAGS), ("Laterne", (-54, 20, -54, 40), 8, 12, NACHTS),
            ("Zuhoeren", (-37.5, 51), 14, 20, mit("Wilm", time="day")), ("Spaehen", (2, 52, 2, 30), 8, 12, TAGS), ("Laterne", (2, 50, 2, 30), 8, 12, NACHTS)),
            look("kraeftig", "09", "kahl", "3A2A22", "B08A62", "gundo", "bart_schnurr"), walk_speed=130),
        person("Nele", T("Nele", "Nele"), "schueler", "f", w.ablauf(
            ("Reden", (-22.5, 54, -24, 55.5), 14, 20, mit("Pippa", "sz_zucker")), ("Sitzen_Lesen", ("Bank", -10.4, 49.0), 24, 34), ("Zauber_Ueben", (6, 44, 6, 30), 10, 16),
            ("Staunen", (0, 57, 0, 58.6), 6, 9), ("Zuhause", "Gasse Nord 2", 0, 0, NACHTS)), look("schmal", "02", "schulter", "8A3A1C", "E8C6AE", "schuelerrot"), walk_speed=170),
    ]

    # Hof (cm, Brunnen in der Mitte, Beete bei |x| 620–3000 und |y| 420–2000, Laternen auf y ±330)
    def hof_ablauf(*aufgaben):
        """(was, Wegpunkte, Blick, von, bis, Zusatz)"""
        aus = [tut(was, von, bis, path=[[x, y, 0] for x, y in weg], yaw=yaw, **(mehr[0] if mehr else {})) for was, weg, yaw, von, bis, *mehr in aufgaben]
        return aus[-1]["path"][-1], aus
    hof = [
        person("Tilda", T("Tilda", "Tilda"), "schueler", "f", hof_ablauf(
            ("Zauber_Ueben", [(1500, 170)], 180, 12, 18), ("Reden", [(700, 200), (470, 350)], None, 14, 20, mit("Bo", "sz_pruefung")), ("Lesen", [(700, -170), (1500, -170)], 0, 12, 18),
            ("Zuhause", [(3300, -170), (3300, 170)], None, 0, 0, NACHTS)), look("mittel", "13", "locken_lang", "5B3A22", "B07A52", "schuelergruen"), walk_speed=160),
        person("Bo", T("Bo", "Bo"), "schueler", "m", hof_ablauf(
            ("Zuhoeren", [(300, 1300), (330, 520)], None, 14, 20, mit("Tilda")), ("Gruebeln", [(300, 1300)], 90, 7, 11), ("Zuhoeren", [(300, 2330)], None, 14, 20, mit("Kolb", "sz_laub")),
            ("Zauber_Ueben", [(-300, 2330), (-300, 1300)], 270, 12, 18), ("Zuhause", [(-300, 2400)], None, 0, 0, NACHTS)), look("kraeftig", "15", "kurz_wirr", "D8B070", "E8C6AE", "schuelergrau"), walk_speed=150),
        person("Ferun", T("Ferun", "Ferun"), "schueler", "f", hof_ablauf(
            ("Lesen", [(-1600, -170)], 180, 10, 16), ("Reden", [(-700, -200), (-470, -350)], None, 14, 20, mit("Janko", "sz_wette")), ("Staunen", [(-700, 170), (-1600, 170)], 45, 7, 10),
            ("Zuhause", [(-3300, 170), (-3300, -170)], None, 0, 0, NACHTS)), look("schmal", "16", "afro", "1C1412", "7A4E34", "schuelerblau"), walk_speed=175),
        person("Janko", T("Janko", "Janko"), "schueler", "m", hof_ablauf(
            ("Zuhoeren", [(-300, -1300), (-330, -520)], None, 14, 20, mit("Ferun")), ("Zauber_Ueben", [(-300, -1300)], 270, 12, 18), ("Schreiben", [(-300, -2330), (300, -2330)], 90, 10, 15),
            ("Dehnen", [(300, -1300)], 90, 5, 8), ("Zuhause", [(300, -2400)], None, 0, 0, NACHTS)), look("schmal", "14", "seitenscheitel", "2A1E16", "C89A74", "schuelerrot"), walk_speed=145),
        person("Kolb", T("Hausmeister Kolb", "Caretaker Kolb"), "hausmeister", "m", hof_ablauf(
            ("Fegen", [(-2200, 2450)], 0, 16, 24), ("Fegen", [(-900, 2450)], 90, 14, 22, TAGS), ("Laterne", [(-300, 2450)], 270, 8, 12, NACHTS), ("Reden", [(130, 2450)], None, 14, 20, mit("Bo", time="day")),
            ("Giessen", [(1100, 2450)], 270, 12, 18, TAGS), ("Dehnen", [(2200, 2450)], 180, 6, 9)), look("mittel", "10", "kahl", "8A8680", "D0A88C", "konrad", "bart_schnurr"), walk_speed=115),
    ]
    d = json.loads(LAEDEN.read_text(encoding="utf-8"))
    for karte, leute in (("L_Kesselbrunn", dorf), ("L_Benchmark_Hof", hof)):
        ort = d["places"][karte]
        laden = [p for p in ort.get("people", []) if p.get("shop")]
        for p in laden:
            p["routine"] = [tut(was, von, bis, yaw=(p["yaw"] + dreh) % 360) for was, von, bis, dreh in HAENDLER[p["id"]]]
        d["places"][karte] = {"people": laden + leute, **{k: v for k, v in ort.items() if k != "people"}}
    text = re.sub(r"\[\s+(-?[\d.]+),\s+(-?[\d.]+),\s+(-?[\d.]+)\s+\]", r"[\1, \2, \3]", json.dumps(d, ensure_ascii=False, indent=1))   # Orte auf eine Zeile
    LAEDEN.write_text(text + "\n", encoding="utf-8", newline="\n")
    print("Laeden.json:", len(dorf), "Bewohner,", len(hof), "Leute im Hof")


if __name__ == "__main__":
    main()
