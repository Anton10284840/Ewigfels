"""Prüft die Pläne der drei Wälder: python Scripts/Tools/test_wald_plan.py"""
import json
import math
import os
import re
import sys
import unittest

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "..", "Python"))
import wald_plan as wp  # noqa: E402

DICK = {"Raunbaum": 2.2, "Birke": 0.6, "Buche": 0.6, "Dornbaum": 0.9, "Kahlfichte": 0.5, "Schaukelbaum": 1.6, "Fels_A": 1.3, "Fels_B": 0.7, "Fels_C": 2.3, "Runenstein": 0.6,
        "Leuchtpilz_Riese": 1.2, "Fliegenpilz_B": 0.6, "Totholz": 2.6, "Wichtelhaus": 1.6, "Mondquell": 1.9, "Busch": 0.8}   # Radius um die Mitte, der im Weg steht


class WaldTest(unittest.TestCase):
    def waelder(self):
        for name in wp.lade()["waelder"]:
            w = wp.Wald(name)
            yield name, w, w.teile()

    def test_immer_gleich(self):
        for name, w, t in self.waelder():
            self.assertEqual(t, w.teile(), name)

    def test_weg_frei(self):
        """1,3 m links und rechts der Wegmitte bleiben leer (Lio, Gegner, Spieler)."""
        for name, w, t in self.waelder():
            for teil, x, y, _, _, s, gruppe in t:
                r = next((r for k, r in DICK.items() if teil.startswith(k)), None)
                if r and gruppe not in ("Abschluss", "Eingang"):   # schließen den Weg an beiden Enden
                    ab = min(math.hypot(x - u / 4, y - w.weg_y(u / 4)) for u in range(int(x * 4) - 24, int(x * 4) + 25))
                    with self.subTest(wald=name, teil=teil, x=round(x, 1), y=round(y, 1)):
                        self.assertGreater(ab - r * s, 1.3)

    def test_mission_m101_frei(self):
        """Laternen, Gegner und Lios Weg der ersten Mission stehen nicht in neuen Bäumen oder Steinen."""
        with open(os.path.join(wp.ORDNER, "Missionen", "M101.json"), encoding="utf-8") as f:
            m = json.load(f)
        orte = [p["spots"][0] for p in m["props"] if p["id"].startswith("Pfad")] + [e["loc"] for e in m["enemies"]] + [q for n in m["npcs"] if "s4_tor" in n["stages"] for q in n.get("path", [])]
        self.assertGreater(len(orte), 8)
        for teil, x, y, _, _, s, _ in wp.Wald("Magisch").teile():
            r = next((r for k, r in DICK.items() if teil.startswith(k)), None)
            for o in orte if r else []:
                self.assertGreater(math.hypot(x - o[0] / 100, y - o[1] / 100), r * s + 0.4, "%s auf %s" % (teil, o))

    def test_teile_und_stoffe_gibt_es(self):
        with open(os.path.join(HIER, "..", "Blender", "wald_bauteile.py"), encoding="utf-8") as f:
            code = f.read()
        gebaut = set(re.findall(r'"(\w+)": ', code.split("BAEUME = {")[1]))
        gebaut |= {"Laub_" + g for g in gebaut}
        for name, _, t in self.waelder():
            self.assertEqual({q[0] for q in t} - gebaut, set(), name)

    def test_weg_begehbar(self):
        """Steigung auf der Wegmitte höchstens 24 Grad (Bach: dort liegt die Brücke)."""
        for name, w, t in self.waelder():
            if not w.gelaende:
                continue
            bruecke = [q[1] for q in t if q[0] == "Bruecke"]
            for x in range(12, w.gelaende["lang"] - 12):
                if all(abs(x - b) > 5 for b in bruecke):
                    self.assertLess(abs(w.hoehe(x + 1, w.weg_y(x + 1)) - w.hoehe(x, w.weg_y(x))), 0.45, "%s bei %d" % (name, x))


if __name__ == "__main__":
    unittest.main()
