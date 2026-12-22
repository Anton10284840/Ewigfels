// Copyright Ewigfels. Alle Rechte vorbehalten.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Combat/EwigfelsCombatTypes.h"
#include "EwigfelsCreatureTypes.generated.h"

UENUM(BlueprintType)
enum class EEwigfelsCreatureBehavior : uint8
{
	/** Nahkampf: rückt an, umkreist, wartet auf einen Angriffsplatz (max. 2 gleichzeitig). */
	Melee,
	/** Fernkampf: hält Abstand, flankiert, stößt zu nahe Spieler weg. */
	Ranged,
	/** Übungspuppe: steht, greift nicht an, heilt sich. */
	Dummy
};

/** Zauber-Clip und der Moment darin, in dem die Hand vorschnellt (s). */
USTRUCT(BlueprintType)
struct EWIGFELS_API FEwigfelsCastClip
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Clip;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float Release = 0.3f;
};

/** Bewegungen eines Skeletts (anim_sets in Content/Data/Creatures). */
USTRUCT(BlueprintType)
struct EWIGFELS_API FEwigfelsAnimSet
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Idle;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Fwd;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Bwd;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Left;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Right;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Air;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Stun;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath GetUp;
	/** Treffer von vorn, hinten, links, rechts. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FSoftObjectPath> Hit;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FEwigfelsCastClip> Cast;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FEwigfelsCastClip> CastTwo;
	/** Eigene Ragdoll-Körper; leer = die des Meshs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Physics;
	/** Tempo (cm/s), für das die Lauf-Clips gemacht sind. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float ClipSpeed = 480.f;
};

USTRUCT(BlueprintType)
struct EWIGFELS_API FEwigfelsCreatureLook
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FLinearColor Body = FLinearColor(0.1f, 0.1f, 0.12f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FLinearColor Accent = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FLinearColor Eyes = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float Height = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") bool bHood = true;
	/** Optionales Skeletal Mesh (sonst Platzhalter-Körper). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftClassPath AnimClass;
	/** Festes Mesh statt Figur (Übungspuppe). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath StaticMesh;
	/** Turmschild, schwebt vor dem Träger. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath ShieldMesh;
};

/** Ein Gegner-/Kreaturtyp aus Content/Data/Creatures/*.json. */
USTRUCT(BlueprintType)
struct EWIGFELS_API FEwigfelsCreatureDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FText Name;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FName Faction;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") EEwigfelsCreatureBehavior Behavior = EEwigfelsCreatureBehavior::Melee;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float Health = 80.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float WalkSpeed = 250.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float RunSpeed = 450.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float AggroRadius = 2500.f;
	/** Ab dieser Entfernung wird angegriffen. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float AttackRange = 200.f;
	/** Fernkämpfer: Wunschabstand. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float PreferredRange = 0.f;
	/** Fernkämpfer: darunter wird zurückgewichen bzw. weggestoßen. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float FleeRange = 0.f;
	/** Angriffe = Weisen aus Content/Data/Spells (Reihenfolge = Priorität, erste = Standardangriff). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FName> Spells;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TMap<FName, float> ElementMultipliers;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float StaggerThreshold = 18.f;
	/** Turmschild nach vorn (Schildträger). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") bool bGuard = false;
	/** Weggerissener Turmschild ist nach so vielen Sekunden wieder da. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float GuardRestore = 7.f;
	/** Farbschild beim Start (None = keiner). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") EEwigfelsSpellCategory Ward = EEwigfelsSpellCategory::None;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FEwigfelsCreatureLook Look;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FEwigfelsAnimSet AnimSet;
};

namespace EwigfelsCreatures
{
	EWIGFELS_API bool ParseCreatureFile(const FString& JsonText, const FString& SourceName, TArray<FEwigfelsCreatureDef>& Out, TArray<FString>& OutErrors);
}

/** Katalog aller Gegnertypen. Konsole: Ewigfels.Creatures.List */
UCLASS()
class EWIGFELS_API UEwigfelsCreatureSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	UFUNCTION(BlueprintCallable, Category = "Ewigfels|AI")
	int32 ReloadDefinitions();

	const FEwigfelsCreatureDef* FindCreature(FName Id) const { return Creatures.Find(Id); }

	UFUNCTION(BlueprintPure, Category = "Ewigfels|AI")
	TArray<FName> GetAllCreatureIds() const;

	const TArray<FString>& GetLoadErrors() const { return LoadErrors; }

private:
	TMap<FName, FEwigfelsCreatureDef> Creatures;
	TArray<FString> LoadErrors;
};
