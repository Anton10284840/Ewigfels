"""
Bewegungen der Leute (docs/BEWEGUNGEN_LEUTE.md) als Schlüsselposen mit Handzielen -> Saved/Leute/<Name>.json
  python Scripts/Tools/leute_posen.py [vorschau.png] [Name …]      Einlesen in Unreal: Scripts/Python/build_leute.py
Rechnet mit treffer_posen.py. Dazu kommen: px/py = Hüfte seitlich/nach vorn (cm), L/R = Hand (außen, vorn, hoch, Haltung, Griff 0..1) in cm vom Boden aus.
"""
import json
import sys
from pathlib import Path

import numpy as np

import treffer_posen as tp
from ablauf import TAETIGKEITEN
from treffer_posen import k

# Haltung der Hand: Richtung der Finger, Richtung der Handfläche (außen, vorn, oben)
HAND = {
    "ab": ((0, 1, 0), (0, 0, -1)), "auf": ((-.1, 1, .1), (0, -.2, 1)), "innen": ((0, 1, 0), (-1, 0, 0)), "stopp": ((0, .1, 1), (0, 1, 0)),
    "gesicht": ((-.4, .1, 1), (-.2, -1, 0)), "bauch": ((-1, .25, 0), (-.2, -1, 0)), "haengt": ((0, .15, -1), (-1, 0, 0)), "rede": ((-.25, 1, .3), (-.6, 0, .75)),
    "stirn": ((-1, .15, .1), (0, -.3, -1)), "klatsch": ((-.1, .7, .7), (-1, 0, 0)), "huefte": ((-.45, .55, -.6), (-.9, -.2, .2)), "zeig": ((.35, .3, .7), (.1, 1, 0)),
    "schlag": ((0, .75, -.65), (-1, 0, 0)), "hol": ((0, .6, .8), (-1, 0, 0)), "giess": ((0, -.4, -.9), (-1, 0, 0)), "kosten": ((-1, 0, 0), (0, .6, .8)),
    "druck": ((-.15, .8, -.5), (0, -.5, -.85)), "kopf": ((-.7, -.3, .6), (-.6, -.3, -.7)),
}
SEITEN = (("l", 1), ("r", -1))
tp.SPALTEN += ["px", "py", "stab"] + [c + s for s in "lr" for c in ("Hx", "Hy", "Hz", "Fx", "Fy", "Fz", "Nx", "Ny", "Nz", "G", "Zg")]
RUH = {s: tuple(np.array(tp.RUHEW["hand_" + s][0]) * (v, 1, 1)) + ("haengt", .25) for s, v in SEITEN}


# Füße hüftbreit nebeneinander statt in der weiten Schrittstellung der Spielfigur
STAND = {(s, a): z - tp.RUHEW["foot_" + s][0][i] for s, ort in (("l", (12, 1)), ("r", (-13, -6))) for i, (a, z) in enumerate(zip("xy", ort))}


def eins(v):
    return v / max(np.linalg.norm(v), 1e-6)


def rahmen(f, n):
    f = eins(f)
    n = eins(n - (n @ f) * f)
    return np.stack([f, n, np.cross(f, n)], 1)


HANDRUHE = {}      # Finger/Handfläche/Griffachse in der Bezugshaltung
for s, v in SEITEN:
    P = tp.REFP
    f = P["middle_01_" + s] - P["hand_" + s]
    n = np.cross(f, P["index_01_" + s] - P["pinky_01_" + s])
    HANDRUHE[s] = rahmen(f, n * np.sign(n @ np.array([-v, 0, -1.0])))


def drehung(achse, grad):
    a, w = eins(achse), np.radians(grad)
    x = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(w) * x + (1 - np.cos(w)) * x @ x


def haende(w, rot, p, r):
    ziele = {s: np.array([v * w["Hx" + s], w["Hy" + s], w["Hz" + s]]) for s, v in SEITEN}
    for s, v in SEITEN:
        S, ziel = "_" + s, ziele[s]
        rot["clavicle" + S] = drehung([0, -v, 0], 20 * np.clip((ziel[2] - p["upperarm" + S][2] + 8) / 45, 0, 1)) @ r["clavicle" + S]
        p, r = tp.vorwaerts(rot, p["pelvis"])
        a, b, c = p["upperarm" + S], p["lowerarm" + S], p["hand" + S]
        l1, l2, d = np.linalg.norm(b - a), np.linalg.norm(c - b), ziel - a
        l = np.clip(np.linalg.norm(d), abs(l1 - l2) + 2, l1 + l2 - 0.6)
        d = eins(d)
        pol = np.array([v * .55, -.55, -.75])
        quer = eins(pol - (pol @ d) * d)
        x = (l1 * l1 - l2 * l2 + l * l) / (2 * l)
        ellbogen = a + d * x + quer * np.sqrt(max(l1 * l1 - x * x, 0))
        rot["upperarm" + S] = tp.kuerzeste(b - a, ellbogen - a) @ r["upperarm" + S]
        p, r = tp.vorwaerts({n: m for n, m in rot.items() if n not in ("lowerarm" + S, "hand" + S)}, p["pelvis"])
        rot["lowerarm" + S] = tp.kuerzeste(p["hand" + S] - p["lowerarm" + S], a + d * l - ellbogen) @ r["lowerarm" + S]
        rot.pop("hand" + S)
        p, r = tp.vorwaerts(rot, p["pelvis"])
        f, n = (np.array([v * w[c_ + "x" + s], w[c_ + "y" + s], w[c_ + "z" + s]]) for c_ in "FN")
        if w["stab"] > .5:                # beide Fäuste auf einer Stange
            stange = eins(ziele["l"] - ziele["r"]) * (1 if ziele["l"][2] > ziele["r"][2] else -1)
            f = eins(f - (f @ stange) * stange)
            m = np.cross(stange, f)
            n = m * (1 if m @ n > 0 else -1)
        B = tp.REF["hand" + S].T @ HANDRUHE[s]                     # Handrahmen im Knochen
        ruhe = r["hand" + S]
        rot["hand" + S] = rahmen(f, n) @ B.T
        # Rollen des Unterarms auf die Hilfsknochen verteilen, sonst knickt das Handgelenk ein
        achse = eins(p["hand" + S] - p["lowerarm" + S])
        q = rot["hand" + S] @ ruhe.T
        rolle = np.degrees(2 * np.arctan2(np.array(tp.quat(q)[:3]) @ achse, tp.quat(q)[3]))
        rolle = (rolle + 180) % 360 - 180
        for name, anteil in (("lowerarm_twist_01", .7), ("lowerarm_twist_02", .35)):
            if name + S in r:
                rot[name + S] = drehung(achse, rolle * anteil) @ r[name + S]
        p, r = tp.vorwaerts(rot, p["pelvis"])
        fl = rahmen(f, n)
        griff, zeige = w["G" + s], w["Zg" + s]
        for finger in ("index", "middle", "ring", "pinky", "thumb"):
            g = griff * (1 - zeige) if finger == "index" else griff
            summe = 0
            for i, grad in enumerate((18, 14, 10) if finger == "thumb" else (72, 82, 48)):
                b = "%s_0%d%s" % (finger, i + 1, S)
                if b in r:
                    summe += grad * g
                    rot[b] = drehung(fl[:, 2], summe) @ r[b]
        p, r = tp.vorwaerts(rot, p["pelvis"])
    return rot, p, r


tp.HAENDE = haende


def schleife(name, dauer, schluessel, einmal=False):
    """Handtupel auflösen, Atem und Gewicht dazu, Anfang und Ende weich verbinden"""
    alt, aus = dict(RUH), []
    for s in "lr":                          # erste genannte Haltung gilt auch davor
        for _, w in schluessel:
            if s.upper() in w:
                alt[s] = w[s.upper()]
                break
    for t, w in schluessel:
        w = dict(w)
        for s in "lr":
            alt[s] = h = w.pop(s.upper(), alt[s])
            (fx, fy, fz), (nx, ny, nz) = HAND[h[3]]
            w |= {a + s: b for a, b in zip(("Hx", "Hy", "Hz", "Fx", "Fy", "Fz", "Nx", "Ny", "Nz", "G", "Zg"), (*h[:3], fx, fy, fz, nx, ny, nz, h[4], h[5] if len(h) > 5 else 0))}
        w = {"z": 89, "ikl": 1, "ikr": 1} | w
        w["z"] += 2.6 if w["z"] >= 76 else 0        # Beine fast gestreckt, wenn die Füße nah beieinander stehen
        for (n, a), v in STAND.items():
            w["f" + n + a] = w.get("f" + n + a, 0) + v
        aus.append((t, w))
    if not einmal:
        assert aus[-1][0] < dauer, name
        aus = [(t - dauer, w) for t, w in aus] + aus + [(t + dauer, w) for t, w in aus]
    return aus


def atmen(name, dauer, t, w):
    """kleine Bewegung, die nie aufhört: Atem, Gewicht, Kopf (alles ganzzahlig je Schleife)"""
    n = max(1, round(dauer / 3.2))
    a, b = np.sin(2 * np.pi * n * t / dauer), np.sin(2 * np.pi * t / dauer + .7)
    return {"beuge": -1.3 * a, "z": .25 * a, "px": 1.1 * b, "kipp": .5 * b, "kdreh": 1.6 * np.sin(2 * np.pi * t / dauer + 2), "kopf": .8 * b, "Hzl": .5 * a, "Hzr": .5 * a}


H = lambda x, y, z, art="innen", griff=.25, zeig=0: (x, y, z, art, griff, zeig)
RL, RR = RUH["l"], RUH["r"]
SITZ = dict(z=55, py=-50, neig=4, beuge=10, L=H(13, -22, 62, "ab", .2), R=H(13, -20, 62, "ab", .2))
POSEN = {
    "Reden": [
        k(0, px=3, L=H(17, 27, 108, "rede"), R=H(20, 22, 100, "rede")), k(.7, px=4, kdreh=5, twist=4, L=H(24, 33, 117, "auf", .1), R=H(18, 22, 102, "rede")),
        k(1.4, px=3, kopf=5, L=H(17, 28, 108, "rede"), R=H(18, 25, 108, "rede")), k(2.2, px=-2, kdreh=-6, twist=-5, L=H(17, 23, 101, "rede"), R=H(27, 32, 121, "auf", .05)),
        k(2.9, px=-4, kopf=6, L=H(14, 25, 106, "innen"), R=H(15, 30, 112, "innen", .15)), k(3.4, px=-4, kopf=-2, L=H(15, 26, 104, "innen"), R=H(15, 31, 104, "innen", .15)),
        k(4.3, px=-1, seite=3, kdreh=4, L=H(27, 28, 112, "auf", .05), R=H(27, 28, 112, "auf", .05)), k(5.2, px=2, kopf=4, L=H(16, 25, 105, "rede"), R=H(16, 23, 103, "rede"))],
    "Zuhoeren": [
        k(0, px=4, seite=2, L=H(4, 20, 112, "bauch", .3), R=H(8, 19, 130, "gesicht", .5)), k(1.0, px=4, kopf=7, seite=3, kdreh=4), k(1.4, px=4, kopf=1, kdreh=4), k(1.8, px=4, kopf=7, kdreh=4),
        k(2.6, px=1, kopf=1, seite=-3), k(3.6, px=-4, kopf=3, seite=-4, kdreh=-6, R=H(6, 19, 134, "gesicht", .5)), k(4.8, px=-3, kopf=8, seite=-2, kdreh=-3), k(5.3, px=-1, kopf=1)],
    "Lachen": [
        k(0, neig=3, beuge=4, L=H(3, 17, 106, "bauch", .2), R=H(22, 12, 95, "rede")), k(.4, neig=8, beuge=-10, kopf=-16, L=H(3, 16, 108, "bauch", .2)), *[k(.7 + .22 * i, neig=7 - 2 * i, beuge=-8 + 5 * i + (5 if i % 2 else 0), kopf=-14 + 4 * i, z=89 - (1.2 if i % 2 else 0)) for i in range(7)],
        k(2.5, neig=-8, beuge=26, kopf=14, z=86, R=H(17, 14, 86, "ab")), k(2.8, neig=-8, beuge=21, kopf=10, z=87), k(3.1, neig=-5, beuge=19, kopf=8, z=87), k(3.5, neig=0, beuge=8, kopf=2, R=H(22, 12, 95, "rede"))],
    "Begruessen": [
        k(0, L=RL, R=RR), k(.35, kopf=-3, seite=2, R=H(30, 22, 140, "stopp", .15)), k(.6, kopf=2, seite=2, R=H(38, 22, 152, "stopp", .1)), k(.85, seite=2, R=H(27, 24, 152, "stopp", .1)), k(1.1, kopf=5, seite=2, R=H(38, 22, 152, "stopp", .1)),
        k(1.35, seite=1, R=H(28, 24, 150, "stopp", .15)), k(1.7, R=H(27, 18, 112, "rede")), k(2.0, L=RL, R=RR)],
    "Winken": [
        k(0, z=91, neig=2, kopf=-6, L=RL, R=H(24, 10, 186, "stopp", .05)), k(.5, z=93, kipp=2, kopf=-6, R=H(42, 10, 178, "stopp", .05)), k(1.0, z=90, kopf=-6, R=H(20, 10, 187, "stopp", .05)),
        k(1.5, z=93, kipp=2, kopf=-7, R=H(43, 10, 177, "stopp", .05)), k(2.0, z=90, kopf=-6, R=H(22, 10, 187, "stopp", .05)), k(2.5, z=92, kipp=1, kopf=-6, R=H(41, 10, 179, "stopp", .05))],
    "Staunen": [
        k(0, neig=4, beuge=-5, kopf=-20, kdreh=-14, L=RL, R=H(4, 19, 146, "gesicht", .3)), k(1.7, neig=5, beuge=-7, kopf=-28, kdreh=6), k(3.2, neig=5, beuge=-7, kopf=-26, kdreh=24, twist=8, R=H(5, 21, 145, "gesicht", .3)), k(4.2, neig=4, beuge=-5, kopf=-20, kdreh=8)],
    "Spaehen": [
        k(0, neig=-3, twist=-22, kdreh=-16, px=-4, L=H(21, 2, 97, "huefte", .3), R=H(9, 18, 163, "stirn", .05)), k(1.2, neig=-4, twist=-24, kdreh=-20, px=-4), k(2.8, neig=-3, twist=16, kdreh=12, px=4, R=H(7, 19, 163, "stirn", .05)), k(4.0, neig=-5, twist=22, kdreh=20, px=4), k(5.1, neig=-3, twist=0, px=0)],
    "Verschraenkt": [
        k(0, px=4, neig=2, L=H(-9, 20, 116, "bauch", .3), R=H(-10, 24, 121, "bauch", .3)), k(1.2, px=4, neig=2, kdreh=-10, kopf=4), *[k(2 + .25 * i, px=4, neig=2, kdreh=-8, frz=(3 if i % 2 else 0)) for i in range(6)], k(4.2, px=4, neig=3, kdreh=12, kopf=-3), k(5.2, px=4, neig=2, kdreh=6)],
    "Gruebeln": [
        k(0, px=5, kopf=8, L=H(2, 19, 112, "bauch", .3), R=H(4, 19, 146, "gesicht", .6)), k(1.3, px=4, kopf=12, seite=4, kdreh=-6), k(2.2, px=-3, kopf=-6, kdreh=10, R=H(5, 20, 147, "gesicht", .5)), k(3.0, px=-5, seite=-3, kopf=4, R=H(15, 6, 171, "kopf", .5)),
        k(3.3, px=-5, seite=-3, kopf=5, R=H(15, 4, 174, "kopf", .4)), k(3.6, px=-5, seite=-3, kopf=5, R=H(15, 6, 170, "kopf", .6)), k(3.9, px=-5, seite=-3, kopf=5, R=H(15, 4, 174, "kopf", .4)), k(4.9, px=0, kopf=6, R=H(5, 20, 145, "gesicht", .6))],
    "Dehnen": [
        k(0, L=H(20, -4, 97, "huefte", .3), R=H(20, -4, 97, "huefte", .3)), k(1.2, neig=9, beuge=-22, kopf=-16, py=6, L=H(17, -9, 99, "huefte", .3), R=H(17, -9, 99, "huefte", .3)), k(1.9, neig=9, beuge=-23, kopf=-17, py=6), k(2.8, beuge=6, kopf=6, twist=10, seite=6),
        k(3.5, beuge=4, twist=-10, seite=-6, kopf=4), k(4.2, L=H(20, -4, 97, "huefte", .3), R=H(20, -4, 97, "huefte", .3))],
    "Sitzen": [k(0, **SITZ), k(1.8, **SITZ | dict(kdreh=26, twist=8, kopf=-2)), k(3.2, **SITZ | dict(kdreh=20, twist=6)), k(4.4, **SITZ | dict(neig=-2, beuge=17, kopf=-6, L=H(9, -14, 63, "innen", .3), R=H(7, -13, 64, "innen", .3))),
               k(5.8, **SITZ | dict(neig=-1, beuge=16, kdreh=-24, twist=-8, L=H(9, -14, 63, "innen", .3), R=H(7, -13, 64, "innen", .3))), k(7.1, **SITZ | dict(kdreh=-8))],
    "Sitzen_Lesen": [k(t, **SITZ | dict(beuge=17, kopf=26 + d, kdreh=q, L=H(9, -16, 80, "auf", .3), R=r)) for t, d, q, r in (
        (0, 0, -4, H(9, -16, 80, "auf", .3)), (2, 2, 5, H(9, -16, 80, "auf", .3)), (3.6, 1, -4, H(9, -16, 80, "auf", .3)), (5.6, 3, 4, H(9, -16, 81, "auf", .3)), (7, 0, 0, H(9, -16, 80, "auf", .3)))],
    "Fegen": [
        k(0, stab=1, neig=-8, beuge=14, kopf=18, twist=-16, px=-4, z=86, L=H(-8, 34, 88, "innen", .95), R=H(10, 22, 122, "innen", .95)), k(.9, stab=1, neig=-9, beuge=15, kopf=18, twist=18, px=5, z=86, L=H(20, 36, 86, "innen", .95), R=H(-2, 24, 122, "innen", .95)),
        k(1.25, stab=1, neig=-7, beuge=13, kopf=16, twist=16, px=5, z=87, L=H(19, 33, 94, "innen", .95), R=H(-1, 22, 129, "innen", .95)), k(1.9, stab=1, neig=-8, beuge=14, kopf=18, twist=-16, px=-4, z=86, L=H(-8, 33, 90, "innen", .95), R=H(10, 22, 125, "innen", .95)),
        k(2.8, stab=1, neig=-10, beuge=16, kopf=19, twist=18, px=5, z=85, L=H(20, 37, 85, "innen", .95), R=H(-2, 25, 121, "innen", .95)), k(3.3, stab=1, neig=-6, beuge=12, kopf=12, twist=4, z=87, flz=3, L=H(8, 32, 95, "innen", .95), R=H(5, 22, 130, "innen", .95))],
    "Kneten": [k(.5 * i, **(dict(neig=-14, beuge=16, kopf=20, z=86, py=3, L=H(8, 42, 97, "druck", .3), R=H(8, 42, 97, "druck", .3)) if i % 2 else dict(neig=-5, beuge=14, kopf=22, z=88, twist=(8 if i % 4 else -8), L=H(9, 30, 102, "ab", .6), R=H(9, 30, 102, "ab", .6)))) for i in range(8)],
    "Ruehren": [
        *[k(.35 * i, neig=-4, beuge=10, kopf=20, L=H(17, 27, 100, "innen", .6), R=H(4 + 6 * np.cos(i * np.pi / 2), 34 + 6 * np.sin(i * np.pi / 2), 116, "innen", .9)) for i in range(7)], k(2.6, beuge=2, kopf=4, R=H(4, 36, 133, "kosten", .9)), k(3.0, kopf=10, R=H(4, 36, 132, "kosten", .9)), k(3.4, kopf=0, R=H(6, 31, 126, "innen", .9))],
    "Einraeumen": [
        k(0, z=70, neig=-22, beuge=22, kopf=2, L=H(14, 42, 66, "innen", .4), R=H(14, 42, 66, "innen", .4)), k(.5, z=71, neig=-20, beuge=22, L=H(11, 38, 70, "innen", .5), R=H(11, 38, 70, "innen", .5)), k(1.7, z=89, beuge=6, L=H(11, 29, 116, "innen", .5), R=H(11, 29, 116, "innen", .5)),
        k(2.7, z=93, neig=-3, beuge=-10, kopf=-22, L=H(11, 40, 171, "innen", .5), R=H(11, 40, 171, "innen", .5)), k(3.3, z=93, neig=-4, beuge=-10, kopf=-22, L=H(13, 43, 171, "innen", .3), R=H(13, 43, 171, "innen", .3)), k(4.0, z=89, kopf=-14, L=H(19, 24, 118, "innen", .3), R=H(11, 41, 160, "innen", .3)),
        k(4.4, z=89, kopf=-14, kdreh=5, R=H(6, 41, 160, "innen", .3)), k(5.2, z=82, neig=-8, beuge=14, L=H(15, 32, 92, "innen", .4), R=H(15, 32, 92, "innen", .4))],
    "Auslegen": [
        k(0, neig=-6, beuge=12, kopf=20, L=H(20, 36, 101, "ab", .3), R=H(6, 40, 101, "ab", .4)), k(.6, neig=-7, beuge=12, kopf=20, kdreh=-8, twist=-6, R=H(24, 40, 101, "ab", .4)), k(1.1, neig=-7, beuge=12, kopf=20, kdreh=-8, twist=-6, R=H(20, 41, 100, "ab", .7)),
        k(1.9, beuge=4, kopf=12, L=H(8, 30, 122, "rede", .4), R=H(5, 29, 130, "gesicht", .6)), k(2.5, beuge=3, kopf=10, seite=4, kdreh=5, R=H(5, 30, 132, "innen", .6)), k(3.4, neig=-7, beuge=12, kopf=20, kdreh=8, twist=7, L=H(18, 34, 102, "ab", .3), R=H(-6, 41, 101, "ab", .6)),
        k(3.9, neig=-6, beuge=12, kopf=20, kdreh=10, twist=6, L=H(24, 40, 101, "ab", .3), R=H(0, 36, 105, "ab", .2)), k(4.4, neig=-6, beuge=12, kopf=20, kdreh=8, L=H(15, 41, 101, "ab", .3))],
    "Wischen": [
        *[k(.3 * i, neig=-10, beuge=13, kopf=20, twist=8 * np.cos(i * np.pi / 2), L=H(22, 32, 98, "ab", .1), R=H(8 + 13 * np.cos(i * np.pi / 2), 40 + 8 * np.sin(i * np.pi / 2), 99, "ab", .15)) for i in range(8)], k(2.6, neig=-22, beuge=22, kopf=6, z=86, R=H(20, 36, 99, "ab", .15)), k(3.0, neig=-22, beuge=22, kopf=8, z=86),
        k(3.4, neig=-13, beuge=15, kopf=20, R=H(5, 42, 99, "ab", .15)), k(3.7, neig=-12, beuge=14, kopf=20, R=H(18, 42, 99, "ab", .15))],
    "Naehen": [
        k(0, beuge=8, kopf=22, L=H(5, 27, 122, "bauch", .6), R=H(-1, 29, 122, "bauch", .7)), k(1.0, beuge=5, kopf=16, kdreh=-10, twist=-5, R=H(33, 27, 136, "innen", .7)), k(1.4, beuge=5, kopf=17, kdreh=-8, twist=-5, R=H(34, 26, 135, "innen", .7)), k(2.2, beuge=8, kopf=22, R=H(1, 30, 124, "bauch", .7)),
        k(2.7, beuge=9, kopf=24, R=H(-1, 27, 119, "bauch", .7)), k(3.6, beuge=5, kopf=16, kdreh=-10, twist=-5, R=H(32, 27, 133, "innen", .7)), k(4.3, beuge=7, kopf=21, R=H(8, 29, 124, "bauch", .7))],
    "Schneiden": [
        *[k(.3 * i, neig=-3, beuge=5, kopf=10, L=H(9, 34, 126, "innen", .5), R=H(8 - i, 35 + i, 126, "innen", .9 if i % 2 else .45)) for i in range(7)], k(2.5, neig=5, kopf=6, seite=5, z=88, L=H(17, 24, 108, "rede"), R=H(18, 24, 112, "innen", .6)), k(3.1, neig=5, kopf=5, seite=-5, z=88), k(3.6, neig=-1, beuge=4, kopf=9, L=H(9, 33, 125, "innen", .5), R=H(9, 34, 125, "innen", .5))],
    "Haemmern": [
        *[k(.7 * i + d, neig=-7, beuge=b, kopf=20, twist=tw, L=H(9, 36, 98, "ab", .6), R=H(11, y, z, h, .95)) for i in range(3) for d, b, tw, y, z, h in ((0, 13, 2, 34, 108, "schlag"), (.12, 13, 2, 33, 111, "schlag"), (.42, 7, -8, 22, 136, "hol"))], k(2.1, neig=-7, beuge=13, kopf=20, twist=2, R=H(11, 34, 108, "schlag", .95)),
        k(2.5, neig=-9, beuge=15, kopf=24, seite=4, L=H(6, 37, 101, "innen", .6), R=H(19, 30, 108, "innen", .95)), k(2.8, neig=-8, beuge=11, kopf=21, twist=-6, L=H(9, 36, 98, "ab", .6), R=H(12, 26, 130, "innen", .95))],
    "Schnitzen": [
        *[k(.45 * i, beuge=10, kopf=24, L=H(3, 24, 108, "innen", .8), R=H(*((3, 25, 112) if i % 2 == 0 else (9, 38, 104)), "ab", .9)) for i in range(7)], k(3.3, beuge=12, kopf=12, L=H(1, 25, 138, "innen", .8), R=H(14, 25, 112, "ab", .9)), k(3.8, beuge=9, kopf=10, seite=3, L=H(1, 28, 137, "innen", .8)), k(4.4, beuge=10, kopf=20, L=H(3, 25, 112, "innen", .8), R=H(6, 27, 114, "ab", .9))],
    "Schuetteln": [
        *[k(.14 * i, kopf=6, z=89 - (i % 2) * .8, L=H(18, 20, 104, "rede"), R=H(12, 30, 122 + (i % 2) * 9, "innen", .9)) for i in range(11)], k(2.1, neig=4, kopf=-12, R=H(8, 34, 162, "innen", .9)), k(2.7, neig=4, kopf=-13, kdreh=4, R=H(7, 34, 163, "innen", .9)),
        k(2.95, neig=13, beuge=-6, kopf=-4, kdreh=16, z=86, L=H(16, 24, 145, "stopp", .1), R=H(16, 42, 140, "innen", .9)), k(3.4, neig=6, kopf=0, kdreh=8, z=88, R=H(14, 36, 130, "innen", .9))],
    "Eingiessen": [
        k(0, kopf=6, L=H(11, 34, 101, "innen", .6), R=H(12, 32, 116, "innen", .9)), k(1.0, neig=3, kopf=-6, kdreh=20, R=H(8, 34, 153, "schlag", .9)), k(2.6, neig=3, kopf=-7, kdreh=26, twist=4, R=H(7, 34, 157, "schlag", .9)), k(3.4, kopf=8, kdreh=4, R=H(10, 33, 122, "innen", .9)), k(4.2, kopf=12, R=H(13, 31, 112, "innen", .9))],
    "Schoepfen": [
        k(0, neig=-30, beuge=24, kopf=4, z=84, py=-5, L=H(8, 46, 78, "innen", .9), R=H(8, 48, 66, "haengt", .95)), k(.6, neig=-26, beuge=22, kopf=6, z=85, py=-4, L=H(8, 42, 98, "innen", .9), R=H(8, 48, 72, "haengt", .95)), k(1.1, neig=-28, beuge=23, kopf=6, z=84, py=-4, L=H(8, 48, 74, "innen", .5), R=H(8, 44, 92, "haengt", .95)),
        k(1.7, neig=-20, beuge=20, kopf=8, z=86, L=H(8, 40, 102, "innen", .9), R=H(8, 45, 84, "haengt", .95)), k(2.6, neig=0, beuge=2, twist=-12, L=H(8, 32, 100, "innen", .5), R=H(14, 32, 100, "haengt", .95)), k(3.6, neig=-18, beuge=18, twist=-34, kdreh=-10, z=76, kopf=12, L=RL, R=H(38, 14, 62, "haengt", .95)),
        k(4.2, neig=-16, beuge=16, twist=-32, z=77, kopf=12, R=H(38, 14, 63, "haengt", .95)), k(5.2, neig=-14, beuge=12, z=87, L=H(10, 40, 96, "innen", .7), R=H(12, 38, 92, "haengt", .95))],
    "Giessen": [
        k(0, neig=-10, beuge=14, kopf=20, twist=-14, px=-3, z=87, L=H(12, 30, 92, "rede"), R=H(20, 36, 88, "giess", .95)), k(1.6, neig=-11, beuge=15, kopf=20, twist=8, px=4, z=86, R=H(-2, 42, 88, "giess", .95)), k(2.5, neig=-13, beuge=16, kopf=21, twist=12, px=5, z=85, R=H(-6, 42, 86, "giess", .95)), k(4.0, neig=-11, beuge=15, kopf=20, twist=-10, px=-3, z=86, R=H(16, 40, 87, "giess", .95))],
    "Anheften": [
        k(0, kopf=-6, L=H(9, 40, 162, "stopp", .1), R=H(5, 40, 166, "stopp", .5)), k(.5, neig=-4, kopf=-6, R=H(5, 43, 167, "stopp", .5)), k(1.2, kopf=-4, R=H(6, 42, 160, "stopp", .02)), k(2.0, kopf=2, R=H(7, 42, 138, "stopp", .02)), k(2.8, neig=4, kopf=-2, kdreh=6, L=H(20, 12, 98, "huefte", .3), R=H(8, 26, 128, "gesicht", .5)), k(4.0, neig=4, kopf=2, kdreh=-6), k(4.5, kopf=-4, L=H(10, 38, 155, "stopp", .1), R=H(6, 38, 158, "stopp", .4))],
    "Schreiben": [
        *[k(.35 * i, beuge=8, kopf=24, kdreh=4 - i, L=H(4, 28, 116, "auf", .4), R=H(-1 + 1.6 * i, 31 - (i % 2) * 1.5, 122, "ab", .7)) for i in range(7)], k(2.9, kopf=-8, kdreh=-14, R=H(7, 27, 128, "ab", .7)), k(3.8, kopf=-9, kdreh=-4, seite=3, R=H(6, 22, 144, "gesicht", .7)), *[k(4.5 + .35 * i, beuge=8, kopf=24, kdreh=4 - i, R=H(-1 + 1.6 * i, 31 - (i % 2) * 1.5, 121, "ab", .7)) for i in range(4)]],
    "Lesen": [
        k(0, beuge=5, kopf=20, kdreh=6, px=3, L=H(8, 30, 118, "auf", .35), R=H(8, 30, 118, "auf", .35)), k(1.4, beuge=5, kopf=21, kdreh=-6, px=3), k(2.6, beuge=5, kopf=23, kdreh=6, px=0), k(3.8, beuge=6, kopf=24, kdreh=-6, px=-3), k(5.0, beuge=4, kopf=18, px=-3, L=H(7, 30, 120, "auf", .35), R=H(7, 30, 120, "auf", .35)), k(6.0, beuge=5, kopf=20, kdreh=4, px=0)],
    "Laterne": [
        k(0, twist=-16, kdreh=-16, neig=-3, L=H(20, 6, 92, "haengt", .3), R=H(22, 38, 150, "ab", .95)), k(1.0, twist=-18, kdreh=-20, neig=-5, R=H(23, 40, 153, "ab", .95)), k(2.4, twist=18, kdreh=14, neig=-3, R=H(-2, 42, 151, "ab", .95)), k(3.4, twist=20, kdreh=20, neig=-5, R=H(-4, 43, 153, "ab", .95)), k(4.3, twist=0, R=H(12, 41, 145, "ab", .95))],
    "Rudern": [
        k(0, stab=1, neig=-12, beuge=10, twist=-8, z=86, L=H(4, 42, 112, "innen", .95), R=H(8, 40, 148, "innen", .95)), k(.9, stab=1, neig=-4, beuge=16, twist=-16, z=82, L=H(6, 24, 88, "innen", .95), R=H(10, 30, 124, "innen", .95)), k(1.5, stab=1, neig=2, beuge=8, twist=-20, z=85, L=H(8, 14, 92, "innen", .95), R=H(14, 24, 126, "innen", .95)),
        k(2.2, stab=1, neig=0, twist=-10, z=88, L=H(4, 28, 116, "innen", .95), R=H(10, 28, 152, "innen", .95))],
    "Huepfen": [w for i in range(3) for w in (
        k(i, z=80, neig=-8, beuge=12, L=H(20, 22, 108, "klatsch", .1), R=H(20, 22, 108, "klatsch", .1)), k(i + .22, z=94, beuge=-4, kopf=-8, fuss=30, flz=8, frz=8, L=H(12, 30, 134, "klatsch", .05), R=H(12, 30, 134, "klatsch", .05)), k(i + .36, z=99, beuge=-6, kopf=-10, fuss=35, flz=13, frz=13, L=H(2, 32, 142, "klatsch", .05), R=H(2, 32, 142, "klatsch", .05)),
        k(i + .54, z=88, flz=0, frz=0, L=H(14, 28, 126, "klatsch", .05), R=H(14, 28, 126, "klatsch", .05)), k(i + .66, z=79, neig=-9, beuge=13), k(i + .84, z=84, neig=-6, beuge=9, L=H(20, 22, 110, "klatsch", .1), R=H(20, 22, 110, "klatsch", .1)))],
    "Haschen": [
        k(0, z=70, neig=-24, beuge=16, kopf=-24, px=-8, L=H(32, 34, 84, "stopp", .2), R=H(34, 34, 80, "stopp", .2)), k(.45, z=72, neig=-24, beuge=14, kopf=-24, px=9, twist=12, L=H(40, 32, 92, "stopp", .1), R=H(24, 40, 84, "stopp", .2)), k(.9, z=69, neig=-24, beuge=16, kopf=-24, px=-9, twist=-12, L=H(24, 40, 84, "stopp", .2), R=H(40, 32, 92, "stopp", .1)),
        k(1.6, z=67, neig=-26, beuge=18, kopf=-26, L=H(30, 36, 82, "stopp", .3), R=H(30, 36, 82, "stopp", .3)), k(2.0, z=76, neig=-28, beuge=8, kopf=-22, py=6, L=H(16, 56, 104, "stopp", .1), R=H(16, 56, 104, "stopp", .1)), k(2.5, z=71, neig=-24, beuge=16, kopf=-24)],
    "Unterrichten": [
        k(0, px=3, L=H(17, 25, 106, "rede"), R=H(19, 25, 106, "rede")), k(.9, px=3, twist=-24, kdreh=-26, L=H(16, 22, 104, "rede"), R=H(48, -4, 146, "zeig", .8, 1)), k(1.7, px=3, twist=-24, kdreh=8, R=H(48, -4, 147, "zeig", .8, 1)), k(2.6, px=0, kdreh=4, R=H(14, 40, 150, "stopp", .8, 1)), k(3.0, px=0, kopf=-4, R=H(14, 42, 166, "stopp", .8, 1)),
        k(3.4, px=0, R=H(4, 42, 152, "stopp", .8, 1)), k(3.8, px=0, R=H(14, 42, 140, "stopp", .8, 1)), k(4.6, px=-3, kdreh=20, twist=8, L=H(28, 28, 114, "auf", .05), R=H(26, 28, 112, "auf", .05)), k(5.8, px=-3, kdreh=-20, twist=-8, kopf=4, L=H(26, 28, 112, "auf", .05), R=H(28, 28, 114, "auf", .05))],
    "Zauber_Ueben": [
        k(0, kopf=4, L=H(20, 10, 94, "haengt", .3), R=H(12, 34, 134, "stopp", .7, 1)), *[k(.5 + .28 * i, kopf=0, R=H(12 - 9 * np.sin(i * np.pi / 2), 42, 146 + 10 * np.cos(i * np.pi / 2), "stopp", .7, 1)) for i in range(5)], k(2.0, neig=-5, R=H(8, 50, 144, "stopp", .02)), k(2.7, neig=-5, seite=5, kopf=6, R=H(8, 49, 143, "stopp", .02)),
        *[k(3.2 + .14 * i, kopf=16, seite=2, R=H(16 + (i % 2) * 8, 28, 112, "ab", .1)) for i in range(7)], k(4.5, kopf=8, R=H(14, 30, 122, "innen", .5, 1))],
    "Klatschen": [k(.25 * i, z=89 + (i % 2) * .5, kopf=-3 + 2 * np.sin(i * np.pi / 3), seite=2 * np.sin(i * np.pi / 6), **(dict(L=H(2.5, 32, 130, "klatsch", .08), R=H(2.5, 32, 130, "klatsch", .08)) if i % 2 == 0 else dict(L=H(13, 30, 128, "klatsch", .1), R=H(13, 30, 128, "klatsch", .1)))) for i in range(12)],
    "Anfeuern": [
        k(0, z=87, kopf=-4, L=RL, R=H(24, 20, 140, "stopp", 1)), k(.25, z=94, fuss=15, flz=3, frz=3, kopf=-10, R=H(20, 14, 190, "stopp", 1)), k(.55, z=87, R=H(24, 20, 146, "stopp", 1)), k(.8, z=94, fuss=15, flz=3, frz=3, kopf=-10, R=H(20, 14, 190, "stopp", 1)), k(1.1, z=88, R=H(24, 20, 146, "stopp", 1)),
        k(1.5, neig=-4, beuge=2, kopf=-6, L=H(9, 20, 156, "gesicht", .3), R=H(9, 20, 156, "gesicht", .3)), k(1.8, neig=-10, beuge=6, kopf=-10), k(2.4, neig=-9, beuge=5, kopf=-10, L=H(9, 20, 156, "gesicht", .3), R=H(9, 20, 156, "gesicht", .3))],
    "Ducken": [
        k(0, z=64, neig=-22, beuge=36, kopf=26, L=H(9, 16, 128, "kopf", .3), R=H(9, 16, 128, "kopf", .3)), k(.8, z=62, neig=-22, beuge=38, kopf=28, px=2), k(1.6, z=69, neig=-18, beuge=26, kopf=-8, kdreh=20, L=H(14, 24, 126, "kopf", .3), R=H(10, 16, 134, "kopf", .3)), k(2.4, z=70, neig=-18, beuge=25, kopf=-10, kdreh=-16), k(2.75, z=60, neig=-24, beuge=40, kopf=30, L=H(9, 16, 122, "kopf", .3), R=H(9, 16, 122, "kopf", .3))],
    "Schuetzen": [
        k(0, z=80, neig=-6, flx=10, frx=-10, kdreh=8, L=H(58, 16, 122, "stopp", .1), R=H(58, 16, 122, "stopp", .1)), k(1.2, z=79, neig=-7, flx=10, frx=-10, px=5, kdreh=-12, L=H(58, 18, 126, "stopp", .1), R=H(58, 14, 118, "stopp", .1)), k(2.0, z=81, neig=2, flx=10, frx=-10, py=-7, kopf=4), k(3.0, z=79, neig=-7, flx=10, frx=-10, px=-4, L=H(58, 14, 118, "stopp", .1), R=H(58, 18, 126, "stopp", .1))],
    "Abwehr": [
        k(0, z=80, neig=-14, beuge=4, kopf=-6, fry=-26, fly=12, L=H(13, 48, 134, "stopp", .02), R=H(13, 48, 130, "stopp", .02)), k(.8, z=78, neig=-9, beuge=8, kopf=0, fry=-26, fly=12, py=-5, L=H(13, 40, 133, "stopp", .02), R=H(13, 40, 129, "stopp", .02)), k(1.5, z=80, neig=-17, beuge=3, kopf=-8, fry=-26, fly=12, py=2, L=H(12, 50, 135, "stopp", .02), R=H(12, 50, 131, "stopp", .02)),
        k(2.4, z=78, neig=-10, beuge=8, fry=-26, fly=12, py=-4, twist=5, L=H(14, 41, 133, "stopp", .02), R=H(13, 43, 129, "stopp", .02)), k(3.2, z=80, neig=-15, beuge=4, kopf=-6, fry=-26, fly=12, L=H(13, 48, 134, "stopp", .02), R=H(13, 48, 130, "stopp", .02))],
}


def main():
    assert set(POSEN) == set(TAETIGKEITEN), set(POSEN) ^ set(TAETIGKEITEN)
    namen = [a for a in sys.argv[2:] if a in POSEN] or list(POSEN)
    ziel = Path("Saved/Leute")
    ziel.mkdir(parents=True, exist_ok=True)
    # Lage von Fingern, Handfläche, Griffachse und Faustmitte im Knochen, für Scripts/Blender/leute_werkzeuge.py
    griff = {}
    for s, _ in SEITEN:
        B = tp.REF["hand_" + s].T @ HANDRUHE[s]
        griff[s] = {"achsen": B.T.tolist(), "mitte": (B @ np.array([8.5, 3.0, 0])).tolist()}
    json.dump(griff, open("Saved/Treffer/griff.json", "w"))
    alle = {}
    for name in namen:
        dauer = TAETIGKEITEN[name][0]
        schluessel = schleife(name, dauer or POSEN[name][-1][0], POSEN[name], einmal=not dauer)
        dauer = dauer or POSEN[name][-1][0]
        tp.ZUSATZ = lambda t, w, name=name, dauer=dauer: atmen(name, dauer, t, w)
        alle[name] = tp.rechne(name, schluessel, dauer, ziel)
        a, b = alle[name][0], alle[name][-1]
        assert name == "Begruessen" or max(np.linalg.norm(a[x] - b[x]) for x in a) < .5, name + ": Schleife schließt nicht"
    if len(sys.argv) > 1 and sys.argv[1].endswith(".png"):
        tp.vorschau(sys.argv[1], alle, 12, 62)


if __name__ == "__main__":
    main()
