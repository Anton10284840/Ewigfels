"""
Tagesabläufe und Tätigkeiten der Leute (docs/QUEST_FORMAT.md §11). Von hier holen sich bewohner_welt.py, schule_welt.py und anfang_welt.py ihre Einträge.

  python Scripts/Tools/ablauf.py     # schreibt Content/Data/World/Taetigkeiten.json und die Liste der Bewegungen docs/BEWEGUNGEN_LEUTE.md
"""
import json
import re
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[2]
HAND = "/Game/Environment/Leute/SM_Hand_"

# id: (Schleife in s, Werkzeug, was zu sehen ist). Schleife 0 = einmal abspielen
TAETIGKEITEN = {
    # Reden und Zuschauen
    "Reden": (6, None, "Spricht mit beiden Händen, Gewicht wechselt von Bein zu Bein, kleine Kopfbewegungen"),
    "Zuhoeren": (6, None, "Hört zu: nickt, legt den Kopf schief, eine Hand am Ellbogen"),
    "Lachen": (4, None, "Lacht herzlich, Schultern beben, eine Hand am Bauch"),
    "Begruessen": (0, None, "Winkt einmal freundlich auf Kopfhöhe und lässt den Arm sinken (2 s)"),
    "Winken": (3, None, "Winkt jemandem in der Ferne mit hochgerecktem Arm, wippt auf den Zehen"),
    "Staunen": (5, None, "Schaut nach oben, dreht langsam den Kopf, eine Hand am Mund"),
    "Spaehen": (6, None, "Hand über den Augen, sucht den Horizont ab, dreht den Oberkörper von links nach rechts"),
    "Verschraenkt": (6, None, "Arme verschränkt, streng, tippt mit dem Fuß, prüft mit dem Blick"),
    "Gruebeln": (6, None, "Hand am Kinn, tritt von einem Fuß auf den anderen, kratzt sich am Kopf"),
    "Dehnen": (5, None, "Streckt den Rücken durch, Hände in den Hüften, rollt die Schultern"),
    # Sitzen: die Füße stehen 60 cm vor der Bankmitte, Sitzhöhe 45 cm
    "Sitzen": (8, None, "Sitzt auf einer Bank (Füße am Ursprung, Hüfte 45 cm hoch und 50 cm hinter den Füßen), schaut herum, schlägt ein Bein über"),
    "Sitzen_Lesen": (8, "Buch", "Sitzt wie bei Sitzen und liest, blättert einmal um"),
    # Handwerk und Haushalt
    "Fegen": (4, "Besen", "Fegt mit langen Zügen, setzt den Besen um, ein kleiner Schritt auf der Stelle"),
    "Kneten": (4, None, "Knetet Teig auf Hüfthöhe: Handballen drücken, falten, drehen"),
    "Ruehren": (4, "Kochloeffel", "Rührt in einem Topf auf Hüfthöhe, kostet und nickt"),
    "Einraeumen": (6, None, "Räumt ein Regal ein: greift unten, streckt sich nach oben, rückt gerade"),
    "Auslegen": (5, None, "Ordnet Waren auf der Theke, nimmt eine hoch, prüft sie, legt sie zurück"),
    "Wischen": (4, "Lappen", "Wischt eine Theke auf Hüfthöhe in Kreisen, haucht und poliert nach"),
    "Naehen": (5, "Nadel", "Näht im Stehen: linke Hand hält Stoff vor der Brust, rechte zieht den Faden lang"),
    "Schneiden": (4, "Schere", "Schneidet mit der Schere auf Brusthöhe, tritt zurück, prüft das Werk"),
    "Haemmern": (3, "Hammer", "Hämmert mit kurzen Schlägen auf Hüfthöhe, dreht das Stück mit der linken Hand"),
    "Schnitzen": (5, "Schnitzmesser", "Schnitzt an einem kleinen Stück Holz, pustet Späne weg"),
    "Schuetteln": (4, "Flasche", "Schüttelt eine Flasche, hält sie gegen das Licht, zuckt zurück, weil sie blubbert"),
    "Eingiessen": (5, "Teekanne", "Gießt mit hoch gehobener Kanne Tee ein, ohne hinzusehen"),
    "Schoepfen": (6, "Eimer", "Beugt sich über den Brunnenrand, zieht den Eimer hoch, setzt ihn ab"),
    "Giessen": (5, "Giesskanne", "Gießt Blumen auf Kniehöhe, wandert mit der Kanne hin und her"),
    "Anheften": (5, "Zettel", "Heftet einen Zettel auf Kopfhöhe an ein Brett, streicht ihn glatt, liest nach"),
    "Schreiben": (6, "Notizbuch", "Schreibt im Stehen in ein Notizbuch, schaut hoch, denkt nach, schreibt weiter"),
    "Lesen": (7, "Buch", "Liest im Stehen, blättert um, murmelt mit"),
    "Laterne": (5, "Handlaterne", "Nachtwache: hebt die Laterne, leuchtet nach links und rechts"),
    "Rudern": (3, "Ruder", "Stakt im Stehen ein Boot: Ruder eintauchen, durchziehen, zurückholen"),
    # Kinder
    "Huepfen": (3, None, "Kind hüpft auf der Stelle, klatscht in die Hände"),
    "Haschen": (3, None, "Kind lauert geduckt, täuscht links und rechts an, will jemanden fangen"),
    # Schule und Magie
    "Unterrichten": (7, None, "Lehrkraft erklärt: zeigt zur Tafel hinter sich, zeichnet eine Rune in die Luft, blickt in die Runde"),
    "Zauber_Ueben": (5, None, "Übt eine Fingergeste: Hand hoch, Kreis zeichnen, nichts passiert, schüttelt die Hand aus, noch mal"),
    "Klatschen": (3, None, "Klatscht begeistert Beifall"),
    "Anfeuern": (3, None, "Reckt die Faust, ruft durch die hohlen Hände, hüpft halb"),
    # Gefahr
    "Ducken": (4, None, "Zieht den Kopf ein, Arme schützend über dem Kopf, lugt hervor"),
    "Schuetzen": (4, None, "Stellt sich breitbeinig schützend vor jemanden, Arme ausgebreitet, weicht einen halben Schritt"),
    "Abwehr": (4, None, "Magierin hält einen Schild: beide Hände vorgestreckt, Finger gespreizt, stemmt sich gegen Druck"),
}


def tut(was, von=8, bis=14, **mehr):
    """Eine Aufgabe: path (Weg dorthin), yaw, time, with, scene."""
    assert was in TAETIGKEITEN or was == "Zuhause", was
    return {"do": was, **{k.rstrip("_"): v for k, v in mehr.items() if v is not None}, "seconds": [von, bis]}


def asset(name):
    return f"{name}.{name.rsplit('/', 1)[-1]}"



def main():
    eintraege = [{"id": k, **({} if s else {"loop": False}), **({"tool": asset(HAND + w)} if w else {}), **({"socket": "hand_l"} if w == "Notizbuch" else {}), "_info": info} for k, (s, w, info) in TAETIGKEITEN.items()]
    text = '{\n "_kommentar": "Erzeugt von Scripts/Tools/ablauf.py. Clip = /Game/Animations/Leute/A_Leute_<id>, Werkzeug mit Ursprung am Handgelenk.",\n "activities": [\n'
    text += ",\n".join("  " + json.dumps(e, ensure_ascii=False) for e in eintraege) + "\n ]\n}\n"
    (WURZEL / "Content/Data/World/Taetigkeiten.json").write_text(text, encoding="utf-8", newline="\n")

    # Wer braucht was? Aus den fertigen Daten gezählt
    wer = {}
    orte = json.loads((WURZEL / "Content/Data/World/Laeden.json").read_text(encoding="utf-8"))["places"]
    leute = [p for o in orte.values() for p in o.get("people", [])]
    for f in sorted((WURZEL / "Content/Data/World/Missionen").glob("*.json")):
        leute += json.loads(f.read_text(encoding="utf-8"))["npcs"]
    for p in leute:
        for a in p.get("routine", []):
            wer.setdefault(a["do"], set()).add(p["id"])
    for k in ("Reden", "Zuhoeren", "Begruessen"):
        wer[k] = {"alle"}
    werkzeuge = sorted({w for _, w, _ in TAETIGKEITEN.values() if w})
    md = ["# Bewegungen der Leute (Liste für den PC)", "",
          "Erzeugt von `Scripts/Tools/ablauf.py`, dort ändern. Solange ein Clip fehlt, steht die Figur an der Stelle ruhig da, das Spiel läuft trotzdem.", "",
          "- **Clips:** `/Game/Animations/Leute/A_Leute_<Name>`, Skelett der Spielfigur (UEFN Mannequin), ganzer Körper, Füße bleiben am Ursprung, keine Root-Bewegung. Schleifen beginnen und enden in derselben Pose.",
          "- **Werkzeuge:** `" + HAND + "<Name>`, Ursprung am Handgelenk, Achsen wie der Knochen `hand_r` (Notizbuch: `hand_l`), aus `Scripts/Blender/leute_werkzeuge.py`.",
          "- Reihenfolge nach Wirkung: erst Reden, Zuhoeren, Begruessen, Fegen, Auslegen, Sitzen, Unterrichten, Klatschen, dann der Rest.", "",
          "| Name | Dauer | Werkzeug | Zu sehen | Wer |", "|---|---|---|---|---|"]
    md += [f"| `{k}` | {f'{s} s Schleife' if s else 'einmal'} | {w or '–'} | {info} | {', '.join(sorted(wer.get(k, []))) or 'noch niemand'} |" for k, (s, w, info) in TAETIGKEITEN.items()]
    md += ["", f"{len(TAETIGKEITEN)} Clips, {len(werkzeuge)} Werkzeuge: {', '.join(werkzeuge)}.", ""]
    (WURZEL / "docs/BEWEGUNGEN_LEUTE.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    print(len(TAETIGKEITEN), "Tätigkeiten,", len(werkzeuge), "Werkzeuge, ungenutzt:", [k for k in TAETIGKEITEN if k not in wer])


if __name__ == "__main__":
    main()
