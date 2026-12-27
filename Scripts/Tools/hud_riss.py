"""Roter Riss am Bildrand, wenn man getroffen wird (Spitze zeigt zur Bildmitte): python Scripts/Tools/hud_riss.py <Ordner>, dann build_hud.py"""
import sys

import numpy as np
from PIL import Image, ImageFilter

H, B = 768, 1024
rng = np.random.default_rng(7)


def rauschen(stufen=6):
    a = np.zeros((H, B))
    for i in range(stufen):
        n = 3 * 2 ** i
        a += np.asarray(Image.fromarray(rng.random((n, n)).astype(np.float32)).resize((B, H), Image.BICUBIC)) / 2 ** i
    return (a - a.min()) / (a.max() - a.min())


y, x = np.mgrid[0:1:H * 1j, -1:1:B * 1j]     # y = 0 am Bildrand, 1 an der Spitze
n, fein = rauschen(), rauschen(7)
wolke = np.clip((0.50 - y - 0.42 * np.abs(x) ** 1.6 + 0.55 * (n - 0.5)) / 0.30, 0, 1)
zacke = np.zeros((H, B))
for mitte, neigung, laenge, breite in ((0.02, 0.10, 0.97, 0.10), (-0.10, -0.55, 0.50, 0.05), (0.13, 0.75, 0.38, 0.045)):
    ort = mitte + neigung * y + 0.16 * (n - 0.5)
    zacke = np.maximum(zacke, np.clip((breite * np.clip(1 - y / laenge, 0, 1) ** 1.3 - np.abs(x - ort)) / 0.03, 0, 1))
a = np.clip(wolke * (0.55 + 0.45 * fein) + zacke * (0.6 + 0.4 * fein), 0, 1)
hell = np.clip(0.42 + 0.40 * zacke * (1 - y) + 0.9 * (fein - 0.5), 0.2, 1)
rand = np.clip((1 - np.abs(x)) / 0.12, 0, 1)
farbe = np.stack([hell * 0.80, hell * 0.02, hell * 0.03, a * rand], 2)
Image.fromarray((np.clip(farbe, 0, 1) * 255).astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(0.8)).save(sys.argv[1] + "/T_HUD_Riss.png")
