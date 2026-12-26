"""Erzeugt alle Geräusche des Spiels aus Rechenformeln (keine fremden Aufnahmen, also keine Lizenzfragen).

    python Scripts/Audio/klang_bauen.py [Zielordner] [Namensteil]     Standard: Saved/Klang

Danach importiert Scripts/Python/import_klang.py die WAV-Dateien nach /Game/Audio/SFX.
Zuordnung, Lautstärke und Reichweite: Content/Data/World/Klang.json.
"""
import os
import sys
import wave
import zlib

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
TAU = 2 * np.pi


class Werk:
    """Zufall je Datei fest, damit jeder Lauf dasselbe ergibt."""

    def __init__(self, name):
        self.r = np.random.default_rng(zlib.crc32(name.encode()))

    def t(self, s):
        return np.arange(int(s * SR)) / SR

    def rausch(self, s):
        return self.r.standard_normal(int(s * SR))

    def braun(self, s):
        return norm(filt(np.cumsum(self.rausch(s)), 18, "high"))

    def hall(self, x, laenge=1.2, anteil=0.3, dunkel=5000):
        """Raumhall: Faltung mit abklingendem Rauschen, der Raum verschluckt die Höhen."""
        n = self.rausch(laenge) * np.exp(-self.t(laenge) * 6.0 / laenge)
        n = filt(n, dunkel, "low")
        n /= np.sqrt(np.sum(n ** 2))
        y = np.concatenate([x, np.zeros(len(n) - 1)])
        return y * (1 - anteil) + fftconvolve(x, n) * anteil * 1.6

    def koerner(self, s, anzahl, bauen, dichte=None):
        """Viele kleine Einzelklänge zufällig verteilt. dichte: Funktion 0–1 → Wahrscheinlichkeit."""
        y = np.zeros(int(s * SR))
        while anzahl > 0:
            p = self.r.random()
            if dichte and self.r.random() > dichte(p):
                continue
            anzahl -= 1
            k = bauen()
            i = int(p * len(y))
            e = min(len(y), i + len(k))
            y[i:e] += k[:e - i]
        return y

    def ping(self, f, s, amp=1.0):
        t = self.t(s)
        return amp * np.sin(TAU * f * t + self.r.random() * TAU) * np.exp(-t * 6 / s) * np.minimum(1, t * 2000)

    def tropfen(self, f, s=0.05, amp=1.0):
        """Wassertropfen: Luftblase, deren Ton nach oben rutscht."""
        t = self.t(s)
        return amp * np.sin(TAU * f * (t + 6 * t * t)) * np.exp(-t * 5 / s) * np.minimum(1, t * 1500)

    def knack(self, f=2500, s=0.012, amp=1.0):
        t = self.t(s)
        return amp * filt(self.rausch(s), f, "low") * np.exp(-t * 6 / s)


def filt(x, f, art, ordnung=2):
    return sosfilt(butter(ordnung, f, art, fs=SR, output="sos"), x)


def band(x, a, b):
    return filt(x, [a, b], "band")


def norm(x, spitze=1.0):
    return x * (spitze / max(1e-9, np.max(np.abs(x))))


def huelle(t, an, ab):
    """Schnell an, exponentiell aus."""
    return np.minimum(1, t / max(an, 1e-4)) * np.exp(-np.maximum(0, t - an) / ab)


def gleiten(t, f0, f1, tempo):
    """Sinus, dessen Ton von f0 nach f1 fällt oder steigt."""
    f = f1 + (f0 - f1) * np.exp(-t * tempo)
    return np.sin(TAU * np.cumsum(f) / SR)


def summe(*teile):
    y = np.zeros(max(len(t) for t in teile))
    for t in teile:
        y[:len(t)] += t
    return y


def schleife(x, blende=1.0):
    """Nahtlos: das Ende wird in den Anfang geblendet."""
    n = int(blende * SR)
    a, m, e = x[:n], x[n:-n], x[-n:]
    k = np.linspace(0, np.pi / 2, n)
    return np.concatenate([a * np.sin(k) + e * np.cos(k), m])


def wellen(w, s, tempo, tief=0.4):
    """Langsames, zufälliges An- und Abschwellen, Werte tief–1."""
    n = int(s * tempo) + 4
    y = np.interp(np.arange(int(s * SR)) / SR * tempo, np.arange(n), w.r.random(n))
    return tief + (1 - tief) * filt(y, 2.0, "low", 1)


# ---------------------------------------------------------------- Umgebung (Schleifen)

def regen(w):
    s = 13
    y = 0.5 * norm(band(w.rausch(s), 900, 9000)) * wellen(w, s, 0.6, 0.75) + 0.22 * norm(filt(w.rausch(s), 400, "low"))
    y += 0.5 * w.koerner(s, 2600, lambda: w.tropfen(w.r.uniform(900, 3800), 0.03, w.r.random() ** 3))
    y += 0.35 * w.koerner(s, 5000, lambda: w.knack(w.r.uniform(2500, 9000), 0.006, w.r.random() ** 2))
    return schleife(y)


def wind(w):
    s = 21
    a, b, c = (wellen(w, s, v, 0.1) for v in (0.35, 0.5, 0.8))
    y = a * norm(band(w.rausch(s), 90, 380)) + 0.45 * b * norm(band(w.rausch(s), 350, 800)) + 0.12 * c * norm(band(w.rausch(s), 1800, 5200))
    return schleife(y, 2.0)


def grillen(w):
    s = 17
    y = 0.05 * norm(band(w.rausch(s), 200, 900))
    for _ in range(6):
        f, laut, pause, p = w.r.uniform(3900, 4900), w.r.uniform(0.15, 0.6), w.r.uniform(0.5, 1.1), w.r.random()
        while p < s - 0.3:
            for k in range(3):   # ein Zirpen = drei kurze Silben
                t = w.t(0.028)
                i = int((p + k * 0.043) * SR)
                y[i:i + len(t)] += laut * np.sin(TAU * f * t) * np.sin(np.pi * t / t[-1]) ** 2
            p += pause * w.r.uniform(0.9, 1.15)
    return schleife(y)


def voegel(w):
    s = 29
    y = 0.07 * norm(band(w.rausch(s), 250, 1600)) * wellen(w, s, 0.4)
    for _ in range(22):
        p, f, laut = w.r.uniform(0, s - 2), w.r.uniform(2300, 4600), w.r.uniform(0.08, 0.5)
        for _ in range(w.r.integers(2, 7)):
            d = w.r.uniform(0.05, 0.16)
            t = w.t(d)
            ton = f * (1 + w.r.uniform(-0.25, 0.25) * t / d + w.r.uniform(0, 0.05) * np.sin(TAU * w.r.uniform(18, 40) * t))
            i = int(p * SR)
            if i + len(t) < len(y):
                y[i:i + len(t)] += laut * np.sin(TAU * np.cumsum(ton) / SR) * np.sin(np.pi * t / d) ** 1.5
            p += d + w.r.uniform(0.02, 0.14)
    return schleife(w.hall(y, 1.6, 0.35)[:len(y)])


def donner(w):
    s = 6.5
    t = w.t(s)
    y = 0.9 * w.braun(s) * huelle(t, 0.05, 1.6) * wellen(w, s, 5, 0.25)
    y += 0.8 * filt(w.rausch(s), 170, "low") * 6 * huelle(t, 0.3, 1.3) * wellen(w, s, 3, 0.2)
    risse = w.koerner(0.7, 14, lambda: w.knack(w.r.uniform(1200, 3500), w.r.uniform(0.03, 0.09), w.r.random()), lambda p: 1 - p)
    return w.hall(summe(norm(y), 0.45 * risse), 3.0, 0.4, 1200)


# ---------------------------------------------------------------- Zauber: je Grundton Loslassen und Einschlag

def wumm(w, s=0.6, f0=140, f1=42, ab=0.16):
    t = w.t(s)
    return gleiten(t, f0, f1, 14) * huelle(t, 0.003, ab)


def fauchen(w, s, a, b, an, ab):
    t = w.t(s)
    return norm(band(w.rausch(s), a, b)) * huelle(t, an, ab)


def glut_los(w):
    f = w.koerner(0.55, 45, lambda: w.knack(w.r.uniform(2000, 6000), 0.008, w.r.random() ** 2))
    return w.hall(summe(fauchen(w, 0.6, 180, 1400, 0.05, 0.16), 0.3 * fauchen(w, 0.5, 1500, 6000, 0.03, 0.09), 0.5 * f, 0.5 * wumm(w)), 0.7, 0.2)


def glut_ein(w):
    f = w.koerner(1.1, 90, lambda: w.knack(w.r.uniform(1500, 7000), 0.01, w.r.random() ** 2), lambda p: (1 - p) ** 2)
    return w.hall(summe(wumm(w, 0.9, 170, 36, 0.24), 0.8 * fauchen(w, 0.9, 90, 1800, 0.004, 0.2), 0.7 * f), 1.1, 0.25, 3500)


def firn_los(w):
    g = summe(*[w.ping(f * w.r.uniform(0.98, 1.02), 0.5, a) for f, a in ((2093, .5), (3136, .4), (4699, .3), (6272, .2))])
    return w.hall(summe(0.6 * fauchen(w, 0.45, 2500, 9000, 0.05, 0.1), 0.45 * g), 1.0, 0.35, 9000)


def firn_ein(w):
    s = w.koerner(0.7, 60, lambda: w.ping(w.r.uniform(2200, 8500), w.r.uniform(0.04, 0.18), w.r.random() ** 2), lambda p: (1 - p) ** 4)
    return w.hall(summe(0.9 * norm(s), 0.6 * fauchen(w, 0.3, 1800, 9000, 0.002, 0.05), 0.5 * wumm(w, 0.4, 220, 70, 0.08)), 0.9, 0.3, 9000)


def strom(w, s, ab):
    """Knisternder Funke: raues Brummen, das zufällig aussetzt."""
    t = w.t(s)
    tor = np.repeat(w.r.random(int(s * 260) + 1) ** 1.5, SR // 260 + 1)[:len(t)]
    x = np.sign(np.sin(TAU * 118 * t + 3 * np.sin(TAU * 61 * t))) * 0.35 + 0.9 * w.rausch(s) * 0.4
    return norm(band(x * tor, 500, 9000)) * huelle(t, 0.002, ab)


def strom_los(w):
    return w.hall(summe(strom(w, 0.4, 0.1), 0.9 * w.knack(9000, 0.03), 0.5 * wumm(w, 0.3, 260, 80, 0.06)), 0.6, 0.2, 7000)


def strom_ein(w):
    return w.hall(summe(0.8 * strom(w, 0.55, 0.13), 1.2 * w.knack(8000, 0.05), 0.8 * wumm(w, 0.5, 200, 48, 0.12)), 0.9, 0.25, 6000)


def glocke(w, f, s, amp=1.0):
    return summe(*[w.ping(f * m, s / (1 + 0.5 * i), amp * a) for i, (m, a) in enumerate(((1, 1), (2.0, .55), (2.4, .35), (3.01, .25), (4.5, .15), (5.3, .08)))])


def hall_los(w):
    return w.hall(summe(0.7 * wumm(w, 0.5, 210, 65, 0.12), 0.4 * glocke(w, 392, 0.8), 0.4 * fauchen(w, 0.4, 300, 2500, 0.03, 0.09)), 1.3, 0.35)


def hall_ein(w):
    return w.hall(summe(1.0 * wumm(w, 0.7, 190, 45, 0.18), 0.35 * glocke(w, 261, 1.0), 0.5 * fauchen(w, 0.3, 200, 3000, 0.002, 0.06)), 1.4, 0.35)


def geroell(w, s, n):
    return norm(w.koerner(s, n, lambda: band(w.knack(4000, w.r.uniform(0.01, 0.04), w.r.random() ** 2), w.r.uniform(180, 700), w.r.uniform(900, 3200)), lambda p: (1 - p) ** 2))


def grund_los(w):
    t = w.t(0.7)
    return w.hall(summe(0.8 * w.braun(0.7) * huelle(t, 0.08, 0.2), 0.6 * wumm(w, 0.6, 110, 38, 0.2), 0.4 * geroell(w, 0.6, 24)), 0.6, 0.18, 2500)


def grund_ein(w):
    t = w.t(0.9)
    return w.hall(summe(1.0 * wumm(w, 0.9, 120, 32, 0.28), 0.6 * w.braun(0.9) * huelle(t, 0.003, 0.22), 0.7 * geroell(w, 1.1, 60)), 0.8, 0.2, 2500)


def quell_los(w):
    b = w.koerner(0.6, 34, lambda: w.tropfen(w.r.uniform(350, 1500), w.r.uniform(0.04, 0.1), w.r.random()))
    return w.hall(summe(0.7 * norm(b), 0.7 * fauchen(w, 0.6, 350, 3200, 0.09, 0.14)), 0.7, 0.25)


def quell_ein(w):
    b = w.koerner(0.9, 60, lambda: w.tropfen(w.r.uniform(300, 2400), w.r.uniform(0.03, 0.09), w.r.random()), lambda p: (1 - p) ** 2)
    return w.hall(summe(0.7 * norm(b), 0.9 * fauchen(w, 0.8, 300, 5000, 0.006, 0.15), 0.6 * wumm(w, 0.4, 150, 55, 0.09)), 0.7, 0.22)


def laub(w, s, n):
    return norm(w.koerner(s, n, lambda: band(w.knack(9000, w.r.uniform(0.01, 0.05), w.r.random()), 1500, 7500), lambda p: np.sin(np.pi * p)))


def knarren(w, s):
    """Holz, das unter Spannung ruckelt."""
    y, p, d = np.zeros(int(s * SR)), 0.0, 0.03
    while p < s - 0.03:
        k = band(w.knack(3500, 0.02), 350, 1700)
        i = int(p * SR)
        y[i:i + len(k)] += k * np.sin(np.pi * p / s)
        d *= w.r.uniform(0.9, 1.04)
        p += max(d, 0.006)
    return norm(y)


def wachs_los(w):
    return w.hall(summe(0.7 * laub(w, 0.6, 90), 0.5 * knarren(w, 0.5), 0.3 * fauchen(w, 0.5, 250, 1500, 0.08, 0.12)), 0.6, 0.2)


def wachs_ein(w):
    return w.hall(summe(0.8 * knarren(w, 0.5), 0.6 * laub(w, 0.8, 110), 0.8 * wumm(w, 0.5, 140, 50, 0.12)), 0.7, 0.2)


def rueck(w, x, laenge):
    """Rückwärts-Hall: saugt sich vor dem Schlag heran."""
    return norm(w.hall(x, laenge, 0.9)[::-1])


def urton_los(w):
    sog = rueck(w, glocke(w, 98, 0.4) + 0.4 * fauchen(w, 0.4, 100, 900, 0.01, 0.1), 0.5)[-int(0.35 * SR):]
    return w.hall(np.concatenate([0.8 * sog, wumm(w, 0.7, 90, 30, 0.25)]), 1.6, 0.4, 2200)


def urton_ein(w):
    t = w.t(1.1)
    tief = sum(np.sin(TAU * f * t) for f in (55, 58.3, 82.4, 87.3)) / 4 * huelle(t, 0.02, 0.35)
    return w.hall(summe(1.0 * wumm(w, 1.0, 120, 28, 0.3), 0.6 * tief, 0.4 * fauchen(w, 0.5, 120, 1200, 0.003, 0.12)), 1.9, 0.4, 2000)


def laden(w):
    s = 0.9
    t = w.t(s)
    an = np.sin(np.pi * np.minimum(1, t / s) ** 1.6 / 2) ** 2 * np.minimum(1, (s - t) * 20)
    y = gleiten(t, 220, 660, 2.2) * 0.25 + gleiten(t, 331, 990, 2.2) * 0.15 + 0.35 * norm(band(w.rausch(s), 900, 5000))
    return w.hall(y * an, 0.6, 0.3)


def licht_los(w):
    """Reines Licht: heller Zug nach oben mit Glitzern."""
    g = w.koerner(0.6, 22, lambda: w.ping(w.r.choice((1760, 2217, 2637, 3520, 4435)), w.r.uniform(0.1, 0.3), w.r.random() ** 2), lambda p: p)
    t = w.t(0.5)
    return w.hall(summe(0.6 * norm(g), 0.3 * gleiten(t, 440, 1320, 5) * huelle(t, 0.12, 0.12), 0.25 * fauchen(w, 0.5, 3000, 11000, 0.12, 0.1)), 1.4, 0.4, 10000)


def licht_ein(w):
    g = summe(*[w.ping(f, 0.9, a) for f, a in ((880, .5), (1320, .4), (1760, .4), (2637, .25), (3520, .2))])
    return w.hall(summe(0.6 * g, 0.5 * wumm(w, 0.4, 260, 90, 0.08), 0.3 * fauchen(w, 0.4, 2500, 10000, 0.003, 0.08)), 1.5, 0.4, 10000)


def dunkel_los(w):
    """Dunkle Magie: flüsternder Sog, darunter zwei reibende Töne."""
    t = w.t(0.8)
    fluestern = norm(band(w.rausch(0.8), 1200, 4200)) * np.repeat(w.r.random(17), SR // 20)[:len(t)] * huelle(t, 0.25, 0.18)
    reib = (np.sin(TAU * 92 * t) + np.sin(TAU * 97.5 * t) + 0.5 * np.sin(TAU * 184 * t)) / 2.5 * huelle(t, 0.15, 0.22)
    return w.hall(summe(0.6 * fluestern, 0.8 * reib, 0.4 * rueck(w, wumm(w, 0.4, 160, 60, 0.1), 0.4)[-int(0.4 * SR):]), 1.5, 0.45, 2600)


def dunkel_ein(w):
    t = w.t(0.9)
    reib = sum(np.sin(TAU * f * t) for f in (77.8, 82.4, 116.5, 123.5)) / 4 * huelle(t, 0.01, 0.25)
    return w.hall(summe(0.9 * wumm(w, 0.8, 150, 34, 0.22), 0.7 * reib, 0.5 * fauchen(w, 0.7, 300, 2200, 0.004, 0.15), 0.3 * laub(w, 0.5, 40)), 1.6, 0.42, 2400)


def hieb_los(w):
    """Klinge, Pranke, Stab: schneidet durch die Luft."""
    s = w.r.uniform(0.22, 0.3)
    t = w.t(s)
    mitte = norm(band(w.rausch(s), 600, 3800)) * np.sin(np.pi * (t / s) ** 1.6) ** 3
    return summe(mitte, 0.35 * gleiten(t, 420, 160, 9) * np.sin(np.pi * t / s) ** 2)


def hieb_ein(w):
    return w.hall(summe(0.9 * wumm(w, 0.3, 180, 58, 0.07), 0.6 * w.knack(3200, 0.04), 0.4 * fauchen(w, 0.2, 700, 5000, 0.002, 0.03)), 0.4, 0.15)


def schild_auf(w):
    """Sechseck aus Licht spannt sich auf: sechs schnelle Kanten, dann ein tragender Ton."""
    kanten = [np.concatenate([np.zeros(int(i * 0.018 * SR)), w.ping(660 * 2 ** (i / 6), 0.16, 0.5)]) for i in range(6)]
    return w.hall(summe(*kanten, 0.35 * glocke(w, 330, 0.5), 0.35 * fauchen(w, 0.25, 1500, 8000, 0.03, 0.05), 0.35 * wumm(w, 0.25, 240, 110, 0.06)), 0.8, 0.3, 9000)


def schild_zu(w):
    kanten = [np.concatenate([np.zeros(int(i * 0.014 * SR)), w.ping(1320 / 2 ** (i / 6), 0.1, 0.4)]) for i in range(6)]
    return w.hall(summe(*kanten, 0.25 * fauchen(w, 0.18, 1500, 7000, 0.01, 0.04)), 0.5, 0.25, 9000)


# ---------------------------------------------------------------- Tiere und Wesen

def kehle(w, s, f, rau, formanten, bogen, zittern=0.02):
    """Stimme: Stimmritze (Pulsfolge, rauer = mehr Rauschen und Aussetzer) durch einen Rachen (Resonanzen).
    bogen: Tonhöhe über die Zeit als Faktoren."""
    t = w.t(s)
    hoehe = f * np.interp(t / s, np.linspace(0, 1, len(bogen)), bogen)
    hoehe = hoehe * (1 + zittern * filt(w.rausch(s), 25, "low") * 12)
    phase = np.cumsum(hoehe) / SR
    puls = 2 * (phase % 1) - 1
    # Rau: jeder zweite Puls schwächer (Subharmonische) und Luft im Takt der Stimmritze
    puls = puls * (1 - 0.5 * rau * (np.floor(phase) % 2)) + rau * 0.9 * w.rausch(s) * (1 - (phase % 1))
    y = sum(a * norm(band(puls, m / 1.25, m * 1.25)) for m, a in formanten)
    return norm(y + 0.15 * norm(filt(puls, formanten[-1][0] * 1.5, "low")))


def bellen(w, f, formanten, s=0.16, rau=0.5):
    t = w.t(s)
    return kehle(w, s, f, rau, formanten, (0.7, 1.15, 1.0, 0.6)) * huelle(t, 0.012, s * 0.3)


def folge(w, bauen, zahl, abstand):
    p, teile = 0.0, []
    for _ in range(zahl):
        teile.append(np.concatenate([np.zeros(int(p * SR)), bauen()]))
        p += abstand * w.r.uniform(0.85, 1.2)
    return summe(*teile)


def fuchs_ruf(w):
    return w.hall(folge(w, lambda: bellen(w, w.r.uniform(560, 680), ((1100, 1), (2300, .6), (3600, .3)), 0.14, 0.35), w.r.integers(2, 4), 0.21), 0.7, 0.2)


def fuchs_schmerz(w):
    s = 0.32
    return w.hall(kehle(w, s, 820, 0.25, ((1300, 1), (2700, .6), (4000, .3)), (0.9, 1.35, 1.1, 0.7)) * np.sin(np.pi * w.t(s) / s) ** 0.7, 0.6, 0.2)


def baer_ruf(w):
    s = w.r.uniform(1.2, 1.6)
    t = w.t(s)
    y = kehle(w, s, 62, 0.9, ((280, 1), (620, .8), (1250, .4)), (0.7, 1.1, 1.25, 1.0, 0.6), 0.05)
    return w.hall(y * np.sin(np.pi * (t / s) ** 0.7) ** 0.8, 0.9, 0.22, 3000)


def baer_schmerz(w):
    s = 0.6
    return w.hall(kehle(w, s, 95, 0.8, ((360, 1), (800, .8), (1500, .4)), (0.9, 1.3, 0.7), 0.05) * huelle(w.t(s), 0.04, 0.2), 0.7, 0.2, 3500)


def hund_ruf(w):
    return w.hall(folge(w, lambda: bellen(w, w.r.uniform(210, 260), ((520, 1), (1150, .8), (2300, .35)), 0.19, 0.6), w.r.integers(1, 4), 0.3), 0.6, 0.2)


def hund_schmerz(w):
    s = 0.35
    return w.hall(kehle(w, s, 620, 0.15, ((950, 1), (2100, .5)), (1.0, 1.4, 1.0, 0.75)) * huelle(w.t(s), 0.02, 0.13), 0.5, 0.2)


def kroete_ruf(w):
    y = folge(w, lambda: kehle(w, 0.24, 88, 0.5, ((330, 1), (700, .7), (1300, .2)), (0.8, 1.1, 1.3)) * np.sin(np.pi * w.t(0.24) / 0.24), w.r.integers(2, 4), 0.33)
    return w.hall(summe(y, 0.2 * w.koerner(0.6, 6, lambda: w.tropfen(w.r.uniform(300, 900), 0.06, w.r.random()))), 0.8, 0.25)


def kroete_schmerz(w):
    return w.hall(summe(kehle(w, 0.3, 130, 0.6, ((420, 1), (900, .6)), (1.3, 0.9, 0.6)) * huelle(w.t(0.3), 0.01, 0.1), 0.5 * quell_ein(w)[:int(0.4 * SR)]), 0.5, 0.2)


def natter_ruf(w):
    s = w.r.uniform(0.8, 1.1)
    t = w.t(s)
    rassel = 0.55 + 0.45 * np.sign(np.sin(TAU * w.r.uniform(24, 30) * t))
    glas = w.koerner(s, 18, lambda: w.ping(w.r.uniform(3000, 7000), 0.08, w.r.random() ** 2))
    return w.hall(summe(norm(band(w.rausch(s), 3800, 11000)) * np.sin(np.pi * t / s) ** 1.2 * filt(rassel, 300, "low"), 0.35 * norm(glas)), 0.7, 0.22, 9000)


def natter_schmerz(w):
    return w.hall(summe(0.9 * fauchen(w, 0.3, 3000, 11000, 0.01, 0.08), 0.5 * firn_ein(w)[:int(0.4 * SR)]), 0.5, 0.2, 9000)


def pilz_ruf(w):
    """Klein, frech, luftig: quiekt und pafft Sporen."""
    y = folge(w, lambda: gleiten(w.t(0.09), w.r.uniform(700, 900), w.r.uniform(1200, 1700), 30) * np.sin(np.pi * w.t(0.09) / 0.09), w.r.integers(2, 5), 0.11)
    return w.hall(summe(0.7 * y, 0.5 * fauchen(w, 0.2, 700, 3500, 0.01, 0.05)), 0.4, 0.15)


def pilz_schmerz(w):
    t = w.t(0.25)
    return w.hall(summe(0.7 * gleiten(t, 1700, 500, 9) * huelle(t, 0.006, 0.08), 0.6 * fauchen(w, 0.3, 500, 3000, 0.004, 0.07)), 0.4, 0.18)


def golem_ruf(w):
    s = 1.2
    t = w.t(s)
    mahlen = norm(band(w.braun(s) + 0.3 * w.rausch(s), 70, 900)) * (0.4 + 0.6 * np.abs(np.sin(TAU * 7 * t + 2 * np.sin(TAU * 1.3 * t)))) * np.sin(np.pi * t / s)
    return w.hall(summe(mahlen, 0.6 * geroell(w, s, 40), 0.5 * np.sin(TAU * 48 * t) * np.sin(np.pi * t / s)), 1.0, 0.25, 2500)


def golem_schmerz(w):
    return w.hall(summe(0.9 * geroell(w, 0.7, 45), 0.8 * wumm(w, 0.4, 140, 45, 0.1), 0.5 * w.knack(3000, 0.05)), 0.7, 0.2, 3500)


def geist_ruf(w):
    s = w.r.uniform(1.5, 2.0)
    t = w.t(s)
    f = 300 * np.interp(t / s, (0, .3, .7, 1), (0.8, 1.15, 1.0, 0.7)) * (1 + 0.012 * np.sin(TAU * 5.2 * t))
    y = sum(a * np.sin(TAU * np.cumsum(f * m) / SR) for m, a in ((1, 1), (1.012, .8), (2.01, .3), (3.0, .12))) + 0.8 * norm(band(w.rausch(s), 500, 1800))
    return w.hall(norm(y) * np.sin(np.pi * t / s) ** 1.3, 2.4, 0.6, 3500)


def geist_schmerz(w):
    t = w.t(0.6)
    return w.hall(summe(0.7 * gleiten(t, 620, 240, 4) * huelle(t, 0.02, 0.18), 0.5 * fauchen(w, 0.5, 600, 3500, 0.02, 0.12)), 1.8, 0.5, 4000)


def holz_ruf(w):
    return w.hall(summe(knarren(w, 0.9), 0.4 * folge(w, lambda: band(w.knack(3000, 0.03), 300, 1800) * 3, w.r.integers(2, 5), 0.09), 0.3 * laub(w, 0.8, 40)), 0.7, 0.2)


def holz_schmerz(w):
    return w.hall(summe(0.9 * band(w.knack(4000, 0.05), 250, 2500) * 3, 0.7 * knarren(w, 0.35), 0.5 * wumm(w, 0.3, 170, 70, 0.06)), 0.5, 0.18)


def kaefer_ruf(w):
    return w.hall(folge(w, lambda: 0.8 * band(w.knack(8000, 0.008), 1800, 7000), w.r.integers(14, 24), 0.032), 0.4, 0.15, 8000)


def kaefer_schmerz(w):
    t = w.t(0.22)
    kreisch = np.sign(np.sin(TAU * np.cumsum(1500 - 2500 * t) / SR)) * huelle(t, 0.005, 0.07)
    return w.hall(summe(0.5 * band(kreisch, 1200, 7000), 0.7 * w.knack(5000, 0.03)), 0.4, 0.15, 8000)


# ---------------------------------------------------------------- Orte (Schleifen)

def see(w):
    """Kleine Wellen am Steg, Holz ächzt leise."""
    s = 23
    y = 0.12 * norm(band(w.rausch(s), 200, 1400)) * wellen(w, s, 0.5, 0.3)
    p = 0.3
    while p < s - 2:
        k = summe(0.6 * fauchen(w, 1.0, 250, 2200, 0.18, 0.2), 0.5 * w.koerner(0.8, 14, lambda: w.tropfen(w.r.uniform(350, 1300), w.r.uniform(0.04, 0.1), w.r.random() ** 2))) * w.r.uniform(0.3, 0.9)
        i = int(p * SR)
        y[i:i + len(k)] += k
        p += w.r.uniform(1.1, 2.3)
    for _ in range(3):
        k, i = 0.12 * knarren(w, 0.8), int(w.r.uniform(1, s - 2) * SR)
        y[i:i + len(k)] += k
    return schleife(y)


def dorf(w):
    """Reges Dorf: fernes Stimmengewirr ohne Worte, Hämmern, Geschirr, Schritte."""
    s = 27
    y = np.zeros(int(s * SR))
    for _ in range(95):   # Silbenketten in vielen Tonlagen ergeben Gemurmel
        f, p, laut = w.r.choice((115, 135, 190, 215, 250)) * w.r.uniform(0.9, 1.1), w.r.uniform(0, s - 2), w.r.uniform(0.04, 0.2)
        for _ in range(w.r.integers(3, 8)):
            d = w.r.uniform(0.09, 0.2)
            k = laut * kehle(w, d, f, 0.25, ((w.r.uniform(350, 750), 1), (w.r.uniform(1000, 2100), .5)), (1, w.r.uniform(0.9, 1.15), 0.92)) * np.sin(np.pi * w.t(d) / d)
            i = int(p * SR)
            e = min(len(y), i + len(k))
            y[i:e] += k[:e - i]
            p += d + w.r.uniform(0.0, 0.07)
    y = filt(y, 1700, "low")
    for zahl, bauen in ((3, lambda: 0.12 * folge(w, lambda: glocke(w, 1250, 0.18), 4, 0.42)), (6, lambda: 0.05 * w.ping(w.r.uniform(2500, 4200), 0.25)), (5, lambda: 0.2 * folge(w, lambda: schritt_holz(w), 4, 0.5))):
        y += w.koerner(s, zahl, bauen)
    return schleife(w.hall(y, 1.0, 0.45, 2500)[:len(y)] + 0.03 * norm(band(w.rausch(s), 150, 900)))


def kamin(w):
    """Große Halle: Kaminfeuer und die Weite des Raums."""
    s = 19
    y = 0.25 * norm(filt(w.braun(s), 350, "low")) * wellen(w, s, 2.0, 0.5) + 0.07 * norm(band(w.rausch(s), 400, 2500)) * wellen(w, s, 3.0, 0.3)
    y += 0.7 * w.koerner(s, 170, lambda: w.knack(w.r.uniform(1500, 7000), w.r.uniform(0.004, 0.018), w.r.random() ** 4))
    return schleife(w.hall(y, 1.8, 0.25)[:len(y)])


def wald_nacht(w):
    """Eulen in der Ferne, Rascheln, leises Knacken."""
    s = 31
    y = 0.1 * norm(band(w.rausch(s), 200, 1500)) * wellen(w, s, 0.35, 0.2)
    for p, f in ((3, 390), (14, 345), (22.5, 390)):
        for ab, d in ((0, 0.35), (0.75, 0.14), (1.0, 0.14), (1.3, 0.6)):
            t = w.t(d)
            k = 0.35 * np.sin(TAU * f * (1 + 0.02 * np.sin(np.pi * t / d)) * t) * np.sin(np.pi * t / d) ** 1.2
            i = int((p + ab) * SR)
            y[i:i + len(k)] += k
    y += w.koerner(s, 7, lambda: 0.1 * laub(w, w.r.uniform(0.3, 0.8), 30)) + w.koerner(s, 5, lambda: 0.25 * band(w.knack(3000, 0.03), 400, 2500))
    return schleife(w.hall(y, 2.6, 0.45, 3000)[:len(y)])


def wald_duester(w):
    """Kein Vogel. Ächzende Stämme, tiefes Atmen, weit weg ein Heulen."""
    s = 33
    t = w.t(s)
    y = 0.5 * norm(filt(w.braun(s), 160, "low")) * wellen(w, s, 0.3, 0.15) + 0.09 * norm(band(w.rausch(s), 300, 900)) * (0.5 + 0.5 * np.sin(TAU * t * 5 / s)) ** 2
    y += w.koerner(s, 6, lambda: 0.3 * knarren(w, w.r.uniform(0.8, 1.6)))
    for p in (9.0, 23.0):
        k, i = 0.22 * kehle(w, 2.6, 330, 0.08, ((500, 1), (1000, .3)), (0.75, 1.1, 1.2, 1.15, 0.8)) * np.sin(np.pi * w.t(2.6) / 2.6) ** 1.5, int(p * SR)
        y[i:i + len(k)] += k
    return schleife(w.hall(y, 3.0, 0.5, 1800)[:len(y)])


def wald_magisch(w):
    """Schwebendes Leuchten, einzelne Lichtpunkte klingen auf."""
    s = 29
    t = w.t(s)
    y = sum(0.05 * np.sin(TAU * round(f * s) / s * t) * (0.5 + 0.5 * np.sin(TAU * k * t / s + k)) for f, k in ((392, 3), (587.3, 4), (784, 5), (880, 2)))
    y += w.koerner(s, 55, lambda: 0.3 * w.ping(w.r.choice((1175, 1319, 1568, 1760, 1976, 2349, 2637)), w.r.uniform(0.6, 1.6), w.r.random() ** 2))
    y += 0.06 * norm(band(w.rausch(s), 300, 2500)) * wellen(w, s, 0.4, 0.2)
    return schleife(w.hall(y, 2.8, 0.5, 8000)[:len(y)])


# ---------------------------------------------------------------- Kampf und Figur

def treffer(w):
    return summe(wumm(w, 0.3, 190, 60, 0.06), 0.7 * filt(w.knack(2600, 0.05), 200, "high"), 0.35 * fauchen(w, 0.2, 500, 2500, 0.002, 0.04))


def held_treffer(w):
    return summe(1.0 * wumm(w, 0.45, 130, 44, 0.12), 0.6 * w.knack(1500, 0.07), 0.3 * fauchen(w, 0.3, 200, 1200, 0.01, 0.08))


def block(w):
    return w.hall(summe(0.5 * glocke(w, w.r.uniform(520, 600), 0.6), 0.6 * wumm(w, 0.3, 200, 80, 0.06), 0.5 * w.knack(6000, 0.02)), 0.8, 0.25)


def parade(w):
    return w.hall(summe(0.6 * glocke(w, 1046.5, 1.2), 0.45 * glocke(w, 1568, 1.0), 0.5 * w.knack(9000, 0.02), 0.5 * wumm(w, 0.4, 240, 70, 0.08)), 1.6, 0.35, 9000)


def abprall(w):
    return w.hall(summe(0.5 * glocke(w, w.r.uniform(300, 340), 0.35), 0.6 * w.knack(3500, 0.03), 0.3 * strom(w, 0.2, 0.05)), 0.5, 0.2)


def bruch(w):
    s = w.koerner(0.9, 110, lambda: w.ping(w.r.uniform(1400, 7500), w.r.uniform(0.04, 0.2), w.r.random() ** 2), lambda p: (1 - p) ** 3)
    return w.hall(summe(norm(s), 0.8 * wumm(w, 0.5, 210, 50, 0.13), 0.7 * w.knack(7000, 0.04)), 1.2, 0.3, 8000)


def tod(w):
    s = 1.2
    t = w.t(s)
    seufzer = norm(band(w.rausch(s), 200, 1500)) * huelle(t, 0.12, 0.3) + 0.35 * gleiten(t, 330, 90, 2.5) * huelle(t, 0.08, 0.35)
    return w.hall(summe(0.8 * seufzer, 0.7 * wumm(w, 0.6, 110, 36, 0.18)), 1.5, 0.4, 3500)


def ausweichen(w):
    s = 0.38
    t = w.t(s)
    return norm(band(w.rausch(s), 350, 2600)) * np.sin(np.pi * t / s) ** 2 + 0.25 * laub(w, s, 25)


def aufkommen(w):
    return summe(0.9 * wumm(w, 0.3, 120, 48, 0.07), 0.5 * w.knack(1800, 0.06), 0.3 * laub(w, 0.25, 14))


def schritt_gras(w):
    return summe(0.6 * laub(w, w.r.uniform(0.13, 0.19), 26), 0.5 * wumm(w, 0.14, 110, 55, 0.03), 0.25 * w.knack(900, 0.04))


def schritt_holz(w):
    return summe(0.8 * wumm(w, 0.18, w.r.uniform(190, 240), 95, 0.035), 0.5 * band(w.knack(2500, 0.03), 300, 1600), 0.12 * knarren(w, 0.15))


def schritt_nass(w):
    b = w.koerner(0.16, 12, lambda: w.tropfen(w.r.uniform(700, 2600), 0.03, w.r.random()))
    return summe(0.6 * fauchen(w, 0.18, 900, 6000, 0.012, 0.035), 0.5 * b)


def schritt_erde(w):
    return summe(0.8 * wumm(w, 0.16, 125, 58, 0.035), 0.45 * band(w.knack(1500, 0.05), 150, 1200) * 2, 0.15 * geroell(w, 0.12, 8))


def schritt_laub(w):
    return summe(0.9 * laub(w, w.r.uniform(0.2, 0.28), 48), 0.4 * wumm(w, 0.14, 110, 55, 0.03), 0.3 * band(w.knack(4000, 0.02), 700, 3500) * (w.r.random() < 0.4))


def schritt_kies(w):
    k = w.koerner(0.2, 60, lambda: band(w.knack(8000, w.r.uniform(0.004, 0.012), w.r.random() ** 2), 900, 6500), lambda p: np.sin(np.pi * p ** 0.7))
    return summe(0.9 * norm(k), 0.4 * wumm(w, 0.14, 120, 60, 0.03))


def schritt_schnee(w):
    s = w.r.uniform(0.2, 0.27)
    t = w.t(s)
    knirsch = norm(band(w.rausch(s), 700, 4500)) * np.repeat(w.r.random(int(s * 190) + 1), SR // 190 + 1)[:len(t)] * np.sin(np.pi * t / s)
    return summe(0.8 * knirsch, 0.45 * wumm(w, 0.18, 95, 50, 0.04))


def schritt_wasser(w):
    b = w.koerner(0.35, 26, lambda: w.tropfen(w.r.uniform(350, 1700), w.r.uniform(0.03, 0.08), w.r.random()))
    return summe(0.8 * fauchen(w, 0.35, 350, 4500, 0.03, 0.08), 0.6 * norm(b))


def schritt_stoff(w):
    return summe(0.8 * filt(wumm(w, 0.16, 105, 52, 0.035), 400, "low"), 0.25 * filt(fauchen(w, 0.14, 250, 1500, 0.015, 0.03), 1500, "low"))


# ---------------------------------------------------------------- Menü und Aufträge

def ui_wechsel(w):
    return 0.6 * w.ping(1175, 0.06) + 0.2 * w.ping(2350, 0.06)


def ui_ok(w):
    return w.hall(summe(w.ping(784, 0.16), np.concatenate([np.zeros(int(0.05 * SR)), w.ping(1175, 0.25)])), 0.5, 0.2)


def melodie(w, toene, abstand):
    return w.hall(summe(*[np.concatenate([np.zeros(int(i * abstand * SR)), glocke(w, f, 0.9, 0.7)]) for i, f in enumerate(toene)]), 1.6, 0.35)


def auftrag_neu(w):
    return melodie(w, (440, 587.3), 0.16)


def auftrag_fertig(w):
    return melodie(w, (440, 554.4, 659.3, 880), 0.13)


ZAUBER = {"Glut": (glut_los, glut_ein), "Firn": (firn_los, firn_ein), "Strom": (strom_los, strom_ein), "Hall": (hall_los, hall_ein),
          "Grund": (grund_los, grund_ein), "Quell": (quell_los, quell_ein), "Wachs": (wachs_los, wachs_ein), "Urton": (urton_los, urton_ein),
          "Licht": (licht_los, licht_ein), "Dunkel": (dunkel_los, dunkel_ein), "Hieb": (hieb_los, hieb_ein)}

TIERE = {"Fuchs": (fuchs_ruf, fuchs_schmerz), "Baer": (baer_ruf, baer_schmerz), "Hund": (hund_ruf, hund_schmerz), "Kroete": (kroete_ruf, kroete_schmerz),
         "Natter": (natter_ruf, natter_schmerz), "Pilz": (pilz_ruf, pilz_schmerz), "Golem": (golem_ruf, golem_schmerz), "Geist": (geist_ruf, geist_schmerz),
         "Holz": (holz_ruf, holz_schmerz), "Kaefer": (kaefer_ruf, kaefer_schmerz)}

SCHLEIFEN = {"Regen": regen, "Wind": wind, "Grillen": grillen, "Voegel": voegel, "See": see, "Dorf": dorf, "Kamin": kamin,
             "WaldNacht": wald_nacht, "WaldDuester": wald_duester, "WaldMagisch": wald_magisch}

EINZELN = {"Donner": (donner, 3), "Laden": (laden, 1), "Treffer": (treffer, 4), "HeldTreffer": (held_treffer, 3), "Block": (block, 2), "Parade": (parade, 1),
           "Abprall": (abprall, 2), "Bruch": (bruch, 1), "Tod": (tod, 3), "Ausweichen": (ausweichen, 2), "Aufkommen": (aufkommen, 2),
           "SchrittGras": (schritt_gras, 6), "SchrittHolz": (schritt_holz, 6), "SchrittNass": (schritt_nass, 5),
           "SchrittErde": (schritt_erde, 6), "SchrittLaub": (schritt_laub, 6), "SchrittKies": (schritt_kies, 6), "SchrittSchnee": (schritt_schnee, 6),
           "SchrittWasser": (schritt_wasser, 6), "SchrittStoff": (schritt_stoff, 6), "SchildAuf": (schild_auf, 2), "SchildZu": (schild_zu, 1),
           "UiWechsel": (ui_wechsel, 1), "UiOk": (ui_ok, 1), "AuftragNeu": (auftrag_neu, 1), "AuftragFertig": (auftrag_fertig, 1)}


def speichern(ordner, name, x, schleifend=False):
    x = filt(x, 28, "high") if not schleifend else x - np.mean(x)
    if not schleifend:   # Stille am Ende weg, weich ausblenden
        laut = np.nonzero(np.abs(x) > 0.002 * np.max(np.abs(x)))[0]
        x = x[:laut[-1] + 1]
        n = min(len(x) // 4, int(0.03 * SR))
        x[-n:] *= np.linspace(1, 0, n)
    x = np.tanh(norm(x, 1.25)) / np.tanh(1.25) * 0.89   # leichte Sättigung, Spitze -1 dB
    with wave.open(os.path.join(ordner, "S_%s.wav" % name), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((x * 32767).astype("<i2").tobytes())
    rms = 20 * np.log10(np.sqrt(np.mean(x ** 2)))
    spek = np.abs(np.fft.rfft(x)) ** 2
    mitte = np.sum(spek * np.fft.rfftfreq(len(x), 1 / SR)) / np.sum(spek)
    print("%-18s %5.2f s  %6.1f dB  Schwerpunkt %5d Hz" % (name, len(x) / SR, rms, mitte))


def main():
    ordner = sys.argv[1] if len(sys.argv) > 1 else os.path.join("Saved", "Klang")
    nur = sys.argv[2] if len(sys.argv) > 2 else ""
    os.makedirs(ordner, exist_ok=True)
    auftraege = [(n, f, True) for n, f in SCHLEIFEN.items()]
    for ton, (los, ein) in ZAUBER.items():
        auftraege += [("%s_%s_%02d" % (ton, art, i), f, False) for art, f in (("Los", los), ("Ein", ein)) for i in (1, 2, 3)]
    for tier, (ruf, schmerz) in TIERE.items():
        auftraege += [("%s_%s_%02d" % (tier, art, i), f, False) for art, f, zahl in (("Ruf", ruf, 3), ("Schmerz", schmerz, 2)) for i in range(1, zahl + 1)]
    for n, (f, zahl) in EINZELN.items():
        auftraege += [("%s_%02d" % (n, i + 1), f, False) for i in range(zahl)]
    for name, f, schleifend in auftraege:
        if nur in name:
            speichern(ordner, name, f(Werk(name)), schleifend)


if __name__ == "__main__":
    main()
