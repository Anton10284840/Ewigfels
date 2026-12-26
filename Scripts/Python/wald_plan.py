"""
Plan der drei Wälder (Content/Data/World/Waelder.json): Gelände, Weg und was wo steht. Ohne Unreal, ohne Blender,
damit Karte (build_waelder.py), Modelle (wald_bauteile.py) und Vorschau (wald_vorschau.py) dasselbe benutzen.
Maße in Metern, Achsen wie in Unreal: x entlang des Wegs, y nach rechts, z hoch, Drehung in Grad.
"""
import json
import math
import os
import random

ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Content", "Data", "World")


def lade():
    with open(os.path.join(ORDNER, "Waelder.json"), encoding="utf-8") as f:
        return json.load(f)


def glatt(a, b, x):
    x = min(max((x - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)


def _zufall(i, j, s):
    n = (i * 374761393 + j * 668265263 + s * 974634777) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def rauschen(x, y, s=0):
    """Weiches Rauschen von -1 bis 1."""
    i, j = math.floor(x), math.floor(y)
    u, v = glatt(0, 1, x - i), glatt(0, 1, y - j)
    a = _zufall(i, j, s) * (1 - u) + _zufall(i + 1, j, s) * u
    b = _zufall(i, j + 1, s) * (1 - u) + _zufall(i + 1, j + 1, s) * u
    return (a * (1 - v) + b * v) * 2 - 1


class Wald:
    """Ein Wald aus Waelder.json. hoehen = Inhalt von waldhoehe.json, wenn der Wald auf fremdem Gelände steht."""

    def __init__(self, name, hoehen=None):
        self.name, self.cfg = name, lade()["waelder"][name]
        self.weg, self.gelaende, self.hoehen = self.cfg["weg"], self.cfg.get("gelaende"), hoehen

    # --- Weg und Gelände ---
    def weg_y(self, x):
        w = self.weg
        return w["weit"] * math.sin((x - w["start"]) * w["biegung"]) + w.get("weit2", 0) * math.sin((x - w["start"]) * w["biegung"] * 2.3 + 1)

    def weg_yaw(self, x):
        return math.degrees(math.atan2(self.weg_y(x + 0.5) - self.weg_y(x - 0.5), 1.0))

    def bach_x(self, y):
        """Mitte des Bachs, der den Weg quert; None ohne Bach."""
        b = self.gelaende and self.gelaende.get("bach")
        return b["x"] + 3.0 * math.sin(y * 0.11) + 1.2 * math.sin(y * 0.31 + 2) if b else None

    def hoehe(self, x, y):
        if not self.gelaende:
            return self._fremd(x, y)
        g, ab = self.gelaende, abs(y - self.weg_y(x))
        neben = glatt(1.6, 9.0, ab)
        z = g["wellig"] * neben * (rauschen(x / 17, y / 17, 1) + 0.45 * rauschen(x / 7, y / 7, 2)) + 0.07 * rauschen(x / 1.6, y / 1.6, 3) * (0.35 + 0.65 * neben)
        rand = max(0.0, abs(y) - g["breit"] * 0.42) / 12
        enden = max(0.0, 9 - x) / 9 + max(0.0, x - (g["lang"] - 14)) / 14
        z += g["rand"] * (rand ** 1.5 + enden ** 1.6 * glatt(2.2, 6, ab))
        z += g.get("hohlweg", 0) * glatt(2.2, 7.5, ab)   # Weg liegt tiefer als der Wald
        if "bach" in g:
            d = abs(x - self.bach_x(y))
            z = z * glatt(1.2, 7, d) - g["bach"]["tief"] * (1 - glatt(0.7, 3.4, d))
        return z

    def _fremd(self, x, y):
        """Wie Bau.boden in build_akademie.py."""
        h = self.hoehen
        if not h or x < self.weg["start"]:
            return 0.0
        i, j = (x - self.weg["start"]) / h["schritt"], (y - h["y0"]) / h["schritt"]
        i, j = min(max(i, 0), h["nx"] - 1.001), min(max(j, 0), h["ny"] - 1.001)
        a, b = int(i), int(j)
        g = lambda p, q: h["h"][min(p, h["nx"] - 1) * h["ny"] + min(q, h["ny"] - 1)]
        u, v = i - a, j - b
        return (g(a, b) * (1 - v) + g(a, b + 1) * v) * (1 - u) + (g(a + 1, b) * (1 - v) + g(a + 1, b + 1) * v) * u

    # --- Was steht wo ---
    def teile(self):
        """Liste (Teil, x, y, z, Drehung, Größe, Gruppe); bei jedem Aufruf dieselbe."""
        self.rng, self.belegt, out = random.Random(self.cfg["seed"]), [], []
        for t in self.cfg["einzeln"]:
            x, quer, yaw, s, tief = t["ort"]
            y = 0.0 if t.get("fest") else self.weg_y(x) + quer   # fest = Teil liegt schon in Kartenmaßen
            if t.get("am_bach"):   # dort, wo der Weg den Bach kreuzt
                for _ in range(8):
                    x = self.bach_x(self.weg_y(x))
                y = self.weg_y(x)
                yaw += self.weg_yaw(x)
            if t.get("am_weg"):
                yaw += self.weg_yaw(x)
            z = t.get("hoch", 0.0) if t.get("fest") or t.get("am_bach") else self.hoehe(x, y) - tief
            for teil in t["teile"]:
                out.append((teil, x, y, z, yaw, s, "Einzeln"))
            if t.get("platz"):
                self.belegt.append((x, y, t["platz"]))
        for g in self.cfg["gruppen"]:
            self._gruppe(g, out)
        return out

    def _gruppe(self, g, out):
        """nah/fern = Abstand zur Wegmitte; inseln = in Gruppen wachsen; baum = hält andere Bäume fern."""
        r, (x0, x1), (nah, fern) = self.rng, g["x"], g["quer"]
        mitten = [(r.uniform(x0, x1), r.choice((-1, 1)) * r.uniform(nah, fern)) for _ in range(g.get("inseln", 0))]
        zahl = versuche = 0
        ab, fest = g.get("abstand", 0), g.get("baum", False)
        while zahl < g["anzahl"] and versuche < g["anzahl"] * 40:
            versuche += 1
            if mitten:
                mx, mq = r.choice(mitten)
                x, quer = r.gauss(mx, g.get("streu", 1.5)), r.gauss(mq, g.get("streu", 1.5))
            else:
                x, quer = r.uniform(x0, x1), r.choice((-1, 1)) * r.uniform(nah, fern)
            if not (x0 <= x <= x1 and nah <= abs(quer) <= fern):
                continue
            y = self.weg_y(x) + quer
            if self.gelaende and abs(y) > self.gelaende["breit"] / 2 - 1:
                continue
            bach = self.bach_x(y)
            if bach is not None and abs(x - bach) < g.get("bach_frei", 2.6):
                continue
            if any((x - a) ** 2 + (y - b) ** 2 < (max(c, ab) if fest else c * 0.32) ** 2 for a, b, c in self.belegt):
                continue
            if fest:
                self.belegt.append((x, y, ab))
            s = r.uniform(*g["groesse"])
            z, yaw = self.hoehe(x, y) - g.get("tief", 0.0) * s, r.uniform(0, 360)
            for teil in r.choice(g["teile"]):
                out.append((teil, x, y, z + g.get("hoch", 0.0), yaw, s, g["name"]))
            zahl += 1

    def lichter(self):
        """(x, y, z, Farbe, Lumen, Radius in m)"""
        return [(l["ort"][0], self.weg_y(l["ort"][0]) + l["ort"][1], self.hoehe(l["ort"][0], self.weg_y(l["ort"][0]) + l["ort"][1]) + l["ort"][2],
                 l["farbe"], l["lumen"], l["radius"]) for l in self.cfg["lichter"]]

    def kameras(self):
        """quer/hoch relativ zum Weg, dreh relativ zur x-Achse."""
        out = []
        for k in self.cfg["kameras"]:
            y = self.weg_y(k["x"]) + k["quer"]
            out.append(dict(k, y=y, z=self.hoehe(k["x"], y) + k["hoch"]))
        return out

    def grenzen(self):
        """Unsichtbare Wände um einen eigenen Wald: (x, y, Drehung, Länge)."""
        l, b = self.gelaende["lang"], self.gelaende["breit"] * 0.40
        return [(l / 2, -b, 0, l), (l / 2, b, 0, l), (2.5, 0, 90, 2 * b), (l - 4, 0, 90, 2 * b)]
