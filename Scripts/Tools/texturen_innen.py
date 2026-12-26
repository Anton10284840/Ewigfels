"""
Eigene, nahtlose PBR-Texturen für Innenräume und Holzbau: Holz, Putz, Leinen, Wolle, Teppich.
Je Stoff drei Bilder: _B (Farbe), _N (Normale, DirectX-Richtung), _ORM (R Verschattung, G Rauheit, B Höhe).

  python Scripts/Tools/texturen_innen.py <Zielordner> [Name ...]        Import: Scripts/Python/build_prolog.py
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

rng = np.random.default_rng(7)


def rauschen(h, w, fy, fx, exponent=1.0):
    """Nahtloses Rauschen (0..1). fy/fx: Grenzfrequenz in Wellen je Bild, ungleich = Fasern."""
    y, x = np.fft.fftfreq(h) * h, np.fft.rfftfreq(w) * w
    r = np.sqrt((y[:, None] / fy) ** 2 + (x[None] / fx) ** 2)
    n = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((h, w))) * np.exp(-r ** 2) * np.maximum(r, 1e-3) ** (1 - exponent), (h, w))
    lo, hi = np.percentile(n, (0.5, 99.5))
    return np.clip((n - lo) / (hi - lo), 0, 1)


def stufe(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def verlauf(x, *farben):
    """Farbverlauf über gleichmäßig verteilte Stützfarben (sRGB 0..255)."""
    p = np.linspace(0, 1, len(farben))
    return np.stack([np.interp(x, p, [f[c] for f in farben]) for c in range(3)], -1)


def ablage(ziel, name, farbe, hoehe, rau, meter, tiefe):
    """tiefe: Höhenunterschied in Metern bei hoehe 0..1, meter: Kantenlänge (hoch, breit)."""
    h, w = hoehe.shape
    dy = (np.roll(hoehe, -1, 0) - np.roll(hoehe, 1, 0)) * tiefe / (2 * meter[0] / h)
    dx = (np.roll(hoehe, -1, 1) - np.roll(hoehe, 1, 1)) * tiefe / (2 * meter[1] / w)
    n = np.stack([-dx, -dy, np.ones_like(dx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ao = np.clip(1 - 2.2 * np.clip(ndimage.gaussian_filter(hoehe, w / 160, mode="wrap") - hoehe, 0, 1), 0, 1)
    bild = lambda a: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    bild(farbe).save(ziel / f"T_{name}_B.png")
    bild((n * 0.5 + 0.5) * 255).save(ziel / f"T_{name}_N.png")
    bild(np.stack([ao, rau, hoehe], -1) * 255).save(ziel / f"T_{name}_ORM.png")
    print("TEXTUR", name, farbe.shape)


def holz():
    """Bretter: Fladerung mit Ästen, Poren, feine Risse. Faser läuft senkrecht, Bild = 1 m breit, 2 m lang."""
    h, w = 4096, 2048
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    lage = x * 13 + 2.2 * rauschen(h, w, 0.8, 2.5) + 0.35 * rauschen(h, w, 3, 9)
    ast = np.zeros((h, w))
    for _ in range(4):
        cy, cx, r = rng.random(), rng.random(), rng.uniform(0.012, 0.028)
        dy, dx = (y - cy + 0.5) % 1 - 0.5, (x - cx + 0.5) % 1 - 0.5
        d = np.sqrt((dy * 2 / 1.7) ** 2 + dx ** 2)
        lage += np.sign(dx) * 1.1 * np.exp(-(d / (r * 3.2)) ** 2)
        ast = np.maximum(ast, stufe(r * 1.15, r * 0.6, d))
        lage = np.where(d < r * 1.1, lage + d / r * 3, lage)
    ring = lage * 2.2 % 1
    spaet = stufe(0.35, 0.93, ring) * stufe(1.0, 0.95, ring)
    faser = rauschen(h, w, 14, 420)
    fein = rauschen(h, w, 40, 900)
    poren = stufe(0.72, 0.9, rauschen(h, w, 60, 700)) * (0.35 + 0.65 * (1 - spaet))
    riss = stufe(0.86, 0.93, rauschen(h, w, 5, 260)) * stufe(0.62, 0.85, rauschen(h, w, 3, 6))
    fleck = rauschen(h, w, 4, 6)
    ton = 0.58 - 0.19 * spaet + 0.30 * (faser - 0.5) + 0.12 * (fein - 0.5) + 0.22 * (fleck - 0.5) - 0.2 * poren
    farbe = verlauf(np.clip(ton, 0, 1), (52, 30, 17), (104, 66, 39), (146, 100, 62), (182, 137, 92))
    farbe *= (1 - 0.62 * ast[..., None]) * (1 - 0.75 * riss[..., None])
    hoehe = np.clip(0.6 + 0.16 * spaet + 0.14 * (faser - 0.5) - 0.28 * poren - 0.6 * riss + 0.1 * ast, 0, 1)
    rau = np.clip(0.56 + 0.14 * (1 - spaet) + 0.2 * poren + 0.16 * (fleck - 0.5) + 0.25 * riss, 0, 1)
    return farbe, hoehe, rau, (2.0, 1.0), 0.0022


def putz():
    """Alter Kalkputz: Kellenspuren, Haarrisse, Wasserflecken. 2 x 2 m."""
    s = 2048
    grob, kelle, korn = rauschen(s, s, 4, 4), rauschen(s, s, 26, 9), rauschen(s, s, 420, 420)
    zelle = np.abs(rauschen(s, s, 7, 7, 0.6) - 0.5)
    riss = stufe(0.0055, 0.001, zelle) * stufe(0.5, 0.75, rauschen(s, s, 3, 3))
    fleck = stufe(0.45, 0.8, rauschen(s, s, 3, 5)) * 0.5 + stufe(0.60, 0.66, rauschen(s, s, 5, 5)) * 0.18
    ton = 0.72 + 0.16 * (grob - 0.5) + 0.18 * (kelle - 0.5) + 0.08 * (korn - 0.5) - 0.34 * fleck
    farbe = verlauf(np.clip(ton, 0, 1), (110, 90, 66), (168, 148, 118), (209, 195, 168), (232, 222, 200)) * (1 - 0.55 * riss[..., None])
    hoehe = np.clip(0.5 + 0.38 * (grob - 0.5) + 0.42 * (kelle - 0.5) + 0.06 * (korn - 0.5) - 0.5 * riss, 0, 1)
    return farbe, hoehe, np.clip(0.86 + 0.12 * (korn - 0.5) - 0.12 * fleck, 0, 1), (2.0, 2.0), 0.011


def gewebe(faeden, dicke, haar):
    """Leinwandbindung aus einzelnen Fäden, faeden je Bild."""
    s = 1024
    y, x = np.mgrid[0:s, 0:s] / s
    x, y = x + 0.0035 * (rauschen(s, s, 9, 9) - 0.5), y + 0.0035 * (rauschen(s, s, 9, 9) - 0.5)
    kette, schuss = np.abs(np.sin(np.pi * x * faeden)), np.abs(np.sin(np.pi * y * faeden))
    oben = (np.floor(x * faeden) + np.floor(y * faeden)) % 2
    welle_k = np.abs(np.sin(np.pi * y * faeden)) * np.where(oben > 0, 1, -1)
    welle_s = np.abs(np.sin(np.pi * x * faeden)) * np.where(oben > 0, -1, 1)
    hoehe = np.maximum(kette ** 0.6 * (0.62 + 0.38 * welle_k), schuss ** 0.6 * (0.62 + 0.38 * welle_s))
    zwirn = 0.5 + 0.5 * np.sin(2 * np.pi * (x + y) * faeden * 3)
    faser = rauschen(s, s, 300, 300)
    streif = 0.5 * rauschen(s, s, 1.5, faeden) + 0.5 * rauschen(s, s, faeden, 1.5)
    hoehe = np.clip(hoehe * (1 - haar) + haar * faser + 0.08 * zwirn, 0, 1)
    ton = np.clip(0.5 + 0.42 * (hoehe - 0.5) + 0.5 * (streif - 0.5) + 0.2 * (faser - 0.5), 0, 1)
    farbe = verlauf(ton, (120, 118, 114), (196, 193, 188), (240, 238, 234))
    return farbe, hoehe, np.clip(0.93 - 0.08 * hoehe, 0, 1), (0.3, 0.3), dicke


def teppich():
    """Gewebter Läufer 2,4 x 6,4 m: Rankenborte, Medaillons mit Faltern und Sternen, abgetretene Mitte."""
    h, w = 4096, 1536
    y, x = np.mgrid[0:h, 0:w]
    m = 2.4 / w
    X, Y = (np.floor(x / 3) * 3 + 1.5) * m - 1.2, (np.floor(y / 3) * 3 + 1.5) * m - 3.2   # Knoten statt Pixel
    rand = np.minimum(1.2 - np.abs(X), 3.2 - np.abs(Y))
    rot, blau, gold, creme, gruen = [np.array(c, float) for c in ((112, 30, 34), (30, 42, 72), (190, 142, 66), (214, 196, 160), (62, 78, 52))]
    bild = np.broadcast_to(rot, (h, w, 3)).copy()

    def male(maske, farbe):
        bild[maske] = farbe
    male(rand < 0.42, blau)
    for a, b in ((0.05, 0.065), (0.09, 0.10), (0.36, 0.375), (0.40, 0.425)):
        male((rand > a) & (rand < b), gold)
    lauf = np.where(1.2 - np.abs(X) < 3.2 - np.abs(Y), Y, X)
    quer = rand - 0.23
    ranke = quer - 0.055 * np.sin(lauf * 2 * np.pi / 0.4)
    male((np.abs(ranke) < 0.009) & (rand > 0.11) & (rand < 0.35), gruen)
    k = np.round(lauf / 0.2)
    u, v = lauf - k * 0.2, quer + 0.05 * np.where(k % 2 == 0, 1, -1)
    r, a = np.hypot(u, v), np.arctan2(v, u)
    innen = (rand > 0.11) & (rand < 0.35)
    male(innen & (r < 0.042 * (0.72 + 0.28 * np.cos(5 * a))), creme)
    male(innen & (r < 0.014), rot)
    for n in range(-2, 3):   # Medaillons
        dy = Y - n * 1.08
        r, a = np.hypot(X, dy), np.arctan2(dy, X)
        male((r < 0.44 + 0.03 * np.cos(12 * a)) & (rand > 0.43), blau)
        male((np.abs(r - 0.42 - 0.03 * np.cos(12 * a)) < 0.009), gold)
        male((np.abs(r - 0.36) < 0.006), creme)
        male(r < 0.33 * (0.55 + 0.45 * np.abs(np.cos(4 * a)) ** 3), rot if n % 2 else gruen)
        male(np.abs(r - 0.33 * (0.55 + 0.45 * np.abs(np.cos(4 * a)) ** 3)) < 0.007, gold)
        ax, ay = np.abs(X), dy   # Falter
        fluegel = (((ax - 0.085) / 0.075) ** 2 + ((ay - 0.035 - ax * 0.25) / 0.06) ** 2 < 1) | (((ax - 0.055) / 0.048) ** 2 + ((ay + 0.055) / 0.045) ** 2 < 1)
        male(fluegel, creme)
        male(((ax - 0.09) ** 2 + (ay - 0.06) ** 2 < 0.018 ** 2) | ((ax < 0.009) & (np.abs(ay) < 0.09)), gold)
    feld = (rand > 0.45) & (np.min([np.hypot(X, Y - n * 1.08) for n in range(-2, 3)], 0) > 0.5)
    gx, gy = np.round(X / 0.17) * 0.17, np.round(Y / 0.17) * 0.17
    r, a = np.hypot(X - gx, Y - gy), np.arctan2(Y - gy, X - gx)
    male(feld & (r < 0.032 * (0.45 + 0.55 * np.abs(np.cos(2 * a)) ** 4)), gold)
    knoten = 0.5 + 0.25 * np.sin(2 * np.pi * x / 6) * np.sin(2 * np.pi * y / 6)
    faser, streif, wolke = rauschen(h, w, 1500, 500), rauschen(h, w, 260, 2), rauschen(h, w, 9, 4)
    tritt = np.exp(-(X / 0.55) ** 2) * stufe(0.25, 0.7, wolke)
    farbe = bild * (0.72 + 0.35 * faser + 0.22 * (streif - 0.5) + 0.3 * (wolke - 0.5))[..., None]
    farbe = farbe * (1 - 0.32 * tritt[..., None]) + np.array((128, 104, 84)) * 0.32 * tritt[..., None]
    hoehe = np.clip(0.35 * knoten + 0.45 * faser + 0.2 * streif - 0.15 * tritt, 0, 1)
    return farbe, hoehe, np.full((h, w), 0.94), (6.4, 2.4), 0.004


STOFFE = {"Holz": holz, "Putz": putz, "Leinen": lambda: gewebe(150, 0.0009, 0.12), "Wolle": lambda: gewebe(56, 0.0022, 0.4), "Teppich": teppich}

if __name__ == "__main__":
    ziel = Path(sys.argv[1])
    ziel.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:] or STOFFE:
        ablage(ziel, name, *STOFFE[name]())
