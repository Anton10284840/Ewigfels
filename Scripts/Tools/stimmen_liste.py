"""
Liste aller Sätze für die Tonaufnahmen: Kennung, Sprecher, Deutsch, Englisch. Die Datei heißt im Spiel /Game/Audio/Stimmen/<de|en>/<Kennung>.

  python Scripts/Tools/stimmen_liste.py                      # nach .lokal/stimmen.csv
  python Scripts/Tools/stimmen_liste.py --nur M101 M102      # nur diese Dialoge (die kurzen Sätze sind immer dabei)

Kennungen:
  kurze Sätze   id aus Content/Data/World/Gerede.json, Antwort der Spielfigur: id + "_A"
  Dialogzeilen  <Sprecher>_<erste 8 Stellen MD5 des deutschen Satzes> (gleiche Rechnung in EwigfelsVoice::DialogueId)
Spalte Stimmen: mehrere Fassungen desselben Satzes hängen _f, _m oder _kind an die Kennung (Spielfigur, Bewohner). Leer = eine Aufnahme ohne Zusatz.
"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[2]
DIALOGE = WURZEL / "Content/Data/Dialogues"
ENGLISCH = WURZEL / "Content/Localization/Dialoge_en"
SPIELER = "Player"


def kennung(sprecher, deutsch):
    return f"{sprecher}_{hashlib.md5(deutsch.encode('utf-8')).hexdigest()[:8]}"


def rollen():
    """Rolle -> Stimmen, die es unter den Bewohnern gibt."""
    aus = {}
    for ort in json.loads((WURZEL / "Content/Data/World/Laeden.json").read_text(encoding="utf-8"))["places"].values():
        for p in ort.get("people", []):
            if p.get("role") and p.get("voice"):
                aus.setdefault(p["role"], set()).add(p["voice"])
    return aus


def kurze_saetze():
    stimmen = rollen()
    for z in json.loads((WURZEL / "Content/Data/World/Gerede.json").read_text(encoding="utf-8"))["lines"]:
        wer = z.get("who") or [SPIELER]
        kind = all(o in ("M101/s0_falter", "M101/s0b_ueberfall", "M101/s0c_wald") for o in z.get("where") or [""])
        spieler = "kind" if kind else "f m"
        eigene = spieler if wer == [SPIELER] else " ".join(sorted({s for w in wer for s in stimmen.get(w, ())}))
        yield z["id"], " ".join(wer), eigene, z["text"]["de"], z["text"]["en"], "Gerede"
        if z.get("hero"):
            yield z["id"] + "_A", SPIELER, spieler, z["hero"]["de"], z["hero"]["en"], "Gerede"


def dialoge(nur):
    for sud in sorted(DIALOGE.rglob("*.sud")):
        if nur and not any(n in sud.stem for n in nur):
            continue
        en = ENGLISCH / sud.relative_to(DIALOGE).with_suffix(".json")
        englisch = {t["de"]: t["en"] for t in json.loads(en.read_text(encoding="utf-8"))["texte"]} if en.exists() else {}
        for zeile in sud.read_text(encoding="utf-8").splitlines():
            if m := re.match(r"^\s*\*\s+(.*)$", zeile):
                wer, text = SPIELER, m[1].strip()
                if text.startswith("("):
                    continue   # stumme Handlung
            elif m := re.match(r"^\s*(\w+):\s+(.*)$", zeile):
                wer, text = m[1], m[2].strip()
            else:
                continue
            spieler = "kind" if sud.stem == "D_M101_Hanne" else "f m"
            yield kennung(wer, text), wer, spieler if wer == SPIELER else "", text, englisch.get(text, ""), sud.stem


def liste(nur=()):
    """Jede Kennung einmal, auch wenn derselbe Satz öfter fällt."""
    aus = {}
    for z in [*kurze_saetze(), *dialoge(nur)]:
        alt = aus.setdefault(z[0], z)
        if alt[3] != z[3]:
            raise ValueError(f"Kennung {z[0]} doppelt: '{alt[3]}' und '{z[3]}'")
        if set(z[2].split()) - set(alt[2].split()):
            aus[z[0]] = (*alt[:2], " ".join(sorted(set(alt[2].split()) | set(z[2].split()))), *alt[3:])
    return list(aus.values())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--nur", nargs="*", default=[], help="nur Dialoge, deren Name das enthält")
    p.add_argument("--ziel", type=Path, default=WURZEL / ".lokal/stimmen.csv")
    a = p.parse_args()
    zeilen = liste(a.nur)
    a.ziel.parent.mkdir(parents=True, exist_ok=True)
    with open(a.ziel, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Kennung", "Sprecher", "Stimmen", "Deutsch", "Englisch", "Quelle"])
        w.writerows(zeilen)
    print(f"{len(zeilen)} Sätze, davon {sum(z[1] == SPIELER for z in zeilen)} Spielfigur -> {a.ziel}")
    if leer := [z[0] for z in zeilen if not z[4]]:
        print(f"ohne Englisch: {len(leer)}, z. B. {leer[:3]}")


if __name__ == "__main__":
    main()
