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
          "Grund": (grund_los, grund_ein), "Quell": (quell_los, quell_ein), "Wachs": (wachs_los, wachs_ein), "Urton": (urton_los, urton_ein)}

SCHLEIFEN = {"Regen": regen, "Wind": wind, "Grillen": grillen, "Voegel": voegel}

EINZELN = {"Donner": (donner, 3), "Laden": (laden, 1), "Treffer": (treffer, 4), "HeldTreffer": (held_treffer, 3), "Block": (block, 2), "Parade": (parade, 1),
           "Abprall": (abprall, 2), "Bruch": (bruch, 1), "Tod": (tod, 3), "Ausweichen": (ausweichen, 2), "Aufkommen": (aufkommen, 2),
           "SchrittGras": (schritt_gras, 6), "SchrittHolz": (schritt_holz, 6), "SchrittNass": (schritt_nass, 5),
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
    for n, (f, zahl) in EINZELN.items():
        auftraege += [("%s_%02d" % (n, i + 1), f, False) for i in range(zahl)]
    for name, f, schleifend in auftraege:
        if nur in name:
            speichern(ordner, name, f(Werk(name)), schleifend)


if __name__ == "__main__":
    main()
