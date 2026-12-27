// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "EwigfelsSound.generated.h"

class ACharacter;
class UAudioComponent;
class USoundAttenuation;
class USoundBase;
struct FEwigfelsSpellDef;
struct FStreamableHandle;
class AEwigfelsEnemy;
enum class EEwigfelsHitResult : uint8;
enum class EEwigfelsQuestEvent : uint8;

enum class EEwigfelsSoundGroup : uint8
{
	Effects,
	Ambience,
	Interface,
	Music
};

/** Ein Geräusch mit seinen Varianten (Content/Data/World/Klang.json). */
struct EWIGFELS_API FEwigfelsSoundDef
{
	EEwigfelsSoundGroup Group = EEwigfelsSoundGroup::Effects;
	float Volume = 1.f;
	float Pitch = 0.f;
	float Near = 400.f;
	float Far = 3000.f;
	float Gap = 0.05f;
	bool bLoop = false;
	TArray<FSoftObjectPath> Assets;
};

struct EWIGFELS_API FEwigfelsSoundData
{
	TMap<FName, FEwigfelsSoundDef> Sounds;
	/** Schritt-Geräusch → Wortteile im Namen des Bodens. Passt nichts: Stein. */
	TArray<TPair<FName, TArray<FString>>> Surfaces;

	/** Anfang des Siegelnamens → Klangfamilie, Anfang der Gegner-Kennung → Tierstimme. Erster Treffer zählt. */
	TArray<TPair<FString, FString>> Spells;
	TArray<TPair<FString, FString>> Voices;

	static bool Parse(const FString& JsonText, FEwigfelsSoundData& Out, FString& OutError);
	/** Klangfamilie eines Siegels: eigene Zuordnung, sonst erste Grundrune, sonst Hall. */
	FString FamilyFor(const FEwigfelsSpellDef& Spell) const;
	/** Tierstimme oder leer (Menschen). */
	FString VoiceFor(FName Creature) const;
	static const FEwigfelsSoundData& Get();
	FName StepFor(const FString& SurfaceName) const;
};

/**
 * Alle Geräusche: einzelne Klänge auf Zuruf, dazu Schritte aller Figuren in Hörweite und die Umgebung (Regen, Wind, Grillen,
 * Vögel) passend zu AEwigfelsSky. Rein lokal, nie repliziert. Fehlt ein Asset, bleibt es still.
 *
 * Konsole: Ewigfels.Klang.Bericht (was wie oft gespielt wurde)
 */
UCLASS()
class EWIGFELS_API UEwigfelsSoundSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/** Klang am Ort. */
	static void PlayAt(const UWorld* World, FName Id, const FVector& Location, float Volume = 1.f, float Pitch = 1.f);
	/** Klang ohne Ort (Menü, Donner). */
	static void Play(const UWorld* World, FName Id, float Volume = 1.f, float Pitch = 1.f);
	/** Lautstärke einer Gruppe aus den Einstellungen. */
	static float GetGroupVolume(EEwigfelsSoundGroup Group);
	/** Klang einer Weise nach ihrer Familie, die zweite Grundrune klingt leise mit. */
	static void PlaySpell(const UWorld* World, const FEwigfelsSpellDef& Spell, bool bImpact, const FVector& Location, float Volume = 1.f);
	static void PlayHit(const AActor* Victim, EEwigfelsHitResult Result, const FVector& Location);

	/** Blitz gesehen: der Donner folgt nach der Entfernung. */
	void Thunder();

	void Report() const;

	/** Umgebungsklänge des Orts (Musik.json), Name → Stärke. bInSilent: keine Vögel und Grillen. */
	void SetPlaceLoops(const TMap<FName, float>& InLoops, bool bInSilent) { PlaceLoops = InLoops; bPlaceSilent = bInSilent; }

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FSteps
	{
		FVector Last = FVector::ZeroVector;
		float Way = 0.f;
		float FallSpeed = 0.f;
		bool bGround = true;
	};

	struct FVoice
	{
		double NextCall = 0.0;
		bool bTelegraph = false;
	};

	USoundBase* Prepare(FName Id, const FEwigfelsSoundDef*& OutDef, float& InOutVolume, float& InOutPitch);
	USoundAttenuation* AttenuationFor(FName Id, const FEwigfelsSoundDef& Def);
	void UpdateSteps(const FVector& Ear);
	void UpdateAmbience(float DeltaTime, const FVector& Ear);
	/** Tiere rufen ab und zu und wenn sie zum Angriff ausholen. */
	void UpdateVoices(const FVector& Ear);

	UFUNCTION()
	void HandleQuestEvent(FName QuestId, EEwigfelsQuestEvent Event, FName StageOrObjective);

	UPROPERTY()
	TMap<FName, TObjectPtr<USoundAttenuation>> Attenuations;

	UPROPERTY()
	TMap<FName, TObjectPtr<UAudioComponent>> Loops;

	TMap<FName, float> LoopVolume;
	TMap<FName, double> LastPlayed;
	TMap<FName, int32> Counts;
	TMap<TWeakObjectPtr<ACharacter>, FSteps> Walkers;
	TSharedPtr<FStreamableHandle> Loaded;
	TMap<TWeakObjectPtr<AEwigfelsEnemy>, FVoice> Animals;
	TMap<FName, float> PlaceLoops;
	bool bPlaceSilent = false;
	TArray<double> ThunderAt;
	float Muffle = 0.f;
	float NextRoofCheck = 0.f;
	bool bRoof = false;
};
