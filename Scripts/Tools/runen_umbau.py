"""Runen-Umbau: ersetzt die Musik-Begriffe der Magie durch das Runen-und-Licht-Thema.

Wörterbuch: docs/RUNEN_WOERTERBUCH.md. Mehrfach ausführbar (z. B. nach neuen Merges).
Ändert nur sichtbare Texte: Markdown in docs/, Sprechzeilen in .sud, Textfelder in JSON.
IDs, Dateinamen, Code-Felder (chord, school, ...) und `Code in Backticks` bleiben.

    python Scripts/Tools/runen_umbau.py            # Ersetzen
    python Scripts/Tools/runen_umbau.py --rest     # nur Restliste: übrige Musik-Wörter je Datei
    python Scripts/Tools/runen_umbau.py --zeilen docs/GDD.md   # betroffene Zeilen einer Datei
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_DOCS = {"WEISEN_KATALOG.md", "RUNEN_WOERTERBUCH.md", "PITFALLS.md", "DECISIONS.md"}
JSON_TEXT_KEYS = {"de", "_doc", "_kommentar", "description", "summary", "text", "title",
                  "hint", "lore", "beschreibung", "notiz", "combo", "incantation"}

# --- feste Wörter (Reihenfolge wichtig: lange vor kurzen) -------------------------------
WORDS = [
    # Zauberworte
    ("Scintivox", "Scintilux"), ("Campanimur", "Signimurus"), ("Purisonus", "Purilux"),
    ("Malletonus", "Malleofulgor"), ("Ardesonus", "Ardesignum"), ("Gelucantus", "Gelusignum"),
    ("Tympaplausus", "Orbiplausus"), ("Tenecantus", "Tenesignum"), ("Cadetonus", "Cadesignum"),
    ("Trahisonus", "Trahiradius"), ("Tempestivox", "Tempestilux"), ("Vitrichorus", "Vitrifulgor"),
    ("Gravisonus", "Gravifrangor"), ("Rotasonus", "Rotafulgor"), ("Somnicantus", "Somnilux"),
    ("Undasonus", "Undasignum"), ("Grandicantus", "Grandifulgor"), ("Resilivox", "Resililux"),
    ("Sagittonus", "Sagittalux"), ("Crebritonus", "Crebrilux"), ("Cadentrius", "Catenictus"),
    ("Speculasonus", "Speculalux"), ("Contrasonus", "Contrasignum"),
    # Zaubernamen aus dem Wörterbuch
    ("Glockenschild", "Runenschild"), ("Reinklang", "Reinschein"), ("Hammerton", "Hammerglanz"),
    ("Paukenschlag", "Prallring"), ("Haltelied", "Haltesiegel"), ("Ziehklang", "Zugstrahl"),
    ("Splitterchor", "Splitterglanz"), ("Bassbrecher", "Schwerbrecher"), ("Wiegenlied", "Schlummerlicht"),
    ("Hagelchor", "Hagelglanz"), ("Pfeilnote", "Lichtpfeil"), ("Stoßkadenz", "Stoßkette"),
    ("Spiegelklang", "Spiegelschein"), ("Gegenklang", "Gegenzeichen"), ("Wiederklang", "Wiederschein"),
    ("Leichtklang", "Leichtschein"), ("Entklang", "Entzeichen"), ("Urklang", "Ur-Rune"),
    # weitere Zaubernamen (04.12.)
    ("Ruhelied", "Ruhezauber"), ("Linderlied", "Linderzauber"), ("Frischlied", "Frischzauber"),
    ("Merklied", "Merkzeichen"), ("Trefferglocke", "Trefferfunke"), ("Warnglocke", "Warnlicht"),
    ("Knotenlied", "Knotenzauber"), ("Rührlied", "Rührzauber"), ("Glockenschluckauf", "Funkenschluckauf"),
    ("Tischlied", "Tischzauber"), ("Abwaschlied", "Abwaschzauber"), ("Vorleselied", "Vorlesezauber"),
    ("Aufräumlied", "Aufräumzauber"), ("Lagerfeuerlied", "Lagerfeuerzauber"), ("Hefelied", "Hefezauber"),
    ("Glockenruf unter Wasser", "Leuchtruf unter Wasser"), ("Zahnradlied", "Zahnradzauber"),
    ("Torglocke", "Torlicht"), ("Zerrton", "Zerrzeichen"), ("Klinkenlied", "Klinkenzauber"),
    ("Stummer Chor", "Stummer Kreis"), ("Stummen Chor", "Stummen Kreis"), ("Kanonfeuer", "Kettenfeuer"),
    ("Brückenlied", "Brückensiegel"), ("Glockenchor", "Runenkreis"),
    # Welt und Akademie
    ("Stimmglocke", "Lichtkrone"), ("Stimmgabel", "Runengriffel"), ("Stimmprobe", "Siegelprobe"),
    ("Stimmkriege", "Siegelkriege"), ("Stimmkrieg", "Siegelkrieg"), ("Stimmstein", "Runenstein"),
    ("Stimmungsbruch", "Musterbruch"), ("Stimmring", "Runenring"), ("Klangquarz", "Leuchtquarz"),
    ("Notenfalter", "Glimmfalter"), ("Notentreppe", "Runentreppe"), ("Notenschrift", "Runenschrift"),
    ("Notenlinien", "Runenlinien"), ("Notenblätter", "Siegelblätter"), ("Notenregen", "Runenregen"),
    ("Liedblätter", "Siegelblätter"), ("Liedblatt", "Siegelblatt"), ("Liederheft", "Siegelbuch"),
    ("Weisenheft", "Siegelbuch"), ("Glockenballwurf", "Funkenballwurf"), ("Glockenballfang", "Funkenballfang"),
    ("Glockenball", "Funkenball"), ("Glockenwettstreit", "Funkenwettstreit"), ("Glockenstörer", "Runenstörer"),
    ("Bannglocke", "Bannleuchte"), ("Turmmelodien", "Turmlichter"), ("Turmmelodie", "Turmlicht"),
    ("Schiefen Tönen", "Krummen Linien"), ("Schiefen Töne", "Krummen Linien"), ("Schiefer Töne", "Krummer Linien"),
    ("Schiefe Töne", "Krumme Linien"), ("Schiefe-Töne", "Krumme-Linien"),
    ("Klangwirker", "Runenwirker"), ("Klangkunde", "Runenkunde"), ("Klangtürme", "Runentürme"),
    ("Klangturm", "Runenturm"), ("Klangwächter", "Runenwächter"), ("Klangwaechter", "Runenwaechter"),
    ("Klangfolge", "Zeichenfolge"), ("Tonfolge", "Zeichenfolge"), ("Klangarchitektur", "Lichtarchitektur"),
    ("Klangwolke", "Lichtwolke"), ("Klangband", "Lichtband"), ("Klangball", "Lichtball"),
    ("Klangwand", "Lichtwand"), ("Klangraum", "Lichtraum"), ("Klangschrein", "Runenschrein"),
    ("Sängerhalle", "Lichthalle"), ("Saengerhalle", "Lichthalle"), ("Fluchsänger", "Fluchzeichner"),
    ("Hohe Sängerin", "Hohe Zeichnerin"), ("Missklinger", "Runenbrecher"),
    ("Taktgeberin", "Löscherin"), ("Taktgeber", "Löscher"), ("Choralisten", "Schatten"),
    ("Choralist", "Schatten"), ("Taktstock", "Schwarzer Griffel"), ("Taktstein", "Pulsstein"),
    ("Hallkopf", "Spiegelkopf"), ("Afterhall", "Afterimage"), ("Nachhallschritt", "Nachbildschritt"),
    ("Nachklänge", "Lichtspuren"), ("Nachklang", "Lichtspur"),
    ("Gegenakkorden", "Gegengefügen"), ("Gegenakkorde", "Gegengefüge"), ("Meisterakkorde", "Meistergefüge"),
    ("Jahresakkord", "Jahresgefüge"), ("Gegenakkord", "Gegengefüge"), ("Meisterakkord", "Meistergefüge"),
    ("Dreiklang", "Dreirune"), ("Vierklang", "Vierrune"),
    ("Edikt der Stille", "Edikt der Verhüllung"), ("Das Verstummen", "Das Erlöschen"),
    ("das Verstummen", "das Erlöschen"), ("dem Verstummen", "dem Erlöschen"), ("des Verstummens", "des Erlöschens"),
    ("Das Gehör", "Das Auge"), ("Die Stumme Kammer", "Die Dunkle Kammer"), ("Stumme Kammer", "Dunkle Kammer"),
    ("Stummlinge", "Blasslinge"), ("Stummling", "Blassling"),
    ("Hier lernt man hören, bevor man spricht.", "Hier lernt man sehen, bevor man zeichnet."),
    ("Wer pfeifen kann, kann zaubern.", "Wer schnippen kann, kann zaubern."),
    ("Resonanz", "Runenlicht"),
]

# Kompositum-Endungen von Zaubernamen (nur groß geschriebene Wörter, Ausnahmen unten)
SUFFIX = [("klänge", "scheine"), ("klang", "schein"), ("chöre", "kreise"), ("chor", "kreis")]
KEEP = re.compile(r"(Frösche|Frosch|Männer|Frauen|Kinder|Shanty|Jodel|Möwen|Kirchen|Knaben|Glocken)-?[Cc]hor|"
                  r"Glockenklang|Akkordeon|Anklang|Einklang|Ausklang|Zusammenklang|Gleichklang|Wohlklang|Widerklang")

ART_EIN = {"eine": "ein", "keine": "kein", "deine": "dein", "meine": "mein", "seine": "sein", "ihre": "ihr",
           "unsere": "unser", "eure": "euer"}
ART_FEM = {"die": "das", "jede": "jedes", "diese": "dieses", "welche": "welches", "jene": "jenes",
           "einer": "einem", "keiner": "keinem", "jeder": "jedem", "dieser": "diesem", "welcher": "welchem",
           "deiner": "deinem", "meiner": "meinem", "seiner": "seinem", "ihrer": "ihrem", "unserer": "unserem",
           "Die": "Das", "Jede": "Jedes", "Diese": "Dieses", "Welche": "Welches", "Eine": "Ein", "Keine": "Kein",
           "Deine": "Dein", "Meine": "Mein", "Seine": "Sein", "Ihre": "Ihr"}
ART_EIN.update({k.capitalize(): v.capitalize() for k, v in list(ART_EIN.items())})
DAT_PL = r"(?:den|allen|vielen|ihren|seinen|deinen|meinen|unseren|euren|diesen|welchen|keinen|beiden|mehreren|" \
         r"mit|von|aus|zu|bei|nach|zwischen)"
NOT_WEISE = re.compile(r"^(Hin|Be|Nach|Aus|Ver|Er|Ab|Zu|An|Weg|Über|Vor|Unter|Bei|Arbeits|Denk|Lebens|Sicht|"
                       r"Schreib|Lese|Sprech|Spiel|Bau|Funktions|Vorgehens|Verhaltens|Herangehens|Fahr|Flächen|"
                       r"Schritt|Teil|Zeit|Stück|Stellen|Paar|Reihen|Stufen|Probe|Ausnahms|Massen|Haufen|"
                       r"Beispiels|Möglicher|Normaler|Glücklicher|Dummer|Komischer|Seltsamer|Interessanter|"
                       r"Klugerweise|Erstaunlicher)")


def weise_wort(stem: str, plural: bool, dat: bool) -> str | None:
    """Kampfweisen -> Kampfsiegel(n). None = kein Zauberwort."""
    if stem and NOT_WEISE.match(stem + ("" if stem.endswith("er") else "")):
        return None
    if stem.endswith("er") and stem[:-2] and stem[0].isupper() and stem.lower().endswith(("cher", "ger", "ser")):
        return None
    base = (stem + "siegel") if stem else "Siegel"
    if stem == "Ur":
        base = "Ursiegel"
    if stem in ("Koop",):
        base = "Bundsiegel"
    return base + ("n" if plural and dat else "")


def ersetze_weisen(t: str) -> str:
    # Feste Wendungen schützen
    t = re.sub(r"\b(Art und|[Aa]uf (?:diese|jene|andere|eine|seine|ihre|gleiche|welche|ähnliche|die gleiche|"
               r"die(?:selbe)?|keine)|[Ii]n (?:dieser|gleicher|ähnlicher|keiner|einer|der gleichen)) Weise\b",
               lambda m: m.group(0).replace("Weise", "W​eise"), t)

    # Artikel + (Adjektiv) + Singular ...weise
    def sing(m):
        art, adj, stem = m.group(1), m.group(2) or "", m.group(3) or ""
        neu = weise_wort(stem, False, False)
        if neu is None:
            return m.group(0)
        if art in ART_EIN:
            a2 = ART_EIN[art]
            if adj.endswith("e "):
                adj = adj[:-1] + "s "
        else:
            a2 = ART_FEM.get(art, art)
        return f"{a2} {adj}{neu}"
    arts = "|".join(sorted(set(ART_EIN) | set(ART_FEM), key=len, reverse=True))
    t = re.sub(rf"\b({arts}) ((?:[a-zäöüß]+e |[a-zäöüß]+en )?)([A-ZÄÖÜ][a-zäöüß]*?)?[Ww]eise\b(?!n)",
               lambda m: sing(m) if (m.group(3) or m.group(0).split()[-1].startswith("Weise")) else m.group(0), t)

    # Dativ Plural
    def pl(m, dat):
        stem = m.group("s") or ""
        neu = weise_wort(stem, True, dat)
        return m.group(0) if neu is None else m.group("pre") + neu
    t = re.sub(rf"(?P<pre>\b{DAT_PL} (?:[a-zäöüß]+en )?)(?P<s>[A-ZÄÖÜ][a-zäöüß]*?)?[Ww]eisen\b",
               lambda m: pl(m, True) if (m.group("s") or "Weisen" in m.group(0)) else m.group(0), t)
    # restliche Plurale / Singulare
    t = re.sub(r"(?P<pre>)\b(?P<s>[A-ZÄÖÜ][a-zäöüß]*?)?(?:weisen|Weisen)\b",
               lambda m: pl(m, False) if (m.group("s") or m.group(0) == "Weisen") else m.group(0), t)
    t = re.sub(r"\b(?P<s>[A-ZÄÖÜ][a-zäöüß]*?)?(?:weise|Weise)\b(?![-​])",
               lambda m: (weise_wort(m.group("s") or "", False, False) or m.group(0))
               if (m.group("s") or m.group(0) == "Weise") else m.group(0), t)
    return t.replace("W​eise", "Weise")


def ersetze_nomen(t: str) -> str:
    """Begriffe mit Geschlechtswechsel: Urton (m) -> Ur-Rune (f), Nachhall (m) -> Nachbild (n) ..."""
    regeln = [
        # Urton -> Ur-Rune (f)
        (r"\b[Dd]er Urton\b", lambda m: m.group(0)[0] + "ie Ur-Rune"), (r"\bden Urton\b", "die Ur-Rune"),
        (r"\bdem Urton\b", "der Ur-Rune"), (r"\bdes Urtons\b", "der Ur-Rune"), (r"\beinen Urton\b", "eine Ur-Rune"),
        (r"\bvom Urton\b", "von der Ur-Rune"), (r"\bam Urton\b", "an der Ur-Rune"), (r"\bzum Urton\b", "zur Ur-Rune"),
        (r"\bim Urton\b", "in der Ur-Rune"), (r"\bUrtons\b", "Ur-Rune"), (r"\bUrton", "Ur-Rune"),
        # Nachhall -> Nachbild (n)
        (r"\b[Dd]er Nachhall\b", lambda m: m.group(0)[0] + "as Nachbild"), (r"\bden Nachhall\b", "das Nachbild"),
        (r"\bin das Nachbild\b", "ins Nachbild"), (r"\beinen Nachhall\b", "ein Nachbild"),
        (r"\b(seinen|deinen|meinen|ihren|unseren) (eigenen )?Nachhall\b",
         lambda m: m.group(1)[:-2] + " " + ("eigenes " if m.group(2) else "") + "Nachbild"),
        (r"\bNachhalls\b", "Nachbilds"), (r"\bNachhall", "Nachbild"),
        # Grundton -> Grundrune (f)
        (r"\b[Dd]er Grundton\b", lambda m: m.group(0)[0] + "ie Grundrune"), (r"\bden Grundton\b", "die Grundrune"),
        (r"\bdem Grundton\b", "der Grundrune"), (r"\bdes Grundtons\b", "der Grundrune"),
        (r"\b(ein|kein|jeder|welcher)en? Grundton\b",
         lambda m: {"ein": "eine", "kein": "keine", "jeder": "jede", "welcher": "welche"}[m.group(1)] + " Grundrune"),
        (r"\beinem Grundton\b", "einer Grundrune"), (r"\beines Grundtons\b", "einer Grundrune"),
        (r"\bGrundtönen\b", "Grundrunen"), (r"\bGrundtöne\b", "Grundrunen"), (r"\bGrundtons?\b", "Grundrune"),
        # Akkord -> Gefüge (n), nicht Akkordeon
        (r"\b[Dd]er Akkord\b", lambda m: m.group(0)[0] + "as Gefüge"), (r"\bden Akkord\b", "das Gefüge"),
        (r"\beinen Akkord\b", "ein Gefüge"), (r"\bjeder Akkord\b", "jedes Gefüge"),
        (r"\bAkkorden\b", "Gefügen"), (r"\bAkkorde\b", "Gefüge"), (r"\bAkkords\b", "Gefüges"),
        (r"\bAkkord(?!eon)", "Gefüge"),
        # Dirigent -> der Lichtlose
        (r"\bDirigentin\b", "Lichtlose"), (r"\bDirigenten\b", "Lichtlosen"), (r"\bDirigent\b", "Lichtlose"),
        # Grundrune Hall -> Glanz (Großschreibung, nicht Halle/Hallo)
        (r"\bHall\b(?!e)", "Glanz"),
        # Verben
        (r"\bzurückgesungen\b", "zurückgezeichnet"), (r"\bzurücksingen\b", "zurückzeichnen"),
        (r"\bzurücksingt\b", "zurückzeichnet"),
    ]
    for pat, rep in regeln:
        t = re.sub(pat, rep, t)
    return t


def ersetze_suffixe(t: str) -> str:
    def rep(m):
        w = m.group(0)
        if KEEP.search(w):
            return w
        for alt, neu in SUFFIX:
            if w.endswith(alt) and len(w) > len(alt):
                return w[: -len(alt)] + neu
        return w
    return re.sub(r"\b[A-ZÄÖÜ][a-zäöüß]+(?:klänge|klang|chöre|chor)\b", rep, t)


def umbau(t: str) -> str:
    # geschützte Teile: `code`, Linkziele, Dateinamen
    teile = re.split(r"(`[^`\n]*`|\]\([^)\n]*\)|\S+\.(?:json|md|sud|py|cpp|h|cmd|ps1)\b)", t)
    for i in range(0, len(teile), 2):
        s = teile[i]
        for alt, neu in WORDS:
            s = s.replace(alt, neu)
        s = ersetze_nomen(s)
        s = ersetze_weisen(s)
        s = ersetze_suffixe(s)
        teile[i] = s
    return "".join(teile)


REST = re.compile(r"\b\w*(?:[Kk]lang|[Kk]ling|[Kk]länge|Weise|[Ll]ied|[Ss]ing|[Ss]ang|[Ss]umm|[Gg]locke|[Cc]hor|"
                  r"Noten|Melodie|Akkord(?!eon)|Ton\b|Töne|[Tt]akt(?!ik)|[Hh]allt|[Ss]timm(?!en\b|e\b)|"
                  r"Musik|Harmoni|[Rr]hythm|[Ss]chwing|Pfeif|pfeif)\w*", re.U)


NICHT_MUSIK = re.compile(r"^(Housing|bestimmt\w*|Bestimm\w*|Messing\w*|\w*[Mm]itglied\w*|\w*[Kk]noten\w*|Summe|Summen\b(?=x)|"
                         r"Kontakt\w*|Taktik\w*|Schornstein\w*|missing|losing|challenges|Tonight|E5_Uprising|"
                         r"\w*schwinge\w*|Schwingen|Zustimmung|Abstimmung|Zunftakte|\w*[Gg]eschoren\w*|summary|"
                         r"Pfeifenk\w*|Pfeifenrauch\w*|Pfeifenraucher\w*|Basisangriff|Überraschungsangriff)$")


def treffer_in(t: str) -> list:
    return [w for w in REST.findall(t) if not NICHT_MUSIK.match(w)]


def zeilen(datei: str):
    """Zeigt nur die Zeilen einer Datei, in denen noch Musik-Wörter stehen (für die lokale KI)."""
    p = ROOT / datei
    for i, line in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
        if p.suffix == ".sud" and line.lstrip().startswith(("[", "===")):
            continue
        w = treffer_in(line)
        if w:
            print(f"{i}: [{', '.join(sorted(set(w)))}] {line.strip()[:300]}")


def dateien():
    for p in sorted((ROOT / "docs").rglob("*.md")):
        if p.name not in SKIP_DOCS:
            yield p
    yield from sorted((ROOT / "Content" / "Data").rglob("*.sud"))
    yield from sorted((ROOT / "Content" / "Data").rglob("*.json"))


def sud(text: str, f) -> str:
    out = []
    for line in text.split("\n"):
        s = line.lstrip()
        out.append(line if s.startswith(("[", "===")) or not s else f(line))
    return "\n".join(out)


JSON_STR = re.compile(r'"(?P<k>[^"\\]+)"(?P<sep>\s*:\s*)(?P<v>"(?:[^"\\]|\\.)*")')


def json_text(text: str, f) -> str:
    """Wendet f nur auf Werte von Text-Schlüsseln an, Formatierung bleibt erhalten."""
    def rep(m):
        if m.group("k") not in JSON_TEXT_KEYS:
            return m.group(0)
        wert = json.loads(m.group("v"))
        neu = f(wert)
        return m.group(0) if neu == wert else f'"{m.group("k")}"{m.group("sep")}{json.dumps(neu, ensure_ascii=False)}'
    return JSON_STR.sub(rep, text)


def walk(x, f, key=""):
    if isinstance(x, dict):
        return {k: walk(v, f, k) for k, v in x.items()}
    if isinstance(x, list):
        return [walk(v, f, key) for v in x]
    if isinstance(x, str) and key in JSON_TEXT_KEYS:
        return f(x)
    return x


def main():
    if "--zeilen" in sys.argv:
        return zeilen(sys.argv[sys.argv.index("--zeilen") + 1])
    rest = "--rest" in sys.argv
    geaendert, liste = 0, []
    for p in dateien():
        alt = p.read_text(encoding="utf-8")
        if p.suffix == ".json":
            if rest:
                treffer = []
                json_text(alt, lambda t: treffer.extend(treffer_in(t)) or t)
            else:
                neu = json_text(alt, umbau)
                if neu != alt:
                    json.loads(neu)  # muss gültig bleiben
                    p.write_text(neu, encoding="utf-8")
                    geaendert += 1
                continue
        else:
            if rest:
                treffer = []
                (sud if p.suffix == ".sud" else (lambda t, f: f(t)))(alt, lambda s: treffer.extend(treffer_in(s)) or s)
            else:
                neu = sud(alt, umbau) if p.suffix == ".sud" else umbau(alt)
                if neu != alt:
                    p.write_text(neu, encoding="utf-8")
                    geaendert += 1
                continue
        if treffer:
            liste.append((len(treffer), p.relative_to(ROOT).as_posix(), sorted(set(treffer))))
    if rest:
        for n, name, w in sorted(liste, reverse=True):
            print(f"{n:4d}  {name}: {', '.join(w[:25])}")
        print(f"Summe: {sum(x[0] for x in liste)} Stellen in {len(liste)} Dateien")
    else:
        print(f"{geaendert} Dateien geändert")


if __name__ == "__main__":
    main()
