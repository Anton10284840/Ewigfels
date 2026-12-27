// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Quest/EwigfelsQuestTypes.h"
#include "EwigfelsMissionDirector.generated.h"

class AEwigfelsCharacter;
class AEwigfelsTestArena;
class AExponentialHeightFog;
class UEwigfelsQuestSubsystem;
class UPointLightComponent;
class UStaticMeshComponent;
struct FEwigfelsMissionDef;
struct FEwigfelsMissionStage;

/** Einblendung in der Bildmitte: Mission beginnt bzw. ist geschafft. */
struct EWIGFELS_API FEwigfelsMissionBanner
{
	FText Kicker;
	FText Title;
	TArray<FText> Lines;
	bool bComplete = false;
	float Seconds = 5.f;
	/** Echtzeit, ab der sie zu sehen ist. < 0 = wartet noch. */
	float Start = -1.f;
};

/**
 * Macht aus einer Quest eine spielbare Mission: baut je Etappe Kulisse, Figuren, Dinge, Gegner und Nebel auf, setzt den
 * Spieler an den Startpunkt und meldet Zielzonen und Steuerungs-Übung ans Questsystem.
 * Vergleicht nur Quest-Stand und aufgebaute Etappe, darum funktionieren Laden, Überspringen und Neustart von selbst.
 * Orte und Figuren: Content/Data/World/Missionen/<QuestId>.json (docs/QUEST_FORMAT.md §7). Der GameMode setzt ihn in die Karte.
 *
 * Startet beim Spielbeginn den neuesten Spielstand dieser Karte oder ein neues Spiel (-NewGame erzwingt neu, -NoStory = aus).
 * Konsole: Ewigfels.Mission.Start M101 [Etappe] · Ewigfels.Mission.Skip
 */
UCLASS(Config = Game, NotPlaceable)
class EWIGFELS_API AEwigfelsMissionDirector : public AActor
{
	GENERATED_BODY()

public:
	AEwigfelsMissionDirector();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	/** Nur solange sich Kulisse bewegt (schwebende Teller, Lichtkrone). */
	virtual void Tick(float DeltaSeconds) override;

	static AEwigfelsMissionDirector* Find(const UWorld* World);

	/** Beim Spielstart Spielstand laden bzw. neues Spiel beginnen. */
	UPROPERTY(Config, EditAnywhere, Category = "Ewigfels|Mission")
	bool bAutoStartStory = true;

	// --- Aktionen (nur Server) ---

	/** Mission (neu) beginnen, wahlweise bei einer Etappe. */
	bool StartMission(FName QuestId, FName InStageId = NAME_None);

	/** Alle Pflichtziele der laufenden Etappe abhaken. */
	void SkipStage();

	/** Zurück zum Startpunkt der Etappe (falsche Rune auf der Treppe). */
	void ReturnToStageStart();

	/** Kurzer Hinweis für alle Spieler. */
	void Say(const FText& Text, float Seconds);

	// --- Abfragen (Figuren, HUD) ---

	bool IsMissionActive() const { return !MissionId.IsNone(); }
	FName GetMissionId() const { return MissionId; }
	FName GetStageId() const { return StageId; }

	/** Offenes Ziel dieser Art in der aufgebauten Etappe? */
	bool HasOpenObjective(FName Kind, const FString& Target) const;
	bool IsObjectiveDone(FName ObjectiveId) const;

	/** Wo liegt der Wegpunkt? (Figur "NPC_<Id>", Ding oder Zielzone) */
	bool GetMarkerLocation(FName Marker, FVector& OutLocation) const;

	/** Steuerungs-Übung: Bit 0 gelaufen, 1 gesprungen, 2 ausgewichen. */
	uint8 GetTutorialMask() const { return TutorialMask; }
	bool IsTutorialOpen() const;

	/** Aktuelle Einblendung oder nullptr. OutAge = Sekunden seit Beginn. */
	const FEwigfelsMissionBanner* GetBanner(float& OutAge);

protected:
	UFUNCTION()
	void OnRep_Stage();

	UFUNCTION(NetMulticast, Reliable)
	void Multicast_Say(const FText& Text, float Seconds);

	/** Ziel eben geschafft: die eigene Spielfigur sagt etwas dazu (Gerede.json, hero_done). */
	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_ObjectiveDone(FName ObjectiveId);

	UPROPERTY(VisibleAnywhere, Category = "Ewigfels|Mission")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(ReplicatedUsing = OnRep_Stage)
	FName MissionId;

	UPROPERTY(ReplicatedUsing = OnRep_Stage)
	FName StageId;

	/** Erfüllte "if"-Bedingungen der Missions-Daten, beim Betreten der Etappe vom Server geprüft. */
	UPROPERTY(ReplicatedUsing = OnRep_Stage)
	TArray<FString> MetConditions;

private:
	/** Gehört das Teil in die laufende Etappe (und stimmt seine Bedingung)? */
	bool IsHere(const TArray<FName>& Stages, const FString& If) const;
	void CheckConditions(const FEwigfelsMissionDef* Def);
	/** Gegner der Etappe, Welle für Welle. */
	void SpawnEnemies(const FEwigfelsMissionDef& Def);
	/** Figur (Kind/eigene) und Zaubersperre der Etappe an alle Spieler geben, auch an später dazugekommene. */
	void SyncPlayers(const FEwigfelsMissionStage* Stage);
	/** Dinge der Etappe, auch solche, die erst nach einem Ziel erscheinen ("after"). */
	void SpawnProps(const FEwigfelsMissionDef& Def);
	/** Ist das Ziel aus "after" erledigt (oder keins gesetzt)? */
	bool IsUnlocked(FName After) const { return After.IsNone() || IsObjectiveDone(After); }
	void Update();
	/** Spielstand laden oder neues Spiel. false = Figur ist noch nicht da. */
	bool Boot();
	void ApplyStage(FName NewMission, FName NewStage);
	void SpawnStageActors(const FEwigfelsMissionDef* Def);
	void CheckZones(const FEwigfelsMissionDef& Def);
	void CheckTutorial();
	void CheckRescue(const FEwigfelsMissionDef& Def);
	/** Läuft gerade ein Gespräch oder der Charakter-Editor? Dann nicht umbauen. */
	bool IsAnyPlayerBusy() const;
	TArray<AEwigfelsCharacter*> GetPlayers() const;
	void FadePlayers(bool bOut) const;
	/** An den Startpunkt der Etappe setzen (hat sie keinen: letzter davor). false = es gibt keinen. */
	bool TeleportToStage(const FEwigfelsMissionDef& Def, FName InStageId);
	void TeleportToPlayerStart();
	void PlacePlayer(AEwigfelsCharacter* Player, const FVector& Floor, float Yaw, bool bGround, int32 Index) const;
	FVector FindFloor(const FVector& Location) const;
	void SetArenaPaused(bool bPaused);

	void StartFog(float Scale, float Hour);
	void UpdateFog();
	void QueueMissionBanner(FName QuestId, bool bComplete, const FEwigfelsQuestRewards* Rewards);

	UFUNCTION()
	void HandleQuestEvent(FName QuestId, EEwigfelsQuestEvent Event, FName StageOrObjective);

	UFUNCTION()
	void HandleQuestRewarded(FName QuestId, const FEwigfelsQuestRewards& Rewards);

	UEwigfelsQuestSubsystem* GetQuests() const;
	const FEwigfelsQuestProgress* GetProgress() const;

	/** Definition der laufenden Mission (Ziele nachschlagen, ohne sie jedes Mal zu kopieren). */
	UPROPERTY(Transient)
	FEwigfelsQuestDef Quest;

	/** Kulisse und Lichter, gleiche Reihenfolge wie in den Daten (leer = in dieser Etappe nicht da). */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> SceneryParts;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UPointLightComponent>> LightParts;

	/** Figuren, Dinge und Gegner nach Listenplatz in den Daten. */
	UPROPERTY(Transient)
	TMap<int32, TObjectPtr<AActor>> Npcs;

	UPROPERTY(Transient)
	TMap<int32, TObjectPtr<AActor>> Props;

	UPROPERTY(Transient)
	TMap<int32, TObjectPtr<AActor>> Enemies;

	/** Nachschub: Listenplatz → besiegt gesehen um. */
	TMap<int32, float> FallenAt;

	TWeakObjectPtr<AExponentialHeightFog> FogActor;
	float FogBase = 0.f;
	float LightHour = -1.f;
	float FogFrom = 1.f;
	float FogTo = 1.f;
	float FogScale = 1.f;
	float FogStart = 0.f;

	TArray<FEwigfelsMissionBanner> Banners;
	/** Kulisse gehört zu dieser Mission. */
	FName BuiltMission;

	bool bBooted = false;
	bool bFading = false;
	float ChangeSeenAt = -1.f;
	float SwitchAt = 0.f;
	float SayAt = -1.f;
	FText PendingSay;

	uint8 TutorialMask = 0;
	float TutorialDistance = 0.f;
	TMap<TWeakObjectPtr<AActor>, FVector> LastLocations;
	TSet<TWeakObjectPtr<AActor>> DeadPlayers;

	FTimerHandle UpdateTimer;
	FTimerHandle FogTimer;
};
