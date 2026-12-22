"""Köpfe, Frisuren, Bärte und Brauen der Spielfigur (Ids wie in Appearance.json).

    blender -b -P Scripts/Blender/figur_kopf.py -- [aus=<Ordner>] [nur=<id,id>] [bild]

Haare sind Karten (schmale Bänder) mit Strähnen-Textur T_Strähnen (R = Deckung, G = Helligkeit),
eine Kappe aus der Kopfhaut verdeckt die Lücken.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figur_kleidung as kl  # noqa: E402
from figur_basis import *  # noqa: F401,F403
from figur_kleidung import Schrank, stufe, vorschau  # noqa: E402

HMAT = ("Haar", "Kappe", "Stoff1", "Metall")
MITTE = np.array((0.0, 0.012, 1.602))


def einheit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def straehnen_textur(datei, saat=4):
    """Atlas mit 4 Strähnen nebeneinander, Wurzel oben."""
    r = np.random.default_rng(saat)
    B, H = 1024, 1024
    a = np.zeros((H, B)); g = np.zeros((H, B))
    y = np.linspace(0, 1, H)
    for k in range(4):
        x0 = k * 256
        for _ in range((62, 50, 40, 30)[k]):
            m = 128 + r.normal(0, 40 + 6 * k)
            sp = r.uniform(-22, 22)
            sch = r.uniform(4, 16) * np.sin(y * r.uniform(2, 7) + r.uniform(0, 6))
            ende = min(1.0, r.uniform(0.62, 1.05))
            b = r.uniform(1.3, 2.6) * np.clip((ende - y) / 0.25, 0, 1) ** 0.5
            hell = r.uniform(0.35, 1.0)
            xm = np.clip(m + (sp + sch) * y, 6, 250) + x0
            for d in range(-4, 5):
                xi = np.round(xm + d).astype(int)
                f = np.clip(b - np.abs(xm - xi) + 0.5, 0, 1)
                ok = (f > 0) & (y < ende)
                z = np.arange(H)[ok]
                ueber = f[ok] > a[z, xi[ok]] * 0.8
                g[z[ueber], xi[ok][ueber]] = hell
                a[z, xi[ok]] = np.maximum(a[z, xi[ok]], f[ok])
    bild = bpy.data.images.new("T_Haar", B, H, alpha=False)
    px = np.ones((H, B, 4))
    px[..., 0], px[..., 1], px[..., 2] = a, np.where(a > 0, g, 0.6), y[:, None]
    bild.pixels.foreach_set(px[::-1].ravel().astype(np.float32))
    bild.filepath_raw = str(datei)
    bild.file_format = "PNG"
    bild.save()


class Friseur:
    def __init__(self, F, S):
        self.F, self.S = F, S
        g = F.gesicht
        self.haut_nr = int(np.bincount(g.m).argmax())
        self.haut = g.nur(maske_t=g.m == self.haut_nr).verschweisst(1e-4)
        self.schaedel = self.haut.kopie().glaetten(12, 0.5)
        self.baum = Schrank._baum(plus(self.haut, F.mocap.nur(F.mocap.v[:, 2] < 1.45)))
        self.kleid = Schrank._baum(plus(S.K, S.hemd.kopie().aufblasen(0.02)))
        self.r = np.random.default_rng(7)

    # Haaransatz: > 0 = behaart (Meter-Abstand grob)
    def ansatz(self, p, hoch=0.0):
        w = np.arctan2(np.abs(p[:, 0]), -(p[:, 1] - 0.012))  # 0 vorn, pi hinten
        ecken = np.array([0, .35, .62, .85, 1.12, 1.35, 1.55, 1.85, 2.3, 2.8, 3.15])
        z = np.array([1.658, 1.660, 1.652, 1.628, 1.612, 1.588, 1.596, 1.590, 1.556, 1.536, 1.532])
        return p[:, 2] - (np.interp(w, ecken, z) + hoch)

    def kappe(self, hoch=0.0, dick=0.0025):
        x = self.schaedel.kopie()
        f = self.ansatz(x.v, hoch)
        ohr = (np.abs(x.v[:, 0]) > 0.074) & (x.v[:, 2] < 1.612) & (np.abs(x.v[:, 1] - 0.018) < 0.03)
        f[ohr] = -0.01
        f[x.v[:, 2] < 1.5] = -0.05
        x = x.ohne(-(f + 0.004))
        x = x.abstand(self.haut, 0.0008, 1)
        d = np.clip(self.ansatz(x.v, hoch) / 0.02, 0.0, 1) * dick
        x.v += x.normalen() * d[:, None]
        # UV: u = Ausblendung am Ansatz, v = frei
        s = np.clip(self.ansatz(x.v, hoch) / 0.018, 0, 1)
        w = np.arctan2(x.v[:, 0], -(x.v[:, 1] - 0.012))
        uv = np.stack([s, w * 4], -1)
        x.uv = uv[x.t]
        x.m[:] = 1
        return self.F.fest(x, head=1)

    def wurzeln(self, abstand, hoch=0.0, wo=None):
        """Gleichmäßig verteilte Punkte auf der behaarten Kopfhaut."""
        x = self.schaedel
        a, b, c = (x.v[x.t[:, i]] for i in range(3))
        fl = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        n = 30000
        i = self.r.choice(len(x.t), n, p=fl / fl.sum())
        q = self.r.random((n, 2))
        q[q.sum(1) > 1] = 1 - q[q.sum(1) > 1]
        p = a[i] + (b - a)[i] * q[:, :1] + (c - a)[i] * q[:, 1:]
        ok = (self.ansatz(p, hoch) > 0) & (p[:, 2] > 1.52)
        ok &= ~((np.abs(p[:, 0]) > 0.073) & (p[:, 2] < 1.61) & (np.abs(p[:, 1] - 0.018) < 0.03))
        if wo is not None:
            ok &= wo(p)
        p = p[ok]
        fertig, gitter = [], {}
        for k in p:
            z = tuple((k // abstand).astype(int))
            if all(np.linalg.norm(k - o) > abstand for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)
                   for o in gitter.get((z[0] + dx, z[1] + dy, z[2] + dz), ())):
                gitter.setdefault(z, []).append(k)
                fertig.append(k)
        fertig = np.array(fertig)
        return fertig[np.argsort(fertig[:, 2])]  # unten zuerst, obere Lagen liegen darüber

    def wachsen(self, p0, richtung, laenge, schritte=9, schwer=0.3, lage=0.004, wirr=0.0, ziel=None, zug=0.0, luft=None):
        """Führungskurven: Start in `richtung`, dann Schwerkraft, nie durch Kopf oder Kleidung."""
        n = len(p0)
        laenge = np.broadcast_to(np.asarray(laenge, float), (n,))
        d = einheit(richtung)
        aus = np.zeros((n, schritte + 1, 3))
        aus[:, 0] = p0
        lage = np.broadcast_to(np.asarray(lage, float), (n,))
        unten = np.array((0, 0, -1.0))
        for s in range(1, schritte + 1):
            q = s / schritte
            for i in range(n):
                v = d[i] + unten * schwer * (0.4 + q)
                if ziel is not None:
                    t = ziel[i] - aus[i, s - 1]
                    v = v * (1 - zug) + einheit(t) * zug * 1.5
                if wirr:
                    v = v + self.r.normal(0, wirr, 3)
                v = einheit(v)
                p = aus[i, s - 1] + v * laenge[i] / schritte
                h = lage[i] * min(1, q * 2.5) + 0.0015
                for baum, zus in ((self.baum, 0.0), (self.kleid, 0.006)):
                    if zus and p[2] > 1.47:
                        continue
                    o, nn, _, _ = baum.find_nearest(Vector(p), 0.12)
                    if o is not None:
                        k = (Vector(p) - o).dot(nn)
                        if k < h + zus:
                            p = p + np.array(nn) * (h + zus - k)
                d[i] = einheit(p - aus[i, s - 1])
                aus[i, s] = p
        return aus

    def karten(self, kurven, breite, locke=0.0, dreh=0.0, quer=2, spitz=0.55, sorte=None):
        """Bänder entlang der Kurven, liegen flach zum Kopf."""
        n, k = kurven.shape[:2]
        breite = np.broadcast_to(np.asarray(breite, float), (n,))
        q = np.linspace(0, 1, k)
        v, t, uv = [], [], []
        tang = einheit(np.gradient(kurven, axis=1))
        for i in range(n):
            c = kurven[i]
            nach = einheit(c - (MITTE + np.stack([np.zeros(k), np.zeros(k), np.clip(c[:, 2] - MITTE[2], -9, 0)], -1)))
            s = einheit(np.cross(tang[i], nach))
            o = einheit(np.cross(s, tang[i]))
            if locke:
                ph = self.r.uniform(0, 6.28)
                w = ph + dreh * q * (1 if self.r.random() > .5 else -1)
                amp = locke * np.clip(q * 3, 0, 1)[:, None]
                c = c + amp * (np.cos(w)[:, None] * s + (np.sin(w)[:, None] + 0.8) * o)
            kipp = self.r.uniform(-0.35, 0.35)
            s2 = s * math.cos(kipp) + o * math.sin(kipp)
            b = breite[i] * (1 - spitz * q ** 2)
            u0 = (self.r.integers(4) if sorte is None else sorte) * 0.25
            basis = len(v)
            for a in range(k):
                for j in range(quer + 1):
                    x = j / quer - 0.5
                    v.append(c[a] + s2[a] * x * b[a] - o[a] * (2 * x) ** 2 * b[a] * 0.18)
            for a in range(k - 1):
                for j in range(quer):
                    e = basis + a * (quer + 1) + j
                    f = e + quer + 1
                    t += [(e, f, f + 1), (e, f + 1, e + 1)]
                    ua, ub = u0 + 0.25 * j / quer, u0 + 0.25 * (j + 1) / quer
                    va, vb = 1 - q[a], 1 - q[a + 1]
                    uv += [((ua, va), (ua, vb), (ub, vb)), ((ua, va), (ub, vb), (ub, va))]
        x = Teil(v, t, np.zeros((len(v), 1)), np.zeros(len(t), int), uv)
        return self.gewicht(x)

    def gewicht(self, x):
        F = self.F
        F.fest(x, head=1)
        g = stufe(-x.v[:, 2], -1.50, -1.30) * 0.85
        x.w[:, F.nr["head"]] = 1 - g
        x.w[:, F.nr["spine_05"]] = g
        return x

    def zopf(self, pfad, radius, n=3, windung=None):
        """Geflochtener Zopf aus drei Strängen."""
        pfad = np.asarray(pfad, float)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pfad, axis=0), axis=1))]
        m = max(24, int(l[-1] / 0.004))
        u = np.linspace(0, l[-1], m)
        c = np.stack([np.interp(u, l, pfad[:, i]) for i in range(3)], -1)
        tang = einheit(np.gradient(c, axis=0))
        nach = einheit(c - (MITTE - (0, 0, 0.03)))
        s = einheit(np.cross(tang, nach))
        o = einheit(np.cross(s, tang))
        r = radius * np.interp(u / l[-1], [0, .08, .8, 1], [.8, 1, .85, .35])
        w = u / (radius * 3.4) * TAU_
        teile = []
        for k in range(3):
            a = w + k * TAU_ / 3
            p = c + (np.sin(a) * r * 0.75)[:, None] * s + (np.sin(2 * a) * r * 0.42)[:, None] * o
            y = schlauch(p, r * 0.62, 8, 0, oben=o)
            y.uv = np.zeros((len(y.t), 3, 2))
            ring = np.minimum(np.arange(len(y.v)) // 8, m - 1)
            sp = np.arange(len(y.v)) % 8
            y.uv[..., 0] = 0.06 + 0.11 * np.abs(sp / 4 - 1)[y.t]
            y.uv[..., 1] = 1 - 0.5 * ((ring / 40) % 1)[y.t]
            teile.append(y)
        return self.gewicht(plus(*teile))

    # --- Frisuren ---------------------------------------------------------------------------
    def _r(self, p, hoch=0.2, seite=0.0, hinten=0.6, raus=0.5):
        """Startrichtung: tangential nach hinten/unten gekämmt plus etwas nach außen."""
        nach = einheit(p - MITTE)
        w = np.zeros_like(p)
        w[:, 0] = seite
        w[:, 1] = hinten
        w[:, 2] = hoch
        w = w - (w * nach).sum(1, keepdims=True) * nach
        return einheit(w) + raus * nach

    def haar_kurz(self):
        p = self.wurzeln(0.0075)
        k = self.wachsen(p, self._r(p, -0.4, 0, 0.7, 0.35), 0.016, 4, 0.1, 0.0025, 0.05)
        return plus(self.kappe(dick=0.003), self.karten(k, 0.013))

    def haar_kurz_wirr(self):
        p = self.wurzeln(0.0058)
        oben = stufe(p[:, 2], 1.62, 1.67)
        n = len(p)
        ri = einheit(p - MITTE) * (0.45 + 0.35 * oben)[:, None] + self.r.normal(0, 0.42, (n, 3)) + np.array((0.25, -0.25, 0.2)) * oben[:, None] + np.array((0, .35, -.5)) * (1 - oben)[:, None]
        k = self.wachsen(p, ri, 0.026 + 0.040 * oben * self.r.uniform(.7, 1.25, n), 7, 0.28, 0.006 + 0.012 * oben, 0.12)
        return plus(self.kappe(dick=0.004), self.karten(k, 0.015, 0.002, 5))

    def haar_locken_kurz(self):
        p = self.wurzeln(0.0085)
        oben = stufe(p[:, 2], 1.60, 1.67)
        k = self.wachsen(p, einheit(p - MITTE) + self.r.normal(0, .3, p.shape), 0.035 + 0.045 * oben, 14, 0.35, 0.008 + 0.018 * oben, 0.10)
        return plus(self.kappe(dick=0.006), self.karten(k, 0.012, 0.0075, 15, spitz=.3))

    def haar_locken_lang(self):
        p = self.wurzeln(0.0095)
        n = len(p)
        k = self.wachsen(p, self._scheitel(p, 0.0, 0.7) + np.array((0, 1.0, 0)) * stufe(-p[:, 1], 0.03, 0.07)[:, None], 0.24 + 0.08 * self.r.random(n), 26, 0.55, 0.008 + 0.020 * self.r.random(n), 0.05)
        return plus(self.kappe(dick=0.006), self.karten(k, 0.017, 0.010, 26, spitz=.35))

    def haar_afro(self):
        p = self.wurzeln(0.0068)
        ri = einheit(p - MITTE + (0, 0, 0.03))
        k = self.wachsen(p, ri, 0.050 * self.r.uniform(.8, 1.12, len(p)), 12, 0.02, 0.0, 0.22)
        a = self.kappe(dick=0.030)
        return plus(a, self.karten(k, 0.015, 0.0055, 22, spitz=.1))

    def _scheitel(self, p, x0=0.0, raus=0.45, vor=-0.15):
        """Vom Scheitel zur Seite und nach unten."""
        s = np.sign(p[:, 0] - x0)
        w = np.stack([s * 1.0, np.where(p[:, 1] < -0.02, vor, 0.45), np.full(len(p), -0.25)], -1)
        nach = einheit(p - MITTE)
        w = w - (w * nach).sum(1, keepdims=True) * nach
        return einheit(w) + raus * nach

    def haar_schulter(self, l=0.17, x0=0.012, vor=-0.10):
        p = self.wurzeln(0.0072)
        n = len(p)
        # Pony-Bereich zur Seite, damit das Gesicht frei bleibt
        ri = self._scheitel(p, x0, 0.32, vor)
        vorn = stufe(-p[:, 1], 0.03, 0.07)
        ri[:, 0] += np.sign(p[:, 0] - x0) * 1.3 * vorn
        ri[:, 1] += 1.15 * vorn
        k = self.wachsen(p, ri, l * self.r.uniform(.86, 1.08, n) + 0.05 * stufe(p[:, 2], 1.6, 1.69), 18, 0.62, 0.005 + 0.013 * np.linspace(0, 1, n), 0.018)
        for _ in range(int(60 * l)):   # Knicke an Kragen und Kapuze ausziehen, Wurzel bleibt
            k[:, 3:-1] += 0.5 * ((k[:, 2:-2] + k[:, 4:]) / 2 - k[:, 3:-1])
        return plus(self.kappe(dick=0.004), self.karten(k, 0.021, 0.0012, 3, spitz=.4))

    def haar_lang_glatt(self):
        return self.haar_schulter(0.36, 0.0, -0.05)

    def haar_wild_lang(self):
        p = self.wurzeln(0.008)
        n = len(p)
        k = self.wachsen(p, self._r(p, 0.0, 0.1, 0.9, 0.35) + self.r.normal(0, .3, (n, 3)), 0.23 * self.r.uniform(.6, 1.2, n), 20, 0.75, 0.008 + 0.016 * self.r.random(n), 0.10)
        return plus(self.kappe(dick=0.006), self.karten(k, 0.020, 0.005, 7, spitz=.6))

    def haar_seitenscheitel(self, x0=0.030):
        p = self.wurzeln(0.0072)
        n = len(p)
        oben = stufe(p[:, 2], 1.61, 1.655)
        s = np.where(p[:, 0] > x0, 1.0, -1.0)
        w = np.stack([s * 1.0, np.where(p[:, 1] < -0.03, -0.05, 0.4), np.full(n, 0.35)], -1)
        nach = einheit(p - MITTE)
        w = einheit(w - (w * nach).sum(1, keepdims=True) * nach) + 0.40 * nach
        seite = self._r(p, -0.7, 0, 0.55, 0.15)
        k = self.wachsen(p, w * oben[:, None] + seite * (1 - oben)[:, None], 0.022 + 0.065 * oben, 10, 0.28, 0.003 + 0.012 * oben, 0.03)
        return plus(self.kappe(dick=0.004), self.karten(k, 0.019, 0.001, 3))

    def haar_rasiert_seite(self):
        kurz = self.kappe(dick=0.0015)
        p = self.wurzeln(0.0072, wo=lambda q: (q[:, 2] > 1.645) & (q[:, 0] < 0.045))
        n = len(p)
        w = np.stack([np.full(n, -1.0), np.full(n, -0.02), np.full(n, 0.2)], -1)
        nach = einheit(p - MITTE)
        w = einheit(w - (w * nach).sum(1, keepdims=True) * nach) + 0.5 * nach
        k = self.wachsen(p, w, 0.11 * self.r.uniform(.8, 1.15, n), 14, 0.42, 0.006 + 0.014 * self.r.random(n), 0.035)
        return plus(kurz, self.karten(k, 0.020, 0.0015, 3))

    def _gekaemmt(self, ziele, wahl, abst=0.0072, lage=0.0035, strecke=1.02):
        """Straff zu einem Punkt gekämmt."""
        p = self.wurzeln(abst)
        z = np.asarray(ziele)[wahl(p)]
        l = np.linalg.norm(z - p, axis=1) * 1.22 * strecke
        ri = einheit(z - p) + 0.35 * einheit(p - MITTE)
        k = self.wachsen(p, ri, l, 12, 0.0, lage, 0.006, ziel=z, zug=0.75)
        return plus(self.kappe(dick=0.003), self.karten(k, 0.020, spitz=.5, sorte=0))

    def _haarband(self, p, r, richtung):
        a = drehkoerper([(r, -.006), (r * 1.12, 0), (r, .006)], 20, 2)
        R = np.array(Vector((0, 0, 1)).rotation_difference(Vector(richtung)).to_matrix())
        a.v = a.v @ R.T + p
        return self.F.fest(a, head=1)

    def haar_zopf(self):
        z = np.array((0, 0.105, 1.655))
        basis = self._gekaemmt([z], lambda p: np.zeros(len(p), int))
        n = 90
        w = self.r.uniform(0, TAU_, n)
        rr = 0.015 * np.sqrt(self.r.random(n))
        p = z + np.stack([rr * np.cos(w), np.full(n, 0.006), rr * np.sin(w)], -1)
        ri = np.stack([0.35 * np.cos(w), np.full(n, 1.2), 0.45 + 0.35 * np.sin(w)], -1)
        k = self.wachsen(p, ri, 0.30 * self.r.uniform(.75, 1.05, n), 18, 0.42, 0.012, 0.02)
        return plus(basis, self.karten(k, 0.022, 0.003, 4, spitz=.5), self._haarband(z + (0, .004, .002), 0.017, (0, 1, .3)))

    def haar_knoten(self):
        z = np.array((0, 0.082, 1.688))
        basis = self._gekaemmt([z], lambda p: np.zeros(len(p), int))
        t = np.linspace(0, 1, 70)
        teile = []
        for k in range(3):
            a = t * TAU_ * 1.4 + k * TAU_ / 3
            hoehe = 0.030 * np.sin(t * math.pi - math.pi / 2)
            r = 0.030 * np.sqrt(np.clip(1 - (hoehe / 0.036) ** 2, 0, 1))
            achse = einheit(np.array((0, .6, .8)))
            e1, e2 = np.array((1.0, 0, 0)), np.cross(achse, (1.0, 0, 0))
            p = z + achse * 0.022 + (r * np.cos(a))[:, None] * e1 + (r * np.sin(a))[:, None] * e2 + hoehe[:, None] * achse
            y = schlauch(p, 0.0135, 10, 0, oben=einheit(p - z))
            ring = np.minimum(np.arange(len(y.v)) // 10, 69)
            y.uv[..., 0] = 0.05 + 0.15 * (np.abs((np.arange(len(y.v)) % 10) / 5 - 1))[y.t]
            y.uv[..., 1] = 1 - 0.55 * (ring / 69)[y.t]
            teile.append(y)
        return plus(basis, self.F.fest(plus(*teile), head=1), self._haarband(z + (0, .006, .008), 0.024, (0, .6, .8)))

    def haar_zwei_zoepfe(self):
        l, r = np.array((0.066, 0.052, 1.548)), np.array((-0.066, 0.052, 1.548))
        basis = self._gekaemmt([l, r], lambda p: (p[:, 0] < 0).astype(int))
        teile = [basis]
        for z, vz in ((l, 1), (r, -1)):
            weg = self.wachsen(z[None], np.array([(vz * 0.7, -0.25, -0.5)]), 0.30, 16, 0.6, 0.017, 0)[0]
            for i, q in enumerate(np.linspace(0, 1, len(weg))):  # nach vorn über die Schulter
                weg[i, 1] -= 0.075 * stufe(np.array(q), .1, .6)
            for i, p in enumerate(weg):
                o, nn, _, _ = self.kleid.find_nearest(Vector(p), 0.12)
                if o is not None and (Vector(p) - o).dot(nn) < 0.022:
                    weg[i] = p + np.array(nn) * (0.022 - (Vector(p) - o).dot(nn))
            teile += [self.zopf(weg, 0.0165), self.gewicht(self._haarband(weg[-2], 0.0085, weg[-1] - weg[-3]))]
        return plus(*teile)

    def haar_flechtkranz(self):
        z = np.array((0, 0.092, 1.598))
        basis = self._gekaemmt([z], lambda p: np.zeros(len(p), int))
        pf = []
        for a in np.linspace(0, TAU_, 60):
            d = np.array((math.sin(a), -math.cos(a), 0))
            zz = 1.662 + 0.012 * math.cos(a) - 0.010
            o, *_ = self.baum.ray_cast(Vector((0, 0.012, zz)) + Vector(d) * 0.3, Vector(-d), 0.3)
            q = np.array(o) if o is not None else MITTE + d * 0.08
            pf.append(q + einheit(q - MITTE) * 0.011)
        return plus(basis, self.zopf(pf, 0.0145))

    def haar_dreadlocks(self):
        p = self.wurzeln(0.0155)
        n = len(p)
        k = self.wachsen(p, self._r(p, 0.15, 0, 0.55, 0.8), 0.21 * self.r.uniform(.8, 1.15, n), 18, 0.55, 0.008 + 0.022 * np.linspace(0, 1, n), 0.05)
        teile = [self.kappe(dick=0.005)]
        for i in range(n):
            r = 0.0056 * self.r.uniform(.85, 1.2) * np.interp(np.linspace(0, 1, 19), [0, .1, .9, 1], [.7, 1, .95, .5]) * (1 + 0.10 * np.sin(np.arange(19) * 2.4 + i))
            y = schlauch(k[i], r, 7, 0, oben=einheit(k[i] - MITTE))
            ring = np.minimum(np.arange(len(y.v)) // 7, 18)
            y.uv[..., 0] = 0.06 + 0.12 * (np.abs((np.arange(len(y.v)) % 7) / 3.5 - 1))[y.t]
            y.uv[..., 1] = 1 - 0.5 * (ring / 18)[y.t]
            teile.append(self.gewicht(y))
        return plus(*teile)

    # --- Gesichtshaar ------------------------------------------------------------------------
    def _gesicht(self, feld, dick=0.0012):
        x = self.haut.kopie()
        f = np.where(x.v[:, 1] < 0.02, feld(x.v), -1.0)
        x = x.ohne(-(f + 0.0))
        x.v += x.normalen() * dick
        s = np.clip(feld(x.v) / 0.010, 0, 1)
        x.uv = np.stack([s, np.arctan2(x.v[:, 0], -x.v[:, 1]) * 4], -1)[x.t]
        x.m[:] = 1
        return self.F.fest(x, head=1)

    def _mund(self):
        """Lage von Mund und Kinn aus dem Profil in der Gesichtsmitte."""
        a = self.S.augen[0][2]
        return a - 0.064, a - 0.110  # Mundspalte, Kinnspitze

    def _bart_feld(self, v, voll=True, schnurr=True, kinn=True):
        m, k = self._mund()
        x, z = np.abs(v[:, 0]), v[:, 2]
        wange = np.interp(x, [0, .018, .035, .055, .075], [m - .012, m - .006, m + .004, m + .030, m + .075])
        backe = np.minimum(wange - z, z - np.interp(x, [0, .05, .08], [k - .020, k - .004, k + .02]))
        lippe = np.minimum.reduce([0.028 - x, (m + .020) - z, z - (m + .0075)])
        f = np.full(len(v), -1.0)
        if voll:
            f = np.maximum(f, backe)
        if kinn and not voll:
            f = np.maximum(f, np.minimum.reduce([0.020 - x, (m - .013) - z, z - (k - .015)]))
        if schnurr:
            f = np.maximum(f, lippe)
        return f

    def _bartkarten(self, feld, laenge, abst=0.0045, breite=0.007, ab=0.001):
        x = self.haut
        a, b, c = (x.v[x.t[:, i]] for i in range(3))
        ok = (feld(x.v) > ab) & (x.v[:, 1] < 0.02)
        mt = ok[x.t].all(1)
        fl = np.linalg.norm(np.cross(b - a, c - a), axis=1) * mt
        i = self.r.choice(len(x.t), 6000, p=fl / fl.sum())
        q = self.r.random((6000, 2)); q[q.sum(1) > 1] = 1 - q[q.sum(1) > 1]
        p = a[i] + (b - a)[i] * q[:, :1] + (c - a)[i] * q[:, 1:]
        gut = []
        for k in p:
            if all(np.abs(k - o).max() > abst for o in gut):
                gut.append(k)
        p = np.array(gut)
        ri = np.stack([np.sign(p[:, 0]) * np.clip(np.abs(p[:, 0]) * 12, 0, .5), np.full(len(p), -.35), np.full(len(p), -1.0)], -1)
        k = self.wachsen(p, ri, laenge * self.r.uniform(.7, 1.2, len(p)), 5, 0.3, 0.003, 0.08)
        return self.karten(k, breite)

    def bart_flaum(self):
        return self._gesicht(lambda v: self._bart_feld(v, False, True, True) * 0.5, 0.0006)

    def bart_dreitage(self):
        return self._gesicht(lambda v: self._bart_feld(v), 0.0007)

    def bart_kinn(self):
        f = lambda v: self._bart_feld(v, False, True, True)
        return plus(self._gesicht(f), self._bartkarten(f, 0.020))

    def bart_voll_kurz(self):
        f = lambda v: self._bart_feld(v)
        return plus(self._gesicht(f), self._bartkarten(f, 0.016, 0.005, 0.009))

    def bart_schnurr(self):
        f = lambda v: self._bart_feld(v, False, True, False)
        return plus(self._gesicht(f), self._bartkarten(f, 0.013, 0.003, 0.006))

    def _brauen(self, dicke=1.0, bogen=1.0, kerbe=False, dichte=70):
        teile = []
        for a in self.S.augen:
            vz = np.sign(a[0])
            q = np.sort(self.r.random(int(dichte * 4)))
            if kerbe and vz > 0:
                q = q[np.abs(q - 0.68) > 0.05]
            x = vz * (0.0135 + 0.040 * q)
            z = a[2] + 0.0195 + bogen * 0.0065 * np.sin(np.clip(q * 1.25, 0, 1.4) * math.pi * .72) - 0.002
            hoch = dicke * 0.0042 * np.interp(q, [0, .15, .6, 1], [.8, 1, .8, .25])
            z = z + self.r.uniform(-1, 1, len(q)) * hoch
            p = []
            for xx, zz in zip(x, z):
                o, *_ = self.baum.ray_cast(Vector((xx, -0.3, zz)), Vector((0, 1, 0)), 0.4)
                p.append(np.array(o) if o is not None else (xx, -0.09, zz))
            p = np.array(p)
            ri = np.stack([vz * (0.35 + 0.8 * q), np.full(len(q), -.10), 0.9 * (1 - q) - 0.15], -1)
            k = self.wachsen(p, ri, 0.0085 * (0.8 + .4 * dicke), 4, 0.0, 0.0008, 0.05)
            y = self.karten(k, 0.00095, sorte=0, spitz=1.0, quer=1)
            y.uv[..., 0], y.uv[..., 1] = 0.375, 0.99   # einzelne Härchen: immer volle Deckung
            teile.append(y)
        return self.F.fest(plus(*teile), head=1)

    def brauen_fein(self):
        return self._brauen(0.55, 1.1)

    def brauen_mittel(self):
        return self._brauen(1.0)

    def brauen_buschig(self):
        return self._brauen(1.55, .9, dichte=105)

    def brauen_gerade(self):
        return self._brauen(1.05, 0.25)

    def brauen_geteilt(self):
        return self._brauen(1.05, 1.0, True)


TAU_ = 2 * math.pi

# Zwölf Köpfe aus einem Grundkopf: (Stelle, Radius, Verschiebung oder Streckung)
#  kiefer, kinn, nase_b(reite), nase_l(änge), lippen, wange, stirn, breite, laenge, brauenwulst, augen
KOEPFE = {
    "kopf_01": dict(kiefer=-.10, kinn=-.12, nase_b=-.20, lippen=.10, wange=.10, wulst=-.7, breite=-.02, hals=-.13),
    "kopf_02": dict(kiefer=-.13, kinn=-.05, nase_b=-.24, nase_l=-.0015, lippen=.16, wange=.02, wulst=-.9, laenge=.02, hals=-.15),
    "kopf_03": dict(kiefer=-.04, kinn=.05, nase_b=-.12, nase_l=.0015, lippen=-.08, wange=.06, breite=.01, wulst=-.2),
    "kopf_04": dict(kiefer=-.09, kinn=-.08, nase_b=-.14, lippen=.12, wange=.12, wulst=-.8, breite=.02, hals=-.12),
    "kopf_05": dict(),
    "kopf_06": dict(kiefer=-.08, kinn=-.10, nase_b=-.06, lippen=.14, wange=.08, wulst=-.7, laenge=-.015, hals=-.12),
    "kopf_07": dict(kiefer=.06, kinn=.10, nase_b=.08, nase_l=.001, lippen=.04, wange=-.05, breite=.02),
    "kopf_08": dict(kiefer=-.12, kinn=-.10, nase_b=.02, lippen=.20, wange=.14, wulst=-.9, hals=-.15),
    "kopf_09": dict(kiefer=.04, kinn=.02, nase_b=.12, lippen=.10, wange=.10, breite=.03, laenge=-.02, wulst=.3),
    "kopf_10": dict(kiefer=-.05, kinn=.04, nase_b=-.04, nase_l=.001, lippen=.08, wange=.13, laenge=.03, wulst=-.4, hals=-.06),
    "kopf_11": dict(kiefer=-.14, kinn=-.02, nase_b=-.26, nase_l=.0025, lippen=-.05, wange=-.02, laenge=.015, wulst=-.6, hals=-.12),
    "kopf_12": dict(kiefer=.09, kinn=.14, nase_b=-.06, nase_l=.002, lippen=-.10, wange=-.08, breite=.01, wulst=.5, hals=.05),
}


def verschiebung(S, fr, name, v):
    """Kopfform als Verschiebung im Raum: gilt für Haut, Brauen, Bart und Brille gleich."""
    c = KOEPFE[name]
    c = {k: (w * 1.6 if k not in ("breite", "laenge", "nase_l") else w * 1.3) for k, w in c.items()}
    auge = S.augen[1]
    az = auge[2]
    m, k = fr._mund()
    glocke = lambda p, r: np.exp(-(((v - p) / r) ** 2).sum(1))
    vorn = stufe(-v[:, 1], -0.03, 0.04)
    d = np.zeros_like(v)
    # Kiefer/Hals: seitlich, abhängig von der Höhe
    w = np.exp(-((v[:, 2] - (k + .015)) / .030) ** 2) * stufe(-v[:, 1], -0.06, 0.0)
    d[:, 0] += v[:, 0] * c.get("kiefer", 0) * w * 1.25
    d[:, 2] += (v[:, 2] - m) * c.get("kinn", 0) * np.exp(-(v[:, 0] / .035) ** 2) * stufe(-v[:, 2], -m + .004, -k) * vorn * 1.0
    d[:, 1] += -0.02 * c.get("kinn", 0) * glocke((0, -.075, k + .008), (.022, .04, .018))
    nase = az - 0.034
    w = glocke((0, -.115, nase), (.026, .035, .020))
    d[:, 0] += v[:, 0] * c.get("nase_b", 0) * w * 1.4
    d[:, 2] += -c.get("nase_l", 0) * w * 1.6
    d[:, 1] += c.get("nase_b", 0) * .008 * w
    w = glocke((0, -.10, m), (.032, .03, .012))
    d[:, 2] += (v[:, 2] - m) * c.get("lippen", 0) * w * 1.3
    d[:, 1] += -c.get("lippen", 0) * .006 * w
    for vz in (1, -1):
        w = glocke((vz * .050, -.065, az - .026), (.020, .035, .020))
        d += w[:, None] * c.get("wange", 0) * np.array((vz * .012, -.022, .006))
        w = glocke((vz * .026, -.100, az + .021), (.026, .03, .010))
        d += w[:, None] * c.get("wulst", 0) * np.array((0, -.0032, 0))
    h = stufe(-v[:, 2], -k + .005, -k + .045)
    d[:, :2] += (v[:, :2] - (0, .035)) * c.get("hals", 0) * (h * stufe(v[:, 2], 1.395, 1.44))[:, None]
    ganz = stufe(v[:, 2], k - .03, k + .03)
    ohne_augen = 1 - np.clip(sum(np.exp(-(((v - a) / .017) ** 2).sum(1) ** 2) for a in S.augen), 0, 1)
    d[:, 0] += v[:, 0] * c.get("breite", 0) * ganz
    unten = stufe(-v[:, 2], -az, -k)
    d[:, 2] += -(c.get("laenge", 0)) * .5 * (az - v[:, 2]) * unten * ganz
    behaart = stufe(fr.ansatz(v), -0.012, 0.004)   # Kopfhaut bleibt, sonst passen die Frisuren nicht
    return d * (ohne_augen * (1 - behaart))[:, None]


def kopf(F, S, fr, name):
    """Grundkopf verformen; Augen und Zähne bleiben, wo sie sind."""
    x = F.gesicht.kopie()
    innen = np.ones(len(x.v))
    for i in np.unique(x.m):
        if i in S.augen_mat:
            innen[np.unique(x.t[x.m == i])] = 0
    x.v = x.v + verschiebung(S, fr, name, x.v) * innen[:, None]
    return x


FRISUREN = ["haar_kurz", "haar_kurz_wirr", "haar_locken_kurz", "haar_locken_lang", "haar_afro", "haar_zopf", "haar_knoten", "haar_schulter",
            "haar_lang_glatt", "haar_seitenscheitel", "haar_flechtkranz", "haar_zwei_zoepfe", "haar_rasiert_seite", "haar_dreadlocks",
            "haar_wild_lang"]
BAERTE = ["bart_flaum", "bart_dreitage", "bart_kinn", "bart_voll_kurz", "bart_schnurr"]
BRAUEN = ["brauen_fein", "brauen_mittel", "brauen_buschig", "brauen_gerade", "brauen_geteilt"]


if __name__ == "__main__":
    arg = dict(a.split("=") if "=" in a else (a, "1") for a in sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else {}
    F = kl.FIG = Figur()
    S = Schrank(F)
    fr = Friseur(F, S)
    print("FIG Kopf bereit, Augen", [a.round(3).tolist() for a in S.augen], F.gesicht_mat, "Haut", fr.haut_nr, "Augen", S.augen_mat, flush=True)
    nur = arg["nur"].split(",") if arg.get("nur") else FRISUREN + BAERTE + BRAUEN + list(KOEPFE)
    fertig, koepfe = {}, {}
    for n in nur:
        try:
            x = kopf(F, S, fr, n) if n in KOEPFE else getattr(fr, n)()
            assert np.isfinite(x.v).all()
            (koepfe if n in KOEPFE else fertig)[n] = x
            print("FIG", n, len(x.v), len(x.t), flush=True)
        except Exception as e:
            import traceback
            print("FIG FEHLER", n, repr(e), traceback.format_exc().replace("\n", " | ")[-600:], flush=True)
    # Reihenfolge der Abschnitte im exportierten Gesicht
    gm = ("Haut", "Zaehne", "Traenen", "AugeL", "AugeR", "Augenschatten", "Wimpern", "Traenen2", "Knorpel")
    if "aus" in arg:
        straehnen_textur(Path(arg["aus"]) / "T_Haar.png")
        for n, x in fertig.items():
            formen = {k: x.v + verschiebung(S, fr, k, x.v) for k in KOEPFE if KOEPFE[k]} if not n.startswith("haar_") else None
            F.schreiben(x, n, arg["aus"], 0, HMAT, formen=formen)
        for n, x in koepfe.items():
            F.schreiben(x, "SK_" + n.capitalize(), arg["aus"], 0, gm)
    if "bild" in arg:
        kl.FARBEN.update({"Haar": (.22, .11, .05), "Kappe": (.16, .08, .04)})
        for n in gm:
            kl.FARBEN[n] = (.62, .40, .28)
        for i in S.augen_mat:
            kl.FARBEN[gm[i]] = (.9, .9, .9)
        basis = lambda n="kopf_05": (koepfe.get(n, F.gesicht), 0, gm)
        hemd = (S.ober_reisehemd()[0], 0.003, kl.MATERIALIEN)
        br = fertig.get("brauen_mittel")
        fri = [n for n in FRISUREN if n in fertig]
        for t in range(0, len(fri), 8):
            for rot, z in ((25, "a"), (155, "b")):
                vorschau([([basis(), hemd, (fertig[n], 0, HMAT)] + ([(br, 0, HMAT)] if br else []), rot) for n in fri[t:t + 8]], f"h{t // 8}{z}.png", 2400, 640, 2.0, 1.54, abstand=.25)
        rest = [([basis(n)] + ([(br, 0, HMAT)] if br else []), 20) for n in koepfe]
        if rest:
            vorschau(rest, "h_koepfe.png", 2400, 480, 2.6, 1.56, abstand=.21)
        rest = [([basis(), (fertig[n], 0, HMAT)], 20) for n in BAERTE + BRAUEN if n in fertig]
        if rest:
            vorschau(rest, "h_bart.png", 2400, 480, 2.2, 1.56, abstand=.21)
