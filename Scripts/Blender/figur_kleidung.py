"""Kleidung der Spielfigur (Ids wie in Content/Data/Appearance/Appearance.json), gebaut auf figur_basis.

Aufruf im Ordner mit den exportierten Meshes (.lokal/figur):
    blender -b -P Scripts/Blender/figur_kleidung.py -- [aus=<Ordner>] [nur=<id,id>] [bild]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figur_basis import *  # noqa: F401,F403

S1, S2, S3, LEDER, METALL, HAUT, HAAR, GLAS, QUARZ = range(9)
TAU = 2 * math.pi


def teilen(x):
    """Jedes Dreieck in vier."""
    e = np.sort(np.concatenate([x.t[:, [0, 1]], x.t[:, [1, 2]], x.t[:, [2, 0]]]), 1)
    k, inv = np.unique(e, axis=0, return_inverse=True)
    inv = inv.reshape(3, -1)
    n = len(x.v)
    v = np.concatenate([x.v, (x.v[k[:, 0]] + x.v[k[:, 1]]) / 2])
    w = np.concatenate([x.w, (x.w[k[:, 0]] + x.w[k[:, 1]]) / 2])
    ab, bc, ca = inv + n
    a, b, c = x.t.T
    t = np.concatenate([np.stack(q, 1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return Teil(v, t, w, np.tile(x.m, 4), np.tile(x.uv, (4, 1, 1)))


def stufe(x, a, b):
    y = np.clip((x - a) / (b - a), 0, 1)
    return y * y * (3 - 2 * y)


class Schrank:
    def __init__(self, figur):
        self.F = F = figur
        self.K = K = F.mocap
        arm = F.anteil(K, "upperarm", "lowerarm", "hand", *FINGER)
        self.rumpf = K.nur(arm < 0.6)
        # größte Lage je Bereich, damit weitere Lagen darüber passen
        self.hose_roh = self._ohne_kleinteile(F.hose)
        self.hoodie_roh = self._ohne_kleinteile(F.hoodie)
        self.baum_hoodie = self._baum(self.hoodie_roh)
        self.hemd = self._oberteil(0.010, 0.026)
        rh = self.hemd.nur(F.anteil(self.hemd, "upperarm", "lowerarm", "hand") < 0.5)
        self.lage_rumpf = plus(self.rumpf, rh, self.hose_roh)
        self.b_lage = self._baum(self.lage_rumpf)
        self.b_rumpf = self._baum(self.rumpf)
        self.b_alles = self._baum(plus(K, self.hemd))
        oben = self.hemd.v[:, 2] > 1.15
        self.unter_umhang = self.hemd.nur(oben & (F.anteil(self.hemd, "lowerarm", "hand") < 0.3))
        # Augäpfel: die beiden kleinen Teile links und rechts der Mitte, spiegelgleich
        mitten = {i: F.gesicht.nur(maske_t=F.gesicht.m == i).v for i in np.unique(F.gesicht.m)}
        mitten = {i: p.mean(0) for i, p in mitten.items() if np.ptp(p[:, 0]) < 0.04}
        self.augen_mat = sorted(mitten, key=lambda i: mitten[i][0])
        self.augen = [mitten[i] for i in self.augen_mat]
        assert len(self.augen) == 2, mitten

    # --- Werkzeuge ---------------------------------------------------------------------
    @staticmethod
    def _baum(x):
        return BVHTree.FromPolygons([Vector(p) for p in x.v], x.t.tolist())

    def _ohne_kleinteile(self, x, anteil=0.12):
        """Entfernt lose Kleinteile (Kordeln, Knöpfe)."""
        y = x.verschweisst(1e-4)
        eltern = np.arange(len(y.v))

        def wurzel(i):
            while eltern[i] != i:
                eltern[i] = eltern[eltern[i]]
                i = eltern[i]
            return i
        for a, b, c in y.t:
            r = wurzel(a)
            eltern[wurzel(b)] = r
            eltern[wurzel(c)] = r
        w = np.array([wurzel(i) for i in range(len(y.v))])
        k, n = np.unique(w, return_counts=True)
        return y.nur(np.isin(w, k[n > anteil * n.max()]))

    def strahl(self, baum, theta, z, cy=0.02, weit=0.7):
        d = Vector((math.sin(theta), -math.cos(theta), 0))
        p, *_ = baum.ray_cast(Vector((0, cy, z)) + d * weit, -d, weit)
        return 0.0 if p is None else (p - Vector((0, cy, z))).length

    def flaeche(self, thetas, zz, off, baum=None, zu=True, cy=0.02, mat=0, glatt=2, radius=None):
        """Fläche um den Rumpf: zz und off als (Reihen,) oder (Reihen, Winkel)."""
        baum = baum or self.b_lage
        n, k = len(thetas), len(zz)
        zz = np.broadcast_to(np.asarray(zz, float).reshape(k, -1), (k, n))
        off = np.broadcast_to(np.asarray(off, float).reshape(k, -1), (k, n))
        R = np.array([[self.strahl(baum, thetas[j], zz[i, j], cy) for j in range(n)] for i in range(k)])
        for i in range(k):  # Lücken aus der Nachbarreihe
            if (R[i] <= 0).any():
                R[i] = np.where(R[i] > 0, R[i], R[max(i - 1, 0)])
        for _ in range(glatt):
            R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4 if zu else \
                (R[:, np.r_[0, :n - 1]] + 2 * R + R[:, np.r_[1:n, n - 1]]) / 4
        if radius is not None:
            R = radius(R, thetas, zz)
        R = R + off
        v = np.stack([R * np.sin(thetas), cy - R * np.cos(thetas), zz], -1).reshape(-1, 3)
        return self._gitter(v, k, n, zu, mat)

    @staticmethod
    def _gitter(v, k, n, zu, mat=0):
        t = []
        for i in range(k - 1):
            for j in range(n if zu else n - 1):
                a, b = i * n + j, i * n + (j + 1) % n
                t += [(a, a + n, b + n), (a, b + n, b)]
        x = Teil(v, t, np.zeros((len(v), 1)), np.full(len(t), mat))
        m = x.v.mean(0)
        if ((x.v - m) * x.normalen()).sum() < 0:
            x.t = x.t[:, ::-1]
        return x

    def wie_koerper(self, x, quelle=None):
        return x.gewichte_von(quelle or self.lage_rumpf_w(), 4)

    def lage_rumpf_w(self):
        return self.rumpf

    def haengend(self, x, z0, z1, stark=0.75, oben=None):
        """Gewichte für Röcke/Mäntel: oben wie der Körper, unten mit den Beinen."""
        F = self.F
        x.gewichte_von(self.rumpf, 4)
        a = (stufe(-x.v[:, 2], -z0, -z1) * stark)[:, None]
        l = stufe(x.v[:, 0], -0.10, 0.10)[:, None]
        u = np.zeros_like(x.w)
        u[:, F.nr["thigh_l"]] = l[:, 0]
        u[:, F.nr["thigh_r"]] = 1 - l[:, 0]
        p = np.zeros_like(x.w)
        p[:, F.nr["pelvis"]] = 1
        g = stufe(-x.v[:, 2], -z0 - 0.06, -z0 + 0.02)[:, None]
        x.w = (x.w * (1 - g) + p * g) * (1 - a) + u * a
        return x

    def kopfteil(self, x):
        return self.F.fest(x, head=1)

    def knopf(self, theta, z, r=0.008, off=0.004, baum=None, mat=METALL):
        R = self.strahl(baum or self.b_lage, theta, z) + off
        p = np.array((R * math.sin(theta), 0.02 - R * math.cos(theta), z))
        k = drehkoerper([(0.0001, 0.004), (r * .6, 0.0036), (r, 0.0015), (r, -0.002)], 12, mat)
        drehen(k, "X", 90)
        drehen(k, "Z", math.degrees(theta))
        k.v += p
        return k

    # --- Grundformen ---------------------------------------------------------------------
    def _oberteil(self, mindest, hoechst, hem=0.925, aermel=1.0, glatt=14):
        """Körperhülle mit den echten Falten des Hoodies an Armen und Rücken."""
        F, K = self.F, self.K
        hand = F.anteil(K, "hand", *FINGER)
        kopf = F.anteil(K, "head", "neck_02")
        x = teilen(K.nur((K.v[:, 2] > hem) & (hand < 0.55) & (kopf < 0.25) | (F.anteil(K, "lowerarm") > 0.5) & (hand < 0.55)))
        ruhig = 1 - stufe(F.anteil(x, "upperarm", "lowerarm"), 0.3, 0.8)
        x = x.glaetten(glatt, 0.5).glaetten(70, 0.6, ruhig)
        n = x.normalen()
        d = np.full(len(x.v), np.nan)
        for i, p in enumerate(x.v):
            ort, *_ = self.baum_hoodie.ray_cast(Vector(p + n[i] * 0.075), Vector(-n[i]), 0.09)
            if ort is not None:
                d[i] = 0.075 - (ort - Vector(p + n[i] * 0.075)).length
        arm = F.anteil(x, "upperarm", "lowerarm")
        # Tasche vorn und Kapuze hinten nicht übernehmen
        tasche = stufe(-x.v[:, 1], 0.0, 0.05) * stufe(-x.v[:, 2], -1.23, -1.19) * (np.abs(x.v[:, 0]) < 0.2)
        kapuze = stufe(x.v[:, 2], 1.24, 1.30) * (1 - stufe(arm, 0.2, 0.6))
        bund = stufe(-x.v[:, 2], -1.02, -0.99) * (1 - stufe(arm, 0.2, 0.6))
        weg = np.clip(tasche + kapuze + bund, 0, 1)
        grund = mindest + 0.35 * (hoechst - mindest)
        falten = 0.0035 * rausch(x.v * (1, 1, 0.45), 16, 3) + 0.002 * rausch(x.v * (1, 1, 0.5), 34, 5)
        d = np.where(np.isfinite(d), d, grund)
        d = np.clip(d * (1 - weg) + (grund + falten) * weg, mindest, hoechst)
        x.v = x.v + n * d[:, None]
        x.glaetten(2, 0.4)
        x.abstand(K, mindest * 0.7, 1)
        x.v += x.normalen() * (0.006 * stufe(-x.v[:, 2], -1.10, -0.97) * ruhig)[:, None]
        tief = x.v[:, 2] < 1.13
        y = x.nur(tief).abstand(self.hose_roh, 0.005, 1)
        x.v[np.unique(x.t[tief[x.t].all(1)])] = y.v
        return x

    def kragen(self, hoehe=0.045, off=0.012, weite=0.01, mat=S2, offen=0.0, z0=1.428, baum=None, reihen=5):
        """Kragen um den Hals; offen = halber Öffnungswinkel vorn."""
        n = 48
        th = np.linspace(offen, TAU - offen, n) if offen else np.arange(n) * TAU / n
        hinten = (1 - np.cos(th)) / 2
        s = np.linspace(0, 1, reihen)
        zz = z0 - 0.03 * (1 - hinten)[None] + hoehe * s[:, None] + 0.012 * hinten[None]
        x = self.flaeche(th, zz, off + weite * s[:, None], baum or self._baum(self.K), zu=not offen, mat=mat, glatt=4)
        return x.gewichte_von(self.K, 4)

    def buendchen(self, x, seite, mat, breite=0.035, dick=0.003):
        """Ärmelbündchen: letztes Stück des Ärmels als eigene Farbe, leicht dicker."""
        F = self.F
        h = F.u[f"hand_{seite}"]
        e = F.u[f"lowerarm_{seite}"]
        d = (h - e) / np.linalg.norm(h - e)
        feld = (x.v - h) @ d + breite
        feld[(F.anteil(x, "lowerarm", "hand") < 0.5) | (np.sign(x.v[:, 0]) != np.sign(h[0]))] = -1
        x = x.faerben(feld, mat)
        nah = np.zeros(len(x.v), bool)
        feld = (x.v - h) @ d + breite
        nah = (feld > 1e-5) & (F.anteil(x, "lowerarm", "hand") > 0.5) & (np.sign(x.v[:, 0]) == np.sign(h[0]))
        x.v[nah] += x.normalen()[nah] * dick
        return x

    def rock(self, z0, z1, weit, falten=0, tiefe=0.0, mat=S1, offen=0.0, n=144, reihen=14, off=0.008, baum=None,
             stark=0.75, saat=1):
        """Rock, Mantelschoß: von z0 bis z1, weit = zusätzlicher Radius am Saum."""
        th = np.linspace(offen, TAU - offen, n) if offen else np.arange(n) * TAU / n
        s = np.linspace(0, 1, reihen)[:, None]
        zz = z0 + (z1 - z0) * s
        welle = np.zeros((reihen, n))
        if falten:
            f = (th * falten / TAU) % 1
            welle = tiefe * (np.abs(f * 2 - 1) - 0.5)[None] * stufe(s, 0.04, 0.5)
        welle = welle + 0.012 * s * np.array([math.sin(5 * a + saat) + 0.6 * math.sin(9 * a + 2 * saat) for a in th])[None]
        größt = {}

        def radius(R, thetas, z):
            # unter der Hüfte nicht mehr den Beinen folgen: Radius hält das Maximum von oben
            R = np.maximum.accumulate(R, 0)
            return R
        x = self.flaeche(th, zz, off + weit * s ** 1.2 + welle, baum, zu=not offen, mat=mat, radius=radius, glatt=3)
        del größt
        return self.haengend(x, z0 - 0.04, z1, stark)

    def fallen(self, x, halt, bilder=70):
        """Stoff in Blender über Körper und Hemd fallen lassen; halt = 1 bleibt fest."""
        sc = bpy.context.scene
        weg = []

        def netz(name, t):
            me = bpy.data.meshes.new(name)
            me.from_pydata(t.v.tolist(), [], t.t.tolist())
            o = bpy.data.objects.new(name, me)
            sc.collection.objects.link(o)
            weg.append(o)
            return o
        arm = lambda t: self.F.anteil(t, "lowerarm", "hand", *FINGER)
        for i, t in enumerate((self.K.nur(arm(self.K) < 0.05), self.hemd.nur(arm(self.hemd) < 0.05), self.hose_roh.verschweisst(1e-4).glaetten(25, 0.5))):   # Unterarme und Taschen würden den Stoff festhalten
            o = netz("Stoss%d" % i, t)
            o.modifiers.new("C", "COLLISION")
            o.collision.thickness_outer, o.collision.cloth_friction = 0.010, 5
        o = netz("Stoff", x)
        g = o.vertex_groups.new(name="halt")
        for i in np.nonzero(halt > 0)[0]:
            g.add([int(i)], float(halt[i]), "REPLACE")
        c = o.modifiers.new("Stoff", "CLOTH")
        e = c.settings
        e.quality, e.mass, e.air_damping = 8, 0.35, 1.5
        e.tension_stiffness = e.compression_stiffness = 25
        e.shear_stiffness, e.bending_stiffness, e.vertex_group_mass, e.shrink_min = 8, 1.2, "halt", -0.05
        c.collision_settings.distance_min, c.collision_settings.use_self_collision = 0.008, True
        c.collision_settings.self_distance_min = 0.003   # kleiner als die Maschen, sonst bläht sich der Stoff auf
        c.point_cache.frame_end = bilder
        for f in range(1, bilder + 1):
            sc.frame_set(f)
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        aus = np.array([p.co[:] for p in me.vertices])
        sc.frame_set(0)
        for q in weg:
            bpy.data.objects.remove(q)
        d = np.linalg.norm(aus - x.v, axis=1)
        assert np.isfinite(aus).all() and d.max() < 0.8, "Stoff ist weggeflogen: %.2f m bei %s" % (d.max(), x.v[d.argmax()].round(2))
        return aus

    def umhang(self, saum, halb=2.35, weit=0.10, tiefe=0.022, falten=11, mat=S1, reihen=56, n=181, saat=0, off=0.028,
               vorn_offen=True):
        """Umhang über den Schultern, hinten lang. halb = Winkel ab Rückenmitte, den er unten bedeckt."""
        s = np.linspace(-1, 1, n)
        th = math.pi + s * halb
        b = self.b_alles
        v = np.zeros((reihen, n, 3))
        for j in range(n):
            t = th[j]
            d = np.array((math.sin(t), -math.cos(t)))
            hinten = (1 - math.cos(t)) / 2
            seite = abs(math.sin(t))
            r0 = self.strahl(self.b_rumpf, t, 1.43) + 0.020
            r1 = 0.135 + 0.095 * seite ** 1.6 - 0.01 * (1 - hinten)
            zend = saum + 0.05 * (1 - hinten)
            # Bogen: über die Schulter, dann hinab
            ko = [np.array((r0, 1.452 - 0.018 * (1 - hinten)))]
            for q in np.linspace(0.25, 1, 5):
                r = r0 + (r1 - r0) * q
                p, *_ = b.ray_cast(Vector((d[0] * r, 0.02 + d[1] * r, 1.75)), Vector((0, 0, -1)), 0.8)
                h = max(p.z + off, ko[-1][1] - 0.035) if p is not None else ko[-1][1] - 0.02
                ko.append(np.array((r, min(h, ko[-1][1] - 0.004))))
            top = ko[-1]
            f = 0.55 * math.sin(falten * s[j] * math.pi + saat) + 0.45 * math.sin(falten * 0.57 * s[j] * math.pi + 1.3 + saat)
            f = math.copysign(abs(f) ** 0.75, f) + 0.3 * math.sin(falten * 1.9 * s[j] * math.pi + 2.1 * saat)   # schmale Täler, breite Rücken
            for q in np.linspace(0, 1, 26)[1:]:
                z = top[1] + (zend - top[1]) * q
                koerper = self.strahl(self.b_lage, t, max(z, 0.62)) + 0.03
                frei = top[0] + 0.018 * math.sin(min(q * 5, 1) * math.pi / 2) + weit * q ** 1.3
                ko.append(np.array((max(koerper if z > 0.6 else 0, frei) + tiefe * f * (0.35 * stufe(np.array(q), 0.0, 0.2) + 0.65 * stufe(np.array(q), 0.1, 0.9)), z)))
            ko = np.array(ko)
            l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ko, axis=0), axis=1))]
            u = np.linspace(0, l[-1], reihen)
            r, z = np.interp(u, l, ko[:, 0]), np.interp(u, l, ko[:, 1])
            v[:, j] = np.stack([r * d[0], 0.02 + r * d[1], z], 1)
        for _ in range(3):  # quer glätten, damit nichts springt
            v[:, 1:-1] = (v[:, :-2] + 2 * v[:, 1:-1] + v[:, 2:]) / 4
        x = self._gitter(v.reshape(-1, 3), reihen, n, False, mat)
        if x.normalen()[(reihen // 2) * n + n // 2][1] < 0:
            x.t = x.t[:, ::-1]
        x.abstand(self.unter_umhang, off * 0.85, 1)
        if saum < 1:
            f = self.fallen(x, np.clip(1.5 - np.repeat(np.arange(reihen), n) / reihen * 9, 0, 1))
            hinten = 1 - stufe(np.abs(np.tile(s, reihen)), 0.55, 0.85)   # vorn verhakt sich der Stoff am Saum des Hemds
            x.v += (f - x.v) * hinten[:, None]
            weit_unten = 0.07 * stufe(-x.v[:, 2], -0.85, -0.35) * hinten   # Platz für die Beine beim Laufen
            x.v[:, 1] += weit_unten
        F = self.F
        ohne = self.rumpf.kopie()
        for i, name in enumerate(F.knochen):
            if name.startswith(("upperarm", "lowerarm")):
                ohne.w[:, F.nr["clavicle_l" if name.endswith("_l") else "clavicle_r"]] += ohne.w[:, i]
                ohne.w[:, i] = 0
        x.gewichte_von(ohne, 6)
        z = x.v[:, 2]
        # über der Schulter geht der Stoff mit dem Arm mit, sonst stößt der Ärmel durch
        arm = x.kopie().gewichte_von(self.unter_umhang, 6).w
        a = (stufe(z, 1.16, 1.30) * stufe(np.abs(x.v[:, 0]), 0.13, 0.21))[:, None]
        x.w = x.w * (1 - a) + arm * a
        tief = stufe(-z, -1.25, -0.95)[:, None]
        p = np.zeros_like(x.w)
        p[:, F.nr["spine_03"]] = 0.45
        p[:, F.nr["pelvis"]] = 0.55
        bein = (stufe(-z, -0.95, -0.25) * 0.42)[:, None]
        l = stufe(x.v[:, 0], -0.16, 0.16)
        q = np.zeros_like(x.w)
        q[:, F.nr["thigh_l"]], q[:, F.nr["thigh_r"]] = l, 1 - l
        x.w = (x.w * (1 - tief) + p * tief) * (1 - bein) + q * bein
        # Borte am Saum und an den Kanten
        jj = np.tile(np.arange(n), reihen)
        ii = np.repeat(np.arange(reihen), n)
        borte = (ii >= reihen - 3) | (jj <= 3) | (jj >= n - 4)
        x.m[borte[x.t].all(1)] = S2
        return x

    def bund(self, z, hoehe, off, mat, wulst=0.0, dreh=0.0, n=72, reihen=5, baum=None):
        """Gürtel/Schärpe um die Taille."""
        th = np.arange(n) * TAU / n
        s = np.linspace(-1, 1, reihen)[:, None]
        zz = z + s * hoehe / 2 + dreh * np.sin(th)[None]
        x = self.flaeche(th, zz, off + wulst * (1 - s ** 2), baum, mat=mat, glatt=5)
        return x.gewichte_von(self.rumpf, 4)

    def schnalle(self, z, off, breit=0.026, hoch=0.022, dick=0.0035, theta=0.0):
        R = self.strahl(self.b_lage, theta, z) + off
        p = [(math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)) * breit, 0,
              math.copysign(abs(math.sin(a)) ** 0.5, math.sin(a)) * hoch) for a in np.arange(28) * TAU / 28]
        x = schlauch(p, dick, 8, METALL, oben=(0, 1, 0), zu=True)
        x = plus(x, schlauch([(0, 0, 0), (breit, -0.002, 0)], dick * .8, 6, METALL, oben=(0, 0, 1)))
        drehen(x, "Z", math.degrees(theta))
        x.v += (R * math.sin(theta), 0.02 - R * math.cos(theta), z)
        return self.F.fest(x, pelvis=0.6, spine_01=0.4)

    def beinhuelle(self, z0, z1, off, mat, glatt=6):
        F, K = self.F, self.K
        bein = F.anteil(K, "thigh", "calf", "foot", "ball")
        x = K.nur((bein > 0.4) & (K.v[:, 2] > z0) & (K.v[:, 2] < z1)).glaetten(glatt, 0.5)
        x.abstand(K, off, 1)
        x.m[:] = mat
        return x

    def schaft(self, oben, off, mat=LEDER, unten=0.075):
        """Stiefelschaft über der Hose, je Bein eine Hülle."""
        F, K = self.F, self.K
        aus = []
        for s, vz in (("l", 1), ("r", -1)):
            x0, y0 = F.u[f"calf_{s}"][:2] * 0.35 + F.u[f"foot_{s}"][:2] * 0.65
            um = plus(K.nur((K.v[:, 0] * vz > 0) & (K.v[:, 2] < 0.6)), self.hose_roh.nur((self.hose_roh.v[:, 0] * vz > 0) & (self.hose_roh.v[:, 2] < 0.6)))
            b = self._baum(um)
            n, zr = 40, np.linspace(unten, oben, 16)
            R = np.zeros((16, n))
            for i, z in enumerate(zr):
                for j in range(n):
                    a = TAU * j / n
                    d = Vector((math.sin(a), -math.cos(a), 0))
                    p, *_ = b.ray_cast(Vector((x0, y0, z)) + d * 0.2, -d, 0.2)
                    R[i, j] = 0.05 if p is None else (p - Vector((x0, y0, z))).length
            for _ in range(5):
                R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
                R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
            knick = 0.0035 * np.sin(zr * 210)[:, None] * stufe(-zr, -0.2, -0.11)[:, None]
            R += off + knick
            th = TAU * np.arange(n) / n
            v = np.stack([x0 + R * np.sin(th), y0 - R * np.cos(th), np.broadcast_to(zr[:, None], R.shape)], -1)
            y = self._gitter(v.reshape(-1, 3), 16, n, True, mat)
            aus.append(y.gewichte_von(K, 4))
        return plus(*aus)

    def schuh(self, mat=LEDER, sohle=LEDER):
        x = self.F.schuhe.verschweisst()
        x.m[:] = mat
        x.m[(x.v[x.t][:, :, 2].max(1) < 0.032)] = sohle
        return x

    # --- Die Stücke ----------------------------------------------------------------------
    def koerper(self):
        F, K = self.F, self.K
        k = F.koerper.kopie()
        k.m[:] = HAUT
        arm = K.nur((F.anteil(K, "lowerarm") > 0.6) & (F.anteil(K, "hand") < 0.35))
        fuss = K.nur((K.v[:, 2] > 0.055) & (K.v[:, 2] < 0.30) & (F.anteil(K, "calf", "foot") > 0.5))
        rest = plus(arm, fuss).aufblasen(-0.0012)
        rest.m[:] = HAUT
        return plus(k, rest)

    def ober_reisehemd(self):
        x = self.hemd.kopie()
        # Ausschnitt vorn
        x = x.ohne(np.where(x.v[:, 1] < 0.03, np.minimum(0.036 * np.clip((x.v[:, 2] - 1.28) / 0.14, 0, 1.3) - np.abs(x.v[:, 0]), x.v[:, 2] - 1.28), -1))
        for s in "lr":
            x = self.buendchen(x, s, S2)
        k = self.kragen(0.04, 0.012, 0.012, S1, offen=0.42)
        schnur = []
        for i in range(4):
            z = 1.295 + i * 0.03
            for vz in (1, -1):
                a, b = vz * (0.10 + 0.05 * i), -vz * (0.15 + 0.05 * i)
                p = []
                for q in np.linspace(0, 1, 6):
                    t = a + (b - a) * q
                    r = self.strahl(self.b_lage, t, z + 0.03 * q) + 0.007
                    p.append((r * math.sin(t), 0.02 - r * math.cos(t), z + 0.03 * q))
                schnur.append(schlauch(p, 0.0018, 6, S2))
        s = plus(*schnur).gewichte_von(self.rumpf, 4)
        return plus(x, k, s), 0.003

    def ober_strickpulli(self):
        x = self.hemd.kopie().aufblasen(0.004)
        for s in "lr":
            x = self.buendchen(x, s, S2, 0.05, 0.004)
        x = x.faerben(np.where(np.abs(x.v[:, 0]) < 0.24, 0.968 - x.v[:, 2], -1), S2)
        # Zierstreifen über der Brust, laufen auf den Ärmeln weiter
        for z, h in ((1.225, 0.012), (1.256, 0.005)):
            x = x.band(lambda y: np.where(self.F.anteil(y, "lowerarm", "hand") < 0.5, y.v[:, 2], 0), z - h, z + h, S2)
        k = self.kragen(0.05, 0.017, 0.004, S2, z0=1.418)
        rolle = self.kragen(0.034, 0.024, 0.006, S2, z0=1.43)
        return plus(x, k, rolle), 0.004

    def _weste(self, off=0.009, saum=0.93, ausschnitt=1.20, mat=S1):
        F, K = self.F, self.K
        arm = F.anteil(self.hemd, "upperarm", "lowerarm", "hand")
        x = self.hemd.ohne(arm - 0.32)
        rand = x.rand() & (x.v[:, 2] > 1.0) & (np.abs(x.v[:, 0]) > 0.09)
        for _ in range(3):  # Armloch glätten
            x.glaetten(4, 0.5, rand_fest=False, maske=rand)
        x.glaetten(8, 0.5)
        n = x.normalen()
        x.v += n * off
        x = x.ohne(self._offen(x, lambda z: 0.004 + 0.075 * stufe(z, ausschnitt, 1.40)))
        x = x.ohne(x.v[:, 2] - 1.415)
        x.m[:] = mat
        return x.abstand(self.hemd, 0.005, 1)

    @staticmethod
    def _offen(x, breite):
        """Schnittfeld für die vordere Öffnung: breite(z) = halbe Weite."""
        return np.where(x.v[:, 1] < 0.03, breite(x.v[:, 2]) - np.abs(x.v[:, 0]), -1)

    def _saum(self, x, mat=S3, r=0.0028):
        """Paspel entlang aller Randkanten."""
        e = np.sort(np.concatenate([x.t[:, [0, 1]], x.t[:, [1, 2]], x.t[:, [2, 0]]]), 1)
        k, c = np.unique(e, axis=0, return_counts=True)
        nach = {}
        for a, b in k[c == 1]:
            nach.setdefault(a, []).append(b)
            nach.setdefault(b, []).append(a)
        n = x.normalen()
        aus, frei = [], {a for a, b in nach.items() if len(b) == 2}
        while frei:
            s = frei.pop()
            weg, vor, akt = [s], None, s
            while True:
                w = [q for q in nach[akt] if q != vor and (q in frei or (q == s and len(weg) > 3))]
                if not w or w[0] == s:
                    break
                vor, akt = akt, w[0]
                frei.discard(akt)
                weg.append(akt)
            if len(weg) > 12:
                p = x.v[weg]
                for _ in range(6):
                    p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
                y = schlauch(p, r, 6, mat, oben=n[weg], zu=True)
                y.w = np.repeat(x.w[weg], 6, 0)
                aus.append(y)
        return aus

    def ober_weste(self):
        h = self.hemd.kopie()
        h.m[:] = S2
        w = self._weste()
        kn = [self.F.fest(self.knopf(0.035, z, 0.007, 0.012), spine_02=.5, spine_03=.5) for z in (0.985, 1.03, 1.075, 1.12, 1.165)]
        return plus(h, w, self.kragen(0.042, 0.012, 0.012, S2, offen=0.25), *self._saum(w), *kn), 0.003

    def ober_uniform(self):
        h = self.hemd.kopie()
        arm = self.F.anteil(h, "upperarm", "lowerarm", "hand")
        h.m[:] = S2
        jacke = self.hemd.kopie().aufblasen(0.006)
        jacke = jacke.ohne(self._offen(jacke, lambda z: 0.004 + 0.07 * stufe(z, 1.12, 1.40)))
        jacke = jacke.ohne(np.where(np.abs(jacke.v[:, 0]) < 0.15, jacke.v[:, 2] - 1.425, -1))
        for s in "lr":
            jacke = self.buendchen(jacke, s, S3, 0.03, 0.003)
        schoss = self.rock(0.95, 0.80, 0.035, mat=S1, offen=0.05, off=0.02, reihen=8, n=96, stark=0.5)
        # Krawatte
        p, o = [], []
        for z in np.linspace(1.405, 1.08, 16):
            r = self.strahl(self.b_lage, 0, z) + 0.007
            p.append((0, 0.02 - r, z)); o.append((0, -1, 0))
        breit = np.interp(np.linspace(0, 1, 16), [0, .06, .1, .85, 1], [.014, .013, .011, .024, .003])
        kr = schlauch(p, breit, 10, S3, flach=0.16, oben=o).gewichte_von(self.rumpf, 4)
        kn = [self.F.fest(self.knopf(t, z, 0.008, 0.016), spine_01=.5, spine_02=.5) for z in (0.985, 1.04, 1.095) for t in (0.22, -0.22)]
        return plus(h, jacke, schoss, kr, self.kragen(0.042, 0.012, 0.012, S2, offen=0.22), *self._saum(jacke, S3, 0.003), *self._saum(schoss, S3, 0.003), *kn), 0.003

    def ober_samtjacke(self):
        h = self.hemd.kopie()
        arm = self.F.anteil(h, "upperarm", "lowerarm", "hand")
        h.m[:] = S2
        jacke = self.hemd.kopie().aufblasen(0.007)
        jacke = jacke.ohne(self._offen(jacke, lambda z: 0.03 + 0.05 * stufe(z, 1.0, 1.40)))
        jacke = jacke.ohne(np.where(np.abs(jacke.v[:, 0]) < 0.15, jacke.v[:, 2] - 1.425, -1))
        for s in "lr":
            jacke = self.buendchen(jacke, s, S3, 0.06, 0.006)
        schoss = self.rock(0.95, 0.62, 0.06, mat=S1, offen=0.55, off=0.02, reihen=12, n=96, stark=0.6)
        kr = self.kragen(0.055, 0.02, 0.022, S3, offen=0.6)
        kn = [self.F.fest(self.knopf(vz * 0.42, z, 0.009, 0.014), spine_02=.5, spine_03=.5) for z in (1.0, 1.06, 1.12, 1.18) for vz in (1, -1)]
        # Jabot
        jab = []
        for i in range(4):
            z = 1.40 - i * 0.032
            r = self.strahl(self.b_lage, 0, z)
            p = [(q * (0.022 + 0.005 * i), 0.02 - r - 0.012 - 0.004 * math.sin(q * 9 + i), z - 0.012 * abs(q)) for q in np.linspace(-1, 1, 14)]
            jab.append(schlauch(p, 0.016, 8, S2, flach=0.25, oben=(0, -1, 0.3)))
        return plus(h, jacke, schoss, kr, plus(*jab).gewichte_von(self.rumpf, 4), *self._saum(jacke, S3, 0.003), *self._saum(schoss, S3, 0.003), *kn), 0.003

    def _schliesse(self, z=1.405, breit=0.055):
        r = self.strahl(self.b_alles, 0, z) + 0.022
        y = 0.02 - r
        kette = schlauch([(q * breit, y + 0.018 * q * q, z - 0.012 * (1 - q * q)) for q in np.linspace(-1, 1, 16)], 0.0028, 6, METALL)
        knoepfe = []
        for vz in (1, -1):
            k = drehen(drehkoerper([(0.0001, 0.008), (0.009, 0.007), (0.016, 0.003), (0.016, -0.003)], 16, METALL), "X", 90)
            k.v += (vz * breit, y + 0.016, z)
            q = drehen(drehkoerper([(0.0001, 0.007), (0.005, 0.005), (0.007, 0)], 10, QUARZ), "X", 90)
            q.v += (vz * breit, y + 0.009, z)
            knoepfe += [k, q]
        return self.F.fest(plus(kette, *knoepfe), spine_05=1)

    def _kapuze_unten(self, mat=S1):
        """Zurückgeschlagene Kapuze im Nacken."""
        n, reihen = 48, 9
        v = []
        for i in range(reihen):
            q = i / (reihen - 1)
            for j in range(n):
                s = j / (n - 1) * 2 - 1
                t = math.pi + s * 2.0
                hinten = (1 - math.cos(t)) / 2
                r0 = 0.099 + 0.02 * abs(math.sin(t))
                a = q * math.pi
                bauch = 0.045 * hinten ** 1.5 + 0.012
                r = r0 + bauch * math.sin(a) + 0.03 * hinten * (1 - q)
                z = 1.462 + 0.022 * hinten - 0.075 * hinten * (1 - q) ** 1.3 - 0.02 * (1 - q) + 0.012 * math.sin(a) - 0.018 * (1 - hinten)
                z -= 0.05 * hinten ** 4 * math.sin(a) * math.exp(-(s * 3) ** 2)
                v.append((r * math.sin(t), 0.02 - r * math.cos(t) + 0.012 * hinten, z))
        x = self._gitter(np.array(v), reihen, n, False, mat)
        return self.F.fest(x, spine_05=0.8, neck_01=0.2)

    def umhang_reise(self):
        return plus(self.umhang(0.22, 2.2, 0.17, 0.034, 9, saat=0.6), self._kapuze_unten(), self._schliesse()), 0.005

    def umhang_turm(self):
        u = self.umhang(0.14, 2.45, 0.19, 0.036, 11, saat=1.7)
        kr = self.kragen(0.075, 0.030, 0.030, S2, offen=0.75, z0=1.425)
        s = self.umhang(1.20, 2.55, 0.012, 0.004, 6, S2, reihen=16, off=0.046)
        s.abstand(u, 0.009, 2)
        return plus(u, s, kr, self._schliesse(1.40, 0.062)), 0.004

    def umhang_mantel_lang(self):
        F = self.F
        h = self.hemd
        arm = F.anteil(h, "upperarm", "lowerarm", "hand")
        x = h.kopie().aufblasen(0.016)
        x.v += x.normalen() * (0.009 * stufe(x.v[:, 1], -0.02, 0.05) * (1 - np.clip(F.anteil(x, "lowerarm", "hand"), 0, 1)))[:, None]   # hinten Platz für den Taschenriemen
        x = x.ohne(self._offen(x, lambda z: 0.045 + 0.04 * stufe(z, 1.0, 1.40)))
        x = x.ohne(np.where(np.abs(x.v[:, 0]) < 0.15, x.v[:, 2] - 1.43, -1))
        for s in "lr":
            x = self.buendchen(x, s, S2, 0.07, 0.006)
        schoss = self.rock(0.96, 0.24, 0.13, mat=S1, offen=0.52, off=0.042, reihen=22, n=120, stark=0.62)
        kr = self.kragen(0.07, 0.024, 0.03, S2, offen=0.65)
        return plus(x, schoss, kr, *self._saum(x, S3, 0.0035), *self._saum(schoss, S3, 0.0035)), 0.005

    def guertel_leder(self):
        b = self.bund(0.972, 0.038, 0.011, LEDER, 0.002)
        tasche = plus(kiste((0.06, 0.03, 0.06), (0, 0, 0), LEDER, 0.25), kiste((0.064, 0.034, 0.028), (0, -0.002, 0.018), LEDER, 0.3))
        t = -1.0
        r = self.strahl(self.b_lage, t, 0.95) + 0.024
        drehen(tasche, "Z", math.degrees(t))
        tasche.v += (r * math.sin(t), 0.02 - r * math.cos(t), 0.945)
        self.F.fest(tasche, pelvis=1)
        return plus(b, self.schnalle(0.972, 0.017), tasche), 0.003

    def guertel_schaerpe(self):
        b = self.bund(0.985, 0.085, 0.012, S1, 0.005, 0.008, reihen=9)
        b.v += b.normalen() * (0.0025 * np.sin(b.v[:, 2] * 420 + 3 * np.sin(4 * b.v[:, 0] * 8)))[:, None]
        enden = []
        for d, l in ((0.0, 0.34), (0.05, 0.27)):
            p, o = [], []
            t = 1.15 + d
            for q in np.linspace(0, 1, 14):
                z = 0.97 - l * q
                r = self.strahl(self.b_lage, t, max(z, 0.86)) + 0.02 + 0.02 * q
                p.append((r * math.sin(t), 0.02 - r * math.cos(t), z)); o.append((math.sin(t), -math.cos(t), 0))
            enden.append(schlauch(p, np.linspace(0.018, 0.04, 14), 10, S1, flach=0.12, oben=o))
        knoten = drehkoerper([(0.0001, -.024), (.02, -.015), (.026, 0), (.02, .015), (.0001, .024)], 14, S1)
        r = self.strahl(self.b_lage, 1.17, 0.975) + 0.022
        knoten.v += (r * math.sin(1.17), 0.02 - r * math.cos(1.17), 0.975)
        e = self.haengend(plus(*enden, knoten), 0.95, 0.6, 0.6)
        return plus(b, e), 0.003

    def hals_schal(self):
        """Zwei Windungen mit Falten, die längs um den Hals laufen, vorn zwei Enden mit Fransen."""
        n, ring = 260, 64
        s, w = np.linspace(0, 1, n), np.linspace(0, TAU, ring, endpoint=False)
        t = -math.pi + s * TAU * 2.12          # Anfang und Ende liegen hinten, eins über dem anderen
        lage = stufe(s, 0.36, 0.60)            # hinten steigt die erste Windung in die zweite
        vorn = (1 + np.cos(t)) / 2
        z = 1.412 + 0.034 * lage + 0.028 * (1 - vorn) - 0.016 * vorn * (1 - lage) + 0.003 * np.sin(5 * t + 9 * s)
        r = np.array([self.strahl(self.b_rumpf, a, max(b, 1.44)) for a, b in zip(t, z)])
        r = np.convolve(np.pad(r, 8, mode="edge"), np.ones(17) / 17, "valid") + 0.040 - 0.012 * lage + 0.006 * np.sin(1.7 * t + 1)
        dick = 0.033 * np.sqrt(np.clip(np.minimum(s, 1 - s) / 0.03, 0.02, 1)) * (1 + 0.10 * np.sin(3.1 * t))
        lauf = 2.6 * np.sin(1.3 * t) + 1.1 * np.sin(2.9 * t + 2)   # Falten wandern langsam um den Querschnitt
        tal = lambda k, v, ph: np.abs(np.sin((w[None] * k + lauf[:, None] * v + ph) / 2)) ** 0.7
        f = dick[:, None] * (0.70 + 0.20 * tal(5, 1.0, 0) + 0.13 * tal(8, -0.8, 1.7) + 0.07 * tal(13, 1.5, 4))
        aus, hoch = f * np.cos(w)[None] * 0.80, f * np.sin(w)[None]
        R = r[:, None] + aus
        v = np.stack([R * np.sin(t)[:, None], 0.018 - R * np.cos(t)[:, None], z[:, None] + hoch], -1).reshape(-1, 3)
        i, j = (x.ravel() for x in np.meshgrid(np.arange(n - 1), np.arange(ring), indexing="ij"))
        e = lambda a, b: a * ring + b % ring
        tri = np.concatenate([np.stack([e(i, j), e(i + 1, j), e(i + 1, j + 1)], -1), np.stack([e(i, j), e(i + 1, j + 1), e(i, j + 1)], -1)])
        kn = len(self.F.knochen)
        teil = lambda v, tri, m: Teil(v, tri, np.zeros((len(v), kn), np.float32), np.full(len(tri), m), np.zeros((len(tri), 3, 2)))
        wickel = teil(v, tri, S3)
        c = v[tri]   # Außenseite nach außen
        mitte = np.stack([r * np.sin(t), 0.018 - r * np.cos(t), z], -1)[np.concatenate([i, i])]
        if (np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]) * (c.mean(1) - mitte)).sum() < 0:
            wickel.t = wickel.t[:, ::-1]
        enden = []
        for t0, lang, d, ph in ((0.36, 0.36, 0.022, 0.0), (-0.10, 0.27, 0.030, 2.2)):
            nq, nb = 60, 41
            q, b = np.linspace(0, 1, nq), np.linspace(-1, 1, nb)
            Q, Bq = np.meshgrid(q, b, indexing="ij")
            zz = 1.43 - lang * Q
            breit = np.interp(Q, [0, .2, 1], [.020, .040, .052])
            w0 = t0 * (0.5 + 0.5 * Q)
            grund = np.array([self.strahl(self.b_lage, t0 * (0.5 + 0.5 * a), min(1.43 - lang * a, 1.38)) for a in q])
            grund = np.convolve(np.pad(grund, 4, mode="edge"), np.ones(9) / 9, "valid")
            falte = 0.0085 * np.sin(Bq * 8.5 + ph + 0.9 * np.sin(Q * 3 + ph)) * (1.15 - 0.5 * Q) + 0.003 * np.sin(Bq * 17 + ph * 2 - Q * 2)
            rr = grund[:, None] + d + falte + 0.010 * (1 - Q) ** 4
            quer = Bq * breit
            p = np.stack([rr * np.sin(w0) + quer * np.cos(w0), 0.02 - rr * np.cos(w0) + quer * np.sin(w0), zz], -1).reshape(-1, 3)
            i, j = (x.ravel() for x in np.meshgrid(np.arange(nq - 1), np.arange(nb - 1), indexing="ij"))
            k = lambda a, c: a * nb + c
            tri = np.concatenate([np.stack([k(i, j), k(i + 1, j), k(i + 1, j + 1)], -1), np.stack([k(i, j), k(i + 1, j + 1), k(i, j + 1)], -1)])
            y = teil(p, tri, S3)
            m = q[i]
            y.m[np.isin((m * 100).astype(int), [*range(78, 83), *range(87, 91)]).repeat(2).reshape(-1, 2).T.ravel()] = S1
            if ((y.normalen() * (p - (0, 0.02, 0))).sum() < 0):
                y.t = y.t[:, ::-1]
            fransen = []
            for h in range(1, nb, 2):   # gedrehte Fransen am Saum
                a = p[k(nq - 1, h)]
                fransen.append(schlauch([a + (0.0015 * math.sin(h * 7 + u * 3), -0.001 * u, 0.004 - 0.034 * u) for u in np.linspace(0, 1, 5)], 0.0021, 5, S3))
            enden += [y, plus(*fransen)]
        wickel.gewichte_von(self.K, 6)
        return plus(wickel, plus(*enden).gewichte_von(self.rumpf, 6)), 0

    def hals_kette_quarz(self):
        p = []
        for t in np.linspace(-math.pi, math.pi, 64, endpoint=False):
            vorn = (1 + math.cos(t)) / 2
            z = 1.435 - 0.13 * vorn ** 3
            r = self.strahl(self.b_lage, t, z) + 0.004
            p.append((r * math.sin(t), 0.02 - r * math.cos(t), z))
        k = schlauch(p, 0.0016, 6, METALL, zu=True)
        r = self.strahl(self.b_lage, 0, 1.285) + 0.012
        q = drehkoerper([(0.0001, 0.024), (0.010, 0.006), (0.008, -0.004), (0.0001, -0.022)], 6, QUARZ, (0, 0.02 - r, 1.285))
        f = drehkoerper([(0.004, 0.026), (0.0112, 0.0085), (0.0112, 0.004)], 6, METALL, (0, 0.02 - r, 1.285))
        return plus(k, q, f).gewichte_von(self.rumpf, 4), 0

    def _handschuh(self, fingerlos):
        F = self.F
        k = F.koerper.verschweisst()
        x = k.nur(F.anteil(k, "hand", *FINGER) > 0.3)
        if fingerlos:
            spitzen = [f"{f}_02" for f in FINGER if f != "thumb"] + [f"{f}_03" for f in FINGER]
            x = x.nur(F.anteil(x, *spitzen) < 0.45)
        x.glaetten(2, 0.4).aufblasen(0.0022)
        x.m[:] = LEDER
        st = []
        for s in "lr":
            h, e = F.u[f"hand_{s}"], F.u[f"lowerarm_{s}"]
            d = (e - h) / np.linalg.norm(e - h)
            p = [h + d * q for q in np.linspace(-0.012, 0.055, 8)]
            st.append(schlauch(p, np.linspace(0.031, 0.046, 8), 24, LEDER, flach=0.86, oben=(0, -1, 0)).nur())
            st[-1] = st[-1].nur(np.arange(len(st[-1].v)) < 8 * 24)
            F.fest(st[-1], **{f"lowerarm_{s}": 0.6, f"hand_{s}": 0.4})
        return plus(x, *st), 0.0018

    def handschuhe_fingerlos(self):
        return self._handschuh(True)

    def handschuhe_leder(self):
        return self._handschuh(False)

    def beine_reisehose(self):
        x = self.hose_roh.kopie()
        return x.faerben(x.v[:, 2] - 1.05, S2), 0.002

    def beine_kniehose(self):
        x = self.hose_roh.ohne(0.475 - self.hose_roh.v[:, 2])
        x = x.faerben(0.505 - x.v[:, 2], S2)
        x.v += x.normalen() * (0.004 * (x.v[:, 2] < 0.504))[:, None]
        return plus(x, self.beinhuelle(0.09, 0.56, 0.0035, S2)), 0.002

    def beine_samthose(self):
        x = self.hose_roh.kopie()
        tief = 0.5 * stufe(-x.v[:, 2], -0.85, -0.6)
        g = x.kopie().glaetten(30, 0.5)
        x.v = x.v * (1 - tief[:, None]) + g.v * tief[:, None]
        x.abstand(self.K, 0.006, 1)
        aussen = x.normalen()[:, 0] * np.sign(x.v[:, 0]) > 0.5
        return x.faerben(np.where(aussen, 0.010 - np.abs(x.v[:, 1] - 0.018), -0.01), S3), 0.002

    def beine_rock(self):
        r = self.rock(1.03, 0.50, 0.10, falten=26, tiefe=0.020, mat=S1, n=260, reihen=16, off=0.004)
        z = r.v[r.t][:, :, 2].mean(1)
        r.m[(z > 0.535) & (z < 0.56)] = S2
        return plus(self.bund(1.03, 0.035, 0.007, S2), r, self.beinhuelle(0.09, 0.86, 0.003, S3)), 0.003

    def schuhe_halbschuhe(self):
        return self.schuh(), 0.0

    def schuhe_stiefel(self):
        o = self.schaft(0.285, 0.007)
        kr = self.schaft(0.292, 0.013, S3, unten=0.250)
        riemen = self.schaft(0.150, 0.011, LEDER, unten=0.128)
        return plus(self.schuh(), o, kr, riemen), 0.003

    def schuhe_reitstiefel(self):
        o = self.schaft(0.435, 0.006)
        kr = self.schaft(0.440, 0.011, S3, unten=0.395)
        return plus(self.schuh(), o, kr), 0.003

    def _tasche(self, gross, mat, notiz=False):
        p, o = [], []
        for t in np.linspace(0, TAU, 72, endpoint=False):
            z = 1.175 - 0.265 * math.sin(t)
            r = self.strahl(self.b_lage, t, z) + 0.014
            p.append((r * math.sin(t), 0.02 - r * math.cos(t), z)); o.append((math.sin(t), -math.cos(t), 0.25))
        p = np.array(p)
        for _ in range(4):
            p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
        riemen = schlauch(p, 0.017, 8, LEDER, flach=0.14, oben=np.array(o), zu=True).gewichte_von(self.rumpf, 4)
        th = math.pi / 2 - 0.42
        r = self.strahl(self.b_lage, th, 0.90) + gross[0] / 2 + 0.014
        b = plus(kiste(gross, (0, 0, 0), mat, 0.22),
                 kiste((gross[0] + 0.006, gross[1] + 0.006, gross[2] * 0.62), (0.003, 0, gross[2] * 0.21), LEDER, 0.2),
                 kiste((0.008, 0.02, 0.03), (gross[0] / 2 + 0.006, 0, -gross[2] * 0.10), METALL, 0.2))
        if notiz:
            b = plus(b, kiste((gross[0] * .5, gross[1] * .9, 0.05), (0, 0, gross[2] / 2 + 0.008), S2, 0.05))
        drehen(b, "Z", math.degrees(th) - 90)
        b.v += (r * math.sin(th), 0.02 - r * math.cos(th), 0.86)
        return plus(riemen, self.F.fest(b, pelvis=0.75, thigh_l=0.25)), 0

    def tasche_umhaenge(self):
        return self._tasche((0.065, 0.22, 0.17), LEDER)

    def tasche_notenmappe(self):
        return self._tasche((0.035, 0.27, 0.20), S1, True)

    # --- Kopf ----------------------------------------------------------------------------
    def kopf_reisemuetze(self):
        x = drehkoerper([(0.086, 0), (0.093, 0.012), (0.120, 0.03), (0.126, 0.048), (0.112, 0.066), (0.07, 0.080), (0.02, 0.085), (0.0001, 0.086)], 48, S1,
                        (0, 0.012, 1.630), (0.94, 1.16))
        x.v[:, 2] += 0.10 * (0.012 - x.v[:, 1]) * -1 * 0.8 + 0.004 * rausch(x.v, 30, 2)
        x.v[:, 1] += 0.02 * stufe(x.v[:, 2], 1.65, 1.71)
        band = drehkoerper([(0.0885, -0.004), (0.0905, 0.006), (0.0905, 0.016), (0.088, 0.02)], 48, S2, (0, 0.012, 1.626), (0.94, 1.16))
        band.v[:, 2] += -0.08 * (0.012 - band.v[:, 1])
        schirm = []
        for i, q in enumerate(np.linspace(0, 1, 6)):
            for a in np.linspace(-1.1, 1.1, 25):
                r = 1 + 0.42 * q * math.cos(a * 1.35)
                schirm.append((0.088 * .94 * math.sin(a) * (1 + .05 * q), 0.012 - 0.088 * 1.16 * math.cos(a) * r, 1.622 - 0.010 - 0.026 * q ** 1.4 + 0.012 * math.sin(a) ** 2))
        s = self._gitter(np.array(schirm), 6, 25, False, S1)
        kn = drehkoerper([(0.0001, 0.006), (0.009, 0.003), (0.01, -0.002)], 12, S2, (0, 0.03, 1.722))
        return self.kopfteil(plus(x, band, s, kn)), 0.003

    def _hut(self, krempe, krone, welle=0.0, z=1.632):
        pr = [(0.084, 0.0)] + [(0.084 + (krempe - 0.084) * q, -0.004 * q + 0.016 * q ** 3) for q in np.linspace(0.05, 1, 9)]
        k = drehkoerper(pr[::-1], 64, S1, (0, 0.012, z), (0.95, 1.12))
        a = np.arctan2(k.v[:, 0], -k.v[:, 1])
        q = stufe(np.hypot(k.v[:, 0], k.v[:, 1]), 0.09, krempe)
        k.v[:, 2] += welle * q * np.cos(2 * a + 0.5)
        c = drehkoerper(krone, 48, S1, (0, 0.012, z), (0.95, 1.12))
        b = drehkoerper([(0.088, 0.003), (0.0885, 0.028), (0.086, 0.030)], 48, S2, (0, 0.012, z), (0.95, 1.12))
        return k, c, b

    def kopf_spitzhut(self):
        pr = [(0.0865 * (1 - q) ** 0.85 + 0.002, 0.30 * q) for q in np.linspace(0, 1, 22)]
        k, c, b = self._hut(0.185, pr, 0.012)
        h = np.clip((c.v[:, 2] - 1.632) / 0.30, 0, 1)
        c.v[:, 1] += 0.10 * h ** 2.4
        c.v[:, 2] -= 0.075 * h ** 4
        c.v[:, 0] += 0.03 * h ** 3
        c.v += c.normalen() * (0.006 * np.sin(h * 26) * stufe(h, 0.15, 0.4) * (1 - h))[:, None]
        s = self.schnalle(1.0, 0)
        s.v -= s.v.mean(0)
        s.v = s.v * 0.7 + (0.0, 0.012 - 0.0885 * 1.12 - 0.004, 1.648)
        return self.kopfteil(plus(k, c, b, s)), 0.003

    def kopf_federhut(self):
        pr = [(0.0865, 0), (0.087, 0.03), (0.082, 0.065), (0.068, 0.084), (0.04, 0.080), (0.0001, 0.074)]
        k, c, b = self._hut(0.17, pr, 0.028)
        f = []
        for d in (0, 1):
            p = [(0.085 + 0.02 * q + 0.03 * math.sin(q * 2.2), 0.0 + (0.21 - 0.05 * d) * q, 1.66 + 0.12 * math.sin(q * 2.4 + d * .2)) for q in np.linspace(0, 1, 26)]
            breit = np.interp(np.linspace(0, 1, 26), [0, .15, .6, 1], [.003, .020, .026, .002]) * (1 - .25 * d)
            breit = breit * (1 - 0.12 * (np.arange(26) % 3 == 0))
            f.append(schlauch(p, breit, 8, S3 if d == 0 else S2, flach=0.08, oben=(1, 0, 0.2)))
        return self.kopfteil(plus(k, c, b, *f)), 0.003

    def kopf_kapuze(self):
        n, reihen = 56, 20
        v = []
        for i in range(reihen):
            q = i / (reihen - 1)
            y = -0.088 + 0.255 * q
            r = math.sqrt(max(1 - max(q - 0.32, 0) ** 2 / 0.68 ** 2, 0)) if q > 0.32 else 0.965 + 0.035 * math.sin(q / 0.32 * math.pi / 2)
            for j in range(n):
                a = TAU * j / n
                sx, sz = math.sin(a), math.cos(a)
                rx = 0.112 * r
                ro = 0.128 * r if sz > 0 else (0.155 - 0.02 * q) * r
                spitze = 0.022 * max(sz, 0) ** 6 * (1 - q)
                x = rx * math.copysign(abs(sx) ** 0.85, sx)
                z = 1.585 - 0.05 * q ** 2 + ro * sz + spitze
                vor = -0.03 * max(sz, 0) ** 2 * (1 - q) ** 2 + 0.055 * max(-sz, 0) ** 1.5 * (1 - q)
                v.append((x, y + vor, z))
        k = self._gitter(np.array(v), reihen, n, True, S1)
        m = k.v.mean(0)
        if ((k.v - m) * k.normalen()).sum() < 0:
            k.t = k.t[:, ::-1]
        ii = np.repeat(np.arange(reihen), n)
        k.v += k.normalen() * (0.004 * rausch(k.v, 14, 9))[:, None]
        k.m[(ii[k.t] <= 2).all(1)] = S2
        g = stufe(-k.v[:, 2], -1.53, -1.45)
        self.F.fest(k, head=1)
        k.w[:, self.F.nr["head"]] = 1 - 0.75 * g
        k.w[:, self.F.nr["spine_05"]] = 0.75 * g
        s = self.umhang(1.29, 2.72, 0.008, 0.002, 5, S1, reihen=16, off=0.040)
        s.m[:] = S1
        return plus(k, s), 0.004

    def gesicht_runde_brille(self):
        l, r = self.augen[1], self.augen[0]
        y = min(l[1], r[1]) - 0.022
        teile = []
        for a in (l, r):
            c = np.array((a[0] * 1.06, y, a[2] - 0.002))
            p = [c + (0.0225 * math.cos(q), 0.004 * abs(math.cos(q)) * 0, 0.0215 * math.sin(q)) for q in np.arange(40) * TAU / 40]
            teile.append(schlauch(p, 0.0013, 8, METALL, oben=(0, 1, 0), zu=True))
            g = [c] + p
            teile.append(Teil(g, [(0, 1 + (j + 1) % 40, 1 + j) for j in range(40)], np.zeros((41, 1)), np.full(40, GLAS)))
            vz = np.sign(a[0])
            b = [c + (vz * 0.0225, 0, 0.004), (vz * 0.074, y + 0.018, a[2] + 0.004), (vz * 0.0805, y + 0.06, a[2] + 0.004), (vz * 0.0805, y + 0.098, a[2] - 0.002), (vz * 0.078, y + 0.112, a[2] - 0.022)]
            teile.append(schlauch(b, 0.0013, 6, METALL))
        s = [(x, y - 0.002 - 0.003 * (1 - (x / 0.012) ** 2), l[2] + 0.004 + 0.004 * (1 - (x / 0.012) ** 2)) for x in np.linspace(-0.0115, 0.0115, 10)]
        teile.append(schlauch(s, 0.0014, 6, METALL))
        return self.kopfteil(plus(*teile)), 0

    def gesicht_halbmaske(self):
        g = self.F.gesicht
        i = np.bincount(g.m).argmax()
        x = g.nur(maske_t=g.m == i).verschweisst()
        z0 = self.augen[0][2]
        c = np.array([0, 0.01, z0])
        winkel = np.abs(np.arctan2(x.v[:, 0], -(x.v[:, 1] - c[1])))
        band = (x.v[:, 2] < z0 + 0.030 + 0.012 * np.cos(winkel * 3)) & (x.v[:, 2] > z0 - 0.020 - 0.012 * np.exp(-(x.v[:, 0] / 0.018) ** 2)) & (winkel < 1.05)
        auge = np.zeros(len(x.v), bool)
        for a in self.augen:
            auge |= ((x.v[:, 0] - a[0]) / 0.0195) ** 2 + ((x.v[:, 2] - a[2]) / 0.0125) ** 2 < 1
        assert (band & ~auge).any(), (z0, x.v.min(0), x.v.max(0))
        x = x.nur(band & ~auge & (x.v[:, 1] < 0))
        x.glaetten(6, 0.5).aufblasen(0.004)
        x.m[:] = S1
        x.uv[:] = 0
        return self.kopfteil(plus(x, *self._saum(x, METALL, 0.0014))), 0.0015


STUECKE = ["ober_reisehemd", "ober_strickpulli", "ober_weste", "ober_uniform", "ober_samtjacke", "umhang_reise", "umhang_turm",
           "umhang_mantel_lang", "guertel_leder", "guertel_schaerpe", "hals_schal", "hals_kette_quarz", "handschuhe_fingerlos",
           "handschuhe_leder", "beine_reisehose", "beine_kniehose", "beine_samthose", "beine_rock", "schuhe_halbschuhe",
           "schuhe_stiefel", "schuhe_reitstiefel", "tasche_umhaenge", "tasche_notenmappe", "kopf_reisemuetze", "kopf_spitzhut",
           "kopf_federhut", "kopf_kapuze", "gesicht_runde_brille", "gesicht_halbmaske"]

FARBEN = {"Stoff1": (.10, .14, .30), "Stoff2": (.75, .68, .52), "Stoff3": (.55, .40, .10), "Leder": (.16, .08, .04), "Metall": (.9, .65, .25),
          "Haut": (.62, .40, .28), "Haar": (.62, .40, .28), "Glas": (.6, .8, .9), "Quarz": (1, .75, .3)}


def vorschau(gruppen, datei, breite=2400, hoehe=1000, ortho=None, z=0.86, engine="BLENDER_WORKBENCH", abstand=1.0):
    """gruppen: Liste von (Teile, Drehung, Höhe der Bildmitte)."""
    s = bpy.context.scene
    for o in list(s.objects):
        o.hide_render = True
    x = 0
    for teile, rot in gruppen:
        for p, dicke, mats in teile:
            q = p.kopie()
            drehen(q, "Z", rot)
            q.v[:, 0] += x
            ob = FIG.schreiben(q, "vorschau", None, dicke, mats)
            ob.parent = None
            ob.modifiers.clear()
        x += abstand
    for n, f in FARBEN.items():
        if n in bpy.data.materials:
            bpy.data.materials[n].diffuse_color = (*f, 1)
    c = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", c)
    s.collection.objects.link(co)
    c.type = "ORTHO"
    c.ortho_scale = ortho or x
    co.location = ((x - abstand) / 2, -10, z)
    co.rotation_euler = (math.pi / 2, 0, 0)
    s.camera = co
    s.render.engine = engine
    s.render.resolution_x, s.render.resolution_y = breite, hoehe
    s.display.shading.light = "STUDIO"
    s.display.shading.color_type = "MATERIAL"
    s.display.shading.show_cavity = True
    s.display.shading.show_shadows = True
    s.render.film_transparent = False
    if s.world is None:
        s.world = bpy.data.worlds.new("w")
    s.display.shading.background_type = "VIEWPORT"
    s.display.shading.background_color = (.35, .37, .42)
    s.render.filepath = str(ORDNER / datei)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    arg = dict(a.split("=") if "=" in a else (a, "1") for a in sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else {}
    FIG = Figur()
    S = Schrank(FIG)
    print("FIG Basis fertig", flush=True)
    nur = arg.get("nur", "").split(",") if arg.get("nur") else STUECKE
    fertig = {}
    for n in nur:
        try:
            x, dicke = getattr(S, n)()
            assert np.isfinite(x.v).all() and x.w.shape[1] == len(FIG.knochen), "Gewichte/Zahlen"
            fertig[n] = (x, dicke, MATERIALIEN)
            print("FIG", n, len(x.v), len(x.t), x.v.min(0).round(2), x.v.max(0).round(2), flush=True)
        except Exception as e:
            import traceback
            print("FIG FEHLER", n, repr(e), traceback.format_exc().replace("\n", " | ")[-700:], flush=True)
    k = (S.koerper(), 0, MATERIALIEN)
    gm = FIG.gesicht.kopie()
    gm.m[:] = HAUT
    kopf = (gm, 0, MATERIALIEN)
    if "aus" in arg:
        for n, (x, d, m) in fertig.items():
            FIG.schreiben(x, "SK_" + n, arg["aus"], d, m)
        for n in ("Schmal", "Mittel", "Kraeftig"):   # gleiche Hände, die Statur macht der Code über die Breite
            FIG.schreiben(k[0], "SK_Body_" + n, arg["aus"])
    if "bild" in arg:
        g = lambda *n: [k, kopf] + [fertig[i] for i in n if i in fertig]
        A = g("ober_strickpulli", "umhang_reise", "guertel_leder", "beine_reisehose", "schuhe_stiefel", "tasche_umhaenge", "hals_schal")
        vorschau([(A, 0), (A, 90), (A, 180), (g("ober_reisehemd", "beine_kniehose", "schuhe_halbschuhe", "guertel_schaerpe", "hals_kette_quarz", "kopf_reisemuetze", "handschuhe_fingerlos"), 0),
                  (g("ober_weste", "beine_rock", "schuhe_stiefel", "gesicht_runde_brille", "guertel_leder"), 0)], "k1.png", abstand=1.15)
        B = g("ober_uniform", "umhang_turm", "beine_samthose", "schuhe_reitstiefel", "kopf_spitzhut")
        vorschau([(B, 0), (B, 180), (g("ober_samtjacke", "beine_samthose", "schuhe_reitstiefel", "kopf_federhut", "handschuhe_leder"), 0),
                  (g("ober_reisehemd", "umhang_mantel_lang", "beine_reisehose", "schuhe_halbschuhe", "gesicht_halbmaske", "tasche_notenmappe"), 0),
                  (g("ober_strickpulli", "kopf_kapuze", "umhang_reise", "beine_reisehose", "schuhe_stiefel"), 0)], "k2.png", abstand=1.15)
