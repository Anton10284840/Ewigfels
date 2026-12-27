"""
Treffer-Bewegungen der Spielfigur als eigene Schlüsselposen (Gradangaben je Gelenk) -> Saved/Treffer/<Name>.json, dazu Vorschau als Strichfigur.
  python Scripts/Tools/treffer_posen.py [vorschau.png]      Einlesen in Unreal: Scripts/Python/build_treffer.py
Skelett (Saved/Treffer/skelett.json) schreibt build_treffer.py. Achsen: x links, y vorn, z oben; der Körper bleibt am Ort, den Weg macht die Kapsel.
"""
import json
import sys

import numpy as np

BILDRATE = 30
D = json.load(open("Saved/Treffer/skelett.json"))
KNOCHEN, ELTERN = D["knochen"], D["eltern"]
SPALTEN = ("neig dreh kipp z  beuge twist seite  kopf kdreh  "
           "hl al kl  hr ar kr  fuss  sl bl el  sr br er  ikl ikr flx fly flz frx fry frz  ruhe").split()
"""neig: Rumpf nach hinten (90 = Rücken, -90 = Bauch), dreh/kipp: um die Hochachse/seitlich, z: Hüfthöhe oder None = Rumpf liegt auf,
beuge/twist/seite: Wirbelsäule (+ = einrollen), kopf: + = Kinn zur Brust, h/a/k: Hüfte beugen/abspreizen, Knie beugen (l, r), fuss: Zehen strecken,
s/b/e: Arm heben nach vorn, abspreizen, Ellbogen beugen (l, r), ik: Fuß steht am Platz (Versatz zur Grundstellung), ruhe: Anteil Grundstellung"""


HAENDE = ZUSATZ = None      # Haken für leute_posen.py: Handziele, dauernde Kleinbewegung


def k(t, **w):
    return t, w


# Zeiten und Haltungen nach Beobachtung: Schlag, Flug mit nachhängenden Gliedern, Aufprall auf dem Rücken, Beine schlagen hoch, liegen, über die Schulter auf die Füße
POSEN = {
    "Wurf": [
        k(0.00, z=90, ruhe=1, ikl=1, ikr=1),
        k(0.07, neig=10, z=88, beuge=42, kopf=30, hl=22, kl=18, hr=10, kr=22, al=6, ar=8, sl=38, bl=22, el=25, sr=48, br=26, er=20, ruhe=0.15, ikl=0.6, ikr=0.5, dreh=6),
        k(0.20, neig=34, z=92, beuge=48, kopf=34, hl=48, kl=24, hr=30, kr=34, al=8, ar=12, fuss=25, sl=78, bl=18, el=14, sr=88, br=24, er=12, dreh=10, twist=8),
        k(0.40, neig=62, z=84, beuge=36, kopf=22, hl=52, kl=30, hr=34, kr=48, al=10, ar=16, fuss=35, sl=98, bl=26, el=16, sr=108, br=34, er=20, dreh=12, twist=12, kipp=6),
        k(0.60, neig=84, z=46, beuge=20, kopf=26, hl=48, kl=34, hr=34, kr=56, al=12, ar=18, fuss=35, sl=112, bl=40, el=24, sr=122, br=48, er=30, dreh=12, twist=10, kipp=8),
        k(0.68, neig=92, beuge=22, kopf=30, hl=54, kl=30, hr=42, kr=52, al=12, ar=18, fuss=30, sl=112, bl=54, el=30, sr=118, br=60, er=34, dreh=12, twist=6, kipp=5),
        k(0.84, neig=112, beuge=34, kopf=4, hl=84, kl=16, hr=70, kr=34, al=12, ar=20, fuss=20, sl=128, bl=66, el=22, sr=138, br=70, er=26, dreh=14, kipp=3),
        k(1.02, neig=110, beuge=30, kopf=-4, hl=88, kl=28, hr=72, kr=46, al=14, ar=22, fuss=22, sl=126, bl=72, el=26, sr=134, br=74, er=30, dreh=16, kipp=2),
        k(1.22, neig=97, beuge=14, kopf=-6, hl=54, kl=62, hr=34, kr=52, al=14, ar=24, fuss=24, sl=112, bl=74, el=34, sr=120, br=76, er=40, dreh=17),
        k(1.36, neig=90, beuge=4, kopf=2, hl=36, kl=70, hr=8, kr=16, al=12, ar=20, fuss=28, sl=100, bl=74, el=40, sr=108, br=76, er=46, dreh=17),
        k(1.62, neig=90, beuge=6, kopf=10, hl=38, kl=74, hr=10, kr=20, al=12, ar=18, fuss=26, sl=88, bl=66, el=46, sr=96, br=70, er=54, dreh=16),
        k(1.80, neig=104, beuge=40, kopf=36, hl=104, kl=100, hr=92, kr=104, al=8, ar=10, fuss=18, sl=96, bl=40, el=90, sr=104, br=44, er=94, dreh=12),
        k(1.96, neig=160, beuge=62, kopf=48, hl=122, kl=106, hr=112, kr=112, al=8, ar=10, fuss=10, sl=140, bl=34, el=116, sr=144, br=36, er=118, dreh=8),
        k(2.10, neig=226, beuge=60, kopf=42, hl=118, kl=112, hr=112, kr=122, al=8, ar=10, fuss=0, sl=142, bl=26, el=104, sr=146, br=30, er=104, dreh=5),
        k(2.24, neig=296, z=50, beuge=46, kopf=14, hl=112, kl=122, hr=96, kr=126, al=8, ar=10, sl=104, bl=20, el=36, sr=100, br=24, er=34, dreh=3, ikl=0.5, ikr=0.4, fry=-16),
        k(2.40, neig=322, z=48, beuge=34, kopf=-8, hl=106, kl=122, hr=84, kr=116, al=8, ar=8, sl=78, bl=18, el=26, sr=54, br=26, er=50, ikl=1, ikr=1, fry=-16),
        k(2.62, neig=342, z=72, beuge=22, kopf=-8, hl=60, kl=70, hr=50, kr=70, al=6, ar=6, sl=34, bl=20, el=36, sr=26, br=26, er=52, ikl=1, ikr=1, fry=-8, ruhe=0.25),
        k(2.90, neig=360, z=90, ruhe=1, ikl=1, ikr=1),
    ],
    "Sturz": [
        k(0.00, z=90, ruhe=1, ikl=1, ikr=1),
        k(0.07, neig=-8, z=90, beuge=-34, kopf=-34, hl=-6, kl=16, hr=-14, kr=26, al=6, ar=8, sl=-22, bl=26, el=26, sr=-30, br=32, er=22, ruhe=0.15, ikl=0.6, ikr=0.5, dreh=-6),
        k(0.20, neig=-36, z=96, beuge=-36, kopf=-36, hl=-18, kl=36, hr=-6, kr=48, al=8, ar=12, fuss=40, sl=-34, bl=36, el=18, sr=-40, br=44, er=20, dreh=-10, twist=-8),
        k(0.42, neig=-74, z=88, beuge=-30, kopf=-34, hl=-24, kl=48, hr=-10, kr=34, al=10, ar=16, fuss=45, sl=-10, bl=48, el=24, sr=-18, br=56, er=28, dreh=-12, twist=-12, kipp=-5),
        k(0.60, neig=-94, z=46, beuge=-24, kopf=-28, hl=-20, kl=44, hr=-8, kr=30, al=10, ar=16, fuss=45, sl=52, bl=52, el=50, sr=44, br=60, er=46, dreh=-12, twist=-8, kipp=-6),
        k(0.68, neig=-101, beuge=-24, kopf=-26, hl=-20, kl=52, hr=-10, kr=40, al=10, ar=16, fuss=45, sl=88, bl=54, el=66, sr=80, br=62, er=60, dreh=-12, kipp=-4),
        k(0.84, neig=-116, beuge=-34, kopf=-34, hl=-24, kl=82, hr=-14, kr=64, al=12, ar=18, fuss=40, sl=112, bl=56, el=72, sr=104, br=64, er=66, dreh=-13),
        k(1.02, neig=-108, beuge=-26, kopf=-30, hl=-18, kl=74, hr=-8, kr=76, al=12, ar=18, fuss=40, sl=116, bl=56, el=74, sr=108, br=64, er=70, dreh=-14),
        k(1.22, neig=-93, beuge=-10, kopf=-20, hl=0, kl=30, hr=6, kr=34, al=12, ar=20, fuss=50, sl=112, bl=56, el=80, sr=104, br=62, er=76, dreh=-14),
        k(1.36, neig=-90, beuge=-4, kopf=-14, hl=2, kl=6, hr=14, kr=22, al=12, ar=24, fuss=55, sl=108, bl=54, el=86, sr=100, br=60, er=82, dreh=-14),
        k(1.60, neig=-90, beuge=-4, kopf=-12, hl=2, kl=8, hr=18, kr=28, al=12, ar=26, fuss=55, sl=100, bl=50, el=96, sr=92, br=54, er=94, dreh=-13),
        k(1.84, neig=-68, z=36, beuge=-8, kopf=-22, hl=10, kl=62, hr=52, kr=84, al=10, ar=20, fuss=30, sl=76, bl=30, el=34, sr=72, br=30, er=34, dreh=-9),
        k(2.06, neig=-52, z=50, beuge=12, kopf=-18, hl=52, kl=104, hr=100, kr=112, al=8, ar=12, fuss=10, sl=74, bl=18, el=14, sr=66, br=22, er=20, dreh=-4, ikr=0.8, ikl=0.3, fly=-30, flz=3, fry=10),
        k(2.26, neig=-34, z=54, beuge=24, kopf=-10, hl=76, kl=112, hr=92, kr=108, al=8, ar=8, sl=58, bl=18, el=24, sr=48, br=24, er=48, ikl=1, ikr=1, fly=-20, fry=6),
        k(2.50, neig=-14, z=76, beuge=18, kopf=-6, hl=50, kl=62, hr=46, kr=60, al=6, ar=6, sl=28, bl=18, el=34, sr=24, br=24, er=50, ikl=1, ikr=1, fly=-6, ruhe=0.3),
        k(2.75, z=90, ruhe=1, ikl=1, ikr=1),
    ],
    "Taumeln": [
        k(0.00, z=90, ruhe=1, ikl=1, ikr=1),
        k(0.07, neig=8, z=87, beuge=-8, twist=30, seite=8, kopf=22, kdreh=-20, sl=30, bl=40, el=46, sr=-26, br=52, er=30, ikl=1, ikr=0.9, fry=-6, frz=5, ruhe=0.1),
        k(0.20, neig=17, z=84, beuge=-14, twist=46, seite=14, kopf=-6, kdreh=-26, sl=52, bl=62, el=52, sr=-34, br=70, er=24, dreh=14, ikl=1, ikr=1, fry=-30, frz=9, frx=-4),
        k(0.34, neig=12, z=80, beuge=8, twist=34, seite=12, kopf=14, kdreh=-14, sl=46, bl=48, el=60, sr=-14, br=60, er=36, dreh=14, ikl=1, ikr=1, fry=-42, frx=-6, flz=4, fly=-6),
        k(0.52, neig=-6, z=77, beuge=30, twist=12, seite=6, kopf=18, kdreh=-4, sl=36, bl=26, el=70, sr=14, br=36, er=54, dreh=8, ikl=1, ikr=1, fry=-40, frx=-6, fly=-14, flz=5),
        k(0.72, neig=-8, z=81, beuge=26, twist=4, kopf=2, sl=24, bl=20, el=54, sr=16, br=26, er=56, dreh=3, ikl=1, ikr=1, fry=-22, frz=4, fly=-6, ruhe=0.3),
        k(1.00, z=90, ruhe=1, ikl=1, ikr=1),
    ],
    "Stolpern": [
        k(0.00, z=90, ruhe=1, ikl=1, ikr=1),
        k(0.07, neig=-10, z=88, beuge=-26, twist=-14, kopf=-34, sl=-24, bl=34, el=34, sr=-34, br=42, er=26, ikl=1, ikr=0.9, fry=10, frz=8, ruhe=0.1),
        k(0.20, neig=-20, z=84, beuge=-20, twist=-20, kopf=-26, kdreh=10, sl=-30, bl=56, el=30, sr=-20, br=66, er=30, ikl=1, ikr=1, fry=40, frz=12),
        k(0.36, neig=-26, z=76, beuge=20, twist=-8, kopf=6, sl=26, bl=48, el=44, sr=36, br=52, er=40, ikl=1, ikr=1, fry=58, fly=4, flz=6),
        k(0.54, neig=-22, z=74, beuge=32, twist=4, kopf=10, sl=44, bl=28, el=52, sr=40, br=34, er=56, ikl=1, ikr=1, fry=48, fly=18, flz=8),
        k(0.74, neig=-10, z=81, beuge=22, kopf=0, sl=24, bl=20, el=48, sr=20, br=26, er=56, ikl=1, ikr=1, fry=20, frz=4, fly=8, ruhe=0.3),
        k(1.00, z=90, ruhe=1, ikl=1, ikr=1),
    ],
    # Anrempeln: Leute weichen mit zwei Schritten zurück oder zur Seite, die Hände gehen kurz hoch; die Spielfigur schiebt die Schulter vor
    "Zurueck": [
        k(0.00, z=90, ruhe=1, ikl=1, ikr=1),
        k(0.10, neig=7, z=88, beuge=-6, twist=10, kopf=14, kdreh=-8, sl=26, bl=22, el=62, sr=18, br=26, er=66, ikl=1, ikr=1, fry=-8, frz=8, ruhe=0.1),
        k(0.24, neig=9, z=85, beuge=2, twist=14, kopf=8, kdreh=-10, sl=44, bl=22, el=88, sr=36, br=26, er=92, ikl=1, ikr=1, fry=-30, frx=-4, dreh=5),
        k(0.42, neig=3, z=85, beuge=10, twist=8, kopf=4, kdreh=-6, sl=42, bl=18, el=84, sr=36, br=20, er=88, ikl=1, ikr=1, fry=-28, frx=-4, fly=-14, flz=8, dreh=4),
        k(0.60, neig=-2, z=87, beuge=8, twist=3, kopf=2, sl=28, bl=14, el=60, sr=24, br=16, er=62, ikl=1, ikr=1, fry=-12, frz=5, fly=-10, ruhe=0.35),
        k(0.90, z=90, ruhe=1, ikl=1, ikr=1),
    ],
    "Seite_Links": [
        k(0.00, z=90, ruhe=1, ikl=1, ikr=1),
        k(0.10, kipp=5, z=88, seite=-8, twist=12, kopf=6, kdreh=14, sl=14, bl=34, el=48, sr=22, br=16, er=64, ikl=1, ikr=1, flx=10, flz=8, ruhe=0.1),
        k(0.24, kipp=7, z=84, seite=-4, twist=16, kopf=4, kdreh=16, sl=20, bl=40, el=58, sr=38, br=16, er=88, ikl=1, ikr=1, flx=32, frx=2),
        k(0.42, kipp=2, z=85, seite=5, twist=10, kopf=4, kdreh=10, sl=22, bl=26, el=62, sr=34, br=14, er=80, ikl=1, ikr=1, flx=26, frx=14, frz=8),
        k(0.60, z=88, seite=3, twist=4, kdreh=4, sl=14, bl=16, el=44, sr=20, br=12, er=54, ikl=1, ikr=1, flx=10, flz=4, frx=8, ruhe=0.4),
        k(0.88, z=90, ruhe=1, ikl=1, ikr=1),
    ],
    "Schulter": [
        k(0.00, z=90, ruhe=1, ikl=1, ikr=1),
        k(0.08, z=90, neig=-6, beuge=10, twist=-22, seite=5, kopf=8, kdreh=14, sl=12, bl=14, el=74, sr=-14, br=20, er=44, ikl=1, ikr=1, ruhe=0.1),
        k(0.20, z=90, neig=-4, beuge=12, twist=-30, seite=7, kopf=6, kdreh=20, sl=20, bl=12, el=88, sr=-22, br=24, er=40, ikl=1, ikr=1),
        k(0.36, z=90, neig=2, beuge=2, twist=12, seite=-3, kopf=2, kdreh=6, sl=2, bl=18, el=52, sr=10, br=18, er=50, ikl=1, ikr=1, ruhe=0.3),
        k(0.60, z=90, ruhe=1, ikl=1, ikr=1),
    ],
}
# rechts = links gespiegelt: Seiten tauschen, Drehungen um die Hochachse und seitliche Werte umkehren
_paar = {a + "l": a + "r" for a in ("h", "a", "k", "s", "b", "e", "ik")} | {"flx": "frx", "fly": "fry", "flz": "frz"}
_paar |= {b: a for a, b in _paar.items()}
POSEN["Seite_Rechts"] = [(t, {_paar.get(n, n): -v if n in ("dreh", "kipp", "twist", "seite", "kdreh", "flx", "frx") else v for n, v in w.items()}) for t, w in POSEN["Seite_Links"]]


# ---------- Rechnen ----------
def dreh(achse, grad):
    c, s = np.cos(np.radians(grad)), np.sin(np.radians(grad))
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[achse])


def matrix(q):
    x, y, z, w = np.array(q) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def quat(m):
    a = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0],
                  [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0], [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], m[0, 0] + m[1, 1] + m[2, 2]]])
    w, v = np.linalg.eigh(a, UPLO="L")
    return v[:, -1]


def kuerzeste(a, b):
    """Drehung, die Richtung a auf dem kürzesten Weg nach b bringt"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    if c < -0.9999:
        return dreh("x", 180)
    x = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + x + x @ x / (1 + c)


def misch(qa, qb, w):
    if qa @ qb < 0:
        qb = -qb
    c = min(1.0, qa @ qb)
    if c > 0.9995:
        q = qa + (qb - qa) * w
    else:
        o = np.arccos(c)
        q = (np.sin((1 - w) * o) * qa + np.sin(w * o) * qb) / np.sin(o)
    return q / np.linalg.norm(q)


ECHT = [b for b in KNOCHEN if not b.startswith("VB ")]
REF = {b: matrix(D["ref"][b][3:]) for b in ECHT}
REFP = {b: np.array(D["ref"][b][:3]) for b in ECHT}
RUHE = {b: (np.array(D["idle_lokal"][b][:3]), np.array(D["idle_lokal"][b][3:])) for b in ECHT}
RUHEW = {b: (np.array(D["idle"][b][:3]), matrix(D["idle"][b][3:])) for b in ECHT}
AB = np.array([0, 0, -1.0])
GLIED = {b + s: kind + s for s in ("_l", "_r") for b, kind in (("upperarm", "lowerarm"), ("lowerarm", "hand"), ("thigh", "calf"), ("calf", "foot"))}
GERADE = {b: kuerzeste(REFP[c] - REFP[b], AB) for b, c in GLIED.items()}
WIRBEL = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
RUMPF = {"pelvis": 13, "spine_03": 12, "spine_05": 12, "head": 10}   # Auflagepunkte und Dicke (cm)


def kurve(ts, vs, t):
    """Weiche Kurve durch die Schlüssel ohne Überschwingen (monoton kubisch)"""
    ts, vs = np.array(ts, float), np.array(vs, float)
    h, d = np.diff(ts), np.diff(vs) / np.diff(ts)
    m = np.zeros(len(ts))
    for i in range(1, len(ts) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    i = int(np.clip(np.searchsorted(ts, t, "right") - 1, 0, len(ts) - 2))
    x = np.clip((t - ts[i]) / h[i], 0, 1)
    return (1 + 2 * x) * (1 - x) ** 2 * vs[i] + x * (1 - x) ** 2 * h[i] * m[i] + x * x * (3 - 2 * x) * vs[i + 1] + x * x * (x - 1) * h[i] * m[i + 1]


def vorwaerts(rot, huefte):
    """Weltdrehungen (dict) + Hüftort -> alle Orte und Drehungen; nicht genannte Knochen behalten die Haltung der Grundstellung"""
    p, r = {}, {}
    for b in ECHT:
        e = ELTERN[b]
        if e not in p:
            p[b], r[b] = np.zeros(3), np.eye(3)
            continue
        lp, lq = RUHE[b]
        p[b] = huefte if b == "pelvis" else p[e] + r[e] @ lp
        r[b] = rot[b] if b in rot else r[e] @ matrix(lq)
    return p, r


def haltung(schluessel, t):
    ts = [s[0] for s in schluessel]
    w = {n: kurve(ts, [s[1].get(n, 0) or 0 for s in schluessel], t) for n in SPALTEN if n != "z"}
    liegt = kurve(ts, [0.0 if "z" in s[1] else 1.0 for s in schluessel], t)
    fest = [(s[0], s[1]["z"]) for s in schluessel if "z" in s[1]]
    z = kurve(*zip(*fest), t)
    if ZUSATZ:
        for n, v in ZUSATZ(t, w).items():
            if n == "z":
                z += v
            else:
                w[n] += v
    huefte = np.array([w.get("px", 0), w.get("py", 0), 0.0])
    X, Y, Z = (lambda g: dreh("x", g)), (lambda g: dreh("y", g)), (lambda g: dreh("z", g))
    f = {"pelvis": Z(w["dreh"]) @ X(w["neig"]) @ Y(w["kipp"])}
    alt = "pelvis"
    for b in WIRBEL:
        f[b] = f[alt] @ X(-w["beuge"] / 5) @ Z(w["twist"] / 5) @ Y(w["seite"] / 5)
        alt = b
    for b in ("neck_01", "neck_02", "head"):
        f[b] = f[alt] @ X(-w["kopf"] / 3) @ Z(w["kdreh"] / 3)
        alt = b
    for s, v in (("_l", -1), ("_r", 1)):
        c = s[1]
        f["thigh" + s] = f["pelvis"] @ X(w["h" + c]) @ Y(v * w["a" + c])
        f["calf" + s] = f["thigh" + s] @ X(-w["k" + c])
        f["foot" + s] = f["calf" + s] @ X(-w["fuss"])
        f["upperarm" + s] = f["spine_05"] @ X(w["s" + c]) @ Y(v * w["b" + c])
        f["lowerarm" + s] = f["upperarm" + s] @ X(w["e" + c])
        f["hand" + s] = f["lowerarm" + s] @ X(0.15 * w["e" + c])
    rot = {b: m @ GERADE.get(b, np.eye(3)) @ REF[b] for b, m in f.items()}
    p, r = vorwaerts(rot, huefte + [0, 0, z])
    auf = z - min(p[b][2] - d for b, d in RUMPF.items())
    p, r = vorwaerts(rot, huefte + [0, 0, z + (auf - z) * liegt])
    # Arme und Beine nicht durch den Boden: Knochen so weit anheben, dass sein Ende aufliegt
    for oben, unten, ende, do, du in [("upperarm" + s, "lowerarm" + s, "hand" + s, 5, 4) for s in ("_l", "_r")] + [("thigh" + s, "calf" + s, "foot" + s, 7, 7) for s in ("_l", "_r")]:
        for a, b, dick in ((oben, unten, do), (unten, ende, du)):
            v = p[b] - p[a]
            if p[b][2] < dick:
                l = np.linalg.norm(v)
                nz = np.clip(dick - p[a][2], -l, l)
                flach = v[:2] / max(np.linalg.norm(v[:2]), 1e-6) * np.sqrt(max(l * l - nz * nz, 0))
                rot[a] = kuerzeste(v, np.array([*flach, nz])) @ rot[a]
                p, r = vorwaerts(rot, p["pelvis"])
    # Stehende Füße
    for s, c in (("_l", "l"), ("_r", "r")):
        g = np.clip(w["ik" + c], 0, 1)
        if g < 0.01:
            continue
        ziel = p["foot" + s] * (1 - g) + g * (RUHEW["foot" + s][0] + np.array([w["f%s%s" % (c, a)] for a in "xyz"]))
        a, b = p["thigh" + s], p["calf" + s]
        l1, l2 = np.linalg.norm(b - a), np.linalg.norm(p["foot" + s] - b)
        v = ziel - a
        l = np.clip(np.linalg.norm(v), abs(l1 - l2) + 1, l1 + l2 - 0.5)
        v = v / np.linalg.norm(v)
        vorn = f["pelvis"] @ np.array([(-0.18 if c == "r" else 0.18), 1, 0.25])
        vorn = (b - a) * (1 - g) + vorn * 40 * g
        quer = vorn - (vorn @ v) * v
        quer /= np.linalg.norm(quer)
        x = (l1 * l1 - l2 * l2 + l * l) / (2 * l)
        knie = a + v * x + quer * np.sqrt(max(l1 * l1 - x * x, 0))
        rot["thigh" + s] = kuerzeste(b - a, knie - a) @ rot["thigh" + s]
        rot["calf" + s] = kuerzeste(p["foot" + s] - b, a + v * l - knie) @ rot["calf" + s]
        rot["foot" + s] = matrix(misch(quat(rot["foot" + s]), quat(RUHEW["foot" + s][1]), g))
        p, r = vorwaerts(rot, p["pelvis"])
    if HAENDE:
        rot, p, r = HAENDE(w, rot, p, r)
    # Lokale Werte, Übergang zur Grundstellung
    aus, g = {}, np.clip(w["ruhe"], 0, 1)
    for b in ECHT:
        e = ELTERN[b]
        if e not in p or b.startswith("ik_"):
            continue
        q = quat(r[e].T @ r[b]) if e in r else quat(r[b])
        ort = p["pelvis"] * (1 - g) + RUHE["pelvis"][0] * g if b == "pelvis" else RUHE[b][0]
        aus[b] = (ort, misch(q, RUHE[b][1], g))
    # endgültige Weltlage für IK-Knochen und Vorschau
    pw, rw = {}, {}
    for b in ECHT:
        e = ELTERN[b]
        if b not in aus:
            pw[b], rw[b] = np.zeros(3), np.eye(3)
        else:
            pw[b], rw[b] = pw[e] + rw[e] @ aus[b][0], rw[e] @ matrix(aus[b][1])
    return aus, pw, rw


def rechne(name, schluessel=None, dauer=0, ordner="Saved/Treffer"):
    schluessel = schluessel or POSEN[name]
    bilder = []
    for i in range(int(round((dauer or schluessel[-1][0]) * BILDRATE)) + 1):
        aus, p, r = haltung(schluessel, i / BILDRATE)
        for s in ("_l", "_r"):
            aus["ik_foot" + s] = (p["foot" + s], quat(r["foot" + s]))
        g = r["hand_r"]
        aus["ik_hand_gun"] = (p["hand_r"], quat(g))
        aus["ik_hand_l"] = (g.T @ (p["hand_l"] - p["hand_r"]), quat(g.T @ r["hand_l"]))
        aus["ik_hand_r"] = (np.zeros(3), np.array([0, 0, 0, 1.0]))
        bilder.append((aus, p, r))
    spuren = {}
    for b in bilder[0][0]:
        qs = [x[0][b][1] for x in bilder]
        for i in range(1, len(qs)):           # Vorzeichen halten, sonst dreht sich ein Gelenk zwischen zwei Bildern außen herum
            if qs[i] @ qs[i - 1] < 0:
                qs[i] = -qs[i]
        spuren[b] = [[round(float(v), 5) for v in (*x[0][b][0], *q)] for x, q in zip(bilder, qs)]
    json.dump({"bildrate": BILDRATE, "spuren": spuren}, open("%s/%s.json" % (ordner, name), "w"))
    tief = min(min(x[1][b][2] for b in ("head", "hand_l", "hand_r", "calf_l", "calf_r", "foot_l", "foot_r", "pelvis")) for x in bilder)
    print("%s: %d Bilder, tiefster Punkt %.1f cm" % (name, len(bilder), tief))
    assert tief > -3, "Glied im Boden"
    return [x[1] for x in bilder]


def vorschau(datei, alle, SCHRITT=3, winkel=25):
    from PIL import Image, ImageDraw
    B, H, SP = 190, 170, 15
    zeilen = sum(-(-len(range(0, len(a), SCHRITT)) // SP) for a in alle.values())
    bild = Image.new("RGB", (B * SP, H * zeilen), (235, 235, 235))
    z = ImageDraw.Draw(bild)
    linien = [("pelvis", "spine_03", 22, "#456"), ("spine_03", "spine_05", 26, "#456"), ("spine_05", "head", 10, "#a76"), ("clavicle_l", "upperarm_l", 9, "#456"), ("clavicle_r", "upperarm_r", 9, "#456")]
    for s, f in (("_r", "#c33"), ("_l", "#36c")):
        linien += [("pelvis", "thigh" + s, 14, f), ("thigh" + s, "calf" + s, 13, f), ("calf" + s, "foot" + s, 9, f), ("foot" + s, "ball" + s, 7, f), ("upperarm" + s, "lowerarm" + s, 8, f), ("lowerarm" + s, "hand" + s, 6, f)]
    reihe = 0
    for name, a in alle.items():
        for n, i in enumerate(range(0, len(a), SCHRITT)):
            x0, y0 = (n % SP) * B, (reihe + n // SP) * H
            p, t = a[i], i / BILDRATE
            hoch = max(0, 330 * t - 490 * t * t) if name in ("Wurf", "Sturz") else 0
            w = np.radians(winkel)          # Seite, leicht von hinten: vorn = links
            pr = lambda v: (x0 + B / 2 - 0.62 * (v[1] * np.cos(w) + v[0] * np.sin(w)), y0 + H - 22 - 0.62 * (v[2] + hoch) - 0.1 * (v[1] * np.sin(w) - v[0] * np.cos(w)))
            z.line((x0, y0 + H - 22, x0 + B, y0 + H - 22), "#9a9")
            for u, o, dicke, farbe in linien:
                z.line((*pr(p[u]), *pr(p[o])), farbe, max(2, int(dicke * 0.6)))
            k_ = pr(p["head"] + (p["head"] - p["neck_01"]) * 0.6)
            z.ellipse((k_[0] - 8, k_[1] - 8, k_[0] + 8, k_[1] + 8), "#a76")
            z.text((x0 + 4, y0 + 2), "%s %.2f" % (name, t), "#000")
        reihe += -(-len(range(0, len(a), SCHRITT)) // SP)
    bild.save(datei)


if __name__ == "__main__":
    alle = {n: rechne(n) for n in POSEN}
    if len(sys.argv) > 1:
        vorschau(sys.argv[1], alle)
