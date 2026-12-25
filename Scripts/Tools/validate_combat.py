#!/usr/bin/env python3
"""
Prüfskript für spielbare Weisen, Status-Effekte und Gegnertypen (Nocturna / Ewigfels, Phase 3).

Liest Content/Data/Spells/*.json (ohne Katalog/) und Content/Data/Creatures/**/*.json und prüft
dieselben Regeln wie der C++-Lader (EwigfelsSpellTypes.cpp, EwigfelsCreatureTypes.cpp):
  - Pflichtfelder, doppelte IDs, Name in "de" und "en"
  - erlaubte Werte: delivery.type, effects[].type, hands, behavior, Grundtöne im Akkord
  - Verweise: Status in Effekten/Boni, counter_spell, escalate_to/cancels, Gegner-Zauber
  - catalog_id zeigt auf eine Kernweise im Katalog, Akkord und Name passen dazu
  - Farben als #RRGGBB, Asset-Pfade beginnen mit /Game/
  - Plausibilität: Parierfenster, Abklingzeiten, Kosten, Reichweiten
Zeigt am Ende eine kleine Balance-Tabelle (Schaden pro Sekunde, Atem pro Schaden).

Aufruf (aus dem Projektordner):
  python Scripts/Tools/validate_combat.py           # Bericht, Exit-Code 1 bei Fehlern
  python Scripts/Tools/validate_combat.py --strict  # Warnungen zählen als Fehler
Nur Python-Standardbibliothek.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

TONES = {"Glut", "Firn", "Strom", "Quell", "Grund", "Wachs", "Hall", "Urton"}
DELIVERIES = {"projectile", "beam", "cone", "shield", "area", "self", "ground", "object", "ally", "touch"}
OBJECTS = {"wall", "ward", "mist", "lure", "double", "helper"}
EFFECTS = {"damage", "status", "knockback", "pull", "restore_atem", "heal", "stagger_attacker", "lift", "slam", "interrupt", "blink", "link",
           "levitate", "repair", "unlock", "resize", "memory", "rewind", "transform", "calm"}
GESTURES = {"flick", "punch", "stiff", "clap", "lift", "slam", "grab", "rub", "twitch"}
BEAM_STYLES = {"bolt", "tether"}
STATUS_LOOKS = {"ice", "notes", "flames", "rings", "lantern", "veil", "shell", "critter", "tint"}
# Zauberworte, die nach fremden Marken klingen (CLAUDE.md: eigenständige Welt) – nie verwenden
FORBIDDEN_WORDS = {"accio", "incendio", "glacius", "levioso", "leviosa", "depulso", "confringo", "stupefy", "expelliarmus",
                   "petrificus", "lumos", "nox", "protego", "reducto", "bombarda", "flipendo", "diffindo", "descendo",
                   "arresto", "immobulus", "crucio", "imperio", "avada", "obliviate", "alohomora", "wingardium", "reparo",
                   "sectumsempra", "expecto", "patronum", "riddikulus", "aguamenti", "episkey", "finite", "silencio"}
BEHAVIORS = {"melee", "ranged", "dummy"}
SPELL_FIELDS = {"id", "name", "description", "kind", "catalog_id", "school", "chord", "unlock", "cost", "cooldown",
                "cast_time", "recovery", "hands", "delivery", "effects", "on_parry", "counter_spell", "vfx", "anim", "sfx",
                "incantation", "recast", "on_land", "land_radius", "unblockable", "category"}
CREATURE_FIELDS = {"id", "name", "faction", "behavior", "health", "walk_speed", "run_speed", "aggro_radius", "attack_range",
                   "preferred_range", "flee_range", "spells", "element_mult", "stagger_threshold", "guard", "guard_restore", "ward",
                   "look", "animal", "phases", "master_spell", "surrender", "on_death_spawn"}
STATUS_FIELDS = {"id", "name", "duration", "damage_per_second", "move_speed_mult", "action_speed_mult", "atem_regen_mult",
                 "stops_actions", "cancels", "escalate_at", "escalate_to", "color", "look", "breaks_on_damage", "reflects_projectiles",
                 "fall_speed", "climb_speed", "hidden", "ambush_mult", "reveal_radius", "shy_faction", "damage_taken_mult", "calms", "flees"}
PHASE_FIELDS = {"at", "name", "spells", "speed_mult", "ward", "invulnerable", "summon"}
CATEGORIES = {"kontrolle", "kraft", "schaden", "alle"}
# Felder aus dem Katalog, die der Lader als Extra mitnimmt (kein Tippfehler-Hinweis)
CATALOG_EXTRA = {"learn", "combo", "koop", "heft", "grundton", "wirkart", "wirkung", "act", "legacy_name", "delivery_hint"}
COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where, msg):
        self.errors.append(f"FEHLER  {where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"WARNUNG {where}: {msg}")


def load_json(path: Path, rep: Report):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        rep.error(path.relative_to(ROOT).as_posix(), f"kein gültiges JSON: {e}")
        return None


def check_loc(rep, where, value, field="name"):
    if isinstance(value, str):
        rep.warn(where, f"{field} nur als Text, Übersetzung 'en' fehlt")
        return
    if not isinstance(value, dict):
        rep.error(where, f"{field} fehlt")
        return
    for lang in ("de", "en"):
        if not str(value.get(lang, "")).strip():
            (rep.error if lang == "de" else rep.warn)(where, f"{field}: Übersetzung '{lang}' fehlt")


def check_color(rep, where, value):
    if value is not None and not (isinstance(value, str) and COLOR_RE.match(value)):
        rep.error(where, f"'{value}' ist kein #RRGGBB")


def check_path(rep, where, value):
    if value is not None and not (isinstance(value, str) and value.startswith("/Game/")):
        rep.error(where, f"Asset-Pfad '{value}' muss mit /Game/ beginnen")


def num(rep, where, obj, key, lo=None, hi=None, default=None):
    v = obj.get(key, default)
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        rep.error(where, f"{key} muss eine Zahl sein")
        return None
    if (lo is not None and v < lo) or (hi is not None and v > hi):
        rep.warn(where, f"{key}={v} liegt außerhalb {lo}–{hi}")
    return v


def load_catalog(rep) -> dict:
    p = ROOT / "Content" / "Data" / "Spells" / "Katalog" / "Kernweisen.json"
    if not p.exists():
        return {}
    data = load_json(p, rep) or {}
    return {s.get("id"): s for s in data.get("spells", []) if isinstance(s, dict)}


def load_section(dir_: Path, key: str, rep: Report, skip_katalog=False):
    """Alle Einträge unter `key` aus allen JSON-Dateien. Ergebnis: Liste (id, where, obj)."""
    items = []
    if not dir_.exists():
        return items
    for path in sorted(dir_.rglob("*.json")):
        rel = path.relative_to(ROOT).as_posix()
        if skip_katalog and "/Katalog/" in "/" + path.relative_to(dir_).as_posix():
            continue
        data = load_json(path, rep)
        if not isinstance(data, dict) or key not in data:
            continue
        arr = data[key]
        if not isinstance(arr, list):
            rep.error(rel, f"'{key}' muss eine Liste sein")
            continue
        for i, obj in enumerate(arr):
            where = f"{rel} {key}[{i}]"
            if not isinstance(obj, dict):
                rep.error(where, "muss ein Objekt sein")
                continue
            if not obj.get("id"):
                rep.error(where, "id fehlt")
                continue
            items.append((obj["id"], f"{rel} {obj['id']}", obj))
    return items


def unique(rep, items, what):
    seen = {}
    for oid, where, obj in items:
        if oid in seen:
            rep.error(where, f"{what}-ID doppelt (schon in {seen[oid]})")
        else:
            seen[oid] = where
    return {oid: obj for oid, _, obj in items}


def check_effects(rep, where, effects, statuses, field):
    if effects is None:
        return
    if not isinstance(effects, list):
        rep.error(where, f"{field} muss eine Liste sein")
        return
    for j, e in enumerate(effects):
        w = f"{where} {field}[{j}]"
        t = e.get("type") if isinstance(e, dict) else None
        if t not in EFFECTS:
            rep.error(w, f"unbekannter Effekt-Typ '{t}' (erlaubt: {', '.join(sorted(EFFECTS))})")
            continue
        if t in ("damage", "knockback", "pull", "restore_atem", "heal", "lift", "slam", "blink", "link"):
            if num(rep, w, e, "amount", 0, 8000) in (None, 0) and not (t == "knockback" and e.get("up")):
                rep.warn(w, f"{t} ohne amount wirkt nicht")
        if t == "damage" and e.get("element") and e["element"] not in TONES:
            rep.error(w, f"unbekanntes Element '{e['element']}'")
        if t == "status":
            if e.get("status") not in statuses:
                rep.error(w, f"Status '{e.get('status')}' gibt es nicht")
        if t in ("transform", "calm") and e.get("status") not in statuses:
            rep.error(w, f"Status '{e.get('status')}' gibt es nicht")
        if t == "link" and e.get("status") and e["status"] not in statuses:
            rep.error(w, f"Status '{e.get('status')}' gibt es nicht")
        if t == "interrupt":
            num(rep, w, e, "amount", 0, 5)
            if e.get("status") and e["status"] not in statuses:
                rep.error(w, f"Status '{e.get('status')}' gibt es nicht")
        if "to_caster" in e and not isinstance(e["to_caster"], bool):
            rep.error(w, "to_caster muss true oder false sein")
        if e.get("to_caster") and t in ("knockback", "pull", "lift", "slam", "interrupt"):
            rep.warn(w, f"{t} mit to_caster trifft die Zaubernde selbst – wirklich gewollt?")
        bonus = e.get("bonus")
        if bonus is not None:
            if bonus.get("if_status") not in statuses:
                rep.error(w, f"bonus.if_status '{bonus.get('if_status')}' gibt es nicht")
            num(rep, w, bonus, "mult", 0.1, 10)


def check_spell(rep, sid, where, s, statuses, spells, catalog, creatures=()):
    for key in s:
        if key not in SPELL_FIELDS and key not in CATALOG_EXTRA and not key.startswith("_"):
            rep.warn(where, f"unbekanntes Feld '{key}' (Tippfehler? wird als Extra durchgereicht)")
    check_loc(rep, where, s.get("name"))
    chord = s.get("chord", [])
    if s.get("kind") == "gegner" and not chord:
        pass  # Gegnerweisen brauchen keinen Akkord
    elif not isinstance(chord, list) or len(chord) != 3:
        rep.error(where, "chord braucht genau 3 Grundtöne")
    else:
        for t in chord:
            if t not in TONES:
                rep.error(where, f"unbekannter Grundton '{t}'")
    if s.get("hands", "one") not in ("one", "two"):
        rep.error(where, "hands muss 'one' oder 'two' sein")
    cost = num(rep, where, s, "cost", 0, 100, 0)
    cd = num(rep, where, s, "cooldown", 0, 120, 0)
    num(rep, where, s, "cast_time", 0, 3, 0)
    num(rep, where, s, "recovery", 0, 3, 0.2)

    d = s.get("delivery")
    if not isinstance(d, dict):
        rep.error(where, "delivery fehlt")
        return
    dt = d.get("type")
    if dt not in DELIVERIES:
        rep.error(where, f"unbekannter delivery.type '{dt}' (erlaubt: {', '.join(sorted(DELIVERIES))})")
    if dt == "projectile":
        num(rep, where, d, "speed", 200, 20000)
        num(rep, where, d, "range", 100, 10000)
        num(rep, where, d, "homing", 0, 1)
        num(rep, where, d, "chain", 1, 8)
        num(rep, where, d, "wall_bounces", 0, 8)
        num(rep, where, d, "bounce_mult", 0.1, 5)
        num(rep, where, d, "burst", 1, 24)
        num(rep, where, d, "burst_interval", 0.02, 1)
        num(rep, where, d, "spread", 0, 45)
        if d.get("burst", 1) > 1 and d.get("chain", 1) > 1:
            rep.warn(where, "burst und chain zusammen: jede Kettenstufe feuert eine ganze Salve")
    if dt == "ground":
        num(rep, where, d, "radius", 20, 3000)
        num(rep, where, d, "range", 100, 8000)
        num(rep, where, d, "delay", 0, 5)
        ticks = num(rep, where, d, "ticks", 1, 40, 1)
        num(rep, where, d, "tick_interval", 0.05, 5)
        if ticks and ticks > 1 and not cd:
            rep.warn(where, "Boden-Weise mit mehreren Ticks ohne Abklingzeit: kann gestapelt werden")
    if dt == "beam":
        num(rep, where, d, "range", 100, 6000)
        num(rep, where, d, "radius", 1, 120)
        num(rep, where, d, "chain", 1, 8)
        num(rep, where, d, "pierce", 0, 10)
    if dt == "cone":
        num(rep, where, d, "angle", 1, 360)
        num(rep, where, d, "range", 50, 5000)
    if dt == "shield":
        pw = num(rep, where, d, "parry_window", 0, 1, 0.2)
        if pw is not None and not 0.08 <= pw <= 0.4:
            rep.warn(where, f"parry_window {pw}s fühlt sich unfair an (gut: 0.12–0.3)")
        num(rep, where, d, "block_damage_mult", 0, 1)
    if dt == "object":
        kind = d.get("object")
        if kind not in OBJECTS:
            rep.error(where, f"unbekanntes object '{kind}' (erlaubt: {', '.join(sorted(OBJECTS))})")
        num(rep, where, d, "duration", 0.5, 120)
        num(rep, where, d, "range", 0, 6000)
        num(rep, where, d, "count", 1, 6)
        if kind == "helper" and d.get("creature") not in creatures:
            rep.error(where, f"creature '{d.get('creature')}' gibt es nicht")
        elif kind != "helper" and kind != "double" and not d.get("radius"):
            rep.error(where, f"object {kind} braucht radius")
        if kind == "ward" and not d.get("repels"):
            rep.error(where, "object ward braucht repels (Fraktion)")
    if dt not in ("shield", "object") and not s.get("effects"):
        rep.warn(where, "keine effects: Zauber bewirkt nichts")
    if dt != "shield" and (s.get("on_parry") or s.get("counter_spell")):
        rep.warn(where, "on_parry/counter_spell wirken nur bei delivery.type 'shield'")

    check_effects(rep, where, s.get("effects"), statuses, "effects")
    check_effects(rep, where, s.get("on_parry"), statuses, "on_parry")
    check_effects(rep, where, s.get("on_land"), statuses, "on_land")
    num(rep, where, s, "land_radius", 0, 2000)
    if "unblockable" in s and not isinstance(s["unblockable"], bool):
        rep.error(where, "unblockable muss true oder false sein")
    if "category" in s and s["category"] not in CATEGORIES:
        rep.error(where, f"unbekannte category '{s['category']}' (erlaubt: {', '.join(sorted(CATEGORIES))})")
    recast = s.get("recast")
    if recast is not None:
        if not isinstance(recast, dict):
            rep.error(where, "recast muss ein Objekt sein")
        else:
            num(rep, where + " recast", recast, "window", 0.1, 20)
            check_effects(rep, where + " recast", recast.get("effects"), statuses, "effects")
            if not recast.get("effects"):
                rep.warn(where, "recast ohne effects: zweiter Druck bewirkt nichts")
    all_effects = (s.get("effects") or []) + ((recast or {}).get("effects") or [] if isinstance(recast, dict) else [])
    types = {e.get("type") for e in all_effects if isinstance(e, dict)}
    if "slam" in types and not s.get("on_land"):
        rep.warn(where, "slam ohne on_land: Aufprall macht nichts")
    if recast and "lift" not in types:
        rep.warn(where, "recast wirkt nur auf gehaltene Ziele: effects braucht 'lift'")
    if dt == "beam":
        num(rep, where, d, "bounces", 0, 8)
        num(rep, where, d, "bounce_range", 50, 3000)

    inc = s.get("incantation")
    if inc is not None:
        if not isinstance(inc, (str, dict)) or not inc:
            rep.error(where, "incantation muss Text sein (gleich in allen Sprachen)")
        words = inc.values() if isinstance(inc, dict) else [inc]
        for text in words:
            for word in re.findall(r"[A-Za-zÄÖÜäöü]+", str(text)):
                if word.lower() in FORBIDDEN_WORDS:
                    rep.error(where, f"Zauberwort '{word}' stammt aus einer fremden Marke – selbst erfinden")
    elif s.get("kind") != "gegner" and s.get("unlock") != "hidden":
        rep.warn(where, "kein incantation (Zauberwort)")
    cs = s.get("counter_spell")
    if cs and cs not in spells:
        rep.error(where, f"counter_spell '{cs}' gibt es nicht")

    vfx = s.get("vfx") or {}
    if vfx:
        num(rep, where + " vfx", vfx, "duration", 0, 30)
        num(rep, where + " vfx", vfx, "impact_duration", 0, 30)
        num(rep, where + " vfx", vfx, "decal_size", 5, 2000)
    for k in ("color", "glow_color", "spark_color"):
        check_color(rep, f"{where} vfx.{k}", vfx.get(k))
    if vfx.get("beam_style") and vfx["beam_style"] not in BEAM_STYLES:
        rep.error(where, f"vfx.beam_style '{vfx['beam_style']}' unbekannt (erlaubt: {', '.join(sorted(BEAM_STYLES))})")
    gesture = (s.get("anim") or {}).get("gesture")
    if gesture and gesture not in GESTURES:
        rep.error(where, f"anim.gesture '{gesture}' unbekannt (erlaubt: {', '.join(sorted(GESTURES))})")
    release = (s.get("anim") or {}).get("release")
    if release and release not in ("timer", "notify"):
        rep.error(where, f"anim.release '{release}' unbekannt (erlaubt: timer, notify)")
    for k in ("niagara", "impact_niagara", "charge_niagara", "release_niagara", "tracer_niagara", "decal"):
        check_path(rep, f"{where} vfx.{k}", vfx.get(k))
    check_path(rep, where + " anim.montage", (s.get("anim") or {}).get("montage"))

    # Abgleich mit dem Weisen-Katalog
    cid = s.get("catalog_id")
    if cid and catalog:
        k = catalog.get(cid)
        if not k:
            rep.error(where, f"catalog_id '{cid}' gibt es im Katalog nicht")
        elif s.get("unlock") != "hidden":
            if k.get("chord") != chord:
                rep.error(where, f"Akkord {chord} passt nicht zum Katalog {cid} {k.get('chord')}")
            kn = (k.get("name") or {}).get("de")
            sn = (s.get("name") or {}).get("de") if isinstance(s.get("name"), dict) else s.get("name")
            if kn and sn and kn != sn:
                rep.warn(where, f"Name '{sn}' weicht vom Katalog {cid} '{kn}' ab")
            ke = (k.get("name") or {}).get("en")
            se = (s.get("name") or {}).get("en") if isinstance(s.get("name"), dict) else None
            if ke and se and ke != se:
                rep.warn(where, f"englischer Name '{se}' weicht vom Katalog {cid} '{ke}' ab")
            if k.get("hands") and k["hands"] != s.get("hands", "one"):
                rep.warn(where, f"hands '{s.get('hands', 'one')}' weicht vom Katalog ({k['hands']}) ab")

    # Kosten-Plausibilität: starke Flächen-/Kegelzauber sollten etwas kosten
    if dt in ("cone", "area") and not cost and not cd:
        rep.warn(where, "Flächenzauber ohne Kosten und Abklingzeit: kann gespammt werden")


def check_status(rep, sid, where, st, statuses):
    check_loc(rep, where, st.get("name"))
    num(rep, where, st, "duration", 0.05, 60)
    num(rep, where, st, "damage_per_second", 0, 100)
    num(rep, where, st, "move_speed_mult", 0, 2)
    num(rep, where, st, "action_speed_mult", 0.05, 2)
    num(rep, where, st, "fall_speed", 20, 1000)
    num(rep, where, st, "climb_speed", 20, 1000)
    num(rep, where, st, "ambush_mult", 1, 10)
    num(rep, where, st, "damage_taken_mult", 0, 5)
    num(rep, where, st, "reveal_radius", 100, 10000)
    if "hidden" in st and not isinstance(st["hidden"], bool):
        rep.error(where, "hidden muss true oder false sein")
    if "ambush_mult" in st and not st.get("hidden"):
        rep.error(where, "ambush_mult braucht hidden: true")
    for k in set(st) - STATUS_FIELDS:
        if not k.startswith("_"):
            rep.warn(where, f"unbekanntes Feld '{k}'")
    check_color(rep, where + " color", st.get("color"))
    if "reflects_projectiles" in st and not isinstance(st["reflects_projectiles"], bool):
        rep.error(where, "reflects_projectiles muss true oder false sein")
    if st.get("look") and st["look"] not in STATUS_LOOKS:
        rep.error(where, f"look '{st['look']}' unbekannt (erlaubt: {', '.join(sorted(STATUS_LOOKS))})")
    for c in st.get("cancels", []) or []:
        if c not in statuses:
            rep.error(where, f"cancels: Status '{c}' gibt es nicht")
    esc = st.get("escalate_to")
    if esc:
        if esc not in statuses:
            rep.error(where, f"escalate_to '{esc}' gibt es nicht")
        if not st.get("escalate_at"):
            rep.warn(where, "escalate_to ohne escalate_at: eskaliert nie")


def load_anim_sets():
    """anim_sets je Datei: Der C++-Lader kennt nur die aus derselben Datei."""
    sets = {}
    for f in sorted((ROOT / "Content" / "Data" / "Creatures").rglob("*.json")):
        try:
            sets[f.relative_to(ROOT).as_posix()] = set((json.loads(f.read_text(encoding="utf-8")).get("anim_sets") or {}).keys())
        except (ValueError, AttributeError):
            pass  # kaputtes JSON meldet load_section
    return sets


def reach(spell, height):
    """Wie weit (waagerecht, cm) ein Angriff die 1,8 m große Spielfigur sicher trifft."""
    d = spell.get("delivery") or {}
    dz = 90 * abs(height - 1)  # Mitte des Gegners zu Mitte der Spielfigur
    if d.get("type") == "cone":
        return max(0, d.get("range", 0) ** 2 - dz ** 2) ** 0.5  # zählt bis zur Mitte
    if d.get("type") == "area":
        # Kugel berührt schon den Körper: Radius 38, halbe Höhe 90
        return max(0, d.get("radius", 0) ** 2 - max(0, dz - 52) ** 2) ** 0.5 + 38
    return d.get("range", 3000)


def check_reach(rep, where, c, spells):
    """Die KI (EwigfelsEnemyController) wählt nur nach Entfernung: Reicht der Angriff nicht so weit, schlägt sie ins Leere."""
    used = [spells.get(x) for x in c.get("spells") or []]
    for sp in used[2:]:
        # Spezialangriffe kommen, sobald sie nachgeladen sind – ohne lange Abklingzeit sähe man nie den Standardangriff
        if sp and sp.get("cooldown", 0) < 4:
            rep.warn(where, f"Spezialangriff '{sp['id']}' braucht cooldown >= 4")
    ar = c.get("attack_range", 0)
    need = {"melee": (ar + 20, 430), "ranged": (ar, c.get("flee_range", 0))}.get(c.get("behavior"))
    if not need:
        return
    height = (c.get("look") or {}).get("height", 1.0)
    for sp, dist in zip(used, need):
        if sp and reach(sp, height) < dist - 15:
            rep.warn(where, f"'{sp['id']}' trifft nur bis {reach(sp, height):.0f} cm, die KI nutzt ihn aber bis {dist:.0f} cm")
    if c["behavior"] == "melee" and len(used) > 1 and ar + 40 >= 430:
        rep.warn(where, f"attack_range {ar}: der zweite Angriff (bis 430 cm) kommt nie dran")


def check_summon(rep, where, s, creatures):
    if not isinstance(s, dict):
        rep.error(where, "muss ein Objekt sein")
        return
    if s.get("creature") not in creatures:
        rep.error(where, f"Gegner '{s.get('creature')}' gibt es nicht")
    n = s.get("count", 1)
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 8:
        rep.error(where, "count muss zwischen 1 und 8 liegen")
    if not isinstance(s.get("bound", False), bool):
        rep.error(where, "bound muss true oder false sein")


def check_phases(rep, where, c, spells, creatures):
    """Boss-Phasen, Aufgeben und Brut (UEwigfelsBossComponent)."""
    last = 1.01
    phases = c.get("phases") or []
    for i, p in enumerate(phases):
        at_where = f"{where} phases[{i}]"
        for k in set(p) - PHASE_FIELDS:
            rep.warn(at_where, f"unbekanntes Feld '{k}'")
        check_loc(rep, at_where, p.get("name"))
        at = p.get("at")
        if isinstance(at, bool) or not isinstance(at, (int, float)) or not 0 < at < last:
            rep.error(at_where, "at muss zwischen 0 und 1 liegen und kleiner als in der Phase davor sein")
        else:
            last = at
        num(rep, at_where, p, "speed_mult", 0.1, 3)
        num(rep, at_where, p, "invulnerable", 0, 10)
        if "ward" in p and p["ward"] not in CATEGORIES - {"alle"}:
            rep.error(at_where, f"unbekannter ward '{p['ward']}'")
        for sp in p.get("spells") or []:
            if sp not in spells:
                rep.error(at_where, f"Zauber '{sp}' gibt es nicht")
        if p.get("spells"):
            check_reach(rep, at_where, {**c, "spells": p["spells"]}, spells)
        if "summon" in p:
            check_summon(rep, at_where + " summon", p["summon"], creatures)
    master = c.get("master_spell")
    if master and (master not in spells or not phases):
        rep.error(where, f"master_spell '{master}' braucht einen vorhandenen Zauber und mindestens eine Phase")
    s = c.get("surrender")
    if s is not None:
        at = s.get("at")
        if isinstance(at, bool) or not isinstance(at, (int, float)) or not 0 < at <= 0.9:
            rep.error(where, "surrender.at muss zwischen 0 und 0.9 liegen")
        elif phases and at >= last:
            rep.error(where, "surrender.at muss unter der letzten Phase liegen")
        num(rep, where + " surrender", s, "chance", 0, 1)
        if "text" in s:
            check_loc(rep, where + " surrender", s["text"], "text")
    if "on_death_spawn" in c:
        check_summon(rep, where + " on_death_spawn", c["on_death_spawn"], creatures)
        if c["on_death_spawn"].get("creature") == c.get("id"):
            rep.error(where, "on_death_spawn ruft sich selbst: endlose Brut")


def missing_quest_targets(creatures):
    """Quest-Ziele {kind: defeat}, für die es keinen Gegner gibt: {Akt-Ordner: {Ziel}}."""
    missing = {}

    def walk(node, act):
        if isinstance(node, dict):
            if node.get("kind") == "defeat" and node.get("target") not in creatures:
                missing.setdefault(act, set()).add(str(node.get("target")))
            node = list(node.values())
        if isinstance(node, list):
            for v in node:
                walk(v, act)

    quest_dir = ROOT / "Content" / "Data" / "Quests"
    for f in sorted(quest_dir.rglob("*.json")):
        try:
            walk(json.loads(f.read_text(encoding="utf-8")), f.relative_to(quest_dir).parts[0])
        except ValueError:
            pass  # kaputtes JSON meldet validate_data.py
    return missing


def check_throwables(rep):
    f = ROOT / "Content" / "Data" / "World" / "Wurfobjekte.json"
    if not f.exists():
        return
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        rep.error(f.name, f"kein gültiges JSON: {e}")
        return
    ids = set()
    for o in data.get("objects", []):
        where = f"{f.name} {o.get('id')}"
        if not o.get("id") or o["id"] in ids:
            rep.error(where, "id fehlt oder doppelt")
        ids.add(o.get("id"))
        check_path(rep, where + " mesh", o.get("mesh"))
        num(rep, where, o, "damage", 0, 1000)
        num(rep, where, o, "radius", 0, 2000)
        num(rep, where, o, "half_height", 1, 500)
    for i, a in enumerate(data.get("arena", [])):
        if a.get("id") not in ids:
            rep.error(f"{f.name} arena[{i}]", f"'{a.get('id')}' gibt es nicht in objects")
        if not isinstance(a.get("loc"), list) or len(a["loc"]) != 3:
            rep.error(f"{f.name} arena[{i}]", "loc braucht drei Zahlen")


def check_memories(rep):
    f = ROOT / "Content" / "Data" / "World" / "Erinnerungen.json"
    data = load_json(f, rep) if f.exists() else {}
    ids = set()
    for m in (data or {}).get("memories", []):
        where = f"{f.name} {m.get('id')}"
        if not m.get("id") or m["id"] in ids:
            rep.error(where, "id fehlt oder doppelt")
        ids.add(m.get("id"))
        if not m.get("lines"):
            rep.error(where, "lines fehlt")
        for i, line in enumerate(m.get("lines") or []):
            check_loc(rep, where, line, f"lines[{i}]")
            if isinstance(line, dict) and max(len(str(v)) for v in line.values()) > 60:
                rep.warn(where, f"lines[{i}] ist länger als 60 Zeichen (passt nicht ins Bild)")
        for i, fig in enumerate(m.get("figures") or []):
            if any(not isinstance(fig.get(k, [0, 0, 0]), list) or len(fig.get(k, [0, 0, 0])) != 3 for k in ("from", "to")):
                rep.error(where, f"figures[{i}]: from/to brauchen drei Zahlen")


def check_creature(rep, cid, where, c, spells, anim_sets, creatures):
    for k in set(c) - CREATURE_FIELDS:
        if not k.startswith("_"):
            rep.warn(where, f"unbekanntes Feld '{k}'")
    check_loc(rep, where, c.get("name"))
    b = c.get("behavior")
    if b not in BEHAVIORS:
        rep.error(where, f"unbekanntes behavior '{b}' (erlaubt: {', '.join(sorted(BEHAVIORS))})")
    num(rep, where, c, "health", 1, 100000)
    walk = num(rep, where, c, "walk_speed", 0, 2000)
    run = num(rep, where, c, "run_speed", 0, 2000)
    if walk and run and run < walk:
        rep.warn(where, "run_speed ist kleiner als walk_speed")
    ar = num(rep, where, c, "attack_range", 0, 10000)
    pr = num(rep, where, c, "preferred_range", 0, 10000)
    fr = num(rep, where, c, "flee_range", 0, 10000)
    if b == "ranged":
        if pr and ar and pr > ar:
            rep.error(where, f"preferred_range {pr} > attack_range {ar}: kommt nie zum Angriff")
        if fr and pr and fr >= pr:
            rep.error(where, f"flee_range {fr} >= preferred_range {pr}: flieht dauernd")
    if b in ("melee", "ranged") and not c.get("spells"):
        rep.error(where, "Kämpfer ohne spells kann nicht angreifen")
    for sp in c.get("spells", []) or []:
        if sp not in spells:
            rep.error(where, f"Zauber '{sp}' gibt es nicht")
    for tone, m in (c.get("element_mult") or {}).items():
        if tone not in TONES:
            rep.error(where, f"element_mult: unbekannter Grundton '{tone}'")
        elif not isinstance(m, (int, float)) or m < 0:
            rep.error(where, f"element_mult.{tone} muss eine Zahl ≥ 0 sein")
    look = c.get("look") or {}
    for k in ("body", "accent", "eyes"):
        check_color(rep, f"{where} look.{k}", look.get(k))
    for k in ("mesh", "static_mesh", "body_mesh", "shield_mesh"):
        check_path(rep, f"{where} look.{k}", look.get(k))
    if look.get("motion", "hop") not in {"hop", "float", "stomp", "sway", "trot", "slither"}:
        rep.error(where, f"look.motion '{look['motion']}' unbekannt (hop, float, stomp, sway, trot, slither)")
    if look.get("anim_set") and look["anim_set"] not in anim_sets.get(where.split(" ")[0], ()):
        rep.error(where, f"look.anim_set '{look['anim_set']}' fehlt in anim_sets derselben Datei")
    if "ward" in c and c["ward"] not in CATEGORIES - {"alle"}:
        rep.error(where, f"unbekannter ward '{c['ward']}'")
    if "guard" in c and not isinstance(c["guard"], bool):
        rep.error(where, "guard muss true oder false sein")
    num(rep, where, c, "guard_restore", 1, 120)
    num(rep, where, look, "height", 0.4, 3)  # mehr lässt der Lader nicht zu
    check_reach(rep, where, c, spells)
    check_phases(rep, where, c, spells, creatures)


def balance_table(spells) -> str:
    rows = ["Balance (Spieler-Weisen, grob, ohne Status/Boni):",
            f"  {'Weise':<18} {'Schaden':>8} {'Zyklus s':>9} {'DPS':>6} {'Atem':>5}"]
    for sid, s in sorted(spells.items()):
        if s.get("unlock") == "hidden" or s.get("kind") == "gegner":
            continue
        dmg = sum(e.get("amount", 0) for e in s.get("effects", []) or [] if e.get("type") == "damage")
        cycle = max(s.get("cast_time", 0) + s.get("recovery", 0.2), s.get("cooldown", 0)) or 0.01
        rows.append(f"  {sid:<18} {dmg:>8.0f} {cycle:>9.2f} {dmg / cycle:>6.1f} {s.get('cost', 0):>5}")
    return "\n".join(rows)


def main() -> int:
    global ROOT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--root", type=Path, help="anderer Projektordner (für Tests)")
    args = ap.parse_args()
    if args.root:
        ROOT = args.root.resolve()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    rep = Report()
    spell_dir = ROOT / "Content" / "Data" / "Spells"
    spell_items = load_section(spell_dir, "spells", rep, skip_katalog=True)
    status_items = load_section(spell_dir, "statuses", rep, skip_katalog=True)
    creature_items = load_section(ROOT / "Content" / "Data" / "Creatures", "creatures", rep)
    spells = unique(rep, spell_items, "Zauber")
    statuses = unique(rep, status_items, "Status")
    creatures = unique(rep, creature_items, "Gegner")
    catalog = load_catalog(rep)

    for sid, where, st in status_items:
        check_status(rep, sid, where, st, statuses)
    for sid, where, s in spell_items:
        check_spell(rep, sid, where, s, statuses, spells, catalog, creatures)
    anim_sets = load_anim_sets()
    for cid, where, c in creature_items:
        check_creature(rep, cid, where, c, spells, anim_sets, creatures)
    check_throwables(rep)
    check_memories(rep)

    if not args.quiet:
        for line in rep.errors + rep.warnings:
            print(line)
        print()
    print(f"{len(spells)} Weisen, {len(statuses)} Status, {len(creatures)} Gegnertypen geprüft: "
          f"{len(rep.errors)} Fehler, {len(rep.warnings)} Warnungen")
    if not args.quiet:
        for act, targets in sorted(missing_quest_targets(creatures).items()):
            print(f"Hinweis {act}: Quest-Gegner noch ohne Kampfwerte: {', '.join(sorted(targets))}")
    if spells and not args.quiet:
        print(balance_table(spells))
    return 1 if rep.errors or (args.strict and rep.warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
