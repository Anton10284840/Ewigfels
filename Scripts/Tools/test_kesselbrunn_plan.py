"""Prüft den Dorfplan von Kesselbrunn: python Scripts/Tools/test_kesselbrunn_plan.py"""
import json
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Python"))
import kesselbrunn_plan as kp  # noqa: E402

GROSS = {"Stand_Obst": 1.6, "Stand_Brot": 1.6, "Stand_Quarz": 1.6, "Stand_Stoff": 1.6, "Brunnen": 3.1, "Handkarren": 1.2, "Podest": 1.3,
         "Topf": 0.7, "Topf_Gross": 1.4}


def trennt(P, Q):
    """Zwei konvexe Vierecke: gibt es eine trennende Achse?"""
    for A in (P, Q):
        for (x0, y0), (x1, y1) in zip(A, A[1:] + A[:1]):
            nx, ny = y1 - y0, x0 - x1
            p, q = [x * nx + y * ny for x, y in P], [x * nx + y * ny for x, y in Q]
            if max(p) <= min(q) or max(q) <= min(p):
                return True
    return False


class PlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = kp.Plan()
        cls.t = cls.p.teile_fest()

    def test_haeuser_ueberlappen_nicht(self):
        H = self.p.cfg["haeuser"]
        for i, a in enumerate(H):
            for b in H[i + 1:]:
                self.assertTrue(trennt(self.p.ecken(a), self.p.ecken(b)), "%s / %s" % (a["name"], b["name"]))

    def test_gassen_sind_frei(self):
        """Vom Marktplatz führt jede Gasse mindestens 2,4 m breit bis zum Waldweg."""
        for w in self.p.cfg["wege"]:
            o, n = w["punkte"][0]
            ziel = (20.0 if o > 20 else -20.0 if o < -20 else o, 16.0 if n > 16 else -16.0 if n < -16 else n)
            for k in range(41):
                x, y = o + (ziel[0] - o) * k / 40, n + (ziel[1] - n) * k / 40
                for a in range(8):
                    self.assertFalse(self.p.im_haus(x + 1.2 * math.cos(a * math.pi / 4), y + 1.2 * math.sin(a * math.pi / 4), 0.0), "%s bei %.1f/%.1f" % (w["name"], x, y))

    def test_girlanden_fliegen_frei(self):
        """Kein Stück streift zu irgendeiner Zeit ein Haus (Vorsprung oben eingerechnet) oder die Köpfe der Leute."""
        for k, (_, (o, n, z), ende, radius, anzahl, phase) in enumerate(self.p.girlanden()):
            schlimm = set()
            for t in range(0, 60, 3):
                for i in range(anzahl):
                    x, y, h, *_ = self.p.girlande_ort(ende, radius, anzahl, i, phase + t)
                    self.assertGreater(z + h, 3.0, "Girlande %d zu tief" % k)
                    schlimm |= {a["name"] for a in self.p.cfg["haeuser"] if not trennt(self.p.ecken(a, 0.5), [(o + x - .2, n + y - .2), (o + x + .2, n + y - .2), (o + x + .2, n + y + .2), (o + x - .2, n + y + .2)])}
            with self.subTest(girlande=k):
                self.assertFalse(schlimm)

    def test_kameras_stehen_frei(self):
        """Kein Haus und kein Baum direkt vor oder um eine Kamera auf Augenhöhe."""
        for c in self.p.cfg["kameras"]:
            if c["z"] < 5:
                a = math.radians(c["dreh"])
                with self.subTest(kamera=c["name"]):
                    self.assertFalse(self.p.im_haus(c["o"], c["n"], 0.3))
                    for t, o, n, *_ in self.t:
                        if "aum" in t:
                            v = (o - c["o"]) * math.cos(a) + (n - c["n"]) * math.sin(a)
                            q = abs((n - c["n"]) * math.cos(a) - (o - c["o"]) * math.sin(a))
                            self.assertFalse(-1 < v < 7 and q < 2.5, "%s bei %.1f/%.1f" % (t, o, n))

    def test_start_und_requisiten_stehen_frei(self):
        s = self.p.cfg["start"]
        self.assertFalse(self.p.im_haus(s["o"], s["n"], 1.0))
        dinge = [(t, o, n, GROSS[t]) for t, o, n, *_ in self.t if t in GROSS]
        for t, o, n, r in dinge:
            self.assertFalse(self.p.im_haus(o, n, r * 0.7), "%s %.1f/%.1f steckt im Haus" % (t, o, n))
            self.assertGreater(math.dist((s["o"], s["n"]), (o, n)), r + 1.0)
        for i, a in enumerate(dinge):
            for b in dinge[i + 1:]:
                self.assertGreater(math.dist(a[1:3], b[1:3]), (a[3] + b[3]) * 0.8, "%s / %s" % (a[0], b[0]))

    def test_tueren_sind_nicht_zugestellt(self):
        for h in self.p.cfg["haeuser"]:
            m = self.p.cfg["haustypen"][h["typ"]]
            f = m["w"] / len(m["stock"][0][1])
            for i, z in enumerate(m["stock"][0][1]):
                if z in "TB":
                    x, y = self.p.ort(h, -m["w"] / 2 + f * (i + 0.5), -1.0)
                    for t, o, n, *_, g in self.t:
                        if (g in ("Requisiten", "Laternen") or t == "Besen") and t not in ("Wandlaterne", "Gully") and not t.startswith("Wimpel"):
                            self.assertGreater(math.dist((x, y), (o, n)), 0.75, "%s vor der Tür von %s" % (t, h["name"]))

    def test_laeden_haben_ware_und_schild(self):
        """Jedes Schaufenster hat eine Ware, jeder Laden ein Schild; schwebende Laternen bleiben über Kopfhöhe und außerhalb der Häuser."""
        for h in self.p.cfg["haeuser"]:
            if "V" in self.p.cfg["haustypen"][h["typ"]]["stock"][0][1]:
                self.assertTrue(h.get("ware") and h.get("schild"), h["name"])
        self.assertGreaterEqual(sum(1 for h in self.p.cfg["haeuser"] if h.get("schild")), 30)
        for t, o, n, z, *_ in self.t:
            if t.startswith("Lampion_"):
                self.assertGreater(z, 3.5)
                self.assertFalse(self.p.im_haus(o, n, 0.3), "%s %.1f/%.1f" % (t, o, n))

    def test_haendler_stehen_frei(self):
        """Die Leute aus Laeden.json stehen nicht in einer Wand oder einem Kessel."""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Content", "Data", "World", "Laeden.json"), encoding="utf-8") as f:
            leute = json.load(f)["places"]["L_Kesselbrunn"]["people"]
        for m in leute:
            o, n = m["loc"][0] / 100, -m["loc"][1] / 100
            self.assertFalse(self.p.im_haus(o, n, 0.2), m["id"])
            for t, x, y, *_ in self.t:
                if t in ("Topf", "Topf_Gross", "Akad_Laterne", "Kuebel", "Gassenbogen"):
                    self.assertGreater(math.dist((o, n), (x, y)), 0.7, "%s / %s" % (m["id"], t))

    def test_plan_ist_wiederholbar(self):
        self.assertEqual(self.t, self.p.teile_fest())

    def test_pflaster_liegt_ueber_dem_gelaende(self):
        for i, j in self.p.kacheln():
            for a in range(5):
                for b in range(5):
                    self.assertLess(self.p.hoehe(i * 4 + a, j * 4 + b), -0.02)


if __name__ == "__main__":
    unittest.main()
