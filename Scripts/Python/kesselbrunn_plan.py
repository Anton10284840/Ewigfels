"""
Plan von Kesselbrunn: rechnet aus Content/Data/World/Kesselbrunn_Dorf.json aus, welches Teil wo steht.
Reines Python (kein unreal, kein bpy), damit Blender-Skript, Karten-Skript, Vorschau und Test denselben Plan benutzen.

Koordinaten hier in Metern: o = Osten, n = Norden, z = oben, dreh in Grad gegen den Uhrzeigersinn (0 = Front nach Süden).
In Unreal (cm, Y zeigt nach Süden): x = o * 100, y = -n * 100, yaw = -dreh.
"""
import json
import math
import os
import random

UEBERSTAND = 0.25   # so weit kragt jedes Fachwerkgeschoss vor
KLEIN = ("Dampf", "Akad_Laterne", "Kampf_Fass", "Kampf_Kiste")


# Was sich von selbst bewegt (AEwigfelsMagicProp): Anfang des Teilnamens -> Art, Weite (Grad oder cm), Tempo, Kreisradius in cm
BEWEGUNG = {
    "Schild_": ("Tanzen", 13.0, 1.0, 0.0), "Lampion_": ("Schweben", 22.0, 0.5, 14.0), "Loeffel": ("Ruehren", 5.0, 0.8, 0.0), "Besen": ("Fegen", 16.0, 1.0, 45.0),
    "Flugbuch_": ("Schweben", 16.0, 0.8, 35.0), "Papiervogel": ("Kreisen", 40.0, 0.35, 620.0), "Teespiel": ("Schweben", 7.0, 0.7, 0.0), "Windrad": ("Drehen", 0.0, 0.8, 0.0),
}


# Girlanden schweben Stück für Stück, ohne Schnur
MUSTER = {"wimpel": ("Girlande_Rot", "Girlande_Creme", "Girlande_Blau", "Girlande_Gold", "Girlande_Stern"),
          "licht": ("Girlande_LichtGold", "Girlande_LichtRot", "Girlande_LichtGold", "Girlande_LichtGruen", "Girlande_Stern", "Girlande_LichtBlau")}


def bewegung(teil):
    """(Art, Weite, Tempo, Radius) oder None für alles, was still steht."""
    return None if teil == "Windradstab" else next((b for k, b in BEWEGUNG.items() if teil.startswith(k)), None)


def lade(content_dir=None):
    d = content_dir or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Content")
    with open(os.path.join(d, "Data", "World", "Kesselbrunn_Dorf.json"), encoding="utf-8") as f:
        return json.load(f)


# ---------- Rauschen und Gelände ----------

def _h(i, j):
    k = (i * 374761393 + j * 668265263) & 0xFFFFFFFF
    k = ((k ^ (k >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((k ^ (k >> 16)) & 0xFFFF) / 65535.0


def rauschen(x, y):
    """Weiches Rauschen 0..1."""
    i, j = math.floor(x), math.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (_h(i, j) * (1 - u) + _h(i + 1, j) * u) * (1 - v) + (_h(i, j + 1) * (1 - u) + _h(i + 1, j + 1) * u) * v


def stufe(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def strecke(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(max(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9), 0), 1)
    return math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t)


class Plan:
    def __init__(self, cfg=None):
        self.cfg = cfg or lade()
        self.rng = random.Random(self.cfg["seed"])

    # --- Boden ---
    def q_von(self, o, n):
        """Abstand zur Dorfmitte: 1 = Dorfrand (Oval mit vollen Ecken), darüber beginnt der Hang."""
        k = self.cfg["kessel"]
        x, y = abs(o - k["mitte"][0]) / k["halb"][0], abs(n - k["mitte"][1]) / k["halb"][1]
        return (x ** 3 + y ** 3) ** (1 / 3)

    def punkt(self, q, winkel):
        """Umkehrung von q_von: Ort in Richtung winkel (Bogenmaß)."""
        k, c, s = self.cfg["kessel"], math.cos(winkel), math.sin(winkel)
        r = q / (abs(c) ** 3 + abs(s) ** 3) ** (1 / 3)
        return k["mitte"][0] + k["halb"][0] * r * c, k["mitte"][1] + k["halb"][1] * r * s

    def weg_abstand(self, o, n):
        return min(strecke((o, n), a, b) for w in self.cfg["wege"] for a, b in zip(w["punkte"][:-1], w["punkte"][1:]))

    def gepflastert(self, o, n, rand=0.0):
        return any(p["o"][0] - rand <= o <= p["o"][1] + rand and p["n"][0] - rand <= n <= p["n"][1] + rand for p in self.cfg["pflaster"])

    def hoehe(self, o, n):
        q = self.q_von(o, n)
        k = max(q - 1.02, 0.0)
        berg = 30.0 * stufe(0.0, 1.75, k) + 9.0 * k * (rauschen(o / 31, n / 31) - 0.35) + 2.2 * min(k * 3, 1) * (rauschen(o / 9 + 5, n / 9) - 0.5)
        if k > 0:   # Wege schneiden sich flacher in den Hang
            berg *= 0.38 + 0.62 * stufe(2.5, 17.0, self.weg_abstand(o, n))
        flach = 0.0 if self.gepflastert(o, n, 1.0) else 0.1 * rauschen(o / 5, n / 5) * stufe(0, 3, q * 3)
        return -0.05 + berg + flach

    # --- Häuser ---
    def masse(self, typ):
        """Breite und Tiefe am breitesten Stock."""
        s = self.cfg["haustypen"][typ]
        k = 2 * UEBERSTAND * (len(s["stock"]) - 1)
        return s["w"] + k, s["d"] + k

    def ort(self, haus, x, y):
        """Hauspunkt (x quer, y nach hinten, 0/0 = Mitte der Front) in Dorfkoordinaten."""
        a = math.radians(haus["dreh"])
        return haus["o"] + x * math.cos(a) - y * math.sin(a), haus["n"] + x * math.sin(a) + y * math.cos(a)

    def ecken(self, haus, zugabe=0.0):
        s = self.cfg["haustypen"][haus["typ"]]
        w, d = self.masse(haus["typ"])
        k = (d - s["d"]) / 2 + zugabe
        w = w / 2 + zugabe
        return [self.ort(haus, x, y) for x, y in ((-w, -k), (w, -k), (w, s["d"] + k), (-w, s["d"] + k))]

    def im_haus(self, o, n, zugabe=0.3):
        for h in self.cfg["haeuser"]:
            s = self.cfg["haustypen"][h["typ"]]
            a = math.radians(-h["dreh"])
            dx, dy = o - h["o"], n - h["n"]
            x, y = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
            if abs(x) < s["w"] / 2 + zugabe and -zugabe < y < s["d"] + zugabe:
                return True
        return False

    def first_hoehe(self, typ):
        s = self.cfg["haustypen"][typ]
        w, d = self.masse(typ)
        spann = w if s["first"] == "giebel" else d
        return sum(g[2] for g in s["stock"]) + 0.1 + spann / 2 * math.tan(math.radians(s["neigung"]))

    def kamin_hoehe(self, typ):
        """Oberkante des Schornsteins: über First, aber höchstens 2,3 m aus dem Dach."""
        s = self.cfg["haustypen"][typ]
        H = self.first_hoehe(typ)
        ab = abs(s["kamin"][0] if s["first"] == "giebel" else s["kamin"][1])
        return min(H + 0.85, H - ab * math.tan(math.radians(s["neigung"])) + 2.3)

    @staticmethod
    def first_hoehe_dach(s):
        """Höhe des Dachs über der Wandkrone."""
        k = 2 * UEBERSTAND * (len(s["stock"]) - 1)
        return ((s["w"] if s["first"] == "giebel" else s["d"]) + k) / 2 * math.tan(math.radians(s["neigung"]))

    def schief(self, s, x, y, z):
        """Hauspunkt (Mitte des Hauses = 0/0) nach dem Verziehen: s["schief"] = [Neigung quer, Neigung längs in m je 10 m Höhe, Drehung in Grad je 10 m], First hängt durch. Dazu "beule" (Wölbung, Anteil) und "knick" (Dachspitze zur Seite, m)."""
        if "schief" not in s:
            return x, y, z
        lx, ly, dreh = s["schief"]
        k = max(z, 0) / 10
        a = math.radians(dreh) * k
        bauch = k ** 1.4   # unten fast gerade, oben immer schiefer
        wand = sum(g[2] for g in s["stock"])
        dick = 1 + s.get("beule", 0) * math.sin(math.pi * min(max(z / wand, 0), 1))   # Stockwerke wölben sich wie ein Fass
        x, y = x * dick, y * dick
        if z > wand:
            quer = s["first"] == "giebel"
            q, t = (y / s["d"] if quer else x / s["w"]) * 2, (z - wand) / max(self.first_hoehe_dach(s), 1)
            z -= 0.32 * min((z - wand) / 3, 1) * max(1 - q * q, 0)
            if quer:   # Dachspitze knickt zur Seite wie ein alter Hut
                x += s.get("knick", 0) * t * t
            else:
                y += s.get("knick", 0) * t * t
        return x * math.cos(a) - y * math.sin(a) + lx * bauch, x * math.sin(a) + y * math.cos(a) + ly * bauch, z

    # --- Alle Teile ---
    def teile(self):
        """Liste aus (Teil, o, n, z, dreh, Größe, Gruppe). Teil beginnt mit / = fremder Asset-Pfad."""
        r, out = self.rng, []
        out.append(("Gelaende", 0, 0, 0, 0, 1.0, "Boden"))
        for h in self.cfg["haeuser"]:
            s = self.cfg["haustypen"][h["typ"]]
            out.append((("Haus_" + h["typ"]).replace("Haus_Haus_", "Haus_"), h["o"], h["n"], 0, h["dreh"], 1.0, "Haeuser"))
            vor = -UEBERSTAND * (len(s["stock"]) - 1)
            muster = s["stock"][0][1]
            feld = s["w"] / len(muster)
            tuer = [-s["w"] / 2 + feld * (i + 0.5) for i, m in enumerate(muster) if m in "TB"][-1]
            if h.get("schild"):   # hängt neben der Tür unter dem ersten Vorsprung, über Schaufenster-Erkern ein Stockwerk höher
                hoch = "V" in muster
                x, z, y = tuer + (feld * 0.5 if tuer < 0 else -feld * 0.5), s["stock"][0][2] + (0.8 if hoch else -0.55), -UEBERSTAND * hoch
                for t, dy in (("Ausleger", 0.0), ("Schild_" + h["schild"], -0.71)):
                    o, n = self.ort(h, x, y + dy)
                    out.append((t, o, n, z, h["dreh"], 1.0, "Schilder"))
            for i, m in enumerate(muster):   # Ware im Schaufenster
                if m == "V":
                    x, y = self.ort(h, -s["w"] / 2 + feld * (i + 0.5), 0.0)
                    out.append(("Ware_" + h["ware"], x, y, 0, h["dreh"], 1.0, "Laeden"))
            if "laube" not in s:
                x, y = self.ort(h, tuer + 1.0, 0.0)
                out.append(("Wandlaterne", x, y, 1.95, h["dreh"], 1.0, "Laternen"))
                x, y = self.ort(h, tuer, -0.28)
                if s["stock"][0][0] == "stein":
                    out.append(("Stufe", x, y, 0, h["dreh"], 1.0, "Haeuser"))
            kx, ky = s["kamin"]
            x, y, z = self.schief(s, kx, ky, self.kamin_hoehe(h["typ"]) + 0.3)
            x, y = self.ort(h, x, s["d"] / 2 + y)
            if r.random() < 0.7 or h.get("rauch"):
                out.append(("Dampf_" + h.get("rauch", "Rauch"), x, y, z, r.uniform(0, 180), r.uniform(0.8, 1.2), "Dampf"))
        self._pflaster(out)
        for t in self.cfg["teile"]:
            for p in t["orte"]:
                z = p[3] if len(p) > 3 else 0.0
                g = "Magie" if "bewegung" in t or bewegung(t["teil"]) else "Dampf" if t["teil"].startswith("Dampf") else ("Laternen" if "aterne" in t["teil"] else "Requisiten")
                out.append((t["teil"], p[0], p[1], z, p[2], p[4] if len(p) > 4 else 1.0, g))
        self._magie(out)
        self._gras(out)
        self._bewuchs(out)
        self._wald(out)
        return out

    def kacheln(self):
        k = set()
        for p in self.cfg["pflaster"]:
            for i in range(round(p["o"][0] / 4), round(p["o"][1] / 4)):
                for j in range(round(p["n"][0] / 4), round(p["n"][1] / 4)):
                    k.add((i, j))
        return sorted(k)

    def _pflaster(self, out):
        for i, j in self.kacheln():   # Kachel liegt mittig, darum einfach drehbar
            out.append(("Kopfstein_" + self.rng.choice("ABC"), i * 4 + 2, j * 4 + 2, 0, self.rng.randrange(4) * 90, 1.0, "Boden"))

    def _magie(self, out):
        """Schwebende Laternen über den Gassen, versetzt und in wechselnder Höhe; eigener Zufall."""
        r = random.Random(self.cfg["seed"] + 9)
        stoert = [(t[1], t[2]) for t in out if t[0] in ("Akad_Laterne", "Gassenbogen")]
        for z in self.cfg["schweben"]:
            (o0, n0), (o1, n1) = z["von"], z["nach"]
            l = math.dist((o0, n0), (o1, n1))
            for i in range(z["anzahl"]):
                for _ in range(8):   # Abstand zu Standlaternen und Bögen
                    k, seit = (i + r.uniform(0.25, 0.75)) / z["anzahl"], r.uniform(-1, 1) * z["breit"]
                    o, n = o0 + (o1 - o0) * k - (n1 - n0) / l * seit, n0 + (n1 - n0) * k + (o1 - o0) / l * seit
                    if all(math.dist((o, n), q) > 1.3 for q in stoert):
                        break
                out.append((r.choice(z["teile"]), o, n, r.uniform(*z["hoehe"]), r.uniform(0, 360), r.uniform(0.85, 1.35), "Magie"))

    # --- Fliegende Girlanden ---
    def girlanden(self):
        """Alle Girlanden: (Teile im Wechsel, Anfang (o, n, z), Ende relativ dazu, Kreisradius oder 0, Anzahl, Phase)."""
        out = []
        for i, g in enumerate(self.cfg["girlanden"]):
            r = g.get("radius", 0.0)
            ende = (0.0, 0.0, 0.0) if r else tuple(b - a for a, b in zip(g["von"], g["nach"]))
            l = 2 * math.pi * r if r else math.sqrt(sum(e * e for e in ende))
            out.append((MUSTER[g["art"]], tuple(g["von"]), ende, r, round(l / 0.62), i * 7.3))
        return out

    @staticmethod
    def girlande_ort(ende, radius, anzahl, i, t):
        """Lage des Stücks i zur Zeit t: (o, n, z, Richtung in Grad, Flattern in Grad), relativ zum Anfang. Gleiche Formel wie AEwigfelsMagicGarland::Place."""
        T = 2 * math.pi

        def punkt(u):
            welle, hub = math.sin(T * 1.4 * u - t * 0.9), math.sin(T * 1.9 * u - t * 1.3)
            if radius:
                a, r = T * u + t * 0.12, radius + 0.35 * math.sin(T * 3 * u - t * 0.9)
                return r * math.cos(a), r * math.sin(a), 0.4 * math.sin(T * 2 * u + t * 0.7)
            l = math.hypot(ende[0], ende[1])
            s = 0.55 * welle * min(1, 4 * u, 4 * (1 - u))
            return ende[0] * u - ende[1] / l * s, ende[1] * u + ende[0] / l * s, ende[2] * u + 0.38 * hub
        u = (i + 0.5) / anzahl
        p, q = punkt(u), punkt(u + 0.004)
        return p[0], p[1], p[2], math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), 24 * math.sin(t * 3.1 - i * 0.9)

    def _gras(self, out):
        """Rasen auf den freien Flächen im Dorf, dicht am Pflaster."""
        r = self.rng
        for i in range(-58, 58):
            for j in range(-42, 58):
                o, n = i * 1.6 + r.uniform(-0.6, 0.6), j * 1.6 + r.uniform(-0.6, 0.6)
                s = r.uniform(0.75, 1.15)
                if self.q_von(o, n) > 1.2 or self.im_haus(o, n, 0.8 * s) or self.weg_abstand(o, n) < 1.7 + s:
                    continue
                if any(self.gepflastert(o + 1.15 * s * math.cos(a), n + 1.15 * s * math.sin(a)) for a in (0, 0.785, 1.571, 2.356, 3.142, 3.927, 4.712, 5.498)):
                    continue
                if not self.gepflastert(o, n, 5.0) and rauschen(o / 6 + 3, n / 6) + r.uniform(-0.15, 0.15) < 0.42:
                    continue
                out.append(("Wiese_" + r.choice("AABC"), o, n, self.hoehe(o, n), r.uniform(0, 360), s, "Rasen"))

    def _bewuchs(self, out):
        """Gras in den Fugen am Mauerfuß, Efeu an ein paar Wänden, verwehtes Laub auf dem Pflaster."""
        r = self.rng
        for h in self.cfg["haeuser"]:
            s = self.cfg["haustypen"][h["typ"]]
            w, d = s["w"], s["d"]
            muster = s["stock"][0][1]
            for x0, y0, wand, l in ((0, 0, 0, w), (w / 2, d / 2, 90, d), (0, d, 180, w), (-w / 2, d / 2, 270, d)):
                n = int(l / 1.1)
                for i in range(n):
                    k = -l / 2 + l * (i + 0.5) / n
                    if wand == 0 and muster[min(int((k + w / 2) / w * len(muster)), len(muster) - 1)] in "TB":
                        continue
                    if r.random() < 0.5:
                        a = math.radians(wand)
                        x, y = x0 + k * math.cos(a) + 0.13 * math.sin(a), y0 + k * math.sin(a) - 0.13 * math.cos(a)
                        o, n_ = self.ort(h, x, y)
                        out.append(("Fugengras_" + r.choice("AB"), o, n_, max(self.hoehe(o, n_), -0.01) if not self.gepflastert(o, n_) else 0.0, h["dreh"] + wand, r.uniform(0.7, 1.1), "Rasen"))
        for haus, x, y, wand, teil, s in self.cfg["efeu"]:
            h = next(q for q in self.cfg["haeuser"] if q["name"] == haus)
            o, n = self.ort(h, x, y)
            out.append(("Akad_Efeu_" + teil, o, n, 0, h["dreh"] + wand, s, "Rasen"))
        r2 = random.Random(self.cfg["seed"] + 5)   # eigener Zufall: alles andere bleibt, wo es war
        for h in self.cfg["haeuser"]:   # Kletterpflanze an einer Ecke, Strauch und Blumen an der anderen
            halb, s = self.cfg["haustypen"][h["typ"]]["w"] / 2, r2.choice((-1, 1))
            o, n = self.ort(h, -s * (halb - 0.3), -0.03)
            out.append(("Akad_Efeu_%s_%s" % (r2.choice(("Rosen", "Rosen", "Wein")), "L" if s > 0 else "R"), o, n, 0, h["dreh"], r2.uniform(0.85, 1.05), "Rasen"))
            for teil, x, y, gr in ((r2.choice(("Hortensie", "Hortensie", "Busch")), halb - 0.45, -0.5, 0.75), ("Margerite", halb - 1.2, -0.35, 0.8), ("Glocken", halb - 0.1, -0.95, 0.7), ("Farn", -halb + 0.1, -0.4, 0.6)):
                o, n = self.ort(h, s * x, y)
                out.append(("Akad_Gras_" + teil, o, n, 0, r2.uniform(0, 360), gr * r2.uniform(0.85, 1.2), "Rasen"))
        zahl = 0
        while zahl < 70:
            p = r.choice(self.cfg["pflaster"])
            o, n = r.uniform(*p["o"]), r.uniform(*p["n"])
            if self.im_haus(o, n, 1.0) or math.hypot(o, n) < 4:
                continue
            out.append(("Akad_Laub_A", o, n, 0.0, r.uniform(0, 360), r.uniform(0.5, 1.0), "Rasen"))
            zahl += 1

    def _wald(self, out):
        w, r, belegt, gel = self.cfg["wald"], self.rng, [], self.cfg["kessel"]["gelaende"]
        for g in w["gruppen"]:
            arten, zahl, versuche = w["arten"][g["art"]], 0, 0
            ab = g.get("abstand", 0)
            while zahl < g["anzahl"] and versuche < g["anzahl"] * 60:
                versuche += 1
                a, q = r.uniform(0, 2 * math.pi), math.sqrt(r.uniform(g["q"][0] ** 2, g["q"][1] ** 2))
                o, n = self.punkt(q, a)
                if not (gel[0] + 4 < o < gel[1] - 4 and gel[2] + 4 < n < gel[3] - 4) or self.weg_abstand(o, n) < g["weg_frei"] or self.gepflastert(o, n, 1.2) or self.im_haus(o, n, 1.0):
                    continue
                if ab and any((o - x) ** 2 + (n - y) ** 2 < max(ab, c) ** 2 for x, y, c in belegt):
                    continue
                if ab:
                    belegt.append((o, n, ab if g["art"] == "baum" else 0))
                s = r.uniform(*g["groesse"])
                out.append((r.choice(arten), o, n, self.hoehe(o, n) - g.get("versenkt", 0) * s, r.uniform(0, 360),
                            ("meter", s) if g.get("meter") else s, "Wald/" + g["name"]))
                zahl += 1

    # --- Licht ---
    def lampen(self):
        """Orte (o, n, z) der Laternen mit Schatten: alle Standlaternen, Wandlaternen nur am Marktplatz."""
        out = []
        for t in self.teile_fest():
            if t[0] == "Akad_Laterne":
                out.append((t[1], t[2], 3.05))
            elif t[0] == "Wandlaterne" and self.am_markt(t):
                a = math.radians(t[4])
                out.append((t[1] + 0.45 * math.sin(a), t[2] - 0.45 * math.cos(a), t[3] + 0.2))
        return out

    @staticmethod
    def am_markt(t):
        return max(abs(t[1]), abs(t[2])) < 22

    def kleinlichter(self):
        """Zusatzlichter ohne Schatten (o, n, z, Radius in m): Wandlaternen der Gassen, Schaufenster und jeder vierte Lampion."""
        out, zahl = [], 0
        for t in self.teile_fest():
            if t[0].startswith("Lampion_"):
                zahl += 1
                if zahl % 4 == 1:
                    out.append((t[1], t[2], t[3] - 0.45, 5.0))
            elif t[0] == "Wandlaterne" and not self.am_markt(t):
                a = math.radians(t[4])
                out.append((t[1] + 0.45 * math.sin(a), t[2] - 0.45 * math.cos(a), t[3] + 0.2, 6.0))
            elif t[0].startswith("Ware_"):
                a = math.radians(t[4])
                out.append((t[1] + 0.35 * math.sin(a), t[2] - 0.35 * math.cos(a), 1.95, 2.8))
        return out

    def teile_fest(self):
        """Plan immer mit frischem Zufall: gleiche Liste bei jedem Aufruf."""
        self.rng = random.Random(self.cfg["seed"])
        return self.teile()

    def rand(self):
        """Unsichtbare Wand am Kesselrand: (o, n, dreh, Länge)."""
        out, zahl, q = [], 48, 1.9
        P = [self.punkt(q, 2 * math.pi * i / zahl) for i in range(zahl + 1)]
        for a, b in zip(P[:-1], P[1:]):
            out.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), math.dist(a, b) + 1.0))
        return out
