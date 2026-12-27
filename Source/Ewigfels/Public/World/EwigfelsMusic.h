// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "EwigfelsMusic.generated.h"

class UAudioComponent;
class USoundBase;
struct FStreamableHandle;

struct EWIGFELS_API FEwigfelsMusicTrack
{
	float Volume = 0.5f;
	float Fade = 3.f;
	bool bLoop = true;
	FSoftObjectPath Asset;
};

/** Was an einem Ort (oder in einer Mission) zu hören ist. Ohne Nacht-Angabe gilt der Tag immer. */
struct EWIGFELS_API FEwigfelsMusicPlace
{
	/** Name der Zone oder Wortteil der Karte. Bei Missionen: Kennung der Mission. */
	FName Id;
	/** Nur Missionen: Anfang der Etappen-Kennung, leer = alle. */
	FString Stage;
	FName Day;
	FName Night;
	TMap<FName, float> Loops;
	TMap<FName, float> NightLoops;
	bool bSilent = false;
};

/** Lage, aus der sich die Musik ergibt. */
struct EWIGFELS_API FEwigfelsMusicSituation
{
	bool bTitle = false;
	bool bCombat = false;
	bool bBoss = false;
	bool bNight = false;
	FName Quest;
	FString Stage;
	FName Zone;
	FString Map;
};

/** Content/Data/World/Musik.json */
struct EWIGFELS_API FEwigfelsMusicData
{
	TMap<FName, FEwigfelsMusicTrack> Tracks;
	TArray<FEwigfelsMusicPlace> Missions;
	TArray<FEwigfelsMusicPlace> Zones;
	TArray<FEwigfelsMusicPlace> Maps;
	FName Title, Combat, Boss, Victory, Discovery;

	static bool Parse(const FString& JsonText, FEwigfelsMusicData& Out, FString& OutError);
	static const FEwigfelsMusicData& Get();

	/** Reine Rechenfunktionen (getestet). Mission vor Zone vor Karte, nullptr = hier ist nichts eingetragen. */
	const FEwigfelsMusicPlace* PlaceFor(const FEwigfelsMusicSituation& S) const;
	FName TrackFor(const FEwigfelsMusicSituation& S) const;
};

/**
 * Hintergrundmusik: wählt das Stück nach Startbildschirm, Boss, Kampf, Mission, Zone und Karte und blendet über.
 * Meldet dem UEwigfelsSoundSubsystem auch die Umgebungsklänge des Orts. Rein lokal, nie repliziert. Fehlt ein Asset, bleibt es still.
 * Zone: Objekt im Level mit dem Tag "Klang.<Name>", seine Ausdehnung zählt.
 *
 * Konsole: Ewigfels.Musik (was läuft), Ewigfels.Musik <Stück> (zum Anhören), Ewigfels.Musik aus (wieder automatisch)
 */
UCLASS()
class EWIGFELS_API UEwigfelsMusicSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual TStatId GetStatId() const override;

	FName GetCurrentTrack() const { return Current; }
	/** Zum Anhören: spielt dieses Stück, NAME_None = wieder automatisch. */
	void SetForced(FName Track) { Forced = Track; }

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FZone
	{
		FName Id;
		FBox Box;
	};

	void Look(const APlayerController* PC);
	void LookForCombat(const APawn* Pawn, FEwigfelsMusicSituation& S);
	void PlayOnce(FName Track);
	USoundBase* SoundFor(FName Track) const;

	UPROPERTY()
	TMap<FName, TObjectPtr<UAudioComponent>> Players;

	TMap<FName, float> Loudness;
	TArray<FZone> Zones;
	TSet<FName> KnownZones;
	TSharedPtr<FStreamableHandle> Loaded;
	FName Current;
	FName Forced;
	double NextLook = 0.0;
	/** Weltzeit: so lange klingt der Kampf nach, damit die Musik bei kurzen Pausen nicht springt. */
	float CombatUntil = -1.f;
	float CombatSince = -1.f;
	float BossUntil = -1.f;
};
