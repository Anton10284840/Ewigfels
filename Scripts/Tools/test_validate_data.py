#!/usr/bin/env python3
"""Selbsttest fürs Prüfskript: kaputte Beispieldaten müssen genau die erwarteten Fehler liefern.
Aufruf: python Scripts/Tools/test_validate_data.py"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "Scripts" / "Tools" / "validate_data.py"


def run(root: Path) -> tuple[int, str]:
    p = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout


class ValidatorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "Content/Data/Quests").mkdir(parents=True)
        (self.tmp / "Content/Data/Dialogues").mkdir(parents=True)
        (self.tmp / "Content/Data/World").mkdir(parents=True)
        (self.tmp / "docs").mkdir()
        shutil.copy(ROOT / "Content/Data/World/WorldState.json", self.tmp / "Content/Data/World/")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def quest(self, qid, **fields):
        q = {"id": qid, "type": "side", "duration_min": 30,
             "title": {"de": "T", "en": "T"}, "summary": {"de": "S", "en": "S"},
             "stages": [{"id": "s1", "text": {"de": "x", "en": "x"},
                         "objectives": [{"id": "o1", "kind": "talk", "target": "Edda", "text": {"de": "a", "en": "a"}}]}]}
        q.update(fields)
        (self.tmp / f"Content/Data/Quests/{qid}.json").write_text(json.dumps(q), encoding="utf-8")

    def test_echte_daten_sind_fehlerfrei(self):
        code, out = run(ROOT)
        self.assertEqual(code, 0, out)

    def test_gueltige_quest(self):
        self.quest("Q1")
        code, out = run(self.tmp)
        self.assertEqual(code, 0, out)

    def test_fehlende_uebersetzung(self):
        self.quest("Q1", title={"de": "Nur Deutsch"})
        code, out = run(self.tmp)
        self.assertEqual(code, 1)
        self.assertIn("Übersetzung 'en' fehlt", out)

    def test_tote_verzweigung(self):
        self.quest("Q1", stages=[{"id": "s1", "text": {"de": "x", "en": "x"}, "next": [{"stage": "gibtsnicht"}]}])
        code, out = run(self.tmp)
        self.assertIn("tote Verzweigung: Etappe 'gibtsnicht'", out)

    def test_unbekanntes_flag(self):
        self.quest("Q1", requires=["flag:Tippfeler"])
        code, out = run(self.tmp)
        self.assertIn("Flag 'Tippfeler' steht nicht", out)

    def test_quest_kreis(self):
        self.quest("Q1", requires=["quest:Q2"])
        self.quest("Q2", requires=["quest:Q1"])
        code, out = run(self.tmp)
        self.assertIn("Voraussetzungen im Kreis", out)
        self.assertIn("Quest Q2: unerreichbar", out)

    def test_doppelte_id(self):
        self.quest("Q1")
        (self.tmp / "Content/Data/Quests/sub").mkdir()
        shutil.copy(self.tmp / "Content/Data/Quests/Q1.json", self.tmp / "Content/Data/Quests/sub/Q1.json")
        code, out = run(self.tmp)
        self.assertIn("gibt es doppelt", out)

    def test_dialog_goto_und_event(self):
        self.quest("Q1", dialogues=["D1"])
        (self.tmp / "Content/Data/Dialogues/D1.sud").write_text(
            "===\n[set SpeakerName.Edda \"Edda\"]\n===\nEdda: Hallo {rel.Lio}\n  * Ok\n    [goto fehlt]\n"
            "[event state `rep:Kollegium+5`]\n[event quest.objective `Q1`, `o9`]\n", encoding="utf-8")
        code, out = run(self.tmp)
        self.assertIn("Label ':fehlt' gibt es nicht", out)
        self.assertIn("'o9' gibt es in Quest Q1 nicht", out)
        self.assertNotIn("rep:Kollegium+5", out)

    def test_missions_welt(self):
        self.quest("Q1", stages=[{"id": "s1", "text": {"de": "x", "en": "x"}, "objectives": [
            {"id": "o1", "kind": "reach", "target": "Tor", "marker": "Tor", "text": {"de": "a", "en": "a"}},
            {"id": "o2", "kind": "interact", "target": "Lampe", "count": 2, "text": {"de": "a", "en": "a"}}]}])
        folder = self.tmp / "Content/Data/World/Missionen"
        folder.mkdir()
        lamp = {"id": "L1", "target": "Lampe", "prompt": {"de": "a", "en": "a"}, "spots": [[0, 0, 0]]}
        welt = {"quest": "Q1", "stages": [{"id": "s1", "spawn": [0, 0, 0]}], "zones": [{"target": "Tor", "loc": [1, 2, 3]}],
                "props": [lamp, dict(lamp, id="L2")]}
        (folder / "Q1.json").write_text(json.dumps(welt), encoding="utf-8")
        code, out = run(self.tmp)
        self.assertEqual(code, 0, out)
        welt["props"].pop()
        welt["zones"] = []
        welt["stages"][0]["id"] = "fehlt"
        (folder / "Q1.json").write_text(json.dumps(welt), encoding="utf-8")
        code, out = run(self.tmp)
        self.assertEqual(code, 1)
        self.assertIn("reach 'Tor' braucht 1, in der Welt 0", out)
        self.assertIn("interact 'Lampe' braucht 2, in der Welt 1", out)
        self.assertIn("Wegpunkt 'Tor' gibt es in dieser Etappe nicht", out)
        self.assertIn("Etappe 'fehlt' gibt es in der Quest nicht", out)
        self.assertIn("braucht einen spawn", out)

    def test_kurze_saetze(self):
        self.quest("Q1")
        text = {"de": "Hallo", "en": "Hello"}
        (self.tmp / "Content/Data/World/Laeden.json").write_text(json.dumps({"shops": [], "places": {"L_Dorf": {"people": [
            {"id": "Marta", "name": text, "role": "buerger", "loc": [0, 0, 0]}, {"id": "Stumm", "name": text, "loc": [0, 0, 0]}]}}}), encoding="utf-8")
        gut = [{"id": "a", "kind": "talk", "who": ["buerger"], "where": ["L_Dorf"], "text": text},
               {"id": "b", "kind": "tip", "who": ["Marta"], "where": ["Q1/s1"], "objective": "o1", "text": text}, {"id": "c", "kind": "hero_fight", "text": text}]
        datei = self.tmp / "Content/Data/World/Gerede.json"
        datei.write_text(json.dumps({"lines": gut}), encoding="utf-8")
        code, out = run(self.tmp)
        self.assertEqual(code, 0, out)
        self.assertIn("'Stumm' hat nichts zu sagen", out)
        datei.write_text(json.dumps({"lines": gut + [{"id": "a", "kind": "talk", "who": ["Niemand"], "where": ["Q1/fehlt"], "text": {"de": "x" * 81, "en": "x"}},
                                                     {"id": "d", "kind": "tip", "who": ["Marta"], "where": ["Q1"], "objective": "o9", "text": text}]}), encoding="utf-8")
        code, out = run(self.tmp)
        self.assertEqual(code, 1)
        for text in ("fehlt oder ist doppelt", "who 'Niemand' gibt es nicht", "where 'Q1/fehlt' gibt es nicht", "81 Zeichen", "objective 'o9' gibt es dort nicht"):
            self.assertIn(text, out)

    def test_lehrplan(self):
        text = {"de": "x", "en": "x"}
        ziel = [{"id": "o", "kind": "defeat", "target": "Golem", "text": text}]
        self.quest("Q1", stages=[{"id": "s1", "text": text, "objectives": ziel, "next": [{"stage": "s2"}]}, {"id": "s2", "text": text, "objectives": ziel}])
        for ordner in ("Spells", "Creatures", "World/Missionen"):
            (self.tmp / "Content/Data" / ordner).mkdir(parents=True)
        daten = lambda pfad, inhalt: (self.tmp / "Content/Data" / pfad).write_text(json.dumps(inhalt), encoding="utf-8")
        daten("Spells/a.json", {"spells": [{"id": "stoss", "category": "kraft"}, {"id": "glut", "category": "schaden"}, {"id": "geheim", "unlock": "hidden"}]})
        daten("Creatures/a.json", {"creatures": [{"id": "Golem", "phases": [{"at": 0.5, "summon": {"creature": "Diener", "count": 1}}]}, {"id": "Diener", "ward": "kraft"}]})
        daten("World/Missionen/Q1.json", {"quest": "Q1", "stages": [{"id": "s1", "spawn": [0, 0, 0]}], "enemies": [{"creature": "Golem", "loc": [0, 0, 0]}]})
        stunde = lambda spell, stage: {"spell": spell, "quest": "Q1", "stage": stage, "who": text}
        daten("World/Zauber_Lernen.json", {"lessons": [stunde("stoss", "s1"), stunde("glut", "s2")]})
        code, out = run(self.tmp)
        self.assertEqual(code, 0, out)
        daten("World/Zauber_Lernen.json", {"lessons": [stunde("stoss", "s2"), stunde("stoss", "s9"), stunde("neu", "s1")]})
        code, out = run(self.tmp)
        self.assertEqual(code, 1)
        for text in ("s1: Golem hat Schildfarbe 'kraft'", "wird zweimal gelernt", "Etappe 's9' gibt es in Q1 nicht", "neu: Zauber gibt es nicht", "glut: spielbarer Zauber fehlt im Lehrplan"):
            self.assertIn(text, out)

    def test_tagesablauf(self):
        text = {"de": "x", "en": "x"}
        welt = self.tmp / "Content/Data/World"
        daten = lambda name, inhalt: (welt / name).write_text(json.dumps(inhalt), encoding="utf-8")
        satz = lambda i, wer: {"id": i, "kind": "scene", "scene": "sz", "who": [wer], "where": ["L_Dorf"], "text": text}
        plauder = {"id": "p", "kind": "talk", "who": ["A", "B"], "text": text}
        leute = lambda a, b: daten("Laeden.json", {"shops": [], "places": {"L_Dorf": {"people": [
            {"id": "A", "name": text, "loc": [0, 0, 0], "routine": a}, {"id": "B", "name": text, "loc": [100, 0, 0], **({"routine": b} if b else {})}]}}})
        daten("Taetigkeiten.json", {"activities": [{"id": "Fegen"}]})
        daten("Gerede.json", {"lines": [plauder, satz("s1", "A"), satz("s2", "B")]})
        treffen = {"do": "Fegen", "path": [[0, 0, 0]], "with": "B", "scene": "sz"}
        leute([treffen], [{"do": "Fegen"}])
        code, out = run(self.tmp)
        self.assertEqual(code, 0, out)
        leute([{**treffen, "path": [[900, 0, 0]]}, {"do": "Tanzen", "time": "abends"}, {"do": "Zuhause"}], None)
        daten("Gerede.json", {"lines": [plauder, satz("s1", "A")]})
        code, out = run(self.tmp)
        self.assertEqual(code, 1)
        for text in ("trifft 'B' nicht", "Tätigkeit 'Tanzen' gibt es nicht", "time nur day oder night", "braucht Sätze von A und B", "B: steht nur herum"):
            self.assertIn(text, out)

    def test_spielzeit(self):
        self.quest("Q1", type="main", duration_min=120)
        code, out = run(self.tmp)
        self.assertIn("Hauptmissionen    1 Quests     2.0 Std.", out)


if __name__ == "__main__":
    unittest.main()
