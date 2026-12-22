"""Lässt die lokale KI (Claude Code gegen Ollama) PLAN.md Schritt für Schritt abarbeiten – mit Live-Anzeige.

Warum Schritt für Schritt: Kleine Modelle (qwen3.5:9b) hören bei einem langen Auftrag oft nach der ersten
Ankündigung auf. Einzeln (ein Schritt pro Aufruf) arbeiten sie zuverlässig (Test 02.12.2026: 4/4 Schritte).

Was dieses Skript macht:
- sucht in PLAN.md alle offenen Schritte "- [ ] N." ohne 🧠 (die macht Claude selbst)
- ruft für jeden Schritt `claude -p` mit dem lokalen Modell auf und zeigt live, was die KI tut
  (liest, schreibt, prüft) – im Fenster und in .lokal/live.txt
- prüft danach, ob sich wirklich eine Datei geändert hat (sonst einmal wiederholen)
- hakt den Schritt selbst in PLAN.md ab (die KI soll PLAN.md nicht anfassen)

Aufruf (über Lokal-Plan-Live.cmd mit Fenster oder Lokal-Plan-Abarbeiten.cmd ohne, beide setzen die Umgebung):
    python Scripts/Tools/lokal_plan.py [--model qwen3.5:9b] [--steps 6,7] [--max-turns 40]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "PLAN.md"
LOGDIR = ROOT / ".lokal"
LIVE = LOGDIR / "live.txt"

ALLOWED = [
    "Read", "Edit", "Write", "Grep", "Glob",
    "Bash(Scripts/Tools/Build-Kurz.cmd)", "Bash(./Scripts/Tools/Build-Kurz.cmd)",
    "Bash(python Scripts/Tools/validate_data.py:*)",
    "Bash(python Scripts/Tools/validate_combat.py:*)",
    "Bash(python Scripts/Tools/validate_spells.py:*)",
    "Bash(python Scripts/Tools/validate_appearance.py:*)",
    "Bash(python Scripts/Tools/runen_umbau.py:*)",
    "Bash(git diff:*)", "Bash(git status:*)",
]

STEP_RE = re.compile(r"^- \[ \] (\d+[a-z]?)\. (.*)$")

PROMPT = (
    "Du arbeitest im Projekt Ewigfels (Spiel Nocturna, Unreal Engine 5.8). "
    "Erledige NUR Schritt {n} aus PLAN.md, sonst nichts. Lies dazu PLAN.md (Schritt {n} und alles, worauf er verweist, "
    "z. B. Tabellen) und die im Schritt genannte Datei bzw. Vorlage. "
    "Antworte nicht mit einer Ankündigung, sondern rufe sofort die Werkzeuge auf (Read, dann Edit oder Write). "
    "Ändere PLAN.md NICHT, das Abhaken macht das Skript. "
    "Nennt der Schritt eine Prüfung, führe sie aus und behebe Fehler (höchstens zweimal). "
    "Build-Prüfung: ./Scripts/Tools/Build-Kurz.cmd (dauert mehrere Minuten, zeigt nur Fehlerzeilen). "
    "Meldet sie EDITOR OFFEN, ist das kein Fehler: dann als letzte Zeile FERTIG {n} BUILD OFFEN. "
    "Zum Schluss nur eine Zeile: FERTIG {n} oder PROBLEM: <Grund>."
)


class Live:
    """Gibt Zeilen im Fenster aus und schreibt sie gleichzeitig nach .lokal/live.txt."""

    def __init__(self) -> None:
        LOGDIR.mkdir(exist_ok=True)
        self.f = LIVE.open("w", encoding="utf-8")

    def say(self, text: str) -> None:
        line = f"{time.strftime('%H:%M:%S')}  {text}"
        try:
            print(line, flush=True)
        except UnicodeEncodeError:
            print(line.encode("ascii", "replace").decode(), flush=True)
        self.f.write(line + "\n")
        self.f.flush()


def short(value, limit=90) -> str:
    s = str(value).replace("\n", " ").strip()
    return s if len(s) <= limit else s[: limit - 1] + "…"


def describe_tool(name: str, inp: dict) -> str:
    path = inp.get("file_path") or inp.get("path") or ""
    rel = path.replace(str(ROOT), "").lstrip("\\/") if path else ""
    if name == "Read":
        return f"liest      {rel}"
    if name == "Write":
        return f"schreibt   {rel} (neu, {len(inp.get('content', ''))} Zeichen)"
    if name == "Edit":
        return f"ändert     {rel}"
    if name in ("Grep", "Glob"):
        return f"sucht      {short(inp.get('pattern', ''), 60)}"
    if name == "Bash":
        return f"führt aus  {short(inp.get('command', ''), 70)}"
    return f"{name} {short(inp, 60)}"


def open_steps(only: set[str] | None) -> list[tuple[str, str]]:
    steps = []
    for line in PLAN.read_text(encoding="utf-8").splitlines():
        m = STEP_RE.match(line)
        if not m or "🧠" in line:
            continue
        if only and m.group(1) not in only:
            continue
        steps.append((m.group(1), m.group(2)))
    return steps


def tick(n: str, note: str = "") -> None:
    text = PLAN.read_text(encoding="utf-8")
    text = re.sub(rf"^- \[ \] {re.escape(n)}\. (.*)$", lambda m: f"- [x] {n}. {m.group(1)}{note}", text, count=1, flags=re.M)
    PLAN.write_text(text, encoding="utf-8")


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


def work_state() -> str:
    """Fingerabdruck des Arbeitsordners nach INHALT (ohne PLAN.md).

    `git status` allein reicht nicht: Ändern zwei Schritte dieselbe Datei, sieht die Statusliste gleich aus.
    """
    h = hashlib.sha256(git("diff", "HEAD", "--binary", "--no-ext-diff", "--", ".", ":(exclude,top)PLAN.md"))
    for name in sorted(git("ls-files", "--others", "--exclude-standard", "-z").split(b"\0")):
        path = ROOT / os.fsdecode(name)
        if name and name != b"PLAN.md" and path.is_file():
            h.update(b"\0" + name + b"\0" + path.read_bytes())
    return h.hexdigest()


def run_step(live: Live, n: str, model: str, max_turns: int, step_start: str) -> tuple[bool, str]:
    """step_start = Stand vor dem ersten Versuch, damit ein zweiter Versuch fertige Arbeit nur bestätigen darf."""
    before = work_state()
    plan_before = PLAN.read_text(encoding="utf-8")
    exe = shutil.which("claude") or "claude"
    cmd = [exe, "-p", PROMPT.format(n=n), "--model", model, "--max-turns", str(max_turns),
           "--permission-mode", "acceptEdits", "--output-format", "stream-json", "--verbose",
           "--allowedTools", *ALLOWED]
    # Ein Unreal-Build dauert länger als das normale 2-Minuten-Limit von Claude Code
    env = {**os.environ, "BASH_DEFAULT_TIMEOUT_MS": "1800000", "BASH_MAX_TIMEOUT_MS": "1800000"}
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    final = ""
    assert proc.stdout
    for raw in proc.stdout:
        raw = raw.strip()
        if not raw:
            continue
        try:
            ev = json.loads(raw)
        except json.JSONDecodeError:
            live.say(f"   ! {short(raw)}")
            continue
        if ev.get("type") == "assistant":
            for block in (ev.get("message") or {}).get("content") or []:
                if block.get("type") == "text" and block.get("text", "").strip():
                    live.say(f"   KI: {short(block['text'])}")
                elif block.get("type") == "tool_use":
                    live.say(f"   >> {describe_tool(block.get('name', ''), block.get('input') or {})}")
        elif ev.get("type") == "user":
            for block in (ev.get("message") or {}).get("content") or []:
                if block.get("type") == "tool_result" and block.get("is_error"):
                    live.say(f"   !! Fehler: {short(block.get('content'), 80)}")
        elif ev.get("type") == "result":
            final = str(ev.get("result") or "").strip()
    proc.wait()

    # PLAN.md gehört dem Skript: Änderungen der KI daran zurücknehmen
    if PLAN.read_text(encoding="utf-8") != plan_before:
        PLAN.write_text(plan_before, encoding="utf-8")
        live.say("   (PLAN.md-Änderung der KI zurückgenommen)")
    after = work_state()
    confirmed = after != step_start and "FERTIG" in final.upper()
    ok = (after != before or confirmed) and "PROBLEM" not in final.upper()
    return ok, final


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=os.environ.get("MODELL", "qwen3.5:9b"))
    ap.add_argument("--steps", default="")
    ap.add_argument("--max-turns", type=int, default=40)
    args = ap.parse_args()
    only = {s.strip() for s in args.steps.split(",") if s.strip()} or None

    live = Live()
    if not PLAN.exists():
        live.say("Keine PLAN.md gefunden.")
        return 2
    steps = open_steps(only)
    live.say(f"Lokale KI ({args.model}) – {len(steps)} Schritt(e): {', '.join(n for n, _ in steps) or 'keine'}")
    summary = []
    for n, title in steps:
        live.say("")
        live.say(f"=== Schritt {n}: {short(title, 70)}")
        start = time.time()
        step_start = work_state()
        ok, final = run_step(live, n, args.model, args.max_turns, step_start)
        if not ok:
            live.say("   … keine Änderung oder Problem, ein zweiter Versuch")
            ok, final = run_step(live, n, args.model, args.max_turns, step_start)
        secs = time.time() - start
        if ok:
            tick(n, " ⚠️ Build offen" if "BUILD OFFEN" in final.upper() else "")
        live.say(f"   {'OK' if ok else 'NICHT GESCHAFFT'} nach {secs:.0f} s – {short(final, 70)}")
        summary.append(f"{n}:{'ok' if ok else 'fehler'}:{secs:.0f}s")
    live.say("")
    live.say("ZUSAMMENFASSUNG " + " ".join(summary))
    return 0 if all(":ok:" in s for s in summary) else 1


if __name__ == "__main__":
    sys.exit(main())
