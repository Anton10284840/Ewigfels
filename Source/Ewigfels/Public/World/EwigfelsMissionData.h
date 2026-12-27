// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "UObject/SoftObjectPath.h"

class FJsonObject;

/**
 * Welt einer Mission als Daten: Content/Data/World/Missionen/<QuestId>.json (Format: docs/QUEST_FORMAT.md §7).
 * Die Quest-JSON sagt, WAS zu tun ist, diese Datei sagt, WO: Kulisse, Figuren, Dinge zum Anfassen, Zielzonen, Gegner.
 * Jedes Teil gehört zu Etappen ("stages", leer = ganze Mission). Orte in cm, Weltkoordinaten.
 */
struct EWIGFELS_API FEwigfelsMissionPart
{
	FName Shape = TEXT("cube");
	FSoftObjectPath Mesh;
	FSoftObjectPath Material;
	FLinearColor Color = FLinearColor(0.2f, 0.2f, 0.2f);
	/** > 0 = leuchtet. */
	float Glow = 0.f;
	FTransform Transform;
	bool bCollision = true;
	/** Fensterscheiben lassen das Licht durch. */
	bool bShadow = true;
	/** Kreist um Transform: Halbachsen x, y in cm, Sekunden je Runde (z). z = 0: steht. */
	FVector Circle = FVector::ZeroVector;
	/** Platz auf dem Kreis zu Beginn, 0..1. */
	float Phase = 0.f;
	/** Schweben: cm auf und ab. */
	float Bob = 0.f;
	/** Dreht sich um die Senkrechte, Grad je Sekunde. */
	float Spin = 0.f;
	TArray<FName> Stages;
	/** Nur da, wenn diese Bedingung beim Betreten der Etappe stimmt ("flag:Tower_Moosgrund"). Leer = immer. */
	FString If;

	bool Moves() const { return Circle.Z > 0.f || Bob > 0.f || Spin != 0.f; }
};

struct EWIGFELS_API FEwigfelsMissionLight
{
	FVector Location = FVector::ZeroVector;
	FLinearColor Color = FLinearColor::White;
	float Lumens = 800.f;
	float Radius = 900.f;
	/** Pitch, Yaw, Roll. Zählt nur mit Cone. */
	FRotator Rotation = FRotator::ZeroRotator;
	/** > 0 = Scheinwerfer mit diesem halben Öffnungswinkel in Grad (Sonne durchs Fenster). */
	float Cone = 0.f;
	bool bShadow = false;
	/** Wie stark das Licht im Dunst sichtbar wird. */
	float Haze = 1.f;
	TArray<FName> Stages;
	FString If;
};

/** Eine Aufgabe im Tagesablauf einer Figur: hingehen, etwas tun, weiter zur nächsten. Nach der letzten von vorn. */
struct EWIGFELS_API FEwigfelsNpcTask
{
	/** Tätigkeit aus Taetigkeiten.json, "Zuhause" = im Haus verschwinden. */
	FName Activity;
	/** Weg dorthin (ab der vorigen Aufgabe), letzter Punkt = der Platz. Leer = bleibt, wo sie ist. */
	TArray<FVector> Path;
	/** Blickrichtung dort. */
	bool bTurn = false;
	float Yaw = 0.f;
	/** So lange, zufällig dazwischen (s). */
	float SecondsMin = 8.f;
	float SecondsMax = 14.f;
	/** "day", "night" oder leer: sonst geht sie hier nur vorbei. */
	FName Time;
	/** Trifft sich hier mit dieser Person: wartet kurz auf sie und schaut sie an. */
	FName With;
	/** Kleines Gespräch mit With (Gerede.json, kind "scene"), das der Spieler mithört. */
	FName Scene;
};

struct EWIGFELS_API FEwigfelsMissionNpc
{
	/** = Sprecher-ID in der .sud und NPC-ID in WorldState.json. Marker heißt "NPC_<Id>". Mehrere Einträge je Id erlaubt (andere Etappe, anderer Ort). */
	FName Id;
	FText Name;
	/** SUDS-Skript. Leer = nur Statist. */
	FName Dialogue;
	/** Erst ansprechbar, wenn dieses Ziel derselben Etappe erledigt ist. */
	FName After;
	FVector Location = FVector::ZeroVector;
	float Yaw = 0.f;
	bool bGround = false;
	/** 1 = erwachsen. */
	float Height = 1.f;
	float WalkSpeed = 220.f;
	/** Führt den Spieler: läuft die Punkte ab und wartet, wenn er zurückbleibt. */
	TArray<FVector> Path;
	/** Spaziert die Punkte im Kreis ab, statt zu führen. */
	bool bLoop = false;
	/** Tagesablauf. Hat Vorrang vor bLoop, beginnt erst, wenn Path abgelaufen ist. */
	TArray<FEwigfelsNpcTask> Routine;
	/** Rolle für kurze Sätze ("buerger", "schueler" …, Gerede.json) und Stimme der Aufnahme ("f"/"m"). */
	FName Role;
	FName Voice;
	TArray<FName> Stages;
	FString If;

	// Aussehen aus dem Katalog des Charakter-Editors (leer = Standard)
	FName BodyType;
	FName Face;
	FName Hair;
	FName Beard;
	FString HairColor;
	FString SkinColor;
	/** Kein Mensch: dieses feste Mesh, bewegt wie eine Kreatur (sprechender Teekessel). */
	FSoftObjectPath Mesh;
	FName Motion;
	/** Slot → (Teil, Farbe). */
	TMap<FName, TPair<FName, FString>> Outfit;

	/** Liest eine Figur (Missionen und Leute in Laeden.json, gleiches Format). */
	static FEwigfelsMissionNpc Parse(const TSharedPtr<FJsonObject>& O, FString& OutError);
};

/** Mehrere Lichter gehören zusammen: Erst wenn alle brennen, zählt das Quest-Ziel (einmal). Props verweisen mit "puzzle" darauf. */
struct EWIGFELS_API FEwigfelsMissionPuzzle
{
	FName Id;
	FName Report = TEXT("interact");
	FString Target;
	/** > 0: So viele Sekunden nach dem ersten müssen alle brennen, sonst gehen sie wieder aus. */
	float Seconds = 0.f;
	/** Zeit abgelaufen. */
	FText Fail;
	/** Geschafft. */
	FText Solved;
	/** Tipp nach mehreren Fehlversuchen. */
	FText Hint;
};

struct EWIGFELS_API FEwigfelsMissionProp
{
	FName Id;
	/**
	 * moth (flattert, muss gefangen werden), lantern (wird angezündet), runes (Trittplatten in der richtigen Reihenfolge),
	 * item (liegt da, wird mitgenommen), runner (läuft im Kreis durch spots, fliegt nach dem Fangen nach home)
	 * oder rift (Riss der Ur-Rune: berühren löst spell aus, lädt sich wieder auf).
	 */
	FName Kind = TEXT("lantern");
	/** Meldung ans Questsystem, wenn fertig. */
	FName Report = TEXT("interact");
	FString Target;
	FName Marker;
	FText Prompt;
	/** Ein Ort je Versuch: der Falter flüchtet, die Laterne braucht nur einen. */
	TArray<FVector> Spots;
	/** Nur runes: falsche Platten. Wer drauftritt, rutscht zum Start der Etappe zurück. */
	TArray<FVector> Wrong;
	/** Nur runes: Zeichen auf den Platten, reihum erst für spots, dann für wrong. Leer = schlichte Scheiben. */
	TArray<FSoftObjectPath> PlateMeshes;
	/** > 0: Vorher wird im Fenster eine Rune mit so vielen Strichen nachgezeichnet. */
	int32 Strokes = 0;
	float Yaw = 0.f;
	/** Nur runner: Tempo in cm/s und der Platz, an den er gehört. */
	float Speed = 230.f;
	FVector Home = FVector::ZeroVector;
	/** So oft drücken bis fertig. */
	int32 Steps = 1;
	/** Hinweis nach jedem Versuch. */
	TArray<FText> Says;
	bool bGround = false;
	/** Laternen-Modell (Fuß am Ort). Leer = nur die leuchtende Flamme. */
	FSoftObjectPath Mesh;
	/** Höhe der Flamme über dem Ort. */
	float FlameHeight = 0.f;
	/** Erst da, wenn dieses Ziel derselben Etappe erledigt ist. */
	FName After;
	/** Gehört zu diesem Verbund (FEwigfelsMissionPuzzle). */
	FName Puzzle;
	/** Nur Verbund: Benutzen schaltet diese Nachbarn mit um (an/aus). Leer = einfach anzünden. */
	TArray<FName> Links;
	/** Nur Verbund: brennt schon zu Beginn. */
	bool bLit = false;
	/** Nur rift: dieser Zauber bricht beim Berühren aus, danach lädt der Riss Recharge Sekunden. */
	FName Spell;
	float Recharge = 20.f;
	/** Nur rift: So oft versagt die Kraft zuerst (feste Stelle, kein Zufall). Der Riss flackert dann sichtbar. */
	int32 Fizzles = 0;
	/** Nur runes: Sekunden je vorgezeigtem Zeichen. */
	float Beat = 0.7f;
	/** Nur runes: Falsche Platten flackern rot dazwischen. */
	bool bFakes = false;
	TArray<FName> Stages;
	FString If;
};

struct EWIGFELS_API FEwigfelsMissionZone
{
	FString Target;
	FVector Location = FVector::ZeroVector;
	float Radius = 300.f;
	/** Zählt erst, wenn dieses Ziel derselben Etappe erledigt ist. */
	FName After;
	TArray<FName> Stages;
	FString If;
};

struct EWIGFELS_API FEwigfelsMissionEnemy
{
	FName Creature;
	FVector Location = FVector::ZeroVector;
	/** Erscheint erst, wenn alle Gegner mit kleinerer Welle besiegt sind. */
	int32 Wave = 0;
	/** Erscheint erst, wenn dieses Ziel derselben Etappe erledigt ist. */
	FName After;
	/** Nachschub: kommt nach Respawn Sekunden wieder, bis dieses Ziel erledigt ist. */
	FName Until;
	float Respawn = 6.f;
	/** Farbiger Schild ("kraft", "kontrolle", "schaden"). Leer = wie bei der Kreatur. */
	FString Ward;
	TArray<FName> Stages;
	FString If;
};

struct EWIGFELS_API FEwigfelsMissionStage
{
	/** Spieler beim Betreten hierhin setzen (mit Schwarzblende). Sonst bleibt er, wo er ist. */
	bool bHasSpawn = false;
	FVector Spawn = FVector::ZeroVector;
	float SpawnYaw = 0.f;
	bool bGround = false;
	/** Startpunkt nur nach einer Niederlage oder beim Laden, nicht beim normalen Weiterspielen. */
	bool bCheckpoint = false;
	/** Andere Spielfigur in dieser Etappe ("Kind"), None = die eigene. */
	FName Figure;
	/** false = eigene Zauber gehen hier noch nicht, nur Risse. */
	bool bMagic = true;
	/** So lange wirkt die vorige Etappe nach (Laterne brennt, Nebel reißt auf). */
	float Delay = 0.f;
	/** Nebeldichte der Karte × diesem Wert. */
	float Fog = 1.f;
	/** Licht dieser Uhrzeit (Himmel.json), < 0 = Licht der Karte. */
	float Hour = -1.f;
	/** Wer tiefer fällt, kommt zurück zum Startpunkt der Etappe. */
	float RescueZ = -100000.f;
	/** Hinweis kurz nach dem Betreten. */
	FText Say;
};

struct EWIGFELS_API FEwigfelsMissionDef
{
	FName QuestId;
	/** Kartenname ohne Pfad. */
	FString Map;
	/** Ordner der importierten SUDS-Skripte. */
	FString DialoguePath;
	TArray<FEwigfelsMissionPart> Scenery;
	TArray<FEwigfelsMissionLight> Lights;
	TArray<FEwigfelsMissionNpc> Npcs;
	TArray<FEwigfelsMissionProp> Props;
	TArray<FEwigfelsMissionPuzzle> Puzzles;
	TArray<FEwigfelsMissionZone> Zones;
	TArray<FEwigfelsMissionEnemy> Enemies;
	TMap<FName, FEwigfelsMissionStage> Stages;
	/** Zeilen im Abschluss-Fenster (Gegenstände, Siegel). Erfahrung und Gold kommen aus der Quest. */
	TArray<FText> RewardLines;

	const FEwigfelsMissionProp* FindProp(FName Id) const { return Props.FindByPredicate([Id](const FEwigfelsMissionProp& P) { return P.Id == Id; }); }
	const FEwigfelsMissionPuzzle* FindPuzzle(FName Id) const { return Puzzles.FindByPredicate([Id](const FEwigfelsMissionPuzzle& P) { return P.Id == Id; }); }

	static bool IsInStage(const TArray<FName>& Stages, FName Stage) { return !Stage.IsNone() && (Stages.Num() == 0 || Stages.Contains(Stage)); }

	/** Liest eine Missions-JSON. false + Fehlertext bei kaputten Daten. */
	static bool Parse(const FString& JsonText, FEwigfelsMissionDef& Out, FString& OutError);

	/** Alle Dateien aus Content/Data/World/Missionen (einmal geladen). nullptr = für diese Quest ist noch keine Welt gebaut. */
	static const FEwigfelsMissionDef* Find(FName QuestId);
};
