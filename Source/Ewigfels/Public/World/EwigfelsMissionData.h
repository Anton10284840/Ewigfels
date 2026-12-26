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
	float WalkSpeed = 330.f;
	/** Führt den Spieler: läuft die Punkte ab und wartet, wenn er zurückbleibt. */
	TArray<FVector> Path;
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

struct EWIGFELS_API FEwigfelsMissionProp
{
	FName Id;
	/**
	 * moth (flattert, muss gefangen werden), lantern (wird angezündet), runes (Trittplatten in der richtigen Reihenfolge),
	 * item (liegt da, wird mitgenommen) oder runner (läuft im Kreis durch spots, fliegt nach dem Fangen nach home).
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
	TArray<FName> Stages;
	FString If;
};

struct EWIGFELS_API FEwigfelsMissionZone
{
	FString Target;
	FVector Location = FVector::ZeroVector;
	float Radius = 300.f;
	TArray<FName> Stages;
	FString If;
};

struct EWIGFELS_API FEwigfelsMissionEnemy
{
	FName Creature;
	FVector Location = FVector::ZeroVector;
	/** Erscheint erst, wenn alle Gegner mit kleinerer Welle besiegt sind. */
	int32 Wave = 0;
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
	/** So lange wirkt die vorige Etappe nach (Laterne brennt, Nebel reißt auf). */
	float Delay = 0.f;
	/** Nebeldichte der Karte × diesem Wert. */
	float Fog = 1.f;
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
	TArray<FEwigfelsMissionZone> Zones;
	TArray<FEwigfelsMissionEnemy> Enemies;
	TMap<FName, FEwigfelsMissionStage> Stages;
	/** Zeilen im Abschluss-Fenster (Gegenstände, Siegel). Erfahrung und Gold kommen aus der Quest. */
	TArray<FText> RewardLines;

	const FEwigfelsMissionProp* FindProp(FName Id) const { return Props.FindByPredicate([Id](const FEwigfelsMissionProp& P) { return P.Id == Id; }); }

	static bool IsInStage(const TArray<FName>& Stages, FName Stage) { return !Stage.IsNone() && (Stages.Num() == 0 || Stages.Contains(Stage)); }

	/** Liest eine Missions-JSON. false + Fehlertext bei kaputten Daten. */
	static bool Parse(const FString& JsonText, FEwigfelsMissionDef& Out, FString& OutError);

	/** Alle Dateien aus Content/Data/World/Missionen (einmal geladen). nullptr = für diese Quest ist noch keine Welt gebaut. */
	static const FEwigfelsMissionDef* Find(FName QuestId);
};
