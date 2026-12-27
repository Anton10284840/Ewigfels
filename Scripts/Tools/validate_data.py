#!/usr/bin/env python3
"""
Prüfskript für Quest- und Dialogdaten (Nocturna / Ewigfels).

Prüft alle Quests (Content/Data/Quests/**/*.json) und Dialoge (Content/Data/Dialogues/**/*.sud):
  - fehlende oder doppelte IDs, Pflichtfelder
  - tote Verzweigungen (next zeigt ins Leere, goto auf fehlendes Label, Etappe ohne Ausweg)
  - unerreichbare Etappen und Quests (Voraussetzung existiert nicht oder Kreis)
  - Bedingungen/Effekte: Syntax wie im C++ (EwigfelsWorldStateTypes.cpp) und Schlüssel aus WorldState.json
  - Missions-Welten (Content/Data/World/Missionen/*.json): ist jedes Ziel dort auch erfüllbar?
  - fehlende Übersetzungen (jeder Quest-Text braucht "de" und "en")
und rechnet die geschätzte Gesamtspielzeit aus.

Aufruf (aus dem Projektordner):
  python Scripts/Tools/validate_data.py            # Bericht, Exit-Code 1 bei Fehlern
  python Scripts/Tools/validate_data.py --strict   # Warnungen zählen auch als Fehler
Nur Python-Standardbibliothek, kein pip nötig.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUEST_DIR = ROOT / "Content" / "Data" / "Quests"
DIALOGUE_DIR = ROOT / "Content" / "Data" / "Dialogues"
REGISTRY = ROOT / "Content" / "Data" / "World" / "WorldState.json"
STORY_BIBLE = ROOT / "docs" / "STORY_BIBLE.md"



def set_root(root: Path) -> None:
    global ROOT, QUEST_DIR, DIALOGUE_DIR, REGISTRY, STORY_BIBLE
    ROOT = root
    QUEST_DIR = ROOT / "Content" / "Data" / "Quests"
    DIALOGUE_DIR = ROOT / "Content" / "Data" / "Dialogues"
    REGISTRY = ROOT / "Content" / "Data" / "World" / "WorldState.json"
    STORY_BIBLE = ROOT / "docs" / "STORY_BIBLE.md"


LANGS = ("de", "en")
QUEST_TYPES = {"main", "series", "faction", "side"}
TIERS = {"feind": -100, "misstrauisch": -59, "neutral": -19, "geschaetzt": 20, "geschätzt": 20, "verbuendet": 60, "verbündet": 60}
QUEST_STATES = {"notstarted": 0, "active": 1, "completed": 2, "failed": 3}
FREE_TALK_PREFIXES = ("D_Schule_", "D_Dorf_", "D_Welt_")  # freie Gespräche ohne Quest
TARGET_HOURS = {"main": (45, 50), "series+faction+side": (35, 40)}


# ---------------------------------------------------------------------------
# Bericht

@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, where: str, msg: str) -> None:
        self.errors.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str) -> None:
        self.warnings.append(f"{where}: {msg}")


# ---------------------------------------------------------------------------
# Bedingungen und Effekte (gleiche Regeln wie EwigfelsWorldState::ParseCondition/ParseEffect)

KEY_RE = re.compile(r"[A-Za-z0-9_]+")
COND_OPS = (">=", "<=", "==", "!=", ">", "<", "=")


def split_domain_key(text: str):
    if ":" not in text:
        return None, None, None, "Bereich fehlt (flag:, rel:, rep: oder quest:)"
    prefix, body = text.split(":", 1)
    prefix = prefix.strip().lower()
    if prefix not in ("flag", "rel", "rep", "quest"):
        return None, None, None, f"unbekannter Bereich '{prefix}'"
    body = body.lstrip()
    m = KEY_RE.match(body)
    if not m:
        return None, None, None, "Schlüssel fehlt"
    return prefix, m.group(0), body[m.end():].strip(), None


def parse_int(s: str):
    s = s.strip()
    return int(s) if re.fullmatch(r"[+-]?\d+", s) else None


def parse_condition(text: str):
    """Gibt (domain, key, error) zurück."""
    t = text.strip()
    negated = t.startswith("!")
    if negated:
        t = t[1:]
    domain, key, rest, err = split_domain_key(t)
    if err:
        return None, None, err
    if not rest:
        if domain in ("rel", "rep"):
            return None, None, "Vergleich fehlt (z. B. >=30)"
        return domain, key, None
    if negated:
        return None, None, "'!' nur ohne Vergleich erlaubt"
    op = next((o for o in COND_OPS if rest.startswith(o)), None)
    if not op:
        return None, None, f"unbekannter Vergleich '{rest}'"
    value = rest[len(op):].strip()
    if parse_int(value) is not None:
        return domain, key, None
    if domain == "rep" and value.lower() in TIERS:
        return domain, key, None
    if domain == "quest" and value.lower() in QUEST_STATES:
        return domain, key, None
    return None, None, f"Wert '{value}' ist ungültig"


def parse_effect(text: str):
    domain, key, rest, err = split_domain_key(text.strip())
    if err:
        return None, None, err
    if domain == "quest":
        return None, None, "Quest-Status setzt nur das Questsystem"
    if not rest or rest[0] not in "=+-" or parse_int(rest[1:]) is None:
        return None, None, "Änderung fehlt oder ungültig (=1, +10 oder -5)"
    return domain, key, None


# ---------------------------------------------------------------------------
# Daten laden

def load_registry(report: Report) -> dict:
    try:
        data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        report.error(str(REGISTRY.relative_to(ROOT)), f"nicht lesbar: {exc}")
        return {"flags": {}, "factions": {}, "relationships": {}, "objective_kinds": [], "regions": [], "npcs": []}
    return data


def planned_mission_ids() -> set[str]:
    """Missions-IDs aus der Story-Bibel (dürfen schon referenziert werden, auch wenn noch keine JSON existiert)."""
    if not STORY_BIBLE.exists():
        return set()
    return set(re.findall(r"^\|\s*(M\d{3})\s*\|", STORY_BIBLE.read_text(encoding="utf-8"), re.MULTILINE))


def check_key(report: Report, where: str, domain: str, key: str, registry: dict, quest_ids: set[str], planned: set[str]):
    if domain == "flag" and key not in registry.get("flags", {}):
        report.error(where, f"Flag '{key}' steht nicht in WorldState.json")
    elif domain == "rel" and key not in registry.get("relationships", {}):
        report.error(where, f"Beziehung '{key}' steht nicht in WorldState.json")
    elif domain == "rep" and key not in registry.get("factions", {}):
        report.error(where, f"Fraktion '{key}' steht nicht in WorldState.json")
    elif domain == "quest" and key not in quest_ids:
        if key in planned:
            report.warn(where, f"Quest '{key}' ist geplant, aber noch nicht geschrieben")
        else:
            report.error(where, f"Quest '{key}' gibt es nicht")


def check_loc(report: Report, where: str, value, required: bool = True):
    if value is None:
        if required:
            report.error(where, "Text fehlt")
        return
    if isinstance(value, str):
        report.error(where, "Text ohne Übersetzung (bitte {\"de\": …, \"en\": …})")
        return
    if not isinstance(value, dict):
        report.error(where, "Text muss {\"de\": …, \"en\": …} sein")
        return
    for lang in LANGS:
        if not str(value.get(lang, "")).strip():
            report.error(where, f"Übersetzung '{lang}' fehlt")


# ---------------------------------------------------------------------------
# Quests

def load_quests(report: Report) -> dict[str, tuple[Path, dict]]:
    quests: dict[str, tuple[Path, dict]] = {}
    for path in sorted(QUEST_DIR.rglob("*.json")):
        rel = path.relative_to(ROOT).as_posix()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            report.error(rel, f"kein gültiges JSON: {exc}")
            continue
        qid = data.get("id")
        if not qid:
            report.error(rel, "id fehlt")
            continue
        if qid != path.stem:
            report.warn(rel, f"Dateiname sollte {qid}.json sein")
        if qid in quests:
            report.error(rel, f"Quest-ID '{qid}' gibt es doppelt (auch in {quests[qid][0].relative_to(ROOT).as_posix()})")
            continue
        quests[qid] = (path, data)
    return quests


def check_quest(report: Report, qid: str, path: Path, q: dict, registry: dict, quest_ids: set[str],
                planned: set[str], dialogue_names: set[str]):
    rel = path.relative_to(ROOT).as_posix()
    kinds = set(registry.get("objective_kinds", []))

    if q.get("type") not in QUEST_TYPES:
        report.error(rel, f"type '{q.get('type')}' unbekannt ({', '.join(sorted(QUEST_TYPES))})")
    if not isinstance(q.get("duration_min"), int) or q["duration_min"] <= 0:
        report.error(rel, "duration_min (Minuten, > 0) fehlt")
    check_loc(report, f"{rel}: title", q.get("title"))
    check_loc(report, f"{rel}: summary", q.get("summary"))
    if q.get("region") and q["region"] not in registry.get("regions", []):
        report.warn(rel, f"Region '{q['region']}' steht nicht in WorldState.json")
    if q.get("giver") and q["giver"] not in registry.get("npcs", []):
        report.warn(rel, f"Auftraggeber '{q['giver']}' steht nicht in WorldState.json (npcs)")

    def conditions(items, where):
        for text in items or []:
            domain, key, err = parse_condition(text)
            if err:
                report.error(where, f"'{text}': {err}")
            else:
                check_key(report, where, domain, key, registry, quest_ids, planned)

    def effects(items, where):
        for text in items or []:
            domain, key, err = parse_effect(text)
            if err:
                report.error(where, f"'{text}': {err}")
            else:
                check_key(report, where, domain, key, registry, quest_ids, planned)

    conditions(q.get("requires"), f"{rel}: requires")
    for d in q.get("dialogues", []) or []:
        if d not in dialogue_names:
            report.error(f"{rel}: dialogues", f"Dialog '{d}' (.sud) gibt es nicht")

    stages = q.get("stages") or []
    if not stages:
        report.error(rel, "keine Etappen (stages)")
        return
    stage_ids = [s.get("id") for s in stages]
    for sid in {s for s in stage_ids if stage_ids.count(s) > 1}:
        report.error(rel, f"Etappen-ID '{sid}' doppelt")
    stage_set = set(filter(None, stage_ids))
    start = q.get("start_stage") or stage_ids[0]
    if start not in stage_set:
        report.error(rel, f"start_stage '{start}' gibt es nicht")

    graph: dict[str, list[str]] = defaultdict(list)
    can_end = set()
    for i, stage in enumerate(stages):
        sid = stage.get("id") or f"#{i}"
        where = f"{rel}: {sid}"
        if not stage.get("id"):
            report.error(where, "Etappe ohne id")
        check_loc(report, f"{where}.text", stage.get("text"))
        obj_ids = []
        for j, obj in enumerate(stage.get("objectives") or []):
            ow = f"{where}.objectives[{obj.get('id') or j}]"
            if not obj.get("id"):
                report.error(ow, "Ziel ohne id")
            obj_ids.append(obj.get("id"))
            check_loc(report, f"{ow}.text", obj.get("text"))
            kind = obj.get("kind")
            if kind not in kinds:
                report.error(ow, f"kind '{kind}' unbekannt ({', '.join(sorted(kinds))})")
            if not obj.get("target"):
                report.error(ow, "target fehlt")
            if kind == "condition" and obj.get("target"):
                conditions([obj["target"]], ow)
            if kind == "dialogue" and obj.get("target") and obj["target"] not in dialogue_names:
                report.error(ow, f"Dialog '{obj['target']}' (.sud) gibt es nicht")
            if "count" in obj and (not isinstance(obj["count"], int) or obj["count"] < 1):
                report.error(ow, "count muss eine Zahl ≥ 1 sein")
            if obj.get("gold") and not obj.get("optional"):
                report.error(ow, "gold gibt es nur für freiwillige Ziele (sonst rewards der Quest)")
        for oid in {o for o in obj_ids if o and obj_ids.count(o) > 1}:
            report.error(where, f"Ziel-ID '{oid}' doppelt")
        if stage.get("objectives") and all(o.get("optional") for o in stage["objectives"]):
            report.warn(where, "nur optionale Ziele: Etappe ist sofort fertig")
        effects(stage.get("on_complete"), f"{where}.on_complete")

        nexts = stage.get("next") or []
        if not nexts:
            can_end.add(sid)  # ohne next: Quest endet erfolgreich
        has_fallback = False
        for k, n in enumerate(nexts):
            nw = f"{where}.next[{k}]"
            conditions(n.get("if"), nw)
            has_stage, has_end = bool(n.get("stage")), bool(n.get("end"))
            if has_stage == has_end:
                report.error(nw, "braucht genau eins von 'stage' oder 'end'")
            if has_stage:
                if n["stage"] not in stage_set:
                    report.error(nw, f"tote Verzweigung: Etappe '{n['stage']}' gibt es nicht")
                graph[sid].append(n["stage"])
            if has_end:
                if n["end"] not in ("completed", "failed"):
                    report.error(nw, "end nur 'completed' oder 'failed'")
                can_end.add(sid)
            if not n.get("if"):
                has_fallback = True
                if k < len(nexts) - 1:
                    report.warn(nw, "Regel ohne Bedingung vor weiteren Regeln: die folgenden werden nie benutzt")
        if nexts and not has_fallback:
            report.warn(where, "alle 'next'-Regeln haben Bedingungen: passt keine, bleibt die Quest stehen. Absicht?")

    # Erreichbarkeit und Ausweg
    seen, todo = set(), [start]
    while todo:
        s = todo.pop()
        if s in seen or s not in stage_set:
            continue
        seen.add(s)
        todo.extend(graph[s])
    for sid in stage_set - seen:
        report.warn(rel, f"Etappe '{sid}' ist vom Start aus nicht erreichbar")
    # Von welchen Etappen aus kommt man zu einem Ende?
    reaches_end = set(can_end)
    changed = True
    while changed:
        changed = False
        for s, targets in graph.items():
            if s not in reaches_end and any(t in reaches_end for t in targets):
                reaches_end.add(s)
                changed = True
    for sid in seen - reaches_end:
        report.error(rel, f"tote Verzweigung: von Etappe '{sid}' führt kein Weg zum Ende der Quest")

    rewards = q.get("rewards") or {}
    effects(rewards.get("effects"), f"{rel}: rewards.effects")


def check_quest_reachability(report: Report, quests: dict[str, tuple[Path, dict]], planned: set[str]):
    """Quest ist unerreichbar, wenn eine quest:-Voraussetzung fehlt (und nicht geplant ist) oder im Kreis hängt."""
    deps: dict[str, set[str]] = {}
    for qid, (_, q) in quests.items():
        d = set()
        for text in q.get("requires") or []:
            domain, key, err = parse_condition(text)
            if not err and domain == "quest" and not text.strip().startswith("!"):
                d.add(key)
        deps[qid] = d

    state: dict[str, int] = {}  # 0 = in Arbeit, 1 = erreichbar, 2 = unerreichbar

    def visit(qid: str, stack: list[str]) -> bool:
        if qid not in quests:
            return qid in planned  # geplante Quests gelten vorerst als erreichbar
        if state.get(qid) == 0:
            report.error(f"Quest {qid}", f"Voraussetzungen im Kreis: {' -> '.join(stack + [qid])}")
            state[qid] = 2
            return False
        if qid in state:
            return state[qid] == 1
        state[qid] = 0
        ok = all(visit(d, stack + [qid]) for d in deps[qid])
        state[qid] = 1 if ok else 2
        return ok

    for qid in sorted(quests):
        if not visit(qid, []):
            report.error(f"Quest {qid}", "unerreichbar (Voraussetzung fehlt oder hängt im Kreis)")


# ---------------------------------------------------------------------------
# Missions-Welten (Content/Data/World/Missionen, docs/QUEST_FORMAT.md §7)

SHAPES = {"cube", "sphere", "cylinder", "cone"}
PROP_KINDS = {"moth", "lantern", "runes", "item", "runner", "rift"}


def is_vec(v) -> bool:
    return isinstance(v, list) and len(v) == 3 and all(isinstance(n, (int, float)) for n in v)


def solvable(props: list[dict]) -> bool:
    """Verbund mit links: Lässt sich der Startzustand auflösen, bis alles brennt? (Breitensuche über alle Zustände)"""
    ids = [p.get("id") for p in props]
    flips = [{i} | {ids.index(l) for l in p.get("links", []) if l in ids} for i, p in enumerate(props)]
    start = frozenset(i for i, p in enumerate(props) if p.get("lit"))
    seen, todo = {start}, [start]
    while todo:
        state = todo.pop()
        if len(state) == len(props):
            return True
        for flip in flips:
            new = state ^ flip
            if new not in seen:
                seen.add(new)
                todo.append(new)
    return False


def check_mission(report: Report, path: Path, quests: dict[str, tuple[Path, dict]], registry: dict, planned: set[str]):
    """Jedes Pflichtziel der Quest muss in seiner Etappe auch in der Welt erfüllbar sein."""
    rel = path.relative_to(ROOT).as_posix()
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        report.error(rel, f"kein gültiges JSON: {e}")
        return
    if m.get("quest") not in quests:
        report.error(rel, f"Quest '{m.get('quest')}' gibt es nicht")
        return
    quest = quests[m["quest"]][1]
    stage_ids = [s.get("id") for s in quest.get("stages", [])]
    world = {s.get("id"): s for s in m.get("stages", [])}
    for sid in world:
        if sid not in stage_ids:
            report.error(f"{rel}: stages", f"Etappe '{sid}' gibt es in der Quest nicht")
    if stage_ids and not is_vec(world.get(stage_ids[0], {}).get("spawn")):
        report.error(f"{rel}: stages", f"erste Etappe '{stage_ids[0]}' braucht einen spawn")
    for s in m.get("stages", []):
        if s.get("say"):
            check_loc(report, f"{rel}: {s.get('id')}.say", s["say"])

    puzzles = {p.get("id"): p for p in m.get("puzzles", [])}
    for pid, puzzle in puzzles.items():
        where, members = f"{rel}: puzzles[{pid}]", [p for p in m.get("props", []) if p.get("puzzle") == pid]
        for text in ("fail", "solved", "hint"):
            if puzzle.get(text):
                check_loc(report, f"{where}.{text}", puzzle[text])
        if len(members) < 2:
            report.error(where, "braucht mindestens zwei Dinge mit diesem puzzle")
        if puzzle.get("seconds") and not puzzle.get("fail"):
            report.error(where, "mit seconds gehört ein Text fail dazu")
        ids = [p.get("id") for p in members]
        for p in members:
            for link in p.get("links", []):
                if link not in ids:
                    report.error(where, f"{p.get('id')}: links '{link}' gehört nicht zum Verbund")
        if any(p.get("links") for p in members) and not solvable(members):
            report.error(where, "ist mit diesen links und lit nicht lösbar")
        if members and all(p.get("lit") for p in members):
            report.error(where, "brennt schon am Anfang komplett")
    for p in m.get("props", []):
        if p.get("puzzle") and p["puzzle"] not in puzzles:
            report.error(f"{rel}: props[{p.get('id')}]", f"Verbund '{p['puzzle']}' gibt es nicht")

    creatures = set()
    for f in (ROOT / "Content" / "Data" / "Creatures").glob("*.json"):
        data = json.loads(f.read_text(encoding="utf-8"))
        creatures |= {c.get("id") for c in (data.get("creatures") or [] if isinstance(data, dict) else [])}

    for key, pos in (("scenery", "loc"), ("lights", "loc"), ("npcs", "loc"), ("zones", "loc"), ("enemies", "loc"), ("props", None)):
        for i, item in enumerate(m.get(key, [])):
            where = f"{rel}: {key}[{item.get('id') or item.get('target') or i}]"
            if pos and not is_vec(item.get(pos)):
                report.error(where, "loc [x, y, z] fehlt")
            for sid in item.get("stages", []):
                if sid not in stage_ids:
                    report.error(where, f"Etappe '{sid}' gibt es in der Quest nicht")
            if cond := item.get("if"):
                domain, sep, name = cond.partition(":")
                name = re.split(r"[<>=!]", name)[0]
                if not sep or domain not in ("flag", "rel", "rep"):
                    report.error(where, f"if '{cond}': Bereich fehlt (flag:, rel: oder rep:)")
                else:
                    check_key(report, where, domain, name, registry, set(quests), planned)
            if key == "scenery" and item.get("circle") and not is_vec(item["circle"]):
                report.error(where, "circle braucht [Radius x, Radius y, Sekunden]")
            if key == "scenery" and not item.get("mesh") and item.get("shape", "cube") not in SHAPES:
                report.error(where, f"Form '{item.get('shape')}' unbekannt ({', '.join(sorted(SHAPES))})")
            if key == "npcs":
                check_loc(report, f"{where}.name", item.get("name"))
                if item.get("dialogue") and item["dialogue"] not in (quest.get("dialogues") or []):
                    report.error(where, f"Dialog '{item['dialogue']}' steht nicht in der Quest")
            if key == "props":
                check_loc(report, f"{where}.prompt", item.get("prompt"))
                for text in item.get("says", []):
                    check_loc(report, f"{where}.says", text)
                if not item.get("spots") or not all(is_vec(v) for v in item["spots"]):
                    report.error(where, "spots [[x, y, z], …] fehlt")
                kind = item.get("kind", "lantern")
                if kind not in PROP_KINDS:
                    report.error(where, f"Art '{kind}' unbekannt ({', '.join(sorted(PROP_KINDS))})")
                if kind == "rift" and not item.get("spell"):
                    report.error(where, "rift braucht spell")
                if kind == "runner" and (len(item.get("spots") or []) < 2 or not is_vec(item.get("home"))):
                    report.error(where, "runner braucht mindestens zwei spots und home")
                if kind in ("runner", "item") and not item.get("mesh"):
                    report.error(where, f"{kind} braucht ein mesh")
            if key == "enemies" and item.get("ward") not in (None, "kraft", "kontrolle", "schaden"):
                report.error(where, f"ward '{item['ward']}' unbekannt (kraft, kontrolle, schaden)")
            if key == "enemies" and creatures and item.get("creature") not in creatures:
                report.error(where, f"Gegner '{item.get('creature')}' gibt es nicht")
    for text in m.get("reward_lines", []):
        check_loc(report, f"{rel}: reward_lines", text)

    def present(key: str, sid: str) -> list[dict]:
        return [x for x in m.get(key, []) if not x.get("stages") or sid in x["stages"]]

    for stage in quest.get("stages", []):
        sid = stage.get("id")
        waves = {e.get("wave", 0) for e in present("enemies", sid)}
        if waves and waves != set(range(max(waves) + 1)):
            report.error(f"{rel}: {sid}", f"Wellen haben Lücken: {sorted(waves)}")
        markers = {f"NPC_{n.get('id')}" for n in present("npcs", sid)} | {p.get("marker") for p in present("props", sid)} \
            | {z.get("target") for z in present("zones", sid)}
        for obj in stage.get("objectives", []):
            where = f"{rel}: {sid}.{obj.get('id')}"
            kind, target, count = obj.get("kind"), obj.get("target"), obj.get("count", 1)
            if kind == "dialogue":
                found = sum(n.get("dialogue") == target for n in present("npcs", sid))
                count = 1
            elif kind == "reach":
                found = sum(z.get("target") == target for z in present("zones", sid))
            elif kind == "defeat":
                hits = [e for e in present("enemies", sid) if e.get("creature") == target]
                found = count if any(e.get("until") == obj.get("id") for e in hits) else len(hits)   # Nachschub läuft bis zum Ziel
            elif kind == "condition" or (kind == "custom" and target in ("Tutorial_Movement", "Reinklang_Erfolg")):
                continue
            else:
                found = sum(p.get("report", "interact") == kind and p.get("target") == target for p in present("props", sid) if not p.get("puzzle"))
                found += sum(p.get("report", "interact") == kind and p.get("target") == target for i, p in puzzles.items() if any(x.get("puzzle") == i for x in present("props", sid)))
            if found < count:
                report.error(where, f"in dieser Etappe nicht erfüllbar: {kind} '{target}' braucht {count}, in der Welt {found}")
            if obj.get("marker") and obj["marker"] not in markers:
                report.error(where, f"Wegpunkt '{obj['marker']}' gibt es in dieser Etappe nicht")
        goals = [o.get("id") for o in stage.get("objectives", [])]
        for key in ("npcs", "props", "zones", "enemies"):
            for n in present(key, sid):
                for field in ("after", "until"):
                    if n.get(field) and n[field] not in goals:
                        report.error(f"{rel}: {key}[{n.get('id') or n.get('target') or n.get('creature')}]", f"{field} '{n[field]}' ist kein Ziel von {sid}")


# ---------------------------------------------------------------------------
# Lehrplan der Zauber (Content/Data/World/Zauber_Lernen.json, docs/QUEST_FORMAT.md §10)

def load_entries(folder: str, key: str) -> dict[str, dict]:
    entries = {}
    for f in sorted((ROOT / "Content" / "Data" / folder).glob("*.json")):
        for e in json.loads(f.read_text(encoding="utf-8-sig")).get(key, []):
            entries[e.get("id")] = e
    return entries


def wards_of(creature: str, creatures: dict, seen: frozenset = frozenset()) -> set[str]:
    """Alle Schildfarben eines Gegners, auch die seiner Phasen und der Helfer, die er ruft."""
    c = creatures.get(creature)
    if not c or creature in seen:
        return set()
    wards = {c.get("ward")}
    for part in [c, *c.get("phases", [])]:
        wards.add(part.get("ward"))
        if isinstance(part.get("summon"), dict):
            wards |= wards_of(part["summon"].get("creature"), creatures, seen | {creature})
    return wards - {None}


def check_lessons(report: Report, quests: dict, planned: set[str]) -> int:
    """Jeder spielbare Zauber wird genau einmal gelernt, und kein Gegner verlangt eine Farbe, die noch keiner kann."""
    path = ROOT / "Content" / "Data" / "World" / "Zauber_Lernen.json"
    if not path.exists():
        return 0
    rel = path.relative_to(ROOT).as_posix()
    lessons = json.loads(path.read_text(encoding="utf-8")).get("lessons", [])
    spells, creatures = load_entries("Spells", "spells"), load_entries("Creatures", "creatures")
    stage_ids = {qid: [s.get("id") for s in q.get("stages", [])] for qid, (_, q) in quests.items()}
    seen = set()
    for lesson in lessons:
        spell, quest, stage = lesson.get("spell"), lesson.get("quest"), lesson.get("stage")
        where = f"{rel}: {spell}"
        if spell not in spells:
            report.error(where, "Zauber gibt es nicht")
        if spell in seen:
            report.error(where, "wird zweimal gelernt")
        seen.add(spell)
        if quest not in quests and quest not in planned:
            report.error(where, f"Quest '{quest}' gibt es nicht")
        if stage and quest in quests and stage not in stage_ids[quest]:
            report.error(where, f"Etappe '{stage}' gibt es in {quest} nicht")
        check_loc(report, f"{where}.who", lesson.get("who"))
    for sid, s in spells.items():
        if sid not in seen and s.get("unlock") != "hidden" and s.get("kind") != "gegner":
            report.error(f"{rel}: {sid}", "spielbarer Zauber fehlt im Lehrplan")

    def colours(quest: str, stage: str) -> set[str]:
        order = stage_ids[quest]
        known = [x for x in lessons if x.get("quest", "") < quest
                 or (x.get("quest") == quest and x.get("stage") in order and order.index(x["stage"]) <= order.index(stage))]
        return {spells.get(x.get("spell"), {}).get("category") for x in known}

    for f in sorted((ROOT / "Content" / "Data" / "World" / "Missionen").glob("*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        quest = m.get("quest")
        for e in m.get("enemies", []):
            wards = wards_of(e.get("creature"), creatures) | ({e["ward"]} if e.get("ward") else set())
            for stage in e.get("stages") or stage_ids.get(quest, []):
                if stage in stage_ids.get(quest, []) and "alle" not in (known := colours(quest, stage)):
                    for ward in sorted(wards - known):
                        report.error(f"{f.relative_to(ROOT).as_posix()}: {stage}", f"{e.get('creature')} hat Schildfarbe '{ward}', dafür kennt man hier noch keinen Zauber")
    return len(lessons)


# ---------------------------------------------------------------------------
# Tagesabläufe (routine in Laeden.json und Missionen, docs/QUEST_FORMAT.md §11)

def check_routines(report: Report) -> int:
    """Jeder Mensch hat etwas zu tun, Treffen klappen von beiden Seiten, Gespräche haben ihre Sätze."""
    world = ROOT / "Content" / "Data" / "World"
    path = world / "Taetigkeiten.json"
    if not path.exists():
        return 0
    activities = {a.get("id") for a in json.loads(path.read_text(encoding="utf-8")).get("activities", [])} | {"Zuhause"}
    chatter = json.loads((world / "Gerede.json").read_text(encoding="utf-8")).get("lines", []) if (world / "Gerede.json").exists() else []
    scenes = {}
    for line in chatter:
        if line.get("scene"):
            scenes.setdefault(line["scene"], set()).update(line.get("who") or [])
    groups = [(f"Laeden.json {name}", place.get("people", [])) for name, place in (json.loads((world / "Laeden.json").read_text(encoding="utf-8")).get("places", {}) if (world / "Laeden.json").exists() else {}).items()]
    groups += [(f.name, json.loads(f.read_text(encoding="utf-8")).get("npcs", [])) for f in sorted((world / "Missionen").glob("*.json"))]
    count, used = 0, set()
    for name, people in groups:
        ids = {p.get("id") for p in people}
        for p in people:
            where = f"{name}: {p.get('id')}"
            tasks = p.get("routine") or []
            count += len(tasks)
            if not tasks and not p.get("dialogue") and not p.get("mesh"):
                report.warn(where, "steht nur herum (routine fehlt)")
            if tasks and all(t.get("time") for t in tasks) and len({t["time"] for t in tasks}) < 2:
                report.error(where, "hat nur am Tag oder nur in der Nacht etwas zu tun")
            for t in tasks:
                if t.get("do") not in activities:
                    report.error(where, f"Tätigkeit '{t.get('do')}' gibt es nicht")
                if any(not is_vec(v) for v in t.get("path") or []):
                    report.error(where, "path braucht [x, y, z]")
                if t.get("time") not in (None, "day", "night") or (t.get("do") == "Zuhause" and not t.get("time")):
                    report.error(where, "time nur day oder night, Zuhause braucht es immer")
                low, high = t.get("seconds") or (8, 14)
                if not 0 <= low <= high:
                    report.error(where, f"seconds {t.get('seconds')} passt nicht")
                partner = t.get("with")
                if partner and partner not in ids:
                    report.error(where, f"with '{partner}' gibt es hier nicht")
                if t.get("scene"):
                    used.add(t["scene"])
                    if scenes.get(t["scene"]) != {p.get("id"), partner}:
                        report.error(where, f"Gespräch '{t['scene']}' braucht Sätze von {p.get('id')} und {partner}")
                if partner and t.get("path"):   # treffen sie sich auch?
                    other = next((x for x in people if x.get("id") == partner), {})
                    spots = [x["path"][-1] for x in other.get("routine") or [] if x.get("path") and x.get("with") == p.get("id")] or ([other["loc"]] if other.get("loc") else [])
                    if not any(((a[0] - t["path"][-1][0]) ** 2 + (a[1] - t["path"][-1][1]) ** 2) ** 0.5 < 350 for a in spots):
                        report.error(where, f"trifft '{partner}' nicht: Plätze liegen weiter als 350 cm auseinander")
    for scene in sorted(set(scenes) - used):
        report.error("Gerede.json", f"Gespräch '{scene}' nutzt niemand")
    return count


# ---------------------------------------------------------------------------
# Kurze Sätze (Content/Data/World/Gerede.json, docs/QUEST_FORMAT.md §9)

CHATTER_KINDS = {"tip", "talk", "bump", "shop", "scene"}
HERO_KINDS = {"hero_greet", "hero_stage", "hero_done", "hero_fight", "hero_kill", "hero_won", "hero_low", "hero_rift", "hero_fizzle"}
CHATTER_MAX = 80   # eine Zeile am unteren Bildrand


def check_chatter(report: Report, quests: dict) -> int:
    path = ROOT / "Content" / "Data" / "World" / "Gerede.json"
    if not path.exists():
        return 0
    rel = path.relative_to(ROOT).as_posix()
    try:
        lines = json.loads(path.read_text(encoding="utf-8")).get("lines") or []
    except json.JSONDecodeError as e:
        report.error(rel, f"kein gültiges JSON: {e}")
        return 0
    people, maps, seen = set(), set(), set()   # people: (id, Rolle)
    places = ROOT / "Content" / "Data" / "World" / "Laeden.json"
    if places.exists():
        for name, place in json.loads(places.read_text(encoding="utf-8")).get("places", {}).items():
            maps.add(name)
            people |= {(p.get("id"), p.get("role") or "") for p in place.get("people", [])}
    for f in (ROOT / "Content" / "Data" / "World" / "Missionen").glob("*.json"):
        people |= {(n.get("id"), n.get("role") or "") for n in json.loads(f.read_text(encoding="utf-8")).get("npcs", [])}
    known = {name for person in people for name in person if name}
    said = set()
    for i, z in enumerate(lines):
        where = f"{rel}: {z.get('id') or i}"
        kind = z.get("kind")
        if not z.get("id") or z["id"] in seen:
            report.error(where, "id fehlt oder ist doppelt")
        seen.add(z.get("id"))
        if kind not in CHATTER_KINDS | HERO_KINDS:
            report.error(where, f"kind '{kind}' unbekannt")
        if kind in CHATTER_KINDS and not z.get("who"):
            report.error(where, "who fehlt")
        if kind in HERO_KINDS and z.get("who"):
            report.error(where, "die Spielfigur braucht kein who")
        if (kind == "scene") != bool(z.get("scene")) or (kind == "scene" and len(z.get("who") or []) != 1):
            report.error(where, "kind scene braucht scene und genau eine Person in who")
        if kind != "scene":
            said |= set(z.get("who") or [])
        for who in z.get("who") or []:
            if who not in known:
                report.error(where, f"who '{who}' gibt es nicht")
        for field in ("text", "hero"):
            if field == "text" or z.get(field):
                check_loc(report, f"{where}.{field}", z.get(field))
                for lang, text in (z.get(field) or {}).items():
                    if len(text) > CHATTER_MAX:
                        report.error(where, f"{field}.{lang} hat {len(text)} Zeichen, höchstens {CHATTER_MAX}")
        if z.get("time") not in (None, "day", "night"):
            report.error(where, "time nur day oder night")
        goals = set()
        for place in z.get("where") or []:
            quest, _, stage = place.partition("/")
            if place in maps:
                continue
            stages = {s.get("id"): s for s in quests[quest][1].get("stages", [])} if quest in quests else None
            if stages is None or (stage and stage not in stages):
                report.error(where, f"where '{place}' gibt es nicht (Karte, Mission oder Mission/Etappe)")
                continue
            goals |= {o.get("id") for s in ([stages[stage]] if stage else stages.values()) for o in s.get("objectives", [])}
        if z.get("objective") and z["objective"] not in goals:
            report.error(where, f"objective '{z['objective']}' gibt es dort nicht")
        if kind == "hero_done" and not z.get("objective"):
            report.error(where, "hero_done braucht objective")
    for who, role in sorted(people):
        if lines and who not in said and role not in said:
            report.warn(rel, f"'{who}' hat nichts zu sagen")
    return len(lines)


# ---------------------------------------------------------------------------
# Dialoge (.sud)

SUD_VAR_RE = re.compile(r"\{([\w.]+)\}")
SUD_SET_RE = re.compile(r"^\[set\s+([\w.]+)\s*=?\s*(.*)\]$")
SUD_EVENT_RE = re.compile(r"^\[event\s+([\w.]+)\s*(.*)\]$")
SUD_GOTO_RE = re.compile(r"^\[(?:goto|gosub)\s+(\w+)\]$")
SUD_LABEL_RE = re.compile(r"^:(\w+)$")
SUD_SPEAKER_RE = re.compile(r"^(\w+):\s")
KNOWN_EVENTS = {"state", "quest.start", "quest.report", "quest.objective", "quest.stage", "quest.fail", "emotion", "camera"}


def sud_args(text: str) -> list[str]:
    args = []
    for raw in [a.strip() for a in text.split(",")] if text.strip() else []:
        m = re.fullmatch(r"`([^`]*)`|\"((?:[^\"\\]|\\.)*)\"", raw)
        args.append(m.group(1) if m and m.group(1) is not None else (m.group(2) if m else raw))
    return args


def check_dialogue(report: Report, path: Path, registry: dict, quests: dict, planned: set[str]):
    rel = path.relative_to(ROOT).as_posix()
    quest_ids = set(quests)
    labels, gotos, speakers, named = set(), [], set(), set()
    in_header = False
    for no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        where = f"{rel}:{no}"
        if not line or (line.startswith("#") and not line.startswith(("#=", "#+"))):
            continue
        if line == "===":
            in_header = not in_header
            continue

        for var in SUD_VAR_RE.findall(line):
            if "." in var and var.split(".", 1)[0] in ("flag", "rel", "rep", "quest"):
                check_key(report, where, var.split(".", 1)[0], var.split(".", 1)[1], registry, quest_ids, planned)

        if m := SUD_SET_RE.match(line):
            name = m.group(1)
            if name.startswith("SpeakerName."):
                named.add(name.split(".", 1)[1])
            elif name.split(".", 1)[0] in ("flag", "rel", "rep"):
                check_key(report, where, name.split(".", 1)[0], name.split(".", 1)[1], registry, quest_ids, planned)
            elif name.startswith("quest."):
                report.error(where, "quest.* ist nur lesbar, Quests über [event quest.*] steuern")
            continue
        if in_header:
            report.error(where, "im Kopf (===) sind nur [set …]-Zeilen erlaubt")
            continue
        if m := SUD_EVENT_RE.match(line):
            event, args = m.group(1), sud_args(m.group(2))
            if event not in KNOWN_EVENTS:
                report.warn(where, f"Event '{event}' kennt die Dialogbrücke nicht (geht nur an OnCue)")
            if event == "state":
                for a in args:
                    domain, key, err = parse_effect(a)
                    if err:
                        report.error(where, f"'{a}': {err}")
                    else:
                        check_key(report, where, domain, key, registry, quest_ids, planned)
            elif event.startswith("quest.") and event != "quest.report":
                qid = args[0] if args else ""
                if qid not in quest_ids:
                    report.error(where, f"Quest '{qid}' gibt es nicht")
                elif event in ("quest.objective", "quest.stage") and len(args) >= 2:
                    q = quests[qid][1]
                    if event == "quest.stage":
                        valid = {s.get("id") for s in q.get("stages", [])}
                    else:
                        valid = {o.get("id") for s in q.get("stages", []) for o in s.get("objectives", [])}
                    if args[1] not in valid:
                        report.error(where, f"'{args[1]}' gibt es in Quest {qid} nicht")
            elif event == "quest.report" and len(args) < 2:
                report.error(where, "quest.report braucht `kind`, `target`")
            continue
        if m := SUD_GOTO_RE.match(line):
            gotos.append((m.group(1), where))
            continue
        if m := SUD_LABEL_RE.match(line):
            labels.add(m.group(1))
            continue
        if m := SUD_SPEAKER_RE.match(line):
            speakers.add(m.group(1))

    for label, where in gotos:
        if label != "end" and label not in labels:
            report.error(where, f"tote Verzweigung: Label ':{label}' gibt es nicht")
    for label in labels - {g for g, _ in gotos}:
        report.warn(rel, f"Label ':{label}' wird nie angesprungen")
    for speaker in sorted(speakers - named):
        report.warn(rel, f"Sprecher '{speaker}' hat keinen Anzeigenamen ([set SpeakerName.{speaker} \"…\"] im Kopf)")


# ---------------------------------------------------------------------------
# Spielzeit

def check_items(report: Report, quests: dict) -> int:
    """Gegenstände und Läden: jede Belohnung und jede Ware muss es geben, Texte zweisprachig."""
    data = ROOT / "Content" / "Data"
    path, shops_path = data / "Items" / "Gegenstaende.json", data / "World" / "Laeden.json"
    if not path.exists():
        return 0  # Testordner ohne Gegenstände
    items: dict[str, dict] = {}
    kinds = {"essen", "kleidung", "ring", "siegel", "rezept", "kodex", "reise", "tier", "andenken"}
    for item in json.loads(path.read_text(encoding="utf-8"))["items"]:
        where = f"Gegenstaende.json: {item.get('id')}"
        if item.get("id") in items:
            report.error(where, "id doppelt")
        items[item.get("id")] = item
        check_loc(report, where, item.get("name"))
        check_loc(report, where, item.get("text"))
        if item.get("kind") not in kinds:
            report.error(where, f"unbekannte Art '{item.get('kind')}'")
    for qid, (_, q) in sorted(quests.items()):
        for item in (q.get("rewards") or {}).get("items", []) or []:
            if item not in items:
                report.error(qid, f"Belohnung '{item}' steht nicht in Gegenstaende.json")
    if not shops_path.exists():
        return len(items)
    shops = json.loads(shops_path.read_text(encoding="utf-8"))
    looks = json.loads((data / "Appearance" / "Shops.json").read_text(encoding="utf-8"))["shops"]
    known = {s["id"] for s in shops["shops"]} | {s["id"] for s in looks}
    for shop in shops["shops"]:
        for item in shop["wares"]:
            if items.get(item, {}).get("price", 0) <= 0:
                report.error(f"Laeden.json: {shop['id']}", f"Ware '{item}' fehlt oder hat keinen Preis")
    for name, place in shops["places"].items():
        for stop in place.get("stops", []):
            check_loc(report, f"Laeden.json: {name}", stop.get("name"))
        for sign in place.get("signs", []):
            if sign["to"] not in shops["places"]:
                report.error(f"Laeden.json: {name}", f"Wegweiser zu unbekannter Karte '{sign['to']}'")
        for entry in place.get("people", []) + place.get("mirrors", []):
            if entry.get("shop") not in known and not (entry.get("name") and "shop" not in entry):   # Bewohner ohne Laden
                report.error(f"Laeden.json: {name}", f"unbekannter Laden '{entry.get('shop')}'")
    return len(items)


def playtime(quests: dict) -> str:
    minutes = defaultdict(int)
    count = defaultdict(int)
    for _, q in quests.values():
        t = q.get("type", "?")
        minutes[t] += q.get("duration_min", 0) or 0
        count[t] += 1
    names = {"main": "Hauptmissionen", "series": "Questreihen", "faction": "Fraktionen", "side": "Nebenquests"}
    lines = ["Geschätzte Spielzeit (umgesetzte Quests):"]
    for t in ("main", "series", "faction", "side"):
        lines.append(f"  {names[t]:<15} {count[t]:>3} Quests  {minutes[t] / 60:6.1f} Std.")
    total = sum(minutes.values()) / 60
    lines.append(f"  {'Gesamt':<15} {sum(count.values()):>3} Quests  {total:6.1f} Std.   (alles Geschriebene, auch für die Erweiterung)")
    plan_path = ROOT / "Scripts" / "Tools" / "umfang.json"
    if plan_path.exists():
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        main, extra = (sum(q["min"] for q in plan[k]) / 60 for k in ("main", "side"))
        lines.append(f"  Plan (docs/UMFANG.md): {len(plan['main'])} Hauptmissionen {main:.1f} + {len(plan['side'])} Nebenmissionen {extra:.1f} = {main + extra:.1f} Std. (Ziel: 25–30)")
    return "\n".join(lines)


# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--strict", action="store_true", help="Warnungen als Fehler werten")
    parser.add_argument("--quiet", action="store_true", help="nur Zusammenfassung")
    parser.add_argument("--root", type=Path, help="anderer Projektordner (für Tests)")
    args = parser.parse_args()
    if args.root:
        set_root(args.root.resolve())

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Umlaute in der Windows-Konsole

    report = Report()
    registry = load_registry(report)
    planned = planned_mission_ids()
    quests = load_quests(report)
    dialogues = sorted(DIALOGUE_DIR.rglob("*.sud"))
    dialogue_names = {p.stem for p in dialogues}

    for qid, (path, q) in sorted(quests.items()):
        check_quest(report, qid, path, q, registry, set(quests), planned, dialogue_names)
    check_quest_reachability(report, quests, planned)
    for path in dialogues:
        check_dialogue(report, path, registry, quests, planned)
    missions = sorted((ROOT / "Content" / "Data" / "World" / "Missionen").glob("*.json"))
    for path in missions:
        check_mission(report, path, quests, registry, planned)

    items = check_items(report, quests)
    chatter = check_chatter(report, quests)
    tasks = check_routines(report)
    lessons = check_lessons(report, quests, planned)

    # Dialog, den keine Quest nutzt: nur Hinweis (kann auch von NPCs direkt kommen)
    used = {d for _, q in quests.values() for d in q.get("dialogues", []) or []}
    used |= {o.get("target") for _, q in quests.values() for s in q.get("stages", []) for o in s.get("objectives", []) if o.get("kind") == "dialogue"}
    for name in sorted(dialogue_names - used):
        if name.startswith(FREE_TALK_PREFIXES):
            continue  # freie Gespräche (NPC direkt ansprechen), brauchen keine Quest
        report.warn(f"Dialog {name}", "wird von keiner Quest erwähnt")

    if not args.quiet:
        for e in report.errors:
            print(f"FEHLER   {e}")
        for w in report.warnings:
            print(f"WARNUNG  {w}")
        print()
    print(f"{len(quests)} Quests, {len(dialogues)} Dialoge, {len(missions)} Missions-Welten, {items} Gegenstände, {chatter} kurze Sätze, {lessons} Zauberstunden, {tasks} Aufgaben im Tagesablauf geprüft: {len(report.errors)} Fehler, {len(report.warnings)} Warnungen")
    print(playtime(quests))

    failed = bool(report.errors) or (args.strict and bool(report.warnings))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
