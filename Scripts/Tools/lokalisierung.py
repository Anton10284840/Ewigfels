"""Lokalisierung Nocturna (Deutsch → Englisch). Doku: docs/LOCALIZATION.md

  python Scripts/Tools/lokalisierung.py check [--strict]
      Lücken zeigen: JSON-Texte ohne "en", .po-Einträge ohne Übersetzung, verletzte Regeln.
  python Scripts/Tools/lokalisierung.py translate [--scope json|po] [--files GLOB] [--limit N] [--model qwen3.5:9b]
      Lücken von der lokalen KI (Ollama) füllen lassen. Ergebnis immer per `check` + Stichprobe prüfen.

Regeln (prüft `check`, hält `translate` ein):
  - Jeder Spielertext in JSON: {"de": "…", "en": "…"}.
  - Zauberworte ("incantation") sind ein einfacher String und in beiden Sprachen gleich.
    Kommt ein Zauberwort im deutschen Text vor, muss es auch im englischen stehen.
  - Platzhalter {Name} und Steuerzeichen bleiben unverändert.
  - Namen aus glossar_en.json "keep" bleiben, "terms" werden genau so übersetzt.
"""
import argparse
import fnmatch
import glob
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
DATA = os.path.join(ROOT, 'Content', 'Data')
PO_EN = os.path.join(ROOT, 'Content', 'Localization', 'Game', 'en', 'Game.po')
GLOSSAR = os.path.join(os.path.dirname(__file__), 'glossar_en.json')
# Felder mit Spielertext, die zweisprachig sein müssen (einfacher String = Lücke)
TEXT_FIELDS = {'name', 'title', 'summary', 'description', 'text', 'bonus', 'hint', 'tooltip', 'label'}
# Nur in diesen Ordnern (World/Art = Leveldesign-Notizen, nicht im Spiel sichtbar)
PLAYER_DIRS = ('Appearance', 'Creatures', 'Quests', 'Spells')
PLACEHOLDER = re.compile(r'\{[A-Za-z0-9_]+\}|<[^>]+>|\\n')


def rel(p):
    return os.path.relpath(p, ROOT).replace('\\', '/')


def load_json(path):
    with open(path, encoding='utf-8-sig') as f:
        raw = f.read()
    indent = 2 if '\n  "' in raw or '\n  {' in raw else None
    if indent is None and '\n\t' in raw:
        indent = '\t'
    return json.loads(raw), indent


def save_json(path, data, indent):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.write('\n')


def data_files(pattern=None):
    files = []
    for d in PLAYER_DIRS:
        files += glob.glob(os.path.join(DATA, d, '**', '*.json'), recursive=True)
    if pattern:
        files = [f for f in files if fnmatch.fnmatch(rel(f), pattern)]
    return sorted(files)


def is_loc(o):
    return isinstance(o, dict) and 'de' in o and set(o) <= {'de', 'en'}


def walk(o, cb, path=''):
    """cb(container, key, value, path) für jeden Wert."""
    if isinstance(o, dict):
        for k, v in list(o.items()):
            cb(o, k, v, f'{path}.{k}')
            if not is_loc(v):
                walk(v, cb, f'{path}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            cb(o, i, v, f'{path}[{i}]')
            if not is_loc(v):
                walk(v, cb, f'{path}[{i}]')


def incantations():
    words = set()
    for f in glob.glob(os.path.join(DATA, 'Spells', '**', '*.json'), recursive=True):
        def cb(c, k, v, p):
            if k == 'incantation' and isinstance(v, str) and v:
                words.add(v)
        walk(load_json(f)[0], cb)
    return words


def glossary():
    g = {'keep': [], 'terms': {}}
    if os.path.exists(GLOSSAR):
        with open(GLOSSAR, encoding='utf-8') as f:
            g.update(json.load(f))
    g['keep'] = sorted(set(g['keep']) | incantations())
    return g


def rule_errors(de, en, words):
    errs = []
    for w in words:
        if w in de and w not in en:
            errs.append(f'Zauberwort {w} fehlt')
    if sorted(PLACEHOLDER.findall(de)) != sorted(PLACEHOLDER.findall(en)):
        errs.append('Platzhalter weichen ab')
    return errs


# ---------------- .po (Unreal-Format, einzeilige Strings) ----------------

def po_read(path):
    entries, cur = [], None
    with open(path, encoding='utf-8-sig') as f:
        lines = f.read().split('\n')
    for i, line in enumerate(lines):
        m = re.match(r'^(msgctxt|msgid|msgstr) "(.*)"$', line)
        if not m:
            continue
        kind, val = m.groups()
        if kind == 'msgctxt' or (kind == 'msgid' and (cur is None or 'msgid' in cur)):
            cur = {}
            entries.append(cur)
        cur[kind] = val
        cur[kind + '_line'] = i
    return lines, [e for e in entries if e.get('msgid')]


def po_unescape(s):
    return s.replace('\\"', '"').replace('\\\\', '\\')


def po_escape(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')


# ---------------- check ----------------

def cmd_check(args):
    words = incantations()
    missing, plain, broken, total = {}, {}, [], 0
    for f in data_files():
        data, _ = load_json(f)
        r = rel(f)

        def cb(c, k, v, p):
            nonlocal total
            if k == 'incantation' and not isinstance(v, str):
                broken.append(f'{r}{p}: Zauberwort muss einfacher String sein (in beiden Sprachen gleich)')
            elif is_loc(v):
                total += 1
                if not v.get('en'):
                    missing[r] = missing.get(r, 0) + 1
                else:
                    broken.extend(f'{r}{p}: {e}' for e in rule_errors(v['de'], v['en'], words))
            elif k in TEXT_FIELDS and isinstance(v, str) and ' ' in v.strip():
                plain[r] = plain.get(r, 0) + 1
        walk(data, cb)

    n_missing, n_plain = sum(missing.values()), sum(plain.values())
    print(f'JSON: {total} zweisprachige Texte, davon {n_missing} ohne Englisch; {n_plain} Texte nur einsprachig.')
    for r in sorted(set(missing) | set(plain)):
        print(f'  {r}: {missing.get(r, 0)} ohne en, {plain.get(r, 0)} einsprachig')

    po_missing = 0
    if os.path.exists(PO_EN):
        _, entries = po_read(PO_EN)
        for e in entries:
            de, en = po_unescape(e['msgid']), po_unescape(e.get('msgstr', ''))
            if not en:
                po_missing += 1
            else:
                broken += [f'Game.po {e.get("msgctxt", "")}: {x}' for x in rule_errors(de, en, words)]
        print(f'Dialoge/C++ (Game.po): {len(entries)} Texte, davon {po_missing} ohne Englisch.')
    else:
        print('Dialoge/C++: noch keine Game.po (erst "Lokalisierung.cmd sammeln" am PC).')

    for b in broken[:50]:
        print('  REGEL:', b)
    if broken:
        print(f'{len(broken)} Regelverstöße.')
    gaps = n_missing + n_plain + po_missing
    return 1 if broken or (args.strict and gaps) else 0


# ---------------- translate (Ollama) ----------------

def ollama(model, system, items):
    prompt = ('Translate each German game text into natural, vivid British-neutral English for a cosy-but-spooky '
              'magic academy RPG. Return ONLY JSON: {"t": [..]} with exactly one translation per input, same order.\n'
              + json.dumps(items, ensure_ascii=False))
    body = json.dumps({'model': model, 'stream': False, 'format': 'json', 'think': False,
                       'options': {'temperature': 0.2},
                       'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': prompt}]}).encode()
    req = urllib.request.Request('http://localhost:11434/api/chat', body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as resp:
        out = json.loads(json.loads(resp.read())['message']['content'])
    t = out.get('t') if isinstance(out, dict) else out
    if not isinstance(t, list) or len(t) != len(items):
        raise ValueError('Antwort hat falsche Länge')
    return [str(x).strip() for x in t]


def system_prompt(g):
    terms = '\n'.join(f'- {de} → {en}' for de, en in g['terms'].items())
    return ('You are a professional game localiser (German → English).\n'
            'Rules: keep these words exactly unchanged: ' + ', '.join(g['keep']) + '.\n'
            'Use these fixed term translations:\n' + terms + '\n'
            'Keep placeholders like {Name}, <tags> and \\n unchanged. Keep tone, humour and length similar. '
            'No explanations.')


def translate_batches(todo, g, model, words):
    """todo: Liste (de, setter). Übersetzt in Paketen à 15, prüft Regeln, 1 Wiederholung."""
    system, done, failed = system_prompt(g), 0, 0
    for i in range(0, len(todo), 15):
        chunk = todo[i:i + 15]
        for attempt in range(2):
            try:
                res = ollama(model, system, [de for de, _ in chunk])
            except Exception as e:  # noqa: BLE001
                print(f'  Paket {i // 15 + 1}: {e}')
                continue
            bad = [j for j, (de, _) in enumerate(chunk) if not res[j] or rule_errors(de, res[j], words)]
            for j, (de, setter) in enumerate(chunk):
                if j not in bad:
                    setter(res[j])
                    done += 1
            chunk = [chunk[j] for j in bad]
            if not chunk:
                break
        failed += len(chunk)
        print(f'  {min(i + 15, len(todo))}/{len(todo)} …', flush=True)
    return done, failed


def cmd_translate(args):
    g, words = glossary(), incantations()
    total_done = total_failed = 0
    if args.scope == 'json':
        for f in data_files(args.files):
            data, indent = load_json(f)
            todo = []

            def cb(c, k, v, p):
                if is_loc(v) and v.get('de') and not v.get('en'):
                    todo.append((v['de'], lambda en, v=v: v.__setitem__('en', en)))
                elif k in TEXT_FIELDS and isinstance(v, str) and ' ' in v.strip():
                    def wrap(en, c=c, k=k, v=v):
                        c[k] = {'de': v, 'en': en}
                    todo.append((v, wrap))
            walk(data, cb)
            if args.limit:
                todo = todo[:max(0, args.limit - total_done)]
            if not todo:
                continue
            print(f'{rel(f)}: {len(todo)} Texte')
            done, failed = translate_batches(todo, g, args.model, words)
            if done:
                save_json(f, data, indent)
            total_done, total_failed = total_done + done, total_failed + failed
            if args.limit and total_done >= args.limit:
                break
    else:
        if not os.path.exists(PO_EN):
            print('Keine Game.po – erst "Lokalisierung.cmd sammeln".')
            return 1
        lines, entries = po_read(PO_EN)
        todo = []
        for e in entries:
            if not e.get('msgstr'):
                def setter(en, e=e):
                    lines[e['msgstr_line']] = f'msgstr "{po_escape(en)}"'
                todo.append((po_unescape(e['msgid']), setter))
        todo = todo[:args.limit] if args.limit else todo
        total_done, total_failed = translate_batches(todo, g, args.model, words)
        with open(PO_EN, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines))
    print(f'Fertig: {total_done} übersetzt, {total_failed} offen (Regel verletzt oder Fehler).')
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check')
    c.add_argument('--strict', action='store_true', help='Fehlercode auch bei Lücken')
    t = sub.add_parser('translate')
    t.add_argument('--scope', choices=['json', 'po'], default='json')
    t.add_argument('--files', help='nur passende Dateien, z. B. "Content/Data/Spells/Katalog/*"')
    t.add_argument('--limit', type=int, default=0)
    t.add_argument('--model', default='qwen3.5:9b')
    args = ap.parse_args()
    sys.exit(cmd_check(args) if args.cmd == 'check' else cmd_translate(args))


if __name__ == '__main__':
    main()
