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
	/** Galopp der Vierbeiner (optional), dazu RunSpeed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Run;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Bwd;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Left;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Right;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Air;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Stun;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath GetUp;
	/** Treffer von vorn, hinten, links, rechts. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FSoftObjectPath> Hit;
	/** Kleine Bewegungen im Stehen (umschauen, Gewicht verlagern), zufällig alle paar Sekunden. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FSoftObjectPath> Breaks;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FEwigfelsCastClip> Cast;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FEwigfelsCastClip> CastTwo;
	/** Eigene Ragdoll-Körper; leer = die des Meshs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath Physics;
	/** Tempo (cm/s), für das die Lauf-Clips gemacht sind. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float ClipSpeed = 480.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float RunSpeed = 0.f;
	/** Tempi gelten für Größe 1 und wachsen mit den Beinen mit (Menschen); Tiere geben sie schon in echter Größe an. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") bool bSpeedPerHeight = false;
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
	/** Bewegter Körper ohne Knochen (Scripts/Blender/kreaturen.py), Motion: hop, float, stomp, sway, trot, slither. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath BodyMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FName Motion;
	/** Turmschild, schwebt vor dem Träger. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FSoftObjectPath ShieldMesh;
};

/** Gerufene Helfer: "summon": { "creature": "Novize", "count": 2, "bound": false }. */
USTRUCT(BlueprintType)
struct EWIGFELS_API FEwigfelsSummon
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FName Creature;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") int32 Count = 0;
	/** Marionetten: fallen um, sobald ihr Meister besiegt ist. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") bool bBound = false;
};

/** Kampfphase eines Bosses, beginnt bei At × Leben. */
USTRUCT(BlueprintType)
struct EWIGFELS_API FEwigfelsBossPhase
{
	GENERATED_BODY()

	/** Lebensanteil 0–1. 1 = gleich zu Kampfbeginn. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float At = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FText Name;
	/** Ersetzt die Angriffe des Typs (leer = bleiben). Ab dem dritten: Spezialangriffe nach Abklingzeit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FName> Spells;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float SpeedMultiplier = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") EEwigfelsSpellCategory Ward = EEwigfelsSpellCategory::None;
	/** Umbruch am Anfang der Phase in s: unverwundbar und reglos. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float Invulnerable = 1.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FEwigfelsSummon Summon;
};

/** Aufgeben bei wenig Leben. */
USTRUCT(BlueprintType)
struct EWIGFELS_API FEwigfelsSurrender
{
	GENERATED_BODY()

	/** Lebensanteil 0–1, 0 = gibt nie auf. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float At = 0.f;
	/** 1 = immer (Treffer können ihn dann nicht mehr töten), sonst wird einmal je Gegner gewürfelt. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float Chance = 1.f;
	/** Bleibt knien (Mission redet weiter), sonst verschwindet er nach ein paar Sekunden. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") bool bStay = false;
	/** Einblendung, leer = "<Name> gibt auf." */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FText Text;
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
	/** Angriffe = Weisen aus Content/Data/Spells (Reihenfolge = Priorität, erste = Standardangriff, ab dem dritten Spezialangriffe). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FName> Spells;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TMap<FName, float> ElementMultipliers;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float StaggerThreshold = 18.f;
	/** Lässt sich mit Lockruf beruhigen. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") bool bAnimal = false;
	/** Turmschild nach vorn (Schildträger). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") bool bGuard = false;
	/** Weggerissener Turmschild ist nach so vielen Sekunden wieder da. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") float GuardRestore = 7.f;
	/** Farbschild beim Start (None = keiner). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") EEwigfelsSpellCategory Ward = EEwigfelsSpellCategory::None;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FEwigfelsCreatureLook Look;
	/** Kampfphasen, absteigend nach At. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") TArray<FEwigfelsBossPhase> Phases;
	/** Eigener Angriff nur auf der Stufe Meister, in allen Phasen. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FName MasterSpell;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FEwigfelsSurrender Surrender;
	/** Platzt beim Tod in Brut. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ewigfels|AI") FEwigfelsSummon OnDeathSpawn;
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
