# Bekannte Fallen (kurz, eine Zeile je Falle)

Neue Falle gefunden? Hier eintragen (`/handoff` erinnert daran). Format: **Thema** – Problem → Lösung.

## Unreal / C++
- **UObject-Zeiger** – ohne `UPROPERTY()` räumt der GC das Objekt weg → Absturz später. → Immer `UPROPERTY()` + `TObjectPtr<>`.
- **Tick** – Actors/Komponenten ticken sonst jeden Frame. → `PrimaryActorTick.bCanEverTick = false` als Standard, Timer statt Tick.
- **Header** – volle Includes im Header verlängern Builds. → Forward Declarations im `.h`, Include im `.cpp`; `*.generated.h` immer zuletzt.
- **Timer/Delegates** – laufen nach Zerstörung weiter → in `EndPlay` lösen.
- **Editor offen** – Live Coding sperrt die DLLs, Build schlägt fehl. → Vor `Build-Ewigfels.ps1`/`Build-Kurz.cmd` Editor schließen.
- **UnrealBuildTool** – `UnrealBuildTool.exe` direkt will ein systemweites .NET 10. → Immer über `Build.bat` bauen.
- **SUDS** – `operator<<` für `FSUDSGlobalState` fehlt (LNK2019). → Nur die Variablen-Map serialisieren.
- **Mehrspieler** – Werte auf dem Client ändern = Desync. → Nur mit `HasAuthority()`, Clients per Server-RPC.

## Daten / Werkzeuge
- **Zauber-Katalog** – `Content/Data/Spells/Katalog/` lädt der C++-Lader absichtlich nicht (nur Design-Daten). → Kampfwerte in `Content/Data/Spells/*.json`.
- **WEISEN_KATALOG.md** – wird erzeugt, Handänderungen gehen verloren. → `validate_spells.py --write-doc`.
- **Lokale KI** – `gemma4:12b` benutzt in Claude Code keine Werkzeuge (Test 02.12.). → `qwen3.5:9b`.
- **Engine-Pfad** – alte Doku nennt `D:\Epic`, der PC hat nur C:. → `C:\Program Files\Epic Games\UE_5.8`.
- **.claudeignore** – wird von Claude Code nicht gelesen. → Sperren in `.claude/settings.json` → `permissions.deny`.
