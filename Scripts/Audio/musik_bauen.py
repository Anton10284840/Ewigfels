"""Erzeugt die Musik des Spiels: Noten stehen hier im Skript (eigene Kompositionen), den Klang liefern echte Instrumente
aus der freien SoundFont „MuseScore General“ (MIT/CC0, kommerziell erlaubt, siehe CREDITS.md).

    python Scripts/Audio/musik_bauen.py [Zielordner] [Namensteil]     Standard: Saved/Musik
    Braucht: fluidsynth, numpy, scipy und die SoundFont (Umgebungsvariable EWIGFELS_SOUNDFONT = Pfad zur .sf2)

Danach importiert Scripts/Python/import_klang.py die WAV-Dateien nach /Game/Audio/Music.
Welches Stück wann läuft: Content/Data/World/Musik.json.

Leitmotiv „Nocturna“: MOTIV (Moll) und MOTIV_DUR. Es taucht in Menü, Schloss, Nacht, Halle, Kampf und Boss auf.
"""
import os
import re
import struct
import subprocess
import sys
import tempfile
import warnings
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

warnings.filterwarnings("ignore", category=wavfile.WavFileWarning)

SR = 48000
TPQ = 480
SOUNDFONT = os.environ.get("EWIGFELS_SOUNDFONT", "/usr/share/sounds/sf2/MuseScore_General_Full.sf2")

HARFE, STREICHER, TREMOLO, PIZZ, CHOR, OOH = 46, 48, 44, 45, 52, 53
CELESTA, GLOCKENSPIEL, VIBRAFON, MARIMBA, ROEHREN = 8, 9, 11, 12, 14
AKKORDEON, GITARRE, GEIGE, CELLO, BASS, PAUKE = 21, 24, 40, 42, 43, 47
TROMPETE, POSAUNE, TUBA, HORN = 56, 57, 58, 60
OBOE, ENGLISCHHORN, FAGOTT, KLARINETTE, PICCOLO, FLOETE, TAIKO = 68, 69, 70, 71, 72, 73, 116

# Ausgleich in dB: Bläser sind in der SoundFont viel lauter aufgenommen als Zupf- und Schlaginstrumente (gemessen)
AUSGLEICH = {HORN: -4, TROMPETE: -5, FLOETE: -4, OBOE: -4, KLARINETTE: -4, FAGOTT: -4, ENGLISCHHORN: -3, GEIGE: -2, STREICHER: -2, HARFE: 2, PIZZ: 5, GLOCKENSPIEL: 8,
              CELESTA: 5, VIBRAFON: 7, MARIMBA: 4, OOH: 5, CHOR: 4, BASS: 3, TUBA: 2, PAUKE: -1, TAIKO: 3, ROEHREN: 2, "drums": 7}

STUFEN = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
AKKORDE = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "sus4": (0, 5, 7), "sus2": (0, 2, 7), "dim": (0, 3, 6), "add9": (0, 4, 7, 14)}


def ton(name):
    """'F#5' → MIDI-Nummer."""
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    return 12 * (int(m[3]) + 1) + STUFEN[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]]


def akkord(name):
    """'Dm/F' → (Bass 0–11, Töne 0–11)."""
    oben, _, unten = name.partition("/")
    m = re.fullmatch(r"([A-G][#b]?)(.*)", oben)
    grund = ton(m[1] + "0") % 12
    return (ton(unten + "0") % 12 if unten else grund), [(grund + i) % 12 for i in AKKORDE[m[2]]]


class Stueck:
    def __init__(self, name, tempo, takt, folge, raum=1.8, anteil=0.22, schleife=True):
        self.name, self.tempo, self.takt, self.raum, self.anteil, self.schleife = name, tempo, takt, raum, anteil, schleife
        self.folge = folge.split()
        self.r = np.random.default_rng(zlib.crc32(name.encode()))
        self.ereignisse, self.kanaele, self.melodien = [], {}, []

    @property
    def schlaege(self):
        return len(self.folge) * self.takt

    def kanal(self, programm, laut, pan, hall):
        """Je Instrument und Mischung ein MIDI-Kanal (9 = Schlagzeug)."""
        k = (programm, laut, pan)
        if k not in self.kanaele:
            frei = [c for c in range(16) if c != 9][len([1 for p in self.kanaele if p[0] != "drums"])] if programm != "drums" else 9
            self.kanaele[k] = frei
            pegel = min(127, round(laut * 10 ** (AUSGLEICH.get(programm, 0) / 40)))
            for cc, w in ((7, pegel), (10, pan), (91, hall)):
                self.ereignisse.append((0, 0, bytes((0xB0 | frei, cc, w))))
            self.ereignisse.append((0, 1, bytes((0xC0 | frei, 48 if programm == "drums" else programm))))
        return self.kanaele[k]

    def note(self, k, zeit, dauer, hoehe, staerke, locker=0.012):
        """locker: menschliche Ungenauigkeit in Sekunden."""
        zeit = max(0.0, zeit + self.r.normal(0, locker) * self.tempo / 60)
        staerke = int(np.clip(staerke * self.r.uniform(0.92, 1.06), 1, 127))
        a, e = int(zeit * TPQ), int((zeit + max(dauer, 0.05)) * TPQ)
        self.ereignisse += [(a, 3, bytes((0x90 | k, hoehe, staerke))), (e, 2, bytes((0x80 | k, hoehe, 0)))]

    # ---- Stimmen
    def melodie(self, programm, ab, text, staerke=84, laut=100, pan=64, hall=40, oktave=0, legato=0.97, tempo=1.0):
        """text: 'D5:1.5 E5:.5 -:1', Dauer in Schlägen. ab = Takt. tempo 2 = halb so schnell."""
        k, z = self.kanal(programm, laut, pan, hall), ab * self.takt
        for t in text.split():
            if t == "|":
                continue
            hoehe, _, dauer = t.partition(":")
            d = float(dauer) * tempo
            if hoehe != "-":
                h = ton(hoehe) + 12 * oktave
                betont = 1.08 if abs(z % self.takt) < 0.01 else 1.0
                self.note(k, z, d * legato, h, staerke * betont)
                if programm != TAIKO:
                    self.melodien.append((z, d, h))
            z += d

    def flaeche(self, programm, ab, bis, staerke=60, laut=80, pan=64, hall=60, lage=60, stimmen=3, bogen=True):
        """Liegende Akkorde, jede Stimme geht zum nächstgelegenen Ton."""
        k, vorher, i = self.kanal(programm, laut, pan, hall), None, ab
        while i < bis:
            j = i + 1
            while j < bis and self.folge[j] == self.folge[i]:
                j += 1
            toene = akkord(self.folge[i])[1]
            if vorher is None:
                lagen = sorted(n for n in range(lage - 6, lage + 18) if n % 12 in toene)[:stimmen]
            else:
                lagen = []
                for v in vorher:
                    moeglich = [n for n in range(lage - 8, lage + 20) if n % 12 in toene and n not in lagen]
                    lagen.append(min(moeglich, key=lambda n: (abs(n - v), n)))
            vorher = sorted(lagen)
            d = (j - i) * self.takt
            for n in vorher:
                self.note(k, i * self.takt, d * 1.02, n, staerke, 0.02)
            if bogen:   # Schwellen über den Akkord
                for s in range(0, int(d * 4)):
                    w = 82 + 40 * np.sin(np.pi * (s + 0.5) / (d * 4))
                    self.ereignisse.append((int((i * self.takt + s / 4) * TPQ), 1, bytes((0xB0 | k, 11, int(w)))))
            i = j

    def muster(self, programm, ab, bis, stufen, schritt, staerke=66, laut=85, pan=64, hall=40, lage=48, dauer=None, betonung=()):
        """Zerlegter Akkord: stufen zählt Akkordtöne ab lage aufwärts, None = Pause, Tupel = gleichzeitig."""
        k = self.kanal(programm, laut, pan, hall)
        for t in range(ab, bis):
            toene = akkord(self.folge[t])[1]
            grund = lage + (toene[0] - lage) % 12
            leiter = sorted(grund + (x - toene[0]) % 12 + 12 * o for x in toene for o in range(4))
            z, n = 0.0, 0
            while z < self.takt - 1e-6:
                s = stufen[n % len(stufen)]
                for x in (s if isinstance(s, tuple) else (s,)):
                    if x is not None:
                        self.note(k, t * self.takt + z, dauer or schritt * 0.95, leiter[x], staerke * (1.25 if n % len(stufen) in betonung else 1))
                z, n = z + schritt, n + 1

    def bass(self, programm, ab, bis, wann, staerke=78, laut=95, pan=64, lage=33, hall=20, dauer=0.9):
        """wann: Liste (Schlag, 0 = Basston | 1 = Quinte)."""
        k = self.kanal(programm, laut, pan, hall)
        for t in range(ab, bis):
            unten, toene = akkord(self.folge[t])
            for s, welche in wann:
                p = toene[2] if welche else unten
                self.note(k, t * self.takt + s, dauer, lage + (p - lage) % 12, staerke)

    def schlag(self, ab, bis, was, laut=90, hall=40):
        """was: {MIDI-Trommel: ((Schlag, Stärke), …)}"""
        k = self.kanal("drums", laut, 64, hall)
        for t in range(ab, bis):
            for trommel, schlaege in was.items():
                for s, st in schlaege:
                    self.note(k, t * self.takt + s, 0.2, trommel, st, 0.006)

    def wirbel(self, programm, takt, laenge, hoehe, von=30, bis=110, laut=100):
        k, n = self.kanal(programm, laut, 64, 50), int(laenge * 8)
        for i in range(n):
            self.note(k, takt * self.takt - laenge + i / 8, 0.12, ton(hoehe), von + (bis - von) * (i / n) ** 1.5, 0.004)

    # ---- Prüfen und Ausgeben
    def reibungen(self):
        """Lange Melodietöne, die einen Halbton neben einem Akkordton liegen (klingt meist falsch)."""
        aus = []
        for z, d, h in self.melodien:
            toene = akkord(self.folge[min(len(self.folge) - 1, int(z / self.takt + 1e-6))])[1]
            if d > self.takt / 3 + 0.01 and h % 12 not in toene and any((h - x) % 12 in (1, 11) for x in toene):
                aus.append("Takt %d: %s über %s" % (z // self.takt + 1, h, self.folge[int(z / self.takt)]))
        return aus

    def midi(self):
        spur, vorher = bytearray(b"\x00\xff\x51\x03" + struct.pack(">I", int(60e6 / self.tempo))[1:]), 0
        for zeit, _, daten in sorted(self.ereignisse, key=lambda e: (e[0], e[1])):
            d, vorher = zeit - vorher, zeit
            vlq = [d & 0x7F]
            while d > 0x7F:
                d >>= 7
                vlq.append((d & 0x7F) | 0x80)
            spur += bytes(reversed(vlq)) + daten
        spur += b"\x00\xff\x2f\x00"
        return b"MThd" + struct.pack(">IHHH", 6, 0, 1, TPQ) + b"MTrk" + struct.pack(">I", len(spur)) + bytes(spur)

    def rechnen(self):
        with tempfile.TemporaryDirectory() as ordner:
            mid, wav = os.path.join(ordner, "a.mid"), os.path.join(ordner, "a.wav")
            with open(mid, "wb") as f:
                f.write(self.midi())
            subprocess.run(["fluidsynth", "-ni", "-q", "-r", str(SR), "-g", "0.35", "-o", "synth.polyphony=512", "-o", "synth.reverb.active=0", "-o", "synth.chorus.active=0",
                            "-O", "float", "-T", "wav", "-F", wav, SOUNDFONT, mid], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            x = wavfile.read(wav)[1].astype(np.float64)
        n = int(round(self.schlaege * 60 / self.tempo * SR))
        x = np.concatenate([x, np.zeros((max(0, n + SR - len(x)), 2))])
        # Raum: links und rechts verschiedene Rauschfahnen, dunkler ausklingend
        t = np.arange(int(self.raum * 1.4 * SR)) / SR
        fahne = self.r.standard_normal((len(t), 2)) * np.exp(-t * 6.9 / self.raum)[:, None] * np.minimum(1, t / 0.012)[:, None]
        fahne = sosfilt(butter(1, (180, 4200), "band", fs=SR, output="sos"), fahne, axis=0)
        fahne /= np.sqrt(np.sum(fahne ** 2, axis=0))
        nass = np.stack([fftconvolve(0.75 * x[:, c] + 0.25 * x[:, 1 - c], fahne[:, c]) for c in (0, 1)], axis=1)
        y = np.concatenate([x, np.zeros((len(nass) - len(x), 2))]) + self.anteil * nass
        y = sosfilt(butter(2, 30, "high", fs=SR, output="sos"), y, axis=0)
        if self.schleife:   # nahtlos: Ausklang nach dem letzten Takt klingt in den Anfang hinein
            rest, y = y[n:], y[:n].copy()
            m = min(len(rest), n)
            y[:m] += rest[:m]
        else:
            laut = np.nonzero(np.abs(y).max(axis=1) > 0.001 * np.abs(y).max())[0]
            y = y[:laut[-1] + 1]
            y[-SR // 4:] *= np.linspace(1, 0, SR // 4)[:, None]
        return y


def angleichen(y, ziel=-19.0):
    """Gleiche empfundene Lautstärke für alle Stücke (vereinfacht nach BS.1770), Spitzen weich begrenzt."""
    k = sosfilt(butter(1, 100, "high", fs=SR, output="sos"), y, axis=0)
    k = k + 0.6 * sosfilt(butter(1, 1500, "high", fs=SR, output="sos"), k, axis=0)
    fenster = np.array([np.mean(k[i:i + SR // 2] ** 2) * 2 for i in range(0, max(1, len(k) - SR // 2), SR // 4)])
    fenster = fenster[fenster > fenster.max() * 0.03]
    y = y * 10 ** ((ziel - 10 * np.log10(np.mean(fenster))) / 20)
    grenze = 0.6
    a = np.abs(y)
    return np.where(a > grenze, np.sign(y) * (grenze + (0.89 - grenze) * np.tanh((a - grenze) / (0.89 - grenze))), y)


# ---------------------------------------------------------------- Themen

MOTIV = ("A4:1.5 D5:.5 E5:1 F5:1 | E5:1.5 D5:.5 C5:2 | D5:1.5 F5:.5 A5:1 G5:1 | A5:4 | "
         "Bb5:1.5 A5:.5 G5:1 F5:1 | F5:1 E5:1 D5:1 A4:1 | D5:1.5 C5:.5 Bb4:1 D5:1 | E5:3 -:1")
MOTIV_F = "Dm C Bb F Gm Dm Bb A "
MOTIV_DUR = ("A4:1.5 D5:.5 E5:1 F#5:1 | E5:1.5 D5:.5 C#5:2 | D5:1.5 F#5:.5 B5:1 A5:1 | A5:4 | "
             "B5:1.5 A5:.5 G5:1 F#5:1 | F#5:1 E5:1 D5:1 A4:1 | D5:1.5 C#5:.5 B4:1 D5:1 | E5:3 -:1")
MOTIV_DUR_F = "D A Bm D G D G A "
ANTWORT = ("D5:1 F5:2 D5:1 | E5:1 G5:2 E5:1 | F5:1.5 G5:.5 A5:2 | E5:2 C5:2 | "
           "D5:1 F5:1 Bb5:2 | G5:1 E5:1 C5:2 | A5:3 G5:1 | E5:2 C#5:2")
ANTWORT_F = "Bb C Dm Am Bb C F A "


def menue():
    s = Stueck("Menue", 76, 4, MOTIV_F + ANTWORT_F + MOTIV_F + "Bb C Dm Dm Bb Gm Asus4 A", 2.6, 0.3)
    s.muster(HARFE, 0, 32, (0, 2, 3, 4, 5, 4, 3, 2), 0.5, 58, 88, 44, lage=45, dauer=1.4, betonung=(0,))
    s.flaeche(STREICHER, 0, 32, 58, 78, 72, lage=57, stimmen=4)
    s.flaeche(OOH, 8, 24, 56, 74, 58, lage=60)
    s.melodie(AKKORDEON, 0, MOTIV, 78, 92, 60)
    s.melodie(FLOETE, 8, ANTWORT, 80, 92, 74)
    s.melodie(CELLO, 8, "Bb3:4 C4:4 D4:4 C4:4 Bb3:4 G3:4 A3:4 A3:4", 66, 80, 50)
    s.melodie(STREICHER, 16, MOTIV, 92, 104, 60, oktave=0)
    s.melodie(HORN, 16, "D4:4 C4:4 D4:4 C4:4 D4:4 D4:4 Bb3:4 A3:2 C#4:2", 74, 92, 48)
    s.melodie(GLOCKENSPIEL, 16, MOTIV, 46, 62, 84, oktave=0)
    s.bass(BASS, 8, 32, ((0, 0), (2, 1)), 70, 92, dauer=1.9)
    for t in (16, 20):
        s.wirbel(PAUKE, t, 2, "D3" if t == 16 else "A2", 20, 80, 88)
    s.schlag(16, 17, {49: ((0, 70),)}, 70)
    s.melodie(AKKORDEON, 24, "D5:2 F5:2 | E5:2 C5:2 | D5:3 A4:1 | D5:4 | F5:2 D5:2 | Bb4:2 D5:2 | E5:2 D5:2 | C#5:4", 70, 86, 60)
    s.flaeche(CHOR, 16, 24, 54, 70, 64, lage=62)
    return s


def prolog():
    s = Stueck("Prolog", 66, 3, "Dm Dm Bb Bb Gm Gm A A Dm C Bb F Gm Dm Asus4 A Dm Dm Bb Bb Gm A Dm Dm", 3.2, 0.38)
    s.muster(HARFE, 0, 24, (0, 2, 3, 4, 3, 2), 0.5, 54, 88, 48, lage=38, dauer=1.6, betonung=(0,))
    s.flaeche(OOH, 0, 24, 50, 74, 70, lage=57)
    s.flaeche(STREICHER, 8, 24, 50, 72, 56, lage=50)
    s.melodie(ENGLISCHHORN, 2, "D5:2 F5:1 | D5:3 | Bb4:2 D5:1 | G4:3 | A4:3 | -:3", 70, 88, 60)
    s.melodie(AKKORDEON, 8, "A4:1.5 D5:.5 F5:1 | E5:2 C5:1 | D5:1 F5:1 Bb5:1 | A5:3 | G5:1.5 A5:.5 Bb5:1 | F5:2 D5:1 | E5:2 D5:1 | C#5:3", 72, 90, 64)
    s.melodie(FLOETE, 16, "D5:3 | F5:2 A5:1 | F5:3 | D5:3 | Bb4:2 D5:1 | C#5:3 | D5:3 | -:3", 64, 84, 76)
    s.melodie(ROEHREN, 0, "D4:12 G4:6 A4:6 | D4:12 | G4:6 A4:6 D4:12", 40, 66, 84)
    s.bass(BASS, 8, 24, ((0, 0),), 60, 84, dauer=2.8)
    return s


def schloss_tag():
    s = Stueck("Schloss_Tag", 104, 4, MOTIV_DUR_F * 2 + "G A F#m Bm G Em A A D A Bm D G D A D", 1.9, 0.22)
    s.bass(PIZZ, 0, 32, ((0, 0), (2, 1)), 80, 100, 56, lage=38, dauer=0.5)
    s.muster(PIZZ, 0, 32, (None, (3, 4), None, (3, 4)), 1, 62, 90, 74, lage=50, dauer=0.4)
    s.muster(HARFE, 8, 32, (0, 1, 2, 3, 4, 3, 2, 1), 0.5, 46, 74, 40, lage=57, dauer=0.8)
    s.melodie(KLARINETTE, 0, MOTIV_DUR, 82, 96, 58, legato=0.85)
    s.melodie(GLOCKENSPIEL, 3, "-:2 F#5:.5 A5:.5 D6:1", 52, 70, 86)
    s.melodie(GLOCKENSPIEL, 7, "-:1 E5:.5 A5:.5 C#6:1 A5:1", 52, 70, 86)
    s.melodie(FLOETE, 8, MOTIV_DUR, 82, 96, 72, legato=0.9)
    s.melodie(FAGOTT, 8, "D3:2 A3:2 | C#3:2 E3:2 | B2:2 F#3:2 | D3:2 A3:2 | G2:2 D3:2 | D3:2 F#3:2 | G2:2 B2:2 | A2:4", 72, 88, 46, legato=0.7)
    # Mittelteil: das Schloss zeigt sich groß
    s.melodie(HORN, 16, "B4:3 D5:1 | C#5:2 A4:2 | A4:3 C#5:1 | D5:4 | B4:2 D5:2 | G5:3 E5:1 | E5:3 D5:1 | C#5:4", 88, 104, 48)
    s.flaeche(STREICHER, 16, 32, 66, 84, 66, lage=60, stimmen=4)
    s.bass(BASS, 16, 32, ((0, 0), (2, 0)), 76, 92, dauer=1.6)
    s.wirbel(PAUKE, 16, 2, "A2", 20, 85, 90)
    s.schlag(16, 24, {81: ((0, 40),)}, 60)
    s.melodie(STREICHER, 24, MOTIV_DUR.rsplit("|", 2)[0] + " | D5:1 E5:1 C#5:2 | D5:3 -:1", 88, 102, 60)
    s.melodie(PICCOLO, 24, "-:2 A5:.5 F#5:.5 D5:1 | -:2 E5:.5 C#5:.5 A4:1 | -:2 F#5:.5 D5:.5 B4:1 | -:4 | -:2 D5:.5 B4:.5 G4:1", 58, 72, 82)
    return s


def nacht():
    s = Stueck("Schloss_Nacht", 64, 4, "Fmaj7 C Dm7 Bbmaj7 F Am Bbmaj7 C Dm C Bb F Gm Dm Bb C Fmaj7 C Dm7 Bbmaj7 F C Fsus2 F", 3.0, 0.36)
    s.muster(HARFE, 0, 24, (0, 1, 2, 3, 4, 3, 2, 1), 0.5, 48, 84, 46, lage=48, dauer=2.0, betonung=(0,))
    s.flaeche(STREICHER, 0, 24, 48, 72, 68, lage=55, stimmen=4)
    s.melodie(CELESTA, 0, "-:2 C5:1 A4:1 | G4:4 | -:2 F5:1 D5:1 | D5:4 | -:2 A5:1 F5:1 | E5:4 | F5:2 D5:2 | E5:4", 54, 80, 80)
    s.melodie(OBOE, 8, "A4:1.5 D5:.5 F5:2 | E5:2 C5:2 | D5:1.5 F5:.5 Bb5:2 | A5:4 | Bb5:2 G5:2 | F5:2 D5:2 | D5:1.5 C5:.5 Bb4:2 | C5:4", 62, 84, 58)
    s.melodie(FLOETE, 16, "A5:3 C5:1 | G5:4 | F5:2 D5:2 | F5:4 | A5:2 F5:2 | E5:2 G5:2 | G5:2 C5:2 | F5:4", 58, 82, 72)
    s.flaeche(OOH, 8, 24, 44, 66, 60, lage=60)
    s.bass(BASS, 8, 24, ((0, 0),), 54, 82, dauer=3.6)
    return s


def halle():
    a = "D D G A Bm G A A D D G A Bm G A D "
    s = Stueck("Halle", 132, 3, a + "G D Em Bm G D A A Bm F#m G D Em A D D " + a, 2.4, 0.28)
    s.bass(BASS, 0, 48, ((0, 0),), 80, 96, dauer=1.2)
    s.muster(STREICHER, 0, 48, (None, (3, 4, 5), (3, 4, 5)), 1, 58, 76, 74, lage=50, dauer=0.5)
    a1 = "A4:2 D5:1 | F#5:2 E5:1 | D5:1 B4:1 D5:1 | C#5:2 A4:1 | D5:2 F#5:1 | B5:2 G5:1 | E5:1 F#5:1 D5:1 | C#5:3 | "
    a2 = "A4:2 D5:1 | F#5:2 A5:1 | G5:1 F#5:1 D5:1 | E5:2 C#5:1 | D5:2 F#5:1 | G5:2 B5:1 | A5:1 E5:1 C#5:1 | D5:3 "
    b = ("B5:2 G5:1 | A5:2 F#5:1 | G5:1 E5:1 G5:1 | F#5:3 | G5:2 B4:1 | A4:1 D5:1 F#5:1 | E5:3 | E5:3 | "
         "D5:2 F#5:1 | C#5:2 A4:1 | B4:1 D5:1 G5:1 | F#5:3 | G5:1 E5:1 B4:1 | C#5:1 E5:1 A5:1 | D5:3 | D5:3")
    s.melodie(OBOE, 0, a1 + a2, 82, 96, 56, legato=0.88)
    s.melodie(STREICHER, 16, b, 88, 104, 64)
    s.melodie(HORN, 16, "D4:3 A3:3 B3:3 D4:3 D4:3 A3:3 C#4:3 C#4:3 F#4:3 C#4:3 D4:3 A3:3 E4:3 C#4:3 D4:3 D4:3", 70, 90, 46)
    s.melodie(TROMPETE, 32, a1 + a2, 80, 88, 56, legato=0.85)
    s.melodie(FLOETE, 32, a1 + a2, 78, 88, 78, oktave=1, legato=0.85)
    s.flaeche(CHOR, 16, 48, 54, 74, 66, lage=60)
    s.schlag(16, 48, {54: ((1, 34), (2, 30))}, 66)
    s.wirbel(PAUKE, 16, 2, "D3", 20, 80, 88)
    s.wirbel(PAUKE, 32, 3, "A2", 20, 95, 92)
    s.muster(HARFE, 0, 48, (0, 2, 3, 4, 3, 2), 0.5, 44, 72, 40, lage=50, dauer=0.9)
    return s


def unterricht():
    s = Stueck("Unterricht", 100, 4, "Am E Am Am Dm Am B7 E Am E F C Dm Am E Am C G Am Em F C Dm E", 1.2, 0.18)
    s.bass(PIZZ, 0, 24, ((0, 0), (2, 1)), 82, 100, 50, lage=36, dauer=0.4)
    s.muster(MARIMBA, 0, 24, (None, 2, None, 3), 0.5, 56, 82, 80, lage=57, dauer=0.3)
    s.melodie(FAGOTT, 0, "A3:.5 -:.5 C4:.5 E4:.5 D4:.5 C4:.5 B3:.5 A3:.5 | G#3:1 B3:1 E3:1 -:1 | A3:.5 -:.5 C4:.5 E4:.5 A4:1 E4:1 | C4:1 A3:1 -:2 | "
              "D4:.5 -:.5 F4:.5 A4:.5 G4:.5 F4:.5 E4:.5 D4:.5 | C4:1 E4:1 A3:1 -:1 | B3:.5 D#4:.5 F#4:1 D#4:1 B3:1 | E4:2 -:2", 86, 102, 54, legato=0.75)
    s.melodie(KLARINETTE, 8, "A4:.5 -:.5 C5:.5 E5:.5 D5:.5 C5:.5 B4:.5 A4:.5 | G#4:1 B4:1 E5:1 -:1 | F5:.5 -:.5 A5:.5 F5:.5 C5:1 A4:1 | G4:1 C5:1 E5:1 -:1 | "
              "F5:1 D5:1 A4:1 D5:1 | E5:1 C5:1 A4:2 | B4:.5 C5:.5 B4:.5 A4:.5 G#4:1 B4:1 | A4:2 -:2", 80, 96, 70, legato=0.8)
    s.melodie(CELESTA, 16, "E5:1 G5:1 C6:2 | D5:1 G5:1 B5:2 | C5:1 E5:1 A5:2 | B4:1 E5:1 G5:2 | A5:1 F5:1 C5:2 | G5:1 E5:1 C5:2 | F5:1 D5:1 A4:2 | G#4:1 B4:1 E5:2", 64, 92, 76)
    s.flaeche(STREICHER, 16, 24, 50, 72, 60, lage=55)
    s.schlag(0, 24, {76: ((1.5, 40), (3, 34)), 77: ((3.5, 30),)}, 58)
    return s


DORF_A = ("D5:2 B4:1 G4:2 B4:1 | C5:2 E5:1 G5:3 | D5:1 E5:1 D5:1 B4:2 G4:1 | A4:3 F#4:2 D4:1 | "
          "G4:2 A4:1 B4:2 D5:1 | E5:2 G5:1 E5:2 C5:1 | D5:1 C5:1 B4:1 A4:2 F#4:1 | G4:5 -:1 | ")
DORF_B = ("B4:2 E5:1 G5:2 E5:1 | G5:2 E5:1 C5:3 | D5:2 G5:1 B5:2 G5:1 | A5:3 F#5:2 D5:1 | "
          "G5:1 F#5:1 E5:1 B4:3 | C5:2 E5:1 G5:2 E5:1 | D5:1 E5:1 F#5:1 A5:1 F#5:1 D5:1 | G5:5 -:1 | ")
DORF_AF, DORF_BF = "G C G D G C D G ", "Em C G D Em C D G "


def dorf_tag():
    """Tanz im 6/8 (Schlag = Achtel)."""
    s = Stueck("Kesselbrunn_Tag", 336, 6, (DORF_AF * 2 + DORF_BF * 2) * 2, 1.1, 0.16)
    s.bass(BASS, 0, 64, ((0, 0), (3, 1)), 84, 98, lage=31, dauer=1.8)
    s.muster(GITARRE, 0, 64, (None, None, (2, 3, 4), None, None, (2, 3, 4)), 1, 66, 88, 84, lage=48, dauer=0.8)
    s.melodie(AKKORDEON, 0, DORF_A * 2 + DORF_B * 2, 88, 100, 58, legato=0.88)
    s.muster(AKKORDEON, 32, 48, (None, (2, 3, 4), (2, 3, 4)), 1, 56, 74, 50, lage=50, dauer=0.6)
    s.melodie(GEIGE, 32, DORF_A * 2, 84, 94, 74, legato=0.9)
    s.melodie(GEIGE, 24, "G4:6 E4:6 G4:6 F#4:6 G4:6 G4:6 F#4:6 G4:6", 66, 78, 74)
    s.melodie(PICCOLO, 40, DORF_A, 70, 76, 88, legato=0.8)
    s.melodie(AKKORDEON, 48, DORF_B * 2, 90, 100, 58, legato=0.88)
    s.melodie(GEIGE, 56, DORF_B, 80, 88, 74, legato=0.88)
    s.schlag(8, 64, {54: ((0, 30), (2, 44), (3, 26), (5, 46))}, 74)
    s.schlag(16, 64, {36: ((0, 62), (3, 48))}, 80)
    s.schlag(32, 64, {39: ((3, 40),)}, 56)
    return s


def dorf_nacht():
    s = Stueck("Kesselbrunn_Nacht", 152, 6, DORF_AF + DORF_BF + "Em C G D Em C D G", 2.0, 0.26)
    s.muster(GITARRE, 0, 24, (0, 2, 3, 4, 3, 2), 1, 62, 98, 74, lage=43, dauer=2.4, betonung=(0,))
    s.melodie(AKKORDEON, 0, DORF_A, 66, 88, 56)
    s.melodie(GEIGE, 8, DORF_B, 64, 82, 72)
    s.melodie(KLARINETTE, 16, "G4:3 B4:3 | C5:3 E5:3 | D5:5 -:1 | F#4:3 A4:3 | B4:3 E5:3 | G5:3 E5:3 | D5:3 A4:3 | G4:5 -:1", 62, 86, 62)
    s.flaeche(STREICHER, 8, 24, 46, 68, 64, lage=55)
    s.bass(BASS, 8, 24, ((0, 0), (3, 1)), 58, 84, lage=31, dauer=2.6)
    return s


def wald_magisch():
    s = Stueck("Wald_Magisch", 72, 4, "Cmaj7 D Cmaj7 D Em7 G Cmaj7 D Am7 Em Cmaj7 G Am7 Bm Cmaj7 D Em D Cmaj7 G Am7 Em Cmaj7 Dsus4", 3.4, 0.4)
    s.muster(HARFE, 0, 24, (0, 2, 4, 5, 6, 5, 4, 2), 0.5, 50, 84, 42, lage=48, dauer=2.2)
    s.muster(VIBRAFON, 4, 24, (None, 5, None, 3, None, 6, None, 4), 0.5, 40, 72, 88, lage=55, dauer=2.0)
    s.flaeche(OOH, 0, 24, 52, 78, 64, lage=60, stimmen=4)
    s.flaeche(STREICHER, 8, 24, 46, 70, 58, lage=52)
    s.melodie(FLOETE, 2, "-:1 E5:1 G5:2 | F#5:3 D5:1 | B4:2 E5:2 | D5:4 | E5:1 G5:1 B5:2 | A5:4", 64, 88, 70)
    s.melodie(OBOE, 8, "E5:2 C5:2 | B4:3 G4:1 | E5:2 G5:2 | D5:4 | C5:1 E5:1 A5:2 | F#5:2 D5:2 | G5:2 E5:2 | F#5:3 -:1", 60, 84, 56)
    s.melodie(FLOETE, 16, "B5:2 G5:2 | A5:2 F#5:2 | G5:3 E5:1 | D5:4 | C5:2 E5:2 | G5:2 B4:2 | E5:2 G5:2 | A5:4", 64, 88, 70)
    s.melodie(CELESTA, 16, "-:3 E6:.5 B5:.5 | -:3 D6:.5 A5:.5 | -:3 G5:.5 B5:.5 | -:3 D6:.5 G5:.5 | -:3 E5:.5 A5:.5 | -:3 B5:.5 G5:.5", 46, 74, 90)
    s.bass(BASS, 8, 24, ((0, 0),), 52, 80, dauer=3.7)
    return s


def wald_duester():
    s = Stueck("Wald_Duester", 58, 4, "Cm Cm Db Cm Cm Ab Db Cm Fm Cm Db G Cm Ab Gdim Cm Cm Db Cm Cm", 3.6, 0.42)
    s.flaeche(TREMOLO, 0, 20, 44, 72, 76, lage=55)
    s.flaeche(OOH, 4, 20, 40, 64, 50, lage=48)
    s.bass(BASS, 0, 20, ((0, 0),), 66, 98, lage=28, dauer=3.9)
    s.bass(CELLO, 4, 20, ((0, 0), (2.5, 1)), 56, 84, 52, lage=36, dauer=1.4)
    s.melodie(FAGOTT, 2, "-:2 Db4:1 Ab3:1 | G3:3 -:1 | -:2 C4:1 Eb4:1 | C4:3 -:1 | F4:2 Db4:2 | C4:4", 66, 90, 58)
    s.melodie(ENGLISCHHORN, 8, "F4:1.5 G4:.5 Ab4:2 | G4:2 Eb4:2 | F4:1.5 Ab4:.5 Db5:2 | B4:4 | C5:2 G4:2 | Ab4:2 Eb4:2 | Db4:2 F4:2 | G4:4", 62, 88, 66)
    s.melodie(CELESTA, 4, "-:3 G5:.5 Eb5:.5 | -:4 | -:4 | -:3 Eb5:.5 C5:.5 | -:4 | -:3 G5:.5 C5:.5 | -:4 | -:3 D5:.5 B4:.5", 40, 72, 92)
    s.melodie(PAUKE, 0, "C3:.5 C3:3.5 | -:4 | -:4 | C3:.5 C3:3.5 | -:4 | -:4 | -:4 | C3:.5 C3:3.5 | -:4 | -:4 | -:4 | G2:.5 G2:3.5 | C3:.5 C3:3.5", 40, 88, 60)
    s.melodie(ROEHREN, 16, "C4:4 | -:4 | G4:4", 36, 64, 40)
    return s


def wald_froehlich():
    a = "F F Bb F Dm Gm C C F F Bb F Gm C F F "
    s = Stueck("Wald_Froehlich", 138, 3, a + "Dm Am Bb F Gm Dm C C Dm Am Bb F Gm C F F " + a, 1.5, 0.2)
    s.bass(PIZZ, 0, 48, ((0, 0),), 82, 100, 54, lage=36, dauer=0.5)
    s.muster(PIZZ, 0, 48, (None, (3, 4), (3, 4)), 1, 58, 86, 76, lage=48, dauer=0.4)
    a1 = ("C5:1 F5:1 A5:1 | G5:.5 F5:.5 E5:1 F5:1 | D5:1 F5:1 Bb5:1 | A5:2 F5:1 | A5:1 F5:1 D5:1 | Bb4:1 D5:1 G5:1 | E5:1 G5:.5 E5:.5 C5:1 | C5:2 -:1 | "
          "C5:1 F5:1 A5:1 | C6:.5 Bb5:.5 A5:1 F5:1 | D5:1 F5:1 Bb5:1 | A5:2 F5:1 | G5:1 Bb5:.5 G5:.5 D5:1 | E5:1 G5:1 C5:1 | F5:3 | -:3")
    b = ("F5:2 D5:1 | E5:2 C5:1 | D5:1 F5:1 Bb4:1 | C5:3 | Bb4:1 D5:1 G5:1 | F5:2 D5:1 | E5:3 | G5:3 | "
         "A5:2 F5:1 | E5:2 A4:1 | D5:1 Bb4:1 F5:1 | A5:3 | G5:1 D5:1 Bb4:1 | C5:1 E5:1 G5:1 | F5:3 | -:3")
    s.melodie(FLOETE, 0, a1, 82, 96, 68, legato=0.82)
    s.melodie(KLARINETTE, 16, b, 80, 98, 54, legato=0.9)
    s.melodie(MARIMBA, 16, "D5:.5 F5:.5 A5:.5 F5:.5 D5:1 | C5:.5 E5:.5 A5:.5 E5:.5 C5:1 | D5:.5 F5:.5 Bb5:.5 F5:.5 D5:1 | C5:.5 F5:.5 A5:.5 F5:.5 C5:1", 58, 84, 84)
    s.melodie(FLOETE, 32, a1, 84, 96, 68, legato=0.82)
    s.melodie(KLARINETTE, 32, "A4:3 | C5:3 | Bb4:3 | C5:3 | F4:3 | G4:3 | G4:3 | E4:3 | A4:3 | C5:3 | Bb4:3 | C5:3 | Bb4:3 | G4:3 | A4:3 | -:3", 64, 84, 52)
    s.flaeche(STREICHER, 16, 48, 52, 74, 64, lage=57)
    s.melodie(GLOCKENSPIEL, 14, "F5:.5 A5:.5 C6:.5 A5:.5 F5:1", 48, 66, 88)
    s.schlag(16, 48, {81: ((0, 30),), 77: ((1, 30), (2, 26))}, 60)
    return s


def kampf():
    a = "Dm Dm Bb C Dm Dm Gm A "
    s = Stueck("Kampf", 144, 4, a * 2 + MOTIV_F + "Bb C Dm F Gm Gm A A " + a, 1.5, 0.2)
    s.muster(STREICHER, 0, 40, (0, 0, 3, 0, 0, 2, 0, 1), 0.5, 88, 98, 52, lage=38, dauer=0.3, betonung=(0, 2, 5))
    s.muster(PIZZ, 8, 40, (3, 4, 5, 4), 0.5, 62, 80, 84, lage=50, dauer=0.3)
    s.bass(BASS, 0, 40, ((0, 0), (1.5, 0), (3, 0)), 88, 100, lage=28, dauer=0.7)
    s.bass(POSAUNE, 8, 40, ((0, 0),), 80, 88, 80, lage=38, dauer=1.4)
    s.schlag(0, 40, {41: ((0, 96), (1.5, 74), (3, 84)), 36: ((0, 90), (2, 70))}, 96)
    s.melodie(TAIKO, 0, "C3:1.5 C3:1.5 C3:1 | " * 40, 88, 98, 64, legato=0.5)
    s.schlag(8, 40, {38: ((1, 44), (2.5, 34), (3, 56), (3.5, 40))}, 66)
    s.melodie(HORN, 8, "D4:3 A3:1 | D4:2 F4:2 | D4:3 Bb3:1 | E4:2 C4:2 | F4:3 D4:1 | A4:2 F4:2 | G4:2 D4:2 | E4:4", 98, 108, 48)
    s.melodie(TROMPETE, 16, MOTIV, 96, 98, 60, legato=0.9)
    s.melodie(STREICHER, 16, MOTIV, 92, 98, 72, oktave=0)
    s.melodie(STREICHER, 24, "D5:1 F5:1 Bb5:2 | C5:1 E5:1 G5:2 | F5:1 A5:1 D6:2 | C6:2 A5:2 | Bb5:1 A5:1 G5:2 | D5:1 G5:1 Bb5:2 | A5:2 E5:2 | C#5:4", 92, 100, 72)
    s.flaeche(CHOR, 24, 40, 70, 82, 64, lage=60)
    s.melodie(HORN, 32, "D4:3 A3:1 | D4:2 F4:2 | D4:3 Bb3:1 | E4:2 C4:2 | F4:3 D4:1 | A4:2 F4:2 | G4:2 D4:2 | C#4:4", 98, 108, 48)
    for t in (8, 16, 24, 32, 40):
        s.wirbel(PAUKE, t, 2, "A2", 40, 110, 96)
    for t in (8, 16, 24, 32):
        s.schlag(t, t + 1, {49: ((0, 76),)}, 80)
    return s


def boss():
    a, b = "Cm Cm Ab G Cm Cm Fm G ", "Cm Db Cm Bb Ab Fm Db G "
    s = Stueck("Boss", 152, 4, a * 2 + b + "Cm Bb Ab Eb Fm Cm Ab G " + b + a, 2.0, 0.24)
    s.muster(STREICHER, 0, 48, (0, 0, 0, 1, 0, 0, 2, 1), 0.5, 94, 100, 50, lage=36, dauer=0.28, betonung=(0, 3, 6))
    s.muster(TREMOLO, 16, 48, ((3, 4, 5),), 4, 74, 80, 78, lage=48)
    s.bass(TUBA, 0, 48, ((0, 0), (1.5, 0), (3, 0)), 94, 98, lage=28, dauer=0.8)
    s.bass(BASS, 0, 48, ((0, 0), (1.5, 0), (3, 0)), 90, 98, lage=28, dauer=0.8)
    s.bass(POSAUNE, 8, 48, ((0, 0), (3, 1)), 92, 98, 82, lage=36, dauer=0.9)
    s.melodie(TAIKO, 0, "C3:.5 C3:1 C3:1.5 C3:.5 C3:.5 | " * 48, 98, 104, 64, legato=0.5)
    s.schlag(0, 48, {36: ((0, 100), (1.5, 80), (3, 90)), 41: ((0.5, 60), (2, 84), (3.5, 70))}, 96)
    s.melodie(ROEHREN, 0, "C4:16 | C4:16 | C4:16 | G4:16", 74, 88, 60)
    s.melodie(HORN, 8, "G3:1.5 C4:.5 D4:1 Eb4:1 | D4:1 C4:1 G3:2 | C4:1.5 Eb4:.5 Ab4:2 | G4:4 | C5:1.5 Bb4:.5 G4:1 Eb4:1 | G4:2 C4:2 | F4:2 Ab4:2 | G4:4", 104, 110, 46)
    s.flaeche(CHOR, 16, 48, 84, 96, 64, lage=60, stimmen=4, bogen=False)
    s.melodie(TROMPETE, 16, "C5:3 G4:1 | Ab4:4 | C5:2 Eb5:2 | D5:4 | Eb5:2 C5:2 | Ab4:2 C5:2 | F5:4 | D5:2 B4:2", 98, 100, 58)
    s.melodie(STREICHER, 24, "G4:1.5 C5:.5 D5:1 Eb5:1 | D5:1.5 C5:.5 Bb4:2 | C5:1.5 Eb5:.5 Ab5:1 G5:1 | G5:4 | Ab5:1.5 G5:.5 F5:1 Eb5:1 | Eb5:1 D5:1 C5:1 G4:1 | C5:1.5 Bb4:.5 Ab4:1 C5:1 | D5:4", 104, 110, 70)
    s.melodie(HORN, 24, "Eb4:4 D4:4 C4:4 Bb3:4 C4:4 Eb4:4 C4:4 B3:4", 92, 100, 46)
    s.melodie(TROMPETE, 32, "G5:3 Eb5:1 | F5:4 | Eb5:2 C5:2 | D5:4 | C5:2 Eb5:2 | F5:2 C5:2 | Ab5:4 | G5:4", 104, 102, 58)
    s.melodie(HORN, 40, "G3:1.5 C4:.5 D4:1 Eb4:1 | D4:1 C4:1 G3:2 | C4:1.5 Eb4:.5 Ab4:2 | G4:4 | C5:1.5 Bb4:.5 G4:1 Eb4:1 | G4:2 C4:2 | F4:2 Ab4:2 | G4:4", 108, 110, 46)
    for t in range(8, 49, 8):
        s.wirbel(PAUKE, t, 3, "G2", 40, 118, 102)
    for t in range(0, 48, 8):
        s.schlag(t, t + 1, {49: ((0, 84),)}, 84)
    return s


def sieg():
    s = Stueck("Sieg", 120, 4, "Bb C D D", 2.2, 0.3, False)
    s.melodie(HORN, 0, "D4:1 F4:1 Bb4:2 | C5:1 G4:1 E4:2 | F#4:6", 84, 104, 50)
    s.melodie(STREICHER, 0, "F5:2 D5:2 | E5:2 G5:2 | A5:6", 78, 98, 70)
    s.melodie(HARFE, 2, "D4:.25 F#4:.25 A4:.25 D5:.25 F#5:.25 A5:.25 D6:1", 72, 96, 60)
    s.flaeche(STREICHER, 0, 4, 62, 80, 60, lage=55)
    s.wirbel(PAUKE, 2, 2, "D3", 20, 80, 88)
    return s


def entdeckung():
    s = Stueck("Entdeckung", 84, 4, "D D", 2.8, 0.4, False)
    s.melodie(CELESTA, 0, "A4:.5 D5:.5 E5:.5 F#5:.5 A5:2", 66, 96, 76)
    s.melodie(HARFE, 0, "D3:.25 A3:.25 D4:.25 F#4:.25 A4:.25 D5:.25 F#5:.5 A5:2", 60, 92, 50)
    s.flaeche(STREICHER, 0, 2, 56, 80, 64, lage=57)
    return s


STUECKE = (menue, prolog, schloss_tag, nacht, halle, unterricht, dorf_tag, dorf_nacht, wald_magisch, wald_duester, wald_froehlich, kampf, boss, sieg, entdeckung)


def bauen(ordner, s):
    for r in s.reibungen():
        print("  Reibung %s %s" % (s.name, r))
    y = angleichen(s.rechnen())
    wavfile.write(os.path.join(ordner, "M_%s.wav" % s.name), SR, (y * 32767).astype("<i2"))
    return "%-18s %5.1f s  RMS %5.1f dB  Spitze %5.1f dB  %2d Kanäle" % (s.name, len(y) / SR, 20 * np.log10(np.sqrt(np.mean(y ** 2))), 20 * np.log10(np.abs(y).max()), len(s.kanaele))


def main():
    ordner = sys.argv[1] if len(sys.argv) > 1 else os.path.join("Saved", "Musik")
    nur = sys.argv[2] if len(sys.argv) > 2 else ""
    os.makedirs(ordner, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for zeile in pool.map(lambda s: bauen(ordner, s), [s for s in (f() for f in STUECKE) if nur in s.name]):
            print(zeile, flush=True)


if __name__ == "__main__":
    main()
