"""
Stellt die Bewohner von Kesselbrunn und die Leute im Akademie-Hof auf (Content/Data/World/Laeden.json, "people" ohne "shop").
Sie spazieren im Kreis und plaudern (Content/Data/World/Gerede.json). Die Wege in Kesselbrunn sucht der Dorfplan um Häuser und Kram herum.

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

    def runde(self, punkte):
        """Rundweg über die Punkte (Dorfkoordinaten in m) als Unreal-Orte."""
        ks = [self.naechster(p) for p in punkte]
        aus = []
        for a, b in zip(ks, ks[1:] + ks[:1]):
            aus += self.strecke(a, b)[:-1]
        return [[round(o * RASTER * 100), round(-n * RASTER * 100), 0] for o, n in aus]


def look(koerper, kopf, haar, haarfarbe, haut, tracht, bart="bart_keiner"):
    return {"body": "koerper_" + koerper, "face": "kopf_" + kopf, "hair": "haar_" + haar, "beard": bart, "hair_color": haarfarbe, "skin_color": haut, "outfit": [{"slot": "oberkoerper", "item": "kost_" + tracht}]}


def person(id_, name, rolle, stimme, weg, aussehen, yaw=0, **mehr):
    e = {"id": id_, "name": name, "role": rolle, "voice": stimme, "loc": weg[0], "yaw": yaw}
    if len(weg) > 1:
        e.update(path=weg, loop=True)
    return {k: v for k, v in {**e, **mehr, "look": aussehen}.items() if v}


def main():
    w = Wegsuche()
    steht = lambda o, n: [[round(q * RASTER * (100 if i == 0 else -100)) for i, q in enumerate(w.naechster((o, n)))] + [0]]
    m101 = json.loads((WURZEL / "Content/Data/World/Missionen/M101.json").read_text(encoding="utf-8"))
    eltern = {n["id"]: n["look"] for n in m101["npcs"] if n["id"] in ("Hanne", "Jost")}
    dorf = [
        # Seit dem Überfall wohnen sie hier (D_M101_Wald)
        person("Hanne", T("Hanne Brook", "Hanne Brook"), "", "", steht(8, 11), eltern["Hanne"], 200),
        person("Jost", T("Jost Brook", "Jost Brook"), "", "", w.runde([(10, 10), (18, 1), (8, 2)]), eltern["Jost"], walk_speed=130),
        person("Marta", T("Marta", "Marta"), "buerger", "f", w.runde([(-14, 6), (-30, 1), (-48, 1), (-30, -1), (-8, -6)]), look("mittel", "13", "zopf", "4A2E1E", "D8AE92", "hanne"), walk_speed=140),
        person("Wilm", T("Wilm", "Wilm"), "buerger", "m", w.runde([(-40, 52), (-12, 52), (20, 52), (-12, 50)]), look("kraeftig", "14", "kurz", "8A8680", "C99C7C", "faehrmann", "bart_voll_kurz"), walk_speed=115),
        person("Selma", T("Selma", "Selma"), "buerger", "f", w.runde([(24, -7), (40, -10), (45, 10), (45, 40), (45, 10)]), look("schmal", "16", "lang_glatt", "2A1E16", "9A6A48", "frieda"), walk_speed=150),
        person("Ture", T("Ture", "Ture"), "buerger", "m", w.runde([(-10, -20), (-10, -40), (-2, -8)]), look("mittel", "15", "rasiert_seite", "B0623A", "E2BEA6", "jorin", "bart_dreitage"), walk_speed=150),
        person("Toni", T("Toni", "Toni"), "kind", "kind", w.runde([(-6, 7), (6, 8), (14, -2), (4, -9), (-12, -2)]), look("schmal", "05", "kurz_wirr", "6A4A2C", "E0B898", "lio"), walk_speed=330, height=0.7),
        person("Mieke", T("Mieke", "Mieke"), "kind", "kind", w.runde([(6, 8), (14, -2), (4, -9), (-12, -2), (-6, 7)]), look("schmal", "04", "zwei_zoepfe", "D8B070", "EBCDB8", "fritzi"), walk_speed=300, height=0.66),
        person("Rurik", T("Wächter Rurik", "Guard Rurik"), "wache", "m", w.runde([(-24, 2), (-50, 3), (-54, 20), (-50, -1)]), look("kraeftig", "09", "kahl", "3A2A22", "B08A62", "gundo", "bart_schnurr"), walk_speed=120),
        person("Nele", T("Nele", "Nele"), "schueler", "f", w.runde([(6, 20), (6, 46), (0, 52), (6, 46)]), look("schmal", "02", "schulter", "8A3A1C", "E8C6AE", "schuelerrot"), walk_speed=170),
    ]
    # Hof (cm, Brunnen in der Mitte, Beete bei |x| 620–3000 und |y| 420–2000, Laternen auf y ±330)
    z = lambda *orte: [[x, y, 0] for x, y in orte]
    hof = [
        person("Tilda", T("Tilda", "Tilda"), "schueler", "f", z((1500, 170), (3300, 170), (3300, -170), (1500, -170)), look("mittel", "13", "locken_lang", "5B3A22", "B07A52", "schuelergruen"), walk_speed=160),
        person("Bo", T("Bo", "Bo"), "schueler", "m", z((300, 1300), (300, 2400), (-300, 2400), (-300, 1300)), look("kraeftig", "15", "kurz_wirr", "D8B070", "E8C6AE", "schuelergrau"), walk_speed=150),
        person("Ferun", T("Ferun", "Ferun"), "schueler", "f", z((-1600, -170), (-3300, -170), (-3300, 170), (-1600, 170)), look("schmal", "16", "afro", "1C1412", "7A4E34", "schuelerblau"), walk_speed=175),
        person("Janko", T("Janko", "Janko"), "schueler", "m", z((-300, -1300), (-300, -2400), (300, -2400), (300, -1300)), look("schmal", "14", "seitenscheitel", "2A1E16", "C89A74", "schuelerrot"), walk_speed=145),
        person("Kolb", T("Hausmeister Kolb", "Caretaker Kolb"), "hausmeister", "m", z((-2200, 2450), (2200, 2450)), look("mittel", "10", "kahl", "8A8680", "D0A88C", "konrad", "bart_schnurr"), walk_speed=105),
    ]
    d = json.loads(LAEDEN.read_text(encoding="utf-8"))
    for karte, leute in (("L_Kesselbrunn", dorf), ("L_Benchmark_Hof", hof)):
        ort = d["places"][karte]
        d["places"][karte] = {"people": [p for p in ort.get("people", []) if p.get("shop")] + leute, **{k: v for k, v in ort.items() if k != "people"}}
    text = re.sub(r"\[\s+(-?[\d.]+),\s+(-?[\d.]+),\s+(-?[\d.]+)\s+\]", r"[\1, \2, \3]", json.dumps(d, ensure_ascii=False, indent=1))   # Orte auf eine Zeile
    LAEDEN.write_text(text + "\n", encoding="utf-8", newline="\n")
    print("Laeden.json:", len(dorf), "Bewohner,", len(hof), "Leute im Hof")


if __name__ == "__main__":
    main()
